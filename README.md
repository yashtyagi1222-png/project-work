# project-work

A clean, lightweight workspace containing project documentation, standard configuration, and a dependency-free command-line task manager built with Python.

## Project Structure

```text
project-work/
├── src/
│   ├── task_manager.py   # Core task storage and operations
│   └── cli.py            # Command-line interface
├── tests/
│   └── test_task_manager.py
├── .editorconfig
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Requirements

- Python 3.8 or later (standard library only, no external packages required)

## Usage

```bash
# Add a task (with optional priority: low, medium, high)
python3 -m src.cli add "Plan project milestones" --priority high

# List tasks (optionally filter by pending status or priority)
python3 -m src.cli list
python3 -m src.cli list --pending --priority high

# Edit a task title or priority
python3 -m src.cli edit 1 --title "Finalize milestones" --priority medium

# Search tasks by keyword
python3 -m src.cli search "milestones"

# Mark a task as completed
python3 -m src.cli done 1

# Show summary statistics
python3 -m src.cli stats

# Clear all completed tasks
python3 -m src.cli clear

# Delete a task by ID
python3 -m src.cli delete 1
```

By default, tasks are stored in `tasks.json`. Pass `--store path/to/file.json` before the command to use a custom location.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Status

`v0.2.0` is available with priority levels, editing, search, summary stats, CLI integration tests, and GitHub Actions CI. See `CHANGELOG.md` for details.