import re
import wcwidth
import pytest

from prettytable.prettytable import PrettyTable, _get_size, _str_block_width
from prettytable.colortable import ColorTable, Themes

ANSI_RE = re.compile(r"\033\[[0-9;]*m|\033\(B")


def strip_ansi(s: str) -> str:
    return ANSI_RE.sub("", s)


def parse_hrule(hrule: str):
    """Return list of column slot widths (including padding) from an hrule line.

    Example: '+-----+---+' -> [5,3]
    Works even if hrule contains ANSI color codes for border styling.
    """
    clean = strip_ansi(hrule)
    if not clean:
        return []
    # Remove first/last junction chars (usually '+', sometimes '|') without stripping dashes
    core = clean[1:-1] if len(clean) >= 2 else clean
    # Try common junction delimiters
    if "+" in core:
        segments = [seg for seg in core.split("+") if seg]
    elif "|" in core:
        segments = [seg for seg in core.split("|") if seg]
    else:
        # Fallback: treat entire core as one segment
        segments = [core]
    return [len(seg) for seg in segments]


def visible_cell_width(cell: str) -> int:
    return wcwidth.wcswidth(strip_ansi(cell))


def test__get_size_strips_ansi_sgr_sequences():
    colored = "\x1b[31mFAIL\x1b[0m"
    w, h = _get_size(colored)
    assert w == 4  # visible width of FAIL
    assert h == 1


def test__get_size_does_not_strip_rich_markup():
    rich_markup = "[red]FAIL[/red]"
    w, h = _get_size(rich_markup)
    # All characters counted because regex only strips ANSI escape codes
    assert w == len(rich_markup)
    assert h == 1
    # Demonstrate mismatch with visible semantic width
    assert w > wcwidth.wcswidth("FAIL")


def test_prettytable_with_ansi_colored_cell_content_aligns_correctly():
    t = PrettyTable()
    t.field_names = ["Name", "Status", "Notes"]
    t.add_row(["TaskA", "\x1b[32mOK\x1b[0m", "short"])
    t.add_row(["TaskB", "\x1b[31mFAIL\x1b[0m", "longer note"])
    out = t.get_string()

    # Grab the top hrule and header line
    lines = out.splitlines()
    top = lines[0]
    header = lines[1]
    hrule_widths = parse_hrule(top)

    # After stripping ANSI from the header line, each cell content should be
    # centered within its column width (minus padding on both sides)
    clean_header = strip_ansi(header)
    # Split header row by vertical bars (ignore first/last empty splits)
    header_cells = [c for c in clean_header.split("|")[1:-1]]
    # Remove padding spaces around each header cell
    header_cells = [c.rstrip() for c in header_cells]
    header_cells = [c.lstrip() for c in header_cells]

    # Column widths include both l/r padding (default is 1 each)
    padding = 2
    for idx, field in enumerate(t.field_names):
        expected_width = hrule_widths[idx] - padding
        assert expected_width >= len(field)
        # The stripped header cell should exactly match the field name padded to expected_width
        assert field in header_cells[idx]
        assert len(header_cells[idx].strip()) == len(field)

    # Check data row alignment for the colored cell
    data_line = next(line for line in lines if line.startswith("| ") and "TaskA" in line)
    data_line_clean = strip_ansi(data_line)
    data_cells = [c for c in data_line_clean.split("|")[1:-1]]
    data_cells = [c.rstrip() for c in data_cells]
    data_cells = [c.lstrip() for c in data_cells]
    # Status cell visible width should match sans-ANSI content
    status_visible = visible_cell_width("\x1b[32mOK\x1b[0m")
    assert status_visible == 2
    assert len(data_cells[1].strip()) == status_visible


def test_rich_markup_in_cells_leads_to_miscomputed_width():
    """
    Rich markup tags are treated as literal text by PrettyTable,
    so width inflates and later rendering with Rich will misalign.
    """
    t = PrettyTable()
    t.field_names = ["Status", "Message"]
    t.add_row(["[green]OK[/green]", "done"])
    t.add_row(["[red]FAIL[/red]", "broken"])
    out = t.get_string()

    lines = out.splitlines()
    hrule_widths = parse_hrule(lines[0])

    # Width computed by PrettyTable for the Status column (minus padding)
    padding = 2
    status_width_computed = hrule_widths[0] - padding
    # Visible width if Rich renders the markup as colors
    status_visible_ok = wcwidth.wcswidth("OK")

    assert status_width_computed > status_visible_ok

    # The literal string contains markup brackets; check that table output includes them
    assert "[green]" in out
    assert "[red]" in out

    # If a Rich Console interprets markup, columns will visually shift left
    pytest.importorskip("rich")
    from rich.console import Console
    console = Console(color_system=None, width=80, record=True)
    console.print(out, markup=True)
    rendered = console.export_text()
    # Once Rich strips markup and emits SGR, the visible width of the status cell shrinks
    rendered_lines = rendered.splitlines()
    rendered_hrule = rendered_lines[0]
    # Find first rendered data line (starts with '|') that contains OK
    rendered_status_line = next(line for line in rendered_lines if line.startswith("|") and "OK" in line)
    # Strip ANSI from rendered
    rendered_status_line_clean = strip_ansi(rendered_status_line)
    # Extract the status cell visible text between first two vertical bars
    parts = rendered_status_line_clean.split("|")
    # parts: ['', ' OK ', '   done  ', ''] typically
    assert len(parts) >= 3
    status_cell = parts[1]
    assert status_cell.strip() == "OK"
    # But the hrule still spans the larger computed width -> misalignment
    assert len(strip_ansi(rendered_hrule)) >= len(rendered_status_line_clean)


def test_colortable_colors_structure_not_data():
    ct = ColorTable(field_names=["Item", "Value"], theme=Themes.OCEAN)
    ct.add_row(["foo", 1])
    ct.add_row(["bar", 2])
    out = ct.get_string()

    # Border characters should include ANSI escape codes
    assert "\x1b[" in out

    # Data cells remain unmodified except for default_color (if set)
    # Themes.OCEAN sets default_color="96" (SGR bright cyan)
    # The default color will wrap everything, but per-cell coloring is not provided.
    # Verify that the plain text data is intact when stripping ANSI.
    clean = strip_ansi(out)
    assert "foo" in clean
    assert "bar" in clean

    # Column widths should be based on the raw cell text, unaffected by border coloring
    lines = out.splitlines()
    hrule_widths = parse_hrule(lines[0])
    padding = 2
    # The widest of 'foo' (3) and header 'Item' (4)
    assert hrule_widths[0] - padding >= len("Item")
    assert hrule_widths[1] - padding >= len("Value")


def test_colortable_does_not_change_width_calculation_for_cells():
    """ColorTable only injects colors into structural characters; cell width logic identical."""
    plain = PrettyTable(field_names=["Label"]).add_row
    ct = ColorTable(field_names=["Label"]).add_row
    # Build tables with same data
    t_plain = PrettyTable(field_names=["Label"])
    t_plain.add_row(["abc"])
    t_color = ColorTable(field_names=["Label"], theme=Themes.OCEAN)
    t_color.add_row(["abc"])

    out_plain = t_plain.get_string()
    out_color = t_color.get_string()

    plain_hrule = parse_hrule(out_plain.splitlines()[0])[0]
    color_hrule = parse_hrule(out_color.splitlines()[0])[0]
    assert plain_hrule == color_hrule

