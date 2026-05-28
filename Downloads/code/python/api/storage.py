"""SQLite persistence for saved travel plans."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

import os
_data_dir = Path(os.getenv("DATA_DIR", str(Path(__file__).resolve().parent.parent / "data")))
DB_PATH = _data_dir / "saved_plans.db"


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            TEXT PRIMARY KEY,
                email         TEXT NOT NULL UNIQUE,
                name          TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS saved_plans (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                destination TEXT NOT NULL DEFAULT '',
                created_at  TEXT NOT NULL,
                plan_data   TEXT NOT NULL,
                user_id     TEXT
            )
        """)
        # add user_id column if upgrading an existing db
        try:
            c.execute("ALTER TABLE saved_plans ADD COLUMN user_id TEXT")
        except Exception:
            pass


# ── user helpers ──────────────────────────────────────────────────────────────

def create_user(email: str, name: str, password_hash: str) -> dict:
    user_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    with _conn() as c:
        c.execute(
            "INSERT INTO users (id, email, name, password_hash, created_at) VALUES (?,?,?,?,?)",
            (user_id, email, name, password_hash, created_at),
        )
    return {"id": user_id, "email": email, "name": name}


def get_user_by_email(email: str) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: str) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


# ── plan helpers ───────────────────────────────────────────────────────────────

def save_plan(name: str, destination: str, plan_data: dict, user_id: str | None = None) -> dict:
    plan_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    with _conn() as c:
        c.execute(
            "INSERT INTO saved_plans (id, name, destination, created_at, plan_data, user_id) VALUES (?,?,?,?,?,?)",
            (plan_id, name, destination, created_at, json.dumps(plan_data), user_id),
        )
    return {"id": plan_id, "name": name, "destination": destination, "created_at": created_at}


def list_plans(user_id: str | None = None) -> list[dict]:
    with _conn() as c:
        if user_id:
            rows = c.execute(
                "SELECT id, name, destination, created_at FROM saved_plans WHERE user_id=? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT id, name, destination, created_at FROM saved_plans ORDER BY created_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def get_plan(plan_id: str) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM saved_plans WHERE id = ?", (plan_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["plan_data"] = json.loads(d["plan_data"])
    return d


def delete_plan(plan_id: str) -> bool:
    with _conn() as c:
        affected = c.execute("DELETE FROM saved_plans WHERE id = ?", (plan_id,)).rowcount
    return affected > 0


# initialise on import
init_db()
