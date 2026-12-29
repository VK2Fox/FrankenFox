#!/usr/bin/env python3
"""Apply v1.8 overlay followed by v1.9 swept RSSI."""
from pathlib import Path
import subprocess
from prepare_v18_foxhunt import apply as apply_v18

def apply(tree):
    apply_v18(tree)
    patch = Path(__file__).resolve().parents[1] / "firmware/signals/v19-spectrum.patch"
    subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(patch)], cwd=tree, check=True)
