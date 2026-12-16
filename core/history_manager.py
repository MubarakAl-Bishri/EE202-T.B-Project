"""Store calculator results and errors in a small SQLite database."""

import json
import sqlite3
from pathlib import Path


class HistoryManager:
    """Save and retrieve calculation history for the current application user."""

    def __init__(self, database_path: str | Path | None = None) -> None:
        if database_path is None:
            database_path = (
                Path.home() / ".ee202_scientific_calculator" / "history.sqlite3"
            )
        self._database_path = str(database_path)
        if self._database_path != ":memory:":
            Path(self._database_path).parent.mkdir(parents=True, exist_ok=True)

        self._connection = sqlite3.connect(self._database_path)
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                expression TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                action TEXT NOT NULL DEFAULT 'Expression evaluation',
                context TEXT NOT NULL DEFAULT '{}'
            )
            """
        )
        columns = {
            row[1] for row in self._connection.execute("PRAGMA table_info(history)")
        }
        if "action" not in columns:
            self._connection.execute(
                """
                ALTER TABLE history ADD COLUMN action TEXT NOT NULL
                DEFAULT 'Expression evaluation'
                """
            )
        if "context" not in columns:
            self._connection.execute(
                """
                ALTER TABLE history ADD COLUMN context TEXT NOT NULL DEFAULT '{}'
                """
            )
        self._connection.commit()

    def add_calculation(
        self,
        expression: str,
        result: str,
        *,
        action: str = "Expression evaluation",
        context: dict[str, object] | None = None,
    ) -> None:
        """Record one successful calculation."""
        self._add_entry("Calculation", expression, result, action, context)

    def add_error(
        self,
        expression: str,
        message: str,
        *,
        action: str = "Expression evaluation",
        context: dict[str, object] | None = None,
    ) -> None:
        """Record one failed calculation and its displayed error."""
        self._add_entry("Error", expression, message, action, context)

    def _add_entry(
        self,
        kind: str,
        expression: str,
        details: str,
        action: str,
        context: dict[str, object] | None,
    ) -> None:
        self._connection.execute(
            """
            INSERT INTO history (kind, expression, details, action, context)
            VALUES (?, ?, ?, ?, ?)
            """,
            (kind, expression, details, action, json.dumps(context or {})),
        )
        self._connection.commit()

    def get_entries(self) -> list[tuple[str, str, str, str, str, str]]:
        """Return newest-first entries with action and replay context."""
        cursor = self._connection.execute(
            """
            SELECT kind, expression, details, created_at, action, context
            FROM history
            ORDER BY id DESC
            """
        )
        return cursor.fetchall()

    def close(self) -> None:
        """Close the SQLite connection when the application exits."""
        self._connection.close()
