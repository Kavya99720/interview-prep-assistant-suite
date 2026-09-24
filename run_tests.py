from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECTS = [
    ROOT / "1-rag-from-scratch",
    ROOT / "2-react-agent-from-scratch",
    ROOT / "3-mcp-server-from-scratch",
]


def main() -> int:
    overall = 0

    for project in PROJECTS:
        print(f"\n=== Running tests for {project.name} ===")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            cwd=project,
            capture_output=False,
        )
        if result.returncode != 0:
            overall = result.returncode
            print(f"\nTests failed in {project.name}")

    if overall == 0:
        print("\nAll project test suites passed.")
    return overall


if __name__ == "__main__":
    raise SystemExit(main())
