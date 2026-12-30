# project-work

A clean, lightweight workspace containing project documentation, standard configuration, and a dependency-free command-line task manager built with Python.

## Project Structure

```text
project-work/
├── .github/workflows/
│   └── tests.yml         # CI workflow for unit and integration tests
├── src/
│   ├── task_manager.py   # Core task storage and operations
│   ├── formatting.py     # Text and JSON output formatters
│   ├── io_utils.py       # JSON/CSV export and import helpers
│   └── cli.py            # Command-line interface
├── tests/
│   ├── test_task_manager.py
│   ├── test_formatting.py
│   ├── test_io_utils.py
│   └── test_cli.py
├── .editorconfig
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## Requirements

- Python 3.8 or later (standard library only, no external packages required)

## Usage

```bash
# Add a task (with optional priority, due date, tags, and notes)
python3 -m src.cli add "Plan project milestones" --priority high --due 2026-12-31 --tag work --notes "Share agenda"

# List tasks (filter by status, priority, tag, due date, archive state, sort, or output JSON)
python3 -m src.cli list
python3 -m src.cli list --pending --priority high --tag work --due-before 2027-01-01 --sort due_date
python3 -m src.cli list --archived --json

# Inspect full task details
python3 -m src.cli show 1

# Edit a task title, priority, due date, tags, or notes
python3 -m src.cli edit 1 --title "Finalize milestones" --notes "Confirmed with team"

# Search tasks by keyword across titles and notes
python3 -m src.cli search "agenda"

# Mark a task as completed, reopen, or archive/restore it
python3 -m src.cli done 1
python3 -m src.cli reopen 1
python3 -m src.cli archive --completed
python3 -m src.cli unarchive 1

# List tags, overdue tasks, or summary statistics
python3 -m src.cli tags
python3 -m src.cli overdue --json
python3 -m src.cli stats --json

# Export/import tasks (JSON or CSV)
python3 -m src.cli export backup.json
python3 -m src.cli export tasks.csv --format csv
python3 -m src.cli import backup.json
python3 -m src.cli import tasks.csv --format csv

# Clear all completed tasks or delete a task by ID
python3 -m src.cli clear
python3 -m src.cli delete 1
```

By default, tasks are stored in `tasks.json`. Pass `--store path/to/file.json` before the command to use a custom location.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Status

`v0.4.0` is available with atomic JSON writes, notes, archiving, tag counts, `--due-before`, `--json` output, CSV import, `show` details, and 29 automated tests. See `CHANGELOG.md` for details.