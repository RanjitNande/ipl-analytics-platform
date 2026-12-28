"""Synthetic WPL-shaped examples. No production inputs or live HTTP."""

import csv
import io
import json
import runpy
import sys
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from data_collection.download import Downloader
from data_collection.inventory import HEADERS, Match, inventory, registers
from data_collection.pilot import PILOT, collect, reconcile
from data_collection.sources import ROOT, AcquisitionError
from test_download import Network, net, response, worker  # reuse isolated HTTP fixtures


def example() -> dict:
    def ball(extra: str | None = None) -> dict:
        delivery = dict(batter="A", non_striker="B", bowler="C", actual_delivery="0.1",
                        runs=dict(batter=0, extras=int(bool(extra)), total=int(bool(extra))))
        if extra:
            delivery["extras"] = {extra: 1}
        return delivery

    return {
        "meta": dict(data_version="1.3.0", created="2025-01-02", revision=1),
        "info": dict(dates=["2025-01-01"], gender="female", match_type="T20",
                     event={"name": "Women's Premier League"}, season="2024/25",
                     balls_per_over=6, overs=20, teams=["One", "Two"], venue="Ground",
                     players={"One": ["A", "B"], "Two": ["C"]},
                     registry={"people": {"A": "00000001", "B": "00000002", "C": "00000003"},
                               "venues": {"Ground": "00000004"}}),
        "innings": [{"team": "One", "overs": [{"over": 0, "deliveries": [
            ball("wides"), ball("noballs"), ball()]}]}],
    }


def csvs(tmp_path: Path) -> dict[str, Path]:
    paths = {}
    for key, header in HEADERS.items():
        path = tmp_path / (key + ".csv")
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            if key in ("people", "venues"):
                for i in ([1, 2, 3] if key == "people" else [4]):
                    writer.writerow([f"{i:08}", "Shared name", str(i)] + [""] * (len(header) - 3))
            else:
                for alias in ("One", "Two"):
                    writer.writerow(["00000001" if key == "names" else "00000004", alias])
        paths[key] = path
    return paths


def bodies(paths: dict, revision: int = 1) -> list[bytes]:
    obj = example()
    obj["meta"]["revision"] = revision
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("123.json", json.dumps(obj))
    return [response(buf.getvalue(), mime="application/zip"),
            *(response(paths[k].read_bytes()) for k in HEADERS)]


@pytest.mark.parametrize("args", [
    [], ["--execute"], ["--source", "cricsheet-all", "--execute"],
    ["--source", "cricsheet-ipl", "--execute"], ["--source", "pilot", "--refresh"],
    ["--source", "pilot", "--exec"], ["--source", "pilot", "--dry-run", "--execute"],
])
def test_cli_requires_explicit_scope(args: list[str], monkeypatch: pytest.MonkeyPatch,
                                     worker: Downloader) -> None:
    monkeypatch.setattr(sys, "argv", ["pilot", *args])
    cli = runpy.run_path(str(ROOT / "scripts/acquire_pilot.py"))
    with pytest.raises(SystemExit) as exited:
        cli["main"]()
    assert exited.value.code == 2


def test_cli_modes(worker: Downloader, monkeypatch: pytest.MonkeyPatch, net: Network) -> None:
    cli = runpy.run_path(str(ROOT / "scripts/acquire_pilot.py"))
    monkeypatch.setitem(cli["main"].__globals__, "Downloader", lambda: worker)
    args = ["pilot", "--source", "pilot"]
    monkeypatch.setattr(sys, "argv", args)
    assert cli["main"]() == 0 and not net.requests
    net.queue.extend(bodies(csvs(worker.workspace)))
    args.append("--execute")
    assert cli["main"]() == cli["main"]() == 0
    assert len(net.requests) == 5


def test_selection_drift_before_first_request(worker: Downloader, net: Network) -> None:
    worker.sources["cricsheet-wpl"] = replace(worker.sources["cricsheet-wpl"],
                                              source_url=worker.sources["cricsheet-all"].source_url)
    with pytest.raises(AcquisitionError):
        collect(worker, ["cricsheet-people", "cricsheet-wpl"], execute=True)
    assert not net.requests


@pytest.mark.parametrize("suffix", [
    b"00000001,One\n", b"00000008,Orphan\n", b",Empty\n", b"00000001\n",
    b'00000001,"unclosed', b"00000001,\xff", b"00000001,\x00\n",
])
def test_bad_csv(tmp_path: Path, suffix: bytes) -> None:
    paths = csvs(tmp_path)
    with paths["names"].open("ab") as out:
        out.write(suffix)
    with pytest.raises(AcquisitionError):
        registers(paths)


def test_register_headers_and_duplicate_master(tmp_path: Path) -> None:
    paths = csvs(tmp_path)
    masters, report = registers(paths)
    assert len(masters["people"]) == 3 and report["names"]["multiple_aliases"] == 1
    lines = paths["people"].read_bytes().splitlines(keepends=True)
    paths["people"].write_bytes(b"".join(lines + lines[1:2]))
    with pytest.raises(AcquisitionError, match="Duplicate"):
        registers(paths)
    paths["people"].write_bytes(b"identifier,name\n")
    with pytest.raises(AcquisitionError, match="header"):
        registers(paths)


@pytest.mark.parametrize("change", [
    "version", "date", "over", "runs", "extra", "participants", "wicket",
    "registry", "venue", "duplicate", "invalid_json", "label",
])
def test_invalid_match_isolated(tmp_path: Path, change: str) -> None:
    doc = example()
    over = doc["innings"][0]["overs"][0]
    ball = over["deliveries"][-1]
    if change == "version":
        doc["meta"]["data_version"] = "future"
    elif change == "date":
        doc["info"]["dates"] = ["2025-02-30"]
    elif change == "over":
        over["over"] = 3
    elif change == "runs":
        ball["runs"]["total"] = True
    elif change == "extra":
        ball["extras"] = {"wides": 1}
    elif change == "participants":
        ball["bowler"] = "B"
    elif change == "wicket":
        ball["wickets"] = [{"player_out": "A", "kind": "unrecognised"}]
    elif change == "registry":
        del doc["info"]["registry"]["people"]["A"]
    elif change == "venue":
        doc["info"]["registry"]["venues"]["Ground"] = ""
    elif change == "label":
        ball["actual_delivery"] = "0.3"
    files = {"1.json": tmp_path / "1.json"}
    files["1.json"].write_text("{" if change == "invalid_json" else json.dumps(doc))
    if change == "duplicate":
        files["sub/1.json"] = files["1.json"]
    report = inventory(files, {"people": set(), "venues": set()})
    assert len(report["rejected"]) == len(files) and not report["metrics"]
    assert report["duplicates"] == (["1"] if change == "duplicate" else [])


def test_repeat_labels_and_optional_fields(tmp_path: Path) -> None:
    doc = example()
    doc["info"]["unknown"] = {"nested": [0, False]}
    last = doc["innings"][0]["overs"][0]["deliveries"][-1]
    last["wickets"] = [{"player_out": "A", "kind": "caught", "fielders": [{"name": "C"}]}]
    path = tmp_path / "1.json"
    path.write_text(json.dumps(doc))
    result = inventory({"1.json": path}, {"people": {"00000001"}, "venues": set()})
    assert result["unknown"] == {"info.unknown": 1}
    assert result["players"]["mapped"] == 1 and result["venues"]["unresolved"] == ["00000004"]
    assert result["metrics"]["deliveries"] == 3 and result["metrics"]["legal"] == 1
    assert result["metrics"]["runs"] == 2 and result["metrics"]["wicket_events"] == 1
    match = Match("1")
    match.inspect(path.read_bytes())
    assert match.position == ("1", 0, 0, 2) and json.loads(path.read_bytes()) == doc


def test_snapshot_reconciliation(worker: Downloader, net: Network) -> None:
    paths = csvs(worker.workspace)
    net.queue.extend(bodies(paths))
    first = collect(worker, PILOT, execute=True)
    output = reconcile(worker, first)
    original = output.read_bytes()
    assert reconcile(worker, collect(worker, PILOT, execute=True)) == output
    assert len(net.requests) == 5
    with pytest.raises(AcquisitionError, match="Incomplete"):
        reconcile(worker, {})
    with pytest.raises(AcquisitionError, match="Observation"):
        reconcile(worker, {**first, "cricsheet-wpl": first["cricsheet-people"]})
    net.queue.append(response(status=403))
    with pytest.raises(AcquisitionError, match="403"):
        collect(worker, PILOT, execute=True, refresh=True)
    assert reconcile(worker, first).read_bytes() == original
    net.queue.extend(bodies(paths, 2))
    second = reconcile(worker, collect(worker, PILOT, execute=True, refresh=True))
    assert json.loads(second.read_bytes())["coverage"]["revisions"] == {"2": 1}
    assert second != output and output.read_bytes() == original
    assert len(list((worker.workspace / "data/downloads/objects").iterdir())) == 6


def test_reject_changed_extraction(worker: Downloader, net: Network) -> None:
    net.queue.extend(bodies(csvs(worker.workspace)))
    records = collect(worker, PILOT, execute=True)
    reconcile(worker, records)
    member, = worker.workspace.glob("data/downloads/extracted/*/123.json")
    member.unlink()
    member.symlink_to(worker.workspace / "people.csv")
    with pytest.raises(AcquisitionError, match="Linked"):
        reconcile(worker, records)


def test_tighter_limits_on_existing_pilot(worker: Downloader, net: Network) -> None:
    net.queue.extend(bodies(csvs(worker.workspace)))
    records = collect(worker, PILOT, execute=True)
    reconcile(worker, records)
    worker.limits = replace(worker.limits, member_bytes=1)
    with pytest.raises(AcquisitionError, match="expansion"):
        reconcile(worker, records)


def chase(target: int, overs: int, *, super_over: bool = False) -> dict:
    ball = dict(batter="C", non_striker="D", bowler="A", actual_delivery="0.1",
                runs=dict(batter=1, extras=0, total=1))
    return dict(team="Two", super_over=super_over, target=dict(runs=target, overs=overs),
                overs=[dict(over=0, deliveries=[ball])])


@pytest.mark.parametrize("target,changed", [(13, 0), (3, 1)])
def test_penalties_affect_target_comparison_only(target: int, changed: int) -> None:
    doc = example()
    doc["info"]["players"]["Two"].append("D")
    doc["info"]["registry"]["people"]["D"] = "00000004"
    doc["innings"][0]["penalty_runs"] = {"pre": 5, "post": 5}
    doc["innings"].append(chase(target, 20))
    metrics = Match("1").inspect(json.dumps(doc).encode())["metrics"]
    assert metrics["runs"] == 3 and metrics["innings_penalty"] == 10
    assert metrics.get("changed_target_candidates", 0) == changed


@pytest.mark.parametrize("target,changed", [(5, 0), (3, 1)])
def test_super_over_target_uses_its_own_pair(target: int, changed: int) -> None:
    doc = example()
    doc["info"]["players"]["Two"].append("D")
    doc["info"]["registry"]["people"]["D"] = "00000004"
    tied = chase(3, 20)
    tied["overs"][0]["deliveries"][0]["runs"].update(batter=2, total=2)
    first = example()["innings"][0]
    first["super_over"] = True
    first["overs"][0]["deliveries"][-1]["runs"].update(batter=2, total=2)
    doc["innings"].extend([tied, first, chase(target, 1, super_over=True)])
    metrics = Match("1").inspect(json.dumps(doc).encode())["metrics"]
    assert metrics["regular.runs"] == 4 and metrics["super.runs"] == 5
    assert metrics.get("changed_target_candidates", 0) == changed


def test_wide_after_completed_over_requires_review() -> None:
    doc = example()
    over = doc["innings"][0]["overs"][0]
    wide, _, legal = over["deliveries"]
    over["deliveries"] = [dict(legal, actual_delivery=f"0.{i}") for i in range(1, 7)]
    over["deliveries"].append(dict(wide, actual_delivery="0.7"))
    with pytest.raises(AcquisitionError, match="over"):
        Match("1").inspect(json.dumps(doc).encode())
