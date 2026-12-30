"""Shell completion script generators for bash and zsh."""

from __future__ import annotations

CLI_COMMANDS = (
    "add",
    "list",
    "show",
    "edit",
    "done",
    "reopen",
    "delete",
    "dup",
    "search",
    "subtask",
    "tag",
    "tags",
    "projects",
    "log",
    "block",
    "unblock",
    "archive",
    "unarchive",
    "upcoming",
    "overdue",
    "agenda",
    "deps",
    "board",
    "view",
    "bulk",
    "template",
    "backup",
    "history",
    "stats",
    "report",
    "clear",
    "export",
    "import",
    "completion",
)


def generate_completion(shell: str) -> str:
    """Return a shell completion script for bash or zsh."""
    words = " ".join(CLI_COMMANDS)
    if shell == "bash":
        return (
            "_project_work_completions() {\n"
            "  local cur=\"${COMP_WORDS[COMP_CWORD]}\"\n"
            f"  local opts=\"{words}\"\n"
            "  COMPREPLY=( $(compgen -W \"${opts}\" -- \"${cur}\") )\n"
            "}\n"
            "complete -F _project_work_completions task-cli\n"
        )
    if shell == "zsh":
        return (
            "#compdef task-cli\n"
            "_task_cli() {\n"
            f"  local -a commands=({words})\n"
            "  _describe 'command' commands\n"
            "}\n"
            "_task_cli \"$@\"\n"
        )
    raise ValueError(f"Unsupported shell '{shell}'. Choose from: bash, zsh.")
