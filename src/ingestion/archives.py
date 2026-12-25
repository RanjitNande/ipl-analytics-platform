"""Validate bounded, conventional ZIPs before exposing any extracted content."""

import hashlib
import os
import re
import stat
import struct
import tempfile
import zipfile
import zlib
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from .sources import ROOT, AcquisitionError
from .storage import CHUNK, GIB, check_disk, preflight, private_folder, worker_lock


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
