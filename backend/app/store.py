"""Keeps incidents in SQLite, with a history of who changed what."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

NEXT = {"open": {"assigned", "closed"}, "assigned": {"open", "closed"}, "closed": {"open"}}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path | str):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS incidents (number INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', asset TEXT NOT NULL, severity TEXT NOT NULL, risk_score INTEGER NOT NULL, report TEXT NOT NULL, analysis TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, incident INTEGER NOT NULL REFERENCES incidents(number), at TEXT NOT NULL, event TEXT NOT NULL, note TEXT NOT NULL DEFAULT '');
        """)

    @contextmanager
    def change(self):
        with self.lock, self.db:
            yield self.db

    def add(self, report: str, analysis: dict) -> dict:
        with self.change() as db:
            number = db.execute("INSERT INTO incidents (created, asset, severity, risk_score, report, analysis) VALUES (?, ?, ?, ?, ?, ?)", (now(), analysis["asset"], analysis["severity"], analysis["risk_score"], report, json.dumps(analysis))).lastrowid
            db.execute("INSERT INTO history (incident, at, event) VALUES (?, ?, 'reported')", (number, now()))
        return self.get(number)

    def get(self, number: int) -> dict | None:
        with self.lock:
            row = self.db.execute("SELECT * FROM incidents WHERE number = ?", (number,)).fetchone()
            if not row:
                return None
            history = [dict(r) for r in self.db.execute("SELECT at, event, note FROM history WHERE incident = ? ORDER BY id", (number,))]
            earlier = [f"GM-{r[0]:04}" for r in self.db.execute("SELECT number FROM incidents WHERE asset = ? AND number < ? AND asset NOT LIKE 'Not named%' ORDER BY number DESC LIMIT 5", (row["asset"], number))]
        return json.loads(row["analysis"]) | {"number": number, "id": f"GM-{number:04}", "created_at": row["created"], "status": row["status"], "report": row["report"], "history": history, "earlier": earlier}

    def all(self) -> list[dict]:
        with self.lock:
            numbers = [r[0] for r in self.db.execute("SELECT number FROM incidents ORDER BY (status = 'closed'), risk_score DESC, number DESC LIMIT 200")]
        return [self.get(n) for n in numbers]

    def move(self, number: int, status: str, note: str) -> dict | None:
        incident = self.get(number)
        if not incident:
            return None
        if status not in NEXT[incident["status"]]:
            raise ValueError(f"An incident that is {incident['status']} cannot become {status}.")
        with self.change() as db:
            db.execute("UPDATE incidents SET status = ? WHERE number = ?", (status, number))
            db.execute("INSERT INTO history (incident, at, event, note) VALUES (?, ?, ?, ?)", (number, now(), status, note))
        return self.get(number)
