"""Only synthetic ZIPs under pytest's temporary directory."""

import hashlib
import stat
import struct
import zipfile
import zlib
from pathlib import Path

import pytest

from data_collection import storage
from data_collection.archives import ZipLimits, extract_zip, validate_zip
from data_collection.sources import AcquisitionError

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
    assert not list((workspace / "data/downloads/extracted").iterdir())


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
    assert not list((workspace / "data/downloads/extracted").iterdir())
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
    assert not (workspace / "downloads").exists()


def test_underreported_size_with_matching_prefix_crc(tmp_path: Path) -> None:
    path = build(tmp_path / "sample", "file.json", compress=8)
    payload = bytearray(path.read_bytes())
    index = payload.index(b"PK\x01\x02")
    struct.pack_into("<I", payload, index + 16, zlib.crc32(RAW[:2]))
    struct.pack_into("<I", payload, index + 24, 2)
    path.write_bytes(payload)
    with pytest.raises(AcquisitionError):
        validate_zip(path)


@pytest.mark.parametrize("change", ["truncated", "trailing", "local_crc", "method"])
def test_stream_integrity(tmp_path: Path, change: str) -> None:
    path = build(tmp_path / "sample", "a.json", compress=8)
    data = bytearray(path.read_bytes())
    start = 30 + len("a.json")
    end = data.index(b"PK\x01\x02")
    if change in ("truncated", "trailing"):
        payload = data[start:end]
        if change == "truncated":
            encoder = zlib.compressobj(wbits=-15)
            payload = encoder.compress(RAW) + encoder.flush(zlib.Z_SYNC_FLUSH)
            payload += encoder.flush()[:-1]
            decoder = zlib.decompressobj(-15)
            decoded = decoder.decompress(payload, len(RAW) + 1)
            assert decoded == RAW and not decoder.eof
            assert zlib.crc32(decoded) == struct.unpack_from("<I", data, 14)[0]
        else:
            payload += b"x"
        data[start:end] = payload
        end = start + len(payload)
        struct.pack_into("<I", data, 18, len(payload))
        struct.pack_into("<I", data, end + 20, len(payload))
        struct.pack_into("<I", data, len(data) - 6, end)
    elif change == "local_crc":
        data[14] ^= 1
    else:
        data[8] = 0
    path.write_bytes(data)
    reason = {"truncated": "Truncated DEFLATE", "trailing": "Trailing compressed"}
    with pytest.raises(AcquisitionError, match=reason.get(change, "Inconsistent")):
        validate_zip(path)


def test_descriptor_and_large_stream(workspace: Path) -> None:
    import io

    class Pipe(io.BytesIO):
        def seekable(self) -> bool:
            return False

        def seek(self, *args: int) -> int:
            raise io.UnsupportedOperation

    buf = Pipe()
    data = bytes(range(256)) * 600
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("stored.json", data)
        archive.writestr("compressed.json", data, compress_type=8)
    path = workspace / "stream"
    path.write_bytes(buf.getvalue())
    target = extract_zip(path, "ok", workspace=workspace, limits=ZipLimits(ratio=500))
    assert (target / "stored.json").read_bytes() == data
    assert (target / "compressed.json").read_bytes() == data
    corrupt = bytearray(buf.getvalue())
    corrupt[corrupt.index(b"PK\x07\x08") + 4] ^= 1
    path.write_bytes(corrupt)
    with pytest.raises(AcquisitionError, match="descriptor"):
        validate_zip(path, ZipLimits(ratio=500))


def test_overlapping_entries(tmp_path: Path) -> None:
    path = build(tmp_path / "sample", "a.json", "b.json")
    data = bytearray(path.read_bytes())
    index = data.index(b"PK\x01\x02")
    for offset in (18, 22, index + 20, index + 24):
        struct.pack_into("<I", data, offset, len(RAW) + 1)
    path.write_bytes(data)
    with pytest.raises(AcquisitionError, match="Overlapping"):
        validate_zip(path)


@pytest.mark.parametrize("name,body", [
    ("LICENSE.txt", b"synthetic notice"), ("sub/LICENSE.txt", b"text"),
    ("LICENSE.txt", b"\x00binary"), ("LICENSE.txt", b"x" * 65537),
    ("LICENSE.txt", b"\xff"), ("LICENSE.exe", b"text"),
])
def test_bounded_root_license(tmp_path: Path, name: str, body: bytes) -> None:
    path = tmp_path / "test"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("123.json", RAW)
        archive.writestr(name, body)
    if body == b"synthetic notice":
        assert validate_zip(path)[name] == hashlib.sha256(body).hexdigest()
    else:
        with pytest.raises(AcquisitionError):
            validate_zip(path)
