"""Database connection management for LifeOS."""

from __future__ import annotations

import threading
from pathlib import Path

import sqlite_utils

DB_PATH = Path.home() / ".local" / "share" / "lifeos" / "lifeos.db"

_local = threading.local()


def get_connection() -> sqlite_utils.Database:
    """Return a thread-local cached Database connection with WAL mode enabled."""
    if not hasattr(_local, "db") or _local.db is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite_utils.Database(DB_PATH)
        db.execute("PRAGMA journal_mode=WAL")
        _local.db = db
    return _local.db
