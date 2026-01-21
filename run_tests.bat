@echo off
REM run_tests.bat - One-click test runner for PrettyTable Colored Cell Analysis
REM 
REM This script runs all tests related to colored cell content behavior in PrettyTable.
REM It can be executed in a clean environment with minimal dependencies.
REM
REM Requirements:
REM   - Python 3.7+ 
REM   - wcwidth library (usually installed with prettytable)
REM
REM Usage:
REM   run_tests.bat
REM

echo ========================================================================
echo PrettyTable Colored Cell Content Behavior - Test Runner
echo ========================================================================
echo.

REM Change to the directory containing this script
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7 or higher
    exit /b 1
)

echo Python found:
python --version
echo.

REM Check for required dependencies
echo Checking dependencies...
python -c "import wcwidth" >nul 2>&1
if errorlevel 1 (
    echo Installing wcwidth...
    pip install wcwidth
)

echo.
echo Running tests...
echo ========================================================================
echo.

REM Run the test suite
python -m tests.test_colored_cell_behavior

REM Capture the exit code
set TEST_EXIT_CODE=%ERRORLEVEL%

echo.
echo ========================================================================
if %TEST_EXIT_CODE% EQU 0 (
    echo All tests passed!
) else (
    echo Some tests failed. Exit code: %TEST_EXIT_CODE%
)
echo ========================================================================

exit /b %TEST_EXIT_CODE%
