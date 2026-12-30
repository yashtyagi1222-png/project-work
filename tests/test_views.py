"""Unit tests for saved filter presets in src/views.py."""

import tempfile
import unittest
from pathlib import Path

from src.views import delete_view, get_view, load_views, save_view


class TestViews(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.views_file = Path(self._tmp.name) / "views.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_save_get_list_delete_view(self) -> None:
        save_view(
            "Focus",
            pending=True,
            ready=True,
            priority="high",
            project="Backend",
            sort_by="due_date",
            path=self.views_file,
        )
        loaded = load_views(self.views_file)
        self.assertIn("focus", loaded)
        preset = get_view("FOCUS", path=self.views_file)
        self.assertFalse(preset["show_done"])
        self.assertTrue(preset["ready_only"])
        self.assertEqual(preset["project"], "backend")

        self.assertTrue(delete_view("focus", path=self.views_file))
        self.assertFalse(delete_view("focus", path=self.views_file))
        with self.assertRaises(ValueError):
            get_view("missing", path=self.views_file)


if __name__ == "__main__":
    unittest.main()
