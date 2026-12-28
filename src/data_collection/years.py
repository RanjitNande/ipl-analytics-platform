"""Sequential year acquisition. Preserve pilot paths and commit one archive at a time."""

import hashlib
import json
import re
import resource
import shutil
import sqlite3
import subprocess
import time
import zipfile
from collections import Counter
from dataclasses import replace
from pathlib import Path

from . import coverage, history, manifest
from .archives import validate_zip
from .bronze import LEAGUES, match_filename, team_name
from .download import Downloader
from .formats import READABLE, inspect_match
from .inventory import registers, require
from .paths import EVENTS, current_path
from .sources import ROOT, AcquisitionError, Source
from .storage import CHUNK, GIB, available_memory, preflight, private_folder, worker_lock
from .year_index import check_index, checkpoint, inventory, record


def catalogue(job: Downloader) -> list[tuple[Source, int]]:
    pilot = history.sources(job)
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
        return history.match_location(dict(row, format="t20i"))
    if row["format"] == "the_hundred" or row["team_type"] == "international":
        return history.match_location(row)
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
    history._publish(path, raw, digest, bronze, verify)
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


def run(job: Downloader, mode: str, *, through: int | None = None) -> None:
    """Verify all completed years once per invocation. Only execute can contact Cricsheet."""
    plans = catalogue(job)
    require(mode in ("execute", "verify", "rebuild", "report"), "Invalid mode")
    root = job.workspace
    verify = mode in ("verify", "report")
    with worker_lock(root):
        preflight(root, CHUNK)
        snapshot = history._reconcile_locked(job, verify=mode != "rebuild", check_tree=False)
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
