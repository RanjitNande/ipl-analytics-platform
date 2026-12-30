"""Prepare or verify the approved Bronze snapshot offline."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.processing import run
from data_collection.sources import ROOT, AcquisitionError

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--verify", action="store_true", help="Require existing manifests. Write nothing.")
    args = parser.parse_args()
    try:
        print(json.dumps(run(ROOT, args.verify), sort_keys=True))
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, sqlite3.Error, ValueError, TypeError, LookupError, RecursionError) as error:
        sys.exit(f"Stopped. Check local evidence ({type(error).__name__}).")
