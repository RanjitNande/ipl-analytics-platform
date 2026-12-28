"""Print a local plan. No download mode or acquisition side effects."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection.sources import load_sources


def main() -> None:
    sources = load_sources()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", choices=sources,
                        help="Repeat to select multiple sources")
    args = parser.parse_args()
    for key in dict.fromkeys(args.source or sources):
        source = asdict(sources[key])
        fields = {k: v for k, v in source.items() if v is not None}
        print(json.dumps({"mode": "dry-run", **fields}))


if __name__ == "__main__":
    main()
