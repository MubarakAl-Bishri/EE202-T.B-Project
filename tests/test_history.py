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


if __name__ == "__main__":
    unittest.main()
