"""Operation history in PostgreSQL (psycopg 3): table creation, insert, select, statistics, clearing.

"""

import psycopg

from config import DB_PARAMS

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS operations (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name       TEXT        NOT NULL,
    operation_type  TEXT        NOT NULL,
    file_size_bytes BIGINT      NOT NULL,
    algorithm       TEXT        NOT NULL DEFAULT 'AES-192-CTR',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    duration_ms     INTEGER     NOT NULL,
    status          TEXT        NOT NULL,
    error_message   TEXT
)
"""

STATISTICS_SQL = """
SELECT
    COUNT(*),
    COUNT(*) FILTER (WHERE operation_type = 'encrypt' AND status = 'success'),
    COUNT(*) FILTER (WHERE operation_type = 'decrypt' AND status = 'success'),
    COUNT(*) FILTER (WHERE status = 'error'),
    COALESCE(SUM(file_size_bytes) FILTER (WHERE status = 'success'), 0),
    AVG(duration_ms) FILTER (WHERE status = 'success')
FROM operations
"""


def init_db() -> None:
    """Creates the table if it does not exist yet."""
    with psycopg.connect(**DB_PARAMS) as conn:
        conn.execute(CREATE_TABLE_SQL)


def add_operation(file_name: str, operation_type: str, file_size: int, duration_ms: int,
                  status: str, error_message: str | None = None) -> None:
    with psycopg.connect(**DB_PARAMS) as conn:
        conn.execute(
            "INSERT INTO operations (file_name, operation_type, file_size_bytes, duration_ms, status, error_message)"
            " VALUES (%s, %s, %s, %s, %s, %s)",
            (file_name, operation_type, file_size, duration_ms, status, error_message),
        )


def get_history(operation_type: str | None = None, newest_first: bool = True) -> list[tuple]:
    """Last 1000 records: (created_at, file_name, operation_type, file_size_bytes, duration_ms, status).
    """
    query = "SELECT created_at, file_name, operation_type, file_size_bytes, duration_ms, status FROM operations"
    params: tuple = ()
    if operation_type is not None:
        query += " WHERE operation_type = %s"
        params = (operation_type,)
    query += " ORDER BY created_at " + ("DESC" if newest_first else "ASC") + " LIMIT 1000"
    with psycopg.connect(**DB_PARAMS) as conn:
        return conn.execute(query, params).fetchall()


def get_statistics() -> tuple:
    """(total, successful encryptions, successful decryptions, errors, bytes, average duration in ms or None)."""
    with psycopg.connect(**DB_PARAMS) as conn:
        return conn.execute(STATISTICS_SQL).fetchone()


def clear_history() -> None:
    with psycopg.connect(**DB_PARAMS) as conn:
        conn.execute("DELETE FROM operations")
