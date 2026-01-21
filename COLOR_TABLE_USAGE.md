# ColorTable Usage Guide

ColorTable is a thin wrapper around PrettyTable that injects ANSI color codes into the **table structure** (borders, junctions, horizontal and vertical lines). It does not color user data. Column widths and cell alignment are still computed by PrettyTable based on the raw strings you provide.

## What ColorTable Can Do
- Apply ANSI coloring to border characters using a `Theme` (see `prettytable/colortable.py`).
- Keep the underlying layout identical to PrettyTable; stripping ANSI codes from a ColorTable rendering yields the same ASCII table.
- Work with any PrettyTable formatting options (alignment, padding, titles, styles) because it does not alter width calculations.

### Minimal Example (structural theming)
```python
from prettytable.colortable import ColorTable, Themes

table = ColorTable(["name", "status"], theme=Themes.OCEAN)
table.add_row(["alpha", "WARN"])
table.add_row(["beta", "OK"])
print(table)
```
- Borders and junctions are colored; cell text remains unchanged.
- Removing ANSI sequences from the output leaves the exact PrettyTable layout.

## What ColorTable Cannot Do
- It does **not** apply color to individual cell contents; user data is emitted exactly as provided.
- It does **not** change how column widths are computed; widths are calculated from the raw strings before any terminal interprets color codes.
- It cannot fix misalignment caused by passing strings that contain non-visible markup (for example, Rich markup). When such markup is stripped or interpreted later, the visible width shrinks but the precomputed table widths stay large, producing ragged columns.

## Recommended Patterns
- To color table structure only: use `ColorTable` with a built-in or custom `Theme`.
- To color specific cell contents: embed ANSI SGR sequences directly in your cell strings (e.g., `"\x1b[31mFAIL\x1b[0m"`). PrettyTable ignores these sequences when computing widths, so alignment stays stable.

## Unsupported / Invalid Patterns
- Feeding PrettyTable strings that include rich-text markup or control codes it does not strip (for example, `[red]FAIL[/]` intended for Rich). PrettyTable counts those characters toward width, but rich renderers hide them, so borders and columns no longer line up.
- Expecting ColorTable to parse or inject colors into cell data; it is intentionally limited to styling table borders.
