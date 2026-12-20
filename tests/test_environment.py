"""Smoke tests for the pinned Linux development environment."""

import json
import os
import platform
import ssl
import sys
from importlib.metadata import version
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / ".conda" / "cricintel"


def test_project_interpreter_and_dependencies() -> None:
    assert Path(sys.prefix).resolve() == PREFIX.resolve()
    assert Path(pytest.__file__).resolve().is_relative_to(PREFIX.resolve())
    pins = (ROOT / "environment.yml").read_text().splitlines()
    assert f"  - python={platform.python_version()}" in pins
    for package in ("pip", "pytest"):
        assert f"  - {package}={version(package)}" in pins


def test_installed_builds_match_lock() -> None:
    lines = (ROOT / "conda-linux-64.lock").read_text().splitlines()
    expected = lines[lines.index("@EXPLICIT") + 1 :]
    installed = []
    for path in (PREFIX / "conda-meta").glob("*.json"):
        record = json.loads(path.read_text())
        installed.append(f"{record['url']}#{record['md5']}")
    assert sorted(installed) == sorted(expected)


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
    with urlopen(Request(url, method="HEAD"), timeout=15) as response:
        assert response.url.startswith("https://")
        assert response.status == 200
