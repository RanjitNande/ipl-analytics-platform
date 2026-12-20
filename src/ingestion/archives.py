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
from copy import copy
from dataclasses import dataclass
from pathlib import Path

from .sources import ROOT, AcquisitionError
from .storage import CHUNK, GIB, check_disk, preflight, private_folder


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


def _bound_directory(path: Path, limits: ZipLimits) -> None:
    # ZipFile allocates its index up front. Bound metadata before constructing it,
    # including a forged low entry count. Only simple single-disk ZIPs are needed.
    with path.open("rb") as raw:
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
        if (kind not in (0, expected) or item.flag_bits & 1
                or item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
            raise AcquisitionError("Unsupported ZIP entry")
        if item.is_dir():
            if item.file_size:
                raise AcquisitionError("Non-empty ZIP directory")
            continue
        if key != "readme.txt" and not key.endswith(".json"):
            raise AcquisitionError("Unexpected ZIP file type")
        files.add(key)
        total += item.file_size
        if (item.file_size > limits.member_bytes or total > limits.total_bytes
                or item.file_size > limits.ratio * item.compress_size):
            raise AcquisitionError("ZIP expansion limit exceeded")
    if not any(key.endswith(".json") for key in files):
        raise AcquisitionError("ZIP contains no JSON members")
    return total


def _process(path: Path, limits: ZipLimits, stage: Path | None = None,
             workspace: Path = ROOT) -> dict[str, str]:
    digests: dict[str, str] = {}
    try:
        _bound_directory(path, limits)
        with zipfile.ZipFile(path) as archive:
            total = _inspect(archive, limits)
            if stage is not None:
                # Include filesystem blocks and implicit parent directories.
                preflight(workspace, total + len(archive.filelist) * 10 * 4096)
            for item in archive.infolist():
                # ZipExtFile clips output to the declared length before CRC checks.
                # Probe one byte further so a valid prefix cannot hide extra data.
                probe = copy(item)
                probe.file_size += 1
                with archive.open(probe) as member:
                    if item.is_dir():
                        if member.read(1):
                            raise AcquisitionError("Non-empty ZIP directory")
                        continue
                    digest = hashlib.sha256()
                    count = 0
                    target = None
                    if stage is not None:
                        target = stage / item.filename
                        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    with target.open("xb") if target else nullcontext() as output:
                        while block := member.read(CHUNK):
                            count += len(block)
                            if count > item.file_size:
                                raise AcquisitionError("ZIP member exceeds declared size")
                            digest.update(block)
                            if output is not None and stage is not None:
                                check_disk(stage, len(block))
                                output.write(block)
                    if count != item.file_size:
                        raise AcquisitionError("Truncated ZIP member")
                    digests[item.filename] = digest.hexdigest()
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
    preflight(workspace, CHUNK)
    parent = private_folder(workspace, "extracted")
    destination = parent / name
    if os.path.lexists(destination):
        raise AcquisitionError("Extraction destination already exists")
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        stage = Path(tmp) / "members"
        stage.mkdir(mode=0o700)
        _process(path, limits, stage, workspace)
        stage.rename(destination)
    return destination
