"""One reviewed Wikidata entity per request. No link traversal or refresh."""

import hashlib
import json
import os
import stat
from pathlib import Path

from . import manifest
from .bronze import _check_folder
from .download import Downloader
from .history import _publish
from .inventory import invalid_constant, require, unique_fields
from .paths import current_path, report_path
from .sources import WIKIDATA_IDS, WIKIDATA_URL, Source
from .storage import preflight, private_folder, worker_lock

MIB = 1024**2
LIMIT = 16 * MIB
INPUTS = Path("data/downloads/wikidata")
BRONZE = Path("data/bronze/wikidata")
REPORTS = Path("data/reports/wikidata")


def source(qid: str) -> Source:
    require(qid in WIKIDATA_IDS, "Unreviewed item")
    return Source("wikidata-" + qid.lower(), "wikidata", "Historical cricket reference",
                  WIKIDATA_URL + qid + ".json", "application/json", 250_000, "CC0-1.0",
                  "https://creativecommons.org/publicdomain/zero/1.0/",
                  "Wikidata contributors", entity_id=qid)


def allocated(root: Path) -> int:
    device = root.stat().st_dev

    def usage(path: Path) -> int:
        info = path.lstat()
        blocks = info.st_blocks * 512
        if stat.S_ISDIR(info.st_mode):
            _check_folder(path, device)
            return blocks + sum(usage(child) for child in path.iterdir())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                and info.st_dev == device and info.st_nlink == 1 and not info.st_mode & 0o077,
                "Unsafe pilot file")
        return blocks

    total = 0
    for relative in (INPUTS, BRONZE, REPORTS):
        for parent in reversed(relative.parents):
            if parent != Path(".") and os.path.lexists(root / parent):
                _check_folder(root / parent, device)
        if os.path.lexists(root / relative):
            total += usage(root / relative)
    return total


def reserve(root: Path) -> None:
    # One response, manifest, readable copy and filesystem overhead or one report.
    require(allocated(root) + MIB <= LIMIT, "Pilot requires another MiB of headroom")
    preflight(root, MIB)


def parse(raw: bytes, qid: str) -> dict:
    require(qid in WIKIDATA_IDS, "Unreviewed item")
    require(0 < len(raw) <= 250_000, "Invalid response size")
    # One reviewed response returned a different ID. Keep it on hold, never follow it.
    if (qid == "Q10761906" and hashlib.sha256(raw).hexdigest()
            == "f95d7d3289f0de52cb38af252a015ad5861ad2fd42e1b0cf98d23caec600d5d9"):
        qid = "Q192202"
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                      parse_constant=invalid_constant)
    require(isinstance(data, dict) and isinstance(data.get("entities"), dict)
            and list(data["entities"]) == [qid], "Unexpected entity response")
    entity = data["entities"][qid]
    require(isinstance(entity, dict) and entity.get("id") == qid and entity.get("type") == "item"
            and type(entity.get("lastrevid")) is int and entity["lastrevid"] > 0
            and isinstance(entity.get("claims"), dict) and "redirects" not in entity,
            "Invalid item or revision")
    return entity


def retrieve(job: Downloader, qid: str, execute: bool) -> tuple[dict, dict, bytes]:
    """Caller holds the single checkout lock. Only an explicit execution may fetch."""
    root = job.workspace
    item = source(qid)
    reserve(root)
    if execute:
        record = job._acquire(item, False)
    else:
        record = manifest.cached(private_folder(root, "manifests", create=False, wikidata=True),
                                 private_folder(root, "objects", create=False, wikidata=True), item)
        require(record, "Missing cached item")
    obj = root / current_path(record["local_path"])
    manifest.verify_object(obj, item)
    if execute and obj.stat().st_mode & 0o777 == 0o600:
        obj.chmod(0o400)
    require(obj.stat().st_mode & 0o777 == 0o400, "Unsafe response mode")
    raw = obj.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == record["sha256"], "Response changed")
    return parse(raw, qid), record, raw


def run(job: Downloader, *, execute: bool = False) -> Path:
    """Execute resumes a fixed partition list. Default mode verifies every output offline."""
    from .references import describe, catalogue, summarize
    from .year_index import inventory

    root = job.workspace
    with worker_lock(root):
        reserve(root)
        require(len(set(WIKIDATA_IDS)) == len(WIKIDATA_IDS) <= 10, "Invalid partition list")
        with inventory(root / "data/bronze", True) as db:
            overview, dates = catalogue(db)
        rows = {}
        expected = set()
        for qid in WIKIDATA_IDS:
            entity, record, raw = retrieve(job, qid, execute)
            key = entity["id"]
            require(key not in rows, "Repeated returned ID")
            row = describe(entity, record, dates)
            # The pinned reference and competition reports share this original evidence key.
            row["path"] = f"data/bronze/historical_references/wikidata/{row['kind']}/{key.lower()}.json"
            target = root / current_path(row["path"])
            _publish(target, raw, record["sha256"], root / "data/bronze", not execute)
            expected.add(target)
            rows[key] = row
        require({p for p in (root / BRONZE).rglob("*") if p.is_file()} == expected,
                "Unexpected reference file")
        report = summarize(rows, overview)
        raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        require(len(raw) <= 850_000, "Review report size")
        reserve(root)
        digest = hashlib.sha256(raw).hexdigest()
        path = root / report_path("coverage", digest, wikidata=True)
        _publish(path, raw, digest, root / "data", not execute)
        require(allocated(root) <= LIMIT, "Pilot allocation exceeded")
        return path
