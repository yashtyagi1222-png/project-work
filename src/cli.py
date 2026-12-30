"""Command-line interface for the task manager."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Optional, Sequence

from src.analytics import build_agenda, build_report, dependency_summary
from src.backup import create_backup, list_backups, restore_backup
from src.colors import should_color
from src.completions import generate_completion
from src.config import load_config
from src.formatting import (
    format_agenda,
    format_board,
    format_dependency_summary,
    format_json_tasks,
    format_projects,
    format_report,
    format_stats,
    format_tags,
    format_task,
    format_task_detail,
    format_views,
)
from src.history import DEFAULT_HISTORY_PATH, read_history
from src.io_utils import (
    export_csv,
    export_html,
    export_ics,
    export_json,
    export_markdown,
    export_org,
    export_tsv,
    import_csv,
    import_json,
)
from src.task_manager import DEFAULT_STORE, VALID_PRIORITIES, VALID_RECURRENCES, TaskManager
from src.templates import (
    DEFAULT_TEMPLATES_PATH,
    apply_template,
    delete_template,
    load_templates,
    save_template,
)
from src.views import DEFAULT_VIEWS_PATH, delete_view, get_view, load_views, save_view
from src.web import make_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Simple CLI task manager.")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Optional path to a JSON config file (default: taskrc.json if present).",
    )
    parser.add_argument(
        "--store",
        type=Path,
        default=None,
        help=f"Path to the JSON task file (default: {DEFAULT_STORE}).",
    )
    parser.add_argument(
        "--history",
        type=Path,
        default=None,
        help="Optional JSONL audit history log path.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new task.")
    add_parser.add_argument("title", help="Title of the task.")
    add_parser.add_argument(
        "--priority",
        choices=VALID_PRIORITIES,
        default=None,
        help="Priority level for the task (default: medium or config value).",
    )
    add_parser.add_argument(
        "--due",
        default=None,
        help="Optional due date in YYYY-MM-DD format.",
    )
    add_parser.add_argument(
        "--tag",
        dest="tags",
        action="append",
        default=None,
        help="Tag to attach to the task (repeatable).",
    )
    add_parser.add_argument(
        "--notes",
        default="",
        help="Optional notes or description for the task.",
    )
    add_parser.add_argument(
        "--recur",
        choices=VALID_RECURRENCES,
        default=None,
        help="Optional recurrence cadence (daily, weekly, monthly).",
    )
    add_parser.add_argument(
        "--estimate",
        type=int,
        default=None,
        help="Optional estimated duration in minutes.",
    )
    add_parser.add_argument(
        "--project",
        default=None,
        help="Optional project or category name.",
    )

    list_parser = subparsers.add_parser("list", help="List tasks.")
    list_parser.add_argument(
        "--pending",
        action="store_true",
        help="Show only incomplete tasks.",
    )
    list_parser.add_argument(
        "--priority",
        choices=VALID_PRIORITIES,
        default=None,
        help="Filter tasks by priority level.",
    )
    list_parser.add_argument(
        "--tag",
        default=None,
        help="Filter tasks by tag.",
    )
    list_parser.add_argument(
        "--project",
        default=None,
        help="Filter tasks by project name.",
    )
    list_parser.add_argument(
        "--due-before",
        default=None,
        help="Show tasks due on or before YYYY-MM-DD.",
    )
    list_parser.add_argument(
        "--sort",
        choices=("id", "priority", "due_date"),
        default=None,
        help="Sort tasks by id, priority, or due_date.",
    )
    list_parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON.",
    )
    list_parser.add_argument(
        "--archived",
        action="store_true",
        help="Include archived tasks.",
    )
    list_parser.add_argument(
        "--ready",
        action="store_true",
        help="Show only incomplete, unblocked tasks.",
    )
    list_parser.add_argument(
        "--color",
        choices=("auto", "always", "never"),
        default="auto",
        help="Control ANSI color output (default: auto).",
    )

    done_parser = subparsers.add_parser("done", help="Mark a task as complete.")
    done_parser.add_argument("id", type=int, help="ID of the task to complete.")

    delete_parser = subparsers.add_parser("delete", help="Delete a task.")
    delete_parser.add_argument("id", type=int, help="ID of the task to delete.")

    edit_parser = subparsers.add_parser(
        "edit",
        help="Edit a task title, priority, due date, tags, notes, recurrence, estimate, or project.",
    )
    edit_parser.add_argument("id", type=int, help="ID of the task to edit.")
    edit_parser.add_argument("--title", default=None, help="New title for the task.")
    edit_parser.add_argument(
        "--priority",
        choices=VALID_PRIORITIES,
        default=None,
        help="New priority level for the task.",
    )
    edit_parser.add_argument(
        "--due",
        default=None,
        help="New due date in YYYY-MM-DD format (or empty string to clear).",
    )
    edit_parser.add_argument(
        "--tag",
        dest="tags",
        action="append",
        default=None,
        help="Replace task tags (repeatable).",
    )
    edit_parser.add_argument(
        "--notes",
        default=None,
        help="Replace task notes (or empty string to clear).",
    )
    edit_parser.add_argument(
        "--recur",
        default=None,
        help="Set recurrence cadence (daily, weekly, monthly, or empty string to clear).",
    )
    edit_parser.add_argument(
        "--estimate",
        type=int,
        default=None,
        help="Set estimated duration in minutes.",
    )
    edit_parser.add_argument(
        "--project",
        default=None,
        help="Set project name (or empty string to clear).",
    )

    projects_parser = subparsers.add_parser("projects", help="List projects and task counts.")
    projects_parser.add_argument(
        "--archived",
        action="store_true",
        help="Include archived tasks when counting projects.",
    )

    log_parser = subparsers.add_parser("log", help="Log time spent on a task.")
    log_parser.add_argument("id", type=int, help="Task ID.")
    log_parser.add_argument("minutes", type=int, help="Minutes to add.")

    search_parser = subparsers.add_parser("search", help="Search tasks by title or notes.")
    search_parser.add_argument("query", help="Text to search for in task titles or notes.")
    search_parser.add_argument("--regex", action="store_true", help="Interpret query as a regular expression.")
    search_parser.add_argument("--tag", default=None, help="Filter matches by tag.")
    search_parser.add_argument("--project", default=None, help="Filter matches by project.")
    search_parser.add_argument("--json", action="store_true", help="Output results as JSON.")

    subparsers.add_parser("clear", help="Remove all completed tasks.")
    stats_parser = subparsers.add_parser("stats", help="Show task summary statistics.")
    stats_parser.add_argument("--json", action="store_true", help="Output statistics as JSON.")

    reopen_parser = subparsers.add_parser("reopen", help="Mark a completed task as pending.")
    reopen_parser.add_argument("id", type=int, help="ID of the task to reopen.")

    overdue_parser = subparsers.add_parser("overdue", help="List overdue incomplete tasks.")
    overdue_parser.add_argument(
        "--as-of",
        default=None,
        help="Reference date in YYYY-MM-DD format (default: today).",
    )
    overdue_parser.add_argument("--json", action="store_true", help="Output results as JSON.")

    export_parser = subparsers.add_parser(
        "export", help="Export tasks to JSON, CSV, Markdown, or HTML."
    )
    export_parser.add_argument("output", type=Path, help="Destination file path.")
    export_parser.add_argument(
        "--format",
        choices=("json", "csv", "tsv", "md", "org", "html", "ics"),
        default="json",
        help="Output format (default: json).",
    )

    import_parser = subparsers.add_parser("import", help="Import tasks from a JSON or CSV file.")
    import_parser.add_argument("input", type=Path, help="Source file path.")
    import_parser.add_argument(
        "--format",
        choices=("json", "csv"),
        default="json",
        help="Input format (default: json).",
    )

    archive_parser = subparsers.add_parser("archive", help="Archive a task or all completed tasks.")
    archive_parser.add_argument("id", type=int, nargs="?", default=None, help="Task ID to archive.")
    archive_parser.add_argument(
        "--completed",
        action="store_true",
        help="Archive all completed tasks.",
    )

    unarchive_parser = subparsers.add_parser("unarchive", help="Restore an archived task.")
    unarchive_parser.add_argument("id", type=int, help="Task ID to restore.")

    tags_parser = subparsers.add_parser("tags", help="List tags and task counts.")
    tags_parser.add_argument(
        "--archived",
        action="store_true",
        help="Include archived tasks when counting tags.",
    )

    show_parser = subparsers.add_parser("show", help="Show full details for a single task.")
    show_parser.add_argument("id", type=int, help="Task ID to display.")
    show_parser.add_argument("--json", action="store_true", help="Output task details as JSON.")

    subtask_parser = subparsers.add_parser("subtask", help="Manage checklist subtasks.")
    subtask_actions = subtask_parser.add_subparsers(dest="subtask_action", required=True)

    sub_add = subtask_actions.add_parser("add", help="Add a subtask to a task.")
    sub_add.add_argument("id", type=int, help="Parent task ID.")
    sub_add.add_argument("title", help="Subtask title.")

    sub_done = subtask_actions.add_parser("done", help="Mark a subtask complete.")
    sub_done.add_argument("id", type=int, help="Parent task ID.")
    sub_done.add_argument("index", type=int, help="1-based subtask index.")

    sub_reopen = subtask_actions.add_parser("reopen", help="Mark a subtask pending.")
    sub_reopen.add_argument("id", type=int, help="Parent task ID.")
    sub_reopen.add_argument("index", type=int, help="1-based subtask index.")

    sub_remove = subtask_actions.add_parser("remove", help="Remove a subtask.")
    sub_remove.add_argument("id", type=int, help="Parent task ID.")
    sub_remove.add_argument("index", type=int, help="1-based subtask index.")

    dup_parser = subparsers.add_parser("dup", help="Duplicate an existing task.")
    dup_parser.add_argument("id", type=int, help="Task ID to clone.")

    tag_parser = subparsers.add_parser("tag", help="Add or remove a single tag on a task.")
    tag_actions = tag_parser.add_subparsers(dest="tag_action", required=True)
    tag_add = tag_actions.add_parser("add", help="Add a tag to a task.")
    tag_add.add_argument("id", type=int, help="Task ID.")
    tag_add.add_argument("tag", help="Tag name to add.")
    tag_rm = tag_actions.add_parser("remove", help="Remove a tag from a task.")
    tag_rm.add_argument("id", type=int, help="Task ID.")
    tag_rm.add_argument("tag", help="Tag name to remove.")

    block_parser = subparsers.add_parser("block", help="Mark a task as blocked by another task.")
    block_parser.add_argument("id", type=int, help="Task ID to block.")
    block_parser.add_argument("blocker_id", type=int, help="Blocking task ID.")

    unblock_parser = subparsers.add_parser("unblock", help="Remove a blocker from a task.")
    unblock_parser.add_argument("id", type=int, help="Blocked task ID.")
    unblock_parser.add_argument("blocker_id", type=int, help="Blocker task ID to remove.")

    upcoming_parser = subparsers.add_parser("upcoming", help="List tasks due within the next N days.")
    upcoming_parser.add_argument("--days", type=int, default=7, help="Lookahead window in days (default: 7).")
    upcoming_parser.add_argument("--as-of", default=None, help="Start date in YYYY-MM-DD format (default: today).")
    upcoming_parser.add_argument("--json", action="store_true", help="Output results as JSON.")

    backup_parser = subparsers.add_parser("backup", help="Manage snapshot backups of the task store.")
    backup_actions = backup_parser.add_subparsers(dest="backup_action", required=True)
    b_create = backup_actions.add_parser("create", help="Create a backup snapshot.")
    b_create.add_argument("--dir", type=Path, default=None, help="Backup directory.")
    b_create.add_argument("--label", default=None, help="Optional snapshot label.")
    b_list = backup_actions.add_parser("list", help="List available backup snapshots.")
    b_list.add_argument("--dir", type=Path, default=None, help="Backup directory.")
    b_restore = backup_actions.add_parser("restore", help="Restore a snapshot into the task store.")
    b_restore.add_argument("path", type=Path, help="Backup snapshot file path.")

    report_parser = subparsers.add_parser("report", help="Show a productivity analytics report.")
    report_parser.add_argument("--as-of", default=None, help="Reference date in YYYY-MM-DD format.")
    report_parser.add_argument("--json", action="store_true", help="Output report as JSON.")

    bulk_parser = subparsers.add_parser("bulk", help="Apply an action to multiple tasks.")
    bulk_actions = bulk_parser.add_subparsers(dest="bulk_action", required=True)
    bulk_done = bulk_actions.add_parser("done", help="Mark multiple tasks complete.")
    bulk_done.add_argument("ids", type=int, nargs="+", help="Task IDs.")
    bulk_archive = bulk_actions.add_parser("archive", help="Archive multiple tasks.")
    bulk_archive.add_argument("ids", type=int, nargs="+", help="Task IDs.")
    bulk_tag = bulk_actions.add_parser("tag", help="Add a tag to multiple tasks.")
    bulk_tag.add_argument("tag", help="Tag name to add.")
    bulk_tag.add_argument("ids", type=int, nargs="+", help="Task IDs.")
    bulk_untag = bulk_actions.add_parser("untag", help="Remove a tag from multiple tasks.")
    bulk_untag.add_argument("tag", help="Tag name to remove.")
    bulk_untag.add_argument("ids", type=int, nargs="+", help="Task IDs.")
    bulk_delete = bulk_actions.add_parser("delete", help="Delete multiple tasks.")
    bulk_delete.add_argument("ids", type=int, nargs="+", help="Task IDs.")

    tpl_parser = subparsers.add_parser("template", help="Manage reusable task templates.")
    tpl_parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_TEMPLATES_PATH,
        help=f"Templates JSON file (default: {DEFAULT_TEMPLATES_PATH}).",
    )
    tpl_actions = tpl_parser.add_subparsers(dest="template_action", required=True)
    tpl_save = tpl_actions.add_parser("save", help="Save an existing task as a template.")
    tpl_save.add_argument("name", help="Template name.")
    tpl_save.add_argument("id", type=int, help="Source task ID.")
    tpl_actions.add_parser("list", help="List saved templates.")
    tpl_use = tpl_actions.add_parser("use", help="Create a task from a saved template.")
    tpl_use.add_argument("name", help="Template name.")
    tpl_use.add_argument("--title", default=None, help="Override task title.")
    tpl_use.add_argument("--due", default=None, help="Optional due date in YYYY-MM-DD format.")
    tpl_delete = tpl_actions.add_parser("delete", help="Delete a saved template.")
    tpl_delete.add_argument("name", help="Template name.")

    agenda_parser = subparsers.add_parser("agenda", help="Group pending tasks into schedule buckets.")
    agenda_parser.add_argument("--days", type=int, default=7, help="Upcoming window in days (default: 7).")
    agenda_parser.add_argument("--as-of", default=None, help="Reference date in YYYY-MM-DD format.")
    agenda_parser.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    agenda_parser.add_argument("--json", action="store_true", help="Output agenda as JSON.")

    deps_parser = subparsers.add_parser("deps", help="Show dependency graph summary.")
    deps_parser.add_argument("--json", action="store_true", help="Output summary as JSON.")

    board_parser = subparsers.add_parser("board", help="Display a simple text Kanban board.")
    board_parser.add_argument("--project", default=None, help="Filter board by project name.")

    view_parser = subparsers.add_parser("view", help="Manage saved filter presets.")
    view_parser.add_argument("--file", type=Path, default=DEFAULT_VIEWS_PATH)
    view_actions = view_parser.add_subparsers(dest="view_action", required=True)
    v_save = view_actions.add_parser("save", help="Save a named filter view.")
    v_save.add_argument("name", help="View name.")
    v_save.add_argument("--pending", action="store_true")
    v_save.add_argument("--ready", action="store_true")
    v_save.add_argument("--archived", action="store_true")
    v_save.add_argument("--priority", choices=VALID_PRIORITIES, default=None)
    v_save.add_argument("--tag", default=None)
    v_save.add_argument("--project", default=None)
    v_save.add_argument("--sort", choices=("id", "priority", "due_date"), default="id")
    v_save.add_argument("--due-before", default=None)
    view_actions.add_parser("list", help="List saved filter views.")
    v_run = view_actions.add_parser("run", help="Execute a saved filter view.")
    v_run.add_argument("name", help="View name.")
    v_run.add_argument("--json", action="store_true")
    v_del = view_actions.add_parser("delete", help="Delete a saved filter view.")
    v_del.add_argument("name", help="View name.")

    comp_parser = subparsers.add_parser("completion", help="Generate shell completion scripts.")
    comp_parser.add_argument("shell", choices=("bash", "zsh"), help="Target shell.")

    hist_parser = subparsers.add_parser("history", help="Show audit log events.")
    hist_parser.add_argument("--limit", type=int, default=20, help="Maximum entries to display.")
    hist_parser.add_argument("--json", action="store_true", help="Output events as JSON.")

    serve_parser = subparsers.add_parser("serve", help="Run a read-only local HTTP dashboard.")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    serve_parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000).")

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        store_path = args.store if args.store is not None else config.store
        if args.command == "add" and args.priority is None:
            args.priority = config.default_priority
        if args.command == "list" and args.sort is None:
            args.sort = config.default_sort
        manager = TaskManager(store_path, history_path=args.history)
        return _dispatch(args, manager)
    except json.JSONDecodeError as exc:
        print(f"Error: invalid JSON file ({exc.msg}).", file=sys.stderr)
        return 1
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def _dispatch(args: argparse.Namespace, manager: TaskManager) -> int:

    if args.command == "add":
        task = manager.add(
            args.title,
            priority=args.priority,
            due_date=args.due,
            tags=args.tags,
            notes=args.notes,
            recurrence=args.recur,
            estimate_minutes=args.estimate,
            project=args.project,
        )
        print(f"Added #{task.id} ({task.priority}): {task.title}")
        return 0

    if args.command == "list":
        tasks = manager.list_tasks(
            show_done=not args.pending,
            priority=args.priority,
            tag=args.tag,
            sort_by=args.sort,
            due_before=args.due_before,
            include_archived=args.archived,
            ready_only=args.ready,
            project=args.project,
        )
        if args.json:
            print(format_json_tasks(tasks))
            return 0
        if not tasks:
            print("No tasks found.")
            return 0
        use_color = should_color(args.color)
        for task in tasks:
            print(format_task(task, use_color=use_color))
        return 0

    if args.command == "done":
        task = manager.complete(args.id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Completed #{task.id}: {task.title}")
        return 0

    if args.command == "delete":
        removed = manager.delete(args.id)
        if not removed:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Deleted #{args.id}.")
        return 0

    if args.command == "edit":
        if (
            args.title is None
            and args.priority is None
            and args.due is None
            and args.tags is None
            and args.notes is None
            and args.recur is None
            and args.estimate is None
            and args.project is None
        ):
            print(
                "Provide --title, --priority, --due, --tag, --notes, --recur, --estimate, and/or --project to update a task."
            )
            return 1
        task = manager.edit(
            args.id,
            title=args.title,
            priority=args.priority,
            due_date=args.due,
            tags=args.tags,
            notes=args.notes,
            recurrence=args.recur,
            estimate_minutes=args.estimate,
            project=args.project,
        )
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Updated #{task.id} ({task.priority}): {task.title}")
        return 0

    if args.command == "projects":
        print(format_projects(manager.project_counts(include_archived=args.archived)))
        return 0

    if args.command == "log":
        task = manager.log_time(args.id, args.minutes)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Logged {args.minutes}m on #{task.id} (total: {task.logged_minutes}m).")
        return 0

    if args.command == "search":
        matches = manager.find(
            args.query,
            use_regex=args.regex,
            tag=args.tag,
            project=args.project,
        )
        if args.json:
            print(format_json_tasks(matches))
            return 0
        if not matches:
            print("No matching tasks found.")
            return 0
        for task in matches:
            print(format_task(task))
        return 0

    if args.command == "clear":
        removed = manager.clear_completed()
        print(f"Cleared {removed} completed task(s).")
        return 0

    if args.command == "stats":
        summary = manager.stats()
        if args.json:
            print(json.dumps(summary, indent=2))
            return 0
        print(format_stats(summary))
        return 0

    if args.command == "reopen":
        task = manager.reopen(args.id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Reopened #{task.id}: {task.title}")
        return 0

    if args.command == "overdue":
        tasks = manager.overdue(as_of=args.as_of)
        if args.json:
            print(format_json_tasks(tasks))
            return 0
        if not tasks:
            print("No overdue tasks.")
            return 0
        for task in tasks:
            print(format_task(task))
        return 0

    if args.command == "export":
        tasks = manager.list_tasks()
        if args.format == "csv":
            count = export_csv(tasks, args.output)
        elif args.format == "md":
            count = export_markdown(tasks, args.output)
        elif args.format == "tsv":
            count = export_tsv(tasks, args.output)
        elif args.format == "org":
            count = export_org(tasks, args.output)
        elif args.format == "html":
            count = export_html(tasks, args.output)
        elif args.format == "ics":
            count = export_ics(tasks, args.output)
        else:
            count = export_json(tasks, args.output)
        print(f"Exported {count} task(s) to {args.output}.")
        return 0

    if args.command == "import":
        if args.format == "csv":
            count = import_csv(manager, args.input)
        else:
            count = import_json(manager, args.input)
        print(f"Imported {count} task(s) from {args.input}.")
        return 0

    if args.command == "archive":
        if args.completed:
            count = manager.archive_completed()
            print(f"Archived {count} completed task(s).")
            return 0
        if args.id is None:
            print("Provide a task ID or --completed.")
            return 1
        task = manager.archive(args.id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Archived #{task.id}: {task.title}")
        return 0

    if args.command == "unarchive":
        task = manager.unarchive(args.id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Restored #{task.id}: {task.title}")
        return 0

    if args.command == "tags":
        print(format_tags(manager.tag_counts(include_archived=args.archived)))
        return 0

    if args.command == "show":
        task = manager.get(args.id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        if args.json:
            print(json.dumps(asdict(task), indent=2))
            return 0
        print(format_task_detail(task))
        return 0

    if args.command == "subtask":
        if args.subtask_action == "add":
            sub = manager.add_subtask(args.id, args.title)
            if sub is None:
                print(f"Task #{args.id} not found.")
                return 1
            print(f"Added subtask to #{args.id}: {sub.title}")
            return 0
        if args.subtask_action in ("done", "reopen"):
            sub = manager.set_subtask_done(
                args.id, args.index, done=(args.subtask_action == "done")
            )
            if sub is None:
                print(f"Subtask #{args.index} on task #{args.id} not found.")
                return 1
            label = "Completed" if sub.done else "Reopened"
            print(f"{label} subtask #{args.index} on #{args.id}: {sub.title}")
            return 0
        if args.subtask_action == "remove":
            if not manager.remove_subtask(args.id, args.index):
                print(f"Subtask #{args.index} on task #{args.id} not found.")
                return 1
            print(f"Removed subtask #{args.index} from #{args.id}.")
            return 0

    if args.command == "dup":
        clone = manager.duplicate(args.id)
        if clone is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Duplicated #{args.id} -> #{clone.id}: {clone.title}")
        return 0

    if args.command == "tag":
        if args.tag_action == "add":
            task = manager.add_tag(args.id, args.tag)
            verb = "Updated"
        else:
            task = manager.remove_tag(args.id, args.tag)
            verb = "Updated"
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        tag_str = ", ".join(task.tags) if task.tags else "-"
        print(f"{verb} tags on #{task.id}: {tag_str}")
        return 0

    if args.command == "block":
        task = manager.add_blocker(args.id, args.blocker_id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Task #{task.id} is now blocked by #{args.blocker_id}.")
        return 0

    if args.command == "unblock":
        task = manager.remove_blocker(args.id, args.blocker_id)
        if task is None:
            print(f"Task #{args.id} not found.")
            return 1
        print(f"Removed blocker #{args.blocker_id} from task #{task.id}.")
        return 0

    if args.command == "upcoming":
        tasks = manager.due_soon(days=args.days, as_of=args.as_of)
        if args.json:
            print(format_json_tasks(tasks))
            return 0
        if not tasks:
            print("No upcoming tasks.")
            return 0
        for task in tasks:
            print(format_task(task))
        return 0

    if args.command == "backup":
        if args.backup_action == "create":
            dest = create_backup(manager.store_path, backup_dir=args.dir, label=args.label)
            print(f"Created backup: {dest}")
            return 0
        if args.backup_action == "list":
            backups = list_backups(manager.store_path, backup_dir=args.dir)
            if not backups:
                print("No backups found.")
                return 0
            for path in backups:
                print(path)
            return 0
        if args.backup_action == "restore":
            dest = restore_backup(args.path, manager.store_path)
            print(f"Restored backup to: {dest}")
            return 0

    if args.command == "report":
        summary = build_report(manager, as_of=args.as_of)
        if args.json:
            print(json.dumps(summary, indent=2))
            return 0
        print(format_report(summary))
        return 0

    if args.command == "bulk":
        if args.bulk_action == "done":
            ids = manager.bulk_complete(args.ids)
            print(f"Completed {len(ids)} task(s): {', '.join(f'#{i}' for i in ids) or '-'}")
            return 0
        if args.bulk_action == "archive":
            ids = manager.bulk_archive(args.ids)
            print(f"Archived {len(ids)} task(s): {', '.join(f'#{i}' for i in ids) or '-'}")
            return 0
        if args.bulk_action == "tag":
            ids = manager.bulk_add_tag(args.ids, args.tag)
            print(f"Tagged {len(ids)} task(s) with #{args.tag.strip().lower()}.")
            return 0
        if args.bulk_action == "untag":
            ids = manager.bulk_remove_tag(args.ids, args.tag)
            print(f"Removed #{args.tag.strip().lower()} from {len(ids)} task(s).")
            return 0
        if args.bulk_action == "delete":
            ids = manager.bulk_delete(args.ids)
            print(f"Deleted {len(ids)} task(s): {', '.join(f'#{i}' for i in ids) or '-'}")
            return 0

    if args.command == "template":
        if args.template_action == "save":
            source = manager.get(args.id)
            if source is None:
                print(f"Task #{args.id} not found.")
                return 1
            save_template(args.name, source, path=args.file)
            print(f"Saved template '{args.name.strip().lower()}' from #{source.id}.")
            return 0
        if args.template_action == "list":
            templates = load_templates(path=args.file)
            if not templates:
                print("No templates found.")
                return 0
            for name, data in sorted(templates.items()):
                print(f"{name}: {data['title']} ({data.get('priority', 'medium')})")
            return 0
        if args.template_action == "use":
            task = apply_template(
                manager,
                args.name,
                title=args.title,
                due_date=args.due,
                path=args.file,
            )
            print(f"Created #{task.id} from template '{args.name.strip().lower()}': {task.title}")
            return 0
        if args.template_action == "delete":
            if not delete_template(args.name, path=args.file):
                print(f"Template '{args.name.strip().lower()}' not found.")
                return 1
            print(f"Deleted template '{args.name.strip().lower()}'.")
            return 0

    if args.command == "agenda":
        agenda = build_agenda(manager, as_of=args.as_of, days=args.days)
        if args.json:
            payload = {k: [asdict(t) for t in v] for k, v in agenda.items()}
            print(json.dumps(payload, indent=2))
            return 0
        print(format_agenda(agenda, use_color=should_color(args.color)))
        return 0

    if args.command == "deps":
        summary = dependency_summary(manager)
        if args.json:
            print(json.dumps(summary, indent=2))
            return 0
        print(format_dependency_summary(summary))
        return 0

    if args.command == "board":
        tasks = manager.list_tasks(include_archived=False, project=args.project)
        todo = [t for t in tasks if not t.done and not manager.is_blocked(t)]
        blocked = [t for t in tasks if not t.done and manager.is_blocked(t)]
        done = [t for t in tasks if t.done]
        print(format_board(todo, blocked, done))
        return 0

    if args.command == "view":
        if args.view_action == "save":
            save_view(
                args.name,
                pending=args.pending,
                ready=args.ready,
                archived=args.archived,
                priority=args.priority,
                tag=args.tag,
                project=args.project,
                sort_by=args.sort,
                due_before=args.due_before,
                path=args.file,
            )
            print(f"Saved view '{args.name.strip().lower()}'.")
            return 0
        if args.view_action == "list":
            print(format_views(load_views(path=args.file)))
            return 0
        if args.view_action == "run":
            preset = get_view(args.name, path=args.file)
            tasks = manager.list_tasks(**preset)
            if args.json:
                print(format_json_tasks(tasks))
                return 0
            if not tasks:
                print("No tasks found.")
                return 0
            for task in tasks:
                print(format_task(task))
            return 0
        if args.view_action == "delete":
            if not delete_view(args.name, path=args.file):
                print(f"View '{args.name.strip().lower()}' not found.")
                return 1
            print(f"Deleted view '{args.name.strip().lower()}'.")
            return 0

    if args.command == "completion":
        print(generate_completion(args.shell), end="")
        return 0

    if args.command == "history":
        log_path = args.history if args.history is not None else DEFAULT_HISTORY_PATH
        entries = read_history(log_path, limit=args.limit)
        if args.json:
            print(json.dumps(entries, indent=2))
            return 0
        if not entries:
            print("No history entries.")
            return 0
        for entry in entries:
            tid = f"#{entry['task_id']}" if entry.get("task_id") is not None else "-"
            print(f"{entry['timestamp']} [{entry['event']}] {tid} {entry.get('detail', '')}")
        return 0

    if args.command == "serve":
        server = make_server(manager, host=args.host, port=args.port)
        print(f"Serving dashboard on http://{args.host}:{args.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
