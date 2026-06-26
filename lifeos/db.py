"""Database connection management for LifeOS."""

from __future__ import annotations

import os
import threading
from pathlib import Path

import sqlite_utils

DEFAULT_DB_PATH = Path.home() / ".local" / "share" / "lifeos" / "lifeos.db"
FALLBACK_DB_PATH = Path("/tmp") / "lifeos" / "lifeos.db"

_local = threading.local()


def _candidate_paths() -> list[Path]:
    override = os.environ.get("LIFEOS_DB_PATH")
    if override:
        return [Path(override).expanduser()]
    return [DEFAULT_DB_PATH, FALLBACK_DB_PATH]


def get_connection() -> sqlite_utils.Database:
    """Return a thread-local cached Database connection with WAL mode enabled."""
    if not hasattr(_local, "db") or _local.db is None:
        last_error: Exception | None = None
        for db_path in _candidate_paths():
            try:
                db_path.parent.mkdir(parents=True, exist_ok=True)
                db = sqlite_utils.Database(db_path)
                db.execute("PRAGMA journal_mode=WAL")
                _local.db = db
                break
            except Exception as exc:  # pragma: no cover - dependent on local filesystem rules
                last_error = exc
        if not hasattr(_local, "db") or _local.db is None:
            assert last_error is not None
            raise last_error
    return _local.db
