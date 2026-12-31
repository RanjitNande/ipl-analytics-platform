"""Small synthetic inputs for the offline audit. No real data or network."""

import copy
import hashlib
import io
import json
import zipfile
from collections import Counter

import pytest
import test_pilot

from data_collection import audit as offline
from data_collection import history, quality, years
from data_collection.audit import verify_index
from data_collection.bronze import REGISTERS
from data_collection.sources import AcquisitionError
from data_collection.year_index import inventory
from test_download import net, response, worker
from test_history import archive, game, hundred, inspect, prepared
from test_pilot import csvs


@pytest.fixture
def audit(tmp_path):
    for key, path in csvs(tmp_path).items():
        target = tmp_path / REGISTERS[key]
        target.parent.mkdir(exist_ok=True)
        path.rename(target)
    return quality.Quality(tmp_path)


def add(audit, doc):
    before = copy.deepcopy(doc)
    row = inspect(doc)
    assert row["status"] in {"valid", "valid_with_warnings"}
    row["path"] = "data/bronze/matches/" + quality.classify(doc["info"])[0] + "/example.json"
    audit.add(doc, row, {"pilot"})
    assert doc == before
    return audit.results()


@pytest.mark.parametrize("kind", ["T20", "IT20", "ODI", "ODM", "MDM", "Test"])
def test_provider_type_preserved_without_number(kind):
    info = game(kind)["info"]
    info["team_type"] = "international"
    assert quality.classify(info) == ("international", kind)
    info["match_type_number"] = 1
    assert quality.classify(info) == ("international", kind)


def test_unknown_format():
    with pytest.raises(AcquisitionError):
        quality.classify(game("T10")["info"])


def test_counts_and_optional_fields(audit):
    report = add(audit, game())
    counts = report["counts"]["global"]
    assert (counts["deliveries"], counts["legal"], counts["wides"], counts["noballs"]) == (3, 1, 1, 1)
    assert report["counts"]["absent"] == {"city": 1, "officials": 1, "event": 1, "player_of_match": 1}
    assert report["counts"]["validation"] == {"valid": 1}
    assert report["pilot_ids"]["pilot/participants"] == 3


def test_adjustments_retirements_and_fielders(audit):
    doc = game()
    doc["info"].update(outcome={"method": "D/L", "winner": "One"}, missing=["reviews", {"umpires": ["unknown"]}])
    innings = doc["innings"][0]
    innings.update(declared=True, penalty_runs={"pre": 5}, target={"runs": 10})
    doc["innings"].append(dict(team="Two", forfeited=True))
    balls = innings["overs"][0]["deliveries"]
    balls[0]["wickets"] = [dict(kind="run out", player_out="A", fielders=[{"substitute": True}])]
    balls[1]["wickets"] = [dict(kind="retired hurt", player_out="B")]
    balls[2]["wickets"] = [dict(kind="caught", player_out="A", fielders=[dict(name="C")])]
    report = add(audit, doc)
    c = report["counts"]["global"]
    assert (c["bowler_kind"], c["other_kind"], c["unnamed"], c["named"]) == (1, 2, 1, 1)
    assert (c["runs"], c["innings_penalties"], c["adjusted_targets"], c["forfeited"]) == (2, 5, 1, 1)
    assert report["counts"]["no_fielders"] == {"retired hurt": 1}
    assert report["occurrences"] == 3
    assert report["warnings"]["severity"]["partial"] == {
        "matches": 1, "source_gaps": 1, "unnamed_substitute": 1}
    assert report["warnings"]["competition"]["(unlisted)"]["matches"] == 1


def test_boundary_and_penalty_exceptions():
    counts, warnings = Counter(), set()
    for bat, parts in [(4, {"legbyes": 0}), (0, {"byes": 4}), (1, {"penalty": 5})]:
        extra = sum(parts.values())
        runs = dict(batter=bat, extras=extra, total=bat + extra, non_boundary=True)
        assert quality.score(dict(runs=runs, extras=parts), counts, warnings)
    assert counts["bat_4"] == 0 and counts["non_boundary"] == counts["extras_only_four_or_six"] == 1
    assert counts["runs"] == 14 and counts["penalty"] == 5 and warnings == {"zero_legbyes"}


@pytest.mark.parametrize("parts", [{"noballs": 1, "wides": 1}, {"byes": 1}, {"legbyes": -1}])
def test_invalid_extras(parts):
    with pytest.raises(AcquisitionError):
        quality.score(dict(extras=parts, runs=dict(batter=0, extras=2, total=2)), Counter(), set())


def test_hold_disputed_assignment(audit):
    doc = game()
    doc["info"]["players"]["One"].append("C")
    report = add(audit, doc)
    assert report["identities"]["disputed"] == {"51": {"00000003": ["One", "Two"]}}
    assert report["identities"]["clear_roster"] == 2
    assert report["warnings"]["severity"]["restrict"] == {
        "matches": 1, "roster_role": 1, "roster_conflict": 1}


def test_same_label_different_ids_and_aliases(audit):
    people = audit.identities.people
    people.observe("00000001", "Shared name", "51")
    people.observe("00000002", "Shared name", "51")
    people.observe("00000001", "One", "51")
    result = people.results()
    assert result["shared"] == {"Shared name": ["00000001", "00000002"]}
    assert result["observed_ids"] == 2 and result["multiple_labels"] == 1
    assert not result["unlisted_pairs"]
    people.observe("00000002", "One", "52")
    assert people.results()["unlisted_pairs"] == [
        dict(id="00000002", label="One", matches=["52"], other_register_ids=["00000001"])]
    with pytest.raises(AcquisitionError):
        people.observe("99999999", "One", "51")


def test_unmatched_annotation_and_long_set(audit):
    doc = hundred()
    innings = doc["innings"][0]
    innings["miscounted_overs"] = {"102": {"balls": "5"}}
    balls = innings["overs"][0]["deliveries"]
    for n in range(2, 7):
        balls.append(dict(balls[-1], actual_delivery=f"0.{n}"))
    result = add(audit, doc)
    assert result["counts"]["format"] == {"leagues/Hundred": 1}
    assert result["over_issues"] == [
        dict(match="51", innings=0, over=0, expected=5, observed=6),
        dict(match="51", innings=0, over=102, overs=1, annotation="5")]
    assert result["occurrences"] == 4


def test_duplicate_key_rejected(audit, monkeypatch):
    monkeypatch.setattr(quality, "delivery_ids", lambda row: iter(["cricsheet:51:1:0:0:0"] * 3))
    with pytest.raises(AcquisitionError, match="key mismatch"):
        add(audit, game())


def test_missing_annual_link_and_conflicting_versions(tmp_path):
    bronze = tmp_path / "data/bronze"
    (bronze / "manifests").mkdir(parents=True, mode=0o700)
    (bronze / "matches").mkdir(mode=0o700)
    with inventory(bronze, False) as db:
        with db:
            db.execute("INSERT INTO archives VALUES ('a','cricsheet-wpl','{}','now')")
            db.execute("INSERT INTO versions VALUES ('1','d',1,'valid',NULL,'{}')")
            db.execute("INSERT INTO matches VALUES ('1','valid','d')")
            db.execute("INSERT INTO members VALUES ('a','1.json','1','d')")
        with pytest.raises(AcquisitionError, match="annual membership"):
            verify_index(db, tmp_path, {"a"})
        with db:
            db.execute("UPDATE archives SET source='cricsheet-2001'")
            db.execute("INSERT INTO archives VALUES ('b','cricsheet-wpl','{}','now')")
            db.execute("INSERT INTO versions VALUES ('1','e',1,'valid',NULL,'{}')")
            db.execute("INSERT INTO members VALUES ('b','1.json','1','e')")
            db.execute("UPDATE matches SET status='conflicting_revision',canonical=NULL")
        with pytest.raises(AcquisitionError, match="revisions"):
            verify_index(db, tmp_path, {"a", "b"})


@pytest.fixture
def snapshot(monkeypatch, worker, net):
    fixture = test_pilot.example()
    fixture["info"]["team_type"] = "club"
    monkeypatch.setattr(test_pilot, "example", lambda: fixture)
    return fixture


def test_audit_offline_restart_and_preservation(snapshot, prepared, net, monkeypatch):
    root = prepared.workspace
    cricket = game("ODI")
    cricket["info"]["dates"] = ["2003-01-01"]
    league = hundred()
    league["info"]["dates"] = ["2002-01-01"]
    listing = []
    net.queue.clear()
    for year, name, doc in [("2001", "51.json", game()), ("2003", "52.json", cricket),
                            ("2002", "53.json", league), ("2025", "123.json", snapshot)]:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as package:
            package.writestr(name, json.dumps(doc))
            package.writestr("LICENSE.txt", "fixture")
            package.writestr("README.txt", "fixture")
        net.queue.append(response(buf.getvalue(), mime="application/zip"))
        listing.append(dict(year=year, matches=1, size=len(buf.getvalue()), modified=None))
    net.queue.insert(2, archive({"53.json": league}))
    history.run(prepared, execute=True)
    plans = [(source, 1) for source, _ in years.catalogue(prepared)
             if source.source_id in {"cricsheet-2002", "cricsheet-2025"}]
    monkeypatch.setattr(years, "catalogue", lambda job: plans)
    years.run(prepared, "execute")
    monkeypatch.setattr(offline, "ROOT", root)
    (root / "configs").mkdir()
    (root / "configs/years.json").write_text(json.dumps(listing))
    inputs = {p: p.read_bytes() for p in (root / "data").rglob("*") if p.is_file()}
    requests = list(net.requests)
    report = offline.run(prepared)
    assert report == offline.run(prepared)
    assert report.stem == "quality_" + hashlib.sha256(report.read_bytes()).hexdigest()[:16]
    assert report.stat().st_mode & 0o777 == 0o400
    result = json.loads(report.read_bytes())
    assert result["inventory"]["overlaps"] == 2
    assert result["inventory"]["distinct_delivery_keys"] == 12
    assert result["counts"]["global"]["matches"] == 4
    assert all(path.read_bytes() == body for path, body in inputs.items())
    assert net.requests == requests
    (root / "data/downloads/objects/orphan").write_text("fixture")
    with pytest.raises(AcquisitionError, match="Unaccounted"):
        offline.run(prepared)


@pytest.mark.parametrize("ball_index,kind,held", [
    (0, "bowled", True), (0, "caught", True), (0, "stumped", False),
    (0, "hit wicket", False), (1, "stumped", True), (1, "run out", False),
])
def test_credit_on_illegal_ball(audit, ball_index, kind, held):
    doc = game()
    ball = doc["innings"][0]["overs"][0]["deliveries"][ball_index]
    ball["wickets"] = [dict(kind=kind, player_out="A")]
    report = add(audit, doc)
    assert bool(report["review_events"]) is held
    assert report["counts"]["global"].get("held_dismissals", 0) == int(held)
    assert report["counts"]["global"]["wickets"] == 1


def test_balanced_wide_with_batter_run_requires_hold(audit):
    doc = game()
    doc["innings"][0]["overs"][0]["deliveries"][0]["runs"].update(batter=1, total=2)
    report = add(audit, doc)
    assert report["counts"]["global"]["held_batter_runs"] == 1
    assert report["matches_with_warnings_or_scoring_holds"] == 1
    assert report["occurrences"] == 0
    assert report["review_events"] == [
        dict(key="cricsheet:51:1:0:0:0", hold="batter and extras split")]
