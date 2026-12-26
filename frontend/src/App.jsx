import React, { useCallback, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { Activity, AlertTriangle, MapPin, Send, ShieldCheck, Upload, Zap } from "lucide-react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import "./style.css";

const API = "http://127.0.0.1:8000";
const LEVELS = ["Low", "Medium", "High", "Critical"];
const COLOURS = { Low: "#8fffc0", Medium: "#ffd08a", High: "#ff9f43", Critical: "#ff7a7a" };
const NEXT = { open: [["assigned", "Assign"], ["closed", "Close"]], assigned: [["closed", "Close"], ["open", "Hand back"]], closed: [["open", "Open again"]] };
const SAMPLES = {
  "Overheating transformer": `Transformer T-42 overheating due to abnormal voltage fluctuations.
Cooling fans are producing unusual noise and oil temperature is rising during peak demand.
Operator noticed repeated alarms and recommends urgent inspection before load increases.`,
  "Smoke and lost supply": "Smoke seen at Switchgear SG-4 in North Yard Substation. The breaker tripped and the harbour is without power.",
  "Nothing happened": "No fire, no smoke and no shutdown at Pump P-7. Vibration is 3.1 mm/s, within limits.",
};

async function call(path, body) {
  let r;
  try {
    r = await fetch(API + path, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch {
    throw new Error("The service is not running. Start it on port 8000, then try again.");
  }
  const data = await r.json();
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Write a report of 10 to 8,000 characters.");
  return data;
}

const Badge = ({ severity }) => <span className={"badge " + severity.toLowerCase()}>{severity}</span>;
const Stat = ({ icon: Icon, label, value }) => <div className="card stat"><Icon aria-hidden="true" /><div><p>{label}</p><strong>{value}</strong></div></div>;

/* Marks the exact words the rules used, so the operator can check them against the report. */
function Marked({ incident }) {
  const marks = [...incident.evidence.map((e) => ({ ...e, used: true })), ...incident.ignored].sort((a, b) => a.start - b.start);
  const parts = [];
  let at = 0;
  marks.forEach((m, n) => {
    if (m.start < at) return;
    parts.push(incident.report.slice(at, m.start), <mark key={n} className={m.used ? "" : "off"} title={m.used ? `${m.signal}, ${m.points} points` : m.why}>{incident.report.slice(m.start, m.end)}</mark>);
    at = m.end;
  });
  return <p className="report">{parts}{incident.report.slice(at)}</p>;
}

function Detail({ incident, onMove }) {
  const [note, setNote] = useState("");
  return (
    <section className="card" aria-live="polite">
      <div className="split"><h2>{incident.id}, {incident.asset}</h2><Badge severity={incident.severity} /></div>
      <p className="place"><MapPin size={14} aria-hidden="true" /> {incident.location}</p>
      <p>{incident.summary}</p>
      <div className="meter" role="img" aria-label={`Risk ${incident.risk_score} of 100`}><i style={{ width: incident.risk_score + "%", background: COLOURS[incident.severity] }} /><b>{incident.risk_score} of 100</b></div>
      <h3>The report, with the words that counted</h3>
      <Marked incident={incident} />
      {incident.evidence.length > 0 && <table><thead><tr><th>Signal</th><th>Words</th><th className="n">Points</th></tr></thead><tbody>{incident.evidence.map((e) => <tr key={e.signal}><td>{e.signal}{e.past && " (over)"}</td><td>{e.words}</td><td className="n">{e.points}</td></tr>)}</tbody></table>}
      {incident.ignored.length > 0 && <p className="quiet">Not counted, because the report says it did not happen: {incident.ignored.map((i) => i.words).join(", ")}.</p>}
      <h3>Suggested next steps</h3>
      <ol>{incident.recommended_actions.map((a) => <li key={a}>{a}</li>)}</ol>
      {incident.earlier.length > 0 && <p>Earlier reports about this asset: {incident.earlier.join(", ")}.</p>}
      <h3>History</h3>
      <ul className="history">{incident.history.map((x, n) => <li key={n}><b>{x.event}</b> {new Date(x.at).toLocaleString()}{x.note && `, ${x.note}`}</li>)}</ul>
      <label>Note for the history<input value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} /></label>
      <div className="row">{NEXT[incident.status].map(([status, label]) => <button key={status} className={status === "open" ? "ghost" : ""} onClick={() => { onMove(incident.number, status, note); setNote(""); }}>{label}</button>)}</div>
    </section>
  );
}

function App() {
  const [incidents, setIncidents] = useState([]);
  const [chosen, setChosen] = useState(null);
  const [report, setReport] = useState(SAMPLES["Overheating transformer"]);
  const [level, setLevel] = useState("All");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [question, setQuestion] = useState("");
  const [chat, setChat] = useState([]);

  const guard = useCallback(async (work) => {
    setProblem("");
    try { return await work(); } catch (e) { setProblem(e.message); }
  }, []);
  const refresh = useCallback(() => guard(async () => setIncidents(await call("/incidents"))), [guard]);
  useEffect(() => { refresh(); }, [refresh]);

  const waiting = incidents.filter((i) => i.status !== "closed");
  const chart = useMemo(() => LEVELS.map((name) => ({ name, incidents: incidents.filter((i) => i.severity === name && i.status !== "closed").length })), [incidents]);
  const shown = incidents.filter((i) => level === "All" || i.severity === level);
  const current = incidents.find((i) => i.number === chosen) || incidents[0];

  const analyse = () => guard(async () => {
    setBusy(true);
    try { const i = await call("/analyze", { report_text: report }); await refresh(); setChosen(i.number); setLevel("All"); } finally { setBusy(false); }
  });
  const move = (number, status, note) => guard(async () => { await call(`/incidents/${number}/status`, { status, note }); setChosen(number); await refresh(); });
  const ask = (e) => {
    e.preventDefault();
    const text = question.trim();
    if (text.length < 2) return;
    setQuestion("");
    guard(async () => { const a = await call("/chat", { message: text }); setChat((c) => [...c, { mine: true, text }, { text: a.answer }]); });
  };
  const upload = (e) => {
    const file = e.target.files[0];
    if (file) guard(async () => { if (file.size > 32000) throw new Error("Choose a text file of up to 32 KB."); setReport((await file.text()).slice(0, 8000)); });
    e.target.value = "";
  };

  return (
    <main>
      <header className="hero">
        <div className="pill"><Zap size={16} aria-hidden="true" /> Agenterra - MOEI X 42 Abu Dhabi Hackathon</div>
        <h1>GridMind AI</h1>
        <p>Paste an incident report. GridMind ranks it, shows which words decided the rank, and keeps track of what was done.</p>
        <p className="quiet">Abdelrahman Alkhatib</p>
      </header>
      {problem && <p className="problem" role="alert">{problem}</p>}
      <section className="stats" aria-label="Totals">
        <Stat icon={AlertTriangle} label="Waiting" value={waiting.length} />
        <Stat icon={ShieldCheck} label="High or critical" value={waiting.filter((i) => LEVELS.indexOf(i.severity) > 1).length} />
        <Stat icon={Activity} label="Closed" value={incidents.length - waiting.length} />
      </section>
      <div className="grid">
        <section className="card">
          <h2>New report</h2>
          <div className="row">{Object.entries(SAMPLES).map(([name, text]) => <button key={name} className="ghost small" onClick={() => setReport(text)}>{name}</button>)}</div>
          <label>Report<textarea value={report} maxLength={8000} onChange={(e) => setReport(e.target.value)} /></label>
          <div className="row"><button onClick={analyse} disabled={busy || report.trim().length < 10}>{busy ? "Reading" : "Analyse report"}</button><label className="file ghost"><Upload size={16} aria-hidden="true" /> Open a text file<input type="file" accept=".txt,text/plain" onChange={upload} /></label></div>
          <h3>Waiting incidents by severity</h3>
          <div role="img" aria-label={chart.map((c) => `${c.name} ${c.incidents}`).join(", ")}>
            <ResponsiveContainer width="100%" height={170}><BarChart data={chart}><XAxis dataKey="name" stroke="#9fb1c6" /><YAxis allowDecimals={false} stroke="#9fb1c6" width={28} /><Tooltip cursor={{ fill: "#ffffff10" }} contentStyle={{ background: "#0d1b2d", border: "1px solid #254864" }} /><Bar dataKey="incidents" radius={[6, 6, 0, 0]}>{chart.map((c) => <Cell key={c.name} fill={COLOURS[c.name]} />)}</Bar></BarChart></ResponsiveContainer>
          </div>
        </section>
        <section className="card">
          <div className="split"><h2>Incidents, highest risk first</h2><select aria-label="Show severity" value={level} onChange={(e) => setLevel(e.target.value)}>{["All", ...LEVELS].map((l) => <option key={l}>{l}</option>)}</select></div>
          {shown.length === 0 && <p>{incidents.length ? "No incident has this severity." : "Analyse a report to see it here."}</p>}
          <ul className="feed">{shown.map((i) => <li key={i.id}><button className={"incident" + (current?.id === i.id ? " current" : "")} aria-pressed={current?.id === i.id} onClick={() => setChosen(i.number)}><span><b>{i.id}, {i.asset}</b><small>{i.status}, {i.summary}</small></span><span className="side"><Badge severity={i.severity} /><b>{i.risk_score}</b></span></button></li>)}</ul>
        </section>
      </div>
      {current && <Detail key={current.id} incident={current} onMove={move} />}
      <section className="card">
        <h2>Ask about the incidents</h2>
        <p className="quiet">This box recognises a few kinds of questions. It is not a language model.</p>
        <div className="messages" role="log">{chat.map((m, i) => <p key={i} className={m.mine ? "you" : "ai"}>{m.text}</p>)}</div>
        <form className="chatbar" onSubmit={ask}><input aria-label="Question" value={question} maxLength={300} onChange={(e) => setQuestion(e.target.value)} placeholder="What is the highest risk?" /><button aria-label="Send"><Send size={18} aria-hidden="true" /></button></form>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
