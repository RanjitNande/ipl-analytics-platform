"""Reconcile the complete local history offline and publish a private quality report."""

import argparse
import sqlite3
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.audit import run
from data_collection.download import Downloader
from data_collection.sources import AcquisitionError


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, allow_abbrev=False).parse_args()
    try:
        print(run(Downloader()))
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, sqlite3.Error, RecursionError,
            zipfile.BadZipFile) as error:
        sys.exit(f"Stopped. Check local evidence ({type(error).__name__}).")
