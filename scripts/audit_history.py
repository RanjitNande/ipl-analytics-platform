"""Reconcile the complete local history offline and publish a private quality report."""

import sqlite3
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ingestion.audit import run
from ingestion.download import Downloader
from ingestion.sources import AcquisitionError


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("Usage: python -I scripts/audit_history.py")
    try:
        print(run(Downloader()))
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, sqlite3.Error, RecursionError,
            zipfile.BadZipFile) as error:
        sys.exit(f"Stopped. Check local evidence ({type(error).__name__}).")
