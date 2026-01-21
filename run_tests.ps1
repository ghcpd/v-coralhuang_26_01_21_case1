# One-Click Test Runner for PrettyTable Colored Content Analysis (PowerShell)
# This script ensures all dependencies are available and runs the complete test suite.

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "PRETTYTABLE COLORED CONTENT - ONE-CLICK TEST RUNNER" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "Checking Python version..." -ForegroundColor Yellow
try {
    $pythonVersion = & python --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ $pythonVersion" -ForegroundColor Green
    } else {
        Write-Host "❌ Python not found in PATH" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "❌ Python not found" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Check and install dependencies
Write-Host "Checking dependencies..." -ForegroundColor Yellow

$required = @("prettytable", "wcwidth", "colorama")
$missing = @()

foreach ($package in $required) {
    $result = & python -c "import $package" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ $package is installed" -ForegroundColor Green
    } else {
        Write-Host "✗ $package is not installed" -ForegroundColor Yellow
        $missing += $package
    }
}

if ($missing.Count -gt 0) {
    Write-Host ""
    Write-Host "📦 Installing missing packages: $($missing -join ', ')" -ForegroundColor Yellow
    & python -m pip install --quiet $missing
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ All dependencies installed successfully" -ForegroundColor Green
    } else {
        Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "RUNNING TEST SUITE" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""

# Run the test suite
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$testFile = Join-Path $scriptDir "test_colored_content.py"

if (Test-Path $testFile) {
    & python $testFile
    $testResult = $LASTEXITCODE
} else {
    Write-Host "❌ Test file not found: $testFile" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
if ($testResult -eq 0) {
    Write-Host "✅ ALL TESTS COMPLETED SUCCESSFULLY" -ForegroundColor Green
} else {
    Write-Host "❌ SOME TESTS FAILED" -ForegroundColor Red
}
Write-Host "================================================================================" -ForegroundColor Cyan

exit $testResult
