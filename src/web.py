"""Zero-dependency read-only HTTP server and JSON API for task inspection."""

from __future__ import annotations

import html
import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Tuple

from src.analytics import build_report
from src.task_manager import TaskManager


def render_dashboard_html(manager: TaskManager) -> str:
    """Render a standalone HTML dashboard for the current task store."""
    report = build_report(manager)
    rows = []
    for task in manager.list_tasks(include_archived=False, sort_by="priority"):
        state = "Done" if task.done else ("Blocked" if manager.is_blocked(task) else "Todo")
        proj = html.escape(task.project or "-")
        due = html.escape(task.due_date or "-")
        tags = html.escape(", ".join(task.tags) or "-")
        rows.append(
            f"<tr><td>#{task.id}</td><td>{html.escape(task.title)}</td>"
            f"<td>{state}</td><td>{html.escape(task.priority)}</td>"
            f"<td>{proj}</td><td>{due}</td><td>{tags}</td></tr>"
        )
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<title>project-work Dashboard</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem}"
        ".stats{display:flex;gap:1rem;margin-bottom:1.5rem;flex-wrap:wrap}"
        ".card{border:1px solid #d0d7de;border-radius:8px;padding:.75rem 1rem;min-width:110px}"
        "table{border-collapse:collapse;width:100%}"
        "th,td{border:1px solid #d0d7de;padding:.5rem;text-align:left}"
        "th{background:#f6f8fa}</style></head><body>"
        "<h1>project-work Dashboard</h1>"
        "<div class='stats'>"
        f"<div class='card'><strong>Total</strong><div>{report['total']}</div></div>"
        f"<div class='card'><strong>Completed</strong><div>{report['completed']}</div></div>"
        f"<div class='card'><strong>Pending</strong><div>{report['pending']}</div></div>"
        f"<div class='card'><strong>Overdue</strong><div>{report['overdue']}</div></div>"
        f"<div class='card'><strong>Blocked</strong><div>{report['blocked']}</div></div>"
        "</div><table><thead><tr><th>ID</th><th>Title</th><th>State</th>"
        "<th>Priority</th><th>Project</th><th>Due</th><th>Tags</th></tr></thead><tbody>"
        + "\n".join(rows)
        + "</tbody></table></body></html>\n"
    )


def handle_api_request(manager: TaskManager, path: str) -> Tuple[int, str, bytes]:
    """Return (status_code, content_type, body_bytes) for a supported route."""
    if path == "/":
        return HTTPStatus.OK, "text/html; charset=utf-8", render_dashboard_html(manager).encode("utf-8")
    if path == "/api/tasks":
        payload = [asdict(task) for task in manager.list_tasks(include_archived=True)]
        return HTTPStatus.OK, "application/json", json.dumps(payload, indent=2).encode("utf-8")
    if path == "/api/report":
        payload = build_report(manager)
        return HTTPStatus.OK, "application/json", json.dumps(payload, indent=2).encode("utf-8")
    return HTTPStatus.NOT_FOUND, "application/json", b'{"error": "not found"}'


def make_server(manager: TaskManager, host: str = "127.0.0.1", port: int = 8000) -> HTTPServer:
    """Create a configured read-only HTTPServer backed by manager."""

    class TaskHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            status, ctype, body = handle_api_request(manager, self.path.split("?", 1)[0])
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

    return HTTPServer((host, port), TaskHandler)
