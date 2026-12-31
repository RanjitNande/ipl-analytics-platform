"""Disposable Bronze integration records. Simulate the provider, never the validators."""

import json
import sqlite3
from pathlib import Path

import pytest

from bronze import processing as p, validation
from bronze.recovery import Inputs
from common import storage
from common.security import AcquisitionError
from conftest import MASTERS, approve, release_archive
from data_collection.wikimedia import save


def test_release_and_restart(release, monkeypatch):
    root, games = release
    with pytest.raises(AcquisitionError, match="Missing"):
        p.run(root, verify=True)
    assert not list((root / p.OUTPUT).rglob("*.jsonl"))
    inspected = []
    original = p.inspect_match

    def interrupt(data, mid, masters):
        inspected.append(mid)
        if len(inspected) == 2:
            raise KeyboardInterrupt
        return original(data, mid, masters)

    monkeypatch.setattr(p, "inspect_match", interrupt)
    with pytest.raises(KeyboardInterrupt):
        p.run(root)
    assert len(list((root / p.OUTPUT).rglob("*.part"))) == 1
    assert not list((root / p.OUTPUT).glob("ready*"))
    result = p.run(root)
    assert result["matches"] == 2 and result["memberships"] == 4 and result["deliveries"] == 6
    ready = json.loads((root / result["path"]).read_bytes())
    assert ready["levels"] == {"L1": 2, "L4": 1}
    for mid, batch in zip(games, ready["batches"], strict=True):
        raw = (root / batch["path"]).read_bytes()
        assert p.sha(raw) == batch["sha256"]
        row = json.loads(raw)
        assert row["match_id"] == mid and row["archives"] == games[mid]["archives"]
        assert row["official_career"] == "review" and row["warnings"] == ["review"]
        assert json.loads(row["holds_json"]) == games[mid]["eligibility"]["holds"]
        assert "innings" not in row
    times = {f: f.stat().st_mtime_ns for f in root.rglob("*") if f.is_file()}
    assert p.run(root) == p.run(root, verify=True) == result
    assert inspected == ["51", "52", "52"]
    assert times == {f: f.stat().st_mtime_ns for f in times}


@pytest.mark.parametrize("fault", ["changed", "missing", "link", "alias", "writable"])
def test_rechecks_even_cached_bytes(release, fault):
    root, games = release
    result = p.run(root)
    path = root / games["51"]["path"]
    original = path.read_bytes()
    path.rename(root / "original")
    if fault == "changed":
        save(root, Path(games["51"]["path"]), b"private bad record")
    elif fault == "link":
        path.symlink_to(root / "original")
    elif fault == "alias":
        path.hardlink_to(root / "original")
    elif fault == "writable":
        path.write_bytes(original)
    with pytest.raises(AcquisitionError):
        p.run(root, verify=True)
    assert not (root / "data/quarantine").exists()
    for _ in range(2):
        with pytest.raises(AcquisitionError, match="Review"):
            p.run(root)
    issue, = (root / "data/quarantine").rglob("*.json")
    assert b"private bad record" not in issue.read_bytes()
    assert json.loads(issue.read_bytes())["expected_sha256"] == p.sha(original)
    path.unlink(missing_ok=True)
    (root / "original").rename(path)
    assert p.run(root) == result


@pytest.mark.parametrize("sql", [
    "UPDATE matches SET canonical=NULL",
    "DELETE FROM members WHERE archive=(SELECT min(id) FROM archives)",
    "UPDATE versions SET revision=2",
    "UPDATE versions SET details=json_set(details,'$.schema','9.0')",
    "UPDATE archives SET source='other'",
])
def test_unreviewed_index_changes_block_publication(release, sql):
    root, _ = release
    with validation.inventory(root / p.BRONZE, False) as db, db:
        db.execute(sql)
    with pytest.raises(AcquisitionError, match="Review"):
        p.run(root)
    assert not list((root / p.OUTPUT).glob("ready*"))


def test_conflicting_manifest_is_not_replaced(release):
    root, _ = release
    p.run(root)
    path = next((root / p.OUTPUT).rglob("*.jsonl"))
    path.unlink()
    save(root, path.relative_to(root), b"wrong")
    with pytest.raises(AcquisitionError, match="Conflicting"):
        p.run(root)
    assert path.read_bytes() == b"wrong"


def test_reserves_and_worker_lock(release, monkeypatch):
    root, _ = release
    with storage.worker_lock(root), pytest.raises(AcquisitionError, match="busy"):
        p.run(root)
    monkeypatch.setattr(p, "available_memory", lambda: storage.GIB)
    with pytest.raises(AcquisitionError, match="Memory reserve"):
        p.run(root)
    assert not list((root / p.OUTPUT).rglob("*.jsonl"))


@pytest.mark.parametrize("fault", [None, "stale", "held_player", "held_venue", "wrong_register"])
def test_profile_links(tmp_path, monkeypatch, fault):
    monkeypatch.setattr(storage, "RESERVE", 0)
    (tmp_path / "data").mkdir(mode=0o700)
    pid, vid = "00000001", "00000004"
    roles = {"roster": 1}
    snapshot = dict(matches={"51": dict(venue_id=vid)},
                    readiness=dict(people={pid: dict(group="roster", match_counts=roles)}))
    player = dict(group="roster", player_id=pid, status="identity_review", roles=roles, holds=["51"])
    venue = dict(register=dict(identifier=vid, matches=1), status="competing identities", views=[])
    if fault == "held_player":
        player.update(profile={"name": "fixture"}, wikidata="Q1")
    if fault == "held_venue":
        venue.update(profile={"wikidata": "Q2"})
    people = dict(history="prior" if fault == "stale" else p.players.HISTORY, profiles={pid: player})
    stadiums = dict(history=p.players.HISTORY, venues={vid: venue}, images=[])
    for path, module, key, document in (
        (p.PROFILES, p.photos, "PROFILES", people),
        (p.PORTRAITS, p.media_audit, "PORTRAITS", dict(images=[], missing=[pid])),
        (p.STADIUMS, p.media_audit, "STADIUMS", stadiums),
    ):
        payload = p.encode(document)
        save(tmp_path, path, payload)
        monkeypatch.setattr(module, key, p.sha(payload))
    monkeypatch.setattr(p.media_audit, "PREVIEWS", p.sha(p.encode({})))
    masters = dict(people={pid}, venues=set() if fault == "wrong_register" else {vid})
    if fault:
        with pytest.raises(AcquisitionError, match="Check"):
            p.profiles(Inputs(tmp_path), snapshot, masters, True)
    else:
        profiles = p.profiles(Inputs(tmp_path), snapshot, masters, True)
        assert profiles["players"]["groups"] == {"roster": 1}
        assert profiles["stadiums"]["rows"] == 1
        assert profiles["stadiums"]["images"] == profiles["portraits"]["images"] == 0


def test_verify_rejects_missing_reference(release):
    root, _ = release
    (root / "data/bronze/reference.json").unlink()
    with pytest.raises(AcquisitionError, match="Missing input"):
        p.run(root, verify=True)
    assert not list((root / p.OUTPUT).rglob("*.jsonl"))


def test_no_fallback_to_previous_success(release):
    root, _ = release
    ready = root / p.run(root)["path"]
    ready.unlink()
    with pytest.raises(AcquisitionError, match="Missing"):
        p.run(root, verify=True)
    assert not ready.exists()
    assert root / p.run(root)["path"] == ready


def test_unapproved_result_cannot_release_batches(release, monkeypatch):
    root, _ = release
    monkeypatch.setattr(p, "VERSION", p.VERSION + 1)
    with pytest.raises(AcquisitionError, match="Unapproved validation"):
        p.run(root)
    assert not (root / p.OUTPUT).exists()


def test_unsafe_catalogue_is_held_by_reference(release):
    root, _ = release
    (root / p.INDEX).chmod(0o644)
    with pytest.raises(AcquisitionError, match="Unsafe Bronze input"):
        p.run(root)
    issue, = (root / "data/quarantine").rglob("*.json")
    assert json.loads(issue.read_bytes())["source"] == p.INDEX


def test_register_lineage_and_corruption(prepared, net):
    root = prepared.workspace
    receipts = {}
    for record in p.manifest.observations(root / "data/downloads/manifests"):
        item = p.provenance(record)
        name = item["source_id"].removeprefix("cricsheet-")
        if name in p.REGISTERS:
            item["bronze"] = str(p.BRONZE / p.REGISTERS[name])
        receipts[record["acquisition_id"]] = item
    before = len(net.requests)
    archives, tables, masters = p.sources(Inputs(root), receipts, True)
    assert len(archives) == 1 and masters == MASTERS
    assert tables["people"]["rows"] == 3 and tables["names"]["rows"] == 2
    aliases = Path(tables["names"]["path"])
    (root / aliases).unlink()
    save(root, aliases, b"invalid")
    with pytest.raises(AcquisitionError, match="checksum mismatch"):
        p.sources(Inputs(root), receipts, False)
    issue, = (root / "data/quarantine").rglob("*.json")
    assert json.loads(issue.read_bytes())["source"] == str(aliases)
    assert len(net.requests) == before


def test_new_catalogue_enforces_member_keys(release):
    root, games = release
    with validation.inventory(root / p.BRONZE, False) as db:
        row = [games["51"]["archives"][0], "51.json", "51", games["51"]["sha256"]]
        for index in range(4):
            invalid = row.copy()
            invalid[index] = None
            with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
                db.execute("INSERT INTO members VALUES(?,?,?,?)", invalid)
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            db.execute("INSERT INTO members VALUES(?,?,?,?)", row)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute("INSERT INTO members VALUES(?,?,?,?)", (row[0], "99.json", "99", row[3]))


@pytest.mark.parametrize("problem", ["null", "extra", "wrong_digest", "missing", "duplicate"])
def test_legacy_member_reconciliation(release, problem):
    root, games = release
    p.run(root)
    with validation.inventory(root / p.BRONZE, False) as db, db:
        # Reproduce the nullable legacy index and a damaged index without a unique key.
        db.execute("ALTER TABLE members RENAME TO saved")
        db.execute("CREATE TABLE members AS SELECT * FROM saved")
        db.execute("DROP TABLE saved")
        aid = games["51"]["archives"][0]
        if problem == "null":
            db.execute("INSERT INTO members VALUES(?,'999.json','999',NULL)", (aid,))
        elif problem == "extra":
            db.execute("INSERT INTO members VALUES(?,'999.json','51',?)", (aid, games["51"]["sha256"]))
        elif problem == "wrong_digest":
            db.execute("UPDATE members SET digest=? WHERE match_id='51'", (games["52"]["sha256"],))
        elif problem == "missing":
            db.execute("DELETE FROM members WHERE match_id='51'")
        else:
            db.execute("INSERT INTO members SELECT * FROM members LIMIT 1")
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    for verify in (False, True):
        with pytest.raises(AcquisitionError, match="member"):
            p.run(root, verify)


@pytest.mark.parametrize("field,value", [
    ("members", 999), ("expanded", -1), ("notices", {}), ("registers", {}),
    ("notices", {"README.txt": "0" * 64}), ("unexpected", "x" * 17000),
])
def test_archive_summary_rebuilt_from_zip(release, field, value):
    root, _ = release
    with validation.inventory(root / p.BRONZE, False) as db, db:
        aid, raw = db.execute("SELECT id,summary FROM archives LIMIT 1").fetchone()
        summary = json.loads(raw)
        summary[field] = value
        db.execute("UPDATE archives SET summary=? WHERE id=?", (json.dumps(summary), aid))
    with pytest.raises(AcquisitionError, match="archive summary"):
        p.run(root)
    assert not (root / p.OUTPUT).exists()


def test_oversized_archive_summary_is_bounded(release):
    root, _ = release
    with validation.inventory(root / p.BRONZE, False) as db, db:
        db.execute("UPDATE archives SET summary=json_set(summary,'$.extra',?)", ("x" * 1048576,))
    with pytest.raises(AcquisitionError, match="Review"):
        p.run(root)
    assert not (root / p.OUTPUT).exists()


def test_unapproved_snapshot_stops_before_staging(release, monkeypatch):
    root, _ = release
    monkeypatch.setattr(p.players, "HISTORY", "0" * 64)
    with pytest.raises(AcquisitionError, match="Unapproved"):
        p.run(root)
    assert not (root / p.OUTPUT).exists()


def test_identical_match_cannot_span_calendar_archives(release, worker, net, monkeypatch):
    root, games = release
    snapshot = json.loads((root / p.HISTORY).read_bytes())
    receipts = snapshot["originals"]["receipts"]
    registers = {r["source_id"]: k for k, r in receipts.items() if "bronze" in r}
    raw = (root / games["51"]["path"]).read_bytes()
    aid, summary = release_archive(worker, net, "cricsheet-2003", {"51": raw}, registers, receipts)
    with validation.inventory(root / p.BRONZE, False) as db, db:
        validation.checkpoint(db, aid, summary, False)
        details, = db.execute("SELECT details FROM versions WHERE match_id='51'").fetchone()
        validation.record(db, aid, "51.json", p.sha(raw), json.loads(details), True)
    snapshot["originals"]["memberships"] += 1
    snapshot["matches"]["51"]["archives"] = sorted(games["51"]["archives"] + [aid])
    approve(root, snapshot, monkeypatch)
    with pytest.raises(AcquisitionError, match="annual membership"):
        p.run(root)
    assert not (root / p.OUTPUT).exists()


@pytest.mark.parametrize("stamp", [
    "invalid-time", "x" * 200000, "2026-02-30T12:00:00.000000+00:00",
    "2026-12-28T00:00:00.000000+05:30", "2026-12-28 00:00:00.000000+00:00",
], ids=["text", "oversized", "day", "offset", "separator"])
def test_bad_archive_timestamp_blocks_cached_release(release, stamp):
    root, _ = release
    p.run(root)
    with sqlite3.connect(root / p.INDEX) as db:
        db.execute("UPDATE archives SET detected=?", (stamp,))
    for verify in (True, False):
        with pytest.raises(AcquisitionError, match="archive summary|timestamp"):
            p.run(root, verify)
