import sqlite3
import tempfile
import unittest
from pathlib import Path

from core.history_manager import HistoryManager


class HistoryManagerTests(unittest.TestCase):
    def test_saves_calculations_and_errors_newest_first(self) -> None:
        history = HistoryManager(":memory:")
        try:
            history.add_calculation("1 + 1", "2")
            history.add_error("1 / 0", "Cannot divide by zero.")

            entries = history.get_entries()

            self.assertEqual(
                [(entry[0], entry[1], entry[2]) for entry in entries],
                [
                    ("Error", "1 / 0", "Cannot divide by zero."),
                    ("Calculation", "1 + 1", "2"),
                ],
            )
            self.assertTrue(all(entry[3] for entry in entries))
        finally:
            history.close()

    def test_entries_remain_available_after_reopening_the_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "history.sqlite3"
            history = HistoryManager(database_path)
            history.add_calculation("2 * 3", "6")
            history.close()

            reopened_history = HistoryManager(database_path)
            try:
                self.assertEqual(reopened_history.get_entries()[0][1:3], ("2 * 3", "6"))
            finally:
                reopened_history.close()

    def test_action_and_replay_context_are_saved(self) -> None:
        history = HistoryManager(":memory:")
        try:
            history.add_calculation(
                "x^4",
                "12*x^2",
                action="Differentiation",
                context={"operation": "differentiate", "order": 2},
            )

            entry = history.get_entries()[0]

            self.assertEqual(entry[4], "Differentiation")
            self.assertEqual(entry[5], '{"operation": "differentiate", "order": 2}')
        finally:
            history.close()

    def test_migrates_existing_history_tables(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "history.sqlite3"
            connection = sqlite3.connect(database_path)
            connection.execute(
                """
                CREATE TABLE history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    expression TEXT NOT NULL,
                    details TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                "INSERT INTO history (kind, expression, details) VALUES (?, ?, ?)",
                ("Calculation", "2 + 2", "4"),
            )
            connection.commit()
            connection.close()

            history = HistoryManager(database_path)
            try:
                entry = history.get_entries()[0]
                self.assertEqual(entry[4], "Expression evaluation")
                self.assertEqual(entry[5], "{}")
            finally:
                history.close()


if __name__ == "__main__":
    unittest.main()
