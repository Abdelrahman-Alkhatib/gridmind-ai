"""Turns a written report into a severity that can be explained.

This is a set of rules, not a language model. Every point in the score comes from words or readings in the report,
and the answer lists them, so an operator can see why a report was ranked and disagree with it.
The limits below are examples for a prototype. They are not engineering guidance.
"""
from __future__ import annotations

import re

LIMIT = 8000
# name, points, group, pattern. Within one group only the strongest signal counts in full.
SIGNALS = [
    ("Fire or explosion", 75, "safety", r"\b(fire|flames?|explo(ded|sion)|burning|loud bang)\b"),
    ("Smoke", 50, "safety", r"\bsmok(e|ing)\b"),
    ("People at risk", 72, "safety", r"\b(injur(y|ed|ies)|electric shock|safety hazard|exposed (conductor|wires?|cables?)|gas leak|evacuated)\b"),
    ("Supply lost", 45, "service", r"\b(outage|blackout|power (loss|interruption)|(lost|without|loss of) (power|supply)|supply lost|de-?energi[sz]ed)\b"),
    ("Equipment stopped", 45, "service", r"\b(shut ?down|tripped|offline|out of service|stopped (working|running)|failed|did not (operate|open|close|start))\b"),
    ("Overheating", 34, "heat", r"\b(over-?heat(ing|ed|s)?|too hot|temperature (is )?(rising|climbing|increasing))\b"),
    ("Warmer than usual", 18, "heat", r"\b(gets?|getting|feels?|is|runs?|running) (warm|hot)(er)?\b"),
    ("Cooling problem", 18, "heat", r"\bcooling (fans?|system|pump)\b[^.;]{0,40}\b(noise|noisy|fail(ed|ing|ure)?|stopp?(ed|ing)?|fault|slow|blocked)\b"),
    ("Voltage or current not steady", 22, "electrical", r"\b(voltage|current|frequency)\b[^.;]{0,30}\b(fluctuat\w*|unstable|swing(s|ing)?|sag(s|ging)?|spikes?|irregular|drop(s|ped)?)\b|\b(abnormal|unstable|irregular) (voltage|current)\b"),
    ("Sparks or arcing", 48, "electrical", r"\b(spark(s|ing)?|arcing|short circuit)\b"),
    ("Leak", 26, "mechanical", r"\b(oil|water|coolant|sf6) (is )?leak(s|ing|age)?\b|\bleak(s|ing)? (of )?(oil|coolant)\b"),
    ("Vibration or noise", 20, "mechanical", r"\b(vibrat\w+|unusual noise|grinding|rattl\w+|humming louder)\b"),
    ("Damage or wear", 14, "mechanical", r"\b(crack(s|ed)?|corro\w+|worn|rust(y|ed)?|damaged)\b"),
    ("Repeated alarms", 14, "alarm", r"\b(repeated|several|multiple|continuous|constant) (alarms?|warnings?|alerts?)\b"),
    ("Alarm", 8, "alarm", r"\b(alarms?|warnings?)\b"),
    ("Someone asked for urgent help", 12, "request", r"\b(urgent(ly)?|immediate(ly)?|as soon as possible|emergency)\b"),
]
# What was measured, the unit, and where a value becomes noteworthy, high and dangerous.
READINGS = [
    ("Temperature", "°C", r"(\d{1,3}(?:\.\d+)?)\s*(?:°\s*c\b|degrees? c(?:elsius)?\b|celsius\b)", (75, 90, 105), "heat"),
    ("Vibration", "mm/s", r"(\d{1,3}(?:\.\d+)?)\s*mm/s\b", (4.5, 7.1, 11), "mechanical"),
    ("Load", "%", r"\bload(?:ed|ing)?\b[^.;%]{0,25}?(\d{1,3}(?:\.\d+)?)\s*(?:%|percent)", (90, 100, 120), "electrical"),
    ("Voltage deviation", "%", r"\bvoltage\b[^.;%]{0,40}?(\d{1,2}(?:\.\d+)?)\s*(?:%|percent)\s*(?:above|below|over|under|off|high|low)", (5, 10, 15), "electrical"),
]
READING_POINTS = (20, 40, 55)
NOT_BEFORE = re.compile(r"\b(no|not|without|never|neither|nor|none|nothing|cannot|isn'?t|wasn'?t|weren'?t|didn'?t|free of|ruled out)\b(?:\W+(?!but\b|however\b|although\b|except\b)[\w'-]+){0,5}\W*$", re.I)
NOT_AFTER = re.compile(r"^\W*(?:\w+\W+){0,2}?(was|were|is|are)?\s*(not (found|seen|present|observed|detected|reported)|ruled out|absent)\b", re.I)
OVER = re.compile(r"\b(returned to normal|back to normal|resolved|repaired|replaced|restored|corrected|extinguished|now (normal|stable|running)|earlier (today|this week)|last (week|month|year))\b", re.I)
TEST = re.compile(r"\b(drill|exercise|simulat(ion|ed)|training|planned (test|shutdown|outage|maintenance)|scheduled (test|shutdown|outage|maintenance))\b", re.I)
ROUTINE = re.compile(r"\b(routine|minor|cosmetic|dust|normal range|operating normally|within limits)\b", re.I)
ASSETS = re.compile(r"\b(power transformer|transformer|solar inverter|inverter|circuit breaker|breaker|feeder|switchgear|generator|turbine|pump|compressor|battery (?:bank|unit)|substation|relay|cable|meter|panel)\s+((?:no\.?\s*)?[A-Z]{0,5}-?\d{1,4}[A-Z]?)\b", re.I)
PLACES = re.compile(r"\b(?:at|in|near|from)\s+(?:the\s+)?((?:[A-Z][\w-]*\s+){1,4}(?:Substation|Station|Plant|Grid|Farm|Corridor|Yard|Site|Building|Terminal))\b")

BANDS = [(70, "Critical"), (45, "High"), (20, "Medium"), (0, "Low")]
ACTIONS = {
    "safety": "Keep people away and follow the site's emergency procedure.",
    "service": "Tell the control room, and confirm which customers are affected.",
    "heat": "Compare the temperature with its normal value, and check the cooling.",
    "electrical": "Check load, connections and protection settings with a qualified person.",
    "mechanical": "Plan an inspection of moving parts, seals and mountings.",
    "alarm": "Read the alarm history and note what repeats.",
}
FIRST = {"Critical": "Call the duty supervisor now. A person must confirm this report.", "High": "Assign a qualified technician today.", "Medium": "Plan an inspection at the next opportunity.", "Low": "Record it and look again at the next routine visit."}


def clauses(text: str):
    """Pieces of text that belong together. A 'no' in one of them says nothing about the next."""
    start = 0
    for stop in re.finditer(r"(?<!\bNo)(?<!\bno)[.!?](?=\s|$)|[;\n]|,?\s\b(?:but|however|although|then)\b", text):
        yield start, text[start:stop.start()]
        start = stop.end()
    yield start, text[start:]


def denied(clause: str, at: int, end: int) -> bool:
    return bool(NOT_BEFORE.search(clause[:at]) or NOT_AFTER.search(clause[end:]))


def analyse(report: str) -> dict:
    found, ignored = [], []
    drill = bool(TEST.search(report))
    for offset, clause in clauses(report):
        over = bool(OVER.search(clause))
        hits = [(name, points, group, m) for name, points, group, pattern in SIGNALS for m in re.finditer(pattern, clause, re.I)]
        for name, unit, pattern, limits, group in READINGS:
            for m in re.finditer(pattern, clause, re.I):
                level = sum(float(m[1]) >= x for x in limits)
                if level:
                    hits.append((f"{name} {m[1]} {unit}", READING_POINTS[level - 1], group, m))
        for name, points, group, m in hits:
            item = {"signal": name, "group": group, "words": m[0], "start": offset + m.start(), "end": offset + m.end()}
            if denied(clause, m.start(), m.end()):
                ignored.append(item | {"why": "The report says this did not happen."})
            else:
                found.append(item | {"points": round(points * (0.35 if over else 1)), "past": over})
    # "Repeated alarms" also contains "alarms". Only the longer match counts.
    found = [a for a in found if not any(b is not a and b["group"] == a["group"] and b["start"] <= a["start"] and a["end"] <= b["end"] and b["points"] > a["points"] for b in found)]
    counted, seen = [], {}
    # The strongest signal of a group counts in full and the next ones a little, so repeating a word does not add up.
    for item in sorted(found, key=lambda x: (-x["points"], x["start"])):
        if any(c["signal"] == item["signal"] for c in counted):
            continue
        n = seen[item["group"]] = seen.get(item["group"], 0) + 1
        points = item["points"] if n == 1 else round(item["points"] * 0.25)
        counted.append(item | {"points": points})
    score = sum(c["points"] for c in counted)
    if drill:
        score = min(score, 15)
    if ROUTINE.search(report) and score < 45:
        score = round(score * 0.6)
    # Many small signs are urgent, but only danger to people or a lost service makes a report critical.
    if not any(c["group"] in ("safety", "service") and not c["past"] for c in counted):
        score = min(score, BANDS[0][0] - 1)
    score = min(99, score)
    severity = next(name for least, name in BANDS if score >= least)
    asset, place = ASSETS.search(report), PLACES.search(report)
    groups = [c["group"] for c in sorted(counted, key=lambda c: -c["points"]) if c["group"] in ACTIONS]
    unclear = not found and not ignored and not ROUTINE.search(report)
    return {
        "severity": severity, "risk_score": score, "asset": " ".join(asset[0].split()) if asset else "Not named in the report", "location": " ".join(place[1].split()) if place else "Not named in the report",
        "evidence": sorted(counted, key=lambda c: -c["points"]), "ignored": ignored, "drill": drill, "unclear": unclear,
        "summary": summary(severity, counted, drill, unclear),
        "recommended_actions": ["Confirm that this was a drill or planned work."] if drill else ["Read this report yourself. No known signal was found in it."] if unclear else [FIRST[severity], *[ACTIONS[g] for g in dict.fromkeys(groups)]],
    }


def summary(severity: str, counted: list[dict], drill: bool, unclear: bool) -> str:
    if drill:
        return "The report describes a drill or planned work, so the score is kept low."
    if unclear:
        return "The rules found nothing they know. That does not mean the report is harmless."
    if not counted:
        return "Nothing in the report points to a present problem."
    names = [c["signal"].lower() + (" (over)" if c["past"] else "") for c in sorted(counted, key=lambda c: -c["points"])[:3]]
    return f"{severity} because of {', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]}."
