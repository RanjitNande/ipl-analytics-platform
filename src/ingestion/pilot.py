"""The five approved Phase 3B inputs. No network activity on import."""

import hashlib
import json
import os
import tempfile
import time
import zipfile
from collections.abc import Iterable
from pathlib import Path

from . import manifest
from .archives import ZipLimits, extract_zip, validate_zip
from .download import Downloader
from .inventory import inventory, registers, require
from .manifest import Record
from .sources import AcquisitionError
from .storage import check_disk, preflight, private_folder, worker_lock

PILOT = {
    "cricsheet-wpl": "downloads/wpl_json.zip",
    "cricsheet-people": "register/people.csv",
    "cricsheet-names": "register/names.csv",
    "cricsheet-venues": "register/venues.csv",
    "cricsheet-venue-names": "register/venue_names.csv",
}


def collect(job: Downloader, selection: Iterable[str], *, execute: bool = False,
            refresh: bool = False) -> dict[str, Record]:
    keys = list(dict.fromkeys(selection))
    if not keys or (refresh and not execute):
        raise AcquisitionError("Select sources and use --execute for refresh")
    # Check the entire selection before the first request, including catalogue drift.
    for key in keys:
        source = job.sources.get(key)
        if (key not in PILOT or not source or source.source_id != key or source.redirects
                or source.source_url != "https://cricsheet.org/" + PILOT[key]
                or source.provider != "cricsheet" or source.license_id != "ODC-By-1.0"
                or source.license_url != "https://opendatacommons.org/licenses/by/1-0/"):
            raise AcquisitionError("Source outside approved pilot or catalogue changed")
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


def _publish(parent: Path, inputs: dict[str, Path], report: dict) -> Path:
    # Group by observation IDs, allowing identical refreshed bytes to share inodes.
    key = hashlib.sha256(json.dumps(report["observations"], sort_keys=True).encode()).hexdigest()
    target = parent / key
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


def _verified_inputs(job: Downloader, records: dict[str, Record]) -> dict[str, Path]:
    """Reconcile IDs and content under the workspace lock before using any path."""
    root = job.workspace
    preflight(root, 65536)
    objects = private_folder(root, "objects")
    manifests = private_folder(root, "manifests")
    inputs = {}
    for key, record in records.items():
        verified = manifest.cached(manifests, objects, job.sources[key])
        if not verified or verified != record or not verified["local_path"]:
            raise AcquisitionError("Observation changed or missing")
        inputs[key.removeprefix("cricsheet-")] = root / verified["local_path"]
    return inputs


def reconcile(job: Downloader, records: dict[str, Record]) -> Path:
    """Bind five verified observations to an immutable inventory. No network calls."""
    root = job.workspace
    require(records.keys() == PILOT.keys(), "Incomplete pilot selection")
    with worker_lock(root):
        archive = _verified_inputs(job, records)["wpl"]
        name = archive.name
        directory = private_folder(root, "extracted") / name
    # The extraction API owns its lock. Check the observations again after the gap.
    if not os.path.lexists(directory):
        started = time.monotonic()
        extract_zip(archive, name, workspace=root, limits=job.limits)
        print(f"Extraction completed in {time.monotonic() - started:.4f} s", flush=True)
    with worker_lock(root):
        inputs = _verified_inputs(job, records)
        private_folder(root, "extracted")
        members, files = _verify_members(directory, archive, job.limits)
        masters, csvs = registers(inputs)
        result = inventory(files, masters)
        observations = {key: r["acquisition_id"] for key, r in records.items()}
        report = dict(observations=observations, inputs=records, members=members,
                      registers=csvs, coverage=result)
        preflight(root, len(json.dumps(report, indent=2).encode()) + 65536)
        for path in [*inputs.values(), *(directory / member for member in members)]:
            path.chmod(0o400)
        output = _publish(private_folder(root, "pilot"), inputs, report)
        print(f"Inventory {output.relative_to(root)}")
        print(f"Valid {result['valid']}/{result['json_files']}, "
              f"deliveries {result['metrics']['deliveries']}")
        require(result["valid"] and not result["rejected"], "Inspect rejected members")
        return output
