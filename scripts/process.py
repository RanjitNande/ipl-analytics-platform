"""Run CricIntel process commands from this checkout."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cli import main

if __name__ == "__main__":
    sys.exit(main("process"))
