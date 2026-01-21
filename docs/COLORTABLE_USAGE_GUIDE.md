# ColorTable Usage Guide

## Purpose and Scope

`ColorTable` is a subclass of `PrettyTable` that provides **theme-based styling for table structure elements** (borders, junctions, and separators). It is designed for applying consistent visual themes to table borders, **not for coloring individual cell content**.

This guide clarifies:
- What ColorTable can do
- What ColorTable cannot do
- How to correctly color cell content
- Why certain approaches fail

---

## Table of Contents

1. [What ColorTable Does](#what-colortable-does)
2. [What ColorTable Does NOT Do](#what-colortable-does-not-do)
3. [The Theme System](#the-theme-system)
4. [Coloring Cell Content Correctly](#coloring-cell-content-correctly)
5. [Why Rich Markup Breaks Alignment](#why-rich-markup-breaks-alignment)
6. [Valid vs Invalid Usage Patterns](#valid-vs-invalid-usage-patterns)
7. [Technical Deep Dive](#technical-deep-dive)

---

## What ColorTable Does

ColorTable provides **theme-based styling** for the following table structure elements:

| Element | Description | Controlled by Theme |
|---------|-------------|---------------------|
| Vertical borders | The `|` characters between columns | ✓ Yes |
| Horizontal borders | The `-` characters in rows | ✓ Yes |
| Junction characters | The `+` characters at intersections | ✓ Yes |
| Default color | Overall table color | ✓ Yes |

### Example: Using Built-in Themes

```python
from prettytable.colortable import ColorTable, Themes

# Create a table with the OCEAN theme
table = ColorTable(theme=Themes.OCEAN)
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", "Active", 95])
table.add_row(["Bob", "Inactive", 82])
table.add_row(["Charlie", "Active", 91])

print(table)
```

**Output** (in a terminal that supports ANSI colors):
```
+----------+----------+-------+
|   Name   |  Status  | Score |   <- Borders colored with OCEAN theme
+----------+----------+-------+
|  Alice   |  Active  |  95   |
|   Bob    | Inactive |  82   |
| Charlie  |  Active  |  91   |
+----------+----------+-------+
```

The borders, junctions, and separator lines will appear in the theme's colors.

---

## What ColorTable Does NOT Do

ColorTable **cannot**:

1. ❌ **Color individual cell content** - There is no API to set cell-level colors
2. ❌ **Color specific rows or columns** - Theme applies to structure only
3. ❌ **Interpret markup in cell values** - Rich-style `[red]text[/red]` is treated as literal text
4. ❌ **Process HTML-style tags** - `<span>` tags become visible characters
5. ❌ **Provide per-cell styling callbacks** - No hooks into cell rendering

### Why These Limitations Exist

ColorTable's design is intentionally minimal:
- It only overrides `theme`, `update_theme()`, and `get_string()`
- It modifies `_vertical_char`, `_horizontal_char`, and `_junction_char`
- Cell content flows through the parent `PrettyTable` rendering unchanged

---

## The Theme System

### Built-in Themes

```python
from prettytable.colortable import Themes

# Available themes:
Themes.DEFAULT  # No colors (same as PrettyTable)
Themes.OCEAN    # Cyan/blue color scheme for borders
```

### Custom Themes

```python
from prettytable.colortable import ColorTable, Theme

# Define a custom theme
my_theme = Theme(
    default_color="",           # Empty = no default color
    vertical_char="|",          # Character for vertical borders
    vertical_color="31",        # Red (ANSI color code)
    horizontal_char="-",        # Character for horizontal borders
    horizontal_color="32",      # Green
    junction_char="+",          # Character for junctions
    junction_color="33",        # Yellow
)

table = ColorTable(theme=my_theme)
table.field_names = ["A", "B"]
table.add_row(["1", "2"])
print(table)
```

### Theme Color Format

Theme color values can be:
- Empty string `""` - No color
- ANSI code number as string: `"31"` (red), `"32"` (green), etc.
- Full ANSI escape sequence: `"\x1b[31m"` (red)

---

## Coloring Cell Content Correctly

### ✅ The Correct Approach: ANSI Escape Codes in Cell Values

PrettyTable **correctly handles ANSI escape codes** in cell values. The width calculation function strips these codes before measuring, so alignment is preserved.

```python
from prettytable import PrettyTable
# Also works with ColorTable

# ANSI color codes
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RESET = "\033[0m"

def colored(text, color):
    return f"{color}{text}{RESET}"

table = PrettyTable()
table.field_names = ["Status", "Count", "Trend"]
table.add_row([colored("PASS", GREEN), "142", colored("↑", GREEN)])
table.add_row([colored("FAIL", RED), "8", colored("↓", RED)])
table.add_row([colored("SKIP", YELLOW), "23", colored("→", YELLOW)])

print(table)
```

**Output** (with colors in terminal):
```
+--------+-------+-------+
| Status | Count | Trend |
+--------+-------+-------+
|  PASS  |  142  |   ↑   |   <- "PASS" appears green
|  FAIL  |   8   |   ↓   |   <- "FAIL" appears red
|  SKIP  |  23   |   →   |   <- "SKIP" appears yellow
+--------+-------+-------+
```

**Column alignment is correct** because PrettyTable strips ANSI codes before width calculation.

### Supported ANSI Code Formats

All of these work correctly:

| Format | Example | Description |
|--------|---------|-------------|
| Basic SGR | `\033[31m` | Standard colors (30-37, 40-47) |
| Bright colors | `\033[91m` | Bright/bold colors (90-97) |
| Multiple params | `\033[1;31m` | Bold + red |
| 256-color | `\033[38;5;208m` | 256-color palette |
| True color | `\033[38;2;255;128;0m` | 24-bit RGB |
| Reset | `\033[0m` | Reset all attributes |

---

## Why Rich Markup Breaks Alignment

### ❌ The Problem with Rich-Style Markup

```python
# THIS WILL BREAK ALIGNMENT
table = PrettyTable()
table.field_names = ["Status"]
table.add_row(["[green]PASS[/green]"])  # Rich markup
table.add_row(["FAIL"])                  # Plain text
print(table)
```

**Broken Output:**
```
+---------------------+
|       Status        |
+---------------------+
| [green]PASS[/green] |   <- Column is way too wide!
|        FAIL         |   <- Excessive padding
+---------------------+
```

### Why This Happens

1. **Width Calculation Phase**: PrettyTable calculates column widths based on cell content length
2. **Literal Text**: `[green]PASS[/green]` = 19 characters
3. **Stored Width**: Column width is set to 19 (or more)
4. **Rendering Phase**: Table is rendered with this width
5. **Rich Processing**: If you later pipe through Rich, it renders as 4 visible characters
6. **Mismatch**: The 4-character "PASS" is in a 19-character-wide column

### The Core Issue

PrettyTable's width calculation happens **before** any external rendering. The regex that strips escape codes only recognizes:
- `\033[<numbers>m` - ANSI SGR codes
- `\033(B` - ASCII character set selection

It does NOT recognize:
- `[color]...[/color]` - Rich markup
- `<tag>...</tag>` - HTML-style tags
- Any other markup language

### This Cannot Be Fixed By Post-Processing

Once `get_string()` returns, the column widths are already "baked in" to the output string. Post-processing (like piping through Rich) cannot:
- Remove the extra padding
- Realign columns
- Fix the table structure

---

## Valid vs Invalid Usage Patterns

### ✅ Valid Patterns

| Pattern | Example | Why It Works |
|---------|---------|--------------|
| Standard ANSI | `\033[31mRed\033[0m` | Regex strips it |
| 256-color ANSI | `\033[38;5;196mRed\033[0m` | Regex strips it |
| True color ANSI | `\033[38;2;255;0;0mRed\033[0m` | Regex strips it |
| Multiple colors per cell | `\033[31mR\033[32mG\033[34mB\033[0m` | Each code stripped |
| Nested formatting | `\033[1m\033[31mBold Red\033[0m` | All codes stripped |
| ColorTable + ANSI cells | Theme + `\033[31m` in cells | Both work together |

### ❌ Invalid Patterns

| Pattern | Example | Why It Fails |
|---------|---------|--------------|
| Rich markup | `[red]text[/red]` | Not ANSI, counted as 15 chars |
| HTML tags | `<b>text</b>` | Not ANSI, counted as 11 chars |
| Termcolor functions | `colored("text", "red")` | Returns ANSI, actually works! |
| Click styles | Pre-rendered strings | Usually works (returns ANSI) |
| Colorama + init() | With ANSI output | Works on Windows after init() |

**Note**: Libraries that output ANSI codes (termcolor, colorama, click) will work. Libraries that use markup (Rich console markup without pre-rendering) will not.

---

## Technical Deep Dive

### Width Calculation Flow

```
get_string()
    │
    ├─► _format_rows()     # Convert values to strings
    │
    ├─► _compute_widths()  # Calculate column widths
    │       │
    │       └─► _get_size()
    │               │
    │               └─► _str_block_width()
    │                       │
    │                       └─► wcwidth.wcswidth(_re.sub("", val))
    │                                              │
    │                                              └─► Strips: \033[<n>m
    │
    └─► _stringify_*()     # Render table using stored widths
```

### The Critical Regex

Location: `prettytable.py` line 63

```python
_re = re.compile(r"\033\[[0-9;]*m|\033\(B")
```

This regex matches:
- `\033\[` - ESC + `[` (CSI introducer)
- `[0-9;]*` - Any sequence of digits and semicolons
- `m` - SGR command terminator
- OR `\033\(B` - ASCII character set selection

### Why ColorTable Can't Help

ColorTable's source (simplified):

```python
class ColorTable(PrettyTable):
    def __init__(self, field_names=None, **kwargs):
        super().__init__(field_names=field_names, **kwargs)
        self.theme = kwargs.get("theme") or Themes.DEFAULT

    def update_theme(self):
        # Only modifies structure characters
        self._vertical_char = theme.vertical_color + "|" + RESET
        self._horizontal_char = theme.horizontal_color + "-" + RESET
        self._junction_char = theme.junction_color + "+" + RESET

    def get_string(self, **kwargs):
        return super().get_string(**kwargs) + RESET_CODE
```

Cell content is handled entirely by the parent `PrettyTable` class. ColorTable has no involvement in cell rendering.

---

## Summary

| Feature | PrettyTable | ColorTable |
|---------|-------------|------------|
| Plain text cells | ✓ | ✓ |
| ANSI-colored cells | ✓ | ✓ |
| Themed borders | ✗ | ✓ |
| Rich markup cells | ✗ | ✗ |
| Per-cell color API | ✗ | ✗ |

**Bottom Line**: To color cell content, use ANSI escape codes directly in your cell values. This works with both PrettyTable and ColorTable, and column widths will be calculated correctly.

---

## Quick Reference

### Helper Function for Colored Cells

```python
def color(text, fg=None, bg=None, bold=False, underline=False):
    """Apply ANSI colors to text for use in PrettyTable cells."""
    codes = []
    if bold:
        codes.append("1")
    if underline:
        codes.append("4")
    if fg:
        codes.append(str(fg))
    if bg:
        codes.append(str(bg))
    
    if not codes:
        return text
    
    return f"\033[{';'.join(codes)}m{text}\033[0m"

# Usage
table = PrettyTable()
table.field_names = ["Status"]
table.add_row([color("OK", fg=32)])           # Green
table.add_row([color("ERROR", fg=31, bold=True)])  # Bold red
```

### Common Color Codes

| Code | Foreground | Background |
|------|------------|------------|
| Black | 30 | 40 |
| Red | 31 | 41 |
| Green | 32 | 42 |
| Yellow | 33 | 43 |
| Blue | 34 | 44 |
| Magenta | 35 | 45 |
| Cyan | 36 | 46 |
| White | 37 | 47 |
| **Bright** | +60 | +60 |
