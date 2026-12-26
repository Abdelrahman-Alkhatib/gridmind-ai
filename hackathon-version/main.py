import random
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

incidents = []

class ReportRequest(BaseModel):
    report_text: str

class ChatRequest(BaseModel):
    message: str

@app.get("/")
def home():
    return {"message": "GridMind AI backend running"}

@app.get("/incidents")
def get_incidents():
    return incidents[-4:][::-1]

@app.post("/analyze")
def analyze_report(data: ReportRequest):
    report = data.report_text
    result = smart_analysis(report)

    incident = {
        "id": result["maintenance_ticket"],
        "asset": "Uploaded report asset",
        "location": "Operations Center",
        "severity": result["severity"],
        "risk_score": result["risk_score"],
        "summary": result["summary"],
        "recommended_action": result["recommended_actions"][0],
        "status": "AI triaged",
        "created_at": "Now",
    }

    incidents.append(incident)
    return result

@app.post("/upload-report")
def upload_report(data: ReportRequest):
    return analyze_report(data)

@app.post("/chat")
def chat(data: ChatRequest):
    if not incidents:
        return {"answer": "No incidents analyzed yet. Upload or analyze a report first."}

    highest = max(incidents, key=lambda x: x["risk_score"])
    return {
        "answer": f"The highest risk issue is {highest['asset']} with {highest['severity']} severity and risk score {highest['risk_score']}/100."
    }

def smart_analysis(report: str):
    text = report.lower()

    critical_words = [
        "smoke", "fire", "explosion", "emergency shutdown",
        "offline", "power interruption", "safety hazard",
        "immediate field response", "critical"
    ]

    high_words = [
        "overheating", "96°c", "95°c", "repeated alarms",
        "failure", "urgent", "service interruption",
        "voltage fluctuation", "cooling fans"
    ]

    medium_words = [
        "irregular", "fluctuated", "unstable", "vibration",
        "warning", "reduced", "inspection", "abnormal",
        "above normal baseline"
    ]

    low_words = [
        "minor", "dust", "routine", "normal",
        "no alarms", "no overheating", "no shutdown",
        "no service interruption", "operating normally",
        "monitoring only", "returned to normal"
    ]

    critical_count = sum(1 for w in critical_words if w in text)
    high_count = sum(1 for w in high_words if w in text)
    medium_count = sum(1 for w in medium_words if w in text)
    low_count = sum(1 for w in low_words if w in text)

    # Important negative safety signals lower risk
    if "no fire" in text or "no smoke" in text:
        critical_count = max(0, critical_count - 1)
    if "no shutdown" in text or "no service interruption" in text or "no interruption" in text:
        high_count = max(0, high_count - 1)

    if critical_count >= 2:
        severity = "Critical"
        risk = random.randint(93, 98)
        root = "Critical equipment/safety event affecting service continuity."
    elif high_count >= 2:
        severity = "High"
        risk = random.randint(78, 90)
        root = "High-risk asset condition that may lead to failure or outage."
    elif medium_count >= 2:
        severity = "Medium"
        risk = random.randint(45, 65)
        root = "Operational anomaly requiring inspection and monitoring."
    elif low_count >= 2:
        severity = "Low"
        risk = random.randint(12, 30)
        root = "Minor maintenance issue with no immediate service risk."
    else:
        severity = "Medium"
        risk = random.randint(35, 55)
        root = "Unclear operational condition requiring basic review."

    summary = f"The report indicates a {severity.lower()}-priority issue affecting energy infrastructure. AI triage identified risk level {risk}/100."

    if severity == "Critical":
        actions = [
            "Dispatch emergency field response immediately.",
            "Isolate affected equipment if safe to do so.",
            "Activate backup feeders or redundancy plan.",
            "Notify operations supervisor and safety team."
        ]
    elif severity == "High":
        actions = [
            "Create urgent maintenance ticket and assign qualified technician.",
            "Run diagnostics and compare readings with normal baseline.",
            "Reduce load if thermal or voltage risk increases.",
            "Keep the incident under active monitoring."
        ]
    elif severity == "Medium":
        actions = [
            "Schedule inspection during the nearest maintenance window.",
            "Monitor readings for 24 hours.",
            "Compare asset behavior with historical baseline.",
            "Create maintenance ticket if condition continues."
        ]
    else:
        actions = [
            "Schedule routine maintenance only.",
            "Monitor the asset during normal checks.",
            "Clean or inspect during the next planned visit.",
            "No urgent shutdown required."
        ]

    return {
        "severity": severity,
        "risk_score": risk,
        "summary": summary,
        "root_cause": root,
        "recommended_actions": actions,
        "workflow_steps": [
            "Detect issue",
            "Analyze severity",
            "Recommend action",
            "Create maintenance ticket",
            "Notify operator"
        ],
        "maintenance_ticket": f"GM-{random.randint(10000, 99999)}"
    }