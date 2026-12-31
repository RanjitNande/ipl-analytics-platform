"""Collect historical matches and reconcile annual archives."""

import hashlib
import json
import os
import re
import resource
import shutil
import sqlite3
import subprocess
import time
import zipfile
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

from bronze.schema import READABLE, inspect_match, select
from bronze.validation import check_index, checkpoint, inventory, record
from common.security import AcquisitionError, _check_folder, require
from common.storage import (
    CHUNK, EVENTS, GIB, _publish, available_memory, current_path, preflight, private_folder,
    short_key, worker_lock,
)
from data_collection import coverage, manifest
from data_collection.catalogue import (
    LEAGUES, PILOT, _catalogue, _missing_copies, match_filename, team_name,
)
from data_collection.download import Downloader, ZipLimits, validate_zip
from data_collection.manifest import ROOT, Source
from data_collection.validation import registers


# Exact reviewed routes and compressed byte ceilings from the official HEAD responses.
ARCHIVES = {
    "cricsheet-2001": ("2001_json.zip", "Calendar year 2001", 20715),
    "cricsheet-2003": ("2003_json.zip", "Calendar year 2003", 1197537),
    "cricsheet-hnd": ("hnd_json.zip", "The Hundred", 1474297),
}


def sources(job: Downloader) -> dict[str, Source]:
    ceiling = ZipLimits()
    require(all(value <= getattr(ceiling, name) for name, value in vars(job.limits).items()),
            "Archive limits exceed approved policy")
    base = job.sources["cricsheet-all"]
    require(base.provider == "cricsheet" and base.content_type == "application/zip"
            and base.license_id == "ODC-By-1.0"
            and base.license_url == "https://opendatacommons.org/licenses/by/1-0/"
            and not base.redirects and base.expected_sha256 is None, "Review history catalogue")
    return {key: replace(base, source_id=key, dataset_name=name, max_bytes=size,
                         competition_id="the_hundred" if key == "cricsheet-hnd" else None,
                         source_url="https://cricsheet.org/downloads/" + filename)
            for key, (filename, name, size) in ARCHIVES.items()}


def match_location(row: dict) -> Path:
    gender = {"male": "men", "female": "women"}[row["gender"]]
    if row["format"] == "the_hundred":
        category = Path("leagues/the_hundred")
    elif row["team_type"] == "international":
        category = Path("international") / row["format"]
    else:
        category = Path("domestic") / (team_name(row["event"]) if row["event"] else row["format"])
    return category / gender / row["dates"][0][:4] / match_filename(row, {})


def _check_membership(bronze: Path, matches: dict) -> None:
    """Do not silently mix stale or untracked files into an accepted history tree."""
    roots = [bronze / "matches" / key for key in ("international", "domestic", "leagues/the_hundred")]
    expected = {row["path"] for versions in matches.values() for row in versions.values()
                if row["path"]}
    device = bronze.stat().st_dev
    while roots:
        folder = roots.pop()
        if not os.path.lexists(folder):
            continue
        _check_folder(folder, device)
        for item in folder.iterdir():
            require(not item.is_symlink(), "Linked history entry")
            if item.is_dir():
                roots.append(item)
            else:
                require(str(item.relative_to(bronze.parents[1])) in expected, "Unlisted history file")


def _ingest(job: Downloader, record: manifest.Record, masters: dict[str, set[str]],
            pilot: dict[str, Path], matches: dict, verify: bool) -> dict:
    root = job.workspace
    bronze = root / "data/bronze"
    archive = root / current_path(record["local_path"])
    hashes = validate_zip(archive, job.limits)
    if record["source_id"] != "cricsheet-wpl":
        require(archive.stat().st_nlink == 1, "Unexpected archive alias")
        if not verify and archive.stat().st_mode & 0o777 != 0o400:
            archive.chmod(0o400)
    require(archive.stat().st_mode & 0o777 == 0o400, "Expected read-only archive")
    notices = {}
    with zipfile.ZipFile(archive) as package:
        expanded = sum(item.file_size for item in package.infolist())
        preflight(root, CHUNK if verify else expanded + len(hashes) * CHUNK)
        for name, digest in sorted(hashes.items()):
            if not name.lower().endswith(".json"):
                notices[name] = digest
                continue
            require(available_memory() >= 2 * GIB + GIB // 2, "History memory reserve")
            match_id = Path(name).stem
            versions = matches[match_id]
            if digest not in versions:
                raw = package.read(name)
                require(hashlib.sha256(raw).hexdigest() == digest, "Member changed")
                row = inspect_match(raw, match_id, masters)
                row.update(members=[], path=None)
                versions[digest] = row
                if row["status"] in READABLE:
                    try:
                        if record["source_id"] == "cricsheet-wpl":
                            target = pilot[match_id]
                        else:
                            location = match_location(row)
                            if versions.keys() - {digest}:
                                version = f"r{row['revision']}_{digest}"
                                location = location.parent / version / location.name
                            target = bronze / "matches" / location
                    except AcquisitionError:
                        row.update(status="quarantined", reason="Unsafe or ambiguous display name")
                    else:
                        _publish(target, raw, digest, bronze, verify)
                        row["path"] = str(target.relative_to(root))
            versions[digest]["members"].append([record["acquisition_id"], name])
    return dict(source_id=record["source_id"], sha256=record["sha256"], expanded=expanded,
                notices=notices, members=len(hashes) - len(notices))


def reconcile(job: Downloader, *, verify: bool = False) -> Path:
    """Rebuild deterministically from approved local observations, including prior versions."""
    with worker_lock(job.workspace):
        return _reconcile_locked(job, verify=verify, check_tree=True)


def _reconcile_locked(job: Downloader, *, verify: bool, check_tree: bool) -> Path:
    """The year runner checks the entire shared tree against its larger index."""
    root = job.workspace
    approved = sources(job)
    entries = _catalogue(job, False)
    require(not _missing_copies(root, entries), "Restore physical WPL pilot first")
    pilot = {Path(row["original"]).stem: root / key for key, row in entries.items()
             if row["source_id"] == "cricsheet-wpl"}
    objects = private_folder(root, "objects", create=False)
    folder = private_folder(root, "manifests", create=False)
    records = {}
    for key in PILOT:
        record = manifest.cached(folder, objects, job.sources[key])
        require(record, "Missing pilot observation")
        records[key] = record
    masters, _ = registers({key.removeprefix("cricsheet-"): root / current_path(record["local_path"])
                            for key, record in records.items()})
    history = []
    for record in manifest.observations(folder):
        key = record["source_id"]
        if key in approved and record["status"] != "failed":
            require(manifest.verified_record(record, objects, approved[key]),
                    "History observation changed")
            history.append(record)
    require({r["source_id"] for r in history} == approved.keys(), "Incomplete history inputs")
    history.sort(key=lambda r: (r["completed_at_utc"], r["acquisition_id"]))
    archives = {}
    matches = defaultdict(dict)
    for record in [records["cricsheet-wpl"], *history]:
        archives[record["acquisition_id"]] = _ingest(job, record, masters, pilot, matches, verify)
    bronze = root / "data/bronze"
    if check_tree:
        _check_membership(bronze, matches)
    inputs = {key: r["acquisition_id"] for key, r in records.items() if key != "cricsheet-wpl"}
    summary = {key: dict(select(versions), versions=versions) for key, versions in matches.items()}
    report = dict(provider="cricsheet", version=2, registers=inputs, archives=archives,
                  matches=summary)
    raw = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
    preflight(root, len(raw) + CHUNK)
    identity = json.dumps(sorted([*archives, *inputs.values()])).encode()
    key = hashlib.sha256(identity).hexdigest()
    output = bronze / "manifests" / f"history_v2_{short_key(key)}.json"
    _publish(output, raw, hashlib.sha256(raw).hexdigest(), bronze, verify)
    print(f"History {output.relative_to(root)}")
    print(dict(Counter(item["status"] for item in summary.values())))
    return output


def run(job: Downloader, *, execute: bool = False, verify: bool = False) -> Path | None:
    require(not (execute and verify), "Choose a single history mode")
    approved = sources(job)
    for key, source in approved.items():
        print(key, source.source_url, source.max_bytes, flush=True)
    if execute:
        # Budget worst-case publication at the existing per-member ratio ceiling.
        with worker_lock(job.workspace):
            size = sum(s.max_bytes for s in approved.values())
            preflight(job.workspace, size * (1 + job.limits.ratio) + 64 * 1024**2)
            require(not _missing_copies(job.workspace, _catalogue(job, False)),
                    "Restore physical WPL pilot first")
        job.sources.update(approved)
        for key in approved:
            job.acquire(key)
    if execute or verify:
        return reconcile(job, verify=verify)
    return None


def catalogue(job: Downloader) -> list[tuple[Source, int]]:
    pilot = sources(job)
    base = job.sources["cricsheet-all"]
    plans = []
    rows = json.loads((ROOT / "configs/years.json").read_bytes())
    years = [item["year"] for item in rows]
    require(years == sorted(set(years)) and {"2001", "2003"} <= set(years),
            "Invalid year order or missing pilot years")
    for item in rows:
        year, size, count = item["year"], item["size"], item["matches"]
        require(re.fullmatch(r"20[0-9]{2}", year) and item["url"] ==
                f"https://cricsheet.org/downloads/{year}_json.zip"
                and type(size) is int and 0 < size <= base.max_bytes
                and type(count) is int and 0 < count <= job.limits.members,
                "Invalid calendar archive")
        source = replace(base, source_id="cricsheet-" + year, dataset_name="Calendar year " + year,
                         source_url=item["url"], competition_id=None, max_bytes=size)
        if source.source_id in pilot:
            require(source == pilot[source.source_id], "Recheck pilot definition")
        else:
            plans.append((source, count))
    require(plans, "Missing year plan")
    return plans


def location(row: dict) -> Path:
    if row["team_type"] == "international" and row["format"] == "t20":
        return match_location(dict(row, format="t20i"))
    if row["format"] == "the_hundred" or row["team_type"] == "international":
        return match_location(row)
    gender = {"male": "men", "female": "women"}[row["gender"]]
    event = row["event"]
    if event in LEAGUES:
        folder = Path("leagues", LEAGUES[event])
    else:
        group = {"multi_day": "first_class", "one_day": "one_day", "t20": "t20"}
        folder = Path("domestic", group.get(row["format"], "unclassified"))
        label = team_name(event) if event else "unclassified"
        folder /= EVENTS.get(label, label)
    return folder / gender / row["dates"][0][:4] / match_filename(row, {})


def index_pilot(db: sqlite3.Connection, baseline: dict, verify: bool) -> set[str]:
    with db:
        states = {archive_id: checkpoint(db, archive_id, dict(summary, registers=baseline["registers"]), verify)
                  for archive_id, summary in baseline["archives"].items()}
        for match in baseline["matches"].values():
            for digest, version in match["versions"].items():
                row = version.copy()
                for archive_id, name in row.pop("members"):
                    record(db, archive_id, name, digest, row, states[archive_id])
        for archive_id, summary in baseline["archives"].items():
            check_member_count(db, archive_id, summary["members"])
    return set(states)


def check_member_count(db: sqlite3.Connection, archive_id: str, count: int) -> None:
    require(db.execute("SELECT count(*) FROM members WHERE archive=?", (archive_id,)).fetchone()[0]
            == count, "Inventory membership mismatch")


def read_match(db: sqlite3.Connection, root: Path, raw: bytes, digest: str, mid: str,
               masters: dict, baseline: dict, verify: bool) -> dict:
    require(hashlib.sha256(raw).hexdigest() == digest, "Member digest changed")
    pilot = baseline.get(mid, {}).get("versions", {}).get(digest)
    if pilot is not None:
        row = pilot.copy()
        row.pop("members")
        return row  # Already checked against the pilot ZIP and readable copy under this lock.
    row = inspect_match(raw, mid, masters)
    row["path"] = None
    if row["status"] not in READABLE:
        return row
    try:
        target = location(row)
    except AcquisitionError:
        row.update(status="quarantined", reason="Unsafe or ambiguous display name")
        return row
    first = db.execute("SELECT digest FROM versions WHERE match_id=? ORDER BY rowid LIMIT 1",
                       (mid,)).fetchone()
    if first and first != (digest,):
        target = Path("versions", f"r{row['revision']}_{digest}") / target
    bronze = root / "data/bronze"
    path = bronze / "matches" / target
    start = time.monotonic()
    _publish(path, raw, digest, bronze, verify)
    row["_publication"] = time.monotonic() - start
    row["path"] = str(path.relative_to(root))
    return row


def process_year(db: sqlite3.Connection, job: Downloader, record_info: manifest.Record, expected: int,
                 masters: dict, baseline: dict, verify: bool) -> dict:
    root = job.workspace
    archive = root / current_path(record_info["local_path"])
    require(archive.stat().st_nlink == 1, "Unexpected year object alias")
    if not verify and archive.stat().st_mode & 0o777 != 0o400:
        archive.chmod(0o400)
    require(archive.stat().st_mode & 0o777 == 0o400, "Unsafe archive permissions")
    start = time.monotonic()
    hashes = validate_zip(archive, job.limits)
    notices = {k: v for k, v in hashes.items() if not k.lower().endswith(".json")}
    count = len(hashes) - len(notices)
    require(count == expected, "Year count differs from reviewed catalogue")
    archive_id = record_info["acquisition_id"]
    statuses = Counter()
    publication = validation = 0.0
    with zipfile.ZipFile(archive) as package, db:
        expanded = sum(item.file_size for item in package.infolist())
        preflight(root, CHUNK if verify else expanded + count * CHUNK + 64 * 1024**2)
        summary = dict(source_id=record_info["source_id"], sha256=record_info["sha256"], expanded=expanded,
                       notices=notices, members=count)
        validation += time.monotonic() - start
        new = checkpoint(db, archive_id, summary, verify)
        for name, digest in sorted(hashes.items()):
            if name in notices:
                continue
            require(available_memory() >= 2 * GIB + GIB // 2, "Year memory reserve")
            before = time.monotonic()
            row = read_match(db, root, package.read(name), digest, Path(name).stem,
                             masters, baseline, verify)
            elapsed = row.pop("_publication", 0.0)
            publication += elapsed
            validation += time.monotonic() - before - elapsed
            record(db, archive_id, name, digest, row, new)
            statuses[row["status"]] += 1
        check_member_count(db, archive_id, count)
        preflight(root, CHUNK)
    return dict(source=record_info["source_id"], compressed=record_info["file_size"], expanded=expanded,
                statuses=dict(statuses), validation=round(validation, 3),
                publication=round(publication, 3), index=round(time.monotonic() - start
                                                              - validation - publication, 3))


def run_years(job: Downloader, mode: str, *, through: int | None = None) -> None:
    """Verify all completed years once per invocation. Only execute can contact Cricsheet."""
    plans = catalogue(job)
    require(mode in ("execute", "verify", "rebuild", "report"), "Invalid mode")
    root = job.workspace
    verify = mode in ("verify", "report")
    with worker_lock(root):
        preflight(root, CHUNK)
        snapshot = _reconcile_locked(job, verify=mode != "rebuild", check_tree=False)
        baseline = json.loads(snapshot.read_bytes())
        folder = private_folder(root, "manifests", create=False)
        objects = private_folder(root, "objects", create=False)
        saved = sorted(manifest.observations(folder),
                       key=lambda x: (x["completed_at_utc"], x["acquisition_id"]))
        active = [m for m in saved if m["status"] != "failed"]
        register_files = {
            item["source_id"].removeprefix("cricsheet-"): root / current_path(item["local_path"])
            for item in active if item["acquisition_id"] in baseline["registers"].values()
        }
        masters, _ = registers(register_files)
        with inventory(root / "data/bronze", verify) as db:
            seen = index_pilot(db, baseline, verify)
            for source, expected in plans:
                records = [m for m in active if m["source_id"] == source.source_id]
                year = int(source.source_id.split("-")[-1])
                if through and year > through and not records:
                    continue
                start, cpu = time.monotonic(), time.process_time()
                preflight(root, CHUNK if verify else source.max_bytes * (job.limits.ratio + 1)
                          + 64 * 1024**2)
                download = 0.0
                if not records:
                    require(mode == "execute", "Missing approved observation " + source.source_id)
                    before = time.monotonic()
                    records = [job._acquire(source, False)]  # already holding worker_lock
                    download = time.monotonic() - before
                for record_info in records:
                    require(manifest.verified_record(record_info, objects, source), "Invalid year provenance")
                    stats = process_year(db, job, record_info, expected, masters, baseline["matches"], verify)
                    seen.add(record_info["acquisition_id"])
                    seconds = time.monotonic() - start
                    stats.update(download=round(download, 3), seconds=round(seconds, 3),
                                 cpu=round(100 * (time.process_time() - cpu) / seconds, 1),
                                 rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                 free=shutil.disk_usage(root).free, available=available_memory(),
                                 data_bytes=int(subprocess.check_output(
                                     ["du", "-sB1", "--", root / "data"]).split()[0]))
                    print(json.dumps(stats), flush=True)
            check_index(db, root, seen)
            if mode == "report":
                print("Report", coverage.publish(db, root, masters).relative_to(root))
            print("Verified", db.execute("SELECT count(*) FROM matches").fetchone()[0],
                  "matches in data/bronze/manifests/global.sqlite")
