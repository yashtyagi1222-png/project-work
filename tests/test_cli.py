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

    def test_due_tags_sort_reopen_overdue_and_export_import(self) -> None:
        self._run("add", "Late task", "--priority", "high", "--due", "2026-01-10", "--tag", "ops")
        self._run("add", "Soon task", "--priority", "low", "--due", "2026-02-15", "--tag", "dev")

        code, out = self._run("list", "--tag", "ops", "--sort", "priority")
        self.assertEqual(code, 0)
        self.assertIn("due:2026-01-10", out)
        self.assertIn("#ops", out)
        self.assertNotIn("Soon task", out)

        code, out = self._run("overdue", "--as-of", "2026-03-01")
        self.assertEqual(code, 0)
        self.assertIn("Late task", out)
        self.assertIn("Soon task", out)

        self._run("done", "1")
        code, out = self._run("reopen", "1")
        self.assertEqual(code, 0)
        self.assertIn("Reopened #1", out)

        export_path = str(Path(self._tmp.name) / "out.json")
        csv_path = str(Path(self._tmp.name) / "out.csv")
        code, out = self._run("export", export_path)
        self.assertEqual(code, 0)
        self.assertIn("Exported 2 task(s)", out)

        code, out = self._run("export", csv_path, "--format", "csv")
        self.assertEqual(code, 0)
        self.assertIn("Exported 2 task(s)", out)

        other_store = str(Path(self._tmp.name) / "other.json")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", other_store, "import", export_path])
        self.assertEqual(code, 0)
        self.assertIn("Imported 2 task(s)", buf.getvalue())

    def test_invalid_due_date_and_corrupt_store_return_nonzero(self) -> None:
        err = io.StringIO()
        from contextlib import redirect_stderr

        with redirect_stderr(err):
            code = main(["--store", self.store, "add", "Bad date", "--due", "not-a-date"])
        self.assertEqual(code, 1)
        self.assertIn("YYYY-MM-DD", err.getvalue())

        corrupt = Path(self._tmp.name) / "corrupt.json"
        corrupt.write_text("{broken json", encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["--store", str(corrupt), "list"])
        self.assertEqual(code, 1)
        self.assertIn("invalid JSON", err.getvalue())

    def test_notes_due_before_archive_tags_show_json_and_csv_import(self) -> None:
        import json

        self._run(
            "add",
            "Draft proposal",
            "--priority",
            "high",
            "--due",
            "2026-04-10",
            "--tag",
            "biz",
            "--notes",
            "Include pricing table",
        )
        self._run(
            "add",
            "Later task",
            "--due",
            "2026-10-01",
            "--tag",
            "ops",
        )

        code, out = self._run("list", "--due-before", "2026-05-01", "--json")
        self.assertEqual(code, 0)
        parsed = json.loads(out)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["notes"], "Include pricing table")

        code, out = self._run("show", "1")
        self.assertEqual(code, 0)
        self.assertIn("Notes: Include pricing table", out)

        code, out = self._run("show", "1", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["id"], 1)

        code, out = self._run("tags")
        self.assertEqual(code, 0)
        self.assertIn("#biz: 1", out)

        self._run("done", "1")
        code, out = self._run("archive", "--completed")
        self.assertEqual(code, 0)
        self.assertIn("Archived 1 completed task(s).", out)

        code, out = self._run("list", "--archived")
        self.assertEqual(code, 0)
        self.assertIn("archived", out)

        code, out = self._run("unarchive", "1")
        self.assertEqual(code, 0)
        self.assertIn("Restored #1", out)

        code, out = self._run("stats", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["archived"], 0)

        csv_path = str(Path(self._tmp.name) / "tasks.csv")
        self._run("export", csv_path, "--format", "csv")
        other_store = str(Path(self._tmp.name) / "imported.json")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", other_store, "import", csv_path, "--format", "csv"])
        self.assertEqual(code, 0)
        self.assertIn("Imported 2 task(s)", buf.getvalue())

    def test_recur_subtask_dup_tag_markdown_and_config(self) -> None:
        import json

        cfg_path = Path(self._tmp.name) / "taskrc.json"
        cfg_store = str(Path(self._tmp.name) / "cfg_tasks.json")
        cfg_path.write_text(
            json.dumps({"store": cfg_store, "default_priority": "high", "default_sort": "due_date"}),
            encoding="utf-8",
        )

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--config", str(cfg_path), "add", "Weekly review", "--due", "2026-12-01", "--recur", "weekly"])
        self.assertEqual(code, 0)
        self.assertIn("(high): Weekly review", buf.getvalue())

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "subtask", "add", "1", "Collect metrics"])
        self.assertEqual(code, 0)

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "subtask", "done", "1", "1"])
        self.assertEqual(code, 0)

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "tag", "add", "1", "weekly"])
        self.assertEqual(code, 0)
        self.assertIn("weekly", buf.getvalue())

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "dup", "1"])
        self.assertEqual(code, 0)
        self.assertIn("#1 -> #2", buf.getvalue())

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "tag", "remove", "2", "weekly"])
        self.assertEqual(code, 0)

        md_path = Path(self._tmp.name) / "export.md"
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "export", str(md_path), "--format", "md"])
        self.assertEqual(code, 0)
        self.assertIn("every:weekly", md_path.read_text(encoding="utf-8"))

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "subtask", "reopen", "1", "1"])
        self.assertEqual(code, 0)

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", cfg_store, "subtask", "remove", "1", "1"])
        self.assertEqual(code, 0)

    def test_time_blockers_upcoming_backup_and_html_export(self) -> None:
        code, _ = self._run("add", "Design", "--due", "2026-12-02", "--estimate", "60")
        self.assertEqual(code, 0)
        code, _ = self._run("add", "Build", "--due", "2026-12-04", "--estimate", "90")
        self.assertEqual(code, 0)

        code, out = self._run("log", "1", "30")
        self.assertEqual(code, 0)
        self.assertIn("total: 30m", out)

        code, out = self._run("block", "2", "1")
        self.assertEqual(code, 0)
        self.assertIn("blocked by #1", out)

        code, out = self._run("list", "--ready")
        self.assertEqual(code, 0)
        self.assertIn("Design", out)
        self.assertNotIn("Build", out)

        code, out = self._run("unblock", "2", "1")
        self.assertEqual(code, 0)

        code, out = self._run("upcoming", "--days", "5", "--as-of", "2026-12-01")
        self.assertEqual(code, 0)
        self.assertIn("Design", out)
        self.assertIn("Build", out)

        bdir = str(Path(self._tmp.name) / "baks")
        code, out = self._run("backup", "create", "--dir", bdir, "--label", "snap")
        self.assertEqual(code, 0)
        snap_path = out.split("Created backup: ", 1)[1].strip()

        code, out = self._run("backup", "list", "--dir", bdir)
        self.assertEqual(code, 0)
        self.assertIn("snap", out)

        self._run("delete", "2")
        code, _ = self._run("backup", "restore", snap_path)
        self.assertEqual(code, 0)
        code, out = self._run("list")
        self.assertIn("Build", out)

        html_path = Path(self._tmp.name) / "tasks.html"
        code, out = self._run("export", str(html_path), "--format", "html")
        self.assertEqual(code, 0)
        self.assertIn("<table>", html_path.read_text(encoding="utf-8"))

    def test_project_report_bulk_and_templates(self) -> None:
        import json

        self._run("add", "Auth", "--project", "backend", "--due", "2026-01-05")
        self._run("add", "Dashboard", "--project", "frontend")

        code, out = self._run("list", "--project", "backend")
        self.assertEqual(code, 0)
        self.assertIn("@backend", out)
        self.assertNotIn("Dashboard", out)

        code, out = self._run("projects")
        self.assertEqual(code, 0)
        self.assertIn("@backend: 1", out)
        self.assertIn("@frontend: 1", out)

        code, out = self._run("bulk", "tag", "sprint1", "1", "2")
        self.assertEqual(code, 0)
        self.assertIn("Tagged 2 task(s)", out)

        code, out = self._run("bulk", "done", "1", "2")
        self.assertEqual(code, 0)
        self.assertIn("Completed 2 task(s)", out)

        code, out = self._run("report", "--as-of", "2026-06-01", "--json")
        self.assertEqual(code, 0)
        parsed = json.loads(out)
        self.assertEqual(parsed["completion_rate_pct"], 100.0)

        code, out = self._run("bulk", "archive", "2")
        self.assertEqual(code, 0)
        self.assertIn("Archived 1 task(s)", out)

        tpl_file = str(Path(self._tmp.name) / "tpl.json")
        code, out = self._run("template", "--file", tpl_file, "save", "auth-flow", "1")
        self.assertEqual(code, 0)
        code, out = self._run("template", "--file", tpl_file, "list")
        self.assertEqual(code, 0)
        self.assertIn("auth-flow", out)
        code, out = self._run("template", "--file", tpl_file, "use", "auth-flow", "--title", "OAuth")
        self.assertEqual(code, 0)
        self.assertIn("OAuth", out)
        code, out = self._run("template", "--file", tpl_file, "delete", "auth-flow")
        self.assertEqual(code, 0)

    def test_v10_cli_commands(self) -> None:
        import json

        hist_path = str(Path(self._tmp.name) / "hist.jsonl")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", self.store, "--history", hist_path, "add", "Core task #1", "--due", "2026-06-01", "--project", "core"])
        self.assertEqual(code, 0)
        self._run("add", "Blocked task", "--due", "2026-06-03", "--project", "core", "--tag", "dep")
        self._run("block", "2", "1")

        code, out = self._run("search", r"task\s+#\d+", "--regex", "--project", "core")
        self.assertEqual(code, 0)
        self.assertIn("Core task #1", out)

        code, out = self._run("list", "--color", "always")
        self.assertEqual(code, 0)
        self.assertIn("\033[", out)

        code, out = self._run("agenda", "--as-of", "2026-06-01", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["today"]), 1)

        code, out = self._run("deps", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["max_depth"], 2)

        code, out = self._run("board", "--project", "core")
        self.assertEqual(code, 0)
        self.assertIn("== BLOCKED (1) ==", out)

        view_file = str(Path(self._tmp.name) / "views.json")
        code, _ = self._run("view", "--file", view_file, "save", "ready-core", "--ready", "--project", "core")
        self.assertEqual(code, 0)
        code, out = self._run("view", "--file", view_file, "run", "ready-core")
        self.assertEqual(code, 0)
        self.assertIn("Core task #1", out)
        self.assertNotIn("Blocked task", out)
        code, _ = self._run("view", "--file", view_file, "delete", "ready-core")
        self.assertEqual(code, 0)

        code, out = self._run("completion", "bash")
        self.assertEqual(code, 0)
        self.assertIn("complete -F", out)

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--store", self.store, "--history", hist_path, "history", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(buf.getvalue())), 1)

        for ext, fmt in (("tsv", "tsv"), ("org", "org"), ("ics", "ics")):
            out_path = Path(self._tmp.name) / f"tasks.{ext}"
            code, _ = self._run("export", str(out_path), "--format", fmt)
            self.assertEqual(code, 0)
            self.assertTrue(out_path.exists())

        code, out = self._run("bulk", "untag", "dep", "2")
        self.assertEqual(code, 0)
        code, out = self._run("bulk", "delete", "2")
        self.assertEqual(code, 0)
        self.assertIn("Deleted 1 task(s)", out)


if __name__ == "__main__":
    unittest.main()
