"""Bounded HTTP transfers and ZIP validation and extraction."""

import hashlib
import http.client
import json
import logging
import math
import os
import re
import signal
import ssl
import stat
import struct
import tempfile
import threading
import time
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import closing, contextmanager, nullcontext
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlsplit

from common.security import AcquisitionError
from common.storage import CHUNK, GIB, check_disk, preflight, private_folder, worker_lock
from data_collection import manifest
from data_collection.manifest import CATALOGUE, ROOT, Record, Source, load_sources


@dataclass(frozen=True)
class ZipLimits:
    members: int = 50_000
    member_bytes: int = 16 * 1024**2
    total_bytes: int = 2 * GIB
    ratio: int = 200
    directory_bytes: int = 16 * 1024**2

    def __post_init__(self) -> None:
        if any(type(n) is not int or n <= 0 for n in vars(self).values()):
            raise ValueError("ZIP limits must be positive integers")


def _bound_directory(raw: BinaryIO, limits: ZipLimits) -> int:
    # ZipFile allocates its index up front. Bound metadata before constructing it,
    # including a forged low entry count. Only simple single-disk ZIPs are needed.
    size = raw.seek(0, os.SEEK_END)
    if size < 22:
        raise AcquisitionError("Truncated ZIP")
    raw.seek(-22, os.SEEK_END)
    magic, disk, start, count, total, length, offset, comment = struct.unpack(
        "<4s4H2IH", raw.read(22)
    )
    if (magic != b"PK\x05\x06" or disk or start or count != total or comment
            or offset + length != size - 22 or not 0 < total <= limits.members
            or length > limits.directory_bytes):
        raise AcquisitionError("Unsupported ZIP layout or directory limit exceeded")
    if size >= 42:
        raw.seek(-42, os.SEEK_END)
        if raw.read(4) == b"PK\x06\x07":
            raise AcquisitionError("ZIP64 is unsupported")
    raw.seek(offset)
    for _ in range(total):
        header = raw.read(46)
        if len(header) != 46 or header[:4] != b"PK\x01\x02":
            raise AcquisitionError("Invalid ZIP directory")
        raw.seek(sum(struct.unpack_from("<3H", header, 28)), os.SEEK_CUR)
    if raw.tell() != size - 22:
        raise AcquisitionError("Inconsistent ZIP entry count")
    return offset


def _inspect(archive: zipfile.ZipFile, limits: ZipLimits) -> int:
    seen: set[str] = set()
    files: set[str] = set()
    folders: set[str] = set()
    offsets: set[int] = set()
    total = 0
    for item in archive.infolist():
        name = item.orig_filename
        parts = name.removesuffix("/").split("/")
        if (name != item.filename or len(parts) > 8
                or any(not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,119}", part)
                       or part.endswith(".") for part in parts)):
            raise AcquisitionError("Unsafe ZIP path")
        key = "/".join(parts).casefold()
        parents = {"/".join(parts[:i]).casefold() for i in range(1, len(parts))}
        if (key in seen or parents & files or item.header_offset in offsets
                or (not item.is_dir() and key in folders)):
            raise AcquisitionError("Duplicate or conflicting ZIP path")
        offsets.add(item.header_offset)
        seen.add(key)
        folders.update(parents)
        kind = stat.S_IFMT(item.external_attr >> 16)
        expected = stat.S_IFDIR if item.is_dir() else stat.S_IFREG
        if (kind not in (0, expected) or item.flag_bits & ~0x80E or item.volume
                or item.extract_version > 20
                or item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
            raise AcquisitionError("Unsupported ZIP entry")
        if item.is_dir():
            if item.file_size:
                raise AcquisitionError("Non-empty ZIP directory")
            continue
        # Cricsheet ships a root licence alongside README. No general text glob.
        if name == "LICENSE.txt":
            if not 0 < item.file_size <= CHUNK:
                raise AcquisitionError("Invalid ZIP licence size")
        elif key != "readme.txt" and not key.endswith(".json"):
            raise AcquisitionError("Unexpected ZIP file type")
        files.add(key)
        total += item.file_size
        if (item.file_size > limits.member_bytes or total > limits.total_bytes
                or item.file_size > limits.ratio * item.compress_size):
            raise AcquisitionError("ZIP expansion limit exceeded")
    if not any(key.endswith(".json") for key in files):
        raise AcquisitionError("ZIP contains no JSON members")
    return total


def _local_header(raw: BinaryIO, item: zipfile.ZipInfo, boundary: int) -> None:
    """Check the physical range, including an optional 32-bit data descriptor."""
    if raw.tell() != item.header_offset:
        raise AcquisitionError("Overlapping or non-contiguous ZIP entries")
    magic, version, flags, method, clock, date, crc, packed, size, names, extra = (
        struct.unpack("<4s5H3I2H", raw.read(30))
    )
    year, month, day, hour, minute, second = item.date_time
    expected = (item.CRC, item.compress_size, item.file_size)
    if (magic != b"PK\x03\x04" or flags != item.flag_bits or method != item.compress_type
            or version != item.extract_version or raw.read(names) != item.filename.encode("ascii")
            or date != ((year - 1980) << 9 | month << 5 | day)
            or clock != (hour << 11 | minute << 5 | second // 2)):
        raise AcquisitionError("Inconsistent local ZIP header")
    start = raw.seek(extra, os.SEEK_CUR)
    end = start + item.compress_size
    if end > boundary:
        raise AcquisitionError("Overlapping ZIP member")
    if flags & 8:
        if (crc, packed, size) not in ((0, 0, 0), expected):
            raise AcquisitionError("Inconsistent ZIP descriptor header")
        raw.seek(end)
        if boundary - end == 16 and raw.read(4) != b"PK\x07\x08":
            raise AcquisitionError("Invalid ZIP descriptor signature")
        if boundary - raw.tell() != 12 or struct.unpack("<III", raw.read(12)) != expected:
            raise AcquisitionError("Inconsistent ZIP descriptor")
        raw.seek(start)
    elif end != boundary or (crc, packed, size) != expected:
        raise AcquisitionError("Inconsistent ZIP size or CRC")


def _consume(raw: BinaryIO, item: zipfile.ZipInfo, stage: Path | None) -> str:
    # ZipExtFile can return the entire claimed output before the DEFLATE end marker.
    decoder = zlib.decompressobj(-15) if item.compress_type == zipfile.ZIP_DEFLATED else None
    remaining = item.compress_size
    notice = bytearray() if item.filename == "LICENSE.txt" else None
    digest = hashlib.sha256()
    count = crc = 0
    target = None
    if stage is not None and not item.is_dir():
        target = stage / item.filename
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with target.open("xb") if target else nullcontext() as output:
        while remaining:
            block = raw.read(min(CHUNK, remaining))
            if not block:
                raise AcquisitionError("Truncated ZIP member")
            remaining -= len(block)
            while block:
                if decoder:
                    limit = min(CHUNK, item.file_size - count + 1)
                    data = decoder.decompress(block, limit)
                    block = decoder.unconsumed_tail
                    if decoder.unused_data or (decoder.eof and (remaining or block)):
                        raise AcquisitionError("Trailing compressed ZIP data")
                else:
                    data, block = block, b""
                count += len(data)
                if count > item.file_size:
                    raise AcquisitionError("ZIP member exceeds declared size")
                crc = zlib.crc32(data, crc)
                digest.update(data)
                if notice is not None:
                    notice.extend(data)
                if output is not None and stage is not None:
                    check_disk(stage, len(data))
                    output.write(data)
        if decoder and not decoder.eof:
            raise AcquisitionError("Truncated DEFLATE stream")
        if count != item.file_size or crc != item.CRC:
            raise AcquisitionError("Corrupt ZIP member size or CRC")
        if notice is not None:
            text = notice.decode("utf-8-sig")
            if not text.strip() or any(ord(c) < 32 and c not in "\t\n\r\f" for c in text):
                raise AcquisitionError("Invalid ZIP licence text")
    return digest.hexdigest()


def _process(path: Path, limits: ZipLimits, stage: Path | None = None,
             workspace: Path = ROOT) -> dict[str, str]:
    digests: dict[str, str] = {}
    try:
        with path.open("rb") as raw:
            directory = _bound_directory(raw, limits)
            with zipfile.ZipFile(raw) as archive:
                total = _inspect(archive, limits)
                items = sorted(archive.infolist(), key=lambda item: item.header_offset)
            if stage is not None:
                preflight(workspace, total + len(items) * 10 * 4096)
            raw.seek(0)
            for i, item in enumerate(items):
                boundary = items[i + 1].header_offset if i + 1 < len(items) else directory
                _local_header(raw, item, boundary)
                digest = _consume(raw, item, stage)
                if not item.is_dir():
                    digests[item.filename] = digest
                raw.seek(boundary)
    except (zipfile.BadZipFile, NotImplementedError, EOFError, ValueError,
            struct.error, zlib.error) as error:
        raise AcquisitionError("Corrupt or unsupported ZIP") from error
    return digests


def validate_zip(path: Path, limits: ZipLimits = ZipLimits()) -> dict[str, str]:
    """Stream members to EOF for CRC checks and return original names and hashes."""
    return _process(path, limits)


def extract_zip(path: Path, name: str, *, workspace: Path = ROOT,
                limits: ZipLimits = ZipLimits()) -> Path:
    """Publish a new directory under ignored storage. One local writer only."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", name):
        raise AcquisitionError("Unsafe extraction destination")
    with worker_lock(workspace):
        preflight(workspace, CHUNK)
        parent = private_folder(workspace, "extracted")
        destination = parent / name
        if os.path.lexists(destination):
            raise AcquisitionError("Extraction destination already exists")
        with tempfile.TemporaryDirectory(dir=parent, prefix=".extract-") as tmp:
            stage = Path(tmp) / "members"
            stage.mkdir(mode=0o700)
            _process(path, limits, stage, workspace)
            stage.rename(destination)
        return destination


LOG = logging.getLogger(__name__)
USER_AGENT = "CricIntel/3A.2 (+https://github.com/RanjitNande/ipl-analytics-platform)"
TRANSIENT = {408, 429, 500, 502, 503, 504}


@dataclass(frozen=True)
class Policy:
    connect_timeout: float = 10
    read_timeout: float = 30
    retries: int = 2
    backoff: float = 2
    interval: float = 1
    total_timeout: float = 600

    def __post_init__(self) -> None:
        if not math.isfinite(self.total_timeout) or not 0 < self.total_timeout <= 86400:
            raise ValueError("Invalid overall deadline")
        times = (self.connect_timeout, self.read_timeout, self.backoff, self.interval)
        if not all(math.isfinite(t) and 0 < t <= 300 for t in times):
            raise ValueError("Invalid timeout or delay")
        if type(self.retries) is not int or not 0 <= self.retries <= 6:
            raise ValueError("Invalid retry limit")


def _check_time(end: float) -> None:
    if time.monotonic() >= end:
        raise AcquisitionError("Acquisition deadline exceeded")


@contextmanager
def _deadline(seconds: float) -> Iterator[float]:
    # A socket timeout resets on progress. Interrupt even a single slow header
    # or buffered read. Only the dedicated Linux main thread may own this timer.
    end = time.monotonic() + seconds
    if (threading.current_thread() is not threading.main_thread()
            or signal.getitimer(signal.ITIMER_REAL) != (0, 0)
            or signal.SIGALRM in signal.pthread_sigmask(signal.SIG_BLOCK, [])):
        raise AcquisitionError("Acquisition requires an available main-thread timer")

    def expired(signum: int, frame: object) -> None:
        raise AcquisitionError("Acquisition deadline exceeded")

    prior = signal.signal(signal.SIGALRM, expired)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield end
        _check_time(end)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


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
    details = {key: record[key] for key in keys}
    if event == "cache_hit":
        details.update(reused_at_utc=manifest.now(), attempts=0, http_status=None)
    LOG.info(json.dumps({"event": event, **details}))


def _blocks(response: http.client.HTTPResponse, chunked: bool) -> Iterator[bytes]:
    if not chunked:
        while block := response.read(CHUNK):
            yield block
        return

    # HTTPResponse.read discards chunk separators without checking them.
    # Accept only plain hex sizes, exact CRLF and an empty trailer section.
    raw = response.fp
    while True:
        line = raw.readline(19)
        if not re.fullmatch(rb"[0-9a-fA-F]{1,16}\r\n", line):
            raise AcquisitionError("Invalid HTTP chunk size or missing final chunk")
        left = int(line, 16)
        if not left:
            if raw.read(2) != b"\r\n":
                raise AcquisitionError("Invalid HTTP trailer termination")
            return
        while left:
            size = min(CHUNK, left)
            block = raw.read(size)
            if len(block) != size:
                raise http.client.IncompleteRead(b"")
            yield block
            left -= size
        if raw.read(2) != b"\r\n":
            raise AcquisitionError("Invalid HTTP chunk separator")


def _stream(response: http.client.HTTPResponse, source: Source, folder: Path,
            temp: BinaryIO, record: Record, end: float) -> None:
    if record["content_type"] != source.content_type:
        raise AcquisitionError("Unexpected content type")
    if response.getheader("Content-Encoding", "identity").lower() != "identity":
        raise AcquisitionError("Unexpected content encoding")
    if response.headers.defects or any(len(response.headers.get_all(key, [])) > 1
                                       for key in ("Content-Length", "Transfer-Encoding")):
        raise AcquisitionError("Invalid or duplicate HTTP framing headers")
    length = response.getheader("Content-Length")
    encoding = response.getheader("Transfer-Encoding", "").lower()
    if "Transfer-Encoding" in response.headers and (encoding != "chunked" or length is not None):
        raise AcquisitionError("Ambiguous HTTP framing")
    if length is not None and not re.fullmatch(r"[0-9]{1,19}", length):
        raise AcquisitionError("Invalid Content-Length")
    expected = int(length) if length is not None else None
    if expected is not None and expected > source.max_bytes:
        raise AcquisitionError("Declared size exceeds download limit")
    digest = hashlib.sha256()
    count = 0
    for block in _blocks(response, bool(encoding)):
        _check_time(end)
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

    def _request(self, source: Source, temp: BinaryIO, folder: Path, record: Record, end: float) -> None:
        url = source.source_url
        seen: set[str] = set()
        while True:
            if url in seen or len(seen) > 3:
                raise AcquisitionError("Redirect loop or limit exceeded")
            seen.add(url)
            endpoint = urlsplit(url)
            if self._next_request >= end:
                raise AcquisitionError("Acquisition deadline exceeded by request delay")
            wait = self._next_request - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            _check_time(end)
            self._next_request = time.monotonic() + self.policy.interval
            with closing(http.client.HTTPSConnection(
                endpoint.hostname, timeout=self.policy.connect_timeout,
                context=ssl.create_default_context(),
            )) as conn:
                conn.connect()
                _check_time(end)
                conn.sock.settimeout(self.policy.read_timeout)
                conn.request("GET", endpoint.path, headers={
                    "User-Agent": USER_AGENT, "Accept": source.content_type,
                    "Accept-Encoding": "identity",
                })
                with conn.getresponse() as response:
                    _check_time(end)
                    status = response.status
                    if not 100 <= status <= 599:
                        raise AcquisitionError("Invalid HTTP status")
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
                    record.update(etag=validators[0] or None, last_modified=validators[1] or None)
                    _stream(response, source, folder, temp, record, end)
                    _check_time(end)
                    return

    def _transfer(self, source: Source, objects: Path, record: Record, end: float) -> None:
        for attempt in range(self.policy.retries + 1):
            record.update(attempts=attempt + 1, final_url=None, http_status=None,
                          content_type=None, etag=None, last_modified=None, error=None)
            with tempfile.NamedTemporaryFile(dir=objects, suffix=".part") as temp:
                try:
                    self._request(source, temp, objects, record, end)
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
                _check_time(end)
                target = objects / digest
                try:
                    os.link(temp.name, target)
                except FileExistsError:
                    manifest.verify_object(target, source)
                record.update(status="success", acquired_at_utc=manifest.now(),
                              local_path=str(target.relative_to(self.workspace)))
                return

    def acquire(self, source_id: str, *, refresh: bool = False) -> Record:
        """Reuse verified bytes unless explicitly checking for a newer revision."""
        if source_id not in self.sources:
            raise AcquisitionError("Unknown source ID")
        source = self.sources[source_id]
        with worker_lock(self.workspace):
            return self._acquire(source, refresh)

    def _acquire(self, source: Source, refresh: bool) -> Record:
        record = manifest.begin(source)
        manifests = None
        publishing = False
        try:
            with _deadline(self.policy.total_timeout) as end:
                remaining = preflight(self.workspace, CHUNK * 2)
                wikidata = source.provider == "wikidata"
                manifests = private_folder(self.workspace, "manifests", wikidata=wikidata)
                objects = private_folder(self.workspace, "objects", wikidata=wikidata)
                if not refresh:
                    previous = manifest.cached(manifests, objects, source)
                    if previous is not None:
                        if source.content_type == "application/zip" and previous["sha256"]:
                            validate_zip(objects / previous["sha256"], self.limits)
                        _check_time(end)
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
                                  reused_at_utc=manifest.now(),
                                  file_size=target.stat().st_size,
                                  local_path=str(target.relative_to(self.workspace)))
                else:
                    if source.max_bytes > remaining:
                        raise AcquisitionError("Project storage budget exceeded")
                    check_disk(self.workspace, source.max_bytes + CHUNK * 2)
                    self._transfer(source, objects, record, end)
                _check_time(end)
                publishing = True
                manifest.save(manifests, record)
        except (AcquisitionError, OSError, http.client.HTTPException, ValueError,
                KeyError, TypeError, KeyboardInterrupt) as exc:
            if publishing:
                # An interrupted link may already be visible. Never write a
                # second outcome under the same ID or remove the object.
                _log("manifest_publication_uncertain", record)
                if isinstance(exc, (KeyboardInterrupt, AcquisitionError)):
                    raise
                raise AcquisitionError("Object stored but manifest publication failed") from None
            record.update(status="failed", local_path=None, acquired_at_utc=None,
                          reused_at_utc=None)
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
        _log(record["status"], record)
        return record
