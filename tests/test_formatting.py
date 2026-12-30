"""Unit tests for output formatting helpers."""

import json
import unittest

from src.formatting import (
    format_agenda,
    format_board,
    format_dependency_summary,
    format_json_tasks,
    format_projects,
    format_report,
    format_stats,
    format_tags,
    format_task,
    format_task_detail,
    format_views,
)
from src.task_manager import Subtask, Task


class TestFormatting(unittest.TestCase):
    def setUp(self) -> None:
        self.task = Task(
            id=1,
            title="Write docs",
            done=True,
            priority="high",
            due_date="2026-12-31",
            tags=["docs", "release"],
            notes="Double-check CLI examples",
            archived=True,
            recurrence="weekly",
            estimate_minutes=60,
            logged_minutes=25,
            blocked_by=[3],
            project="backend",
            subtasks=[Subtask(title="Intro", done=True), Subtask(title="Examples", done=False)],
            created_at="2026-12-30T00:00:00+00:00",
        )

    def test_format_task_and_detail(self) -> None:
        line = format_task(self.task)
        self.assertIn("[x] #1 (high): Write docs", line)
        self.assertIn("archived", line)
        self.assertIn("@backend", line)
        self.assertIn("due:2026-12-31", line)
        self.assertIn("every:weekly", line)
        self.assertIn("time:25m/60m", line)
        self.assertIn("blocked:#3", line)
        self.assertIn("sub:1/2", line)
        self.assertIn("#docs #release", line)

        detail = format_task_detail(self.task)
        self.assertIn("Status: completed", detail)
        self.assertIn("Project: backend", detail)
        self.assertIn("Recurrence: weekly", detail)
        self.assertIn("Estimate: 60m", detail)
        self.assertIn("Logged: 25m", detail)
        self.assertIn("Blocked by: #3", detail)
        self.assertIn("Archived: yes", detail)
        self.assertIn("Notes: Double-check CLI examples", detail)
        self.assertIn("1. [x] Intro", detail)
        self.assertIn("2. [ ] Examples", detail)

    def test_format_stats_tags_and_json(self) -> None:
        stats_text = format_stats(
            {
                "total": 2,
                "completed": 1,
                "pending": 1,
                "archived": 1,
                "total_estimate_minutes": 120,
                "total_logged_minutes": 45,
                "by_priority": {"low": 0, "medium": 1, "high": 1},
            }
        )
        self.assertIn("Archived: 1", stats_text)
        self.assertIn("Estimated: 120m", stats_text)
        self.assertIn("Logged: 45m", stats_text)
        self.assertIn("Priority (high): 1", stats_text)

        self.assertEqual(format_tags({}), "No tags found.")
        self.assertEqual(format_tags({"cli": 2}), "#cli: 2")
        self.assertEqual(format_projects({}), "No projects found.")
        self.assertEqual(format_projects({"backend": 3}), "@backend: 3")

        report_text = format_report(
            {
                "total": 2,
                "completed": 1,
                "pending": 1,
                "archived": 0,
                "blocked": 0,
                "overdue": 1,
                "completion_rate_pct": 50.0,
                "total_estimate_minutes": 60,
                "total_logged_minutes": 30,
                "by_project": {"backend": {"total": 2, "completed": 1, "pending": 1}},
            }
        )
        self.assertIn("50.0% complete", report_text)
        self.assertIn("backend: 1/2 completed", report_text)

        parsed = json.loads(format_json_tasks([self.task]))
        self.assertEqual(parsed[0]["title"], "Write docs")

    def test_agenda_deps_views_board_and_color(self) -> None:
        colored = format_task(self.task, use_color=True)
        self.assertIn("\033[31mhigh\033[0m", colored)
        agenda_text = format_agenda({"today": [self.task]})
        self.assertIn("Today (1):", agenda_text)
        self.assertEqual(format_agenda({}), "No pending tasks.")

        deps_text = format_dependency_summary(
            {"max_depth": 3, "roots": [1], "leaves": [3], "blocked": [2, 3]}
        )
        self.assertIn("Max depth: 3", deps_text)
        self.assertIn("Blocked: #2, #3", deps_text)

        self.assertEqual(format_views({}), "No views saved.")
        self.assertIn("focus: sort=priority", format_views({"focus": {"sort_by": "priority"}}))

        board = format_board([self.task], [], [])
        self.assertIn("== TODO (1) ==", board)
        self.assertIn("(empty)", board)


if __name__ == "__main__":
    unittest.main()
