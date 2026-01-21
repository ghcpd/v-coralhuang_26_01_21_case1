#!/usr/bin/env python3
"""
One-Click Test Runner for PrettyTable Colored Content Analysis

This script ensures all dependencies are available and runs the complete test suite.
"""

import subprocess
import sys
import os


def check_python_version():
    """Verify Python version is adequate"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 6):
        print("❌ Python 3.6 or higher is required")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_and_install_dependencies():
    """Check for required packages and install if missing"""
    required_packages = {
        'prettytable': 'prettytable',
        'wcwidth': 'wcwidth',
        'colorama': 'colorama'
    }
    
    missing = []
    
    for import_name, package_name in required_packages.items():
        try:
            __import__(import_name)
            print(f"✓ {package_name} is installed")
        except ImportError:
            print(f"✗ {package_name} is not installed")
            missing.append(package_name)
    
    if missing:
        print(f"\n📦 Installing missing packages: {', '.join(missing)}")
        try:
            subprocess.check_call([
                sys.executable, '-m', 'pip', 'install', '--quiet'
            ] + missing)
            print("✓ All dependencies installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            return False
    
    return True


def run_tests():
    """Execute the test suite"""
    print("\n" + "=" * 80)
    print("RUNNING TEST SUITE")
    print("=" * 80 + "\n")
    
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    test_file = os.path.join(script_dir, 'test_colored_content.py')
    
    if not os.path.exists(test_file):
        print(f"❌ Test file not found: {test_file}")
        return False
    
    try:
        # Run the test file
        result = subprocess.run(
            [sys.executable, test_file],
            cwd=script_dir,
            capture_output=False
        )
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return False


def main():
    """Main entry point"""
    print("=" * 80)
    print("PRETTYTABLE COLORED CONTENT - ONE-CLICK TEST RUNNER")
    print("=" * 80 + "\n")
    
    # Step 1: Check Python version
    if not check_python_version():
        return 1
    
    print()
    
    # Step 2: Check and install dependencies
    if not check_and_install_dependencies():
        return 1
    
    # Step 3: Run tests
    success = run_tests()
    
    # Step 4: Print final result
    print("\n" + "=" * 80)
    if success:
        print("✅ ALL TESTS COMPLETED SUCCESSFULLY")
    else:
        print("❌ SOME TESTS FAILED")
    print("=" * 80)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
