#!/usr/bin/env python3
"""Flow Recipe. Run `python3 recipe.py --help`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flow_recipe.cli import main  # noqa: E402

sys.exit(main())
