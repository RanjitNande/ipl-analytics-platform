"""Serial HTTPS acquisition. Network I/O occurs only on an explicit acquire call."""

import hashlib
import http.client
import json
import logging
import math
import os
import re
import ssl
import tempfile
import time
from contextlib import closing
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlsplit

from . import manifest
from .archives import ZipLimits, validate_zip
from .manifest import Record
from .sources import CATALOGUE, ROOT, AcquisitionError, Source, load_sources
from .storage import CHUNK, check_disk, preflight, private_folder

LOG = logging.getLogger(__name__)
USER_AGENT = "CricIntel/3A.1 (+https://github.com/RanjitNande/ipl-analytics-platform)"
TRANSIENT = {408, 429, 500, 502, 503, 504}


@dataclass(frozen=True)
class Policy:
    connect_timeout: float = 10
    read_timeout: float = 30
    retries: int = 2
    backoff: float = 2
    interval: float = 1

    def __post_init__(self) -> None:
        times = (self.connect_timeout, self.read_timeout, self.backoff, self.interval)
        if not all(math.isfinite(t) and 0 < t <= 300 for t in times):
            raise ValueError("Invalid timeout or delay")
        if type(self.retries) is not int or not 0 <= self.retries <= 6:
            raise ValueError("Invalid retry limit")


class _Retry(AcquisitionError):
    """Transient failure eligible for a clean restart."""


def _retry_after(value: str | None) -> float:
    if value is None:
        return 0
    try:
        if value.isascii() and value.isdecimal():
            delay = float(value)
        else:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                raise ValueError
            delay = max(0, date.timestamp() - time.time())
    except (ValueError, OverflowError, TypeError):
        raise AcquisitionError("Invalid Retry-After header") from None
    if delay > 300:
        raise AcquisitionError("Retry-After exceeds worker wait limit")
    return delay


def _log(event: str, record: Record) -> None:
    keys = ("source_id", "acquisition_id", "attempts", "http_status", "error")
    LOG.info(json.dumps({"event": event, **{key: record[key] for key in keys}}))


def _stream(response: http.client.HTTPResponse, source: Source, folder: Path,
            temp: BinaryIO, record: Record) -> None:
    if record["content_type"] != source.content_type:
        raise AcquisitionError("Unexpected content type")
    if response.getheader("Content-Encoding", "identity").lower() != "identity":
        raise AcquisitionError("Unexpected content encoding")
    length = response.getheader("Content-Length")
    encoding = response.getheader("Transfer-Encoding", "").lower()
    if encoding and (encoding != "chunked" or length is not None):
        raise AcquisitionError("Ambiguous HTTP framing")
    if length is not None and not re.fullmatch(r"[0-9]{1,19}", length):
        raise AcquisitionError("Invalid Content-Length")
    expected = int(length) if length is not None else None
    if expected is not None and expected > source.max_bytes:
        raise AcquisitionError("Declared size exceeds download limit")
    digest = hashlib.sha256()
    count = 0
    while block := response.read(CHUNK):
        count += len(block)
        if count > source.max_bytes or (expected is not None and count > expected):
            raise AcquisitionError("Stream exceeds download limit")
        check_disk(folder, len(block) + CHUNK)
        temp.write(block)
        digest.update(block)
    if expected is not None and expected != count:
        raise _Retry("Interrupted transfer")
    if not count:
        raise AcquisitionError("Empty response")
    if expected is None and not encoding and not source.expected_sha256:
        raise AcquisitionError("Unverifiable end of transfer")
    record.update(file_size=count, sha256=digest.hexdigest())
    if source.expected_sha256 is not None:
        if source.expected_sha256 != record["sha256"]:
            raise AcquisitionError("Trusted SHA-256 mismatch")
        record["checksum_verified"] = True


class Downloader:
    """Use one instance per serial job. Catalogue and workspace are trusted inputs."""

    def __init__(self, *, workspace: Path = ROOT, catalogue: Path = CATALOGUE,
                 policy: Policy = Policy(), limits: ZipLimits = ZipLimits()) -> None:
        self.workspace = workspace.resolve(strict=True)
        self.sources = load_sources(catalogue)
        self.policy = policy
        self.limits = limits
        self._next_request = 0.0

    def _request(self, source: Source, temp: BinaryIO, folder: Path, record: Record) -> None:
        url = source.source_url
        seen: set[str] = set()
        while True:
            if url in seen or len(seen) > 3:
                raise AcquisitionError("Redirect loop or limit exceeded")
            seen.add(url)
            endpoint = urlsplit(url)
            wait = self._next_request - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._next_request = time.monotonic() + self.policy.interval
            with closing(http.client.HTTPSConnection(
                endpoint.hostname, timeout=self.policy.connect_timeout,
                context=ssl.create_default_context(),
            )) as conn:
                conn.connect()
                conn.sock.settimeout(self.policy.read_timeout)
                conn.request("GET", endpoint.path, headers={
                    "User-Agent": USER_AGENT, "Accept": source.content_type,
                    "Accept-Encoding": "identity",
                })
                with conn.getresponse() as response:
                    status = response.status
                    mime = response.getheader("Content-Type", "").partition(";")[0].strip().lower()
                    record.update(final_url=url, http_status=status, content_type=None)
                    if re.fullmatch(r"[a-z0-9.+-]{1,127}/[a-z0-9.+-]{1,127}", mime):
                        record["content_type"] = mime
                    if status in TRANSIENT or status in (301, 302, 303, 307, 308):
                        delay = _retry_after(response.getheader("Retry-After"))
                        self._next_request = max(self._next_request, time.monotonic() + delay)
                    if status in (301, 302, 303, 307, 308):
                        location = response.getheader("Location", "")
                        if location.startswith("/"):
                            location = f"https://{endpoint.hostname}{location}"
                        if location not in source.redirects:
                            raise AcquisitionError("Unapproved redirect")
                        url = location
                        continue
                    if status in TRANSIENT:
                        raise _Retry(f"HTTP {status}")
                    if status != 200:
                        raise AcquisitionError(f"HTTP {status}")
                    validators = (response.getheader("ETag"), response.getheader("Last-Modified"))
                    if any(value and (len(value) > 1024 or not value.isprintable())
                           for value in validators):
                        raise AcquisitionError("Unsafe HTTP validator")
                    record.update(etag=validators[0], last_modified=validators[1])
                    _stream(response, source, folder, temp, record)
                    return

    def _transfer(self, source: Source, objects: Path, record: Record) -> None:
        for attempt in range(self.policy.retries + 1):
            record.update(attempts=attempt + 1, final_url=None, http_status=None,
                          content_type=None, etag=None, last_modified=None, error=None)
            with tempfile.NamedTemporaryFile(dir=objects, suffix=".part") as temp:
                try:
                    self._request(source, temp, objects, record)
                except (_Retry, TimeoutError, ConnectionError, http.client.IncompleteRead) as exc:
                    record["error"] = str(exc) if isinstance(exc, _Retry) else type(exc).__name__
                    if attempt == self.policy.retries:
                        raise AcquisitionError(record["error"]) from None
                    _log("retry", record)
                    delay = self.policy.backoff * 2**attempt
                    self._next_request = max(self._next_request, time.monotonic() + delay)
                    continue
                temp.flush()
                os.fsync(temp.fileno())
                if source.content_type == "application/zip":
                    validate_zip(Path(temp.name), self.limits)
                digest = record["sha256"]
                if digest is None:
                    raise AcquisitionError("Missing transfer checksum")
                target = objects / digest
                try:
                    os.link(temp.name, target)
                except FileExistsError:
                    manifest.verify_object(target, source)
                record.update(status="success", local_path=str(target.relative_to(self.workspace)))
                return

    def acquire(self, source_id: str, *, refresh: bool = False) -> Record:
        """Reuse verified bytes unless explicitly checking for a newer revision."""
        if source_id not in self.sources:
            raise AcquisitionError("Unknown source ID")
        source = self.sources[source_id]
        record = manifest.begin(source)
        manifests = None
        try:
            remaining = preflight(self.workspace, CHUNK * 2)
            manifests = private_folder(self.workspace, "manifests")
            objects = private_folder(self.workspace, "objects")
            if not refresh:
                previous = manifest.cached(manifests, objects, source)
                if previous is not None:
                    if source.content_type == "application/zip" and previous["sha256"]:
                        validate_zip(objects / previous["sha256"], self.limits)
                    _log("cache_hit", previous)
                    return previous
            # A reviewed upstream digest can identify bytes already obtained
            # from a different source. Do not invent an HTTP observation.
            known = source.expected_sha256
            if not refresh and known and os.path.lexists(objects / known):
                target = objects / known
                manifest.verify_object(target, source)
                if source.content_type == "application/zip":
                    validate_zip(target, self.limits)
                record.update(status="reused", sha256=known, checksum_verified=True,
                              file_size=target.stat().st_size,
                              local_path=str(target.relative_to(self.workspace)))
            else:
                if source.max_bytes > remaining:
                    raise AcquisitionError("Project storage budget exceeded")
                check_disk(self.workspace, source.max_bytes + CHUNK * 2)
                self._transfer(source, objects, record)
        except (AcquisitionError, OSError, http.client.HTTPException, ValueError,
                KeyError, TypeError, KeyboardInterrupt) as exc:
            record.update(status="failed", local_path=None)
            record["error"] = str(exc) if isinstance(exc, AcquisitionError) else type(exc).__name__
            _log("failed", record)
            if manifests is not None:
                try:
                    manifest.save(manifests, record)
                except (OSError, AcquisitionError):
                    _log("manifest_unavailable", record)
            if isinstance(exc, KeyboardInterrupt):
                raise
            raise AcquisitionError(record["error"]) from None
        try:
            manifest.save(manifests, record)
        except (OSError, AcquisitionError):
            _log("manifest_unavailable", record)
            raise AcquisitionError("Object stored but manifest publication failed") from None
        _log(record["status"], record)
        return record
