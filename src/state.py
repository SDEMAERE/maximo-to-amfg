import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger


_TABLE = "sync_state"
_KEY   = "last_sync"


class StateStore:
    """Persists the last successful sync timestamp in a local SQLite database.

    The database file lives on a PersistentVolumeClaim mounted at /data so it
    survives pod restarts and daily CronJob re-runs.
    """

    def __init__(self, db_path: str):
        self._path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._connect() as conn:
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS {_TABLE} (key TEXT PRIMARY KEY, value TEXT)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    def get_last_sync(self) -> str | None:
        """Return the ISO-8601 UTC timestamp of the last successful sync, or None."""
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT value FROM {_TABLE} WHERE key = ?", (_KEY,)
            ).fetchone()
        if row:
            logger.debug(f"Last sync timestamp: {row[0]}")
            return row[0]
        logger.debug("No previous sync timestamp found — full fetch will run")
        return None

    def set_last_sync(self, ts: str | None = None) -> str:
        """Persist a sync timestamp. Defaults to the current UTC time."""
        ts = ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        with self._connect() as conn:
            conn.execute(
                f"INSERT OR REPLACE INTO {_TABLE} (key, value) VALUES (?, ?)",
                (_KEY, ts),
            )
        logger.debug(f"Saved sync timestamp: {ts}")
        return ts
