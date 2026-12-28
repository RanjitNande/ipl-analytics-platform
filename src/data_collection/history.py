"""Bounded Phase 3C.1 retrieval, revision selection and offline Bronze reconstruction."""

import hashlib
import json
import os
import tempfile
import zipfile
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

from . import manifest
from .archives import ZipLimits, validate_zip
from .bronze import _catalogue, _check_folder, _missing_copies, match_filename, team_name
from .download import Downloader
from .formats import READABLE, inspect_match
from .inventory import registers, require
from .paths import current_path, short_key
from .pilot import PILOT
from .sources import AcquisitionError, Source
from .storage import CHUNK, GIB, available_memory, check_disk, preflight, private_folder, worker_lock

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


def select(versions: dict[str, dict]) -> dict:
    """One provider match, keyed by distinct content digests. Order is irrelevant."""
    revisions = [item["revision"] for item in versions.values()]
    if len(versions) > 1 and (None in revisions or len(set(revisions)) != len(revisions)):
        return dict(status="conflicting_revision", canonical=None)
    digest = max(versions, key=lambda key: versions[key]["revision"] or 0)
    status = versions[digest]["status"]
    return dict(status=status, canonical=digest if status in READABLE else None)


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


def _publish(path: Path, raw: bytes, digest: str, bronze: Path, verify: bool) -> None:
    """Atomic create only. Never trust stored catalogue paths or replace another file."""
    folder = bronze
    for part in path.parent.relative_to(bronze).parts:
        require(part not in ("", ".", ".."), "Unsafe history path")
        folder /= part
        if not verify and not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        _check_folder(folder, bronze.stat().st_dev)
    if not os.path.lexists(path):
        require(not verify, "Missing history file")
        check_disk(bronze, len(raw) + CHUNK)
        with tempfile.NamedTemporaryFile(dir=bronze, suffix=".part") as stage:
            stage.write(raw)
            stage.flush()
            os.fchmod(stage.fileno(), 0o400)
            os.fsync(stage.fileno())
            stage.seek(0)
            require(hashlib.file_digest(stage.file, "sha256").hexdigest() == digest,
                    "History staging checksum mismatch")
            os.link(stage.name, path)
    require(not path.is_symlink() and path.is_file(), "Unsafe history file")
    info = path.stat()
    require(info.st_nlink == 1 and info.st_uid == os.getuid() and info.st_mode & 0o777 == 0o400
            and info.st_size == len(raw) and info.st_dev == bronze.stat().st_dev,
            "Unexpected history file")
    with path.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                "History checksum mismatch")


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
