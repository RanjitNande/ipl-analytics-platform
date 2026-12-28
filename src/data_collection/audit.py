"""Offline Phase 3C.2 snapshot verification. Refuse ambiguous or missing evidence."""

import hashlib
import json
import sqlite3
import zipfile
from pathlib import Path

from . import history, manifest, years
from .archives import validate_zip
from .download import Downloader
from .formats import MATCH_ID, MAX_JSON, READABLE
from .inventory import invalid_constant, require, unique_fields
from .paths import current_path, report_path
from .quality import Quality
from .sources import ROOT
from .storage import CHUNK, GIB, available_memory, preflight, private_folder, worker_lock
from .year_index import check_index, checkpoint, inventory


def verify_index(db: sqlite3.Connection, root: Path, archives: set[str]) -> int:
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "SQLite integrity error")
    check_index(db, root, archives)
    count, = db.execute("SELECT count(*) FROM matches").fetchone()
    versions, = db.execute("SELECT count(*) FROM versions").fetchone()
    require(count == versions and count > 0 and not db.execute(
        "SELECT 1 FROM matches WHERE canonical IS NULL LIMIT 1").fetchone(),
        "Review competing or unresolved revisions")
    # Every retained competition member must also have exactly one annual membership.
    require(not db.execute(
        "SELECT match_id FROM members JOIN archives ON archive=id GROUP BY match_id "
        "HAVING sum(source GLOB 'cricsheet-[0-9][0-9][0-9][0-9]') != 1 LIMIT 1").fetchone(),
        "Missing or duplicate annual membership")
    require(db.execute("SELECT count(DISTINCT digest),count(DISTINCT path) FROM versions")
            .fetchone() == (count, count), "Repeated bytes or missing match path")
    return count


def _match(db: sqlite3.Connection, root: Path, aid: str, year: str,
           name: str, raw: bytes, digest: str, audit: Quality) -> None:
    mid = Path(name).stem
    require(MATCH_ID.fullmatch(mid) and name == mid + ".json" and len(raw) <= MAX_JSON
            and hashlib.sha256(raw).hexdigest() == digest, "Invalid annual member")
    stored = db.execute(
        "SELECT v.path,v.revision,v.status,v.details FROM members m "
        "JOIN versions v USING(match_id,digest) JOIN matches c USING(match_id) "
        "WHERE m.archive=? AND m.name=? AND m.match_id=? AND m.digest=? "
        "AND c.canonical=m.digest AND c.status=v.status", (aid, name, mid, digest)).fetchone()
    require(stored, "Canonical membership mismatch")
    path, revision, status, details = stored
    row = json.loads(details, object_pairs_hook=unique_fields)
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                     parse_constant=invalid_constant)
    require(status in READABLE and (row["match_id"], row["revision"], row["status"], row["path"])
            == (mid, revision, status, path) and doc["meta"]["revision"] == revision
            and row["schema"] == doc["meta"]["data_version"]
            and doc["info"]["dates"][0][:4] == year, "Source version mismatch")
    bronze = root / "data/bronze"
    require(Path(path).parts[:3] == ("data", "bronze", "matches")
            and path.endswith("_" + mid + ".json"), "Unexpected Bronze path")
    history._publish(root / path, raw, digest, bronze, verify=True)
    pilots = set()
    if year in ("2001", "2003"):
        pilots.add("pilot")
    for source, in db.execute("SELECT source FROM members JOIN archives ON archive=id "
                              "WHERE match_id=? AND archive!=?", (mid, aid)):
        require(source in ("cricsheet-wpl", "cricsheet-hnd"), "Unexpected overlap")
        pilots.add("pilot")
        if source == "cricsheet-wpl":
            pilots.add("wpl")
    audit.add(doc, row, pilots)


def _annual(job: Downloader, db: sqlite3.Connection, record: dict, listing: dict,
            audit: Quality, registers: dict) -> None:
    root = job.workspace
    archive = root / current_path(record["local_path"])
    aid = record["acquisition_id"]
    require(archive.stat().st_nlink == 1 and archive.stat().st_mode & 0o777 == 0o400
            and record["file_size"] == listing["size"]
            and record["last_modified"] == listing["modified"],
            "Review annual archive")
    hashes = validate_zip(archive, job.limits)
    notices = {k: v for k, v in hashes.items() if not k.endswith(".json")}
    require(set(notices) == {"README.txt", "LICENSE.txt"}, "Unexpected notices")
    with zipfile.ZipFile(archive) as package:
        count = len(hashes) - len(notices)
        require(count == listing["matches"], "Year count mismatch")
        summary = dict(source_id=record["source_id"], sha256=record["sha256"], notices=notices,
                       expanded=sum(m.file_size for m in package.infolist()), members=count)
        if listing["year"] in ("2001", "2003"):
            summary["registers"] = registers
        checkpoint(db, aid, summary, True)
        years.check_member_count(db, aid, count)
        for name, digest in sorted(hashes.items()):
            if name in notices:
                continue
            require(available_memory() >= 2 * GIB + GIB // 2, "Audit memory reserve")
            _match(db, root, aid, listing["year"], name, package.read(name), digest, audit)


def run(job: Downloader) -> Path:
    root = job.workspace
    bronze = root / "data/bronze"
    with worker_lock(root):
        preflight(root, CHUNK)
        snapshot = history._reconcile_locked(job, verify=True, check_tree=False)
        baseline = json.loads(snapshot.read_bytes())
        observations = list(manifest.observations(private_folder(root, "manifests", create=False)))
        objects = private_folder(root, "objects", create=False)
        active = {m["source_id"]: m for m in observations if m["status"] != "failed"}
        require(len(active) == sum(m["status"] != "failed" for m in observations),
                "Review repeated acquisitions")
        sources = history.sources(job) | {s.source_id: s for s, _ in years.catalogue(job)}
        listing = json.loads((ROOT / "configs/years.json").read_bytes())
        annual = {"cricsheet-" + x["year"]: x for x in listing}
        require(set(active) == set(annual) | {"cricsheet-wpl", "cricsheet-hnd"}
                | set(baseline["registers"]), "Unexpected observation set")
        require({p.name for p in objects.iterdir()} == {v["sha256"] for v in active.values()},
                "Unaccounted source objects")
        audit = Quality(bronze)
        with inventory(bronze, True) as db:
            archives = years.index_pilot(db, baseline, True)
            archives.update(active[k]["acquisition_id"] for k in annual)
            count = verify_index(db, root, archives)
            for key, entry in annual.items():
                record = active[key]
                require(manifest.verified_record(record, objects, sources[key]), "Invalid provenance")
                _annual(job, db, record, entry, audit, baseline["registers"])
            memberships, = db.execute("SELECT count(*) FROM members").fetchone()
            repeat_sources = dict(db.execute(
                "SELECT source,count(*) FROM members JOIN archives ON archive=id "
                "WHERE source IN ('cricsheet-hnd','cricsheet-wpl') GROUP BY source"))
            require(sum(repeat_sources.values()) == memberships - count, "Overlap mismatch")
            report = audit.results()
            require(count == report["counts"]["global"]["matches"], "Unbalanced matches")
            report["inventory"] = dict(annual=len(annual), archives=len(archives),
                                       memberships=memberships,
                                       overlaps=memberships - count, repeat_sources=repeat_sources,
                                       canonical=count, versions=count, readable_matches=count,
                                       distinct_delivery_keys=report["counts"]["global"]["deliveries"],
                                       failed_observations=len(observations) - len(active),
                                       inputs={k: v["sha256"] for k, v in active.items()})
        raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        preflight(root, len(raw) + CHUNK)
        digest = hashlib.sha256(raw).hexdigest()
        target = root / report_path("quality", digest)
        history._publish(target, raw, digest, root / "data", False)
        preflight(root, CHUNK)
        return target
