"""Unit tests for shell completion generator in src/completions.py."""

import unittest

from src.completions import generate_completion


class TestCompletions(unittest.TestCase):
    def test_bash_and_zsh_completions(self) -> None:
        bash = generate_completion("bash")
        self.assertIn("complete -F", bash)
        self.assertIn("agenda", bash)
        zsh = generate_completion("zsh")
        self.assertIn("#compdef task-cli", zsh)
        self.assertIn("board", zsh)

    def test_unsupported_shell_raises(self) -> None:
        with self.assertRaises(ValueError):
            generate_completion("fish")


if __name__ == "__main__":
    unittest.main()
