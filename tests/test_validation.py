"""Unit tests for field validation and normalization helpers."""

import unittest

from src.validation import (
    normalize_project,
    normalize_tags,
    validate_due_date,
    validate_non_negative_int,
    validate_positive_int,
    validate_priority,
    validate_recurrence,
    validate_sort_key,
    validate_title,
)


class TestValidation(unittest.TestCase):
    def test_validate_title(self) -> None:
        self.assertEqual(validate_title("  Ship release  "), "Ship release")
        with self.assertRaises(ValueError):
            validate_title("   ")

    def test_validate_priority_and_sort_key(self) -> None:
        self.assertEqual(validate_priority("high"), "high")
        with self.assertRaises(ValueError):
            validate_priority("critical")
        self.assertEqual(validate_sort_key("due_date"), "due_date")
        with self.assertRaises(ValueError):
            validate_sort_key("random")

    def test_validate_due_date_and_recurrence(self) -> None:
        self.assertIsNone(validate_due_date(None))
        self.assertIsNone(validate_due_date("  "))
        self.assertEqual(validate_due_date("2026-12-30"), "2026-12-30")
        with self.assertRaises(ValueError):
            validate_due_date("2026/12/30")

        self.assertIsNone(validate_recurrence(""))
        self.assertEqual(validate_recurrence("WEEKLY"), "weekly")
        with self.assertRaises(ValueError):
            validate_recurrence("yearly")

    def test_normalize_tags(self) -> None:
        self.assertEqual(normalize_tags(None), [])
        self.assertEqual(
            normalize_tags([" Dev ", "dev", "", "OPS", "ops"]),
            ["dev", "ops"],
        )

    def test_validate_int_helpers(self) -> None:
        self.assertEqual(validate_non_negative_int(0, "estimate"), 0)
        self.assertEqual(validate_non_negative_int(30, "estimate"), 30)
        with self.assertRaises(ValueError):
            validate_non_negative_int(-1, "estimate")
        self.assertEqual(validate_positive_int(15, "minutes"), 15)
        with self.assertRaises(ValueError):
            validate_positive_int(0, "minutes")

    def test_normalize_project(self) -> None:
        self.assertIsNone(normalize_project(None))
        self.assertIsNone(normalize_project("   "))
        self.assertEqual(normalize_project("  Backend-API "), "backend-api")
        with self.assertRaises(ValueError):
            normalize_project("my project")


if __name__ == "__main__":
    unittest.main()
