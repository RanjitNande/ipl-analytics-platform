"""Acquire the reviewed Cricsheet year archives sequentially or verify locally."""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.download import Downloader
from data_collection.sources import AcquisitionError
from data_collection.years import catalogue, run


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    for name in ("execute", "verify", "rebuild", "report"):
        mode.add_argument("--" + name, action="store_const", const=name, dest="mode")
    parser.add_argument("--through", type=int, help="Last year for a partial run")
    args = parser.parse_args()
    try:
        job = Downloader()
        plans = catalogue(job)
        if args.through is not None and args.through not in {
                int(s.source_id.split("-")[-1]) for s, _ in plans}:
            parser.error("Choose a reviewed remaining year")
        if args.mode is None:
            for source, count in plans:
                print(source.source_url, count, source.max_bytes)
        else:
            run(job, args.mode, through=args.through)
    except AcquisitionError as error:
        print(f"Stopped. {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, RecursionError) as error:
        print(f"Stopped. Check local evidence ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
