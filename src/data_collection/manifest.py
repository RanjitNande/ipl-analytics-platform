"""Approved sources, download receipts and verification."""

import hashlib
import json
import os
import re
import tempfile
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Literal, TypedDict

from common.security import AcquisitionError, unique_fields
from common.storage import check_disk


ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "configs/sources.json"
# Only reviewed providers and data formats belong here. The catalogue narrows
# these rules to exact URLs, including an optional per-source redirect list.
WIKIDATA_IDS = ("Q96365120", "Q8406397", "Q5262151", "Q14422139", "Q1139939",
                "Q963213", "Q583296", "Q3107265", "Q1580299", "Q10761906")
WIKIDATA_URL = "https://www.wikidata.org/wiki/Special:EntityData/"

ENDPOINTS = {
    ("wikidata", "application/json"): re.escape(WIKIDATA_URL) + r"Q[1-9][0-9]*\.json",
    ("cricsheet", "application/zip"): r"https://cricsheet\.org/downloads/[a-z0-9_]+_json\.zip",
    ("cricsheet", "text/csv"): r"https://cricsheet\.org/register/[a-z0-9_]+\.csv",
}


@dataclass(frozen=True)
class Source:
    source_id: str
    provider: str
    dataset_name: str
    source_url: str
    content_type: str
    max_bytes: int
    license_id: str
    license_url: str
    attribution: str
    competition_id: str | None = None
    source_revision: str | None = None
    entity_id: str | None = None
    expected_sha256: str | None = None
    redirects: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.provider == "wikidata" and (
                self.entity_id not in WIKIDATA_IDS or self.redirects or self.max_bytes != 250_000
                or self.source_url != f"{WIKIDATA_URL}{self.entity_id}.json"
                or self.source_id != "wikidata-" + self.entity_id.lower()
                or self.license_id != "CC0-1.0"):
            raise ValueError("Outside Wikidata pilot")
        rule = ENDPOINTS.get((self.provider, self.content_type))
        if not rule or not all(
            re.fullmatch(rule, url) for url in (self.source_url, *self.redirects)
        ):
            raise ValueError("Unapproved source or redirect URL")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", self.source_id):
            raise ValueError("Invalid source ID")
        if type(self.max_bytes) is not int or self.max_bytes <= 0:
            raise ValueError("Invalid byte limit")
        if self.expected_sha256 is not None and not re.fullmatch(
            r"[0-9a-f]{64}", self.expected_sha256
        ):
            raise ValueError("Invalid trusted SHA-256")
        if not all(s.strip() for s in (self.dataset_name, self.license_id, self.attribution)):
            raise ValueError("Missing source or rights information")
        if not re.fullmatch(r"https://[a-z0-9.-]+/[\w./-]+", self.license_url):
            raise ValueError("Invalid licence URL")


def load_sources(path: Path = CATALOGUE) -> dict[str, Source]:
    """Read trusted project configuration and reject ambiguous selections."""
    config = json.loads(path.read_text(encoding="utf-8"))
    entries = config.pop("sources")
    sources: dict[str, Source] = {}
    urls: set[str] = set()
    for entry in entries:
        redirects = tuple(entry.pop("redirects", []))
        source = Source(**config, **entry, redirects=redirects)
        if source.provider == "wikidata":
            raise ValueError("Use the bounded Wikidata runner")
        if source.source_id in sources or source.source_url in urls:
            raise ValueError("Duplicate source ID or URL")
        sources[source.source_id] = source
        urls.add(source.source_url)
    if not sources:
        raise ValueError("Empty catalogue")
    return sources


VERSION = "3A.2"


class Record(TypedDict):
    pipeline_version: str
    acquisition_id: str
    started_at_utc: str
    acquired_at_utc: str | None
    completed_at_utc: str | None
    reused_at_utc: str | None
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
    return datetime.now(UTC).isoformat(timespec="microseconds")


def begin(source: Source) -> Record:
    return {
        "pipeline_version": VERSION, "acquisition_id": uuid.uuid4().hex,
        "started_at_utc": now(), "acquired_at_utc": None,
        "completed_at_utc": None, "reused_at_utc": None,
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


def _timestamp(value: object) -> datetime:
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo == UTC and parsed.isoformat(timespec="microseconds") == value:
                return parsed
        except ValueError:
            pass
    raise AcquisitionError("Invalid manifest UTC timestamp")


def _validate(record: Record) -> None:
    if set(record) != Record.__required_keys__ or record["pipeline_version"] != VERSION:
        raise AcquisitionError("Unsupported manifest schema")
    numeric = {"attempts", "http_status", "file_size", "checksum_verified"}
    nullable = {"competition_id", "source_revision", "entity_id", "content_type", "etag",
                "last_modified", "final_url", "sha256", "expected_sha256", "local_path",
                "error", "acquired_at_utc", "reused_at_utc"}
    for key, value in record.items():
        if key in numeric or (value is None and key in nullable):
            continue
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise AcquisitionError("Invalid manifest text field")
    if not re.fullmatch(r"[0-9a-f]{32}", record["acquisition_id"]):
        raise AcquisitionError("Invalid manifest identity")
    start = _timestamp(record["started_at_utc"])
    finish = _timestamp(record["completed_at_utc"])
    if finish < start:
        raise AcquisitionError("Invalid manifest chronology")
    status = record["status"]
    for field, outcome in (("acquired_at_utc", "success"), ("reused_at_utc", "reused")):
        if status == outcome:
            if not start <= _timestamp(record[field]) <= finish:
                raise AcquisitionError("Invalid manifest event time")
        elif record[field] is not None:
            raise AcquisitionError("Unexpected manifest event time")

    attempts, code = record["attempts"], record["http_status"]
    if (type(attempts) is not int or not 0 <= attempts <= 7
            or (code is not None and (type(code) is not int or not 100 <= code <= 599))
            or (code is None) != (record["final_url"] is None)
            or (not attempts and code is not None)
            or (code is None and record["content_type"] is not None)
            or (code != 200 and (record["etag"] or record["last_modified"]))):
        raise AcquisitionError("Invalid manifest HTTP metadata")
    digest, expected, size = record["sha256"], record["expected_sha256"], record["file_size"]
    for value in (digest, expected):
        if value is not None and not re.fullmatch(r"[0-9a-f]{64}", value):
            raise AcquisitionError("Invalid manifest digest")
    if ((digest is None) != (size is None)
            or (size is not None and (type(size) is not int or size <= 0))
            or record["checksum_verified"] is not (expected is not None and expected == digest)):
        raise AcquisitionError("Invalid manifest integrity claim")
    if status == "failed":
        if not record["error"] or record["local_path"] is not None:
            raise AcquisitionError("Invalid failure record")
        return
    namespace = "wikidata/" if record["provider"] == "wikidata" else ""
    paths = (f"data/downloads/{namespace}objects/{digest}",
             f"data/acquisition/{namespace}objects/{digest}")
    if (not digest or expected not in (None, digest) or record["error"] is not None
            or record["local_path"] not in paths):
        raise AcquisitionError("Invalid manifest object")
    if status == "reused":
        if attempts or not expected:
            raise AcquisitionError("Invalid reuse record")
    elif status != "success" or code != 200 or not record["content_type"]:
        raise AcquisitionError("Invalid retrieval record")


def save(folder: Path, record: Record) -> None:
    """Internal publication step under the caller's workspace lock."""
    record["completed_at_utc"] = now()
    _validate(record)
    payload = json.dumps(record, sort_keys=True, indent=2).encode() + b"\n"
    if len(payload) > 65536:
        raise AcquisitionError("Oversized manifest")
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


manifest_fields = partial(unique_fields, reason="Duplicate manifest field")


def observations(folder: Path) -> Iterator[Record]:
    """Check each manifest before using even its identity or status."""
    for path in folder.glob("*.json"):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            raise AcquisitionError("Unsafe manifest")
        record: Record = json.loads(path.read_bytes(), object_pairs_hook=manifest_fields)
        if not isinstance(record, dict) or record.get("acquisition_id") != path.stem:
            raise AcquisitionError("Invalid manifest identity")
        _validate(record)
        yield record


def cached(folder: Path, objects: Path, source: Source) -> Record | None:
    """Find the most recent successful retrieval of this exact source definition."""
    latest: Record | None = None
    for record in observations(folder):
        if record["source_id"] != source.source_id or record["status"] == "failed":
            continue
        if latest is None or record["completed_at_utc"] > latest["completed_at_utc"]:
            latest = record
    if latest is None:
        return None
    return verified_record(latest, objects, source)


def verified_record(latest: Record, objects: Path, source: Source) -> Record | None:
    """Recheck an observation against its approved source and immutable bytes."""
    if latest["status"] == "failed" or latest["source_id"] != source.source_id:
        return None
    definition = begin(source)
    if any(latest[key] != definition[key] for key in (
        "source_url", "source_revision", "expected_sha256", "provider", "license_id",
        "license_url", "attribution", "competition_id", "entity_id", "dataset_name",
        "pipeline_version",
    )):
        return None
    digest = latest["sha256"]
    if not digest:
        raise AcquisitionError("Missing cached digest")
    obj = objects / digest
    if latest["status"] == "success" and (
        latest["final_url"] not in (source.source_url, *source.redirects)
        or latest["content_type"] != source.content_type
    ):
        raise AcquisitionError("Invalid retrieval record")
    verify_object(obj, source)
    if obj.stat().st_size != latest["file_size"]:
        raise AcquisitionError("Inconsistent cached size")
    return latest
