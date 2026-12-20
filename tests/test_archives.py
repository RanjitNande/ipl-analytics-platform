"""Only synthetic ZIPs under pytest's temporary directory."""

import hashlib
import stat
import struct
import zipfile
import zlib
from pathlib import Path

import pytest

from ingestion import storage
from ingestion.archives import ZipLimits, extract_zip, validate_zip
from ingestion.sources import AcquisitionError

RAW = b'{"unknown":[{"nested":[1,null]}]}\n'


def build(path: Path, *names: str | zipfile.ZipInfo, compress: int = 0) -> Path:
    with zipfile.ZipFile(path, "w", compression=compress) as archive:
        for name in names:
            archive.writestr(name, RAW)
    return path


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # The test filesystem can be a small tmpfs.
    monkeypatch.setattr(storage, "RESERVE", 0)
    monkeypatch.setattr(storage, "available_memory", lambda: 3 * storage.GIB)
    return tmp_path


def test_preserves_bytes_and_existing_files(workspace: Path) -> None:
    path = build(workspace / "sample", "README.txt", "sub/a.json", compress=8)
    assert validate_zip(path)["sub/a.json"] == hashlib.sha256(RAW).hexdigest()
    target = extract_zip(path, "run", workspace=workspace)
    assert (target / "sub/a.json").read_bytes() == RAW
    with pytest.raises(AcquisitionError, match="exists"):
        extract_zip(path, "run", workspace=workspace)
    assert (target / "README.txt").read_bytes() == RAW


@pytest.mark.parametrize("name", [
    "../a.json", "d/../../a.json", "/abs.json", "C:/file.json", r"a\b.json",
    "d//a.json", "./a.json", "d/./a.json", "run.sh", "extra.zip", "unknown.txt",
])
def test_unsafe_names(workspace: Path, name: str) -> None:
    path = build(workspace / "sample", "ok.json", name)
    with pytest.raises(AcquisitionError):
        extract_zip(path, "run", workspace=workspace)
    assert not list((workspace / "data/acquisition/extracted").iterdir())


@pytest.mark.parametrize("names", [
    ("one.json", "ONE.json"), ("a.json", "a.json/b.json"), ("a.json/b.json", "a.json")
])
def test_duplicates_and_conflicts(tmp_path: Path, names: tuple[str, str]) -> None:
    with pytest.raises(AcquisitionError, match="conflicting"):
        validate_zip(build(tmp_path / "sample", *names))


@pytest.mark.parametrize("mode", [stat.S_IFLNK, stat.S_IFIFO, stat.S_IFCHR])
def test_special_entries(tmp_path: Path, mode: int) -> None:
    item = zipfile.ZipInfo("special.json")
    item.external_attr = mode << 16
    with pytest.raises(AcquisitionError, match="entry"):
        validate_zip(build(tmp_path / "sample", item))


@pytest.mark.parametrize("limits", [
    ZipLimits(members=1), ZipLimits(directory_bytes=8),
    ZipLimits(member_bytes=10), ZipLimits(total_bytes=len(RAW)),
])
def test_size_limits(tmp_path: Path, limits: ZipLimits) -> None:
    with pytest.raises(AcquisitionError, match="limit"):
        validate_zip(build(tmp_path / "sample", "a.json", "b.json"), limits)


def test_ratio(tmp_path: Path) -> None:
    path = tmp_path / "sample"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("padded.json", b" " * 10000)
    with pytest.raises(AcquisitionError, match="expansion"):
        validate_zip(path, ZipLimits(ratio=5))


def test_corruption_during_extraction_cleans_stage(workspace: Path) -> None:
    path = build(workspace / "sample", "first.json", "second.json")
    payload = bytearray(path.read_bytes())
    payload[payload.rindex(RAW)] ^= 1
    path.write_bytes(payload)
    with pytest.raises(AcquisitionError, match="Corrupt"):
        extract_zip(path, "run", workspace=workspace)
    assert not list((workspace / "data/acquisition/extracted").iterdir())
    path.write_bytes(payload[:-22])
    with pytest.raises(AcquisitionError):
        validate_zip(path)


def test_destination_and_parent_symlink(workspace: Path) -> None:
    path = build(workspace / "sample", "first.json")
    with pytest.raises(AcquisitionError, match="destination"):
        extract_zip(path, "../outside", workspace=workspace)
    (workspace / "data").symlink_to(workspace)
    with pytest.raises(AcquisitionError, match="directory"):
        extract_zip(path, "run", workspace=workspace)
    assert not (workspace / "acquisition").exists()


def test_underreported_size_with_matching_prefix_crc(tmp_path: Path) -> None:
    path = build(tmp_path / "sample", "file.json", compress=8)
    payload = bytearray(path.read_bytes())
    index = payload.index(b"PK\x01\x02")
    struct.pack_into("<I", payload, index + 16, zlib.crc32(RAW[:2]))
    struct.pack_into("<I", payload, index + 24, 2)
    path.write_bytes(payload)
    with pytest.raises(AcquisitionError):
        validate_zip(path)
