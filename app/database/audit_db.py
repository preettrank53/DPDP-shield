import os
from pathlib import Path
import sqlite3

DEFAULT_AUDIT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "dpdp_audit.db"


def get_audit_db_path(db_path: Path | str | None = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    env_path = os.getenv("DPDP_AUDIT_DB_PATH", "").strip()
    if env_path:
        return Path(env_path)
    return DEFAULT_AUDIT_DB_PATH


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    resolved = get_audit_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved), timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_audit_db(db_path: Path | str | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL UNIQUE,
                domain TEXT NOT NULL,
                provider TEXT NOT NULL,
                detection_count INTEGER NOT NULL,
                response_detection_count INTEGER NOT NULL DEFAULT 0,
                request_status TEXT NOT NULL,
                error_category TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(audit_events)").fetchall()
        }
        if "response_detection_count" not in columns:
            conn.execute(
                "ALTER TABLE audit_events ADD COLUMN response_detection_count INTEGER NOT NULL DEFAULT 0"
            )
        conn.commit()
