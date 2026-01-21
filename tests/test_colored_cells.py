import re
import unittest

from prettytable import PrettyTable
from prettytable.colortable import ColorTable, Themes

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
MARKUP_RE = re.compile(r"\[/?[^\]]+\]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def strip_markup(text: str) -> str:
    return MARKUP_RE.sub("", text)


class ColoredCellBehaviorTests(unittest.TestCase):
    def test_ansi_colored_cells_keep_layout(self):
        table = PrettyTable(["name", "status"])
        table.add_row(["alpha", "\x1b[31mFAIL\x1b[0m"])
        table.add_row(["beta", "\x1b[32mOK\x1b[0m"])

        rendered = table.get_string()
        visible = strip_ansi(rendered)
        lines = [line for line in visible.splitlines() if line]

        # Widths remain stable after stripping ANSI sequences because PrettyTable
        # excludes them during width calculation.
        self.assertGreater(len(lines), 0)
        self.assertEqual(len({len(line) for line in lines}), 1)
        self.assertIn("\x1b[31mFAIL\x1b[0m", rendered)

    def test_rich_markup_cells_break_layout_when_interpreted(self):
        table = PrettyTable(["name", "status"])
        table.add_row(["alpha", "[red]FAIL[/]"])
        table.add_row(["beta", "[green]OK[/]"])

        rendered = table.get_string()
        interpreted = strip_markup(rendered)
        lines = [line for line in interpreted.splitlines() if line]

        # Removing markup (as rich renderers would) shortens data lines without
        # changing hrules, so lengths diverge and alignment is lost.
        self.assertNotEqual(len({len(line) for line in lines}), 1)

    def test_colortable_colors_structure_only(self):
        plain = PrettyTable(["name", "status"])
        plain.add_row(["alpha", "WARN"])
        plain.add_row(["beta", "OK"])

        colored = ColorTable(["name", "status"], theme=Themes.OCEAN)
        colored.add_row(["alpha", "WARN"])
        colored.add_row(["beta", "OK"])

        plain_rendered = plain.get_string()
        colored_rendered = colored.get_string()

        # Border theming injects ANSI codes but keeps the underlying layout identical
        # once color codes are stripped, demonstrating it does not color cell content
        # or influence width calculations.
        self.assertIn("\x1b[", colored_rendered)
        self.assertEqual(strip_ansi(colored_rendered), plain_rendered)


if __name__ == "__main__":
    unittest.main()
