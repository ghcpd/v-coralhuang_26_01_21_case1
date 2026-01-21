#!/usr/bin/env python
import os
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQ = ROOT / "requirements-test.txt"

def ensure_deps():
    if not REQ.exists():
        return
    # Install into current environment; users can use venv/conda if desired.
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(REQ)])


def main():
    ensure_deps()
    # Ensure local package is importable
    env = os.environ.copy()
    env.setdefault("PYTHONPATH", str(ROOT))
    cmd = [sys.executable, "-m", "pytest", "-q", "tests"]
    raise SystemExit(subprocess.call(cmd, env=env))


if __name__ == "__main__":
    main()
