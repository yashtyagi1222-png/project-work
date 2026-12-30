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
│   ├── validation.py     # Field validation and tag/project normalization
│   ├── config.py         # Optional taskrc.json configuration loader
│   ├── backup.py         # Snapshot backup and restore utilities
│   ├── analytics.py      # Productivity report builder
│   ├── templates.py      # Reusable task template storage
│   ├── task_manager.py   # Core task storage, subtasks, recurrence, deps, time
│   ├── formatting.py     # Text and JSON output formatters
│   ├── io_utils.py       # JSON/CSV/Markdown/HTML export and JSON/CSV import
│   └── cli.py            # Command-line interface
├── tests/
│   ├── test_validation.py
│   ├── test_config.py
│   ├── test_backup.py
│   ├── test_analytics.py
│   ├── test_templates.py
│   ├── test_task_manager.py
│   ├── test_formatting.py
│   ├── test_io_utils.py
│   └── test_cli.py
├── .editorconfig
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── Makefile
├── pyproject.toml
└── README.md
```

## Requirements

- Python 3.8 or later (standard library only, no external packages required)

## Usage

```bash
# Organize tasks by project and run bulk operations
python3 -m src add "Design API" --project backend --due 2026-12-02 --estimate 60
python3 -m src add "Write docs" --project backend --due 2026-12-05
python3 -m src bulk tag sprint1 1 2
python3 -m src projects

# Save and reuse task templates
python3 -m src template save api-spec 1
python3 -m src template use api-spec --title "Auth API spec"

# Print a productivity analytics report
python3 -m src report
```

See `docs/CLI_REFERENCE.md` for every command, flag, and config option.

## Running Tests

```bash
make test
# or: python3 -m unittest discover -s tests -v
```

## Status

`v0.7.0` is available with dependency cycle detection, projects, bulk operations, analytics reports, reusable task templates, lossless project/blocker export-import roundtrips, a `Makefile`, and 55 automated tests. See `CHANGELOG.md` for details.