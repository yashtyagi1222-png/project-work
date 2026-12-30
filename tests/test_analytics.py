"""Unit tests for the analytics report builder."""

import tempfile
import unittest
from pathlib import Path

from src.analytics import (
    build_agenda,
    build_report,
    completion_by_date,
    dependency_summary,
)
from src.task_manager import TaskManager


class TestAnalytics(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.manager = TaskManager(Path(self._tmp.name) / "tasks.json")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_empty_report(self) -> None:
        report = build_report(self.manager)
        self.assertEqual(report["total"], 0)
        self.assertEqual(report["completion_rate_pct"], 0.0)
        self.assertEqual(report["by_project"], {})

    def test_report_metrics_and_breakdowns(self) -> None:
        t1 = self.manager.add("API", priority="high", project="backend", estimate_minutes=60)
        t2 = self.manager.add(
            "UI",
            priority="medium",
            project="frontend",
            due_date="2026-01-10",
            estimate_minutes=40,
        )
        t3 = self.manager.add("Deploy", priority="high", project="backend")
        self.manager.log_time(t1.id, 30)
        self.manager.add_blocker(t3.id, t2.id)
        self.manager.complete(t1.id)
        self.manager.archive(t1.id)

        report = build_report(self.manager, as_of="2026-06-01")
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["completed"], 1)
        self.assertEqual(report["pending"], 2)
        self.assertEqual(report["archived"], 1)
        self.assertEqual(report["blocked"], 1)
        self.assertEqual(report["overdue"], 1)
        self.assertEqual(report["completion_rate_pct"], 33.3)
        self.assertEqual(report["total_estimate_minutes"], 100)
        self.assertEqual(report["total_logged_minutes"], 30)
        self.assertEqual(report["by_project"]["backend"]["total"], 2)
        self.assertEqual(report["by_project"]["backend"]["completed"], 1)

    def test_agenda_velocity_and_dependency_summary(self) -> None:
        a = self.manager.add("Overdue task", due_date="2026-05-20")
        b = self.manager.add("Today task", due_date="2026-06-01")
        c = self.manager.add("Upcoming task", due_date="2026-06-04")
        d = self.manager.add("Later task", due_date="2026-07-01")
        e = self.manager.add("Unscheduled task")
        self.manager.add_blocker(c.id, b.id)

        agenda = build_agenda(self.manager, as_of="2026-06-01", days=7)
        self.assertEqual([t.id for t in agenda["overdue"]], [a.id])
        self.assertEqual([t.id for t in agenda["today"]], [b.id])
        self.assertEqual([t.id for t in agenda["upcoming"]], [c.id])
        self.assertEqual([t.id for t in agenda["later"]], [d.id])
        self.assertEqual([t.id for t in agenda["unscheduled"]], [e.id])

        deps = dependency_summary(self.manager)
        self.assertEqual(deps["max_depth"], 2)
        self.assertIn(b.id, deps["roots"])
        self.assertIn(c.id, deps["leaves"])
        self.assertEqual(deps["blocked"], [c.id])

        self.manager.complete(a.id)
        velocity = completion_by_date(self.manager)
        self.assertEqual(sum(velocity.values()), 1)


if __name__ == "__main__":
    unittest.main()
