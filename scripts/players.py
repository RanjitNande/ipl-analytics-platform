"""Reproduce the reviewed player snapshot offline. Default to verification only."""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.players import run
from data_collection.sources import ROOT, AcquisitionError

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true", help="Build the reviewed snapshot from private evidence")
    mode.add_argument("--pilot", action="store_true", help="Use the 14-player sample")
    args = parser.parse_args()
    try:
        run(ROOT, pilot=args.pilot, build=args.build)
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, sqlite3.Error, RecursionError) as error:
        sys.exit(f"Stopped. Check player evidence ({type(error).__name__}).")
