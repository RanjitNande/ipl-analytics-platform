"""Build or verify the private competition inventory without network access."""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.competitions import run
from data_collection.sources import AcquisitionError

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--verify", action="store_true", help="Require the exact existing report")
    args = parser.parse_args()
    try:
        print(run(verify=args.verify))
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, sqlite3.Error, RecursionError) as error:
        sys.exit(f"Check coverage evidence ({type(error).__name__}).")
