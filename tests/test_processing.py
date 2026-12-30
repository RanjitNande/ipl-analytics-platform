"""Synthetic Bronze records only. Exercise real SQLite, manifests and offline restarts."""

import json
from pathlib import Path

import pytest

from data_collection import processing as p, storage, year_index
from data_collection.sources import AcquisitionError
from test_download import net, worker
from test_history import MASTERS, game, prepared


@pytest.fixture
def release(tmp_path, monkeypatch):
    # The temporary test filesystem is smaller than the native production reserve.
    monkeypatch.setattr(storage, "RESERVE", 0)
    monkeypatch.setattr(storage, "available_memory", lambda: 4 * storage.GIB)
    monkeypatch.setattr(p, "available_memory", storage.available_memory)
    monkeypatch.setattr(p, "BATCH", 1)
    monkeypatch.setattr(p, "READY", "fe76ab661c49c810347d3822ae2961db1cdf76faff1e08bd78f99ceef6c46051")
    root = tmp_path
    (root / "data").mkdir(mode=0o700)
    games = {}
    for mid in ("51", "52"):
        raw = p.encode(game())
        if mid == "52":
            raw += b"\n"
        path = f"data/bronze/matches/fixture_{mid}.json"
        p.save(root, Path(path), raw)
        rules = dict(match="recorded", competition="provisional", official_career="review",
                     warnings=["review"], holds={"overs": [1]})
        games[mid] = dict(level="L1", canonical="cricsheet:" + mid, revision=1, path=path,
                          sha256=p.sha(raw), archives=["annual", "pilot"], venue_id="00000004",
                          format="Test", scope="international", competition="example",
                          edition_or_series="fixture", status="provider_numbered",
                          missing_fields=True, eligibility=rules)
    (root / p.BRONZE / "manifests").mkdir(mode=0o700)
    archives = {}
    with year_index.inventory(root / p.BRONZE, False) as db, db:
        for aid, source in (("annual", "cricsheet-2001"), ("pilot", "cricsheet-hnd")):
            archives[aid] = dict(source_id=source, sha256=p.sha(aid.encode()))
            year_index.checkpoint(db, aid, archives[aid], False)
            for mid, item in games.items():
                row = p.inspect_match((root / item["path"]).read_bytes(), mid, MASTERS)
                year_index.record(db, aid, mid + ".json", item["sha256"], dict(row, path=item["path"]), True)
    reference = dict(analytics="excluded", path="data/bronze/reference.json",
                     source=dict(local_path="data/downloads/reference.json"), sha256=p.sha(b"{}"))
    for path in (reference["path"], reference["source"]["local_path"]):
        p.save(root, Path(path), b"{}")
    snapshot = dict(matches=games, originals=dict(receipts={}, canonical=2, memberships=4),
                    levels=dict(L1=2, L4=1), references={"Q1": reference},
                    readiness=dict(totals=dict(deliveries=6)))
    raw = p.encode(snapshot)
    monkeypatch.setattr(p.players, "HISTORY", p.sha(raw))
    p.save(root, p.HISTORY, raw)
    for name, key in (("quality", "QUALITY"), ("competitions", "COVERAGE"), ("coverage", "PILOT")):
        monkeypatch.setattr(p, key, p.sha(b"{}"))
        p.save(root, p.report_path(name, p.sha(b"{}"), wikidata=name == "coverage"), b"{}")
    monkeypatch.setattr(p, "sources", lambda *args: (archives, {}, MASTERS))
    monkeypatch.setattr(p, "profiles", lambda *args: {})
    return root, games


def test_release_and_restart(release, monkeypatch):
    root, games = release
    with pytest.raises(AcquisitionError, match="Missing batch"):
        p.run(root, verify=True)
    assert not (root / p.OUTPUT).exists()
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
    assert len(list((root / p.OUTPUT).rglob("*.jsonl"))) == 1
    assert not list((root / p.OUTPUT).glob("ready*"))
    result = p.run(root)
    assert result["matches"] == 2 and result["memberships"] == 4 and result["deliveries"] == 6
    ready = json.loads((root / result["path"]).read_bytes())
    assert ready["levels"] == {"L1": 2, "L4": 1}
    for mid, batch in zip(games, ready["batches"], strict=True):
        raw = (root / batch["path"]).read_bytes()
        assert p.sha(raw) == batch["sha256"]
        row = json.loads(raw)
        assert row["match_id"] == mid and row["archives"] == ["annual", "pilot"]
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
        p.save(root, Path(games["51"]["path"]), b"private bad record")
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
    "DELETE FROM members WHERE archive='pilot'",
    "UPDATE versions SET revision=2",
    "UPDATE versions SET details=json_set(details,'$.schema','9.0')",
    "UPDATE archives SET source='other'",
])
def test_unreviewed_index_changes_block_publication(release, sql):
    root, _ = release
    with year_index.inventory(root / p.BRONZE, False) as db, db:
        db.execute(sql)
    with pytest.raises(AcquisitionError, match="Review"):
        p.run(root)
    assert not list((root / p.OUTPUT).glob("ready*"))


def test_conflicting_manifest_is_not_replaced(release):
    root, _ = release
    p.run(root)
    path = next((root / p.OUTPUT).rglob("*.jsonl"))
    path.unlink()
    p.save(root, path.relative_to(root), b"wrong")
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
    assert not (root / p.OUTPUT).exists()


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
        (p.PROFILES, p.discovery, "PROFILES", people),
        (p.PORTRAITS, p.collection_audit, "PORTRAITS", dict(images=[], missing=[pid])),
        (p.STADIUMS, p.collection_audit, "STADIUMS", stadiums),
    ):
        payload = p.encode(document)
        p.save(tmp_path, path, payload)
        monkeypatch.setattr(module, key, p.sha(payload))
    monkeypatch.setattr(p.collection_audit, "PREVIEWS", p.sha(p.encode({})))
    masters = dict(people={pid}, venues=set() if fault == "wrong_register" else {vid})
    if fault:
        with pytest.raises(AcquisitionError, match="Check"):
            p.profiles(tmp_path, snapshot, masters, True)
    else:
        profiles = p.profiles(tmp_path, snapshot, masters, True)
        assert profiles["players"]["groups"] == {"roster": 1}
        assert profiles["stadiums"]["rows"] == 1
        assert profiles["stadiums"]["images"] == profiles["portraits"]["images"] == 0


def test_verify_rejects_missing_reference(release):
    root, _ = release
    (root / "data/bronze/reference.json").unlink()
    with pytest.raises(AcquisitionError, match="Missing input"):
        p.run(root, verify=True)
    assert not (root / p.OUTPUT).exists()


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
    monkeypatch.setattr(p, "READY", "0" * 64)
    with pytest.raises(AcquisitionError, match="Unexpected Bronze release"):
        p.run(root)
    assert not list((root / p.OUTPUT).glob("ready*"))


def test_unsafe_catalogue_is_held_by_reference(release):
    root, _ = release
    (root / p.INDEX).chmod(0o644)
    with pytest.raises(AcquisitionError, match="Unsafe global inventory"):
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
    archives, tables, masters = p.sources(root, receipts, True)
    assert len(archives) == 1 and masters == MASTERS
    assert tables["people"]["rows"] == 3 and tables["names"]["rows"] == 2
    aliases = Path(tables["names"]["path"])
    (root / aliases).unlink()
    p.save(root, aliases, b"invalid")
    with pytest.raises(AcquisitionError, match="checksum mismatch"):
        p.sources(root, receipts, False)
    issue, = (root / "data/quarantine").rglob("*.json")
    assert json.loads(issue.read_bytes())["source"] == str(aliases)
    assert len(net.requests) == before
