# Analysis: Colored Cell Content Behavior in PrettyTable

## Executive Summary

**Key Finding**: PrettyTable **correctly handles ANSI escape codes** in cell content by design. The width calculation function explicitly strips ANSI escape sequences before measuring text width. The issues users encounter typically stem from using **non-ANSI markup** (like Rich-style `[color]...[/color]`) which PrettyTable cannot recognize.

---

## Task 1: Reproduce and Locate the Issue

### 1.1 At Which Stage Column Widths Are Calculated

Column widths are calculated in the `_compute_widths()` method, located at [prettytable.py#L1473](prettytable/prettytable.py#L1473).

**Timing in the rendering pipeline:**

```
get_string() [line 1575]
    │
    ├─► _get_rows()           # Slice, sort, filter rows
    │
    ├─► _format_rows()        # Convert values to formatted strings
    │
    ├─► _compute_widths()     # ← WIDTH CALCULATION HAPPENS HERE
    │       │
    │       └─► For each cell: _get_size() → _str_block_width()
    │
    ├─► _stringify_hrule()    # Build horizontal rule string
    │
    ├─► _stringify_header()   # Build header row
    │
    └─► _stringify_row()      # Build each data row using stored widths
```

**Key observation**: Width calculation occurs **after** value formatting but **before** any string rendering. Once widths are calculated and stored in `self._widths`, they cannot be changed during rendering.

### 1.2 What Form of Input Data the Width Calculation Depends On

The width calculation depends on the **formatted string representation** of cell values after `_format_rows()` processing.

**The calculation chain:**

```python
# From _compute_widths() at line 1473
for row in rows:
    for index, value in enumerate(row):
        widths[index] = max(widths[index], _get_size(value)[0])
```

```python
# From _get_size() at line 66
def _get_size(text):
    lines = text.split("\n")
    width = max(_str_block_width(line) for line in lines)
    return width, height
```

```python
# From _str_block_width() at line 2251
def _str_block_width(val):
    return wcwidth.wcswidth(_re.sub("", val))
```

**Critical detail**: Before calling `wcwidth.wcswidth()`, the function applies `_re.sub("", val)` which **strips ANSI escape codes**.

### 1.3 Why Color Control Information Affects the Width Calculation

**Revelation**: Standard ANSI color codes **do NOT affect** width calculation!

The regex at [line 63](prettytable/prettytable.py#L63):
```python
_re = re.compile(r"\033\[[0-9;]*m|\033\(B")
```

This pattern matches:
- `\033\[` - ESC + `[` (CSI sequence introducer)
- `[0-9;]*` - Any digits and semicolons (color parameters)
- `m` - SGR (Select Graphic Rendition) command terminator
- `|\033\(B` - OR the ASCII charset selection sequence

**What breaks width calculation:**

1. **Rich-style markup**: `[red]text[/red]`
   - Not an ANSI sequence
   - Counted as 15 visible characters
   - Renders as 4 characters after Rich processing

2. **HTML tags**: `<span style="...">text</span>`
   - Not an ANSI sequence
   - Counted as N visible characters
   - Would render as "text" in HTML

3. **Non-standard escape sequences**: Any terminal sequences not matching the regex

### 1.4 Why Layout Issues Cannot Be Fixed at a Later Rendering Stage

**Architectural constraint**: The rendering pipeline is **one-way** with **no feedback loop**.

```
[Cell Values] → [Width Calculation] → [String Rendering] → [Output]
                       ↓
                 _widths stored
                       ↓
              Used by all stringify methods
```

After `_compute_widths()` sets `self._widths`:
1. `_stringify_header()` uses `self._widths` to pad column headers
2. `_stringify_row()` uses `self._widths` to pad cell content via `_justify()`
3. `_stringify_hrule()` uses `self._widths` to draw horizontal lines

**There is no mechanism to:**
- Recalculate widths during rendering
- Adjust padding based on actual visible output
- Post-process the table to fix alignment

The final output string contains literal spaces for padding. Once generated, no amount of post-processing can correctly realign a misaligned table.

---

## Task 2: Analyze the Capability Boundaries of ColorTable

### 2.1 What Additional Capabilities ColorTable Provides

ColorTable provides **theme-based styling for table structure**:

| Capability | Implementation |
|------------|----------------|
| Colored vertical borders | `_vertical_char = color + "\|" + RESET` |
| Colored horizontal borders | `_horizontal_char = color + "-" + RESET` |
| Colored junctions | `_junction_char = color + "+" + RESET` |
| Default table color | Applied via theme |
| Pre-built themes | `Themes.DEFAULT`, `Themes.OCEAN` |

**Source reference**: [colortable.py#L64-L83](prettytable/colortable.py#L64-L83)

```python
def update_theme(self):
    theme = self._theme
    self._vertical_char = (
        theme.vertical_color + theme.vertical_char + RESET_CODE + theme.default_color
    )
    self._horizontal_char = (
        theme.horizontal_color + theme.horizontal_char + RESET_CODE + theme.default_color
    )
    self._junction_char = (
        theme.junction_color + theme.junction_char + RESET_CODE + theme.default_color
    )
```

### 2.2 Whether These Capabilities Apply To:

| Target | Affected by ColorTable? | Details |
|--------|------------------------|---------|
| Table structure | ✅ **Yes** | Borders, junctions, separators |
| User data (cell content) | ❌ **No** | Not touched by ColorTable |
| Column width calculation | ❌ **No** | Inherited from PrettyTable unchanged |

**Evidence**: ColorTable only overrides:
- `__init__` - Adds theme initialization
- `theme` property - Getter/setter for theme
- `update_theme()` - Modifies structural characters
- `get_string()` - Adds RESET_CODE at end

It does **not** override:
- `_format_value()` - Cell value formatting
- `_compute_widths()` - Width calculation
- `_stringify_row()` - Row rendering
- Any method that touches cell content

### 2.3 Why ColorTable Cannot Resolve Layout Issues Caused by Colored Cell Content

1. **No cell-level API**: ColorTable provides no methods to style individual cells
2. **No value interception**: Cell values flow through PrettyTable unchanged
3. **Same width calculation**: Uses parent's `_compute_widths()` without modification
4. **Theme scope limited**: Only structural characters are modified

**ColorTable's design philosophy**: Provide easy theming for table appearance without altering content behavior. Cell content remains the user's responsibility.

---

## Task 3: Valid Usage Patterns

### Valid Patterns (Work Correctly by Design)

#### Pattern 1: Standard ANSI SGR Codes
```python
cell_value = "\033[31mRed Text\033[0m"  # ESC[31m = red, ESC[0m = reset
```
**Why it works**: Matches regex `\033\[[0-9;]*m`

#### Pattern 2: 256-Color Codes
```python
cell_value = "\033[38;5;196mBright Red\033[0m"  # 256-color palette
```
**Why it works**: Matches regex (38;5;196 are digits/semicolons followed by m)

#### Pattern 3: True Color (24-bit RGB)
```python
cell_value = "\033[38;2;255;128;0mOrange\033[0m"  # RGB color
```
**Why it works**: Matches regex (38;2;255;128;0 are digits/semicolons followed by m)

#### Pattern 4: Multiple Colors Per Cell
```python
cell_value = "\033[31mR\033[32mG\033[34mB\033[0m"  # Red G reen B lue
```
**Why it works**: Each color code is independently stripped

#### Pattern 5: Combined/Nested Formatting
```python
cell_value = "\033[1;4;31mBold Underline Red\033[0m"  # Multiple attributes
```
**Why it works**: Parameter list (1;4;31) fully matches the regex

#### Pattern 6: ColorTable Theme + ANSI Cell Content
```python
table = ColorTable(theme=Themes.OCEAN)
table.add_row(["\033[32mGreen Cell\033[0m"])  # Both work together
```
**Why it works**: Theme affects structure, ANSI in cells is handled by parent

### Invalid Patterns (Broken by Design Limitation)

#### Pattern 1: Rich Markup
```python
cell_value = "[green]text[/green]"  # ❌ DOES NOT WORK
```
**Why it breaks**: Not ANSI; `[green]` counted as 7 characters

#### Pattern 2: HTML Tags
```python
cell_value = "<b>bold</b>"  # ❌ DOES NOT WORK
```
**Why it breaks**: Not ANSI; tags counted as visible characters

#### Pattern 3: Custom Markup Languages
```python
cell_value = "{{color:red}}text{{/color}}"  # ❌ DOES NOT WORK
```
**Why it breaks**: Not ANSI; markup counted as visible characters

### Applicable Scenarios and Limitations

| Scenario | Valid Approach | Limitation |
|----------|---------------|------------|
| Terminal CLI output | ANSI codes in cells | Terminal must support ANSI |
| Log file output | ANSI codes (if viewer supports) | Plain text viewers show codes |
| HTML export | Use `get_html_string()` | Different styling mechanism |
| Rich Console | Use Rich's Table class instead | PrettyTable not Rich-aware |

---

## Conclusions

### Design Understanding

PrettyTable is an **ASCII table formatter** that:
1. Treats cell content as plain text by default
2. Has explicit support for ANSI escape codes via regex stripping
3. Performs width calculation once, before rendering
4. Cannot post-process or adjust alignment

### Responsibility Boundaries

| Component | Responsibility |
|-----------|---------------|
| PrettyTable | Table structure, layout, ASCII rendering |
| ColorTable | Theme-based styling for structure |
| User | Providing correctly formatted cell content |
| ANSI terminals | Interpreting escape codes |

### Recommendations

1. **For terminal color output**: Use ANSI escape codes directly in cell values
2. **For Rich Console**: Use Rich's native Table class instead
3. **For HTML output**: Use `get_html_string()` with CSS styling
4. **For ColorTable**: Use it for themed borders, not cell coloring

### The Core Insight

The "problem" that users encounter with colored cell content is often a **misunderstanding of scope**:
- PrettyTable handles ANSI codes correctly
- Users attempting to use Rich markup or other non-ANSI styling will encounter width issues
- This is not a bug but a design boundary
- The solution is to use the correct approach (ANSI codes) not to modify PrettyTable

---

## Appendix: Test Validation

All findings have been validated through automated tests in `tests/test_colored_cell_behavior.py`. Run with:

```bash
# Windows
run_tests.bat

# Linux/macOS
./run_tests.sh
```

The test suite demonstrates:
- Width calculation behavior with various ANSI code formats
- ColorTable theme application scope
- Valid vs invalid usage pattern outcomes
- Boundary conditions and edge cases
