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
│   ├── __init__.py       # Package metadata and version
│   ├── __main__.py       # `python3 -m src` entry point
│   ├── validation.py     # Field validation and tag normalization helpers
│   ├── config.py         # Optional taskrc.json configuration loader
│   ├── backup.py         # Snapshot backup and restore utilities
│   ├── task_manager.py   # Core task storage, subtasks, recurrence, deps, time
│   ├── formatting.py     # Text and JSON output formatters
│   ├── io_utils.py       # JSON/CSV/Markdown/HTML export and JSON/CSV import
│   └── cli.py            # Command-line interface
├── tests/
│   ├── test_validation.py
│   ├── test_config.py
│   ├── test_backup.py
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
# Add tasks with time estimates and dependencies
python3 -m src add "Design API" --due 2026-12-02 --estimate 60
python3 -m src add "Build client" --due 2026-12-05 --estimate 90
python3 -m src block 2 1

# Log time and show only unblocked tasks or upcoming deadlines
python3 -m src log 1 30
python3 -m src list --ready
python3 -m src upcoming --days 7

# Manage backups and export HTML/Markdown/CSV/JSON reports
python3 -m src backup create --label before-cleanup
python3 -m src export report.html --format html
```

See `docs/CLI_REFERENCE.md` for every command, flag, and config option.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Status

`v0.6.0` is available with `python3 -m src`, time tracking, task dependencies (`block`/`unblock`/`--ready`), `upcoming` deadlines, snapshot backups, HTML report export, a Python 3.10–3.12 CI matrix, and 47 automated tests. See `CHANGELOG.md` for details.