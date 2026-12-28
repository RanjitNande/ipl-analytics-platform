"""Plan or acquire only the five approved Phase 3B sources."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.download import Downloader
from data_collection.pilot import PILOT, collect, reconcile
from data_collection.sources import AcquisitionError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--source", required=True, action="append", choices=["pilot", *PILOT],
                        help="Select pilot for all five sources or repeat individual IDs")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Plan only (default)")
    mode.add_argument("--execute", action="store_true", help="Acquire selected sources")
    parser.add_argument("--refresh", action="store_true", help="Request new observations")
    args = parser.parse_args()
    if args.refresh and not args.execute:
        parser.error("--refresh requires --execute")
    selection = list(PILOT) if "pilot" in args.source else args.source
    try:
        if not args.execute:
            print("Dry run. No downloads or writes.")
        elif not args.refresh:
            print("Prefer verified local observations. Upstream freshness is not checked on reuse.")
        job = Downloader()
        records = collect(job, selection, execute=args.execute, refresh=args.refresh)
        if records.keys() == PILOT.keys():
            reconcile(job, records)
        elif records:
            print("Partial selection. Run --source pilot --execute for full validation.")
        return 0
    except AcquisitionError as error:
        print(f"Pilot stopped. {error}", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Pilot stopped. Check storage and catalogue ({type(error).__name__}).",
              file=sys.stderr)
    except KeyboardInterrupt:
        print("Interrupted. Rerun without --refresh to verify completed inputs.", file=sys.stderr)
        return 130
    return 1


if __name__ == "__main__":
    sys.exit(main())
