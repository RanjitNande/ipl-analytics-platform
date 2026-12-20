"""Exercise the setup command in a disposable checkout without installing anything."""

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "fixture-1-test.conda"
CONTENT = b"isolated setup test fixture"


def write_manifest(root: Path) -> None:
    lock = (root / "conda-linux-64.lock").read_bytes()
    (root / "conda-linux-64.sha256").write_text(
        f"{hashlib.sha256(lock).hexdigest()}  conda-linux-64.lock\n"
        f"{hashlib.sha256(CONTENT).hexdigest()}  {ARCHIVE}\n"
    )


@pytest.fixture
def checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy(ROOT / "scripts/setup_environment.sh", scripts)
    shutil.copy(ROOT / "environment.yml", tmp_path)
    # Tiny synthetic input. The stand-in below never extracts or installs it.
    cache = tmp_path / ".conda/pkgs"
    cache.mkdir(parents=True)
    (cache / ARCHIVE).write_bytes(CONTENT)
    (tmp_path / "conda-linux-64.lock").write_text(
        f"@EXPLICIT\nhttps://conda.anaconda.org/conda-forge/noarch/{ARCHIVE}#"
        f"{hashlib.md5(CONTENT, usedforsecurity=False).hexdigest()}\n"
    )
    write_manifest(tmp_path)
    # Do not depend on free space in /tmp or call a developer's actual Conda.
    for name, body in {
        "df": "echo 'disk 0 0 30000000 0% /'",
        "curl": "touch network-called; exit 43",
        "conda": 'printf "%s\\n" "$@" > arguments; exit 42',
    }.items():
        tool = scripts / name
        tool.write_text(f"#!/bin/sh\n{body}\n")
        tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{scripts}:{os.environ['PATH']}")
    return tmp_path


def run_setup(checkout: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [checkout / "scripts/setup_environment.sh"], capture_output=True, text=True
    )


def test_create_uses_only_conda_forge(checkout: Path) -> None:
    result = run_setup(checkout)
    assert result.returncode == 42, result.stderr
    args = (checkout / "arguments").read_text().splitlines()
    assert "--override-channels" in args
    assert "--offline" in args
    assert args[args.index("--channel") + 1] == "https://conda.anaconda.org/conda-forge"
    assert args[args.index("--file") + 1] == "conda-linux-64.lock"


@pytest.mark.parametrize("origin", [
    "http://conda.anaconda.org/",
    "https://conda.anaconda.org.invalid/",
    "https://name@conda.anaconda.org/",
    "https://conda.anaconda.org/../",
    "https://conda.anaconda.org/%2e/",
])
def test_unapproved_lock_url_stops_before_create(checkout: Path, origin: str) -> None:
    lock = checkout / "conda-linux-64.lock"
    lock.write_text(lock.read_text().replace("https://conda.anaconda.org/", origin, 1))
    write_manifest(checkout)  # Exercise origin validation independently of lock drift.
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "explicit HTTPS conda-forge lock" in result.stderr
    assert not (checkout / "arguments").exists()
    assert not (checkout / "network-called").exists()


def test_linked_prefix_is_rejected(checkout: Path) -> None:
    prefix = checkout / ".conda/cricintel"
    prefix.symlink_to(ROOT / ".conda/cricintel")
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "linked Conda directory" in result.stderr
    assert prefix.is_symlink()


def test_linked_lock_is_rejected(checkout: Path) -> None:
    lock = checkout / "conda-linux-64.lock"
    lock.rename(checkout / "copy")
    lock.symlink_to(checkout / "copy")
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "regular project file" in result.stderr
    assert not (checkout / "arguments").exists()


@pytest.mark.parametrize("problem", ["history missing", "history linked", "python outside"])
def test_reject_incomplete_or_external_runtime(checkout: Path, problem: str) -> None:
    prefix = checkout / ".conda/cricintel"
    (prefix / "bin").mkdir(parents=True)
    (prefix / "conda-meta").mkdir()
    history = prefix / "conda-meta/history"
    python = prefix / "bin/python"
    # A harmless stand-in would record its arguments if executed.
    stand_in = checkout / "scripts/conda"
    if problem == "python outside":
        history.touch()
        python.symlink_to(stand_in)
    else:
        shutil.copy(stand_in, python)
        if problem == "history linked":
            history.symlink_to(checkout / "environment.yml")
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "Incomplete Conda" in result.stderr or "interpreter inside" in result.stderr
    assert not (checkout / "arguments").exists()
    assert python.exists()


@pytest.mark.parametrize("problem", ["lock", "filename", "digest", "archive", "symlink"])
def test_integrity_failure_stops_before_install(checkout: Path, problem: str) -> None:
    lock = checkout / "conda-linux-64.lock"
    hashes = checkout / "conda-linux-64.sha256"
    archive = checkout / ".conda/pkgs" / ARCHIVE
    if problem == "lock":
        lock.write_text(lock.read_text() + lock.read_text().splitlines()[-1] + "\n")
    elif problem == "filename":
        hashes.write_text(hashes.read_text().replace(ARCHIVE, "other.conda"))
    elif problem == "digest":
        valid = hashlib.sha256(CONTENT).hexdigest()
        hashes.write_text(hashes.read_text().replace(valid, "0" * 64))
    elif problem == "archive":
        archive.write_bytes(b"damaged test fixture")
    else:
        archive.rename(checkout / "copy")
        archive.symlink_to(checkout / "copy")
    result = run_setup(checkout)
    assert result.returncode == 1
    assert not (checkout / "arguments").exists()
    assert not (checkout / "network-called").exists()
    assert not list((checkout / ".conda").glob("install.*"))


def test_download_failure_is_not_installed(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CONDA_OFFLINE", raising=False)
    archive = checkout / ".conda/pkgs" / ARCHIVE
    archive.rename(checkout / "unused")
    result = run_setup(checkout)
    assert result.returncode == 43  # curl stand-in, no outbound connection
    assert (checkout / "network-called").exists()
    assert not archive.exists()
    assert not (checkout / "arguments").exists()


def test_offline_cache_miss_never_downloads(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CONDA_OFFLINE", "true")
    (checkout / ".conda/pkgs" / ARCHIVE).rename(checkout / "unused")
    result = run_setup(checkout)
    assert "Offline archive missing" in result.stderr
    assert result.returncode == 1
    assert not (checkout / "network-called").exists()
    assert not (checkout / "arguments").exists()


def test_preserve_native_disk_reserve(checkout: Path) -> None:
    (checkout / "scripts/df").write_text("#!/bin/sh\necho 'disk 0 0 20971520 0% /'\n")
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "21 GiB free" in result.stderr
    assert not (checkout / "arguments").exists()
    assert not (checkout / "network-called").exists()
