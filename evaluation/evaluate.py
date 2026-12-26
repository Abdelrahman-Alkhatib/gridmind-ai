"""Compares the hackathon rules with the present ones on the labelled reports.

  python evaluation/evaluate.py [--all]
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from app.analysis import analyse  # noqa: E402

LEVELS = ["Low", "Medium", "High", "Critical"]
# Only the analysis function of the hackathon version is used, without its server.
old = {"random": random.Random(1)}
exec(re.search(r"^def smart_analysis.*", (ROOT / "hackathon-version" / "main.py").read_text(encoding="utf-8"), re.S | re.M)[0], old)


def measure(reports, decide) -> dict:
    answers = [decide(text) for _, text in reports]
    pairs = [(LEVELS.index(want), LEVELS.index(a["severity"])) for (want, _), a in zip(reports, answers)]
    flagged = sum(w >= 2 and g < 2 and a.get("unclear", False) for (w, g), a in zip(pairs, answers))
    urgent = [(w, g) for w, g in pairs if w >= 2]
    calm = [(w, g) for w, g in pairs if w < 2]
    return {"reports": len(pairs), "exact": sum(w == g for w, g in pairs), "within_one_level": sum(abs(w - g) <= 1 for w, g in pairs), "urgent_reports": len(urgent), "urgent_missed": sum(g < 2 for _, g in urgent), "missed_but_flagged_for_reading": flagged, "calm_reports": len(calm), "false_urgent": sum(g >= 2 for _, g in calm)}


if __name__ == "__main__":
    data = json.loads((ROOT / "evaluation" / "reports.json").read_text(encoding="utf-8"))
    result = {group: {"hackathon": measure(data[group], old["smart_analysis"]), "now": measure(data[group], analyse)} for group in ("practice", "unseen")}
    (ROOT / "evaluation" / "results.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for group, versions in result.items():
        for name, r in versions.items():
            print(f"{group:9}{name:10} exact {r['exact']} of {r['reports']}, urgent missed {r['urgent_missed']} of {r['urgent_reports']} ({r['missed_but_flagged_for_reading']} flagged for a person to read), false urgent {r['false_urgent']} of {r['calm_reports']}")
    if "--all" in sys.argv:
        for group in ("practice", "unseen"):
            for want, text in data[group]:
                r = analyse(text)
                if r["severity"] != want:
                    print(f"  {group}: expected {want}, got {r['severity']} ({r['risk_score']}): {text}\n     {[(e['signal'], e['points']) for e in r['evidence']]}")
