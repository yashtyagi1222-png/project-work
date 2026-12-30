# project-work

A clean, lightweight workspace containing project documentation, standard configuration, and a dependency-free command-line task manager built with Python.

## Project Structure

```text
project-work/
├── .github/workflows/
│   └── tests.yml         # CI workflow for unit and integration tests
├── docs/
│   └── CLI_REFERENCE.md  # Full command and config reference
├── src/
│   ├── validation.py     # Field validation and tag normalization helpers
│   ├── config.py         # Optional taskrc.json configuration loader
│   ├── task_manager.py   # Core task storage, subtasks, recurrence, and ops
│   ├── formatting.py     # Text and JSON output formatters
│   ├── io_utils.py       # JSON/CSV/Markdown export and JSON/CSV import
│   └── cli.py            # Command-line interface
├── tests/
│   ├── test_validation.py
│   ├── test_config.py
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
# Add a recurring task (with optional priority, due date, tags, and notes)
python3 -m src.cli add "Weekly review" --priority high --due 2026-12-01 --recur weekly --tag work

# Manage checklist subtasks on a task
python3 -m src.cli subtask add 1 "Collect metrics"
python3 -m src.cli subtask done 1 1

# Add/remove tags individually or duplicate a task
python3 -m src.cli tag add 1 planning
python3 -m src.cli dup 1

# Export tasks to JSON, CSV, or Markdown
python3 -m src.cli export tasks.md --format md
python3 -m src.cli export tasks.csv --format csv

# Load defaults from a custom JSON config file
python3 -m src.cli --config taskrc.json list --pending --sort due_date
```

See `docs/CLI_REFERENCE.md` for every command, flag, and config option.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Status

`v0.5.0` is available with shared validation helpers, subtasks, recurring tasks, task duplication, per-tag commands, Markdown export, optional config defaults, and 41 automated tests. See `CHANGELOG.md` for details.