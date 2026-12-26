"""Plan the three approved historical archives. Other modes require explicit selection."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ingestion.download import Downloader
from ingestion.history import reconcile, run
from ingestion.sources import AcquisitionError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true", help="Acquire missing inputs and publish")
    mode.add_argument("--verify", action="store_true", help="Check local history without writes")
    mode.add_argument("--rebuild", action="store_true", help="Recover missing files offline")
    args = parser.parse_args()
    try:
        if args.rebuild:
            reconcile(Downloader())
        else:
            run(Downloader(), execute=args.execute, verify=args.verify)
    except AcquisitionError as error:
        print(f"History stopped. {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        print(f"History stopped. Check local inputs ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
