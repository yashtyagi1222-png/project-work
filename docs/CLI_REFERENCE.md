# CLI Reference

Run commands using `python3 -m src.cli [global options] <command> [args]`.

## Global Options

| Flag | Description |
| --- | --- |
| `--config PATH` | Optional JSON config file (defaults to `taskrc.json` if present) |
| `--store PATH` | Path to the JSON task store (default: `tasks.json`) |

## Config File Format (`taskrc.json`)

```json
{
  "store": "tasks.json",
  "default_priority": "medium",
  "default_sort": "id"
}
```

## Commands

- `add <title> [--priority low|medium|high] [--due YYYY-MM-DD] [--tag TAG]... [--notes TEXT] [--recur daily|weekly|monthly]`
- `list [--pending] [--priority LEVEL] [--tag TAG] [--due-before YYYY-MM-DD] [--sort id|priority|due_date] [--archived] [--json]`
- `show <id> [--json]`
- `edit <id> [--title TEXT] [--priority LEVEL] [--due YYYY-MM-DD|""] [--tag TAG]... [--notes TEXT] [--recur CADENCE|""]`
- `done <id>` (recurring tasks automatically schedule their next pending occurrence)
- `reopen <id>`
- `delete <id>`
- `dup <id>`
- `search <query> [--json]`
- `subtask add <id> <title>`
- `subtask done|reopen|remove <id> <index>`
- `tag add|remove <id> <tag>`
- `tags [--archived]`
- `archive [id] [--completed]`
- `unarchive <id>`
- `overdue [--as-of YYYY-MM-DD] [--json]`
- `stats [--json]`
- `clear`
- `export <output> [--format json|csv|md]`
- `import <input> [--format json|csv]`
