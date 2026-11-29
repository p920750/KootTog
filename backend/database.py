"""KootTog Database Access Layer.

Provides local SQLite storage for feature flags and audit logs using Python's
built-in sqlite3 module. Creates and manages 'koottog.db' with clean CRUD,
audit tracking, multivariate options, and log management functions.
"""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
from typing import Generator, List, Optional, Dict, Any

# Resolve default database file path to 'koottog.db' at project root
DEFAULT_DB_PATH = os.getenv(
    "KOOTTOG_DB_PATH",
    str(Path(__file__).resolve().parent.parent / "koottog.db"),
)


@contextmanager
def get_connection(db_path: Optional[str] = None) -> Generator[sqlite3.Connection, None, None]:
    """Provide a transactional SQLite database connection with row factory enabled.

    Args:
        db_path: Optional override path for the database file.

    Yields:
        sqlite3.Connection: Active database connection with sqlite3.Row factory.
    """
    target_path = db_path or DEFAULT_DB_PATH

    # Ensure parent directory exists
    parent_dir = Path(target_path).parent
    parent_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[str] = None) -> None:
    """Initialize database tables and indexes if they do not already exist.

    Creates:
      - flags: stores feature flag state, value, and multivariate variants
      - audit_logs: tracks historical changes, syncs, and toggle actions

    Also performs safe schema migration for existing databases to ensure the
    'variants_json' column is present.

    Args:
        db_path: Optional override path for the database file.
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()

        # Feature flags table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS flags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                value TEXT,
                enabled INTEGER NOT NULL DEFAULT 0,
                is_multivariate INTEGER NOT NULL DEFAULT 0,
                variants_json TEXT NOT NULL DEFAULT '[]',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # Audit logs table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                flag_name TEXT NOT NULL,
                details TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # Idempotent column migration: add variants_json if missing from older schemas
        cursor.execute("PRAGMA table_info(flags);")
        columns = [col["name"] for col in cursor.fetchall()]
        if "variants_json" not in columns:
            cursor.execute("ALTER TABLE flags ADD COLUMN variants_json TEXT NOT NULL DEFAULT '[]';")

        # Indexes for fast lookup
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_flags_name ON flags(name);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_flag_name ON audit_logs(flag_name);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);")


def get_all_flags(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve all feature flags from the database.

    Args:
        db_path: Optional override path for the database file.

    Returns:
        List[Dict[str, Any]]: List of dictionary representations of all flags.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, name, value, enabled, is_multivariate, variants_json, updated_at
            FROM flags
            ORDER BY name ASC;
            """
        )
        rows = cursor.fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "value": row["value"],
                "enabled": bool(row["enabled"]),
                "is_multivariate": bool(row["is_multivariate"]),
                "variants_json": row["variants_json"] or "[]",
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]


def get_flag_by_name(name: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieve a single feature flag by its unique name.

    Args:
        name: Unique name of the flag.
        db_path: Optional override path for the database file.

    Returns:
        Optional[Dict[str, Any]]: Flag dictionary or None if not found.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, name, value, enabled, is_multivariate, variants_json, updated_at
            FROM flags
            WHERE name = ?;
            """,
            (name,),
        )
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "value": row["value"],
            "enabled": bool(row["enabled"]),
            "is_multivariate": bool(row["is_multivariate"]),
            "variants_json": row["variants_json"] or "[]",
            "updated_at": row["updated_at"],
        }


def upsert_flag(
    name: str,
    value: Optional[str] = None,
    enabled: bool = False,
    is_multivariate: bool = False,
    variants_json: Optional[str] = "[]",
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Insert a new feature flag or update an existing flag if the name already exists.

    Args:
        name: Unique name of the flag.
        value: Optional string value or configuration payload.
        enabled: Boolean indicating if the flag is enabled.
        is_multivariate: Boolean indicating if flag uses multivariate variants.
        variants_json: JSON string of multivariate variant options.
        db_path: Optional override path for the database file.

    Returns:
        Dict[str, Any]: The upserted flag record.
    """
    init_db(db_path)
    int_enabled = 1 if enabled else 0
    int_multivariate = 1 if is_multivariate else 0
    clean_variants = variants_json if variants_json is not None else "[]"

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO flags (name, value, enabled, is_multivariate, variants_json, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(name) DO UPDATE SET
                value = excluded.value,
                enabled = excluded.enabled,
                is_multivariate = excluded.is_multivariate,
                variants_json = excluded.variants_json,
                updated_at = CURRENT_TIMESTAMP
            RETURNING id, name, value, enabled, is_multivariate, variants_json, updated_at;
            """,
            (name, value, int_enabled, int_multivariate, clean_variants),
        )
        row = cursor.fetchone()
        return {
            "id": row["id"],
            "name": row["name"],
            "value": row["value"],
            "enabled": bool(row["enabled"]),
            "is_multivariate": bool(row["is_multivariate"]),
            "variants_json": row["variants_json"] or "[]",
            "updated_at": row["updated_at"],
        }


def delete_flag(name: str, db_path: Optional[str] = None) -> bool:
    """Delete a feature flag by its unique name.

    Args:
        name: Name of the flag to delete.
        db_path: Optional override path for the database file.

    Returns:
        bool: True if a flag was found and deleted, False otherwise.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM flags WHERE name = ?;", (name,))
        return cursor.rowcount > 0


def add_audit_log(
    action: str,
    flag_name: str,
    details: str = "",
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Record an audit log entry for a flag event.

    Args:
        action: Action performed (e.g. 'CREATE', 'UPDATE', 'OVERRIDE', 'TOGGLE', 'DELETE', 'SYNC').
        flag_name: Target flag identifier.
        details: Optional description, diff, or context details.
        db_path: Optional override path for the database file.

    Returns:
        Dict[str, Any]: The created audit log entry.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO audit_logs (action, flag_name, details, timestamp)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            RETURNING id, action, flag_name, details, timestamp;
            """,
            (action, flag_name, details),
        )
        row = cursor.fetchone()
        return {
            "id": row["id"],
            "action": row["action"],
            "flag_name": row["flag_name"],
            "details": row["details"],
            "timestamp": row["timestamp"],
        }


def get_audit_logs(
    limit: int = 100,
    flag_name: Optional[str] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieve audit logs ordered by most recent first.

    Args:
        limit: Maximum number of log records to return (default 100).
        flag_name: Optional filter for a specific flag name.
        db_path: Optional override path for the database file.

    Returns:
        List[Dict[str, Any]]: List of audit log records.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        if flag_name:
            cursor.execute(
                """
                SELECT id, action, flag_name, details, timestamp
                FROM audit_logs
                WHERE flag_name = ?
                ORDER BY id DESC
                LIMIT ?;
                """,
                (flag_name, limit),
            )
        else:
            cursor.execute(
                """
                SELECT id, action, flag_name, details, timestamp
                FROM audit_logs
                ORDER BY id DESC
                LIMIT ?;
                """,
                (limit,),
            )
        rows = cursor.fetchall()
        return [
            {
                "id": row["id"],
                "action": row["action"],
                "flag_name": row["flag_name"],
                "details": row["details"],
                "timestamp": row["timestamp"],
            }
            for row in rows
        ]


def clear_audit_logs(db_path: Optional[str] = None) -> int:
    """Delete all records from the audit_logs table.

    Args:
        db_path: Optional override path for the database file.

    Returns:
        int: Number of deleted audit log records.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM audit_logs;")
        return cursor.rowcount


if __name__ == "__main__":
    print(f"Initializing database at: {DEFAULT_DB_PATH}")
    init_db()

    # Quick smoke test of functions
    print("\n--- Testing upsert_flag with variants_json ---")
    test_flag = upsert_flag(
        "dark_mode",
        "variant_v2",
        enabled=True,
        is_multivariate=True,
        variants_json=json.dumps([{"value": "v1", "weight": 50}, {"value": "v2", "weight": 50}]),
    )
    print("Upserted flag:", test_flag)

    print("\n--- Testing get_all_flags ---")
    flags = get_all_flags()
    print("All flags:", flags)

    print("\n--- Testing add_audit_log ---")
    log = add_audit_log("TOGGLE", "dark_mode", "Enabled dark mode v2 for testing")
    print("Added audit log:", log)

    print("\n--- Testing get_audit_logs ---")
    logs = get_audit_logs(limit=5)
    print("Recent logs:", logs)

    print("\n--- Testing clear_audit_logs ---")
    cleared = clear_audit_logs()
    print(f"Cleared {cleared} audit logs")

    print("\n--- Testing delete_flag ---")
    was_deleted = delete_flag("dark_mode")
    print(f"Flag 'dark_mode' deleted: {was_deleted}")

    print("\nDatabase smoke tests completed successfully!")
