# Architecture Overview

`project-work` is a zero-dependency Python 3 task manager organized into focused standard-library modules under `src/`.

## Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `src/validation.py` | Field validators and normalizers (`title`, `priority`, `due_date`, `recurrence`, `tags`, `project`, integers). |
| `src/queries.py` | Reusable filtering, sorting, and substring/regex search functions. |
| `src/task_manager.py` | `Task` and `Subtask` dataclasses, atomic JSON persistence, CRUD, dependencies with cycle detection, recurring scheduling, time tracking, bulk actions, and optional audit logging. |
| `src/history.py` | Append-only JSONL event log writer and reader. |
| `src/config.py` | Optional `taskrc.json` default settings loader. |
| `src/views.py` | Named filter preset storage (`task_views.json`). |
| `src/templates.py` | Reusable task blueprint storage (`task_templates.json`). |
| `src/backup.py` | Timestamped snapshot backup, list, and restore utilities. |
| `src/analytics.py` | Summary report, agenda bucketing, completion velocity, and dependency graph metrics. |
| `src/io_utils.py` | Exporters (JSON, CSV, TSV, Markdown, Org-mode, HTML, iCalendar) and lossless importers (JSON, CSV). |
| `src/colors.py` | TTY/NO_COLOR-aware ANSI escape helper. |
| `src/completions.py` | Bash and Zsh completion script generators. |
| `src/formatting.py` | Plain-text, ANSI, agenda, board, report, and JSON formatters. |
| `src/web.py` | Read-only local HTTP server exposing `/`, `/api/tasks`, and `/api/report`. |
| `src/cli.py` | `argparse` CLI wiring all modules with consistent error handling. |

## Persistence Safety

- `TaskManager._save()` writes to a temporary file in the target directory and atomically replaces the store with `os.replace()`.
- JSON and CSV importers remap task IDs so `blocked_by` relationships remain intact even when appending into a non-empty store.
