# ColorTable Usage Guide

## 🎯 Purpose
`ColorTable` is a thin convenience wrapper around `PrettyTable` that injects **ANSI color codes into structural characters** (borders, junctions) and optionally applies a **single default color** to the entire table output. It does **not** parse or interpret cell content for styling.

> ✅ Use `ColorTable` when you want **colored table frames/themes** in terminals that understand ANSI SGR codes.
> 
> ❌ Do **not** use `ColorTable` to color **individual cell contents**; it is out of scope by design.

---

## 🔧 What `ColorTable` Actually Does (Code-Based)
- Subclasses `PrettyTable` (`prettytable.colortable.ColorTable`).
- Accepts a `theme` (`Theme` object). Default themes are in `prettytable.colortable.Themes`.
- On `theme` assignment, `update_theme()` runs and rewrites **structural chars**:
  - `_vertical_char = vertical_color + vertical_char + RESET + default_color`
  - `_horizontal_char = horizontal_color + horizontal_char + RESET + default_color`
  - `_junction_char = junction_color + junction_char + RESET + default_color`
- Appends a trailing `RESET_CODE` to `get_string()` output to avoid color bleed.
- Leaves **data rows** untouched except for the theme’s `default_color`, which tints *all* subsequent text uniformly.

> ℹ️ Width computation still happens in `PrettyTable._compute_widths(formatted_rows, options)` based on `_get_size` → `_str_block_width`, which strips only ANSI SGR sequences (`\033[[0-9;]*m` / `\033(B)`). Borders colored by `ColorTable` don’t affect column widths.

---

## ✅ Valid by Design
| Scenario | Why it’s valid | Constraints |
|---|---|---|
| **Coloring borders / frame** via `ColorTable(theme=Themes.OCEAN)` | Only structural chars are colorized; column widths are computed from cell text only. | Terminal must support ANSI SGR. Colors are literal in HTML/CSV/JSON outputs. |
| **Uniform table tint** using `Theme(default_color="96")` | `default_color` prepends a single SGR to all output; `_str_block_width` strips SGRs for width math. | Entire table (headers, data, borders) inherits the same color; no per-cell variation. |
| **ANSI-colored cell content** (manual SGR codes inside your data) with `PrettyTable` | `_str_block_width` strips `\x1b[...m` before `wcwidth` width calculation, keeping alignment stable. | Only SGR escape codes matching the regex are stripped. Non-SGR control sequences are not handled. |

### ✅ Examples
```python
from prettytable.colortable import ColorTable, Themes

x = ColorTable(field_names=["Item", "Status"], theme=Themes.OCEAN)
x.add_row(["build", "OK"])
print(x)  # Borders in blue/cyan; data uncolored except for default table tint
```

```python
from prettytable import PrettyTable
x = PrettyTable(["Job", "Result"])
x.add_row(["backup", "\x1b[32mOK\x1b[0m"])  # per-cell ANSI allowed
print(x)  # Alignment correct; width ignores SGR codes
```

---

## ❌ Invalid / Unsupported by Design
| Usage | Why it’s invalid | Manifestation |
|---|---|---|
| **Per-cell color themes via `ColorTable`** | `ColorTable` only touches structural chars and a single `default_color`; it never inspects cell data. | All cells share the same tint; no API for per-cell color logic. |
| **Rich markup in cell content** (e.g., `"[red]FAIL[/red]"`) | Width calculation counts the markup literally; `_str_block_width` strips only ANSI SGR codes, not `[tag]` syntax. | Columns widen unnecessarily; when later rendered by Rich, visible content shrinks and alignment breaks. |
| **Non-SGR escape sequences** (OSC, DCS, `\x1b[?25l`, hyperlinks) | Regex `_re = re.compile(r"\033\[[0-9;]*m|\033\(B")` strips SGR only. | Width inflation or negative widths possible; control text may print literally in non-terminal outputs. |
| **Expecting HTML/CSV/JSON outputs to hide color codes** | PrettyTable treats cell data as plain text; color codes are emitted verbatim in these formats. | Escape sequences appear as literal text in non-terminal outputs. |

### ❌ Example (Rich markup misalignment)
```python
from prettytable import PrettyTable

t = PrettyTable(["Status", "Msg"])
t.add_row(["[green]OK[/green]", "done"])
print(t.get_string())  # Markup characters counted in width → wide columns

# If you feed the output to Rich with markup=True, Rich strips tags → columns visually collapse
```

---

## 📐 Processing Order & Boundaries
1. **Formatting**: `_format_rows` applies `int_format/float_format/custom_format` to data → strings.
2. **Width calculation**: `_compute_widths(formatted_rows, options)` calls `_get_size` → `_str_block_width`, which **only strips ANSI SGR** before `wcwidth.wcswidth`.
3. **Rendering**: `_stringify_header/row/hrule` use previously computed widths to justify and wrap. There is **no second pass**; layout can’t be “fixed later.”
4. **ColorTable hook**: `update_theme()` pre-colors structural chars **before** rendering; it does **not** touch `formatted_rows`.

> 🧭 Design intent: PrettyTable is an **ASCII table formatter**. It assumes text width equals `wcwidth` of plain strings with SGR stripped. It does *not* parse higher-level styling semantics.

---

## 💡 Recommendations
- For **per-cell highlighting**, **pre-render** your own ANSI SGR codes *in the cell data* (not Rich tags). Keep to standard SGR sequences matched by `\033[[0-9;]*m`.
- Avoid mixing PrettyTable output with **Rich markup syntax**. If you must use Rich, convert your data to ANSI first (Rich’s `Text` or `Console.render_str` can help) and pass the resulting **escaped** strings to PrettyTable.
- When exporting to **HTML/CSV/JSON**, strip color codes yourself before passing data to PrettyTable or before serializing.

---

## 🔍 Quick Capability Matrix
| Feature | PrettyTable | ColorTable | Notes |
|---|---|---|---|
| Column width calc ignores ANSI SGR | ✅ | ✅ | `_str_block_width` strips SGR regex only |
| Color borders / junctions | ❌ | ✅ | Via `Theme` colors; structural chars only |
| Per-cell color styling | Manual (ANSI) | Manual (ANSI) | No helper API; you must embed SGR in data |
| Rich markup awareness | ❌ | ❌ | Treated as literal text |
| Non-terminal outputs (HTML/CSV/JSON) | Text only | Text only | Color codes emitted verbatim |

---

## 🔚 Summary
- `ColorTable` is **for theming table frames**, not for **cell-level highlighting**.
- **Width calculation happens once**, **before** rendering, using **formatted row strings** with only SGR stripped.
- Use **ANSI SGR codes** inside cell data if you need colored content and accept terminal-only coloration.
- Avoid passing **Rich markup** or **non-SGR control sequences**; they inflate widths and break alignment.
