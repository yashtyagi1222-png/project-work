# Changelog

All notable changes to `project-work` are documented in this file.

## [1.0.0] - 2026-12-30

### Added
- Dedicated query engine (`src/queries.py`) with filtering, sorting, and substring/regex search (`find()`).
- Saved filter presets (`src/views.py`) and CLI `view save|list|run|delete`.
- `completed_at` timestamp tracking on `Task`, velocity metrics (`completion_by_date`), agenda buckets (`build_agenda`), and dependency graph metrics (`dependency_summary`).
- Append-only JSONL audit log (`src/history.py`), `TaskManager(history_path=...)`, and CLI `--history` / `history`.
- Optional ANSI color output (`src/colors.py`, `--color auto|always|never`) respecting `NO_COLOR`.
- Bash and Zsh completion generator (`src/completions.py`, `completion bash|zsh`).
- Additional exporters: TSV, Emacs Org-mode, and iCalendar (`.ics`).
- Kanban board view (`board`) and read-only local HTTP dashboard (`src/web.py`, `serve`).
- Bulk `untag` and `delete` operations.
- Architecture overview (`docs/ARCHITECTURE.md`) and expanded test suite (70 passing tests).

## [0.7.0] - 2026-12-30

### Added
- Transitive cycle detection in `TaskManager.add_blocker()`.
- Project/category organization (`project` field, `normalize_project`, `--project` filter, `projects` command).
- Bulk task actions (`bulk_complete`, `bulk_archive`, `bulk_add_tag`, and CLI `bulk done|archive|tag`).
- Productivity analytics module (`src/analytics.py`) and CLI `report [--as-of] [--json]` command.
- Reusable task template module (`src/templates.py`) and CLI `template save|list|use|delete` commands.
- Lossless `project` and `blocked_by` remapping across JSON and CSV export/import.
- Convenience `Makefile` (`test`, `help`, `clean`) and expanded test suite (55 passing tests).

## [0.6.0] - 2026-12-30

### Added
- Package metadata (`src/__init__.py`) and `python3 -m src` entry point (`src/__main__.py`).
- Time tracking (`estimate_minutes`, `logged_minutes`, `--estimate`, `log` command, and totals in `stats`).
- Task dependencies (`blocked_by`, `block`, `unblock`, and `--ready` filter on `list`).
- Upcoming deadlines helper (`due_soon`) and CLI `upcoming` command.
- Snapshot backup and restore module (`src/backup.py`) and CLI `backup create|list|restore` commands.
- Standalone escaped HTML report export (`export_html`, `export --format html`).
- Python 3.10–3.12 test matrix in GitHub Actions and expanded test suite (47 passing tests).

## [0.5.0] - 2026-12-30

### Added
- Shared validation and normalization module (`src/validation.py`).
- Checklist subtasks (`Subtask`, `subtask add|done|reopen|remove`) with progress counts in formatters.
- Recurring tasks (`daily`, `weekly`, `monthly`) with automatic next-occurrence scheduling on completion.
- Task cloning (`dup`) and single-tag helpers (`tag add|remove`).
- Markdown checklist export (`export --format md`) and full CSV/JSON roundtrip support for subtasks and recurrence.
- Optional JSON configuration loader (`src/config.py`) and CLI `--config` flag.
- Full CLI reference doc (`docs/CLI_REFERENCE.md`) and expanded test suite (41 passing tests).

## [0.4.0] - 2026-12-30

### Added
- Atomic JSON store writes via temporary file and `os.replace`.
- `notes` field on `Task` with `--notes` support in `add`/`edit` and note matching in `search`.
- Archiving workflow (`archived` flag, `archive`, `unarchive`, `archive --completed`, `--archived` filter on `list` and `tags`, archived count in `stats`).
- `--due-before` filtering on `list`, `tags` count command, and `show` detail view.
- Dedicated `src/formatting.py` module and `--json` output across `list`, `search`, `overdue`, `stats`, and `show`.
- CSV import helper (`import_csv`) and CLI `import --format csv`.
- Expanded test suite covering formatting, CSV import, atomic saves, notes, archiving, and new CLI commands (29 passing tests).

## [0.3.0] - 2026-12-30

### Added
- Validated ISO `due_date` (`YYYY-MM-DD`) and normalized `tags` fields on `Task`, supported across `add`, `edit`, and `list`.
- Tag filtering and sorting (`id`, `priority`, `due_date`) in `TaskManager.list_tasks()` and CLI `list`.
- `reopen` and `overdue` methods and matching CLI commands.
- JSON/CSV export and JSON import helpers (`src/io_utils.py`) with CLI `export` and `import` commands.
- Graceful CLI error handling for validation errors, missing files, and corrupt JSON stores.
- `pyproject.toml` package metadata and expanded test coverage (22 passing tests).

## [0.2.0] - 2026-12-30

### Added
- Validated `priority` field (`low`, `medium`, `high`) on `Task` and `--priority` option for `add` and `list`.
- `edit`, `search`, `clear`, and `stats` methods in `TaskManager` and matching CLI commands.
- Expanded unit tests in `tests/test_task_manager.py` and new CLI integration tests in `tests/test_cli.py`.
- GitHub Actions workflow to run unit tests on pushes and pull requests (`.github/workflows/tests.yml`).

## [0.1.0] - 2026-12-30

### Added
- Project documentation (`README.md`, `CONTRIBUTING.md`, `LICENSE`).
- Repository configuration (`.gitignore`, `.editorconfig`).
- Core `TaskManager` module with JSON file persistence (`src/task_manager.py`).
- Command-line interface with `add`, `list`, `done`, and `delete` commands (`src/cli.py`).
- Unit test suite covering task creation, persistence, completion, validation, and deletion (`tests/test_task_manager.py`).
