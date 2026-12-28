"""Plan the three approved historical archives. Other modes require explicit selection."""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.download import Downloader
from data_collection.history import reconcile, run
from data_collection.sources import AcquisitionError
from data_collection.years import run as run_years


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true", help="Acquire missing inputs and publish")
    mode.add_argument("--verify", action="store_true", help="Check local history without writes")
    mode.add_argument("--rebuild", action="store_true", help="Recover missing files offline")
    args = parser.parse_args()
    try:
        job = Downloader()
        if (job.workspace / "data/bronze/manifests/global.sqlite").exists() and (
                args.verify or args.rebuild or args.execute):
            if args.execute:
                print("Global index present. Checking existing history offline. "
                      "Use acquire_years.py for authorised year downloads.")
            run_years(job, "rebuild" if args.rebuild else "verify")
        elif args.rebuild:
            reconcile(job)
        else:
            run(job, execute=args.execute, verify=args.verify)
    except AcquisitionError as error:
        print(f"History stopped. {error}", file=sys.stderr)
        return 1
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        print(f"History stopped. Check local inputs ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
