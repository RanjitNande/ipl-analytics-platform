"""Acquisition provenance and immutable, content-addressed local storage."""

import hashlib
import json
import os
import re
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

from .sources import AcquisitionError, Source
from .storage import check_disk

VERSION = "3A.1"


class Record(TypedDict):
    pipeline_version: str
    acquisition_id: str
    started_at_utc: str
    acquired_at_utc: str | None
    source_id: str
    provider: str
    dataset_name: str
    source_url: str
    final_url: str | None
    competition_id: str | None
    entity_id: str | None
    source_revision: str | None
    license_id: str
    license_url: str
    attribution: str
    http_status: int | None
    content_type: str | None
    etag: str | None
    last_modified: str | None
    file_size: int | None
    sha256: str | None
    expected_sha256: str | None
    checksum_verified: bool
    local_path: str | None
    status: Literal["failed", "success", "reused"]
    error: str | None
    attempts: int


def now() -> str:
    return datetime.now(UTC).isoformat()


def begin(source: Source) -> Record:
    return {
        "pipeline_version": VERSION, "acquisition_id": uuid.uuid4().hex,
        "started_at_utc": now(), "acquired_at_utc": None,
        "source_id": source.source_id, "provider": source.provider,
        "dataset_name": source.dataset_name, "source_url": source.source_url,
        "final_url": None, "competition_id": source.competition_id,
        "entity_id": source.entity_id, "source_revision": source.source_revision,
        "license_id": source.license_id, "license_url": source.license_url,
        "attribution": source.attribution, "http_status": None, "content_type": None,
        "etag": None, "last_modified": None, "file_size": None, "sha256": None,
        "expected_sha256": source.expected_sha256, "checksum_verified": False,
        "local_path": None, "status": "failed", "error": None, "attempts": 0,
    }


def save(folder: Path, record: Record) -> None:
    record["acquired_at_utc"] = now()
    payload = json.dumps(record, sort_keys=True, indent=2).encode() + b"\n"
    check_disk(folder, len(payload) + 4096)
    with tempfile.NamedTemporaryFile(dir=folder, suffix=".part") as temp:
        temp.write(payload)
        temp.flush()
        os.fsync(temp.fileno())
        os.link(temp.name, folder / (record["acquisition_id"] + ".json"))


def verify_object(path: Path, source: Source) -> None:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= source.max_bytes):
        raise AcquisitionError("Missing or unsafe cached object")
    with path.open("rb") as raw:
        if hashlib.file_digest(raw, "sha256").hexdigest() != path.name:
            raise AcquisitionError("Cached object failed SHA-256 verification")


def cached(folder: Path, objects: Path, source: Source) -> Record | None:
    """Find the most recent successful retrieval of this exact source definition."""
    latest: Record | None = None
    for path in folder.glob("*.json"):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            raise AcquisitionError("Unsafe manifest")
        record: Record = json.loads(path.read_bytes())
        if not isinstance(record, dict) or record.get("acquisition_id") != path.stem:
            raise AcquisitionError("Invalid manifest identity")
        if record["source_id"] != source.source_id or record["status"] == "failed":
            continue
        if latest is None or record["acquired_at_utc"] > latest["acquired_at_utc"]:
            latest = record
    if latest is None:
        return None
    definition = begin(source)
    if any(latest[key] != definition[key] for key in (
        "source_url", "source_revision", "expected_sha256", "provider", "license_id",
        "license_url", "attribution", "competition_id", "entity_id", "dataset_name",
        "pipeline_version",
    )):
        return None
    digest = latest["sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise AcquisitionError("Invalid cached digest")
    obj = objects / digest
    if latest["status"] == "reused":
        if (source.expected_sha256 != digest or latest["attempts"] != 0
                or any(latest[k] is not None for k in ("http_status", "content_type", "final_url"))):
            raise AcquisitionError("Invalid local reuse record")
    elif (latest["status"] != "success" or latest["http_status"] != 200
          or latest["final_url"] not in (source.source_url, *source.redirects)
          or latest["content_type"] != source.content_type):
        raise AcquisitionError("Invalid retrieval record")
    if (latest["local_path"] != f"data/acquisition/objects/{digest}"
            or source.expected_sha256 not in (None, digest) or latest["error"] is not None
            or latest["checksum_verified"] is not (source.expected_sha256 is not None)
            or not re.fullmatch(r"[0-9a-f]{32}", latest["acquisition_id"])
            or type(latest["attempts"]) is not int):
        raise AcquisitionError("Inconsistent cached manifest")
    verify_object(obj, source)
    if obj.stat().st_size != latest["file_size"]:
        raise AcquisitionError("Inconsistent cached size")
    return latest
