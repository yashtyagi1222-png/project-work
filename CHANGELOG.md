# Changelog

All notable changes to `project-work` are documented in this file.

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
