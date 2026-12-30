"""Unit tests for read-only HTTP dashboard routes in src/web.py."""

import json
import tempfile
import unittest
from pathlib import Path

from src.task_manager import TaskManager
from src.web import handle_api_request, render_dashboard_html


class TestWeb(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.manager = TaskManager(Path(self._tmp.name) / "tasks.json")
        self.manager.add("<Task One>", priority="high", project="web")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dashboard_escapes_html(self) -> None:
        page = render_dashboard_html(self.manager)
        self.assertNotIn("<Task One>", page)
        self.assertIn("&lt;Task One&gt;", page)

    def test_api_routes(self) -> None:
        status, ctype, body = handle_api_request(self.manager, "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)

        status, ctype, body = handle_api_request(self.manager, "/api/tasks")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)), 1)

        status, ctype, body = handle_api_request(self.manager, "/api/report")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["total"], 1)

        status, _, _ = handle_api_request(self.manager, "/unknown")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
