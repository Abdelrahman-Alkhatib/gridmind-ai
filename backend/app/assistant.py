"""Answers a few kinds of questions from the saved incidents. It says so when it does not understand."""
from __future__ import annotations

import re

HELP = "I can answer: what is the highest risk, how many are open, which are critical, tell me about GM-0001, or name an asset such as Transformer T-42."


def answer(question: str, incidents: list[dict]) -> dict:
    q, waiting = question.lower(), [i for i in incidents if i["status"] != "closed"]
    reply = lambda text, *used: {"answer": text, "incidents": [i["id"] for i in used]}  # noqa: E731
    if not incidents:
        return reply("No reports have been analysed yet.")
    if m := re.search(r"\bgm-?(\d{1,6})\b", q):
        found = next((i for i in incidents if i["number"] == int(m[1])), None)
        return reply(describe(found), found) if found else reply("There is no incident with that number.")
    named = [i for i in incidents if not i["asset"].startswith("Not named") and re.search(rf"\b{re.escape(i['asset'].lower().split()[-1])}\b", q)]
    if named:
        return reply(f"{len(named)} {'report' if len(named) == 1 else 'reports'} about {named[0]['asset']}. " + describe(named[0]), *named)
    level = next((s for s in ("critical", "high", "medium", "low") if re.search(rf"\b{s}\b", q) and not re.search(r"highest|high(est)? risk|most", q)), None)
    if level:
        some = [i for i in waiting if i["severity"].lower() == level]
        return reply(f"{len(some)} waiting {'incident is' if len(some) == 1 else 'incidents are'} {level}" + (": " + ", ".join(f"{i['id']} ({i['asset']})" for i in some[:5]) if some else "") + ".", *some[:5])
    if re.search(r"how many|count|open|waiting", q):
        return reply(f"{len(waiting)} of {len(incidents)} incidents are waiting. {sum(i['status'] == 'assigned' for i in waiting)} of them are assigned.", *waiting[:5])
    if re.search(r"highest|worst|most|first|priority|urgent", q):
        return reply("The highest risk is " + describe(waiting[0]), waiting[0]) if waiting else reply("Every incident is closed.")
    return reply("I did not understand that. " + HELP)


def describe(i: dict) -> str:
    asset = "an unnamed asset" if i["asset"].startswith("Not named") else i["asset"]
    return f"{i['id']}, {asset}: {i['severity'].lower()}, {i['risk_score']} of 100, {i['status']}. {i['summary']} Next step: {i['recommended_actions'][0]}"
