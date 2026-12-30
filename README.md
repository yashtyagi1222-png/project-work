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
# Add a task
python3 -m src.cli add "Plan project milestones"

# List all tasks (or only pending ones)
python3 -m src.cli list
python3 -m src.cli list --pending

# Mark a task as completed
python3 -m src.cli done 1

# Delete a task
python3 -m src.cli delete 1
```

By default, tasks are stored in `tasks.json`. Pass `--store path/to/file.json` before the command to use a custom location.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Status

Initial setup (`v0.1.0`) is complete. See `CHANGELOG.md` for details.