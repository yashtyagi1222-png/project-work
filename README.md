# project-work

A clean, lightweight workspace containing project documentation, standard configuration, and a dependency-free command-line task manager built with Python.

## Project Structure

```text
project-work/
├── .github/workflows/
│   └── tests.yml         # CI workflow for unit and integration tests
├── docs/
│   ├── ARCHITECTURE.md   # Module boundaries and persistence design
│   └── CLI_REFERENCE.md  # Full command and config reference
├── src/
│   ├── __init__.py       # Package metadata and version (1.0.0)
│   ├── __main__.py       # `python3 -m src` entry point
│   ├── validation.py     # Field validation and tag/project normalization
│   ├── queries.py        # Filtering, sorting, and substring/regex search
│   ├── config.py         # Optional taskrc.json configuration loader
│   ├── views.py          # Saved filter preset storage
│   ├── backup.py         # Snapshot backup and restore utilities
│   ├── history.py        # Append-only JSONL audit log
│   ├── analytics.py      # Reports, agenda, velocity, and dependency metrics
│   ├── templates.py      # Reusable task template storage
│   ├── task_manager.py   # Core task storage, subtasks, recurrence, deps, time
│   ├── colors.py         # Optional ANSI color output helper
│   ├── completions.py    # Bash/Zsh completion script generator
│   ├── formatting.py     # Text, ANSI, board, agenda, report, and JSON formatters
│   ├── io_utils.py       # JSON/CSV/TSV/MD/Org/HTML/ICS export and JSON/CSV import
│   ├── web.py            # Read-only local HTTP dashboard and JSON API
│   └── cli.py            # Command-line interface
├── tests/                # 70 unit and CLI integration tests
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
# View daily agenda, Kanban board, or dependency graph summary
python3 -m src agenda
python3 -m src board
python3 -m src deps

# Regex search and saved filter views
python3 -m src search "bug\\s+#\\d+" --regex --project backend
python3 -m src view save focus --ready --priority high
python3 -m src view run focus

# Export to TSV, Org-mode, HTML, Markdown, or iCalendar
python3 -m src export tasks.ics --format ics
python3 -m src export tasks.org --format org

# Launch the read-only local web dashboard
python3 -m src serve --port 8000
```

See `docs/CLI_REFERENCE.md` and `docs/ARCHITECTURE.md` for full details.

## Running Tests

```bash
make test
# or: python3 -m unittest discover -s tests -v
```

## Status

`v1.0.0` is released with 15 modular stdlib components, full CLI & read-only web dashboard, 7 export formats, saved views, audit logging, shell completions, and 70 passing automated tests. See `CHANGELOG.md` for details.