# ColorTable Usage Guide

## Purpose

`ColorTable` is an extension of `PrettyTable` that provides **table structure theming** capabilities. It allows you to apply colors to the visual elements that form the table's frame: borders, dividers, and junctions.

**Important**: ColorTable is designed for styling the table's **structural elements**, not the user data within cells.

---

## What ColorTable Can Do

ColorTable allows you to customize the appearance of:

1. **Vertical borders** (the `|` characters separating columns)
2. **Horizontal borders** (the `-` characters in divider lines)
3. **Junction characters** (the `+` characters where lines meet)
4. **Default color** for the overall table structure

### Example: Basic ColorTable Usage

```python
from prettytable.colortable import ColorTable, Themes

# Create a ColorTable with a built-in theme
table = ColorTable()
table.theme = Themes.OCEAN  # Cyan/blue themed borders
table.field_names = ["Name", "Age", "City"]
table.add_row(["Alice", "30", "New York"])
table.add_row(["Bob", "25", "London"])

print(table)
```

**Output**: The table borders will be colored cyan/blue, while the data remains in default terminal colors.

### Example: Custom Theme

```python
from prettytable.colortable import ColorTable, Theme

table = ColorTable()
table.theme = Theme(
    default_color="37",      # White
    vertical_char="|",
    vertical_color="34",     # Blue
    horizontal_char="-",
    horizontal_color="34",   # Blue
    junction_char="+",
    junction_color="36"      # Cyan
)
table.field_names = ["Product", "Price", "Stock"]
table.add_row(["Widget", "$10", "50"])
table.add_row(["Gadget", "$25", "30"])

print(table)
```

**Result**: Blue vertical and horizontal lines, cyan junction points.

---

## What ColorTable Cannot Do

### ❌ ColorTable Does NOT Color Cell Content

**ColorTable has no mechanism for:**
- Coloring individual cell values
- Applying column-based content colors
- Conditional formatting based on data values
- Per-row styling

**Why not?**

Looking at the source code (`prettytable/colortable.py`):

```python
class ColorTable(PrettyTable):
    def update_theme(self):
        theme = self._theme
        
        # These only affect structural characters
        self._vertical_char = theme.vertical_color + theme.vertical_char + ...
        self._horizontal_char = theme.horizontal_color + theme.horizontal_char + ...
        self._junction_char = theme.junction_color + theme.junction_char + ...
```

ColorTable **only** modifies the rendering characters used for the table frame. It does not:
- Override `_compute_widths()` (column width calculation)
- Override `add_row()` (data ingestion)
- Provide hooks for per-cell transformation
- Process or modify user data in any way

### ❌ ColorTable Cannot Fix Width Calculation Issues

If you embed colored content (with ANSI codes or markup) in cells and encounter layout problems, ColorTable themes **will not help**.

**Why not?**

Width calculation happens in `PrettyTable._compute_widths()`, which ColorTable inherits unchanged. The theme system only affects the **rendering** of structural elements, not the **calculation** of column widths.

---

## Architecture and Design Boundaries

### Separation of Concerns

```
┌─────────────────────────────────────────┐
│          USER RESPONSIBILITY            │
│  - Cell content and data values         │
│  - Data formatting and coloring         │
│  - Business logic                       │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│         PRETTYTABLE (Base)              │
│  - Column width calculation             │
│  - Layout and alignment                 │
│  - Text wrapping                        │
│  - Basic rendering                      │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│         COLORTABLE (Extension)          │
│  - Table structure theming              │
│  - Border/divider colors                │
│  - Frame character customization        │
└─────────────────────────────────────────┘
```

### Width Calculation vs Rendering

Understanding this separation is critical:

1. **Width Calculation Stage** (`_compute_widths()`)
   - Happens when `get_string()` is called
   - Analyzes all cell content to determine column widths
   - Uses `_get_size()` which strips ANSI codes via regex
   - Result stored in `self._widths[]`

2. **Rendering Stage** (`_stringify_row()`, `_stringify_hrule()`, etc.)
   - Uses pre-calculated widths from step 1
   - Applies padding and alignment
   - Inserts structural characters (borders, dividers)
   - **This is where ColorTable themes are applied**

**Key Insight**: ColorTable operates at stage 2, but width issues originate at stage 1. Therefore, ColorTable cannot retroactively fix width calculation problems.

---

## Common Misunderstandings

### ❌ Misconception 1: "ColorTable will color my data"

**Reality**: ColorTable only colors the table frame (borders, lines, junctions).

If you want colored cell content, you must:
- Include ANSI escape codes in your data **before** adding rows
- OR use post-processing to colorize the output string

### ❌ Misconception 2: "ColorTable will fix layout issues with colored content"

**Reality**: ColorTable does not modify width calculation logic.

If embedding colored content breaks your layout:
- The issue is in how width is calculated (stage 1)
- ColorTable themes are applied at rendering (stage 2)
- Solution: Ensure your content uses ANSI codes that PrettyTable's regex recognizes

### ❌ Misconception 3: "I can use Rich/HTML markup with ColorTable"

**Reality**: PrettyTable (and ColorTable) only understand:
- Plain text
- ANSI escape sequences matching pattern `\033\[[0-9;]*m|\033\(B`

Markup like `[red]text[/red]` or `<span style="color:red">text</span>` will:
- Be counted as visible characters in width calculation
- Cause misaligned columns
- Display as literal text (not rendered)

---

## When to Use ColorTable

### ✅ Good Use Cases

1. **Consistent table aesthetics across an application**
   ```python
   # Define once, use everywhere
   COMPANY_THEME = Theme(vertical_color="34", horizontal_color="34")
   
   table1 = ColorTable()
   table1.theme = COMPANY_THEME
   # ... use table1 ...
   
   table2 = ColorTable()
   table2.theme = COMPANY_THEME
   # ... use table2 ...
   ```

2. **Distinguishing different table types visually**
   ```python
   # Error tables in red borders
   error_table = ColorTable()
   error_table.theme = Theme(vertical_color="31", horizontal_color="31")
   
   # Success tables in green borders
   success_table = ColorTable()
   success_table.theme = Theme(vertical_color="32", horizontal_color="32")
   ```

3. **Creating visually appealing CLI tools**
   ```python
   # Professional-looking output with themed borders
   table = ColorTable()
   table.theme = Themes.OCEAN
   # Gives a polished, modern appearance
   ```

### ❌ Wrong Use Cases

1. **Attempting to color specific cells or columns**
   - ColorTable has no per-cell APIs
   - Use ANSI codes in data instead

2. **Trying to fix width/alignment issues**
   - ColorTable doesn't modify width calculation
   - Fix the root cause (incompatible content format)

3. **Processing Rich/Markdown/HTML markup**
   - PrettyTable is not a markup renderer
   - Convert markup to ANSI first, or use appropriate libraries

---

## Combining ColorTable with Colored Content

You can (and should) use ColorTable for structure and ANSI codes for content:

```python
from prettytable.colortable import ColorTable, Theme

# ANSI color codes
RED = "\033[31m"
GREEN = "\033[32m"
RESET = "\033[0m"

# Create table with themed borders
table = ColorTable()
table.theme = Theme(
    vertical_color="34",    # Blue borders
    horizontal_color="34"
)

table.field_names = ["Name", "Status", "Score"]

# Add colored content (ANSI codes)
table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])

print(table)
```

**Result**:
- Table borders are blue (ColorTable theme)
- "Pass" is green, "Fail" is red (ANSI codes in data)
- Both systems work independently
- Column widths are calculated correctly (ANSI codes are stripped)

**Why this works**:
- ColorTable handles structure (its domain)
- ANSI codes in data handle content colors (user domain)
- PrettyTable's width calculation strips ANSI codes (via regex)
- Clean separation of concerns

---

## Technical Details

### How Themes Work

When you set a theme, `ColorTable.update_theme()` is called:

```python
def update_theme(self):
    theme = self._theme
    
    # Wrap structural characters with color codes
    self._vertical_char = (
        theme.vertical_color + 
        theme.vertical_char + 
        RESET_CODE + 
        theme.default_color
    )
    # Similar for horizontal and junction chars
```

These modified characters are then used during rendering when the table is converted to string.

### ANSI Code Handling in Width Calculation

PrettyTable includes a regex to strip ANSI codes during width calculation:

```python
# From prettytable.py line 62
_re = re.compile(r"\033\[[0-9;]*m|\033\(B")

def _str_block_width(val):
    return wcwidth.wcswidth(_re.sub("", val))
```

This ensures that ANSI escape sequences don't interfere with column width calculations.

**Supported patterns**:
- `\033[31m` (standard ANSI color)
- `\033[1;32m` (bold green)
- `\033[0m` (reset)
- `\033(B` (character set)

**Not supported**:
- Rich markup: `[red]text[/red]`
- HTML: `<span style="color:red">text</span>`
- Any other non-ANSI formatting

---

## Best Practices

### DO ✅

- Use ColorTable for consistent table structure styling
- Use ANSI codes directly in cell content for data highlighting
- Keep table structure (ColorTable) and content (ANSI codes) concerns separate
- Test in your target terminal to verify color support
- Document your theme choices for maintainability

### DON'T ❌

- Expect ColorTable to color cell content automatically
- Use ColorTable to solve width calculation issues
- Mix incompatible color/markup systems (ANSI + Rich markup)
- Assume all terminals support all ANSI codes
- Modify PrettyTable internals to force unsupported features

---

## Troubleshooting

### "My content is colored, but columns are too wide"

**Diagnosis**: You're using markup that PrettyTable doesn't recognize.

**Solution**: 
- Check if your color codes match the ANSI pattern `\033\[[0-9;]*m`
- If using Rich or other markup, convert to ANSI first
- Or keep content plain and colorize post-render

### "ColorTable theme doesn't color my data"

**Diagnosis**: Expected behavior - ColorTable only colors structure.

**Solution**: Add ANSI codes to your cell content before adding rows.

### "Colors don't appear in output"

**Diagnosis**: Terminal doesn't support ANSI codes or colorama not working.

**Solution**:
- On Windows, ensure `colorama` is installed (ColorTable imports it)
- Test in a different terminal
- Verify ANSI support with simple test: `print("\033[31mRed\033[0m")`

### "Table structure is colored, but data coloring fails"

**Diagnosis**: Data coloring and structure coloring are independent.

**Solution**: Verify your ANSI codes in cell content are correct and terminal-compatible.

---

## Summary

**ColorTable's Single Purpose**: Theme the table's structural frame (borders, dividers, junctions).

**ColorTable Cannot**: 
- Color cell content
- Fix width calculation issues  
- Parse or render markup languages
- Apply per-cell or per-column styling

**For Colored Cell Content**: Use ANSI escape sequences directly in your data.

**Best Practice**: Use ColorTable for structure, ANSI codes for content, keep them separate.

**Design Boundary**: ColorTable extends PrettyTable's rendering, not its layout calculation or data processing.
