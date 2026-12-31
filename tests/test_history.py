"""Synthetic historical records only, with simulated HTTP and isolated Bronze storage."""

import copy
import io
import json
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from data_collection import history, storage
from data_collection.bronze import catalogue, verify_files
from data_collection.download import Downloader
from data_collection.formats import delivery_id, inspect_match
from data_collection.history import match_location, run, select
from data_collection.inventory import registers
from data_collection.pilot import PILOT, collect, reconcile
from data_collection.sources import AcquisitionError
from test_download import Network, net, response, worker
from test_pilot import bodies, csvs, example

MASTERS = {"people": {"00000001", "00000002", "00000003"}, "venues": {"00000004"}}


def game(kind: str = "Test") -> dict:
    doc = example()
    info = doc["info"]
    info.update(match_type=kind, team_type="international", season="2000/2001",
                dates=["2001-12-30", "2001-12-31"], gender="male")
    del info["event"]
    if kind in ("Test", "MDM"):
        del info["overs"]
    if kind in ("ODI", "ODM"):
        info["overs"] = 50
    if kind in ("ODM", "MDM"):
        info["team_type"] = "club"
    return doc


def inspect(doc: dict) -> dict:
    return inspect_match(json.dumps(doc).encode(), "51", MASTERS)


@pytest.mark.parametrize("kind,category", [
    ("Test", "international/test"), ("MDM", "domestic/multi_day"),
    ("ODI", "international/odi"), ("ODM", "domestic/one_day"),
    ("T20", "international/t20"), ("IT20", "international/t20i"),
])
def test_format_paths(kind: str, category: str) -> None:
    doc = game(kind)
    row = inspect(doc)
    assert row["status"] == "valid" and row["season"] == "2000/2001"
    assert str(match_location(row)) == category + "/men/2001/one_vs_two_2001-12-30_51.json"
    assert row["metrics"]["deliveries"] == 3 and row["metrics"]["legal"] == 1
    assert row["scheduled_overs"] == doc["info"].get("overs")


def hundred(gender: str = "female") -> dict:
    doc = game("T20")
    doc["info"].update(gender=gender, team_type="club", balls_per_over=5,
                       event=dict(name="The Hundred"), season=2025)
    return doc


@pytest.mark.parametrize("balls", [5, 6, 8])
def test_variable_sets_and_miscounts(balls: int) -> None:
    doc = hundred() if balls == 5 else game()
    doc["info"]["balls_per_over"] = balls
    inn = doc["innings"][0]
    over = inn["overs"][0]
    for i in range(2, balls + 1):
        over["deliveries"].append(dict(over["deliveries"][-1], actual_delivery=f"0.{i}"))
    inn["overs"].append(dict(over=1, deliveries=[dict(over["deliveries"][-1], actual_delivery="1.1")]))
    row = inspect(doc)
    assert row["status"] == "valid" and row["metrics"]["legal"] == balls + 1
    if balls == 5:
        assert str(match_location(row)).startswith("leagues/the_hundred/women/")
        assert match_location(row) != match_location(inspect(hundred("male")))
    over["deliveries"].pop()
    assert "over_length" in inspect(doc)["warnings"]
    inn["miscounted_overs"] = {"0": {"balls": balls - 1}}
    assert inspect(doc)["warnings"] == ["recorded_miscount"]


def test_multi_innings_declaration_forfeiture_and_penalties() -> None:
    doc = game("MDM")
    first = doc["innings"][0]
    first.update(declared=True, penalty_runs=dict(pre=5, post=5))
    doc["innings"].extend([dict(team="Two", forfeited=True), copy.deepcopy(first),
                           dict(team="Two", overs=[], target=dict(runs=200))])
    row = inspect(doc)
    assert row["warnings"] == ["empty_innings"]
    counts = row["metrics"]
    assert (counts["innings"], counts["declared"], counts["forfeited"]) == (4, 2, 1)
    assert counts["runs"] == 4 and counts["innings_penalties"] == 20


def test_rain_targets_super_overs_replacements_and_unknowns() -> None:
    doc = game("IT20")
    first = doc["innings"][0]
    ball = first["overs"][0]["deliveries"][-1]
    ball.update(review={"batter": "A", "by": "One", "decision": "upheld"}, unknown=[{"untouched": True}],
                replacements={"match": [{"in": "D", "out": "A"}]},
                wickets=[dict(kind="caught", player_out="B", fielders=[{"name": "C"}])])
    doc["info"].update(outcome=dict(method="D/L", winner="One"), supersubs={"One": "A"})
    first.update(target=dict(overs=9.2, runs=94), powerplays=[{"type": "mandatory", "from": 0.1, "to": 3}])
    doc["innings"].extend([dict(first, super_over=True) for _ in range(4)])
    row = inspect(doc)
    assert row["warnings"] == ["adjusted_result", "missing_person_id"]
    assert row["metrics"]["super_over"] == 4 and row["metrics"]["targets"] == 5
    assert row["metrics"]["replacements"] == row["metrics"]["wickets"] == 5
    assert len({delivery_id("51", 1, 0, 0, i) for i in range(3)}) == 3
    assert delivery_id("51", 2, 1, 0, 1) == "cricsheet:51:2:1:0:1"


def test_missing_enrichment_and_no_result() -> None:
    doc = game("ODI")
    doc["innings"] = []
    doc["info"].update(outcome=dict(result="no result"), registry={})
    row = inspect(doc)
    assert row["status"] == "valid_with_warnings" and row["metrics"]["deliveries"] == 0
    assert "venue_unresolved" in row["warnings"]


@pytest.mark.parametrize("change,status", [
    ("schema", "unsupported"), ("format", "unsupported"), ("revision", "quarantined"),
    ("runs", "structurally_invalid"), ("id", "structurally_invalid"),
])
def test_held_versions(change: str, status: str) -> None:
    doc = game()
    if change == "schema":
        doc["meta"]["data_version"] = "9.0.0"
    elif change == "format":
        doc["info"]["match_type"] = "T10"
    elif change == "revision":
        del doc["meta"]["revision"]
    elif change == "runs":
        doc["innings"][0]["overs"][0]["deliveries"][0]["runs"]["total"] = 8
    else:
        doc["info"]["registry"]["people"]["A"] = "bad"
    row = inspect(doc)
    assert row["status"] == status and select({"digest": row})["canonical"] is None


def test_register_columns_and_identity_conflicts(tmp_path: Path) -> None:
    paths = csvs(tmp_path)
    path = paths["people"]
    path.write_text("unique_name,new_key,identifier,name\nFirst,x,00000001,Shared\n")
    masters, summary = registers(paths)
    assert summary["people"]["columns"][1] == "new_key" and masters["people"] == {"00000001"}
    path.write_text(path.read_text() + "First,y,00000002,Other\n")
    with pytest.raises(AcquisitionError, match="Conflicting"):
        registers(paths)
    for header in ("identifier,name", "identifier,name,unique_name,name"):
        path.write_text(header + "\n")
        with pytest.raises(AcquisitionError, match="header"):
            registers(paths)


def test_canonical_selection_independent_of_order() -> None:
    a = inspect(game())
    b = dict(a, revision=3, schema="1.2.0")
    assert select({"a": a, "b": b}) == select({"b": b, "a": a}) == dict(status="valid", canonical="b")
    for revision in (1, None):
        result = select({"a": a, "c": dict(b, revision=revision)})
        assert result == dict(status="conflicting_revision", canonical=None)


def archive(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as package:
        for name, doc in files.items():
            package.writestr(name, json.dumps(doc))
    return response(buf.getvalue(), mime="application/zip")


@pytest.fixture
def prepared(worker: Downloader, net: Network) -> Downloader:
    net.queue.extend(bodies(csvs(worker.workspace)))
    reconcile(worker, collect(worker, PILOT, execute=True))
    catalogue(worker, build=True)
    verify_files(worker, materialize=True)
    net.queue.extend([archive({"51.json": game()}), archive({"51.json": game(), "52.json": game("ODI")}),
                      archive({"53.json": hundred()})])
    return worker


def test_membership_revisions_and_restart(prepared: Downloader, net: Network) -> None:
    job = prepared
    assert run(job) is None and len(net.requests) == 5
    path = run(job, execute=True)
    assert net.requests[5:] == ["/downloads/2001_json.zip", "/downloads/2003_json.zip",
                                "/downloads/hnd_json.zip"]
    first = path.read_bytes()
    rows = json.loads(first)["matches"]
    assert len(rows) == 4 and len(rows["51"]["versions"]) == 1
    version, = rows["51"]["versions"].values()
    assert len(version["members"]) == 2
    assert run(job, verify=True) == run(job, execute=True) == path and len(net.requests) == 8
    revised = game()
    revised["meta"].update(revision=2, data_version="1.2.0")
    for stage in ("higher", "lower", "conflict"):
        if stage == "conflict":
            revised["info"]["season"] = "2002"
        net.queue.append(archive({"51.json": game() if stage == "lower" else revised}))
        job.acquire("cricsheet-2001", refresh=True)
        current = json.loads(run(job, execute=True).read_bytes())["matches"]["51"]
        if stage == "conflict":
            assert current["canonical"] is None and current["status"] == "conflicting_revision"
        else:
            assert current["versions"][current["canonical"]]["revision"] == 2
    assert path.read_bytes() == first
    assert len({v["path"] for v in current["versions"].values()}) == 3
    assert verify_files(job) == 5


def test_rebuild_and_collision(prepared: Downloader, monkeypatch: pytest.MonkeyPatch) -> None:
    job = prepared
    published = history._publish
    with monkeypatch.context() as patch:
        def interrupted(path, *args):
            if path.name.startswith("history_"):
                raise KeyboardInterrupt
            published(path, *args)
        patch.setattr(history, "_publish", interrupted)
        with pytest.raises(KeyboardInterrupt):
            run(job, execute=True)
    assert not list(job.workspace.glob("data/bronze/manifests/history_*"))
    report = run(job, execute=True)
    target = job.workspace / "data/bronze/matches" / match_location(inspect(game()))
    raw = target.read_bytes()
    target.chmod(0o600)
    target.write_bytes(b"x" * len(raw))
    target.chmod(0o400)
    with pytest.raises(AcquisitionError, match="checksum"):
        run(job, verify=True)
    target.rename(job.workspace / "damaged")
    run(job, execute=True)
    assert target.read_bytes() == raw
    report.chmod(0o600)
    with pytest.raises(AcquisitionError):
        run(job, verify=True)


def test_storage_and_traversal(prepared: Downloader, monkeypatch: pytest.MonkeyPatch) -> None:
    job = prepared
    with storage.worker_lock(job.workspace), pytest.raises(AcquisitionError, match="busy"):
        run(job, execute=True)
    with monkeypatch.context() as patch:
        patch.setattr(storage, "BUDGET", 1000)
        with pytest.raises(AcquisitionError, match="budget"):
            run(job, execute=True)
    with pytest.raises(AcquisitionError):
        match_location(dict(inspect(game("MDM")), event="../../outside"))
    (job.workspace / "data/bronze/matches/international").symlink_to(job.workspace)
    with pytest.raises(AcquisitionError, match="Unsafe"):
        run(job, execute=True)


def test_invalid_archive_stops_group(prepared: Downloader, net: Network) -> None:
    net.queue[0] = archive({"../1.json": game()})
    with pytest.raises(AcquisitionError, match="Unsafe ZIP"):
        run(prepared, execute=True)
    assert len(net.requests) == 6
    assert not list(prepared.workspace.glob("data/bronze/manifests/history_*"))


@pytest.mark.parametrize("count", ["5", "6", "7"])
def test_text_miscount_including_final_over(count: str) -> None:
    doc = game()
    inn = doc["innings"][0]
    inn["miscounted_overs"] = {"0": {"balls": count}}
    balls = inn["overs"][0]["deliveries"]
    balls.extend(dict(balls[-1], actual_delivery=f"0.{i}") for i in range(2, int(count) + 1))
    row = inspect(doc)
    assert row["warnings"] == ["recorded_miscount", "text_miscount"]
    assert row["metrics"]["legal"] == int(count)
    assert inn["miscounted_overs"]["0"]["balls"] == count
    balls.pop()
    assert "over_length" in inspect(doc)["warnings"]
    inn["miscounted_overs"]["0"]["balls"] = "5.0"
    assert inspect(doc)["status"] == "structurally_invalid"


def test_event_keys_for_repeated_labels() -> None:
    from data_collection.formats import delivery_ids
    row = inspect(game())
    assert list(delivery_ids(row)) == [f"cricsheet:51:1:0:0:{i}" for i in range(3)]


def test_extra_history_file_is_preserved_and_reported(prepared: Downloader) -> None:
    run(prepared, execute=True)
    extra = prepared.workspace / "data/bronze/matches/international/other.json"
    extra.write_bytes(b"unrelated")
    with pytest.raises(AcquisitionError, match="Unlisted"):
        run(prepared, verify=True)
    assert extra.read_bytes() == b"unrelated"


def test_archive_limit_cannot_be_raised(worker: Downloader, net: Network) -> None:
    worker.limits = replace(worker.limits, total_bytes=3 * storage.GIB)
    with pytest.raises(AcquisitionError, match="limits"):
        run(worker, execute=True)
    assert not net.requests


def test_unsafe_team_preserved_in_archive(prepared: Downloader, net: Network) -> None:
    doc = game()
    info = doc["info"]
    info["teams"][0] = "../One"
    info["players"]["../One"] = info["players"].pop("One")
    doc["innings"][0]["team"] = "../One"
    net.queue[0] = archive({"54.json": doc})
    report = json.loads(run(prepared, execute=True).read_bytes())
    match = report["matches"]["54"]
    row, = match["versions"].values()
    assert row["status"] == "quarantined" and row["path"] is None and row["members"]
    assert match["canonical"] is None


def test_role_and_schedule_warnings() -> None:
    doc = hundred()
    doc["info"]["balls_per_over"] = 6
    ball = doc["innings"][0]["overs"][0]["deliveries"][0]
    ball["bowler"] = "A"
    assert inspect(doc)["warnings"] == ["roster_role", "unusual_hundred_schedule"]
    ball["non_striker"] = ball["batter"]
    assert inspect(doc)["status"] == "structurally_invalid"


def test_malformed_or_oversized_json_retained() -> None:
    for raw in (b'{"meta":{},"meta":{}}', b'{"a":NaN}', b'[]', b'\xff'):
        assert inspect_match(raw, "51", MASTERS)["status"] == "structurally_invalid"
    assert inspect_match(b" " * (2 * 1024**2 + 1), "51", MASTERS)["status"] == "quarantined"
