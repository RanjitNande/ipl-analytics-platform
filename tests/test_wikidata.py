"""Labelled synthetic items and in-memory HTTP only."""

import json
from contextlib import nullcontext
from dataclasses import replace

import pytest

from data_collection import references as refs
from data_collection import wikidata as wd
from data_collection.sources import AcquisitionError, WIKIDATA_IDS
from test_download import net, response, worker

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
        wd.source(qid)


def test_scope():
    with pytest.raises(ValueError):
        replace(wd.source(Q), redirects=(wd.source(Q).source_url,))
    with pytest.raises(ValueError):
        replace(wd.source(Q), max_bytes=250001)


@pytest.mark.parametrize("raw", [body("Q1"), body(lastrevid=False), body(claims=[]),
                                 b'{"entities": {}, "entities": {}}', b"x" * 250001])
def test_bad_entity(raw):
    with pytest.raises((ValueError, AcquisitionError)):
        wd.parse(raw, Q)


def test_cache_and_retry(worker, service):
    service.queue.extend([reply(b"", status=429, headers="Retry-After: 6\r\n"), reply(body())])
    with wd.worker_lock(worker.workspace):
        item, record, raw = wd.retrieve(worker, Q, True)
        assert record["attempts"] == 2 and service.waits == [6]
        assert record["entity_id"] == item["id"] == Q
        assert record["license_id"] == "CC0-1.0" and record["acquired_at_utc"]
        assert raw == body() and wd.retrieve(worker, Q, False)[1] == record
        path = worker.workspace / record["local_path"]
        path.chmod(0o600)
        path.write_bytes(b"changed")
        with pytest.raises(AcquisitionError, match="SHA-256"):
            wd.retrieve(worker, Q, True)
    assert len(service.requests) == 2


@pytest.mark.parametrize("data", [reply(b"", status=403), reply(b"x" * 250001),
                                  response(b"<html>", mime="text/html")])
def test_refuse(worker, service, data):
    service.queue.append(data)
    with pytest.raises(AcquisitionError):
        wd.retrieve(worker, Q, True)
    assert len(service.requests) == 1


def test_storage(worker, service, monkeypatch):
    monkeypatch.setattr(wd, "LIMIT", wd.MIB - 1)
    with pytest.raises(AcquisitionError, match="headroom"):
        wd.retrieve(worker, Q, True)
    assert not service.requests


def claim(prop, value, rank="normal"):
    return {"rank": rank, "mainsnak": {"property": prop, "snaktype": "value",
            "datavalue": {"value": value, "type": "time"} if isinstance(value, dict)
            else {"type": "wikibase-entityid", "value": {"id": value}}}}


def fixture(kind="Q1366722"):
    time = dict(time="+1988-12-18T00:00:00Z", precision=11, calendarmodel="Q1985727")
    return wd.parse(body(claims={
        "P31": [claim("P31", kind)], "P641": [claim("P641", "Q5375")],
        "P585": [claim("P585", time)],
        "P1923": [claim("P1923", "Q5378062"), claim("P1923", "Q4823736")],
    }), Q)


def describe(entity):
    return refs.describe(entity, dict(entity_id=Q, acquired_at_utc="test",
                         acquisition_id="fixture", sha256="0"*64), {"2001-01-01": ["1"]})


@pytest.mark.parametrize("kind,category", refs.TYPES.items())
def test_class(kind, category):
    row = describe(fixture(kind))
    assert row["kind"] == category
    assert row["outcome"] == ("possible" if category == "matches" else "non_match")
    assert row["level"] == "unaccepted"


@pytest.mark.parametrize("precision,stamp", [(8, "unknown"), (9, "1988"), (10, "1988-12"),
                                             (11, "1988-12-18")])
def test_precision(precision, stamp):
    value = refs.values(fixture(), "P585")[0]
    value.update(precision=precision)
    assert refs.period(value) == stamp
    value.update(before=1)
    assert refs.period(value) == "unknown"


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
    claims["P585"].append(claim("P585", dict(refs.values(entity, "P585")[0], precision=9)))
    assert describe(entity)["outcome"] == "conflicting"


def test_reviewed_link():
    day = "1988-12-18"
    index = {day: ["1"]}
    assert refs.reconcile(fixture(), day, index)[0] == "possible"
    assert refs.reconcile(fixture(), day, index, reviewed_id="1")[0] == "confirmed_existing"
    assert refs.reconcile(fixture(), day, index, reviewed_id="2")[0] == "conflicting"
    index[day].append("2")
    assert refs.reconcile(fixture(), day, index)[2] == ["1", "2"]
    assert refs.reconcile(fixture(), day, index, reviewed_id="1")[0] != "confirmed_existing"


def test_no_promotion_of_changed_bytes():
    entity = fixture()
    entity["lastrevid"] = 1990592054
    entity["claims"].update(P276=[claim("P276", "Q330136")], P2094=[claim("P2094", "Q8031140")])
    assert describe(entity)["reason"] == "review changed evidence"


def test_duplicate_partition(worker, monkeypatch):
    monkeypatch.setattr(wd, "WIKIDATA_IDS", (Q, Q))
    with pytest.raises(AcquisitionError, match="partition"):
        wd.run(worker, execute=True)


def test_resume(worker, service, monkeypatch):
    root = worker.workspace
    (root / "data").mkdir(mode=0o700)
    (root / "data/bronze").mkdir(mode=0o700)
    monkeypatch.setattr(wd, "WIKIDATA_IDS", WIKIDATA_IDS[:2])
    monkeypatch.setattr("data_collection.year_index.inventory", lambda *args: nullcontext())
    monkeypatch.setattr(refs, "catalogue", lambda db: ({}, {}))
    service.queue.extend(reply(body(qid)) for qid in wd.WIKIDATA_IDS)
    with monkeypatch.context() as patch:
        def interrupt(*args):
            raise InterruptedError
        patch.setattr(wd, "_publish", interrupt)
        with pytest.raises(InterruptedError):
            wd.run(worker, execute=True)
    report = wd.run(worker, execute=True)
    assert json.loads(report.read_bytes())["acquired"] == 2
    assert wd.run(worker) == wd.run(worker, execute=True) == report
    assert len(service.requests) == 2
    assert (root / wd.BRONZE / "review" / (Q.lower() + ".json")).read_bytes() == body()
