# CLI Reference

Run commands using `python3 -m src [global options] <command> [args]` (or `python3 -m src.cli`).

## Global Options

| Flag | Description |
| --- | --- |
| `--config PATH` | Optional JSON config file (defaults to `taskrc.json` if present) |
| `--store PATH` | Path to the JSON task store (default: `tasks.json`) |
| `--history PATH` | Optional append-only JSONL audit history log |

## Config File Format (`taskrc.json`)

```json
{
  "store": "tasks.json",
  "default_priority": "medium",
  "default_sort": "id"
}
```

## Commands

- `add <title> [--priority low|medium|high] [--due YYYY-MM-DD] [--tag TAG]... [--notes TEXT] [--recur daily|weekly|monthly] [--estimate MINUTES] [--project NAME]`
- `list [--pending] [--ready] [--priority LEVEL] [--tag TAG] [--project NAME] [--due-before YYYY-MM-DD] [--sort id|priority|due_date] [--archived] [--color auto|always|never] [--json]`
- `show <id> [--json]`
- `edit <id> [--title TEXT] [--priority LEVEL] [--due YYYY-MM-DD|""] [--tag TAG]... [--notes TEXT] [--recur CADENCE|""] [--estimate MINUTES] [--project NAME|""]`
- `projects [--archived]`
- `log <id> <minutes>`
- `block <id> <blocker_id>`
- `unblock <id> <blocker_id>`
- `deps [--json]`
- `board [--project NAME]`
- `agenda [--days N] [--as-of YYYY-MM-DD] [--color auto|always|never] [--json]`
- `done <id>` (recurring tasks automatically schedule their next pending occurrence)
- `reopen <id>`
- `delete <id>`
- `dup <id>`
- `bulk done|archive|delete <id>...`
- `bulk tag|untag <tag> <id>...`
- `view [--file PATH] save <name> [--pending] [--ready] [--archived] [--priority LEVEL] [--tag TAG] [--project NAME] [--sort KEY] [--due-before DATE]`
- `view [--file PATH] list`
- `view [--file PATH] run <name> [--json]`
- `view [--file PATH] delete <name>`
- `template [--file PATH] save <name> <id>`
- `template [--file PATH] list`
- `template [--file PATH] use <name> [--title TEXT] [--due YYYY-MM-DD]`
- `template [--file PATH] delete <name>`
- `search <query> [--regex] [--tag TAG] [--project NAME] [--json]`
- `subtask add <id> <title>`
- `subtask done|reopen|remove <id> <index>`
- `tag add|remove <id> <tag>`
- `tags [--archived]`
- `archive [id] [--completed]`
- `unarchive <id>`
- `upcoming [--days N] [--as-of YYYY-MM-DD] [--json]`
- `overdue [--as-of YYYY-MM-DD] [--json]`
- `backup create [--dir DIR] [--label NAME]`
- `backup list [--dir DIR]`
- `backup restore <path>`
- `history [--limit N] [--json]`
- `stats [--json]`
- `report [--as-of YYYY-MM-DD] [--json]`
- `clear`
- `export <output> [--format json|csv|tsv|md|org|html|ics]`
- `import <input> [--format json|csv]`
- `completion bash|zsh`
- `serve [--host 127.0.0.1] [--port 8000]`
