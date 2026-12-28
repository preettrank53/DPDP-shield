from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any
from uuid import uuid4

from app.database.audit_db import get_connection, init_audit_db


class AuditLogError(Exception):
    pass


def record_audit_event(
    *,
    domain: str,
    provider: str,
    detection_count: int,
    request_status: str,
    error_category: str | None = None,
    db_path: Path | str | None = None,
) -> str:
    request_id = f"req_{uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()

    try:
        init_audit_db(db_path)
        with get_connection(db_path) as conn:
            conn.execute(
                """
                INSERT INTO audit_events (
                    request_id,
                    domain,
                    provider,
                    detection_count,
                    request_status,
                    error_category,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request_id,
                    domain,
                    provider,
                    detection_count,
                    request_status,
                    error_category,
                    created_at,
                ),
            )
            conn.commit()
    except sqlite3.Error as exc:
        raise AuditLogError("Unable to record audit event.") from exc

    return request_id


def list_audit_events(
    limit: int = 50,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    try:
        init_audit_db(db_path)
        with get_connection(db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, request_id, domain, provider, detection_count,
                       request_status, error_category, created_at
                FROM audit_events
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise AuditLogError("Unable to read audit events.") from exc
