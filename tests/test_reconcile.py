"""Synthetic snapshot, evidence and hold checks. No network or local match inputs."""

import copy
import hashlib

import pytest

from data_collection import eligibility as rules
from data_collection import reconcile as r
from data_collection.sources import AcquisitionError
from test_history import game, inspect
from test_quality import add, audit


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
    monkeypatch.setattr(r.history, "check_disk", lambda *_: None)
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
