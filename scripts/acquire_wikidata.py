"""Verify the ten Wikidata references offline or explicitly resume the approved pilot."""

import argparse
import logging
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.download import Downloader, Policy
from data_collection.sources import AcquisitionError
from data_collection.wikidata import run


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--execute", action="store_true", help="Fetch missing items and resume publication locally")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        job = Downloader(policy=Policy(interval=3, retries=1, total_timeout=90))
        print(run(job, execute=args.execute))
    except (AcquisitionError, OSError, ValueError, TypeError, KeyError, AttributeError,
            sqlite3.Error, RecursionError) as error:
        print(f"Pilot stopped ({type(error).__name__}). Inspect local evidence before retry.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
