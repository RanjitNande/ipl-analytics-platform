"""Exercise the setup command in a disposable checkout without installing anything."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy(ROOT / "scripts/setup_environment.sh", scripts)
    shutil.copy(ROOT / "conda-linux-64.lock", tmp_path)
    # Do not depend on free space in /tmp or call a developer's actual Conda.
    for name, body in {
        "df": "echo 'disk 0 0 10000000 0% /'",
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
    assert args[args.index("--channel") + 1] == "https://conda.anaconda.org/conda-forge"
    assert args[args.index("--file") + 1] == "conda-linux-64.lock"


def test_unapproved_lock_url_stops_before_create(checkout: Path) -> None:
    lock = checkout / "conda-linux-64.lock"
    lock.write_text(lock.read_text().replace("https://", "http://", 1))
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "explicit HTTPS conda-forge lock" in result.stderr
    assert not (checkout / "arguments").exists()


def test_linked_prefix_is_rejected(checkout: Path) -> None:
    prefix = checkout / ".conda/cricintel"
    prefix.parent.mkdir()
    prefix.symlink_to(ROOT / ".conda/cricintel")
    result = run_setup(checkout)
    assert result.returncode == 1
    assert "linked Conda directory" in result.stderr
    assert prefix.is_symlink()
