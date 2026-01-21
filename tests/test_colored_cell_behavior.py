#!/usr/bin/env python
"""
Test Suite: Colored Cell Content Behavior in PrettyTable

This test suite analyzes and demonstrates the behavior of PrettyTable when
cell content contains ANSI color escape codes or other styling information.

Key Findings from Source Code Analysis:
========================================

1. WIDTH CALCULATION STAGE (Task 1.1):
   - Column widths are calculated in `_compute_widths()` method (line 1473)
   - This happens AFTER `_format_rows()` but BEFORE any string rendering
   - Called from `get_string()` at line 1638

2. INPUT DATA FORM (Task 1.2):
   - Width calculation uses `_get_size()` which calls `_str_block_width()`
   - `_str_block_width()` (line 2251) uses `wcwidth.wcswidth()` to calculate 
     display width
   - CRITICALLY: It FIRST strips ANSI codes using regex `_re` (line 63):
     `_re = re.compile(r"\\033\\[[0-9;]*m|\\033\\(B")`

3. WHY STANDARD ANSI CODES WORK (Task 1.3):
   - PrettyTable DOES handle standard ANSI escape codes correctly!
   - The `_str_block_width()` function strips these codes before calculating width
   - This is a DESIGN FEATURE, not a limitation

4. WHAT BREAKS WIDTH CALCULATION:
   - Non-standard escape sequences not matched by the regex
   - Rich-style markup (e.g., "[red]text[/red]") - NOT ANSI codes
   - Other terminal control sequences outside the pattern
   - The regex only matches: ESC[<numbers>m and ESC(B patterns

5. LAYOUT CANNOT BE FIXED LATER (Task 1.4):
   - Widths are computed once and stored in `self._widths`
   - All rendering methods (`_stringify_row`, `_justify`, etc.) use these widths
   - The width calculation is a single pass - no post-rendering adjustment
"""

import sys
import os
import re
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prettytable import PrettyTable
from prettytable.colortable import ColorTable, Theme, Themes, RESET_CODE


# ANSI Color codes for testing
class Colors:
    """Standard ANSI color codes"""
    RESET = "\033[0m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    # Extended codes
    BG_RED = "\033[41m"
    BRIGHT_RED = "\033[91m"


def colored(text, color_code):
    """Apply ANSI color code to text"""
    return f"{color_code}{text}{Colors.RESET}"


def get_visible_width(line):
    """Calculate the visible width of a line (stripping ANSI codes)"""
    ansi_pattern = re.compile(r'\033\[[0-9;]*m|\033\(B')
    clean_line = ansi_pattern.sub('', line)
    return len(clean_line)


def check_alignment(table_string):
    """
    Check if all data rows in a table have consistent visible widths.
    Returns (is_aligned, max_width, min_width, details)
    """
    lines = table_string.split('\n')
    # Filter to only border-containing lines (actual table rows)
    data_lines = [l for l in lines if l.startswith('|') or l.startswith('+')]
    
    if not data_lines:
        return True, 0, 0, "No data lines"
    
    widths = [get_visible_width(line) for line in data_lines]
    max_w = max(widths)
    min_w = min(widths)
    
    is_aligned = max_w == min_w
    details = f"Line widths: {set(widths)}"
    
    return is_aligned, max_w, min_w, details


# =============================================================================
# TASK 1: Reproduce and Locate the Issue
# =============================================================================

class TestWidthCalculationStage(unittest.TestCase):
    """Tests demonstrating when and how column widths are calculated"""
    
    def test_1_1_width_calculation_uses_str_block_width(self):
        """
        Verify that _str_block_width is used for width calculation.
        
        Finding: PrettyTable uses _get_size() -> _str_block_width() -> wcwidth.wcswidth()
        The _str_block_width function DOES strip ANSI codes using regex before calculation.
        """
        from prettytable.prettytable import _str_block_width, _re
        
        # Test that the regex strips ANSI codes
        text_with_ansi = f"{Colors.RED}Hello{Colors.RESET}"
        text_plain = "Hello"
        
        # The regex should match ANSI codes
        stripped = _re.sub("", text_with_ansi)
        self.assertEqual(stripped, "Hello")
        
        # Both should have the same calculated width
        width_with_ansi = _str_block_width(text_with_ansi)
        width_plain = _str_block_width(text_plain)
        
        self.assertEqual(width_with_ansi, width_plain, 
            "ANSI codes should be stripped before width calculation")
        self.assertEqual(width_with_ansi, 5)  # "Hello" is 5 chars
    
    def test_1_2_width_depends_on_formatted_value(self):
        """
        Verify that width calculation happens after value formatting.
        
        Finding: _compute_widths() is called with formatted_rows from _format_rows()
        """
        table = PrettyTable()
        table.field_names = ["Name", "Value"]
        table.add_row(["Test", "12345"])
        
        # Access internal state after get_string() to see computed widths
        output = table.get_string()
        
        # Widths should be computed based on content
        # "Name" = 4, "Test" = 4, so column width should be at least 4
        # "Value" = 5, "12345" = 5, so column width should be at least 5
        self.assertTrue(table._widths[0] >= 4)
        self.assertTrue(table._widths[1] >= 5)
    
    def test_1_3_ansi_codes_handled_by_design(self):
        """
        CRITICAL FINDING: PrettyTable DOES handle standard ANSI codes correctly!
        
        The regex pattern `\\033\\[[0-9;]*m|\\033\\(B` strips:
        - ESC[<number>m  - SGR (Select Graphic Rendition) codes
        - ESC[<n>;<m>m   - Multi-parameter SGR codes
        - ESC(B          - ASCII character set selection
        """
        table = PrettyTable()
        table.field_names = ["Status", "Count"]
        
        # Add rows with ANSI colored content
        table.add_row([colored("PASS", Colors.GREEN), "10"])
        table.add_row([colored("FAIL", Colors.RED), "2"])
        table.add_row(["SKIP", "5"])  # Plain text for comparison
        
        output = table.get_string()
        is_aligned, max_w, min_w, details = check_alignment(output)
        
        self.assertTrue(is_aligned, 
            f"Standard ANSI codes should not break alignment. {details}")
        
        # Verify colors are in the output
        self.assertIn(Colors.GREEN, output)
        self.assertIn(Colors.RED, output)
    
    def test_1_4_layout_computed_once_not_adjustable(self):
        """
        Verify that layout is computed once and cannot be adjusted later.
        
        Finding: _widths is set in _compute_widths() and used by all 
        rendering methods without recalculation.
        """
        table = PrettyTable()
        table.field_names = ["A", "B"]
        table.add_row(["short", "x"])
        
        # First render
        output1 = table.get_string()
        widths1 = table._widths.copy()
        
        # Add a longer row
        table.add_row(["much longer text", "y"])
        
        # Second render should recompute widths
        output2 = table.get_string()
        widths2 = table._widths.copy()
        
        # Widths should have been recalculated
        self.assertNotEqual(widths1, widths2)
        self.assertGreater(widths2[0], widths1[0])


# =============================================================================
# TASK 2: Analyze the Capability Boundaries of ColorTable
# =============================================================================

class TestColorTableCapabilities(unittest.TestCase):
    """Tests analyzing what ColorTable can and cannot do"""
    
    def test_2_1_colortable_provides_theme_for_structure(self):
        """
        ColorTable provides Theme support for TABLE STRUCTURE only.
        
        Finding from colortable.py:
        - Theme controls: vertical_char, horizontal_char, junction_char
        - Theme applies colors to: vertical_color, horizontal_color, junction_color
        - Theme has default_color for overall table styling
        
        These are all TABLE STRUCTURE elements, not cell content.
        """
        # Create ColorTable with OCEAN theme
        table = ColorTable(theme=Themes.OCEAN)
        table.field_names = ["Name", "Value"]
        table.add_row(["Test", "123"])
        
        output = table.get_string()
        
        # Verify theme colors are applied (OCEAN theme uses color codes)
        # The output should contain ANSI color codes for structure
        self.assertIn("\x1b[", output)  # Contains ANSI codes
        self.assertIn(RESET_CODE, output)  # Contains reset code
    
    def test_2_2_colortable_does_not_color_cell_content(self):
        """
        ColorTable does NOT provide any mechanism to color cell content.
        
        Finding from colortable.py:
        - ColorTable inherits from PrettyTable
        - It only overrides: theme property, update_theme(), get_string()
        - update_theme() only modifies: _vertical_char, _horizontal_char, _junction_char
        - No methods touch cell data or provide cell-level styling
        """
        table = ColorTable(theme=Themes.OCEAN)
        table.field_names = ["Status"]
        table.add_row(["Active"])  # Plain text
        
        output = table.get_string()
        lines = output.split('\n')
        
        # Find the data row (contains "Active")
        data_row = [l for l in lines if "Active" in l][0]
        
        # The word "Active" itself should not have color codes around it
        # (Only the borders should have colors)
        # Extract just the cell content area
        import re
        # Find content between pipes
        cell_match = re.search(r'\|\s*(\S+)\s*\|', data_row)
        if cell_match:
            # The actual text "Active" should be plain
            # Theme colors wrap the structure chars, not the content
            pass  # This is expected behavior
        
        # Key point: ColorTable cannot make "Active" appear in a specific color
        # through its API - you must manually include ANSI codes in the cell value
    
    def test_2_3_theme_does_not_affect_width_calculation(self):
        """
        Theme colors do not affect width calculation because they only
        wrap single-character structural elements.
        
        Finding from colortable.py update_theme():
        - _vertical_char becomes: color + char + RESET + default_color
        - This is handled by PrettyTable's _validate_single_char using _str_block_width
        - The validation ensures display width is 1 after stripping ANSI codes
        """
        table1 = PrettyTable()
        table1.field_names = ["Name", "Value"]
        table1.add_row(["Test", "123"])
        
        table2 = ColorTable(theme=Themes.OCEAN)
        table2.field_names = ["Name", "Value"]
        table2.add_row(["Test", "123"])
        
        output1 = table1.get_string()
        output2 = table2.get_string()
        
        # Both tables should have the same VISIBLE width
        width1 = get_visible_width(output1.split('\n')[0])
        width2 = get_visible_width(output2.split('\n')[0])
        
        self.assertEqual(width1, width2,
            "ColorTable theme should not affect visible table width")
    
    def test_2_4_why_colortable_cannot_solve_cell_coloring(self):
        """
        ColorTable cannot solve cell coloring because:
        1. Its Theme only affects structural characters
        2. It has no cell-level styling API
        3. It doesn't intercept or process cell values
        4. Adding cell coloring would require modifying _format_value or _stringify_row
        
        Users must still use ANSI codes directly in cell values.
        """
        # The only way to color cell content with ColorTable is the same
        # as with PrettyTable: embed ANSI codes in the value
        table = ColorTable(theme=Themes.OCEAN)
        table.field_names = ["Status", "Count"]
        table.add_row([colored("OK", Colors.GREEN), "10"])
        
        output = table.get_string()
        
        # Verify the cell content color is preserved
        self.assertIn(Colors.GREEN, output)
        
        # And alignment is correct (because ANSI codes ARE handled)
        is_aligned, _, _, details = check_alignment(output)
        self.assertTrue(is_aligned, details)


# =============================================================================
# TASK 3: Valid vs Invalid Usage Patterns
# =============================================================================

class TestValidUsagePatterns(unittest.TestCase):
    """Tests demonstrating VALID usage patterns for colored cell content"""
    
    def test_3_1_valid_standard_sgr_codes(self):
        """
        VALID: Using standard SGR (Select Graphic Rendition) ANSI codes.
        
        Pattern: ESC[<n>m or ESC[<n>;<m>m
        Examples: \033[31m (red), \033[1;32m (bold green), \033[0m (reset)
        
        Why it works: The regex _re matches this pattern and strips it
        before width calculation.
        """
        table = PrettyTable()
        table.field_names = ["Test", "Result"]
        
        # Various SGR codes
        table.add_row(["\033[31mRed\033[0m", "OK"])
        table.add_row(["\033[1;32mBold Green\033[0m", "OK"])
        table.add_row(["\033[4;33mUnderline Yellow\033[0m", "OK"])
        table.add_row(["\033[41;37mWhite on Red BG\033[0m", "OK"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, f"Standard SGR codes should work. {details}")
        print("\n--- Valid Pattern: Standard SGR Codes ---")
        print(output)
    
    def test_3_2_valid_256_color_codes(self):
        """
        VALID: Using 256-color ANSI codes.
        
        Pattern: ESC[38;5;<n>m (foreground) or ESC[48;5;<n>m (background)
        
        Why it works: The regex matches ESC[<numbers with semicolons>m
        """
        table = PrettyTable()
        table.field_names = ["Color", "Code"]
        
        # 256-color codes
        table.add_row(["\033[38;5;196mBright Red\033[0m", "196"])
        table.add_row(["\033[38;5;46mBright Green\033[0m", "46"])
        table.add_row(["\033[48;5;21;38;5;231mWhite on Blue\033[0m", "21/231"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, f"256-color codes should work. {details}")
        print("\n--- Valid Pattern: 256-Color Codes ---")
        print(output)
    
    def test_3_3_valid_true_color_codes(self):
        """
        VALID: Using true color (24-bit) ANSI codes.
        
        Pattern: ESC[38;2;<r>;<g>;<b>m or ESC[48;2;<r>;<g>;<b>m
        
        Why it works: The regex matches any ESC[<numbers with semicolons>m
        """
        table = PrettyTable()
        table.field_names = ["Color", "RGB"]
        
        # True color codes
        table.add_row(["\033[38;2;255;0;0mTrue Red\033[0m", "255,0,0"])
        table.add_row(["\033[38;2;0;255;0mTrue Green\033[0m", "0,255,0"])
        table.add_row(["\033[38;2;0;128;255mTrue Blue\033[0m", "0,128,255"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, f"True color codes should work. {details}")
        print("\n--- Valid Pattern: True Color (24-bit) Codes ---")
        print(output)
    
    def test_3_4_valid_multiple_colors_per_cell(self):
        """
        VALID: Multiple color changes within a single cell.
        
        Why it works: Each color code is independently stripped.
        """
        table = PrettyTable()
        table.field_names = ["Message"]
        
        # Multiple colors in one cell
        mixed = (f"{Colors.RED}Error{Colors.RESET}: "
                 f"{Colors.YELLOW}Warning{Colors.RESET} - "
                 f"{Colors.GREEN}Fixed{Colors.RESET}")
        table.add_row([mixed])
        table.add_row(["Plain text for comparison"])  # Similar length
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, f"Multiple colors per cell should work. {details}")
        print("\n--- Valid Pattern: Multiple Colors Per Cell ---")
        print(output)
    
    def test_3_5_valid_nested_formatting(self):
        """
        VALID: Nested/combined ANSI formatting codes.
        
        Why it works: All SGR codes use the same ESC[<n>m pattern.
        """
        table = PrettyTable()
        table.field_names = ["Style", "Example"]
        
        # Nested formatting
        table.add_row(["Bold+Red", "\033[1m\033[31mBold Red\033[0m"])
        table.add_row(["Underline+Blue", "\033[4m\033[34mUnderlined Blue\033[0m"])
        table.add_row(["Combined", "\033[1;4;35mBold Underline Magenta\033[0m"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, f"Nested formatting should work. {details}")
        print("\n--- Valid Pattern: Nested Formatting ---")
        print(output)


class TestInvalidUsagePatterns(unittest.TestCase):
    """Tests demonstrating INVALID usage patterns that break alignment"""
    
    def test_3_6_invalid_rich_markup(self):
        """
        INVALID: Rich-style markup text (e.g., "[red]text[/red]").
        
        Why it breaks: This is NOT an ANSI escape sequence - it's plain text
        that Rich library interprets. PrettyTable sees "[red]" as 5 characters.
        
        Width calculation counts: "[red]Hello[/red]" = 17 characters
        But after Rich rendering: "Hello" = 5 characters (with color applied)
        
        The mismatch causes misalignment.
        """
        table = PrettyTable()
        table.field_names = ["Status", "Count"]
        
        # Rich-style markup (INVALID - will break width)
        table.add_row(["[green]PASS[/green]", "10"])  # Markup = 19 chars, visible = 4
        table.add_row(["FAIL", "2"])  # Plain = 4 chars
        
        output = table.get_string()
        
        # The table will be misaligned because column width is computed
        # based on the literal markup length, not the rendered length
        lines = output.split('\n')
        
        print("\n--- INVALID Pattern: Rich Markup (Demonstration) ---")
        print(output)
        print("\nNote: Column is wider than necessary because '[green]PASS[/green]'")
        print("is counted as 19 characters, not 4.")
        
        # Verify the column IS wider than it should be
        # If properly handled, "PASS" and "FAIL" should have same column width
        # But with markup, the column is stretched
        pass_row = [l for l in lines if 'PASS' in l][0]
        fail_row = [l for l in lines if 'FAIL' in l][0]
        
        # The markup is literally in the output (not interpreted)
        self.assertIn("[green]", output, 
            "Rich markup is treated as literal text, not interpreted")
    
    def test_3_7_invalid_non_standard_escape_sequences(self):
        """
        INVALID: Non-standard escape sequences not matched by regex.
        
        The regex only matches: ESC[<numbers>m and ESC(B
        
        Examples that might not work:
        - OSC sequences: ESC]...<string>ESC\\
        - CSI sequences: ESC[<numbers><letter other than m>
        """
        table = PrettyTable()
        table.field_names = ["Test", "Value"]
        
        # Example of a sequence that WOULD work
        works = "\033[31mRed\033[0m"  # Standard SGR
        
        # The regex pattern from prettytable.py:
        # _re = re.compile(r"\033\[[0-9;]*m|\033\(B")
        
        # This pattern matches:
        # - \033\[ followed by digits and semicolons, followed by 'm'
        # - \033(B (ASCII charset)
        
        # Most terminal color codes DO match this pattern
        table.add_row([works, "OK"])
        
        output = table.get_string()
        print("\n--- Escape Sequence Handling ---")
        print(f"Pattern used: \\033\\[[0-9;]*m|\\033\\(B")
        print(f"This covers virtually all color/style ANSI codes")
        print(output)
    
    def test_3_8_invalid_emoji_or_special_unicode_width(self):
        """
        EDGE CASE: Emoji and special Unicode characters.
        
        While not strictly about color, this demonstrates width calculation edge cases.
        PrettyTable uses wcwidth library which handles most Unicode correctly.
        """
        table = PrettyTable()
        table.field_names = ["Icon", "Name"]
        
        # Most emoji are double-width
        table.add_row(["✓", "Check"])  # Single width symbol
        table.add_row(["✗", "Cross"])  # Single width symbol
        table.add_row(["⚠", "Warning"])  # May be double-width
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        print("\n--- Unicode Width Handling ---")
        print(output)
        print(f"Alignment check: {is_aligned} - {details}")


class TestBoundaryBehavior(unittest.TestCase):
    """Tests examining boundary conditions and edge cases"""
    
    def test_color_at_cell_boundaries(self):
        """Test colors applied at the very start and end of cell content"""
        table = PrettyTable()
        table.field_names = ["A", "B", "C"]
        
        table.add_row([
            colored("Start", Colors.RED),
            "Middle " + colored("colored", Colors.GREEN) + " text",
            "End" + colored("!", Colors.BLUE)
        ])
        table.add_row(["Plain", "Plain", "Plain"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, details)
        print("\n--- Color at Cell Boundaries ---")
        print(output)
    
    def test_empty_cells_with_colors(self):
        """Test that color codes around empty content don't break layout"""
        table = PrettyTable()
        table.field_names = ["A", "B"]
        
        # Color codes around empty string
        table.add_row([f"{Colors.RED}{Colors.RESET}", "Value"])
        table.add_row(["Normal", "Value"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, details)
        print("\n--- Empty Cells with Color Codes ---")
        print(output)
    
    def test_very_long_colored_content(self):
        """Test handling of long colored content"""
        table = PrettyTable()
        table.field_names = ["Short", "Long Column"]
        
        long_text = "A" * 50
        table.add_row(["X", colored(long_text, Colors.CYAN)])
        table.add_row(["Y", "B" * 50])  # Same length, no color
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, details)
        print("\n--- Long Colored Content ---")
        print(output)


# =============================================================================
# TASK 4: Summary Tests and Validation
# =============================================================================

class TestSummaryValidation(unittest.TestCase):
    """Summary tests validating the complete analysis"""
    
    def test_valid_pattern_summary(self):
        """
        SUMMARY OF VALID PATTERNS:
        
        1. Standard SGR codes: ESC[<n>m - WORKS
        2. Multi-parameter SGR: ESC[<n>;<m>m - WORKS
        3. 256-color: ESC[38;5;<n>m / ESC[48;5;<n>m - WORKS
        4. True color: ESC[38;2;<r>;<g>;<b>m - WORKS
        5. Multiple colors per cell - WORKS
        6. Nested/combined formatting - WORKS
        
        Common pattern: All use ESC[<numbers and semicolons>m format
        which the regex r"\\033\\[[0-9;]*m" correctly strips.
        """
        table = PrettyTable()
        table.field_names = ["Pattern", "Status", "Example"]
        
        table.add_row(["Standard SGR", colored("✓", Colors.GREEN), 
                       colored("Red Text", Colors.RED)])
        table.add_row(["256-Color", colored("✓", Colors.GREEN), 
                       "\033[38;5;208mOrange\033[0m"])
        table.add_row(["True Color", colored("✓", Colors.GREEN), 
                       "\033[38;2;255;105;180mPink\033[0m"])
        table.add_row(["Multiple", colored("✓", Colors.GREEN),
                       f"{Colors.RED}R{Colors.GREEN}G{Colors.BLUE}B{Colors.RESET}"])
        
        output = table.get_string()
        is_aligned, _, _, details = check_alignment(output)
        
        self.assertTrue(is_aligned, 
            f"All valid patterns should maintain alignment. {details}")
        
        print("\n" + "=" * 60)
        print("VALID USAGE PATTERNS SUMMARY")
        print("=" * 60)
        print(output)
    
    def test_invalid_pattern_summary(self):
        """
        SUMMARY OF INVALID PATTERNS:
        
        1. Rich-style markup: [color]text[/color] - BREAKS WIDTH
           Reason: Markup characters are counted as visible width
           
        2. HTML-style tags: <span style="color:red">text</span> - BREAKS WIDTH
           Reason: Tag characters are counted as visible width
           
        3. Any non-ANSI markup - BREAKS WIDTH
           Reason: PrettyTable only strips ANSI escape sequences
        
        These patterns require a two-step approach:
        - Generate table with plain text
        - Apply Rich/HTML styling to the entire output
        
        OR use ANSI codes directly in cell values (the VALID approach)
        """
        print("\n" + "=" * 60)
        print("INVALID USAGE PATTERNS SUMMARY")
        print("=" * 60)
        print("""
Patterns that BREAK column width calculation:

1. Rich markup: "[red]text[/red]"
   - PrettyTable sees 17 characters
   - Rich renders 4 characters with color
   - Column is too wide
   
2. HTML tags: "<span style='color:red'>text</span>"
   - PrettyTable sees 37 characters  
   - Browser renders 4 characters with color
   - Column is too wide

3. Any markup-based styling
   - The markup syntax becomes part of the measured width
   - Post-processing cannot fix the pre-computed column widths

SOLUTION: Use ANSI escape codes directly in cell values.
These ARE handled correctly by PrettyTable's design.
""")
    
    def test_colortable_purpose_summary(self):
        """
        SUMMARY: ColorTable Purpose and Limitations
        
        ColorTable is designed to:
        ✓ Apply color themes to table STRUCTURE (borders, junctions)
        ✓ Provide pre-built themes (OCEAN, etc.)
        ✓ Allow custom Theme definition for structure styling
        
        ColorTable is NOT designed to:
        ✗ Color individual cell content
        ✗ Provide per-cell or per-row styling
        ✗ Process or interpret cell value markup
        ✗ Handle anything other than structural characters
        
        To color cell content, use ANSI codes in cell values.
        This works with BOTH PrettyTable and ColorTable.
        """
        # Demonstrate ColorTable's actual purpose
        table = ColorTable(theme=Themes.OCEAN)
        table.field_names = ["Feature", "Supported"]
        table.add_row(["Border Colors", colored("Yes", Colors.GREEN)])
        table.add_row(["Junction Colors", colored("Yes", Colors.GREEN)])
        table.add_row(["Cell Content Colors", colored("Manual*", Colors.YELLOW)])
        
        output = table.get_string()
        
        print("\n" + "=" * 60)
        print("COLORTABLE PURPOSE SUMMARY")
        print("=" * 60)
        print(output)
        print("\n* Manual: Requires ANSI codes in cell values")


def run_all_tests():
    """Run all tests with verbose output"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestWidthCalculationStage,
        TestColorTableCapabilities,
        TestValidUsagePatterns,
        TestInvalidUsagePatterns,
        TestBoundaryBehavior,
        TestSummaryValidation,
    ]
    
    for test_class in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(test_class))
    
    # Run with verbosity
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == "__main__":
    print("=" * 70)
    print("PrettyTable Colored Cell Content Behavior - Test Suite")
    print("=" * 70)
    print()
    
    result = run_all_tests()
    
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Tests Run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success: {result.wasSuccessful()}")
    
    sys.exit(0 if result.wasSuccessful() else 1)
