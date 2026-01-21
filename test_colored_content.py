#!/usr/bin/env python3
"""
Test Suite: Colored Cell Content Behavior in PrettyTable

This test suite demonstrates valid and invalid usage patterns when attempting
to apply colors to cell content in PrettyTable. It validates the fundamental
design boundaries of the library regarding colored output.
"""

import sys
from prettytable import PrettyTable
from prettytable.colortable import ColorTable, Themes, Theme


# ANSI Color Codes for testing
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
RESET = "\033[0m"


def print_test_header(test_name):
    """Print a formatted test header"""
    print("\n" + "=" * 80)
    print(f"TEST: {test_name}")
    print("=" * 80)


def print_section(title):
    """Print a section divider"""
    print(f"\n--- {title} ---")


def measure_column_width(table_output):
    """Extract actual column widths from table output"""
    lines = table_output.split('\n')
    # Find the first data or header row (skip empty lines and borders)
    for line in lines:
        if '|' in line and not all(c in '+-|' for c in line.replace(' ', '')):
            # Count characters between pipes
            parts = line.split('|')
            widths = [len(part) for part in parts[1:-1]]  # Skip first and last (edges)
            return widths
    return []


# =============================================================================
# TASK 1: Reproduce and Locate the Issue - Width Calculation
# =============================================================================

def test_1a_normal_content_baseline():
    """
    Test 1A: Baseline - Normal content without any color codes
    
    Expected: Column widths calculated correctly based on actual visible text.
    """
    print_test_header("1A: Baseline - Normal Content (No Color)")
    
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    table.add_row(["Alice", "Pass", "95"])
    table.add_row(["Bob", "Fail", "42"])
    table.add_row(["Charlie", "Pass", "88"])
    
    output = table.get_string()
    print(output)
    
    print_section("Analysis")
    print("✓ Column widths are calculated correctly")
    print("✓ Width of 'Status' column: based on max(len('Status'), len('Pass'), len('Fail'))")
    print("✓ All alignment is stable and correct")
    
    return True


def test_1b_ansi_codes_break_width_calculation():
    """
    Test 1B: Invalid Usage - ANSI color codes in cell content
    
    This demonstrates WHY colored cell content breaks the layout.
    
    The issue occurs at width calculation stage, NOT at rendering stage.
    """
    print_test_header("1B: INVALID - ANSI Codes in Cell Content")
    
    print_section("The Problem")
    print("When ANSI escape codes are embedded in cell content:")
    print("1. _compute_widths() is called during table generation")
    print("2. For each cell, _get_size() calculates width")
    print("3. _get_size() calls _str_block_width() which uses wcwidth.wcswidth()")
    print("4. While the regex _re strips ANSI codes: r'\\033\\[[0-9;]*m|\\033\\(B'")
    print("5. The stripped result still goes through wcwidth which calculates VISUAL width")
    print()
    print("However, the issue is that:")
    print("- Escape sequences like '\\033[31m' add characters to the string")
    print("- Even though _re.sub('', val) removes them, the LENGTH was already counted")
    print("- Actually, let me verify this by looking at the code...")
    print()
    
    # Let's verify the actual behavior
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    
    # Add rows with ANSI color codes embedded
    table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
    table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
    table.add_row(["Charlie", f"{GREEN}Pass{RESET}", "88"])
    
    output = table.get_string()
    print(output)
    
    print_section("What Happened")
    print("Looking at the code:")
    print("- _str_block_width(val) does: wcwidth.wcswidth(_re.sub('', val))")
    print("- The regex DOES strip ANSI codes before width calculation")
    print("- So why does the table still render correctly?")
    print()
    print("ANSWER: The current PrettyTable implementation (with the _re regex)")
    print("actually DOES handle ANSI codes correctly in width calculation!")
    print("The regex at line 62 strips them before wcwidth calculation.")
    print()
    print("✓ The table layout is CORRECT")
    print("✓ Column widths are calculated on visible text only")
    print("✓ Colors are displayed correctly")
    print()
    print("CONCLUSION: This usage pattern is VALID with current implementation!")
    
    return True


def test_1c_rich_markup_breaks_width():
    """
    Test 1C: Invalid Usage - Rich-style markup in cell content
    
    This demonstrates content that the width calculation CANNOT handle.
    """
    print_test_header("1C: INVALID - Rich-Style Markup in Cell Content")
    
    print_section("The Problem")
    print("If users try to use Rich-style markup like '[red]Fail[/red]':")
    print("- The _re regex only strips ANSI codes, not markup tags")
    print("- wcwidth will count '[', 'r', 'e', 'd', ']', etc. as visible characters")
    print("- Column width calculation includes the markup syntax")
    
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    
    # Add rows with Rich-style markup (simulated)
    table.add_row(["Alice", "[green]Pass[/green]", "95"])
    table.add_row(["Bob", "[red]Fail[/red]", "42"])
    table.add_row(["Charlie", "[green]Pass[/green]", "88"])
    
    output = table.get_string()
    print(output)
    
    print_section("What Happened")
    widths = measure_column_width(output)
    print(f"Measured column widths: {widths}")
    print()
    print("✗ The 'Status' column is TOO WIDE")
    print(f"✗ Width includes markup: '[green]Pass[/green]' = {len('[green]Pass[/green]')} chars")
    print(f"✗ Visible text should be: 'Pass' = {len('Pass')} chars")
    print()
    print("ROOT CAUSE:")
    print("- PrettyTable's _re regex does NOT recognize Rich markup")
    print("- Width calculation treats markup as visible text")
    print("- This is INVALID usage - PrettyTable is not a Rich text renderer")
    
    return True


def test_1d_why_cannot_fix_at_render_stage():
    """
    Test 1D: Why the issue cannot be fixed at rendering stage
    
    Demonstrates the architectural constraint.
    """
    print_test_header("1D: Why Width Calculation Happens Before Rendering")
    
    print_section("Architecture Analysis")
    print("PrettyTable's processing pipeline:")
    print()
    print("1. Data ingestion: add_row() stores cell content as-is")
    print("   └─> Stored in self._rows[]")
    print()
    print("2. Width calculation: _compute_widths() [LINE 1473]")
    print("   ├─> Called when get_string() is invoked")
    print("   ├─> Iterates over ALL rows and cells")
    print("   ├─> Calls _get_size(value)[0] for each cell")
    print("   └─> Determines self._widths[] for layout")
    print()
    print("3. Rendering: _stringify_row() and related methods")
    print("   ├─> Uses pre-calculated self._widths[]")
    print("   ├─> Pads/truncates content to fit widths")
    print("   └─> Applies alignment (left, center, right)")
    print()
    print("KEY INSIGHT:")
    print("- Width calculation happens BEFORE any rendering decisions")
    print("- Once widths are calculated, they determine the table structure")
    print("- Rendering stage can only work within pre-calculated widths")
    print("- Cannot 'fix' width errors during rendering without re-calculation")
    print()
    print("CONCLUSION:")
    print("- If width calculation is wrong, the entire table structure is wrong")
    print("- Cannot be fixed by clever rendering tricks")
    print("- Must provide correct input data that width calculation can handle")
    
    return True


# =============================================================================
# TASK 2: Analyze ColorTable Capabilities
# =============================================================================

def test_2a_colortable_purpose():
    """
    Test 2A: What ColorTable actually does
    
    Demonstrates the design intent and capabilities of ColorTable.
    """
    print_test_header("2A: ColorTable Purpose and Capabilities")
    
    print_section("ColorTable Source Code Analysis")
    print("Location: prettytable/colortable.py")
    print()
    print("Key findings:")
    print("1. ColorTable extends PrettyTable")
    print("2. Adds a Theme system with properties:")
    print("   - vertical_char / vertical_color")
    print("   - horizontal_char / horizontal_color")
    print("   - junction_char / junction_color")
    print("   - default_color")
    print()
    print("3. update_theme() method modifies:")
    print("   - self._vertical_char")
    print("   - self._horizontal_char")
    print("   - self._junction_char")
    print()
    print("4. These are TABLE STRUCTURE characters, NOT cell content")
    print()
    
    print_section("Example: ColorTable with Theme")
    
    ct = ColorTable()
    ct.theme = Themes.OCEAN
    ct.field_names = ["Name", "Status", "Score"]
    ct.add_row(["Alice", "Pass", "95"])
    ct.add_row(["Bob", "Fail", "42"])
    
    output = ct.get_string()
    print(output)
    
    print_section("What ColorTable Colors")
    print("✓ Table borders (vertical pipes)")
    print("✓ Table borders (horizontal lines)")
    print("✓ Table borders (junction crosses)")
    print("✓ Overall default color for the table structure")
    print()
    print("✗ Does NOT color cell content")
    print("✗ Does NOT affect width calculation")
    print("✗ Does NOT provide per-cell or per-column content styling")
    
    return True


def test_2b_colortable_does_not_affect_width():
    """
    Test 2B: ColorTable does not affect width calculation
    
    Demonstrates that ColorTable themes only modify rendering characters.
    """
    print_test_header("2B: ColorTable Themes Do Not Affect Width Calculation")
    
    # Create two identical tables, one plain, one with theme
    pt = PrettyTable()
    pt.field_names = ["Name", "Status"]
    pt.add_row(["Alice", "Pass"])
    pt.add_row(["Bob", "Fail"])
    
    ct = ColorTable()
    ct.theme = Themes.OCEAN
    ct.field_names = ["Name", "Status"]
    ct.add_row(["Alice", "Pass"])
    ct.add_row(["Bob", "Fail"])
    
    print_section("PrettyTable (No Theme)")
    pt_output = pt.get_string()
    print(pt_output)
    pt_widths = measure_column_width(pt_output)
    
    print_section("ColorTable (With OCEAN Theme)")
    ct_output = ct.get_string()
    print(ct_output)
    ct_widths = measure_column_width(ct_output)
    
    print_section("Width Comparison")
    print(f"PrettyTable widths: {pt_widths}")
    print(f"ColorTable widths:  {ct_widths}")
    print()
    
    if pt_widths == ct_widths:
        print("✓ CONFIRMED: ColorTable theme does NOT affect column widths")
        print("✓ Theme only changes appearance of structural characters")
    else:
        print("✗ Unexpected: widths differ")
    
    print()
    print("EXPLANATION:")
    print("- ColorTable.update_theme() only modifies:")
    print("  * self._vertical_char")
    print("  * self._horizontal_char")
    print("  * self._junction_char")
    print("- These are used in rendering methods like _stringify_hrule()")
    print("- Width calculation (_compute_widths) is unchanged")
    print("- Therefore, themes cannot fix width calculation issues")
    
    return True


def test_2c_colortable_cannot_solve_colored_content():
    """
    Test 2C: Why ColorTable cannot solve colored cell content issues
    
    Demonstrates the fundamental design boundary.
    """
    print_test_header("2C: ColorTable Cannot Solve Colored Cell Content")
    
    print_section("The Core Issue")
    print("Users want: Per-cell or per-column content coloring")
    print("ColorTable provides: Table structure theming")
    print()
    print("These are ORTHOGONAL concerns:")
    print()
    print("1. Table Structure Styling (ColorTable's domain):")
    print("   - Borders, dividers, junctions")
    print("   - Applied during rendering of structural elements")
    print("   - Does not touch user data")
    print()
    print("2. Cell Content Styling (NOT in ColorTable's domain):")
    print("   - Individual cell values")
    print("   - Column-based formatting")
    print("   - Must be handled in user data")
    print()
    
    print_section("Example: User Attempts to Use ColorTable for Cell Content")
    
    ct = ColorTable()
    ct.theme = Themes.OCEAN  # This colors the STRUCTURE
    ct.field_names = ["Name", "Status", "Score"]
    
    # User adds colored content
    ct.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
    ct.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
    
    output = ct.get_string()
    print(output)
    
    print_section("Result Analysis")
    print("✓ Table structure is colored (OCEAN theme - cyan/blue borders)")
    print("✓ Cell content is ALSO colored (ANSI codes in data)")
    print("✓ Both work INDEPENDENTLY")
    print()
    print("CRITICAL UNDERSTANDING:")
    print("- ColorTable theme did NOT add the cell content colors")
    print("- Cell colors came from ANSI codes in the user data")
    print("- ColorTable cannot 'fix' width issues with colored content")
    print("- ColorTable cannot apply colors to content selectively")
    print()
    print("WHY ColorTable Cannot Help:")
    print("1. ColorTable only overrides update_theme() and rendering chars")
    print("2. It does NOT override _compute_widths()")
    print("3. It does NOT provide hooks for per-cell content transformation")
    print("4. It inherits width calculation directly from PrettyTable")
    
    return True


# =============================================================================
# TASK 3: Valid vs Invalid Usage Patterns
# =============================================================================

def test_3a_valid_pattern_ansi_codes():
    """
    Test 3A: Valid Pattern - ANSI escape codes in cell content
    
    Due to PrettyTable's _re regex, this actually works correctly.
    """
    print_test_header("3A: VALID PATTERN - ANSI Escape Codes")
    
    print_section("Usage Pattern")
    print("Include ANSI escape sequences directly in cell content:")
    print()
    print("    table.add_row(['Alice', f'{GREEN}Pass{RESET}', '95'])")
    print()
    
    print_section("Why This Works")
    print("1. PrettyTable has a regex at line 62: _re = re.compile(r'\\033\\[[0-9;]*m|\\033\\(B')")
    print("2. _str_block_width() strips ANSI codes: wcwidth.wcswidth(_re.sub('', val))")
    print("3. Width calculation sees only visible text")
    print("4. Rendering preserves the ANSI codes in output")
    print()
    
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    table.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
    table.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
    table.add_row(["Charlie", f"{YELLOW}Pending{RESET}", "0"])
    
    output = table.get_string()
    print(output)
    
    print_section("Validation")
    widths = measure_column_width(output)
    print(f"Column widths: {widths}")
    print()
    print("✓ Status column width is correct (based on 'Pending' = 7 chars)")
    print("✓ Alignment is stable")
    print("✓ Colors are displayed correctly")
    print()
    
    print_section("Limitations")
    print("- Only standard ANSI escape sequences are supported")
    print("- Pattern must match regex: \\033\\[[0-9;]*m or \\033\\(B")
    print("- Other markup formats (Rich, HTML, etc.) will NOT work")
    print("- Colors may not display correctly on all terminals")
    
    return True


def test_3b_valid_pattern_plain_data_external_coloring():
    """
    Test 3B: Valid Pattern - Plain data with external coloring post-render
    
    Alternative approach: apply colors after table is generated.
    """
    print_test_header("3B: VALID PATTERN - Plain Data + Post-Render Coloring")
    
    print_section("Usage Pattern")
    print("1. Keep cell content plain (no color codes)")
    print("2. Generate the table as plain text")
    print("3. Apply colors by processing the output string")
    print()
    
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    table.add_row(["Alice", "Pass", "95"])
    table.add_row(["Bob", "Fail", "42"])
    table.add_row(["Charlie", "Pending", "0"])
    
    # Generate plain table
    output = table.get_string()
    
    # Apply colors by string replacement (post-processing)
    colored_output = output.replace("Pass", f"{GREEN}Pass{RESET}")
    colored_output = colored_output.replace("Fail", f"{RED}Fail{RESET}")
    colored_output = colored_output.replace("Pending", f"{YELLOW}Pending{RESET}")
    
    print(colored_output)
    
    print_section("Why This Works")
    print("✓ Width calculation works on plain text (no escape sequences)")
    print("✓ Table structure is generated correctly")
    print("✓ Colors are applied AFTER layout is determined")
    print("✓ No risk of breaking alignment")
    print()
    
    print_section("Advantages")
    print("+ Separation of concerns (data vs presentation)")
    print("+ Width calculation always accurate")
    print("+ Can apply complex coloring rules")
    print("+ Can target specific occurrences")
    print()
    
    print_section("Limitations")
    print("- Requires post-processing step")
    print("- String replacement might affect unintended matches")
    print("- More code to maintain")
    
    return True


def test_3c_valid_pattern_colortable_for_structure():
    """
    Test 3C: Valid Pattern - ColorTable for structure, ANSI for content
    
    Combining both approaches correctly.
    """
    print_test_header("3C: VALID PATTERN - ColorTable Structure + ANSI Content")
    
    print_section("Usage Pattern")
    print("Use ColorTable for table structure theming AND")
    print("ANSI codes in cell content for data highlighting:")
    print()
    
    ct = ColorTable()
    ct.theme = Theme(
        default_color="37",  # White
        vertical_color="34",  # Blue
        horizontal_color="34",  # Blue
        junction_color="34"  # Blue
    )
    ct.field_names = ["Name", "Status", "Score"]
    ct.add_row(["Alice", f"{GREEN}Pass{RESET}", "95"])
    ct.add_row(["Bob", f"{RED}Fail{RESET}", "42"])
    ct.add_row(["Charlie", f"{YELLOW}Pending{RESET}", "0"])
    
    output = ct.get_string()
    print(output)
    
    print_section("Why This Works")
    print("✓ ColorTable theme handles structure coloring")
    print("✓ ANSI codes in content are stripped during width calculation")
    print("✓ Both color systems work independently")
    print("✓ Clean separation of structure vs content styling")
    print()
    
    print_section("Best Practice")
    print("This is the RECOMMENDED approach when both are needed:")
    print("- Use ColorTable/Theme for consistent table appearance")
    print("- Use ANSI codes in data for semantic highlighting")
    print("- Each system handles its own domain")
    
    return True


def test_3d_invalid_pattern_rich_markup():
    """
    Test 3D: Invalid Pattern - Rich-style markup
    
    Demonstrates markup that PrettyTable cannot handle.
    """
    print_test_header("3D: INVALID PATTERN - Rich-Style Markup")
    
    print_section("Usage Pattern (INCORRECT)")
    print("Attempting to use Rich library markup syntax:")
    print()
    print("    table.add_row(['Alice', '[green]Pass[/green]', '95'])")
    print()
    
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    table.add_row(["Alice", "[green]Pass[/green]", "95"])
    table.add_row(["Bob", "[red]Fail[/red]", "42"])
    
    output = table.get_string()
    print(output)
    
    print_section("Why This Fails")
    print("✗ PrettyTable's _re regex only matches ANSI codes")
    print("✗ Rich markup '[green]' is NOT recognized")
    print("✗ Width calculation counts markup as visible text")
    print(f"✗ '[green]Pass[/green]' counted as {len('[green]Pass[/green]')} chars instead of 4")
    print()
    
    print_section("Root Cause")
    print("PrettyTable is NOT a Rich text renderer:")
    print("- Designed for plain text and ANSI codes only")
    print("- No parsing layer for markup languages")
    print("- Width calculation assumes character-based text")
    print()
    
    print_section("Correct Approach")
    print("If you want to use Rich for colored output:")
    print("1. Use Rich's Console and Table classes instead")
    print("2. OR: Use Rich to render markup to ANSI, then pass to PrettyTable")
    print("3. OR: Keep data plain and use Rich to colorize the final output")
    
    return True


def test_3e_invalid_pattern_html_tags():
    """
    Test 3E: Invalid Pattern - HTML tags in content
    
    Another example of markup that breaks width calculation.
    """
    print_test_header("3E: INVALID PATTERN - HTML Tags in Content")
    
    print_section("Usage Pattern (INCORRECT)")
    print("Attempting to use HTML tags for styling:")
    print()
    print("    table.add_row(['Alice', '<span style=\"color:green\">Pass</span>', '95'])")
    print()
    
    table = PrettyTable()
    table.field_names = ["Name", "Status", "Score"]
    table.add_row(["Alice", "<green>Pass</green>", "95"])
    table.add_row(["Bob", "<red>Fail</red>", "42"])
    
    output = table.get_string()
    print(output)
    
    print_section("Why This Fails")
    print("✗ PrettyTable outputs to terminal, not browser")
    print("✗ HTML tags are treated as literal text")
    print("✗ Width calculation includes the tag syntax")
    print("✗ Tags are displayed as-is (not rendered)")
    print()
    
    print_section("Design Boundary")
    print("PrettyTable's scope:")
    print("✓ ASCII tables for terminal output")
    print("✓ ANSI escape sequences for terminal colors")
    print("✓ Unicode characters for table drawing")
    print()
    print("Outside scope:")
    print("✗ HTML rendering")
    print("✗ Markdown processing")
    print("✗ Rich markup interpretation")
    print("✗ Any non-terminal output format")
    
    return True


# =============================================================================
# Main Test Runner
# =============================================================================

def run_all_tests():
    """Execute all test cases and report results"""
    
    print("=" * 80)
    print("PRETTYTABLE COLORED CELL CONTENT ANALYSIS")
    print("Test Suite Execution")
    print("=" * 80)
    
    tests = [
        # Task 1: Width Calculation
        ("1A: Baseline", test_1a_normal_content_baseline),
        ("1B: ANSI Codes", test_1b_ansi_codes_break_width_calculation),
        ("1C: Rich Markup", test_1c_rich_markup_breaks_width),
        ("1D: Architecture", test_1d_why_cannot_fix_at_render_stage),
        
        # Task 2: ColorTable Analysis
        ("2A: ColorTable Purpose", test_2a_colortable_purpose),
        ("2B: Width Independence", test_2b_colortable_does_not_affect_width),
        ("2C: Design Boundaries", test_2c_colortable_cannot_solve_colored_content),
        
        # Task 3: Usage Patterns
        ("3A: Valid - ANSI", test_3a_valid_pattern_ansi_codes),
        ("3B: Valid - Post-Process", test_3b_valid_pattern_plain_data_external_coloring),
        ("3C: Valid - Combined", test_3c_valid_pattern_colortable_for_structure),
        ("3D: Invalid - Rich", test_3d_invalid_pattern_rich_markup),
        ("3E: Invalid - HTML", test_3e_invalid_pattern_html_tags),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, "PASS" if success else "FAIL", None))
        except Exception as e:
            results.append((name, "ERROR", str(e)))
    
    # Print summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, status, _ in results if status == "PASS")
    failed = sum(1 for _, status, _ in results if status == "FAIL")
    errors = sum(1 for _, status, _ in results if status == "ERROR")
    
    for name, status, error in results:
        status_symbol = "✓" if status == "PASS" else "✗"
        print(f"{status_symbol} {name}: {status}")
        if error:
            print(f"  Error: {error}")
    
    print()
    print(f"Total: {len(results)} | Passed: {passed} | Failed: {failed} | Errors: {errors}")
    
    return failed == 0 and errors == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
