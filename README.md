# GridMind AI

An incident triage dashboard for energy operators that analyses written reports, assigns a severity, highlights the evidence behind it and tracks each incident to resolution.

[Case study](https://abdelrahman-alkhatib-production.up.railway.app/project-gridmind-ai.html) | [Article](https://abdelrahman-alkhatib-production.up.railway.app/article-gridmind-ai.html)

![Incident detail for a switchgear. Critical, 99 of 100, with the words that decided it highlighted.](docs/gridmind-v2.webp)

![GridMind AI dashboard. A transformer report is analysed as high severity and appears in the incident feed above three others.](docs/gridmind-demo.webp)

*The hackathon version.*

## Problem statement

Energy teams receive inspection notes, outage reports and maintenance alerts in different formats. Manual ranking delays the response to urgent incidents.

## Objectives

- Prioritise incident reports by urgency.
- Show the evidence behind each decision.
- Track incidents from report to resolution.

## Key features

- Severity scoring from 16 signals and four types of readings
- Highlighted evidence in the original report
- Recognition of negated phrases such as "no smoke"
- Automatic extraction of asset and location
- Incident status, notes and history
- Assistant for questions about open incidents

## Technical architecture

1. **React dashboard.** The operator pastes a report. The dashboard shows the result, the incident list and charts.
2. **FastAPI service.** Checks the report, asks the rules for a result and returns it.
3. **Written rules.** Look for 16 signals and four kinds of readings, and leave out what the report says did not happen.
4. **Incident store.** SQLite keeps every incident with its status, notes and history, so a restart loses nothing.
5. **Operator.** Sees the reasons, corrects the status and decides what to do.

**Built with:** React, Vite, FastAPI, Python, SQLite

## Installation and usage

Python 3.12 or newer and Node.js 22 or newer.

```
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000

cd frontend
npm install
npm run dev
```

The dashboard opens at http://localhost:5173. Repeat the measurement with `python evaluation/evaluate.py`, and run the tests with `python -m unittest discover -s tests` inside `backend` (install `requirements-dev.txt` first).

`hackathon-version/` keeps the two files that were shown at the hackathon.

## Results and testing

Working prototype from the Agenterra MOEI X 42 Abu Dhabi hackathon. In a test on 30 unseen reports, the extended version identified 9 of 14 urgent cases, compared with none before. 18 automated tests.

### Hackathon prototype

A React dashboard sends the report text to a FastAPI service. The service returns a severity, a risk score, recommended actions and a ticket, and the dashboard adds it to the incident feed and charts. A chat box answers which open issue carries the highest risk.

### Original scoring approach

It used keyword rules, not a language model. Phrases such as "no shutdown" lowered the result, and the risk score was picked from a range set by the severity. That kept the demo dependable without an API key, but it only recognised wording I had planned for.

### Explainable scoring and evaluation

The hackathon version selected a score from a predefined range. In the extended version every point is derived from words or readings in the report, so results are consistent and traceable.

Both versions were evaluated on 30 reports written after the rules were finalised. Exact severity matches increased from 7 to 19. Five of 14 urgent reports were still ranked too low, so the tool supports operators and does not replace their judgement.

## Scope and limitations

- It uses written rules, not a language model, and misses wording it does not know.
- The example reports were written for this project, not taken from real operations.
- The reading limits are examples and not engineering guidance.

## What I learned

- Rule-based scoring keeps results consistent and explainable.
- Written rules cover known wording. Broader language needs a larger and more varied evaluation set.

## Origin

Working prototype for the Agenterra MOEI X 42 Abu Dhabi hackathon, later extended. All names, addresses and data in the examples are fictional.
