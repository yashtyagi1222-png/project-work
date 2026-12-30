# project-work

A clean, lightweight workspace containing project documentation, standard configuration, and a dependency-free command-line task manager built with Python.

## Project Structure

```text
project-work/
├── .github/workflows/
│   └── tests.yml         # CI workflow for unit and integration tests
├── src/
│   ├── task_manager.py   # Core task storage and operations
│   ├── io_utils.py       # JSON/CSV export and JSON import helpers
│   └── cli.py            # Command-line interface
├── tests/
│   ├── test_task_manager.py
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
# Add a task (with optional priority, due date, and repeatable tags)
python3 -m src.cli add "Plan project milestones" --priority high --due 2026-12-31 --tag work --tag planning

# List tasks (filter by status, priority, or tag, and sort)
python3 -m src.cli list
python3 -m src.cli list --pending --priority high --tag work --sort due_date

# Edit a task title, priority, due date, or tags
python3 -m src.cli edit 1 --title "Finalize milestones" --priority medium --due 2027-01-10 --tag release

# Search tasks by keyword
python3 -m src.cli search "milestones"

# Mark a task as completed or reopen it
python3 -m src.cli done 1
python3 -m src.cli reopen 1

# Show overdue tasks or summary statistics
python3 -m src.cli overdue
python3 -m src.cli stats

# Export/import tasks (JSON or CSV export, JSON import)
python3 -m src.cli export backup.json
python3 -m src.cli export tasks.csv --format csv
python3 -m src.cli import backup.json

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

`v0.3.0` is available with due dates, tags, sorting, reopen, overdue checks, JSON/CSV export and import, graceful CLI error handling, and 22 automated tests. See `CHANGELOG.md` for details.