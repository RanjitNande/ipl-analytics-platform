"""Collect the pilot and verify readable Bronze files."""

import hashlib
import json
import os
import re
import stat
import tempfile
import time
import unicodedata
import zipfile
from collections.abc import Iterable
from pathlib import Path

from bronze.schema import MATCH_ID
from common.security import AcquisitionError, _check_folder, require
from common.storage import (
    CHUNK, check_disk, current_path, preflight, private_folder, worker_lock, wpl_folder,
)
from data_collection import manifest
from data_collection.download import Downloader, ZipLimits, extract_zip, validate_zip
from data_collection.manifest import Record
from data_collection.validation import inventory, registers


PILOT = {
    "cricsheet-wpl": "downloads/wpl_json.zip",
    "cricsheet-people": "register/people.csv",
    "cricsheet-names": "register/names.csv",
    "cricsheet-venues": "register/venues.csv",
    "cricsheet-venue-names": "register/venue_names.csv",
}


def _check_sources(job: Downloader, keys: Iterable[str]) -> None:
    # Check the entire selection before the first request, including catalogue drift.
    for key in keys:
        source = job.sources.get(key)
        if (key not in PILOT or not source or source.source_id != key or source.redirects
                or source.source_url != "https://cricsheet.org/" + PILOT[key]
                or source.provider != "cricsheet" or source.license_id != "ODC-By-1.0"
                or source.license_url != "https://opendatacommons.org/licenses/by/1-0/"):
            raise AcquisitionError("Source outside approved pilot or catalogue changed")


def collect(job: Downloader, selection: Iterable[str], *, execute: bool = False,
            refresh: bool = False) -> dict[str, Record]:
    keys = list(dict.fromkeys(selection))
    if not keys or (refresh and not execute):
        raise AcquisitionError("Select sources and use --execute for refresh")
    _check_sources(job, keys)
    records = {}
    for i, key in enumerate(keys, 1):
        print(f"[{i}/{len(keys)}] {key} {job.sources[key].source_url}", flush=True)
        if execute:
            record = job.acquire(key, refresh=refresh)
            print(f"Verified {record['file_size']} bytes, observation {record['acquisition_id']}",
                  flush=True)
            records[key] = record
    return records


def _verify_members(directory: Path, archive: Path, limits: ZipLimits) -> tuple[dict, dict[str, Path]]:
    require(directory.is_dir() and not directory.is_symlink(), "Unsafe extraction tree")
    expected = validate_zip(archive, limits)
    actual = {}
    for path in directory.rglob("*"):
        require(not path.is_symlink(), "Linked extracted member")
        if not path.is_dir():
            actual[path.relative_to(directory).as_posix()] = path
    require(actual.keys() == expected.keys(), "Incomplete or unexpected extracted files")
    members = {}
    with zipfile.ZipFile(archive) as package:
        for name, digest in expected.items():
            info = package.getinfo(name)
            path = actual[name]
            require(path.is_file() and path.stat().st_size == info.file_size,
                    "Extracted size mismatch")
            with path.open("rb") as raw:
                require(hashlib.file_digest(raw, "sha256").hexdigest() == digest,
                        "Extracted hash mismatch")
            members[name] = dict(sha256=digest, size=info.file_size,
                                 compressed=info.compress_size, method=info.compress_type,
                                 version=info.extract_version)
    return members, {k: p for k, p in actual.items() if k.lower().endswith(".json")}


def snapshot_key(report: dict) -> str:
    return hashlib.sha256(json.dumps(report["observations"], sort_keys=True).encode()).hexdigest()


def _snapshot(parent: Path, inputs: dict[str, Path], report: dict, *, publish: bool) -> Path:
    # Group by observation IDs, allowing identical refreshed bytes to share inodes.
    target = parent / wpl_folder(snapshot_key(report))
    payload = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    if os.path.lexists(target):
        require(not target.is_symlink() and target.is_dir(), "Unsafe pilot snapshot")
        saved = target / "inventory.json"
        require(not saved.is_symlink() and saved.is_file() and saved.stat().st_size == len(payload)
                and saved.read_bytes() == payload, "Snapshot reconciliation failed")
        for name, path in inputs.items():
            link = target / path_name(name)
            require(not link.is_symlink() and link.samefile(path), "Snapshot object mismatch")
    else:
        require(publish, "Missing reconciled pilot snapshot")
        check_disk(parent, len(payload) + 65536)
        with tempfile.TemporaryDirectory(dir=parent, prefix=".pilot-") as tmp:
            stage = Path(tmp) / "snapshot"
            stage.mkdir(mode=0o700)
            for name, path in inputs.items():
                os.link(path, stage / path_name(name))
            saved = stage / "inventory.json"
            with saved.open("xb") as output:
                output.write(payload)
                output.flush()
                os.fsync(output.fileno())
            saved.chmod(0o400)
            stage.rename(target)
    return target / "inventory.json"


def path_name(key: str) -> str:
    return Path(PILOT["cricsheet-" + key]).name


def _cached_inputs(job: Downloader) -> tuple[dict[str, Record], dict[str, Path]]:
    """Reconcile IDs and content under the workspace lock before using any path."""
    root = job.workspace
    preflight(root, 65536)
    _check_sources(job, PILOT)
    objects = private_folder(root, "objects", create=False)
    manifests = private_folder(root, "manifests", create=False)
    records = {}
    inputs = {}
    for key in PILOT:
        verified = manifest.cached(manifests, objects, job.sources[key])
        if not verified or not verified["local_path"]:
            raise AcquisitionError("Observation changed or missing")
        records[key] = verified
        inputs[key.removeprefix("cricsheet-")] = root / current_path(verified["local_path"])
    return records, inputs


def inspect_snapshot(job: Downloader, *, publish: dict[str, Record] | None = None) -> tuple[Path, dict]:
    """Under worker_lock, reproduce the complete pilot. Default to verification only."""
    root = job.workspace
    records, inputs = _cached_inputs(job)
    writing = publish is not None
    require(not writing or records == publish, "Observation changed or missing")
    archive = inputs["wpl"]
    directory = private_folder(root, "extracted", create=False) / wpl_folder(archive.name)
    members, files = _verify_members(directory, archive, job.limits)
    masters, csvs = registers(inputs)
    result = inventory(files, masters)
    observations = {key: r["acquisition_id"] for key, r in records.items()}
    report = dict(observations=observations, inputs=records, members=members,
                  registers=csvs, coverage=result)
    if writing:
        preflight(root, len(json.dumps(report, indent=2).encode()) + 65536)
    for path in [*inputs.values(), *(directory / member for member in members)]:
        if writing:
            path.chmod(0o400)
        else:
            require(path.stat().st_mode & 0o777 == 0o400, "Expected read-only pilot data")
    parent = private_folder(root, "pilot", create=writing)
    return _snapshot(parent, inputs, report, publish=writing), report


def reconcile(job: Downloader, records: dict[str, Record]) -> Path:
    """Bind five verified observations to an immutable inventory. No network calls."""
    root = job.workspace
    require(records.keys() == PILOT.keys(), "Incomplete pilot selection")
    with worker_lock(root):
        cached, inputs = _cached_inputs(job)
        require(cached == records, "Observation changed or missing")
        archive = inputs["wpl"]
        name = wpl_folder(archive.name)
        directory = private_folder(root, "extracted") / name
    # The extraction API owns its lock. Check the observations again after the gap.
    if not os.path.lexists(directory):
        started = time.monotonic()
        extract_zip(archive, name, workspace=root, limits=job.limits)
        print(f"Extraction completed in {time.monotonic() - started:.4f} s", flush=True)
    with worker_lock(root):
        output, report = inspect_snapshot(job, publish=records)
        result = report["coverage"]
        print(f"Inventory {output.relative_to(root)}")
        print(f"Valid {result['valid']}/{result['json_files']}, "
              f"deliveries {result['metrics']['deliveries']}")
        require(result["valid"] and not result["rejected"], "Inspect rejected members")
        return output


REGISTERS = {
    "people": "players/players.csv",
    "names": "players/player_names.csv",
    "venues": "stadiums/stadiums.csv",
    "venue-names": "stadiums/stadium_names.csv",
}
# Reviewed WPL display aliases only. The source labels remain in the inventory.
WPL_ALIASES = {"Royal Challengers Bangalore": "rcb", "Royal Challengers Bengaluru": "rcb"}


# Exact competition labels only. Other club events use their own names under format.
LEAGUES = {
    "Indian Premier League": "ipl", "Big Bash League": "bbl", "Women's Big Bash League": "wbbl",
    "Pakistan Super League": "psl", "Caribbean Premier League": "cpl",
    "Women's Caribbean Premier League": "wcpl", "SA20": "sa20",
    "Bangladesh Premier League": "bpl", "Lanka Premier League": "lpl",
    "Women's Premier League": "wpl", "Major League Cricket": "mlc",
    "International League T20": "ilt20", "Nepal Premier League": "npl",
    "Mzansi Super League": "mzansi_super_league",
    "European T20 Premier League": "etpl", "FairBreak Invitational Tournament": "fairbreak",
    "Women's Cricket Super League": "wcsl", "Women's T20 Challenge": "wtc",
    "Women's T20 Challenge Match": "wtc",
}


def team_name(label: str) -> str:
    normalized = unicodedata.normalize("NFKD", label)
    require(label.isprintable() and not any(c in normalized for c in ("/", "\\", "..")),
            "Unsafe team label")
    require(all(c.isascii() or not c.isalnum() for c in normalized),
            "Team needs a reviewed display alias")
    plain_name = "".join(c for c in normalized if not unicodedata.combining(c)).lower()
    name = re.sub("[^a-z0-9]+", "_", plain_name).strip("_")
    require(0 < len(name) <= 80, "Unusable team name")
    return name


def match_filename(match: dict, aliases: dict[str, str]) -> str:
    first, second = (team_name(aliases.get(team, team)) for team in match["teams"])
    day = match["dates"][0]
    match_id = match["match_id"]
    require(first != second and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day)
            and MATCH_ID.fullmatch(match_id), "Ambiguous or unsafe match name")
    return f"{first}_vs_{second}_{day}_{match_id}.json"


def match_path(match: dict, competition: str, aliases: dict[str, str]) -> str:
    """Use the first verified playing date, independent of the provider season label."""
    require(re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", competition)
            and len(competition) <= 64, "Invalid competition key")
    filename = match_filename(match, aliases)
    return f"data/bronze/matches/leagues/{competition}/{match['dates'][0][:4]}/{filename}"


def catalogue_entries(report: dict) -> dict[str, dict]:
    coverage = report["coverage"]
    require(coverage["valid"] and not coverage["rejected"]
            and not any(coverage[key]["unresolved"] for key in ("players", "participants", "venues")),
            "Inspect rejected matches or unresolved identities")
    entries = {}
    for key, name in REGISTERS.items():
        source_id = "cricsheet-" + key
        record = report["inputs"][source_id]
        entries["data/bronze/" + name] = dict(
            source_id=source_id, original=path_name(key), path=record["local_path"],
            sha256=record["sha256"], revision=record["source_revision"])

    archive = report["inputs"]["cricsheet-wpl"]
    require(archive["competition_id"] == "wpl", "Unexpected pilot competition")
    # Reproduce immutable, pre-migration catalogue bytes before resolving physical paths.
    folder = f"data/downloads/extracted/{wpl_folder(archive['sha256'])}"
    if archive["local_path"].startswith("data/acquisition/"):
        folder = f"data/acquisition/extracted/{archive['sha256']}"
    for match in coverage["matches"]:
        name = match_path(match, archive["competition_id"], WPL_ALIASES)
        member = match["member"]
        require(name not in entries, "Duplicate Bronze path")
        entries[name] = dict(
            source_id=archive["source_id"], original=member,
            path=f"{folder}/{member}",
            sha256=report["members"][member]["sha256"], revision=match["revision"])
    return entries


def _catalogue(job: Downloader, build: bool) -> dict[str, dict]:
    root = job.workspace
    inventory, report = inspect_snapshot(job)
    entries = catalogue_entries(report)
    inventory_key = str(inventory.relative_to(root))
    if report["inputs"]["cricsheet-wpl"]["local_path"].startswith("data/acquisition/"):
        inventory_key = f"data/acquisition/pilot/{snapshot_key(report)}/inventory.json"
    document = dict(inventory=inventory_key, files=entries)
    payload = (json.dumps(document, sort_keys=True, indent=2) + "\n").encode()
    if build:
        preflight(root, len(payload) + 65536)

    folder = root / "data"
    for part in ("bronze", "manifests"):
        folder /= part
        if build and not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        require(not folder.is_symlink() and folder.is_dir()
                and folder.stat().st_dev == root.stat().st_dev
                and not folder.stat().st_mode & 0o077, "Missing or unsafe Bronze folder")

    # Each reconciled observation set has its own namespace, even for unchanged names.
    target = folder / (inventory.parent.name + ".json")
    if os.path.lexists(target):
        require(not target.is_symlink() and target.is_file() and target.stat().st_mode & 0o777 == 0o400
                and target.stat().st_size == len(payload) and target.read_bytes() == payload,
                "Bronze catalogue mismatch")
    else:
        require(build, "Build the Bronze catalogue first")
        check_disk(folder, len(payload) + 4096)
        with tempfile.NamedTemporaryFile(dir=folder, suffix=".part") as stage:
            stage.write(payload)
            stage.flush()
            os.fchmod(stage.fileno(), 0o400)
            os.fsync(stage.fileno())
            os.link(stage.name, target)
    return {key: dict(row, path=current_path(row["path"])) for key, row in entries.items()}


def catalogue(job: Downloader, *, build: bool = False) -> dict[str, dict]:
    """List verified references. Only an explicit build can publish metadata."""
    with worker_lock(job.workspace):
        return _catalogue(job, build)


def read_dataset(job: Downloader, name: str) -> bytes:
    """Read an exact logical key from the reconstructed, verified mapping."""
    with worker_lock(job.workspace):
        entries = _catalogue(job, False)
        require(name in entries, "Unknown Bronze path")
        entry = entries[name]
        content = (job.workspace / entry["path"]).read_bytes()
        require(hashlib.sha256(content).hexdigest() == entry["sha256"], "Bronze source changed")
        return content


def _missing_copies(root: Path, entries: dict[str, dict]) -> dict[Path, dict]:
    """Check the entire destination tree before writing, including stale revisions."""
    bronze = root / "data/bronze"
    targets = {root / name: entry for name, entry in entries.items()}
    folders = set()
    for target in targets:
        require(bronze in target.parent.parents and ".." not in target.parts, "Unsafe Bronze path")
        for parent in target.parents:
            if parent == bronze:
                break
            folders.add(parent)

    device = bronze.stat().st_dev
    # Other competitions have their own catalogue. Still check shared ancestors.
    siblings = {bronze / "matches" / part for part in
                ("international", "domestic", "leagues/the_hundred", "versions")}
    for folder in sorted(folders):
        if not os.path.lexists(folder):
            continue
        _check_folder(folder, device)
        for child in folder.iterdir():
            if child in siblings or (
                    folder == bronze / "matches/leagues" and child.name != "wpl"
                    and child.name in LEAGUES.values()):
                _check_folder(child, device)
            else:
                require(child in folders or child in targets,
                        "Unexpected Bronze file or directory. Inspect before continuing")

    missing = {}
    for target, entry in targets.items():
        if not os.path.lexists(target):
            missing[target] = entry
            continue
        info = target.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_dev == device
                and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o400,
                f"Unsafe Bronze copy: {target.name}")
        require(info.st_size == (root / entry["path"]).stat().st_size,
                f"Bronze size mismatch: {target.name}")
        with target.open("rb") as saved:
            require(hashlib.file_digest(saved, "sha256").hexdigest() == entry["sha256"],
                    f"Bronze checksum mismatch: {target.name}")
    return missing


def _publish_copy(source: Path, target: Path, digest: str, bronze: Path) -> None:
    """Link only the staged copy into place. Never link an acquisition inode."""
    check_disk(bronze, source.stat().st_size + CHUNK)
    folder = bronze
    for part in target.parent.relative_to(bronze).parts:
        folder /= part
        if not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        _check_folder(folder, bronze.stat().st_dev)
    with tempfile.NamedTemporaryFile(dir=bronze, suffix=".part") as stage:
        with source.open("rb") as original:
            while block := original.read(CHUNK):
                stage.write(block)
        stage.flush()
        os.fchmod(stage.fileno(), 0o400)
        os.fsync(stage.fileno())
        stage.seek(0)
        require(hashlib.file_digest(stage.file, "sha256").hexdigest() == digest,
                "Bronze staging checksum mismatch")
        os.link(stage.name, target)


def verify_files(job: Downloader, *, materialize: bool = False) -> int:
    """Verify physical files and optionally publish missing copies without replacement."""
    root = job.workspace
    with worker_lock(root):
        entries = _catalogue(job, False)
        missing = _missing_copies(root, entries)
        if missing:
            require(materialize, "Missing Bronze files. Run materialize")
            required = sum((root / entry["path"]).stat().st_size + CHUNK for entry in missing.values())
            preflight(root, required)
            for target, entry in missing.items():
                _publish_copy(root / entry["path"], target, entry["sha256"], root / "data/bronze")
            require(not _missing_copies(root, entries), "Incomplete Bronze publication")
        return len(entries)
