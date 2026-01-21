# Quick Reference: Colored Cell Content in PrettyTable

## ✅ What Works

### 1. ANSI Escape Codes (Recommended)

```python
from prettytable import PrettyTable

# Define ANSI color codes
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
RESET = "\033[0m"

# Create table with colored content
table = PrettyTable()
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
table.add_row(["Charlie", f"{YELLOW}Pending{RESET}", "0"])

print(table)
```

**Result**: ✓ Correct widths, ✓ Stable alignment, ✓ Colors displayed

### 2. ColorTable for Structure + ANSI for Content

```python
from prettytable.colortable import ColorTable, Theme

RED = "\033[31m"
GREEN = "\033[32m"
RESET = "\033[0m"

# Create table with themed borders AND colored content
table = ColorTable()
table.theme = Theme(
    vertical_color="34",    # Blue borders
    horizontal_color="34"
)
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])

print(table)
```

**Result**: ✓ Colored borders, ✓ Colored content, ✓ Both work independently

### 3. Post-Render Coloring

```python
from prettytable import PrettyTable

RED = "\033[31m"
GREEN = "\033[32m"
RESET = "\033[0m"

# Create table with plain content
table = PrettyTable()
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", "Pass", "95"])
table.add_row(["Bob", "Fail", "42"])

# Generate table, then apply colors
output = table.get_string()
colored = output.replace("Pass", f"{GREEN}Pass{RESET}")
colored = colored.replace("Fail", f"{RED}Fail{RESET}")

print(colored)
```

**Result**: ✓ Guaranteed correct widths, ✓ Flexible coloring

---

## ❌ What Doesn't Work

### 1. Rich-Style Markup (INVALID)

```python
# ❌ WRONG - This breaks column widths
table.add_row(["Alice", "[green]Pass[/green]", "95"])
```

**Problem**: 
- Markup `[green]...[/green]` is counted as visible text
- Column becomes 19 characters wide instead of 4
- PrettyTable is not a Rich text renderer

**Solution**: Use ANSI codes instead, or use Rich's native Table class

### 2. HTML Tags (INVALID)

```python
# ❌ WRONG - Tags displayed as literal text
table.add_row(["Alice", "<span style='color:green'>Pass</span>", "95"])
```

**Problem**:
- HTML not rendered in terminal
- Tags counted in width calculation
- Wrong output format

**Solution**: Use ANSI codes for terminal output

### 3. Using ColorTable for Cell Content (INVALID)

```python
# ❌ WRONG - ColorTable doesn't color cell content
table = ColorTable()
table.theme = Themes.OCEAN  # Only colors borders, not content!
table.add_row(["Alice", "Pass", "95"])  # This stays uncolored
```

**Problem**: ColorTable only colors table structure (borders), not data

**Solution**: Use ANSI codes in your data + ColorTable for borders

---

## Common ANSI Color Codes

```python
# Text Colors
BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

# Bright Text Colors
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"

# Background Colors
BG_RED = "\033[41m"
BG_GREEN = "\033[42m"
BG_YELLOW = "\033[43m"
BG_BLUE = "\033[44m"

# Styles
BOLD = "\033[1m"
DIM = "\033[2m"
ITALIC = "\033[3m"
UNDERLINE = "\033[4m"

# Reset
RESET = "\033[0m"

# Usage
f"{BOLD}{RED}Bold Red Text{RESET}"
f"{BG_GREEN}{BLACK}Black text on green background{RESET}"
```

---

## Design Boundaries

### PrettyTable is designed for:
- ✓ Plain text tables
- ✓ ANSI escape sequences (matching pattern `\033\[[0-9;]*m|\033\(B`)
- ✓ Terminal output
- ✓ Width calculation on visible characters

### PrettyTable is NOT designed for:
- ✗ Rich text markup
- ✗ HTML rendering
- ✗ Markdown processing
- ✗ Browser output

### ColorTable is designed for:
- ✓ Table structure theming (borders, dividers, junctions)
- ✓ Visual consistency across tables
- ✓ Professional CLI appearance

### ColorTable is NOT designed for:
- ✗ Cell content coloring
- ✗ Per-column formatting
- ✗ Conditional data highlighting

---

## When to Use Each Approach

| Scenario | Recommended Approach |
|----------|---------------------|
| Simple status coloring | ANSI codes in data |
| Professional CLI tool | ColorTable + ANSI codes |
| Complex coloring rules | Post-render processing |
| Maximum compatibility | Plain text + conditional coloring |
| Rich text output needed | Use Rich library instead |

---

## Testing Your Usage

Run the comprehensive test suite:

```bash
# Windows PowerShell
.\run_tests.ps1

# Linux/Mac/Python
python run_tests.py
```

See [test_colored_content.py](test_colored_content.py) for examples of valid and invalid patterns.

---

## Further Reading

- [ANALYSIS.md](ANALYSIS.md) - Complete technical analysis
- [COLORTABLE_GUIDE.md](COLORTABLE_GUIDE.md) - Detailed ColorTable documentation
- [README.md](README.md) - Main PrettyTable documentation
