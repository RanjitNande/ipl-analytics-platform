"""Compare the current private releases offline after running their individual verifiers."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.collection_audit import run
from data_collection.sources import ROOT, AcquisitionError

if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, allow_abbrev=False).parse_args()
    try:
        print(json.dumps(run(ROOT), sort_keys=True))
    except AcquisitionError as error:
        sys.exit(f"Stopped. {error}")
    except (OSError, ValueError, TypeError, LookupError, RecursionError) as error:
        sys.exit(f"Stopped. Check local evidence ({type(error).__name__}).")
