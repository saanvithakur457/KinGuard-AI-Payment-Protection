"""Tiny SQLite layer for consent-based demo data.

We never store the pasted message text. History keeps only level, score,
signal names and amount, and only when the user opts in.
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import config


def _connect():
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    with closing(_connect()) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                relation TEXT,
                contact TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                score INTEGER NOT NULL,
                signals TEXT NOT NULL,
                amount REAL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER NOT NULL,
                level TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )


# ---- trusted contacts ----
def list_contacts():
    with closing(_connect()) as conn:
        rows = conn.execute("SELECT id, name, relation, contact FROM contacts ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def add_contact(name: str, relation: str = "", contact: str = ""):
    with closing(_connect()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO contacts (name, relation, contact, created_at) VALUES (?, ?, ?, ?)",
            (name, relation, contact, _now()),
        )
        return cur.lastrowid


def delete_contact(contact_id: int) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))


def get_contact(contact_id: int):
    with closing(_connect()) as conn:
        row = conn.execute("SELECT id, name, relation, contact FROM contacts WHERE id = ?", (contact_id,)).fetchone()
    return dict(row) if row else None


# ---- history (opt-in) ----
def save_check(analysis: dict, amount: float) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO checks (level, score, signals, amount, created_at) VALUES (?, ?, ?, ?, ?)",
            (analysis["level"], analysis["score"], json.dumps([s["label"] for s in analysis["signals"]]), amount, _now()),
        )


def recent_checks(limit: int = 20):
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT level, score, signals, amount, created_at FROM checks ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["signals"] = json.loads(item["signals"])
        out.append(item)
    return out


# ---- trusted-person review requests (demo: nothing is actually sent) ----
def add_review(contact_id: int, level: str) -> int:
    with closing(_connect()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO reviews (contact_id, level, status, created_at) VALUES (?, ?, 'pending (demo)', ?)",
            (contact_id, level, _now()),
        )
        return cur.lastrowid
