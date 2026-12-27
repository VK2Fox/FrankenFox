#!/usr/bin/env python3
"""Apply v1.7's verified RX-only overlay, followed by v1.8 reference and graph."""
from pathlib import Path
import subprocess
from prepare_v17_foxhunt import apply as apply_v17

def apply(tree):
    apply_v17(tree)
    patch = Path(__file__).resolve().parents[1] / "firmware/signals/v18-foxhunt-history.patch"
    subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(patch)], cwd=tree, check=True)
