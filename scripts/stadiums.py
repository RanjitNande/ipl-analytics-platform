"""Verify the stadium release offline, including the twelve approved pilot views."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.sources import ROOT, AcquisitionError
from data_collection.stadiums import run
from data_collection.venue_coverage import release

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pilot", action="store_true", help="Check only the original gallery")
    parser.add_argument("--build", action="store_true", help="Recreate missing derived files")
    try:
        args = parser.parse_args()
        if args.pilot:
            run(ROOT, build=args.build)
        else:
            release(ROOT, build=args.build)
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, RecursionError) as error:
        sys.exit(f"Stopped. Check stadium evidence ({type(error).__name__}).")
