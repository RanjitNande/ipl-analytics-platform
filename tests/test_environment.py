"""Smoke tests for the pinned Linux development environment."""

import hashlib
import json
import os
import platform
import ssl
import sys
from contextlib import closing
from http.client import HTTPSConnection
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

import pytest


ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / ".conda" / "cricintel"


def test_project_interpreter_and_dependencies() -> None:
    assert Path(sys.prefix).resolve() == PREFIX.resolve()
    assert Path(pytest.__file__).resolve().is_relative_to(PREFIX.resolve())
    # The manifest uses a flat list of exact pins. Check the whole list so an
    # extra or duplicate dependency cannot pass against a stale lock.
    manifest = (ROOT / "environment.yml").read_text().splitlines()
    dependencies = manifest[manifest.index("dependencies:") + 1 :]
    pins = [line.split("#", 1)[0].strip() for line in dependencies]
    assert sorted(filter(None, pins)) == [
        f"- pip={version('pip')}",
        f"- pytest={version('pytest')}",
        f"- python={platform.python_version()}",
    ]


def test_installed_builds_match_lock() -> None:
    lines = (ROOT / "conda-linux-64.lock").read_text().splitlines()
    expected = lines[lines.index("@EXPLICIT") + 1 :]
    installed = []
    for path in (PREFIX / "conda-meta").glob("*.json"):
        record = json.loads(path.read_text())
        installed.append(f"{record['url']}#{record['md5']}")
    assert sorted(installed) == sorted(expected)


def test_integrity_manifest_and_cached_archives() -> None:
    lock = ROOT / "conda-linux-64.lock"
    lines = (ROOT / "conda-linux-64.sha256").read_text().splitlines()
    assert lines[0] == f"{hashlib.sha256(lock.read_bytes()).hexdigest()}  {lock.name}"
    specs = lock.read_text().split("@EXPLICIT\n")[1].splitlines()
    names = [Path(urlsplit(spec).path).name for spec in specs]
    assert len(names) == len(set(names)) == 34
    for name, line in zip(names, lines[1:], strict=True):
        digest, filename = line.split("  ")
        assert filename == name
        archive = ROOT / ".conda/pkgs" / name
        assert not archive.is_symlink()
        if archive.exists():  # Existing installations can outlive the download cache.
            assert archive.is_file()
            with archive.open("rb") as source:
                assert hashlib.file_digest(source, "sha256").hexdigest() == digest, name


def test_local_compressed_file_round_trip(tmp_path: Path) -> None:
    archive = tmp_path / "smoke.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as output:
        output.writestr("check.txt", "CricIntel")
    with ZipFile(archive) as source:
        assert source.read("check.txt") == b"CricIntel"


def test_runtime_has_trusted_certificates() -> None:
    context = ssl.create_default_context()
    assert context.check_hostname
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.get_ca_certs()


@pytest.mark.skipif(
    os.getenv("CRICINTEL_TEST_HTTPS") != "1", reason="optional network check"
)
@pytest.mark.parametrize(
    "url", ["https://cricsheet.org/downloads/", "https://pypi.org/simple/pytest/"]
)
def test_public_endpoint_headers(url: str) -> None:
    # A redirect can change HEAD into GET. Require a direct HTTPS response.
    endpoint = urlsplit(url)
    assert endpoint.scheme == "https" and endpoint.hostname
    with closing(HTTPSConnection(endpoint.hostname, timeout=15)) as connection:
        connection.request("HEAD", endpoint.path)
        with connection.getresponse() as response:
            assert response.status == 200
