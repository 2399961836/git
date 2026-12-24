"""SQLite 存储：学习画像、生成资源、决策日志、学习记录、幻觉评测案例。"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "app.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS learner (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_json  TEXT NOT NULL,
    created_at    INTEGER NOT NULL,
    updated_at    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS resource (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          TEXT NOT NULL,
    learner_id      INTEGER NOT NULL,
    type            TEXT NOT NULL,
    content_json    TEXT NOT NULL,
    sources         TEXT NOT NULL,
    decision_log_id INTEGER,
    created_at      INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS decision_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id      TEXT NOT NULL,
    learner_id  INTEGER NOT NULL,
    round       INTEGER NOT NULL,
    agent       TEXT NOT NULL,
    action      TEXT NOT NULL,
    verdict     TEXT,
    issues      INTEGER,
    confidence  REAL,
    ts          INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS learning_record (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id   INTEGER NOT NULL,
    resource_id  INTEGER NOT NULL,
    quiz_score   REAL,
    feedback     TEXT,
    created_at   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS hallucination_case (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    query             TEXT NOT NULL,
    expected_behavior TEXT NOT NULL,
    actual            TEXT,
    detected          INTEGER
);
"""


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def save_run(result: dict) -> dict:
    """保存一次协同生成的结果，返回 {run_id, learner_id, resource_ids, decision_log_ids}。"""
    init_db()
    run_id = uuid.uuid4().hex[:12]
    now = int(time.time())
    profile = result["profile"]
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO learner(profile_json, created_at, updated_at) VALUES (?, ?, ?)",
            (json.dumps(profile, ensure_ascii=False), now, now))
        learner_id = cur.lastrowid

        log_ids = []
        for entry in result["decision_log"]:
            cur = conn.execute(
                "INSERT INTO decision_log(run_id, learner_id, round, agent, action, verdict, issues, confidence, ts) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, learner_id, entry["round"], entry["agent"], entry["action"],
                 entry.get("verdict"), entry.get("issues"), entry.get("confidence"), entry.get("ts", now)))
            log_ids.append(cur.lastrowid)

        content = result["content"]
        resource_ids = {}
        for rtype, part in (("text", content["text_tutorial"]), ("quiz", content["quiz"])):
            cur = conn.execute(
                "INSERT INTO resource(run_id, learner_id, type, content_json, sources, decision_log_id, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, learner_id, rtype, json.dumps(part, ensure_ascii=False),
                 json.dumps(content.get("sources", []), ensure_ascii=False), log_ids[-1] if log_ids else None, now))
            resource_ids[rtype] = cur.lastrowid
    return {"run_id": run_id, "learner_id": learner_id, "resource_ids": resource_ids,
            "decision_log_ids": log_ids}


def list_runs(limit: int = 20) -> list[dict]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            "SELECT run_id, learner_id, round, agent, action, verdict, issues, confidence "
            "FROM decision_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_learner(learner_id: int) -> dict | None:
    init_db()
    with connect() as conn:
        row = conn.execute("SELECT * FROM learner WHERE id = ?", (learner_id,)).fetchone()
    return dict(row) if row else None


def add_learning_record(learner_id: int, resource_id: int,
                        quiz_score: float | None = None, feedback: str = "") -> int:
    init_db()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO learning_record(learner_id, resource_id, quiz_score, feedback, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (learner_id, resource_id, quiz_score, feedback, int(time.time())))
        return cur.lastrowid


def list_records(learner_id: int) -> list[dict]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM learning_record WHERE learner_id = ? ORDER BY id", (learner_id,)).fetchall()
    return [dict(r) for r in rows]


def add_hallucination_case(query: str, expected_behavior: str, actual: str, detected: int) -> int:
    init_db()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO hallucination_case(query, expected_behavior, actual, detected) VALUES (?, ?, ?, ?)",
            (query, expected_behavior, actual, detected))
        return cur.lastrowid


def list_hallucination_cases(limit: int = 100) -> list[dict]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM hallucination_case ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]
