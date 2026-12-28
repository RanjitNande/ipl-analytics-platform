"""Browse the offline Bronze catalogue, materialize missing copies or verify them."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.bronze import catalogue, read_dataset, verify_files
from data_collection.download import Downloader
from data_collection.sources import AcquisitionError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "list", "read", "materialize", "verify"))
    parser.add_argument("path", nargs="?", help="Exact logical path from list, for read only")
    args = parser.parse_args()
    if (args.action == "read") != (args.path is not None):
        parser.error("Only read requires a path")
    try:
        job = Downloader()
        if args.action == "read":
            sys.stdout.buffer.write(read_dataset(job, args.path))
        elif args.action in ("materialize", "verify"):
            count = verify_files(job, materialize=args.action == "materialize")
            print(f"Verified {count} physical Bronze files")
        else:
            entries = catalogue(job, build=args.action == "build")
            if args.action == "build":
                print(f"Verified {len(entries)} Bronze paths")
            else:
                print(*sorted(entries), sep="\n")
        return 0
    except AcquisitionError as error:
        print(f"Bronze stopped. {error}", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        print(f"Bronze stopped. Check local storage ({type(error).__name__}).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
