"""Disposable Bronze integration records. Simulate the provider, never the validators."""

import io
import json
import os
import signal
import sqlite3
import uuid
import zipfile
from pathlib import Path

import pytest

from data_collection import bronze_index, processing as p, releases, storage, year_index
from data_collection.bronze_io import Inputs, Publication
from data_collection.sources import AcquisitionError
from data_collection.wikimedia import save
from test_download import net, response, worker
from test_history import MASTERS, game, prepared
from test_pilot import csvs


def archive(worker, net, source, documents, registers, receipts):
    buffer = io.BytesIO()
    notice = source.encode()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("README.txt", notice)
        for mid, raw in documents.items():
            package.writestr(mid + ".json", raw)
    net.queue.append(response(buffer.getvalue(), mime="application/zip"))
    record = worker.acquire(source, refresh=True)
    aid = record["acquisition_id"]
    receipts[aid] = p.provenance(record)
    (worker.workspace / record["local_path"]).chmod(0o400)
    summary = dict(source_id=source, sha256=record["sha256"], members=len(documents),
                   registers=registers, notices={"README.txt": p.sha(notice)},
                   expanded=len(notice) + sum(map(len, documents.values())))
    return aid, summary


def approve(root, snapshot, monkeypatch):
    """Pin the synthetic inputs just as a reviewed source release would be pinned."""
    raw = p.encode(snapshot)
    monkeypatch.setattr(p.players, "HISTORY", p.sha(raw))
    monkeypatch.setattr(p, "HISTORY", p.report_path("historical_manifest", p.sha(raw)))
    save(root, p.HISTORY, raw)
    with year_index.inventory(root / p.BRONZE, True) as db:
        monkeypatch.setattr(p, "APPROVED", {(p.players.HISTORY, p.VERSION): bronze_index.version_digest(db)})
    people = {pid: dict(player_id=pid, group="roster", roles=role["match_counts"],
                        holds=[], status="unlinked")
              for pid, role in snapshot["readiness"]["people"].items()}
    venue = dict(register=dict(identifier="00000004", matches=2), status="unlinked", views=[])
    for path, module, key, document in (
        (p.PROFILES, p.discovery, "PROFILES", dict(history=p.players.HISTORY, profiles=people)),
        (p.PORTRAITS, p.collection_audit, "PORTRAITS", dict(images=[], missing=sorted(people))),
        (p.STADIUMS, p.collection_audit, "STADIUMS",
         dict(history=p.players.HISTORY, venues={"00000004": venue}, images=[])),
    ):
        payload = p.encode(document)
        (root / path).unlink(missing_ok=True)
        save(root, path, payload)
        monkeypatch.setattr(module, key, p.sha(payload))
    monkeypatch.setattr(p.collection_audit, "PREVIEWS", p.sha(p.encode({})))


@pytest.fixture
def release(worker, net, monkeypatch):
    # The test filesystem is smaller than the native disk reserve.
    monkeypatch.setattr(p, "available_memory", storage.available_memory)
    monkeypatch.setattr(bronze_index, "available_memory", storage.available_memory)
    monkeypatch.setattr(p, "BATCH", 1)
    root = worker.workspace
    worker.sources.update(p.history.sources(worker))
    receipts, registers = {}, {}
    for name, csv in csvs(root).items():
        key = "cricsheet-" + name
        net.queue.append(response(csv.read_bytes()))
        record = worker.acquire(key)
        aid = registers[key] = record["acquisition_id"]
        path = p.BRONZE / p.REGISTERS[name]
        receipts[aid] = dict(p.provenance(record), bronze=str(path))
        obj = root / record["local_path"]
        obj.chmod(0o400)
        (root / name).hardlink_to(obj)
        save(root, path, csv.read_bytes())
    documents = {"51": p.encode(game()), "52": p.encode(game("ODI"))}
    archives = dict(archive(worker, net, key, documents, registers, receipts)
                    for key in ("cricsheet-2001", "cricsheet-hnd"))
    games = {}
    (root / p.BRONZE / "manifests").mkdir(mode=0o700)
    with year_index.inventory(root / p.BRONZE, False) as db, db:
        for aid, summary in archives.items():
            year_index.checkpoint(db, aid, summary, False)
        for mid, raw in documents.items():
            path = f"data/bronze/matches/fixture_{mid}.json"
            save(root, Path(path), raw)
            rules = dict(match="recorded", competition="provisional", official_career="review",
                         warnings=["review"], holds={"overs": [1]})
            games[mid] = dict(level="L1", canonical="cricsheet:" + mid, revision=1, path=path,
                              sha256=p.sha(raw), archives=sorted(archives), venue_id="00000004",
                              format=json.loads(raw)["info"]["match_type"], scope="international",
                              competition="example", edition_or_series="fixture",
                              status="provider_numbered", missing_fields=False, eligibility=rules)
            row = dict(p.inspect_match(raw, mid, MASTERS), path=path)
            for aid in archives:
                year_index.record(db, aid, mid + ".json", p.sha(raw), row, True)
    ref = dict(analytics="excluded", path="data/bronze/reference.json",
               source=dict(local_path="data/downloads/reference.json"), sha256=p.sha(b"{}"))
    for path in (ref["path"], ref["source"]["local_path"]):
        save(root, Path(path), b"{}")
    roles = {pid: dict(group="roster", match_counts={"roster": 2}) for pid in MASTERS["people"]}
    snapshot = dict(matches=games, originals=dict(receipts=receipts, canonical=2, memberships=4),
                    levels=dict(L1=2, L4=1), references={"Q1": ref},
                    readiness=dict(totals=dict(deliveries=6), people=roles))
    for name, key in (("quality", "QUALITY"), ("competitions", "COVERAGE"), ("coverage", "PILOT")):
        monkeypatch.setattr(p, key, p.sha(b"{}"))
        save(root, p.report_path(name, p.sha(b"{}"), wikidata=name == "coverage"), b"{}")
    snapshot.update(quality=p.QUALITY, coverage=p.COVERAGE, pilot=p.PILOT)
    approve(root, snapshot, monkeypatch)
    return root, games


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
        (p.PROFILES, p.discovery, "PROFILES", people),
        (p.PORTRAITS, p.collection_audit, "PORTRAITS", dict(images=[], missing=[pid])),
        (p.STADIUMS, p.collection_audit, "STADIUMS", stadiums),
    ):
        payload = p.encode(document)
        save(tmp_path, path, payload)
        monkeypatch.setattr(module, key, p.sha(payload))
    monkeypatch.setattr(p.collection_audit, "PREVIEWS", p.sha(p.encode({})))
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


@pytest.mark.parametrize("target", ["batch_", "ready_"])
@pytest.mark.parametrize("point", ["before_link", "after_link", "before_cleanup", "after_cleanup"])
def test_killed_writer_restarts(release, target, point):
    """Kill a real child with no context manager unwinding, including the two-link window."""
    root, _ = release
    pid = os.fork()
    if not pid:
        real_link, real_unlink = os.link, os.unlink

        def link(source, dest, **options):
            selected = Path(dest).name.startswith(target)
            if selected and point == "before_link":
                os._exit(91)
            real_link(source, dest, **options)
            if selected and point == "after_link":
                os._exit(91)

        def unlink(path, **options):
            selected = Path(path).name.startswith("." + target)
            if selected and point == "before_cleanup":
                os._exit(91)
            real_unlink(path, **options)
            if selected and point == "after_cleanup":
                os._exit(91)

        os.link, os.unlink = link, unlink
        try:
            p.run(root)
        finally:
            os._exit(92)

    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 91
    output = root / p.OUTPUT
    if point != "after_cleanup" or target == "batch_":
        with pytest.raises(AcquisitionError):
            p.run(root, verify=True)
    if point in ("after_link", "before_cleanup"):
        assert next(output.rglob(target + "*")).stat().st_nlink == 2
    result = p.run(root)
    assert p.run(root, verify=True) == result
    assert not list(output.rglob("*.part"))
    assert all(f.stat().st_nlink == 1 for f in output.rglob("*") if f.is_file())


def test_verified_stage_and_sync_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "RESERVE", 0)
    output = Publication(tmp_path, Path("data/bronze/example.json"), b"verified", False)
    output.stage.write_bytes(b"bad")
    output.stage.chmod(0o600)
    with pytest.raises(AcquisitionError, match="Conflicting"):
        output.publish()
    assert output.stage.read_bytes() == b"bad" and not output.path.exists()
    output.stage.write_bytes(b"ver")
    with monkeypatch.context() as patch:
        def fail(fd):
            raise OSError("synthetic fsync failure")
        patch.setattr(os, "fsync", fail)
        with pytest.raises(OSError):
            output.publish()
    assert not output.path.exists()
    output.publish()
    assert output.path.read_bytes() == b"verified" and not output.stage.exists()


def test_stage_recovery_refuses_unknown_alias(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "RESERVE", 0)
    output = Publication(tmp_path, Path("data/bronze/example.json"), b"verified", False)
    output.prepare()
    os.link(output.stage, output.path)
    unrelated = tmp_path / "other"
    os.link(output.path, unrelated)
    with pytest.raises(AcquisitionError, match="Unsafe publication"):
        output.publish()
    assert unrelated.read_bytes() == b"verified" and output.stage.exists()


def test_new_catalogue_enforces_member_keys(release):
    root, games = release
    with year_index.inventory(root / p.BRONZE, False) as db:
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
    with year_index.inventory(root / p.BRONZE, False) as db, db:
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
    with year_index.inventory(root / p.BRONZE, False) as db, db:
        aid, raw = db.execute("SELECT id,summary FROM archives LIMIT 1").fetchone()
        summary = json.loads(raw)
        summary[field] = value
        db.execute("UPDATE archives SET summary=? WHERE id=?", (json.dumps(summary), aid))
    with pytest.raises(AcquisitionError, match="archive summary"):
        p.run(root)
    assert not (root / p.OUTPUT).exists()


def revise(root, worker, net, revision):
    snapshot = json.loads((root / p.HISTORY).read_bytes())
    receipts = snapshot["originals"]["receipts"]
    registers = {r["source_id"]: k for k, r in receipts.items() if "bronze" in r}
    doc = game()
    doc["meta"]["revision"] = revision
    raw = p.encode(doc)
    aid, summary = archive(worker, net, "cricsheet-2001", {"51": raw}, registers, receipts)
    path = f"data/bronze/matches/versions/r{revision}_51.json"
    save(root, Path(path), raw)
    with year_index.inventory(root / p.BRONZE, False) as db, db:
        year_index.checkpoint(db, aid, summary, False)
        row = dict(p.inspect_match(raw, "51", MASTERS), path=path)
        year_index.record(db, aid, "51.json", p.sha(raw), row, True)
    snapshot["originals"]["memberships"] += 1
    snapshot["matches"]["51"].update(path=path, archives=[aid], revision=revision, sha256=p.sha(raw))
    return snapshot


def test_revision_preserves_previous_release_and_reuses_unchanged_batch(release, worker, net, monkeypatch):
    root, games = release
    first = p.run(root)
    old = (root / first["path"]).read_bytes()
    unchanged = json.loads(old)["batches"][1]
    stamp = (root / unchanged["path"]).stat().st_mtime_ns
    snapshot = revise(root, worker, net, 2)
    files = set((root / p.OUTPUT).rglob("*"))
    with pytest.raises(AcquisitionError, match="Unreviewed"):
        p.run(root)
    assert set((root / p.OUTPUT).rglob("*")) == files
    approve(root, snapshot, monkeypatch)
    second = p.run(root)
    assert p.run(root, verify=True) == second and first["sha256"] != second["sha256"]
    assert (root / first["path"]).read_bytes() == old
    assert p.sha((root / games["51"]["path"]).read_bytes()) == games["51"]["sha256"]
    ready = json.loads((root / second["path"]).read_bytes())
    assert ready["superseded_versions"] == 1 and ready["all_memberships"] == 5
    assert ready["batches"][1] == unchanged and (root / unchanged["path"]).stat().st_mtime_ns == stamp
    assert [r["revision"] for r, _ in p.verified_matches(root)] == [2, 1]
    listed = {root / b["path"] for doc in (json.loads(old), ready) for b in doc["batches"]}
    assert listed == set((root / p.OUTPUT).rglob("*.jsonl"))
    assert not list((root / p.OUTPUT).rglob("*.part"))


@pytest.mark.parametrize("path,value", [
    ("missing", False), ("missing", "unknown"), ("missing", {"powerplays": 123}),
    ("missing", [{"powerplays": {"1": [False]}}]), ("officials", 5),
    ("officials", {"umpires": "A"}), ("player_of_match", [None]),
    ("event", {"name": "Example", "group": True}), ("toss", {"winner": 2}),
    ("outcome", {"by": {"runs": -1}}), ("match_type_number", True),
])
def test_invalid_optional_fields(path, value):
    doc = game()
    doc["info"][path] = value
    assert p.inspect_match(p.encode(doc), "51", MASTERS)["status"] == "structurally_invalid"


@pytest.mark.parametrize("field,value", [
    ("review", {"umpires_call": 1}), ("replacements", {"role": [{"in": "A", "reason": 7}]}),
    ("wickets", [{"kind": "caught", "player_out": "A",
                  "fielders": [{"name": "C", "substitute": 1}]}]),
])
def test_invalid_nested_delivery(field, value):
    doc = game()
    doc["innings"][0]["overs"][0]["deliveries"][0][field] = value
    assert p.inspect_match(p.encode(doc), "51", MASTERS)["status"] == "structurally_invalid"


@pytest.mark.parametrize("group", [2, "Group B"])
def test_historical_variations(group):
    doc = game()
    doc["info"].update(event=dict(group=group), officials={"umpires": ["C"]},
                       missing=["reviews", {"powerplays": {"1": ["fielding"]}}])
    doc["innings"].append(dict(team="Two", forfeited=True))
    doc["innings"][0]["overs"][0]["deliveries"][0]["future_field"] = {"keep": True}
    row = p.inspect_match(p.encode(doc), "51", MASTERS)
    assert row["status"] == "valid_with_warnings" and "source_gaps" in row["warnings"]


@pytest.mark.parametrize("verify", [False, True])
@pytest.mark.parametrize("replacement", ["bytes", "inode", "missing"])
def test_reject_change_after_read(release, monkeypatch, verify, replacement):
    root, games = release
    if verify:
        p.run(root)
    checked = Inputs.checked

    def replace_earlier(self, path, digest, limit):
        raw = checked(self, path, digest, limit)
        if str(path) == games["52"]["path"]:
            earlier = root / games["51"]["path"]
            original = earlier.read_bytes()
            earlier.rename(root / "old")
            if replacement != "missing":
                earlier.write_bytes(original if replacement == "inode" else b"changed")
                earlier.chmod(0o400)
        return raw

    monkeypatch.setattr(Inputs, "checked", replace_earlier)
    with pytest.raises(AcquisitionError, match="changed during processing"):
        p.run(root, verify)
    if not verify:
        assert not list((root / p.OUTPUT).glob("ready*"))
        assert not list((root / p.OUTPUT).rglob("*.jsonl"))


def test_reader_rechecks_bytes_and_blocks_second_worker(release):
    root, games = release
    p.run(root)
    reader = p.verified_matches(root)
    row, data = next(reader)
    assert p.sha(data) == row["sha256"] and row["match_id"] == "51"
    pid = os.fork()
    if not pid:
        try:
            p.run(root)
        except AcquisitionError as error:
            os._exit(91 if "busy" in str(error) else 92)
        os._exit(93)
    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 91
    later = root / games["52"]["path"]
    later.rename(root / "original")
    save(root, later.relative_to(root), b"invalid")
    with pytest.raises(AcquisitionError, match="changed during processing"):
        next(reader)


@pytest.mark.parametrize("path", ["data/../escape", "/outside", "other/file"])
def test_unsafe_paths(tmp_path, path):
    with pytest.raises(AcquisitionError, match="Unsafe"):
        Inputs(tmp_path).checked(Path(path), "0" * 64, 100)
    with pytest.raises(AcquisitionError, match="Unsafe"):
        Publication(tmp_path, Path(path), b"data", False)


def test_directory_sync_order(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "RESERVE", 0)
    output = Publication(tmp_path, Path("data/bronze/example.json"), b"verified", False)
    synced = []
    real_sync = os.fsync

    def record(fd):
        real_sync(fd)
        if os.fstat(fd).st_ino == output.path.parent.stat().st_ino:
            synced.append((output.stage.exists(), output.path.exists()))

    monkeypatch.setattr(os, "fsync", record)
    output.publish()
    assert synced == [(True, False), (True, True), (False, True)]


def test_oversized_archive_summary_is_bounded(release):
    root, _ = release
    with year_index.inventory(root / p.BRONZE, False) as db, db:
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


def test_retry_syncs_parent_of_preexisting_directory(release, monkeypatch):
    root, _ = release
    parent = root / p.OUTPUT.parent
    real = os.fsync
    synced = []

    def sync(fd):
        if Path(os.readlink(f"/proc/self/fd/{fd}")) == parent:
            if not synced:
                synced.append("failed")
                raise OSError("directory sync failed")
            synced.append("retry")
        real(fd)

    monkeypatch.setattr(os, "fsync", sync)
    with pytest.raises(OSError, match="directory sync failed"):
        p.run(root)
    assert (root / p.OUTPUT).is_dir() and not list((root / p.OUTPUT).glob("ready*"))
    assert p.run(root) == p.run(root, True)
    assert synced[:2] == ["failed", "retry"]


def test_identical_match_cannot_span_calendar_archives(release, worker, net, monkeypatch):
    root, games = release
    snapshot = json.loads((root / p.HISTORY).read_bytes())
    receipts = snapshot["originals"]["receipts"]
    registers = {r["source_id"]: k for k, r in receipts.items() if "bronze" in r}
    raw = (root / games["51"]["path"]).read_bytes()
    aid, summary = archive(worker, net, "cricsheet-2003", {"51": raw}, registers, receipts)
    with year_index.inventory(root / p.BRONZE, False) as db, db:
        year_index.checkpoint(db, aid, summary, False)
        details, = db.execute("SELECT details FROM versions WHERE match_id='51'").fetchone()
        year_index.record(db, aid, "51.json", p.sha(raw), json.loads(details), True)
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


@pytest.mark.parametrize("stop", ["batch_link", "batch_cleanup", "ready_link", "ready_cleanup"])
def test_revision_after_process_death(release, worker, net, monkeypatch, stop):
    root, _ = release
    first = p.run(root)
    original = releases.verified_profiles(root, first["sha256"])
    output = root / p.OUTPUT
    fixed = {f: (f.stat().st_ino, p.sha(f.read_bytes())) for f in output.rglob("*") if f.is_file()}
    approve(root, revise(root, worker, net, 2), monkeypatch)
    pid = os.fork()
    if not pid:
        link, unlink = os.link, os.unlink
        target, action = stop.split("_")

        def promote(src, dst, **kwargs):
            link(src, dst, **kwargs)
            if action == "link" and Path(dst).name.startswith(target + "_"):
                os.kill(os.getpid(), signal.SIGKILL)

        def cleanup(path, **kwargs):
            unlink(path, **kwargs)
            if action == "cleanup" and Path(path).name.startswith("." + target + "_"):
                os.kill(os.getpid(), signal.SIGKILL)

        os.link, os.unlink = promote, cleanup
        try:
            p.run(root)
        finally:
            os._exit(92)
    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == -signal.SIGKILL
    abandoned = next(f for f in (output / "matches").glob("batch_*") if f not in fixed)
    payload = abandoned.read_bytes()
    approve(root, revise(root, worker, net, 3), monkeypatch)
    last = p.run(root)
    assert last == p.run(root, True) == p.run(root)
    assert [row["revision"] for row, _ in p.verified_matches(root)] == [3, 1]
    assert releases.verified_profiles(root, first["sha256"]) == original
    latest = releases.verified_profiles(root, last["sha256"])
    for name in ("players", "stadiums"):
        assert original[name] != latest[name]
    assert len(list((output / "profiles").glob("portraits_*.json"))) == 1
    assert all((f.stat().st_ino, p.sha(f.read_bytes())) == value for f, value in fixed.items())
    docs = [json.loads(f.read_bytes()) for f in output.glob("ready*")]
    listed = {root / b["path"] for doc in docs for b in doc["batches"]}
    assert listed == set(output.rglob("*.jsonl"))
    assert all(f.stat().st_nlink == 1 for f in listed)
    assert not list(output.rglob("*.part"))
    if stop.startswith("batch"):
        assert len(docs) == 2 and not abandoned.exists()
        assert any(f.read_bytes() == payload for f in (root / releases.HELD).glob("batch_*"))
    else:
        assert len(docs) == 3 and abandoned.read_bytes() == payload


def test_replay_rejects_corrupt_profile_without_fallback(release):
    root, _ = release
    ready = p.run(root)
    path = root / json.loads((root / ready["path"]).read_bytes())["profiles"]["players"]["path"]
    assert path != root / p.PROFILES
    path.unlink()
    save(root, path.relative_to(root), b"{}")
    with pytest.raises(AcquisitionError, match="checksum"):
        releases.verified_profiles(root, ready["sha256"])
    with pytest.raises(AcquisitionError, match="Conflicting"):
        p.run(root, True)


@pytest.mark.parametrize("field,value", [
    ("outcome", {"winner": "Third", "by": {"runs": 5}}),
    ("outcome", {"winner": "One", "by": {"runs": 2, "wickets": 3}}),
    ("outcome", {"winner": "One", "by": {"wickets": 11}}),
    ("outcome", {"winner": "Two", "by": {"runs": 0}}),
    ("outcome", {"winner": "Two", "by": {"runs": 1, "innings": 1}}),
    ("outcome", {"result": "draw", "winner": "One"}),
    ("outcome", {"result": "draw", "eliminator": "Two"}),
    ("outcome", {"result": "tie", "eliminator": "One", "bowl_out": "Two"}),
    ("outcome", {"result": "unknown"}),
    ("toss", {"winner": "One", "decision": "nonsense"}),
    ("toss", {"winner": "Third", "decision": "field"}),
    ("review", {}),
    ("review", {"by": "One", "batter": "A"}),
    ("review", {"by": "Third", "decision": "upheld", "batter": "A"}),
    ("review", {"by": "Two", "decision": "unknown", "batter": "A"}),
    ("replacements", {"role": [{"in": "A"}]}),
    ("replacements", {"match": [{"in": "A", "out": "A"}]}),
    ("replacements", {"match": [{"in": "A", "out": "B", "team": "Third"}]}),
])
def test_inconsistent_decisions(field, value):
    doc = game("ODI")
    target = doc["info"] if field in {"outcome", "toss"} else doc["innings"][0]["overs"][0]["deliveries"][0]
    target[field] = value
    row = p.inspect_match(p.encode(doc), "51", MASTERS)
    assert row["status"] == "structurally_invalid" and "metrics" not in row


@pytest.mark.parametrize("outcome", [
    {"winner": "One", "by": {"innings": 1, "runs": 2}},
    {"winner": "One", "method": "Awarded"},
    {"result": "tie", "bowl_out": "Two"},
    {"result": "tie", "eliminator": "One"},
])
def test_provider_decisions_keep_recorded_variations(outcome):
    doc = game()
    doc["info"].update(outcome=outcome, toss={"winner": "Two", "decision": "bat"})
    doc["innings"][0]["overs"][0]["deliveries"][0]["review"] = {
        "by": "One", "batter": "A", "decision": "technical failure"}
    row = p.inspect_match(p.encode(doc), "51", MASTERS)
    assert row["status"] in p.READABLE and row["metrics"]["reviews"] == 1


def change_inventory(root, change):
    if change == "receipt":
        folder = root / "data/downloads/manifests"
        receipt = json.loads(next(folder.glob("*.json")).read_bytes())
        receipt["acquisition_id"] = uuid.uuid4().hex
        path = folder / (receipt["acquisition_id"] + ".json")
        path.write_bytes(p.encode(receipt))
        path.chmod(0o600)
    elif change == "match":
        save(root, p.BRONZE / "matches/unlisted_53.json", b"{}")
    else:
        parent = (root / p.PROFILES).parent
        moved = root / "saved"
        parent.rename(moved)
        if change == "symlink":
            parent.symlink_to(moved, target_is_directory=True)
        else:
            parent.mkdir(mode=0o700)
            for item in moved.iterdir():
                item.rename(parent / item.name)


@pytest.mark.parametrize("change", ["receipt", "match", "symlink", "directory"])
@pytest.mark.parametrize("point", ["publish", "read"])
def test_inventory_race(release, monkeypatch, change, point):
    root, _ = release

    def external_writer():
        pid = os.fork()
        if not pid:
            try:
                change_inventory(root, change)
                os._exit(0)
            finally:
                os._exit(92)
        assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 0

    if point == "publish":
        prepare = Publication.prepare

        def race(output):
            prepare(output)
            if output.path.name.startswith("ready_"):
                external_writer()

        monkeypatch.setattr(Publication, "prepare", race)
        with pytest.raises(AcquisitionError, match="changed during processing|Unsafe Bronze directory"):
            p.run(root)
        assert not list((root / p.OUTPUT).glob("ready*"))
    else:
        p.run(root)
        reader = p.verified_matches(root)
        next(reader)
        external_writer()
        with pytest.raises(AcquisitionError, match="changed during processing|Unsafe Bronze directory"):
            list(reader)


@pytest.mark.parametrize("linked", [False, True])
def test_interrupted_profile_before_new_snapshot(release, worker, net, monkeypatch, linked):
    root, _ = release
    first = p.run(root)
    old = releases.verified_profiles(root, first["sha256"])
    approve(root, revise(root, worker, net, 2), monkeypatch)
    raw = (root / p.PROFILES).read_bytes()
    output = Publication(root, releases.profile_path("players", p.sha(raw)), raw, False)
    output.prepare()
    if linked:
        os.link(output.stage, output.path)
    approve(root, revise(root, worker, net, 3), monkeypatch)
    assert p.run(root) == p.run(root, True)
    assert releases.verified_profiles(root, first["sha256"]) == old
    assert not output.stage.exists()
    if linked:
        assert output.path.stat().st_nlink == 1 and output.path.read_bytes() == raw
    else:
        held, = (root / releases.HELD).glob("players_*")
        assert held.read_bytes() == raw


def test_recovery_preserves_unknown_output(release):
    root, _ = release
    ready = p.run(root)
    path = p.OUTPUT / "matches/batch_aaaaaaaaaaaaaaaa.jsonl"
    save(root, path, b"unrelated")
    with pytest.raises(AcquisitionError, match="Unlisted"):
        p.run(root)
    assert (root / path).read_bytes() == b"unrelated"
    assert p.sha((root / ready["path"]).read_bytes()) == ready["sha256"]


def test_extra_acquisition_object(release):
    root, _ = release
    p.run(root)
    save(root, Path("data/downloads/objects") / p.sha(b"extra"), b"extra")
    with pytest.raises(AcquisitionError, match="object inventory"):
        p.run(root, True)


def test_recovery_cannot_follow_substituted_batch_folder(release, monkeypatch):
    root, _ = release
    target = root / "unrelated"
    target.mkdir(mode=0o700)
    sentinel = target / ".batch_bbbbbbbbbbbbbbbb.jsonl.part"
    sentinel.write_bytes(b"preserve")
    sentinel.chmod(0o400)
    prepare = Publication.prepare

    def swap(output):
        prepare(output)
        if output.path.name.startswith("ready_"):
            folder = root / p.OUTPUT / "matches"
            folder.rename(root / "saved")
            folder.symlink_to(target, target_is_directory=True)

    monkeypatch.setattr(Publication, "prepare", swap)
    with pytest.raises(AcquisitionError, match="Unsafe Bronze directory"):
        p.run(root)
    assert sentinel.read_bytes() == b"preserve"
    assert not (root / releases.HELD).exists()
