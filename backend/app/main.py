"""GridMind API. Start it with: uvicorn app.main:app --host 127.0.0.1 --port 8000"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .analysis import LIMIT, analyse
from .assistant import answer
from .store import Store

app = FastAPI(title="GridMind", version="2.0.0")
# Only the dashboard on this computer may call the service from a browser.
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
store = Store(os.environ.get("GRIDMIND_DB") or Path(__file__).resolve().parent.parent / "incidents.sqlite")


class Report(BaseModel):
    report_text: str = Field(min_length=10, max_length=LIMIT)


class Question(BaseModel):
    message: str = Field(min_length=2, max_length=300)


class Move(BaseModel):
    status: Literal["open", "assigned", "closed"]
    note: str = Field(default="", max_length=300)


@app.get("/")
def home() -> dict:
    return {"name": "GridMind", "version": app.version}


@app.get("/incidents")
def incidents() -> list[dict]:
    return store.all()


@app.post("/analyze", status_code=201)
def analyze(data: Report) -> dict:
    text = data.report_text.strip()
    if len(text) < 10:
        raise HTTPException(422, "Write at least one sentence.")
    return store.add(text, analyse(text))


@app.post("/incidents/{number}/status")
def move(number: int, data: Move) -> dict:
    try:
        incident = store.move(number, data.status, data.note.strip())
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    if not incident:
        raise HTTPException(404, "There is no such incident.")
    return incident


@app.post("/chat")
def chat(data: Question) -> dict:
    return answer(data.message, store.all())
