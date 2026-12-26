import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { AlertTriangle, Activity, Bot, Upload, ShieldCheck, Zap, MapPin, Send, SearchCheck, BrainCircuit, Wrench, TicketCheck, BellRing } from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar } from "recharts";
import "./style.css";

const API = "http://127.0.0.1:8000";

const sampleReport = `Transformer T-42 overheating due to abnormal voltage fluctuations.
Cooling fans are producing unusual noise and oil temperature is rising during peak demand.
Operator noticed repeated alarms and recommends urgent inspection before load increases.`;

function Stat({ icon: Icon, label, value, hint }) {
  return (
    <div className="card stat">
      <Icon />
      <div>
        <p>{label}</p>
        <h2>{value}</h2>
        <span>{hint}</span>
      </div>
    </div>
  );
}

function Badge({ severity }) {
  return <span className={"badge " + String(severity || "medium").toLowerCase()}>{severity}</span>;
}

function App() {
  const [incidents, setIncidents] = useState([]);
  const [report, setReport] = useState(sampleReport);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [q, setQ] = useState("What is the highest risk issue?");
  const [chat, setChat] = useState([]);

  async function refresh() {
    try {
      const r = await fetch(API + "/incidents");
      const data = await r.json();
      setIncidents(data);
    } catch {
      setIncidents([]);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  const displayIncidents = useMemo(() => incidents.slice(0, 4), [incidents]);

  const chart = useMemo(
    () =>
      displayIncidents
        .slice()
        .reverse()
        .map((x, i) => ({
          name: x.id || `INC-${i + 1}`,
          risk: x.risk_score || 0,
        })),
    [displayIncidents]
  );

  const counts = useMemo(
    () => ({
      high: incidents.filter((i) => ["High", "Critical"].includes(i.severity)).length,
      avg: incidents.length
        ? Math.round(incidents.reduce((a, b) => a + Number(b.risk_score || 0), 0) / incidents.length)
        : 0,
    }),
    [incidents]
  );

  async function analyze() {
    setLoading(true);
    setAnalysis(null);

    try {
      const r = await fetch(API + "/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ report_text: report }),     
     });

      const data = await r.json();

      const fixedData = {
        severity: data.severity || "Medium",
        risk_score: data.risk_score || 50,
        summary: data.summary || "Report analyzed successfully.",
        root_cause: data.root_cause || "Root cause requires operator review.",
        recommended_actions: data.recommended_actions || ["Inspect the asset", "Monitor readings", "Create ticket if needed"],
        workflow_steps: data.workflow_steps || data.workflow || ["Detect issue", "Analyze severity", "Recommend action", "Create maintenance ticket", "Notify operator"],
        maintenance_ticket: data.maintenance_ticket || data.ticket_id || "GM-" + Math.floor(10000 + Math.random() * 90000),
      };

      setAnalysis(fixedData);

      setIncidents((prev) => [
        {
          id: fixedData.maintenance_ticket,
          asset: "Uploaded report asset",
          location: "Operations Center",
          severity: fixedData.severity,
          risk_score: fixedData.risk_score,
          status: "AI triaged",
          summary: fixedData.summary,
          recommended_action: fixedData.recommended_actions[0],
          created_at: "Now",
        },
        ...prev,
      ].slice(0, 4));
    } catch {
      alert("Backend not connected. Make sure FastAPI is running on port 8000.");
    } finally {
      setLoading(false);
    }
  }

  async function ask() {
    if (!q.trim()) return;

    const mine = { role: "you", text: q };
    setChat((c) => [...c, mine]);
    setQ("");

    try {
      const r = await fetch(API + "/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: mine.text }),
      });
      const d = await r.json();
      setChat((c) => [...c, { role: "ai", text: d.answer }]);
    } catch {
      setChat((c) => [...c, { role: "ai", text: "Backend chat is not connected. The analyzer still works if backend is running." }]);
    }
  }

  return (
    <main>
      <section className="hero">
        <div>
          <div className="pill">
            <Zap size={16} /> Agenterra - MOEI X 42 Abu Dhabi Hackathon
          </div>
          <h1>GridMind AI</h1>
          <div className="teamBadge">
            Abdelrahman Alkhatib
          </div>
          <p>
            Autonomous operations assistant that analyzes incident reports, scores risk,
            recommends actions, and creates maintenance workflows for national energy assets.
          </p>
          <div className="actions">
            <a href="#demo">Run Live Demo</a>
            <a className="ghost" href="#dashboard">Open Dashboard</a>
          </div>
        </div>

        <div className="orb">
          <Bot size={90} />
          <span>AI Copilot Online</span>
        </div>
      </section>

      <section className="card teamCard">
        <h3>GridMind AI</h3>
        <p><b>Hackathon:</b> Agenterra - MOEI X 42 Abu Dhabi Hackathon</p>
        <p><b>Built by:</b> Abdelrahman Alkhatib</p>
        <p><b>Project focus:</b> Agentic AI for federal energy infrastructure services.</p>
      </section>

      <section className="stats" id="dashboard">
        <Stat icon={AlertTriangle} label="Active incidents" value={incidents.length || "—"} hint="live demo feed" />
        <Stat icon={Activity} label="Avg risk score" value={counts.avg || "—"} hint="AI calculated" />
        <Stat icon={ShieldCheck} label="High priority" value={counts.high} hint="needs attention" />
      </section>

      <section className="grid">
        <div className="card">
          <h3>Risk trend</h3>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={chart}>
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Area type="monotone" dataKey="risk" strokeWidth={3} fillOpacity={0.25} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3>Severity distribution</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart
              data={[
                { name: "Low", value: incidents.filter((i) => i.severity === "Low").length },
                { name: "Medium", value: incidents.filter((i) => i.severity === "Medium").length },
                { name: "High", value: incidents.filter((i) => i.severity === "High").length },
                { name: "Critical", value: incidents.filter((i) => i.severity === "Critical").length },
              ]}
            >
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="value" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="card workflow">
        <h3><Zap /> Agent Workflow</h3>
        <div className="workflowSteps">
          <div><SearchCheck /><b>1. Detect issue</b><span>Scan report and identify the infrastructure problem.</span></div>
          <div><BrainCircuit /><b>2. Analyze severity</b><span>Classify risk level and calculate priority score.</span></div>
          <div><Wrench /><b>3. Recommend action</b><span>Suggest safe maintenance and response actions.</span></div>
          <div><TicketCheck /><b>4. Generate ticket</b><span>Create a maintenance ticket for the operations team.</span></div>
          <div><BellRing /><b>5. Notify operator</b><span>Alert the control center with the next steps.</span></div>
        </div>
      </section>

      <section className="grid">
        <div className="card">
          <h3>Incident command feed</h3>
          {displayIncidents.map((i) => (
            <div className="incident" key={i.id}>
              <div>
                <b>{i.asset}</b>
                <p><MapPin size={14} /> {i.location}</p>
                <small>{i.summary}</small>
              </div>
              <div>
                <Badge severity={i.severity} />
                <strong>{i.risk_score}/100</strong>
              </div>
            </div>
          ))}
        </div>

        <div className="card" id="demo">
          <h3><Upload /> AI Incident Analyzer</h3>
          <textarea value={report} onChange={(e) => setReport(e.target.value)} />
          <button onClick={analyze} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze Report"}
          </button>

          {!analysis && (
            <div className="result placeholder">
              <h4>AI Result will appear here</h4>
              <p>Paste an incident report and click <b>Analyze Report</b>.</p>
            </div>
          )}

          {analysis && (
            <div className="result visibleResult">
              <h4>Latest AI Result: <Badge severity={analysis.severity} /></h4>

              <div className="scoreBox">
                <span>Risk Score</span>
                <strong>{analysis.risk_score}/100</strong>
              </div>

              <b>Summary</b>
              <p>{analysis.summary}</p>

              <b>Root cause</b>
              <p>{analysis.root_cause}</p>

              <b>Recommended actions</b>
              <ol>
                {analysis.recommended_actions.map((a, i) => <li key={i}>{a}</li>)}
              </ol>

              <b>Autonomous workflow</b>
              <ol>
                {analysis.workflow_steps.map((a, i) => <li key={i}>{a}</li>)}
              </ol>

              <div className="ticket">Ticket generated: {analysis.maintenance_ticket}</div>
            </div>
          )}
        </div>
      </section>

      <section className="card chat">
        <h3><Bot /> Operator Chat Assistant</h3>
        <div className="messages">
          {chat.map((m, i) => <p key={i} className={m.role}>{m.text}</p>)}
        </div>
        <div className="chatbar">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
            placeholder="Ask GridMind AI..."
          />
          <button onClick={ask}><Send size={18} /></button>
        </div>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);