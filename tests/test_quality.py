"""Scoring, identity, competition and historical coverage checks."""

import copy
import hashlib
import io
import json
import zipfile
from collections import Counter

import pytest

import conftest
from bronze.validation import inventory
from common.security import AcquisitionError
from conftest import add, archive, game, hundred, inspect, response
from data_collection import (
    competitions as c, coverage as rules, matches,
    quality, reconcile as r,
)
from data_collection.quality import verify_index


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
    fixture = conftest.example()
    fixture["info"]["team_type"] = "club"
    monkeypatch.setattr(conftest, "pilot_example", lambda: fixture)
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
    matches.run(prepared, execute=True)
    plans = [(source, 1) for source, _ in matches.catalogue(prepared)
             if source.source_id in {"cricsheet-2002", "cricsheet-2025"}]
    monkeypatch.setattr(matches, "catalogue", lambda job: plans)
    matches.run_years(prepared, "execute")
    monkeypatch.setattr(quality, "ROOT", root)
    (root / "configs").mkdir()
    (root / "configs/years.json").write_text(json.dumps(listing))
    inputs = {p: p.read_bytes() for p in (root / "data").rglob("*") if p.is_file()}
    requests = list(net.requests)
    report = quality.run(prepared)
    assert report == quality.run(prepared)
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
        quality.run(prepared)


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


def final():
    return dict(level="L4", outcome="verified_additional", requested="Q96365120",
                returned="Q96365120", period="1988-12-18", stage="final",
                date_candidates=[], identity_hold=False)


def test_disjoint_evidence():
    assert r.reference_identity(final(), "2001-12-19") == "wikidata:Q96365120"
    for outcome in ("possible", "non_match"):
        assert r.reference_identity(dict(level="unaccepted", outcome=outcome), "2001-12-19") is None
    with pytest.raises(AcquisitionError):
        r.reference_identity(final(), "1988-12-18")


@pytest.mark.parametrize("change", [
    dict(level="L2"), dict(level="L3"), dict(date_candidates=["51"]),
    dict(identity_hold=True), dict(returned="Q1"), dict(outcome="possible")])
def test_no_automatic_promotion(change):
    with pytest.raises(AcquisitionError):
        r.reference_identity(final() | change, "2001-12-19")


def test_link_two_views_without_double_counting():
    rows = {"1": {}, "2": {}}
    original = r.partition({"unlisted": {"matches": ["1", "2"]}}, rows)
    current = r.partition({"a": {"matches": ["1"]}, "b": {"matches": ["2"]}}, rows)
    assert original.keys() == current.keys() == rows.keys()
    assert current["1"] != current["2"]
    for extra in ([], ["1"], ["2", "2"]):
        with pytest.raises(AcquisitionError):
            r.partition({"a": {"matches": ["1"]}, "b": {"matches": extra}}, rows)


def test_slots_are_nested_and_scoped():
    partial = dict(identity="reviewed_series", percentage=50, missing_slots=[2],
                   denominator_basis="played", played=2, matches=["1"], ambiguous=[])
    unknown = dict(identity="unassigned", percentage=None, missing_slots=None, ambiguous=[])
    entries = dict(a=partial, b=dict(partial, matches=["2"]), c=unknown, d=dict(percentage=100))
    actions = dict(a="check", b="check", c="review")
    pending = r.backlog(entries, actions)
    assert pending.keys() == actions.keys() and "slots" not in pending["c"]
    assert pending["a"]["slots"] == pending["b"]["slots"] == [2]
    with pytest.raises(AcquisitionError):
        r.backlog(entries, dict(actions, d="check"))
    for slots in ([1, 1], [1, 2]):
        with pytest.raises(AcquisitionError):
            r.backlog(dict(entries, a=dict(partial, missing_slots=slots)), actions)


def test_number_window():
    row = dict(gender="female", scope="international", format="ODI", number=2)
    rows = {"1": row, "2": dict(row, gender="male"), "3": dict(row, number=4)}
    assert r.number_gaps(rows, "female", "ODI", 3) == [1, 3]
    with pytest.raises(AcquisitionError):
        r.number_gaps(dict(rows, another=row), "female", "ODI", 3)


@pytest.mark.parametrize("status,expected", [("non_official", "excluded"), ("unknown", "excluded"),
                                             ("warm_up", "excluded"), ("provider_numbered", "review")])
def test_one_credit_does_not_erase_a_match(status, expected):
    event = dict(key="cricsheet:51:1:0:0:2", hold="dismissal and fielding")
    person = dict(matches=["52"], id="id", label="X")
    ids = dict(disputed={"51": {"id": ["A", "B"]}}, people=dict(unlisted_pairs=[person]),
               venues=dict(unlisted_pairs=[]))
    quality = dict(review_events=[event], over_issues=[], identities=ids, penalty_events=[])
    held = rules.restrictions(quality)
    item = rules.eligibility(dict(status=status, warnings=[]), "unassigned", held["51"])
    assert item["match"] == "recorded" and item["official_career"] == expected
    assert item["competition"] == "unassigned" and item["holds"]["scoring"] == [event]
    assert "disputed_roster" in held["51"] and held["52"] == {"unlisted_people": [["id", "X"]]}


def test_fielding_and_register_scope(audit, tmp_path):
    doc = game()
    balls = doc["innings"][0]["overs"][0]["deliveries"]
    balls[0]["wickets"] = [dict(kind="run out", player_out="A", fielders=[{"substitute": True}])]
    balls[2]["wickets"] = [dict(kind="run out", player_out="B")]
    quality = add(audit, doc)
    quality["inventory"] = dict(distinct_delivery_keys=3)
    before = copy.deepcopy(doc)
    ready = rules.Readiness(tmp_path)
    holds = {}
    assert ready.observe(doc, inspect(doc), holds) == "00000004"
    assert doc == before
    assert holds == dict(unnamed_substitute=[[0, 0, 0, 0, 0]], run_out_no_fielders=[[0, 0, 2, 0]])
    result = ready.results(quality)
    assert len(result["people"]) == 3 and result["venues"]["00000004"]["matches"] == 1


def test_position_collision_rejected(audit, tmp_path, monkeypatch):
    doc = game()
    row = inspect(doc)
    key = next(rules.delivery_ids(row))
    monkeypatch.setattr(rules, "delivery_ids", lambda _: iter([key] * 3))
    with pytest.raises(AcquisitionError, match="identifier"):
        rules.Readiness(tmp_path).observe(doc, row, {})


def test_reference_provenance_and_exclusion(monkeypatch, tmp_path):
    record = dict(source_id="item", source_url="https://example.org", acquired_at_utc="test",
                  local_path="data/downloads/objects/test", license_id="CC0", license_url="https://example.org",
                  sha256=hashlib.sha256(b"test").hexdigest(), source_revision=None, acquisition_id="x")
    item = dict(final(), revision=2, observation="x", sha256=record["sha256"], path="data/bronze/item")
    key = item["returned"]
    coverage = dict(fixtures={"51": dict(dates=["2001-12-19"])}, references={key: item},
                    editions={"scope": dict(references=[key])})
    job = r.Downloader(workspace=tmp_path)
    path = tmp_path / item["path"]
    path.parent.mkdir(parents=True)
    path.write_bytes(b"test")
    path.chmod(0o400)

    def cached(worker, qid, execute):
        assert worker is job and qid == key and not execute
        return dict(id=key, lastrevid=2), record, b"test"

    monkeypatch.setattr(r.wikidata, "retrieve", cached)
    ref = r.references(job, coverage)[key]
    assert ref["analytics"] == "excluded" and ref["source"]["sha256"] == item["sha256"]
    coverage["editions"]["other"] = dict(references=[key])
    with pytest.raises(AcquisitionError, match="scope"):
        r.references(job, coverage)
    item["revision"] += 1
    with pytest.raises(AcquisitionError, match="provenance"):
        r.references(job, coverage)


def test_private_replay_and_conflict(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(r, "preflight", lambda *_: None)
    monkeypatch.setattr("common.storage.check_disk", lambda *_: None)
    with pytest.raises(FileNotFoundError):
        r.publish(tmp_path, {"b": 2, "a": 1}, True)
    target = r.publish(tmp_path, {"b": 2, "a": 1}, False)
    assert target.stem == "historical_manifest_" + hashlib.sha256(target.read_bytes()).hexdigest()[:16]
    before = target.stat()
    for verify in (False, True):
        assert r.publish(tmp_path, {"a": 1, "b": 2}, verify) == target
        assert target.stat().st_ino == before.st_ino and target.stat().st_mtime_ns == before.st_mtime_ns
    target.chmod(0o600)
    target.write_bytes(b"conflict")
    target.chmod(0o400)
    with pytest.raises(AcquisitionError):
        r.publish(tmp_path, {"a": 1, "b": 2}, False)
    assert target.read_bytes() == b"conflict"


def competition_game(name="The Ashes", number=1, **changes):
    info = dict(event={"name": name, "match_number": number}, dates=["2023-07-01"],
                teams=["England", "Australia"], gender="male", team_type="international",
                match_type="Test", match_type_number=123, season="2023", outcome={"result": "draw"})
    info.update(changes)
    return c.fixture(info, 100)


@pytest.mark.parametrize("label,expected", [
    ("World T20", "Men's T20 World Cup"), ("Women's World T20", "Women's T20 World Cup"),
    ("ICC World Cup", "Men's ODI World Cup"), ("ICC World Cup Qualifiers", "Men's ODI World Cup Qualifier"),
    ("East Asia Cup", "East Asia Cup"), ("Marsh Sheffield Shield", "Sheffield Shield")])
def test_aliases(label, expected):
    assert c.family("1", competition_game(label)) == expected


def test_exact_trophy_scope():
    row = competition_game("Australia in India Test Series", teams=["India", "Australia"], season="2016/17")
    assert c.family("1062573", row) == "Border-Gavaskar Trophy"
    assert c.family("7", row) == "Australia in India Test Series"
    with pytest.raises(AcquisitionError):
        c.family("1062573", competition_game())


def test_no_event():
    row = competition_game(event={})
    assert c.family("1", row) != c.family("2", row)


@pytest.mark.parametrize("kind,status", [("IT20", "non_official"), ("T20", "provider_numbered"),
                                         ("ODM", "unknown")])
def test_classification(kind, status):
    assert competition_game(match_type=kind)["status"] == status


def test_warm_up():
    assert competition_game("Cup Warm-up", match_type="ODI")["status"] == "warm_up"


def test_no_result_not_cancellation():
    row = competition_game(outcome={"result": "no result"})
    summary = c.summarize({"1": row}, ["1"])
    assert summary["observed_play"] == summary["no_result"] == 1
    assert summary["cancelled"] is summary["played"] is summary["abandoned"] is None
    assert summary["scheduled"] is summary["percentage"] is None
    assert summary["level_counts"] == dict(L1=1, L2=0, L3=0, L4=0)


def test_duplicate():
    with pytest.raises(AcquisitionError):
        c.summarize({"1": competition_game()}, ["1", "1"])


@pytest.mark.parametrize("size", [True, None, 0, 1, -1])
def test_invalid_denominator(size):
    with pytest.raises(AcquisitionError):
        c.coverage(c.summarize({"1": competition_game(), "2": competition_game()}, ["1", "2"]), size, "test")


def test_non_official_denominator():
    with pytest.raises(AcquisitionError):
        c.coverage(c.summarize({"1": competition_game(match_type="IT20")}, ["1"]), 2, "test")


def test_slots():
    games = [competition_game(), competition_game(number=3, teams=["India", "England"])]
    with pytest.raises(AcquisitionError):
        c.league_slots(games, 3)
    games.extend(competition_game(event={"stage": s}) for s in ["Semi Final", "Semi Final", "Final"])
    assert c.league_slots(games, 3) == [2]
    with pytest.raises(AcquisitionError):
        c.league_slots(games + [competition_game(number=2)], 3)


def test_reviewed_series():
    rows = {str(i): competition_game(number=i) for i in range(1, 6)}
    s = c.summarize(rows, list(rows))
    c.review_series("The Ashes", "2023", s, rows)
    assert s["played"] == s["scheduled"] == 5 and s["percentage"] == 100
    rows["5"] = competition_game(number=4)
    with pytest.raises(AcquisitionError):
        c.review_series("The Ashes", "2023", s, rows)


def test_changed_evidence(tmp_path):
    p = tmp_path / "test.json"
    p.write_bytes(b"{}")
    p.chmod(0o400)
    digest = hashlib.sha256(b"{}").hexdigest()
    assert c.read_private(tmp_path, p.name, digest, 10) == {}
    with pytest.raises(AcquisitionError):
        c.read_private(tmp_path, p.name, "0"*64, 10)


def test_forfeit_has_no_inferred_overs():
    assert c.delivery_count([{"forfeited": True}, {"overs": [{"deliveries": [{}]}]}]) == 1
    with pytest.raises(KeyError):
        c.delivery_count([{}])


def test_cycle():
    assert c.edition_period("ICC Intercontinental Cup", competition_game(dates=["2012-09-01"])) == "2011-13"
    assert c.edition_period("The Ashes", competition_game(season="2013/14")) == "2013/14"
    assert c.edition_period("Men's T20 World Cup", competition_game(season="2013/14", dates=["2014-04-06"])) == "2014"


def test_incomplete_series():
    rows = {mid: competition_game(number=number, season="2005")
            for mid, number in zip(sorted(c.TOUR_IDS["The Ashes", "2005"]), (1, 2, 4, 5))}
    s = c.summarize(rows, list(rows))
    c.review_series("The Ashes", "2005", s, rows)
    assert s["played"] == 5 and s["scheduled"] is None and s["observed_play"] == 4
    assert s["missing_slots"] == [3] and s["percentage"] == 80


def test_provisional_group_and_references(monkeypatch):
    monkeypatch.setattr(c, "SERIES", {})
    monkeypatch.setattr(c, "YEARS", {"Men's ODI World Cup": [1987], "Women's ODI World Cup": [1988]})
    rows = {"1": competition_game("Example"), "2": competition_game("Example", number=2)}
    label = "2023 / male / international / Test"
    pilot = dict(cricsheet=dict(by_event_season={"Example": {label: 2}},
                                two_side_labels={"Example": {label: ["Australia", "England"]}}),
                 entities={"ref": dict(gender="women", edition="1988", kind="matches", identity_hold=False,
                                       level="L4", outcome="verified_additional"),
                           "lead": dict(gender="men", edition="1987", kind="matches", level="unaccepted"),
                           "context": dict(kind="tournaments", identity_hold=True)})
    result = c.build(rows, pilot)
    assert result == c.build(dict(reversed(list(rows.items()))), pilot)
    assert result["same_day_review"] == [["1", "2"]]
    by_year = {e["period"]: e for e in result["editions"].values()}
    assert by_year["2023"]["identity"] == "provisional"
    assert by_year["1988"]["references"] == ["ref"] and not by_year["1988"]["matches"]
    assert by_year["1987"]["ambiguous"] == ["lead"] and by_year["1987"]["acquired"] == 0
    assert by_year["1987"]["scheduled"] == 27 and by_year["1987"]["percentage"] is None
    pilot["cricsheet"]["two_side_labels"] = {}
    with pytest.raises(AcquisitionError, match="Legacy"):
        c.build(rows, pilot)


def test_offline_replay(tmp_path, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace

    monkeypatch.setattr("common.storage.shutil.disk_usage", lambda path: SimpleNamespace(free=50 * c.GIB))
    monkeypatch.setattr("common.storage.available_memory", lambda: 3 * c.GIB)

    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(c, "read_private", lambda *args: {"restrictions": {}})
    monkeypatch.setattr(c, "inventory", lambda *args: nullcontext())
    monkeypatch.setattr(c, "fixtures", lambda *args: ({}, {}))
    monkeypatch.setattr(c, "build", lambda *args: {"synthetic": True})
    with pytest.raises(FileNotFoundError):
        c.run(tmp_path, verify=True)
    path = c.run(tmp_path)
    before = path.stat()
    assert json.loads(path.read_bytes())["synthetic"]
    assert path == c.run(tmp_path) == c.run(tmp_path, verify=True)
    assert path.stat().st_ino == before.st_ino and path.stat().st_mtime_ns == before.st_mtime_ns
    path.chmod(0o600)
    path.write_bytes(b"changed")
    path.chmod(0o400)
    with pytest.raises(AcquisitionError):
        c.run(tmp_path)
    assert path.read_bytes() == b"changed"


def test_tour_scope_is_date_specific():
    label = "Australia Women tour of England"
    row = competition_game(label, gender="female", season="2019", dates=["2019-07-02"])
    assert c.family("7", row) == "Women's Ashes"
    assert c.family("7", dict(row, dates=["2019-08-01"])) == label


def test_ignore_link(tmp_path):
    raw = tmp_path / "raw"
    raw.write_bytes(b"{}")
    raw.chmod(0o400)
    (tmp_path / "link").symlink_to(raw)
    with pytest.raises(AcquisitionError):
        c.read_private(tmp_path, "link", hashlib.sha256(b"{}").hexdigest(), 4)


def test_reference_only_schedule():
    s = c.summarize({}, [])
    c.benchmark("Women's U19 T20 World Cup", "2025", s, {})
    assert s["scheduled"] == 41 and s["acquired"] == 0
    assert s["played"] is s["percentage"] is s["missing_slots"] is None


def test_incompatible_odi_scope():
    rows = {"1": competition_game()}
    with pytest.raises(AcquisitionError, match="World Cup scope"):
        c.benchmark("Men's ODI World Cup", "2023", c.summarize(rows, ["1"]), rows)
