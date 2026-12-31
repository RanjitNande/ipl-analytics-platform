"""Regression checks for the grouped commands and their offline defaults."""

import json
import subprocess
import sys

import pytest

import cli
from common.security import AcquisitionError
from data_collection.manifest import ROOT


@pytest.mark.parametrize("command", [
    "collect matches years", "collect players", "collect stadiums", "collect photos review",
    "process bronze", "process bronze catalogue", "verify",
])
def test_standalone_help(command, tmp_path):
    script, *args = command.split()
    result = subprocess.run(
        [sys.executable, "-IB", ROOT / f"scripts/{script}.py", *args, "--help"],
        cwd=tmp_path, check=True, capture_output=True, text=True,
    )
    assert f"usage: {command.replace(script, script + '.py', 1)}" in result.stdout
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("command", [
    "collect matches history --exec", "collect matches years --execute --verify",
    "collect matches wikidata --exe", "collect players --pilot --build",
    "collect photos review --after abc", "collect photos review --jerseys --batch check_category",
    "process bronze catalogue read", "process bronze catalogue list anything",
    "process bronze --verify paths apply", "process bronze --verify previews --apply",
    "verify bronze --build", "verify all --execute",
])
def test_reject_ambiguous_or_unsafe_modes(command, monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "Downloader", lambda **kwargs: pytest.fail("unexpected transfer"))
    script, *args = command.split()
    with pytest.raises(SystemExit) as error:
        cli.main(script, args)
    assert error.value.code == 2
    assert not list(tmp_path.iterdir())


def test_bronze_command_equivalence(release, capsys, monkeypatch):
    root, _ = release
    monkeypatch.setattr(cli, "ROOT", root)
    expected = cli.processing.run(root, False)
    capsys.readouterr()
    for command, args in (("process", ["bronze", "--verify"]), ("verify", ["bronze"])):
        assert cli.main(command, args) == 0
        assert json.loads(capsys.readouterr().out) == expected


def test_stop_on_first_verification_error(monkeypatch, capsys):
    def reject(action):
        assert action == "verify"
        raise OSError("private path")

    monkeypatch.setattr(cli.migrate, "run", reject)
    monkeypatch.setattr(cli, "Downloader", lambda: pytest.fail("continued after failure"))
    assert cli.main("verify", ["all"]) == 1
    error = capsys.readouterr().err
    assert "OSError" in error and "private path" not in error


def test_wikidata_policy_and_redaction(monkeypatch, capsys):
    def check(job, *, execute):
        assert not execute
        assert (job.policy.interval, job.policy.retries, job.policy.total_timeout) == (3, 1, 90)
        raise AcquisitionError("private evidence")

    monkeypatch.setattr(cli.wikidata, "run", check)
    assert cli.main("collect", ["matches", "wikidata"]) == 1
    assert "private evidence" not in capsys.readouterr().err
