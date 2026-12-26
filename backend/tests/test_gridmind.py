import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["GRIDMIND_DB"] = str(Path(tempfile.mkdtemp()) / "test.sqlite")
from fastapi.testclient import TestClient  # noqa: E402

from app.analysis import analyse  # noqa: E402
from app.main import app  # noqa: E402
from app.store import Store  # noqa: E402

SAMPLE = "Transformer T-42 overheating due to abnormal voltage fluctuations. Cooling fans are producing unusual noise."


class Analysis(unittest.TestCase):
    def level(self, text):
        return analyse(text)["severity"]

    def test_same_report_gives_the_same_answer(self):
        self.assertEqual(analyse(SAMPLE), analyse(SAMPLE))

    def test_denied_signals_do_not_count(self):
        for text in ("No fire and no smoke at Pump P-1.", "Smoke was not seen.", "The pump runs without vibration.", "There was never any smoke or fire."):
            r = analyse(text)
            self.assertEqual((r["risk_score"], r["evidence"]), (0, []), text)
            self.assertTrue(r["ignored"], text)

    def test_a_denial_ends_with_its_clause(self):
        self.assertEqual(self.level("No smoke, but flames are visible at the door."), "Critical")
        self.assertEqual(self.level("There was no alarm. Fire broke out later."), "Critical")

    def test_evidence_points_at_the_words(self):
        r = analyse(SAMPLE)
        self.assertTrue(r["evidence"])
        for e in r["evidence"]:
            self.assertEqual(SAMPLE[e["start"]:e["end"]], e["words"])

    def test_points_add_up_to_the_score(self):
        r = analyse(SAMPLE)
        self.assertEqual(r["risk_score"], min(69, sum(e["points"] for e in r["evidence"])))

    def test_reading_limits(self):
        for value, signals in ((74.9, 0), (75, 1), (89, 1), (90, 1), (105, 1)):
            self.assertEqual(len(analyse(f"Oil measured at {value} °C.")["evidence"]), signals, value)
        points = [analyse(f"Oil measured at {v} °C.")["risk_score"] for v in (74, 75, 90, 105)]
        self.assertEqual(points, sorted(set(points)))

    def test_past_problems_and_drills_count_less(self):
        self.assertIn(self.level("The transformer was overheating and has been repaired."), ("Low",))
        self.assertEqual(self.level("Fire drill with smoke and a simulated explosion."), "Low")

    def test_only_danger_or_lost_service_is_critical(self):
        self.assertEqual(self.level("Overheating, voltage unstable, vibration, oil leak, repeated alarms, urgent, 110 °C."), "High")

    def test_asset_and_place_are_read_from_the_report(self):
        r = analyse("Smoke at power transformer T-7 in North Yard Substation.")
        self.assertEqual((r["asset"], r["location"]), ("power transformer T-7", "North Yard Substation"))
        self.assertIn("Not named", analyse("Something smells strange.")["asset"])

    def test_unknown_wording_is_admitted(self):
        r = analyse("The thing in the hall looks odd today.")
        self.assertTrue(r["unclear"])
        self.assertIn("does not mean the report is harmless", r["summary"])

    def test_strange_input_is_handled(self):
        for text in ("", " " * 500, "no " * 2600, "a" * 8000, "\0\n;;;...!!!", "٣٤ °C حرارة", "smoke " * 1300):
            analyse(text)


class Service(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = TestClient(app)

    def report(self, text=SAMPLE):
        r = self.c.post("/analyze", json={"report_text": text})
        self.assertEqual(r.status_code, 201)
        return r.json()

    def test_incident_is_saved_with_history(self):
        i = self.report()
        self.assertIn(i["id"], [x["id"] for x in self.c.get("/incidents").json()])
        self.assertEqual([x["event"] for x in i["history"]], ["reported"])

    def test_saved_incidents_survive_a_restart(self):
        i = self.report()
        self.assertEqual(Store(os.environ["GRIDMIND_DB"]).get(i["number"])["report"], SAMPLE)

    def test_earlier_reports_about_the_same_asset_are_linked(self):
        a = self.report("Transformer T-901 is overheating.")
        self.assertEqual(self.report("Transformer T-901 leaks oil.")["earlier"], [a["id"]])

    def test_status_follows_allowed_steps(self):
        n = self.report()["number"]
        go = lambda s, note="": self.c.post(f"/incidents/{n}/status", json={"status": s, "note": note})  # noqa: E731
        self.assertEqual(go("assigned", "Team 2").json()["status"], "assigned")
        self.assertEqual(go("assigned").status_code, 409)
        self.assertEqual(go("closed").json()["history"][1]["note"], "Team 2")
        self.assertEqual(go("assigned").status_code, 409)
        self.assertEqual(go("lost").status_code, 422)
        self.assertEqual(self.c.post("/incidents/99999/status", json={"status": "closed"}).status_code, 404)

    def test_bad_reports_are_refused(self):
        for text in ("", "short", " " * 50, "x" * 8001):
            self.assertEqual(self.c.post("/analyze", json={"report_text": text}).status_code, 422)

    def test_questions(self):
        i = self.report("Fire at Generator G-77 in Harbour Plant.")
        ask = lambda q: self.c.post("/chat", json={"message": q}).json()  # noqa: E731
        self.assertIn(i["id"], ask("What is the highest risk issue?")["incidents"])
        self.assertEqual(ask("Tell me about generator G-77")["incidents"], [i["id"]])
        self.assertEqual(ask(f"what about {i['id']}?")["incidents"], [i["id"]])
        self.assertIn("critical", ask("which are critical?")["answer"])
        self.assertIn("did not understand", ask("what is the weather")["answer"])
        self.assertIn("no incident", ask("GM-99999")["answer"])

    def test_other_websites_cannot_read_answers(self):
        r = self.c.get("/incidents", headers={"Origin": "https://other.example"})
        self.assertNotIn("access-control-allow-origin", r.headers)
        r = self.c.get("/incidents", headers={"Origin": "http://127.0.0.1:5173"})
        self.assertEqual(r.headers["access-control-allow-origin"], "http://127.0.0.1:5173")


if __name__ == "__main__":
    unittest.main()
