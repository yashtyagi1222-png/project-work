"""Unit tests for task export and import helpers."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from src.io_utils import (
    export_csv,
    export_html,
    export_ics,
    export_json,
    export_markdown,
    export_org,
    export_tsv,
    import_csv,
    import_json,
)
from src.task_manager import TaskManager


class TestIOUtils(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.manager = TaskManager(self.base / "tasks.json")
        t1 = self.manager.add(
            "Ship v0.4.0",
            priority="high",
            due_date="2026-12-31",
            tags=["release", "cli"],
            notes="Final check",
        )
        self.manager.complete(t1.id)
        self.manager.archive(t1.id)
        self.manager.add("Write docs", priority="low", tags=["docs"])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_export_and_import_json(self) -> None:
        out = self.base / "backup.json"
        exported = export_json(self.manager.list_tasks(include_archived=True), out)
        self.assertEqual(exported, 2)

        target = TaskManager(self.base / "restored.json")
        imported = import_json(target, out)
        self.assertEqual(imported, 2)
        restored = target.list_tasks(include_archived=True)
        self.assertEqual(restored[0].title, "Ship v0.4.0")
        self.assertTrue(restored[0].done)
        self.assertTrue(restored[0].archived)
        self.assertEqual(restored[0].notes, "Final check")
        self.assertEqual(restored[0].tags, ["release", "cli"])
        self.assertEqual(restored[1].due_date, None)

    def test_export_and_import_csv(self) -> None:
        out = self.base / "tasks.csv"
        exported = export_csv(self.manager.list_tasks(include_archived=True), out)
        self.assertEqual(exported, 2)
        with out.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["tags"], "release,cli")
        self.assertEqual(rows[0]["due_date"], "2026-12-31")
        self.assertEqual(rows[0]["notes"], "Final check")

        target = TaskManager(self.base / "from_csv.json")
        self.assertEqual(import_csv(target, out), 2)
        restored = target.list_tasks(include_archived=True)
        self.assertTrue(restored[0].archived)
        self.assertEqual(restored[0].notes, "Final check")

    def test_export_markdown_and_import_subtasks_recurrence(self) -> None:
        rec = self.manager.add("Weekly sync", due_date="2026-12-01", recurrence="weekly")
        self.manager.add_subtask(rec.id, "Prepare agenda")
        self.manager.set_subtask_done(rec.id, 1, done=True)

        md_out = self.base / "tasks.md"
        count = export_markdown(self.manager.list_tasks(), md_out)
        self.assertEqual(count, 2)
        content = md_out.read_text(encoding="utf-8")
        self.assertIn("every:weekly", content)
        self.assertIn("[x] Prepare agenda", content)

        json_out = self.base / "rec.json"
        export_json([rec], json_out)
        target = TaskManager(self.base / "rec_restored.json")
        import_json(target, json_out)
        restored = target.list_tasks()[0]
        self.assertEqual(restored.recurrence, "weekly")
        self.assertEqual(len(restored.subtasks), 1)
        self.assertTrue(restored.subtasks[0].done)

    def test_export_html_escapes_and_csv_preserves_time(self) -> None:
        task = self.manager.add("<script>alert(1)</script>", estimate_minutes=45)
        self.manager.log_time(task.id, 20)

        html_out = self.base / "report.html"
        self.assertEqual(export_html([task], html_out), 1)
        rendered = html_out.read_text(encoding="utf-8")
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("20m / 45m", rendered)

        csv_out = self.base / "time.csv"
        export_csv([task], csv_out)
        restored_mgr = TaskManager(self.base / "time_restored.json")
        import_csv(restored_mgr, csv_out)
        restored = restored_mgr.list_tasks()[0]
        self.assertEqual(restored.estimate_minutes, 45)
        self.assertEqual(restored.logged_minutes, 20)

    def test_import_rejects_invalid_shape(self) -> None:
        bad = self.base / "bad.json"
        bad.write_text(json.dumps({"not": "a list"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            import_json(self.manager, bad)

        bad_csv = self.base / "bad.csv"
        bad_csv.write_text("name,priority\nfoo,high\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            import_csv(self.manager, bad_csv)

    def test_project_and_blocker_roundtrip(self) -> None:
        mgr = TaskManager(self.base / "deps_src.json")
        a = mgr.add("Schema", project="backend")
        b = mgr.add("Endpoint", project="backend")
        mgr.add_blocker(b.id, a.id)

        json_out = self.base / "deps.json"
        export_json(mgr.list_tasks(), json_out)
        from_json = TaskManager(self.base / "deps_json.json")
        from_json.add("Unrelated")
        import_json(from_json, json_out)
        imported_b = [t for t in from_json.list_tasks() if t.title == "Endpoint"][0]
        imported_a = [t for t in from_json.list_tasks() if t.title == "Schema"][0]
        self.assertEqual(imported_b.project, "backend")
        self.assertEqual(imported_b.blocked_by, [imported_a.id])

        csv_out = self.base / "deps.csv"
        export_csv(mgr.list_tasks(), csv_out)
        from_csv = TaskManager(self.base / "deps_csv.json")
        import_csv(from_csv, csv_out)
        csv_b = [t for t in from_csv.list_tasks() if t.title == "Endpoint"][0]
        csv_a = [t for t in from_csv.list_tasks() if t.title == "Schema"][0]
        self.assertEqual(csv_b.project, "backend")
        self.assertEqual(csv_b.blocked_by, [csv_a.id])

    def test_tsv_org_and_ics_exports(self) -> None:
        tasks = self.manager.list_tasks(include_archived=True)
        tsv_out = self.base / "tasks.tsv"
        org_out = self.base / "tasks.org"
        ics_out = self.base / "tasks.ics"

        self.assertEqual(export_tsv(tasks, tsv_out), 2)
        self.assertIn("\t", tsv_out.read_text(encoding="utf-8"))

        self.assertEqual(export_org(tasks, org_out), 2)
        org_text = org_out.read_text(encoding="utf-8")
        self.assertIn("* DONE [#H] Ship v0.4.0", org_text)
        self.assertIn("DEADLINE: <2026-12-31>", org_text)

        self.assertEqual(export_ics(tasks, ics_out), 1)
        ics_text = ics_out.read_text(encoding="utf-8")
        self.assertIn("BEGIN:VEVENT", ics_text)
        self.assertIn("DTSTART;VALUE=DATE:20261231", ics_text)


if __name__ == "__main__":
    unittest.main()
