"""Reproduce photo coverage and the private backlog offline. Default to verification only."""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection import jerseys
from data_collection.photo_review import batch, run
from data_collection.sources import ROOT, AcquisitionError

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true", help="Build missing outputs from private evidence")
    parser.add_argument("--jerseys", action="store_true", help="Verify the latest roster and jersey portraits")
    mode.add_argument("--batch", choices=("check_category", "resolve_identity", "seek_new_evidence"),
                      help="List the next 25 private player IDs offline")
    parser.add_argument("--after", help="Last completed ID in this queue")
    args = parser.parse_args()
    if args.jerseys and args.batch:
        parser.error("The historical queue predates the jersey review")
    if args.after is not None and not args.batch:
        parser.error("--after requires --batch")
    try:
        if args.jerseys:
            jerseys.run(ROOT, build=args.build)
        elif args.batch:
            for pid in batch(ROOT, args.batch, args.after):
                print(pid)
        else:
            run(ROOT, build=args.build)
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, sqlite3.Error, RecursionError) as error:
        sys.exit(f"Stopped. Check player evidence ({type(error).__name__}).")
