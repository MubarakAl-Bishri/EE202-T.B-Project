"""Store calculator results and errors in a small SQLite database."""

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
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self._connection.commit()

    def add_calculation(self, expression: str, result: str) -> None:
        """Record one successful calculation."""
        self._add_entry("Calculation", expression, result)

    def add_error(self, expression: str, message: str) -> None:
        """Record one failed calculation and its displayed error."""
        self._add_entry("Error", expression, message)

    def _add_entry(self, kind: str, expression: str, details: str) -> None:
        self._connection.execute(
            "INSERT INTO history (kind, expression, details) VALUES (?, ?, ?)",
            (kind, expression, details),
        )
        self._connection.commit()

    def get_entries(self) -> list[tuple[str, str, str, str]]:
        """Return history newest first as kind, expression, details, timestamp."""
        cursor = self._connection.execute(
            """
            SELECT kind, expression, details, created_at
            FROM history
            ORDER BY id DESC
            """
        )
        return cursor.fetchall()

    def close(self) -> None:
        """Close the SQLite connection when the application exits."""
        self._connection.close()
