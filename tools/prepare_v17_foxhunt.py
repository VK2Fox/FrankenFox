#!/usr/bin/env python3
"""Apply the dedicated receive-only Fox Hunt overlay to the pinned v1.6 source."""
from pathlib import Path
import sys
import subprocess

def apply(tree):
    patch = Path(__file__).resolve().parents[1] / "firmware/signals/v17-foxhunt.patch"
    subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(patch)], cwd=tree, check=True)

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
