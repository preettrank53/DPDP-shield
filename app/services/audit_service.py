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
    response_detection_count: int = 0,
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
                    response_detection_count,
                    request_status,
                    error_category,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request_id,
                    domain,
                    provider,
                    detection_count,
                    response_detection_count,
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
    offset: int = 0,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    try:
        init_audit_db(db_path)
        with get_connection(db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, request_id, domain, provider, detection_count,
                       response_detection_count, request_status, error_category, created_at
                FROM audit_events
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise AuditLogError("Unable to read audit events.") from exc


def delete_audit_event(
    request_id: str,
    db_path: Path | str | None = None,
) -> bool:
    try:
        init_audit_db(db_path)
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                DELETE FROM audit_events
                WHERE request_id = ?
                """,
                (request_id,),
            )
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as exc:
        raise AuditLogError("Unable to delete audit event.") from exc
