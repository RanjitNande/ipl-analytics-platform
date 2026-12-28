"""Plan, apply, verify or reverse the offline folder migration."""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.migrate import run
from data_collection.sources import AcquisitionError

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("plan", "apply", "verify", "undo"))
    try:
        print(run(parser.parse_args().action))
    except AcquisitionError as error:
        sys.exit(f"Move stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, sqlite3.Error, RecursionError) as error:
        sys.exit(f"Move stopped. Check local evidence ({type(error).__name__}).")
