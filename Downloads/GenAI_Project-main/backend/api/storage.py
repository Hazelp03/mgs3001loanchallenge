"""SQLite persistence for saved travel plans."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import os
_data_dir = Path(os.getenv("DATA_DIR", str(Path(__file__).resolve().parent.parent / "data")))
DB_PATH = _data_dir / "saved_plans.db"


@contextmanager
def _conn() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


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
        c.execute("""
            CREATE TABLE IF NOT EXISTS analytics_events (
                id         TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                event      TEXT NOT NULL,
                session_id TEXT,
                city       TEXT,
                properties TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS uat_responses (
                id           TEXT PRIMARY KEY,
                created_at   TEXT NOT NULL,
                city         TEXT NOT NULL,
                trip_days    INTEGER NOT NULL,
                budget_eur   REAL NOT NULL,
                satisfaction INTEGER NOT NULL,
                usability    TEXT NOT NULL,
                ai_quality   INTEGER NOT NULL
            )
        """)


# ── user helpers ──────────────────────────────────────────────────────────────

def create_user(email: str, name: str, password_hash: str) -> dict:
    user_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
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

def save_plan(name: str, destination: str, plan_data: dict, user_id: str) -> dict:
    plan_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with _conn() as c:
        c.execute(
            "INSERT INTO saved_plans (id, name, destination, created_at, plan_data, user_id) VALUES (?,?,?,?,?,?)",
            (plan_id, name, destination, created_at, json.dumps(plan_data), user_id),
        )
    return {"id": plan_id, "name": name, "destination": destination, "created_at": created_at}


def list_plans(user_id: str) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT id, name, destination, created_at FROM saved_plans WHERE user_id=? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_plan(plan_id: str, user_id: str) -> dict | None:
    """Fetch a plan only when it belongs to the authenticated user."""
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM saved_plans WHERE id = ? AND user_id = ?", (plan_id, user_id)
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["plan_data"] = json.loads(d["plan_data"])
    return d


def delete_plan(plan_id: str, user_id: str) -> bool:
    """Delete a plan only when it belongs to the authenticated user."""
    with _conn() as c:
        affected = c.execute(
            "DELETE FROM saved_plans WHERE id = ? AND user_id = ?", (plan_id, user_id)
        ).rowcount
    return affected > 0


# ── Analytics helpers ─────────────────────────────────────────────────────────

def save_event(event: str, session_id: str | None, city: str | None, properties: dict) -> None:
    event_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with _conn() as c:
        c.execute(
            "INSERT INTO analytics_events (id, created_at, event, session_id, city, properties) VALUES (?,?,?,?,?,?)",
            (event_id, created_at, event, session_id, city, json.dumps(properties)),
        )


def get_funnel_summary() -> dict:
    with _conn() as c:
        def count(ev: str) -> int:
            return c.execute("SELECT COUNT(*) FROM analytics_events WHERE event=?", (ev,)).fetchone()[0]

        def avg_prop(ev: str, prop: str) -> float | None:
            rows = c.execute("SELECT properties FROM analytics_events WHERE event=?", (ev,)).fetchall()
            vals = []
            for r in rows:
                try:
                    v = json.loads(r[0] or "{}").get(prop)
                    if v is not None:
                        vals.append(v)
                except Exception:
                    pass
            return round(sum(vals) / len(vals), 1) if vals else None

        def count_unique_sessions(ev: str) -> int:
            return c.execute(
                "SELECT COUNT(DISTINCT session_id) FROM analytics_events WHERE event=?", (ev,)
            ).fetchone()[0]

        planner_views    = count("planner_view")
        form_submits     = count("form_submit")
        gen_success      = count("generation_success")
        gen_error        = count("generation_error")
        result_views     = count("result_view")
        card_assists     = count("card_assist_open")
        route_clicks     = count("view_route_click")
        # deduplicate by session so rate stays ≤ 100%
        takeaway_sessions = count_unique_sessions("export_pdf") + count_unique_sessions("save_plan_success")
        exports          = count("export_pdf")
        saves            = count("save_plan_success")

        def rate(num: int, den: int) -> str:
            return f"{round(num / den * 100)}%" if den else "—"

    return {
        "funnel": {
            "planner_view":            planner_views,
            "form_submit":             form_submits,
            "form_submit_rate":        rate(form_submits, planner_views),
            "generation_success":      gen_success,
            "generation_error":        gen_error,
            "api_success_rate":        rate(gen_success, form_submits),
            "avg_latency_ms":          avg_prop("generation_success", "latency_ms"),
            "result_view":             result_views,
            "card_assist_open":        card_assists,
            "card_assist_rate":        rate(card_assists, result_views),
            "view_route_click":        route_clicks,
            "view_route_rate":         rate(route_clicks, result_views),
            "export_pdf":              exports,
            "save_plan":               saves,
            "plan_takeaway_rate":      rate(takeaway_sessions, result_views),
            "avg_time_on_page_s":      avg_prop("time_on_page", "seconds"),
            "avg_budget_accuracy":     avg_prop("generation_success", "budget_accuracy"),
        }
    }


# ── UAT helpers ───────────────────────────────────────────────────────────────

def save_uat_response(city: str, trip_days: int, budget_eur: float,
                      satisfaction: int, usability: str, ai_quality: int) -> dict:
    resp_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with _conn() as c:
        c.execute(
            "INSERT INTO uat_responses (id, created_at, city, trip_days, budget_eur, satisfaction, usability, ai_quality) VALUES (?,?,?,?,?,?,?,?)",
            (resp_id, created_at, city, trip_days, budget_eur, satisfaction, usability, ai_quality),
        )
    return {"id": resp_id, "created_at": created_at}


def list_uat_responses() -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM uat_responses ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# initialise on import
init_db()
