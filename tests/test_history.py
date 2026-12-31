"""Annual archives and Wikidata references with synthetic inputs."""

import json
import os
import sqlite3
from contextlib import closing, nullcontext
from dataclasses import replace
from pathlib import Path

import pytest

import cli
import conftest
from bronze.schema import delivery_ids
from bronze.validation import choice, inventory, record
from common import storage
from common.security import AcquisitionError
from conftest import archive, game, inspect, response
from data_collection import matches, wikidata
from data_collection.manifest import WIKIDATA_IDS


@pytest.fixture
def global_fixture(monkeypatch):
    # The original synthetic WPL fixture omits team_type. Include it for global validation.
    fixture = conftest.example()
    fixture["info"]["team_type"] = "club"
    monkeypatch.setattr(conftest, "pilot_example", lambda: fixture)


@pytest.fixture
def pilot(global_fixture, prepared, net, monkeypatch):
    matches.run(prepared, execute=True)
    plans = matches.catalogue(prepared)
    monkeypatch.setattr(matches, "catalogue", lambda job: [(p, 1) for p, n in plans[:2]])
    return prepared


def database(job):
    return job.workspace / "data/bronze/manifests/global.sqlite"


def test_reviewed_sources(worker):
    plans = matches.catalogue(worker)
    urls = [s.source_url for s, _ in plans]
    assert urls == sorted(set(urls))
    assert all(s.license_id == "ODC-By-1.0" and not s.redirects for s, _ in plans)
    assert all(url.endswith("_json.zip") and "all" not in url for url in urls)
    assert not any(y in url for y in ("2001", "2003") for url in urls)


@pytest.mark.parametrize("kind,folder", [
    ("MDM", "domestic/first_class"), ("ODM", "domestic/one_day"),
    ("T20", "domestic/t20"), ("IT20", "international/t20i")])
def test_year_paths(kind, folder):
    obj = game(kind)
    if kind == "T20":
        obj["info"]["team_type"] = "club"
    row = inspect(obj)
    assert str(matches.location(row)).startswith(folder + "/")
    assert len(set(delivery_ids(row))) == 3
    if kind == "T20":
        row["event"] = "Indian Premier League"
        assert str(matches.location(row)).startswith("leagues/ipl/men/")
        row["event"] = "Women's T20 Challenge Match"
        assert str(matches.location(row)).startswith("leagues/wtc/")
        row["event"] = "../../outside"
        with pytest.raises(AcquisitionError):
            matches.location(row)


def test_sequential_overlap_and_idempotence(pilot, net):
    net.queue.extend([archive({"51.json": game()}), archive({"62.json": game("IT20")})])
    matches.run_years(pilot, "execute", through=2002)
    assert len(net.queue) == 1
    matches.run_years(pilot, "execute")
    assert net.requests[-2:] == ["/downloads/2002_json.zip", "/downloads/2004_json.zip"]
    snapshots = {p: p.stat().st_mtime_ns for p in pilot.workspace.rglob("*.json")}
    matches.run_years(pilot, "verify")
    matches.run_years(pilot, "execute")
    assert all(p.stat().st_mtime_ns == stamp for p, stamp in snapshots.items())
    with closing(sqlite3.connect(database(pilot))) as db:
        assert db.execute("SELECT count(*) FROM members WHERE match_id='51'").fetchone() == (3,)
        assert db.execute("SELECT count(*) FROM versions WHERE match_id='51'").fetchone() == (1,)
        db.execute("UPDATE matches SET canonical=NULL WHERE match_id='51'")
        db.commit()
    with pytest.raises(AcquisitionError, match="canonical"):
        matches.run_years(pilot, "verify")


@pytest.mark.parametrize("revision,status", [(1, "conflicting_revision"), (2, "valid"),
                                              (None, "conflicting_revision")])
def test_year_revisions(pilot, net, revision, status):
    new = game("ODI")
    new["meta"]["revision"] = revision
    net.queue.extend([archive({"51.json": new}), archive({"51.json": game()})])
    matches.run_years(pilot, "execute")
    matches.run_years(pilot, "verify")
    with closing(sqlite3.connect(database(pilot))) as db:
        decision, canonical = choice(db, "51")
        assert decision == status and bool(canonical) == (revision == 2)
        assert db.execute("SELECT count(*) FROM versions WHERE match_id='51'").fetchone() == (2,)


def test_rollback_and_rebuild(pilot, net, monkeypatch):
    net.queue.extend([archive({"61.json": game("MDM")}), archive({"62.json": game("ODM")})])
    with monkeypatch.context() as patch:
        def fail_on_second(db, aid, member, *args):
            record(db, aid, member, *args)
            if member == "62.json":
                raise KeyboardInterrupt
        patch.setattr(matches, "record", fail_on_second)
        with pytest.raises(KeyboardInterrupt):
            matches.run_years(pilot, "execute")
    with closing(sqlite3.connect(database(pilot))) as db:
        assert db.execute("SELECT match_id FROM matches WHERE match_id LIKE '6%'").fetchall() == [("61",)]
    target, = pilot.workspace.rglob("*_62.json")
    target.unlink()
    matches.run_years(pilot, "rebuild")
    assert target.is_file() and not net.queue
    target.chmod(0o600)
    target.write_bytes(b"wrong")
    target.chmod(0o400)
    with pytest.raises(AcquisitionError):
        matches.run_years(pilot, "execute")
    assert target.read_bytes() == b"wrong"


def test_invalid_count_stops_without_next_request(pilot, net):
    net.queue.append(archive({"71.json": game(), "72.json": game()}))
    with pytest.raises(AcquisitionError, match="count"):
        matches.run_years(pilot, "execute")
    assert net.requests[-1] == "/downloads/2002_json.zip"


def test_quarantine_preserves_reference(pilot, net):
    obj = game("ODM")
    obj["info"]["event"] = {"name": "../bad"}
    net.queue.extend([archive({"71.json": obj}), archive({"72.json": {}})])
    matches.run_years(pilot, "execute")
    with closing(sqlite3.connect(database(pilot))) as db:
        held = db.execute("SELECT status,details FROM versions WHERE path IS NULL").fetchall()
        assert {s for s, _ in held} == {"quarantined", "structurally_invalid"}
        assert all(json.loads(r)["reason"] for _, r in held)
        assert db.execute("SELECT count(*) FROM matches WHERE canonical IS NULL").fetchone() == (2,)


def test_worker_and_space(pilot, net, monkeypatch):
    with storage.worker_lock(pilot.workspace), pytest.raises(AcquisitionError, match="busy"):
        matches.run_years(pilot, "execute")
    monkeypatch.setattr(storage, "BUDGET", 1)
    with pytest.raises(AcquisitionError, match="budget"):
        matches.run_years(pilot, "execute")
    assert len(net.requests) == 8


@pytest.mark.parametrize("suffix", ["", "-journal", "-wal"])
def test_unsafe_index(pilot, suffix):
    path = Path(str(database(pilot)) + suffix)
    path.symlink_to(pilot.workspace / "outside")
    with pytest.raises(AcquisitionError, match="Unsafe global"):
        matches.run_years(pilot, "execute")
    assert not (pilot.workspace / "outside").exists()


def test_index_scale_and_process_exit(tmp_path):
    (tmp_path / "manifests").mkdir(mode=0o700)
    with inventory(tmp_path, False) as db, db:
        db.execute("INSERT INTO archives VALUES('one','test','{}','time')")
        for i in range(24000):
            mid = str(10000 + i)
            row = dict(match_id=mid, status="valid", revision=1, path=mid, event_counts=[[6]*40])
            record(db, "one", mid, mid, row, True)
    pid = os.fork()
    if not pid:
        with inventory(tmp_path, False) as db:
            db.execute("DELETE FROM matches")
            os._exit(17)
    assert os.waitpid(pid, 0)[1] == 17 << 8
    with inventory(tmp_path, False) as db:
        assert db.execute("SELECT count(*) FROM matches").fetchone() == (24000,)
        assert db.execute("PRAGMA cache_size").fetchone() == (-8192,)


def test_international_t20_preserves_source_type():
    row = inspect(game("T20"))
    assert str(matches.location(row)).startswith("international/t20i/")
    assert row["match_type"] == "T20" and row["format"] == "t20"


def test_report_counts_canonical_members_and_missing_id(pilot, net):
    obj = game("T20")
    obj["info"]["registry"]["people"].pop("A")
    obj["info"]["officials"] = {"umpires": ["C", "Missing"]}
    obj["info"]["registry"]["venues"] = {}
    net.queue.extend([archive({"51.json": game()}), archive({"81.json": obj})])
    matches.run_years(pilot, "execute")
    matches.run_years(pilot, "report")
    path, = pilot.workspace.rglob("coverage_*.json")
    summary = json.loads(path.read_bytes())
    assert summary["memberships"] == 7 and summary["canonical"] == 5
    assert summary["repeat_memberships"] == 2 and summary["extra_versions"] == 0
    assert summary["membership_frequency"] == {"1": 4, "3": 1}
    assert summary["archive_counts"]["cricsheet-2002"] == 1
    assert summary["groups"]["events"]["deliveries"] == 15
    assert summary["groups"]["format"]["t20i"] == 1
    for group in ("venues", "participants", "officials"):
        assert summary["identities"][group]["missing_id_references"] == 1
    assert summary["identities"]["officials"]["resolved"] == 1
    matches.run_years(pilot, "report")
    assert list(pilot.workspace.rglob("coverage_*.json")) == [path]


def test_unnamed_substitute_preserved():
    doc = game()
    fielder = {"substitute": True}
    doc["innings"][0]["overs"][0]["deliveries"][0]["wickets"] = [
        dict(kind="run out", player_out="B", fielders=[fielder])]
    row = inspect(doc)
    assert row["warnings"] == ["unnamed_substitute"]
    assert row["metrics"]["wickets"] == 1 and "name" not in fielder
    fielder.clear()
    assert inspect(doc)["status"] == "structurally_invalid"


def test_zero_legbye_keeps_run_balance():
    doc = game("MDM")
    ball = doc["innings"][0]["overs"][0]["deliveries"][-1]
    ball["extras"] = {"legbyes": 0}
    assert inspect(doc)["warnings"] == ["zero_legbyes"]
    for invalid in ({"legbyes": -1}, {"wides": 0}, {"legbyes": 1}):
        ball["extras"] = invalid
        assert inspect(doc)["status"] == "structurally_invalid"


def test_storage_recount_after_disappearing_file(monkeypatch, tmp_path, net):
    original = storage._measure
    calls = []

    def transient(*args):
        calls.append(1)
        if len(calls) == 1:
            raise FileNotFoundError
        return original(*args)

    monkeypatch.setattr(storage, "_measure", transient)
    assert storage.preflight(tmp_path, 1) > 0 and len(calls) == 2

    def unstable(*args):
        raise FileNotFoundError

    monkeypatch.setattr(storage, "_measure", unstable)
    with pytest.raises(AcquisitionError, match="Workspace changed"):
        storage.preflight(tmp_path, 1)


def test_disputed_player_held_out_of_attribution():
    doc = game("T20")
    doc["info"]["players"]["Two"].append("A")
    row = inspect(doc)
    assert row["status"] == "valid_with_warnings" and "roster_conflict" in row["warnings"]
    assert row["ambiguous_roster_ids"] == ["00000001"] and row["metrics"]["deliveries"] == 3
    row["path"] = "data/bronze/matches/international/t20i/men/2001/test.json"
    summary = matches.coverage.Coverage()
    summary.add(row, doc)
    report = summary.results({"people": set(doc["info"]["registry"]["people"].values()),
                              "venues": set()})
    assert report["disputed_roster_ids"] == 1
    assert report["identities"]["roster"]["resolved_outside_conflicts"] == 2


def test_prefixed_match_ids_and_traversal():
    from bronze.schema import delivery_id, inspect_match
    from conftest import MASTERS

    raw = json.dumps(game("T20")).encode()
    row = inspect_match(raw, "wi_123456", MASTERS)
    assert matches.location(row).name.endswith("_wi_123456.json")
    assert next(delivery_ids(row)) == "cricsheet:wi_123456:1:0:0:0"
    for mid in ["wi_../12", "wi_123456/1", "other_123456", "wi_123456:0", "wi_12345"]:
        assert inspect_match(raw, mid, MASTERS)["status"] == "quarantined"
        with pytest.raises(AcquisitionError):
            delivery_id(mid, 1, 0, 0, 0)


def test_pilot_cli_after_expansion(pilot, net, monkeypatch):
    import sys
    from data_collection.manifest import ROOT

    net.queue.extend([archive({"91.json": game("IT20")}), archive({"92.json": game("ODM")})])
    matches.run_years(pilot, "execute")
    before = list(net.requests)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr(cli, "Downloader", lambda: pilot)
    for option in ("--execute", "--verify", "--rebuild"):
        monkeypatch.setattr(sys, "argv", ["collect.py", "matches", "history", option])
        assert cli.main("collect") == 0
    assert before == net.requests


Q = WIKIDATA_IDS[0]


def body(qid=Q, **changes):
    entity = dict(id=qid, type="item", lastrevid=1, claims={})
    entity.update(changes)
    return json.dumps({"entities": {qid: entity}}).encode()


def reply(data, **options):
    return response(data, mime="application/json", **options)


@pytest.fixture
def service(net, monkeypatch):
    original = net.connection

    def wikidata(host, **kwargs):
        assert host == "www.wikidata.org"
        return original("cricsheet.org", **kwargs)

    monkeypatch.setattr("http.client.HTTPSConnection", wikidata)
    return net


@pytest.mark.parametrize("qid", ["../Q123", "Q1", Q + ".json", Q + "/a", Q + "?token"])
def test_allowlist(qid):
    with pytest.raises(AcquisitionError):
        wikidata.source(qid)


def test_scope():
    with pytest.raises(ValueError):
        replace(wikidata.source(Q), redirects=(wikidata.source(Q).source_url,))
    with pytest.raises(ValueError):
        replace(wikidata.source(Q), max_bytes=250001)


@pytest.mark.parametrize("raw", [body("Q1"), body(lastrevid=False), body(claims=[]),
                                 b'{"entities": {}, "entities": {}}', b"x" * 250001])
def test_bad_entity(raw):
    with pytest.raises((ValueError, AcquisitionError)):
        wikidata.parse(raw, Q)


def test_cache_and_retry(worker, service):
    service.queue.extend([reply(b"", status=429, headers="Retry-After: 6\r\n"), reply(body())])
    with wikidata.worker_lock(worker.workspace):
        item, record, raw = wikidata.retrieve(worker, Q, True)
        assert record["attempts"] == 2 and service.waits == [6]
        assert record["entity_id"] == item["id"] == Q
        assert record["license_id"] == "CC0-1.0" and record["acquired_at_utc"]
        assert raw == body() and wikidata.retrieve(worker, Q, False)[1] == record
        path = worker.workspace / record["local_path"]
        path.chmod(0o600)
        path.write_bytes(b"changed")
        with pytest.raises(AcquisitionError, match="SHA-256"):
            wikidata.retrieve(worker, Q, True)
    assert len(service.requests) == 2


@pytest.mark.parametrize("data", [reply(b"", status=403), reply(b"x" * 250001),
                                  response(b"<html>", mime="text/html")])
def test_refuse(worker, service, data):
    service.queue.append(data)
    with pytest.raises(AcquisitionError):
        wikidata.retrieve(worker, Q, True)
    assert len(service.requests) == 1


def test_storage(worker, service, monkeypatch):
    monkeypatch.setattr(wikidata, "LIMIT", wikidata.MIB - 1)
    with pytest.raises(AcquisitionError, match="headroom"):
        wikidata.retrieve(worker, Q, True)
    assert not service.requests


def claim(prop, value, rank="normal"):
    return {"rank": rank, "mainsnak": {"property": prop, "snaktype": "value",
            "datavalue": {"value": value, "type": "time"} if isinstance(value, dict)
            else {"type": "wikibase-entityid", "value": {"id": value}}}}


def fixture(kind="Q1366722"):
    time = dict(time="+1988-12-18T00:00:00Z", precision=11, calendarmodel="Q1985727")
    return wikidata.parse(body(claims={
        "P31": [claim("P31", kind)], "P641": [claim("P641", "Q5375")],
        "P585": [claim("P585", time)],
        "P1923": [claim("P1923", "Q5378062"), claim("P1923", "Q4823736")],
    }), Q)


def describe(entity):
    return wikidata.describe(entity, dict(entity_id=Q, acquired_at_utc="test",
                         acquisition_id="fixture", sha256="0"*64), {"2001-01-01": ["1"]})


@pytest.mark.parametrize("kind,category", wikidata.TYPES.items())
def test_class(kind, category):
    row = describe(fixture(kind))
    assert row["kind"] == category
    assert row["outcome"] == ("possible" if category == "matches" else "non_match")
    assert row["level"] == "unaccepted"


@pytest.mark.parametrize("precision,stamp", [(8, "unknown"), (9, "1988"), (10, "1988-12"),
                                             (11, "1988-12-18")])
def test_precision(precision, stamp):
    value = wikidata.values(fixture(), "P585")[0]
    value.update(precision=precision)
    assert wikidata.period(value) == stamp
    value.update(before=1)
    assert wikidata.period(value) == "unknown"


def test_conflict_and_rank():
    entity = fixture()
    claims = entity["claims"]
    claims["P31"].append(claim("P31", "Q500834"))
    assert describe(entity)["outcome"] == "conflicting"
    claims["P31"][1]["rank"] = "deprecated"
    claims["P1346"] = [claim("P1346", "Q1")]
    assert describe(entity)["outcome"] == "conflicting"
    del claims["P1346"]
    claims["P1923"][0]["mainsnak"]["snaktype"] = "somevalue"
    assert describe(entity)["outcome"] == "insufficient"
    claims["P585"].append(claim("P585", dict(wikidata.values(entity, "P585")[0], precision=9)))
    assert describe(entity)["outcome"] == "conflicting"


def test_reviewed_link():
    day = "1988-12-18"
    index = {day: ["1"]}
    assert wikidata.reconcile(fixture(), day, index)[0] == "possible"
    assert wikidata.reconcile(fixture(), day, index, reviewed_id="1")[0] == "confirmed_existing"
    assert wikidata.reconcile(fixture(), day, index, reviewed_id="2")[0] == "conflicting"
    index[day].append("2")
    assert wikidata.reconcile(fixture(), day, index)[2] == ["1", "2"]
    assert wikidata.reconcile(fixture(), day, index, reviewed_id="1")[0] != "confirmed_existing"


def test_no_promotion_of_changed_bytes():
    entity = fixture()
    entity["lastrevid"] = 1990592054
    entity["claims"].update(P276=[claim("P276", "Q330136")], P2094=[claim("P2094", "Q8031140")])
    assert describe(entity)["reason"] == "review changed evidence"


def test_duplicate_partition(worker, monkeypatch):
    monkeypatch.setattr(wikidata, "WIKIDATA_IDS", (Q, Q))
    with pytest.raises(AcquisitionError, match="partition"):
        wikidata.run(worker, execute=True)


def test_resume(worker, service, monkeypatch):
    root = worker.workspace
    (root / "data").mkdir(mode=0o700)
    (root / "data/bronze").mkdir(mode=0o700)
    monkeypatch.setattr(wikidata, "WIKIDATA_IDS", WIKIDATA_IDS[:2])
    monkeypatch.setattr("bronze.validation.inventory", lambda *args: nullcontext())
    monkeypatch.setattr(wikidata, "catalogue", lambda db: ({}, {}))
    service.queue.extend(reply(body(qid)) for qid in wikidata.WIKIDATA_IDS)
    with monkeypatch.context() as patch:
        def interrupt(*args):
            raise InterruptedError
        patch.setattr(wikidata, "_publish", interrupt)
        with pytest.raises(InterruptedError):
            wikidata.run(worker, execute=True)
    report = wikidata.run(worker, execute=True)
    assert json.loads(report.read_bytes())["acquired"] == 2
    assert wikidata.run(worker) == wikidata.run(worker, execute=True) == report
    assert len(service.requests) == 2
    assert (root / wikidata.BRONZE / "review" / (Q.lower() + ".json")).read_bytes() == body()
