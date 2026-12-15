from contextlib import contextmanager
from pathlib import Path
import sqlite3


@contextmanager
def write_transaction(connection):
    """Serialize writers and roll back database metadata on failure."""
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def migrate(connection):
    with write_transaction(connection):
        connection.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        applied = {row[0] for row in connection.execute(
            "SELECT version FROM schema_migrations"
        )}
        for path in sorted(Path(__file__).parent.glob("[0-9][0-9][0-9]_*.sql")):
            version = int(path.name.split("_", 1)[0])
            if version in applied:
                continue
            # executescript commits an existing transaction. Execute one
            # complete statement at a time to keep DDL and the ledger atomic.
            statement = ""
            for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    connection.execute(statement)
                    statement = ""
            if statement.strip():
                raise ValueError(f"Incomplete migration {version}")
            connection.execute(
                "INSERT INTO schema_migrations(version) VALUES (?)", (version,)
            )
            applied.add(version)
