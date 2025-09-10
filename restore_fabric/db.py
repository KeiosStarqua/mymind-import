from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone


_DEF_DB_NAME = "mymind_runs.db"
_ENV_DB_PATH = "MYMIND_DB_PATH"


def _project_root() -> Path:
    # restore_fabric package is at <root>/restore_fabric, so parents[1] is repo root
    return Path(__file__).resolve().parents[1]


def get_db_path() -> Path:
    """Return the SQLite database path.

    If environment variable MYMIND_DB_PATH is set, use it. Otherwise, default to
    a file named mymind_runs.db in the project root directory.
    """
    env = os.environ.get(_ENV_DB_PATH)
    if env:
        return Path(env)
    return _project_root() / _DEF_DB_NAME


def _ensure_dir(p: Path) -> None:
    if p.parent and not p.parent.exists():
        p.parent.mkdir(parents=True, exist_ok=True)


def init_db(db_path: Optional[Path] = None) -> None:
    """Create results table if it does not exist."""
    path = db_path or get_db_path()
    _ensure_dir(path)
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                url TEXT NOT NULL,
                source TEXT,
                method TEXT,
                status TEXT NOT NULL,
                message TEXT
            )
            """
        )
        conn.commit()


def log_result(
    url: str,
    *,
    status: str,
    method: str,
    source: Optional[str] = None,
    message: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    """Insert a single result row into the database.

    - status: 'ok' or 'failed'
    - method: 'browser' or 'direct'
    - source: 'fabric' | 'raindrop' | None
    """
    path = db_path or get_db_path()
    init_db(path)
    ts = datetime.now(timezone.utc).isoformat()
    try:
        with sqlite3.connect(path) as conn:
            conn.execute(
                "INSERT INTO results (ts, url, source, method, status, message) VALUES (?, ?, ?, ?, ?, ?)",
                (ts, url, source, method, status, message),
            )
            conn.commit()
    except Exception:
        # Swallow DB errors to not affect main flow
        pass


__all__ = ["get_db_path", "init_db", "log_result"]
