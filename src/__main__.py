"""Allow running the task manager CLI via `python3 -m src`."""

from src.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
