#!/bin/bash
# run_tests.sh - One-click test runner for PrettyTable Colored Cell Analysis
#
# This script runs all tests related to colored cell content behavior in PrettyTable.
# It can be executed in a clean environment with minimal dependencies.
#
# Requirements:
#   - Python 3.7+
#   - wcwidth library (usually installed with prettytable)
#
# Usage:
#   ./run_tests.sh
#   # or
#   bash run_tests.sh
#

echo "========================================================================"
echo "PrettyTable Colored Cell Content Behavior - Test Runner"
echo "========================================================================"
echo

# Change to the directory containing this script
cd "$(dirname "$0")"

# Check if Python is available
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "ERROR: Python is not installed or not in PATH"
    echo "Please install Python 3.7 or higher"
    exit 1
fi

# Determine Python command
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
else
    PYTHON_CMD=python
fi

echo "Python found:"
$PYTHON_CMD --version
echo

# Check for required dependencies
echo "Checking dependencies..."
if ! $PYTHON_CMD -c "import wcwidth" 2>/dev/null; then
    echo "Installing wcwidth..."
    pip install wcwidth || pip3 install wcwidth
fi

echo
echo "Running tests..."
echo "========================================================================"
echo

# Run the test suite
$PYTHON_CMD -m tests.test_colored_cell_behavior

# Capture the exit code
TEST_EXIT_CODE=$?

echo
echo "========================================================================"
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "All tests passed!"
else
    echo "Some tests failed. Exit code: $TEST_EXIT_CODE"
fi
echo "========================================================================"

exit $TEST_EXIT_CODE
