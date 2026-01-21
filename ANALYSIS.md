# Analysis of Colored Cell Content Behavior in PrettyTable

## Executive Summary

This document provides a comprehensive analysis of PrettyTable's behavior when handling colored cell content. Through source code analysis and automated testing, we identify the library's design boundaries, valid usage patterns, and fundamental architectural constraints.

**Key Finding**: PrettyTable's current implementation (with ANSI code stripping) **correctly handles** ANSI escape sequences in cell content. The perceived "problem" with colored content primarily affects non-ANSI markup formats (Rich, HTML, etc.), which are explicitly outside the library's design scope.

---

## Task 1: Width Calculation and the Root Cause

### 1.1 Width Calculation Pipeline

PrettyTable calculates column widths in the `_compute_widths()` method ([prettytable.py:1473](prettytable/prettytable.py#L1473-L1520)):

```python
def _compute_widths(self, rows, options):
    if options["header"]:
        widths = [_get_size(field)[0] for field in self._field_names]
    else:
        widths = len(self.field_names) * [0]

    for row in rows:
        for index, value in enumerate(row):
            fieldname = self.field_names[index]
            if fieldname in self.max_width:
                widths[index] = max(
                    widths[index],
                    min(_get_size(value)[0], self.max_width[fieldname]),
                )
            else:
                widths[index] = max(widths[index], _get_size(value)[0])
```

**Key observations:**
1. Width calculation happens during `get_string()` invocation
2. Every cell's content is measured via `_get_size(value)[0]`
3. The maximum width per column is determined across all rows
4. These widths are stored in `self._widths[]` and used throughout rendering

### 1.2 The Width Measurement Function

The `_get_size()` function ([prettytable.py:66](prettytable/prettytable.py#L66-L70)) delegates to `_str_block_width()`:

```python
_re = re.compile(r"\033\[[0-9;]*m|\033\(B")

def _get_size(text):
    lines = text.split("\n")
    height = len(lines)
    width = max(_str_block_width(line) for line in lines)
    return width, height
```

And `_str_block_width()` ([prettytable.py:2251](prettytable/prettytable.py#L2251-L2252)):

```python
def _str_block_width(val):
    return wcwidth.wcswidth(_re.sub("", val))
```

**Critical insight**: The regex `_re` **strips ANSI escape codes** before width calculation:
- Pattern: `\033\[[0-9;]*m|\033\(B`
- This removes standard ANSI color codes
- `wcwidth.wcswidth()` then calculates width of visible characters only

### 1.3 Why ANSI Codes Work Correctly

**Test Result**: ANSI escape sequences in cell content do NOT break layout.

**Proof** (from test_3a_valid_pattern_ansi_codes):
```python
table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
table.add_row(["Charlie", f"{YELLOW}Pending{RESET}", "0"])

# Output: Column widths are correct (based on "Pending" = 7 visible chars)
# Status column width: 9 (includes padding)
# Alignment: Stable ✓
# Colors: Displayed correctly ✓
```

**Why**: The regex successfully strips `\033[31m`, `\033[0m`, etc. before calculating width.

### 1.4 Why Non-ANSI Markup Fails

**Test Result**: Rich-style markup `[red]text[/red]` DOES break layout.

**Proof** (from test_1c_rich_markup_breaks_width):
```python
table.add_row(["Alice", "[green]Pass[/green]", "95"])

# Measured column width: 21 characters
# Expected width: 4 characters (just "Pass")
# Problem: Markup syntax is counted as visible text
```

**Why**: The regex only recognizes ANSI codes, not Rich markup patterns:
- `[green]` is not matched by `\033\[[0-9;]*m`
- `wcwidth.wcswidth()` counts `[`, `g`, `r`, `e`, `e`, `n`, `]` as visible
- Result: Width calculation includes markup syntax

### 1.5 Why Layout Cannot Be Fixed at Render Stage

**Architectural Constraint**: PrettyTable's processing pipeline is strictly ordered:

```
1. Data Ingestion (add_row)
   └─> Store cell content in self._rows[]

2. Width Calculation (_compute_widths) ← HAPPENS FIRST
   ├─> Iterate all rows and cells
   ├─> Call _get_size() for each value
   └─> Determine self._widths[]

3. Rendering (_stringify_row, _stringify_hrule, etc.)
   ├─> Use pre-calculated self._widths[]
   ├─> Apply padding and alignment
   └─> Insert structural characters
```

**Key constraint**: 
- Rendering methods receive pre-calculated widths
- They cannot recalculate widths (would require re-scanning all data)
- If width calculation is wrong, the entire table structure is wrong
- **Cannot be fixed by clever rendering tricks**

**Conclusion**: Input data must be compatible with width calculation from the start.

---

## Task 2: ColorTable Capabilities and Boundaries

### 2.1 What ColorTable Actually Does

**Source Code Analysis** ([colortable.py:56-99](prettytable/colortable.py#L56-L99)):

```python
class ColorTable(PrettyTable):
    def __init__(self, field_names=None, **kwargs):
        super().__init__(field_names=field_names, **kwargs)
        self.theme = kwargs.get("theme") or Themes.DEFAULT

    def update_theme(self):
        theme = self._theme
        
        self._vertical_char = (
            theme.vertical_color + 
            theme.vertical_char + 
            RESET_CODE + 
            theme.default_color
        )
        
        self._horizontal_char = (
            theme.horizontal_color + 
            theme.horizontal_char + 
            RESET_CODE + 
            theme.default_color
        )
        
        self._junction_char = (
            theme.junction_color + 
            theme.junction_char + 
            RESET_CODE + 
            theme.default_color
        )
```

**Capabilities**:
- Modifies `self._vertical_char` (the `|` pipe character)
- Modifies `self._horizontal_char` (the `-` dash character)
- Modifies `self._junction_char` (the `+` cross character)
- Wraps these characters with ANSI color codes

**Scope**: Table structural elements only.

### 2.2 What ColorTable Does NOT Do

**Not Overridden**:
- `_compute_widths()` - Width calculation is inherited unchanged
- `add_row()` - Data ingestion is unchanged
- `_get_size()` / `_str_block_width()` - Measurement logic is unchanged

**No APIs for**:
- Per-cell content styling
- Column-based content formatting
- Conditional coloring based on values
- Content transformation hooks

**Conclusion**: ColorTable is purely a **structural theming** system, not a content styling system.

### 2.3 Why ColorTable Cannot Solve Colored Content Issues

**Fundamental Separation**:

```
┌────────────────────────────────────┐
│   USER DATA (Cell Content)        │
│   - Values, text, numbers          │
│   - User's responsibility          │
└────────────────────────────────────┘
              ↓
┌────────────────────────────────────┐
│   PRETTYTABLE (Layout Engine)     │
│   - Width calculation              │
│   - Alignment, padding             │
│   - Inherited by ColorTable        │
└────────────────────────────────────┘
              ↓
┌────────────────────────────────────┐
│   COLORTABLE (Structure Theme)    │
│   - Border colors                  │
│   - Divider colors                 │
│   - Junction colors                │
└────────────────────────────────────┘
```

**Why the separation matters**:
1. **Width issues originate at the PrettyTable layer** (width calculation)
2. **ColorTable operates at the rendering layer** (structural character substitution)
3. ColorTable cannot reach "backward" to fix width calculation
4. ColorTable has no visibility into cell content semantics

**Test Result** (from test_2c_colortable_cannot_solve_colored_content):
```python
ct = ColorTable()
ct.theme = Themes.OCEAN  # Colors structure (borders)
ct.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])  # Colors content (data)

# Result:
# ✓ Structure is colored (cyan/blue borders from theme)
# ✓ Content is colored (green text from ANSI codes)
# ✓ Both work INDEPENDENTLY
# ✗ ColorTable did NOT add content colors
# ✗ ColorTable cannot fix width issues with colored content
```

---

## Task 3: Valid vs Invalid Usage Patterns

### 3.1 VALID: ANSI Escape Codes in Cell Content

**Pattern**:
```python
RED = "\033[31m"
GREEN = "\033[32m"
RESET = "\033[0m"

table = PrettyTable()
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
```

**Why this works**:
- PrettyTable's `_re` regex strips ANSI codes during width calculation
- Width is measured on visible text only (`"Pass"` = 4 chars)
- ANSI codes are preserved in the cell content during rendering
- Colors display correctly in terminal output

**Limitations**:
- Only ANSI codes matching pattern `\033\[[0-9;]*m|\033\(B` are supported
- Terminal must support ANSI color codes
- No semantic validation (wrong codes = wrong colors)

**Use cases**:
- Status indicators (Pass/Fail with colors)
- Severity levels (Info/Warning/Error)
- Data highlighting (above/below threshold)

### 3.2 VALID: Plain Data + Post-Render Coloring

**Pattern**:
```python
table = PrettyTable()
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", "Pass", "95"])
table.add_row(["Bob", "Fail", "42"])

# Generate plain table
output = table.get_string()

# Apply colors via string replacement
colored_output = output.replace("Pass", f"{GREEN}Pass{RESET}")
colored_output = colored_output.replace("Fail", f"{RED}Fail{RESET}")
```

**Why this works**:
- Width calculation works on plain text (100% accurate)
- Table structure is generated correctly
- Colors applied AFTER layout is finalized
- No risk of breaking alignment

**Advantages**:
- Clean separation of data and presentation
- Can apply complex coloring rules
- Can use regex, conditions, or custom logic
- Width calculation is always accurate

**Limitations**:
- Requires post-processing step
- String replacement might match unintended text
- More code to maintain
- Cannot color during table construction

**Use cases**:
- Complex coloring logic
- Dynamic color rules
- Integration with existing plain table code

### 3.3 VALID: ColorTable Structure + ANSI Content

**Pattern** (RECOMMENDED):
```python
from prettytable.colortable import ColorTable, Theme

table = ColorTable()
table.theme = Theme(
    vertical_color="34",    # Blue borders
    horizontal_color="34"
)
table.field_names = ["Name", "Status", "Score"]
table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
```

**Why this works**:
- ColorTable handles table structure theming (its domain)
- ANSI codes in data handle content coloring (user domain)
- Both systems work independently
- Clean separation of concerns
- Width calculation still works (ANSI codes stripped)

**Advantages**:
- Professional appearance (themed borders)
- Semantic content highlighting (colored data)
- Best of both worlds
- Maintainable and clear intent

**Use cases**:
- Production CLI tools
- Status dashboards
- Report generation
- User-facing table output

### 3.4 INVALID: Rich-Style Markup

**Pattern** (INCORRECT):
```python
table = PrettyTable()
table.add_row(["Alice", "[green]Pass[/green]", "95"])  # ✗ WRONG
```

**Why this fails**:
- PrettyTable is not a Rich text renderer
- Regex `_re` only recognizes ANSI codes, not Rich markup
- `[green]` and `[/green]` are counted as visible characters
- Width calculation: `len("[green]Pass[/green]")` = 19 instead of 4
- Result: Misaligned columns, oversized cells

**Correct alternatives**:
1. Use Rich's `Console` and `Table` classes instead
2. Render Rich markup to ANSI first, then pass to PrettyTable
3. Use ANSI codes directly in PrettyTable

**Test evidence** (from test_3d_invalid_pattern_rich_markup):
```
+-------+---------------------+-------+
|  Name |        Status       | Score |
+-------+---------------------+-------+
| Alice | [green]Pass[/green] |   95  |  ← Markup displayed as literal text
|  Bob  |   [red]Fail[/red]   |   42  |  ← Column is too wide (21 chars)
+-------+---------------------+-------+
```

### 3.5 INVALID: HTML Tags in Content

**Pattern** (INCORRECT):
```python
table = PrettyTable()
table.add_row(["Alice", "<span style='color:green'>Pass</span>", "95"])  # ✗ WRONG
```

**Why this fails**:
- PrettyTable outputs to terminal, not browser
- HTML tags are not rendered, just displayed as text
- Width calculation includes the entire tag syntax
- Completely wrong output format

**Design boundary**:
PrettyTable is designed for:
- ✓ ASCII tables for terminal output
- ✓ ANSI escape sequences for terminal colors
- ✓ Unicode characters for box drawing

PrettyTable is NOT designed for:
- ✗ HTML rendering
- ✗ Markdown processing
- ✗ Rich markup interpretation
- ✗ Any non-terminal output formats

---

## Summary and Recommendations

### Key Findings

1. **ANSI codes work correctly** - PrettyTable's regex strips them during width calculation
2. **ColorTable is for structure only** - It cannot and does not color cell content
3. **Non-ANSI markup fails by design** - Rich, HTML, and other markup are out of scope
4. **Width calculation is fundamental** - Cannot be fixed at rendering stage

### Valid Usage Patterns (Choose One)

| Pattern | Use Case | Complexity | Flexibility |
|---------|----------|------------|-------------|
| ANSI codes in data | Direct coloring | Low | Medium |
| Post-render coloring | Complex rules | Medium | High |
| ColorTable + ANSI | Professional output | Low | High |

### Best Practices

**DO**:
- ✓ Use ANSI escape codes for colored cell content
- ✓ Use ColorTable for table structure theming
- ✓ Keep data and presentation concerns separate
- ✓ Test in target terminal environment

**DON'T**:
- ✗ Use Rich/HTML markup in PrettyTable content
- ✗ Expect ColorTable to color cell content
- ✗ Try to fix width calculation at render stage
- ✗ Modify PrettyTable internals

### For Library Users

If you need:
- **Simple cell coloring** → Use ANSI codes directly
- **Complex coloring logic** → Use post-render processing
- **Professional appearance** → Combine ColorTable themes with ANSI content
- **Rich text rendering** → Use Rich library's native Table classes instead

### For Library Maintainers

Design boundaries are clear and correctly implemented:
- Width calculation properly strips ANSI codes (working as intended)
- ColorTable correctly handles structural theming (working as intended)
- Non-ANSI markup support is explicitly out of scope (by design)

No code changes needed - users need better documentation on usage patterns.

---

## Test Coverage

All test cases validate the analysis:
- ✓ 12 test cases covering valid and invalid patterns
- ✓ Width calculation behavior verified
- ✓ ColorTable capabilities confirmed
- ✓ Usage patterns demonstrated
- ✓ One-click test runner provided

Run tests with:
```bash
# Windows PowerShell
.\run_tests.ps1

# Linux/Mac or Python
python run_tests.py
```

---

## Documentation Deliverables

1. **[test_colored_content.py](test_colored_content.py)** - Comprehensive test suite
2. **[run_tests.py](run_tests.py)** - One-click test runner (cross-platform)
3. **[run_tests.ps1](run_tests.ps1)** - PowerShell test runner (Windows)
4. **[COLORTABLE_GUIDE.md](COLORTABLE_GUIDE.md)** - ColorTable usage guide
5. **[ANALYSIS.md](ANALYSIS.md)** - This document

All deliverables are executable, reproducible, and suitable for long-term documentation.
