"""Database models and helpers for the Jobs module."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import sqlite_utils

STAGES = ("outreach", "applied", "screen", "onsite", "offer", "rejected", "ghosted")

MIGRATION_SQL = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    company TEXT NOT NULL,
    role TEXT NOT NULL,
    stage TEXT NOT NULL CHECK(stage IN ('outreach','applied','screen','onsite','offer','rejected','ghosted')),
    contact TEXT DEFAULT '',
    url TEXT DEFAULT '',
    last_action TEXT DEFAULT '',
    last_action_date DATE,
    notes TEXT DEFAULT '',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


def run_migrations(db: sqlite_utils.Database) -> None:
    db.execute(MIGRATION_SQL)


def _rows_to_dicts(db: sqlite_utils.Database, rows: list[Any]) -> list[dict[str, Any]]:
    cols = [desc[0] for desc in db.execute("SELECT * FROM jobs LIMIT 0").description]
    return [dict(zip(cols, row)) for row in rows]


def get_all(db: sqlite_utils.Database) -> list[dict[str, Any]]:
    rows = db.execute("SELECT * FROM jobs ORDER BY updated_at DESC").fetchall()
    return _rows_to_dicts(db, rows)


def get_by_stage(db: sqlite_utils.Database, stage: str) -> list[dict[str, Any]]:
    rows = db.execute(
        "SELECT * FROM jobs WHERE stage = ? ORDER BY updated_at DESC", [stage]
    ).fetchall()
    return _rows_to_dicts(db, rows)


def create(
    db: sqlite_utils.Database,
    company: str,
    role: str,
    stage: str = "outreach",
    **kwargs: Any,
) -> dict[str, Any]:
    now = datetime.now().isoformat()
    row: dict[str, Any] = {
        "company": company,
        "role": role,
        "stage": stage,
        "contact": kwargs.get("contact", ""),
        "url": kwargs.get("url", ""),
        "last_action": kwargs.get("last_action", ""),
        "last_action_date": kwargs.get("last_action_date"),
        "notes": kwargs.get("notes", ""),
        "created_at": now,
        "updated_at": now,
    }
    db["jobs"].insert(row)
    row_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    return get_by_id(db, row_id)


def get_by_id(db: sqlite_utils.Database, id: int) -> dict[str, Any]:
    row = db.execute("SELECT * FROM jobs WHERE id = ?", [id]).fetchone()
    if row is None:
        raise KeyError(f"Job {id} not found")
    cols = [desc[0] for desc in db.execute("SELECT * FROM jobs LIMIT 0").description]
    return dict(zip(cols, row))


def update(db: sqlite_utils.Database, id: int, **kwargs: Any) -> dict[str, Any]:
    kwargs["updated_at"] = datetime.now().isoformat()
    db["jobs"].update(id, kwargs)
    return get_by_id(db, id)


def delete(db: sqlite_utils.Database, id: int) -> None:
    db.execute("DELETE FROM jobs WHERE id = ?", [id])


def stage_counts(db: sqlite_utils.Database) -> dict[str, int]:
    rows = db.execute(
        "SELECT stage, COUNT(*) FROM jobs GROUP BY stage"
    ).fetchall()
    counts: dict[str, int] = {s: 0 for s in STAGES}
    for stage, count in rows:
        counts[stage] = count
    return counts
