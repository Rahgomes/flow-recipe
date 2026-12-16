#!/usr/bin/env python3
"""Writes flow-recipe.zip: only what an agent needs, inside one folder ready to drop in place."""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP = ["SKILL.md", "recipe.py", "LICENSE", "flow_recipe/*.py", "references/*.md", "examples/*.json", "examples/custom/*.py", "tools/*.mjs"]

target = Path(sys.argv[1] if len(sys.argv) > 1 else "flow-recipe.zip")
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
    for pattern in KEEP:
        for path in sorted(ROOT.glob(pattern)):
            info = zipfile.ZipInfo(f"flow-recipe/{path.relative_to(ROOT).as_posix()}", (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, path.read_bytes())
print(f"{target}  {target.stat().st_size / 1024:.0f} KB")
