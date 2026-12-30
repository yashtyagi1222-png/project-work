"""Integration tests for the CLI entry point."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.cli import main


class TestCLI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = str(Path(self._tmp.name) / "tasks.json")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self, *args: str) -> tuple[int, str]:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(["--store", self.store, *args])
        return code, buffer.getvalue()

    def test_add_list_edit_done_search_stats_clear(self) -> None:
        code, out = self._run("add", "Prepare slides", "--priority", "high")
        self.assertEqual(code, 0)
        self.assertIn("Added #1 (high): Prepare slides", out)

        code, out = self._run("add", "Send invite", "--priority", "low")
        self.assertEqual(code, 0)

        code, out = self._run("list", "--priority", "high")
        self.assertEqual(code, 0)
        self.assertIn("Prepare slides", out)
        self.assertNotIn("Send invite", out)

        code, out = self._run("edit", "2", "--title", "Send final invite", "--priority", "medium")
        self.assertEqual(code, 0)
        self.assertIn("Updated #2 (medium): Send final invite", out)

        code, out = self._run("search", "final")
        self.assertEqual(code, 0)
        self.assertIn("Send final invite", out)

        code, out = self._run("done", "1")
        self.assertEqual(code, 0)

        code, out = self._run("stats")
        self.assertEqual(code, 0)
        self.assertIn("Total: 2", out)
        self.assertIn("Completed: 1", out)
        self.assertIn("Pending: 1", out)

        code, out = self._run("clear")
        self.assertEqual(code, 0)
        self.assertIn("Cleared 1 completed task(s).", out)

    def test_missing_task_and_empty_edit_return_nonzero(self) -> None:
        code, out = self._run("done", "99")
        self.assertEqual(code, 1)
        self.assertIn("not found", out)

        code, out = self._run("edit", "1")
        self.assertEqual(code, 1)
        self.assertIn("--title", out)


if __name__ == "__main__":
    unittest.main()
