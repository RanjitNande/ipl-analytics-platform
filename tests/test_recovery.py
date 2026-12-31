"""Crash recovery, historical replay, concurrent changes and path migrations."""

import hashlib
import json
import os
import signal
import uuid
from pathlib import Path

import pytest

from bronze import processing as p, recovery as releases
from bronze.recovery import Inputs, Publication
from bronze.validation import inventory
from common import storage
from common.security import AcquisitionError
from common.storage import QUALITY, current_path, report_path, worker_lock
from conftest import approve, revise
from data_collection import migrate, portraits, wikimedia as wm
from data_collection.migrate import LEGACY as legacy, clean_empty, move, pending
from data_collection.wikimedia import save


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


@pytest.mark.parametrize("kind", ["players", "stadiums"])
@pytest.mark.parametrize("fault", ["missing", "corrupt", "symlink"])
def test_historical_profile_integrity(release, worker, net, monkeypatch, kind, fault):
    root, _ = release
    first = p.run(root)
    old = releases.verified_profiles(root, first["sha256"])[kind]
    approve(root, revise(root, worker, net, 2), monkeypatch)
    second = p.run(root)
    assert releases.verified_profiles(root, second["sha256"])[kind] != old
    snapshot = releases.profile_path(kind, p.sha(old))
    path = root / snapshot
    path.unlink()
    if fault == "corrupt":
        save(root, snapshot, b"{}")
    elif fault == "symlink":
        save(root, p.BRONZE / "duplicate.json", old)
        path.symlink_to(root / p.BRONZE / "duplicate.json")
    reason = {"missing": "Missing input", "corrupt": "checksum", "symlink": "Unsafe Bronze input"}[fault]
    with pytest.raises(AcquisitionError, match=reason):
        releases.verified_profiles(root, first["sha256"])
    with pytest.raises(AcquisitionError, match=reason):
        p.run(root, True)
    approve(root, revise(root, worker, net, 3), monkeypatch)
    with pytest.raises(AcquisitionError, match=reason):
        p.run(root)
    assert len(list((root / p.OUTPUT).glob("ready_*"))) == 2
    path.unlink(missing_ok=True)
    save(root, snapshot, old)
    assert p.run(root) == p.run(root, True)
    assert releases.verified_profiles(root, first["sha256"])[kind] == old


def test_shared_profile_must_not_be_silently_recreated(release, worker, net, monkeypatch):
    root, _ = release
    first = p.run(root)
    old = releases.verified_profiles(root, first["sha256"])["portraits"]
    approve(root, revise(root, worker, net, 2), monkeypatch)
    path = root / releases.profile_path("portraits", p.sha(old))
    path.unlink()
    with pytest.raises(AcquisitionError, match="Missing processing manifest"):
        p.run(root)
    assert not path.exists()
    assert list((root / p.OUTPUT).glob("ready_*")) == [root / first["path"]]


@pytest.mark.parametrize("version", [None, True, 3])
def test_invalid_historical_profile_reference(release, version):
    root, _ = release
    first = p.run(root)
    ready = json.loads((root / first["path"]).read_bytes())
    ready["version"] = version
    if version == 3:
        ready["profiles"]["players"]["path"] = str(p.PROFILES)
    raw = p.encode(ready)
    digest = p.sha(raw)
    save(root, p.OUTPUT / f"ready_{digest[:16]}.json", raw)
    with pytest.raises(AcquisitionError, match="profile"):
        releases.verified_profiles(root, digest)
    with pytest.raises(AcquisitionError, match="profile"):
        p.run(root, True)


def test_legacy_snapshots_checked_once_and_watched_until_completion(release, worker, net, monkeypatch):
    root, _ = release
    first = p.run(root)
    ready = json.loads((root / first["path"]).read_bytes())
    snapshot = Path(ready["profiles"]["players"]["path"])
    for version in (1, 2):
        ready["version"] = version
        ready["profiles"]["players"]["path"] = str(p.PROFILES)
        raw = p.encode(ready)
        save(root, p.OUTPUT / f"ready_{p.sha(raw)[:16]}.json", raw)
    approve(root, revise(root, worker, net, 2), monkeypatch)
    p.run(root)
    reads = []
    checked = Inputs.checked

    def count(files, path, digest, limit):
        if path == snapshot:
            reads.append(digest)
        return checked(files, path, digest, limit)

    monkeypatch.setattr(Inputs, "checked", count)
    reader = p.verified_matches(root)
    next(reader)
    assert reads == [ready["profiles"]["players"]["sha256"]]
    (root / snapshot).unlink()
    with pytest.raises(AcquisitionError, match="Input changed"):
        list(reader)


@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
@pytest.mark.parametrize("point", ["publish", "link", "read", "transient"])
def test_sqlite_sidecar_race(release, monkeypatch, suffix, point):
    root, _ = release
    sidecar = root / (p.INDEX + suffix)

    if point in ("publish", "link"):
        method = "prepare" if point == "publish" else "_sync_stage"
        operation = getattr(Publication, method)

        def inject(output):
            operation(output)
            if output.path.name.startswith("ready_"):
                sidecar.touch(mode=0o600)

        with monkeypatch.context() as patch:
            patch.setattr(Publication, method, inject)
            with pytest.raises(AcquisitionError, match="Inventory changed"):
                p.run(root)
        assert not list((root / p.OUTPUT).glob("ready_*"))
    else:
        p.run(root)
        reader = p.verified_matches(root)
        next(reader)
        sidecar.touch(mode=0o600)
        if point == "transient":
            sidecar.unlink()
        with pytest.raises(AcquisitionError, match="Inventory changed"):
            list(reader)
    if point != "transient":
        assert sidecar.is_file()
        sidecar.unlink()
    assert p.run(root) == p.run(root, True)


def test_bronze_leaves_hot_journal_for_sqlite_recovery(release):
    root, _ = release
    original = p.run(root)
    pid = os.fork()
    if not pid:
        try:
            with inventory(root / p.BRONZE, False) as db:
                db.execute("PRAGMA cache_size=3")
                db.execute("DELETE FROM matches")
                db.executemany("INSERT INTO matches VALUES(?, 'valid', NULL)",
                               ((str(i),) for i in range(2000)))
                os._exit(17)
        finally:
            os._exit(92)
    assert os.waitpid(pid, 0)[1] == 17 << 8
    journal = root / (p.INDEX + "-journal")
    before = journal.read_bytes()
    assert len(before) > 512 and any(before[:8])
    with pytest.raises(AcquisitionError, match="SQLite sidecar"):
        p.run(root, True)
    assert journal.read_bytes() == before
    with inventory(root / p.BRONZE, False) as db:
        assert db.execute("SELECT count(*) FROM matches").fetchone() == (2,)
    assert not journal.exists()
    assert p.run(root, True) == original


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


OLD = "data/bronze/matches/domestic/t20/women_s_t20_blaze/women/2022/a_vs_b_2022-01-01_1.json"
NEW = OLD.replace("women_s", "womens")
OBJECT = "data/acquisition/objects/" + "a" * 64


@pytest.fixture
def sample(tmp_path, monkeypatch):
    monkeypatch.setattr(migrate, "preflight", lambda *_: None)
    for name in (OLD, OBJECT):
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_bytes(b"fixture")
        path.chmod(0o400)
    (tmp_path / "data/bronze/manifests").mkdir()
    for folder in tmp_path.rglob("*"):
        if folder.is_dir():
            folder.chmod(0o700)
    with inventory(tmp_path / "data/bronze", False) as db, db:
        db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)",
                   ("1", hashlib.sha256(b"fixture").hexdigest(), 1, "valid", OLD,
                    json.dumps({"path": OLD, "revision": 1})))
    return tmp_path


def check_index(root, expected):
    with inventory(root / "data/bronze", True) as db:
        path, details = db.execute("SELECT path,details FROM versions").fetchone()
        assert path == expected and json.loads(details) == {"path": expected, "revision": 1}


def test_round_trip(sample):
    before = (sample / OLD).stat()
    assert "2 moves" in migrate.run("plan", sample)
    assert not (sample / migrate.MAP).exists()
    for mode in ("apply", "verify", "apply"):
        migrate.run(mode, sample)
        check_index(sample, NEW)
        assert (sample / NEW).stat().st_ino == before.st_ino
        assert not (sample / "data/acquisition").exists()
    for _ in range(2):
        migrate.run("undo", sample)
        check_index(sample, OLD)
        assert (sample / OLD).stat().st_ino == before.st_ino
        assert not (sample / "data/downloads").exists()


@pytest.mark.parametrize("finish", ["apply", "undo"])
def test_resume_after_first_move(sample, monkeypatch, finish):
    original = migrate.move

    def stop(source, target):
        original(source, target)
        raise InterruptedError

    with monkeypatch.context() as patch:
        patch.setattr(migrate, "move", stop)
        with pytest.raises(InterruptedError):
            migrate.run("apply", sample)
    with pytest.raises(AcquisitionError, match="roll back"):
        with worker_lock(sample):
            pytest.fail("A partial tree must remain locked")
    migrate.run(finish, sample)
    check_index(sample, OLD if finish == "undo" else NEW)
    assert not (sample / migrate.MARKER).exists()


def test_conflict_before_any_moves(sample):
    destination = sample / NEW
    destination.parent.mkdir(parents=True)
    for folder in sample.rglob("*"):
        if folder.is_dir():
            folder.chmod(0o700)
    destination.write_bytes(b"existing")
    with pytest.raises(AcquisitionError, match="occupied"):
        migrate.run("apply", sample)
    assert (sample / OBJECT).exists() and destination.read_bytes() == b"existing"
    assert not (sample / migrate.MAP).exists()


def test_atomic_no_replace(tmp_path):
    source, target = tmp_path / "one", tmp_path / "two"
    source.write_bytes(b"new")
    target.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        migrate.move(source, target)
    assert target.read_bytes() == b"existing" and source.read_bytes() == b"new"


def test_link_rejected(sample):
    os.symlink(sample / OLD, sample / "data/link")
    with pytest.raises(AcquisitionError, match="link"):
        migrate.run("apply", sample)
    assert (sample / OLD).exists()


def test_altered_content_blocks_rollback(sample):
    migrate.run("apply", sample)
    (sample / NEW).chmod(0o600)
    (sample / NEW).write_bytes(b"changed")
    with pytest.raises(AcquisitionError, match="Changed"):
        migrate.run("undo", sample)
    check_index(sample, NEW)


def test_bad_index_stops_before_moving(sample):
    with inventory(sample / "data/bronze", False) as db, db:
        db.execute("UPDATE versions SET digest='changed'")
    with pytest.raises(AcquisitionError, match="version mismatch"):
        migrate.run("apply", sample)
    assert (sample / OLD).exists() and (sample / OBJECT).exists()


def test_short_name_collision_is_rejected(sample):
    for suffix in ("0", "1"):
        folder = sample / "data/acquisition/extracted" / ("a" * 63 + suffix)
        folder.mkdir(parents=True)
        folder.chmod(0o700)
        folder.parent.chmod(0o700)
        (folder / "1.json").touch(mode=0o400)
    with pytest.raises(AcquisitionError, match="collision"):
        migrate.run("apply", sample)


def test_map_cannot_redirect_originals(sample):
    rows = migrate.plan(sample)
    rows[0]["new"] = "data/elsewhere"
    migrate.save_map(sample, rows)
    with pytest.raises(AcquisitionError, match="mapping"):
        migrate.run("apply", sample)


def test_pinned_and_diagnostic_reports_are_distinct():
    assert str(report_path("quality", QUALITY)) == "data/reports/quality.json"
    other = QUALITY[:16] + "0" * 48
    assert report_path("quality", other) != report_path("quality", QUALITY)
    assert current_path(f"data/reports/{QUALITY}/quality.json") == "data/reports/quality.json"
    assert current_path(OBJECT) == OBJECT.replace("acquisition", "downloads")
    with pytest.raises(AcquisitionError):
        current_path("data/../secret")


@pytest.fixture
def portrait(tmp_path, monkeypatch):
    # Test files live on a small temporary filesystem. Production preflight stays unchanged.
    monkeypatch.setattr("common.storage.check_disk", lambda *_: None)
    for folder in (wm.PHOTOS, legacy, wm.THUMBS):
        for part in reversed((folder, *folder.parents)):
            (tmp_path / part).mkdir(mode=0o700, exist_ok=True)
    original = wm.PHOTOS / "example_12345678.jpg"
    target = wm.THUMBS / original.name
    wm.save(tmp_path, original, b"original")
    wm.save(tmp_path, legacy / target.name, b"preview")
    return dict(local_path=str(original), sha256=wm.sha(b"original"),
                thumbnail_path=str(target), thumbnail_sha256=wm.sha(b"preview"))


def test_move_preserves_inode_and_can_resume(tmp_path, portrait):
    source, target = pending(tmp_path, [portrait])[0]
    inode = (tmp_path / source).stat().st_ino
    move(tmp_path / source, tmp_path / target)
    assert not (tmp_path / source).exists()
    assert (tmp_path / target).stat().st_ino == inode
    assert pending(tmp_path, [portrait]) == []
    empty = "file_123_1234567890abcdef"
    for folder in (legacy, wm.PHOTOS):
        (tmp_path / folder / empty).mkdir(mode=0o700)
    clean_empty(tmp_path)
    assert not (tmp_path / legacy.parent).exists()
    assert not (tmp_path / wm.PHOTOS / empty).exists()
    assert pending(tmp_path, [portrait]) == []


def test_rebuild_cannot_duplicate_unmigrated_thumbnail(tmp_path, portrait):
    with pytest.raises(AcquisitionError, match="Move the existing preview"):
        portraits.finish(tmp_path, portrait, Path(portrait["local_path"]), b"original", {},
                         (100, 0), "fixture", None, "fixture", False)
    assert not (tmp_path / portrait["thumbnail_path"]).exists()


@pytest.mark.parametrize("issue", ["duplicate", "conflict", "symlink", "checksum", "path", "original"])
def test_stop_before_moving_on_conflict(tmp_path, portrait, issue):
    source, target = pending(tmp_path, [portrait])[0]
    if issue == "duplicate":
        wm.save(tmp_path, target, b"preview")
    elif issue == "conflict":
        wm.save(tmp_path, target, b"different")
    elif issue == "symlink":
        (tmp_path / target).symlink_to(tmp_path / source)
    elif issue == "checksum":
        portrait["thumbnail_sha256"] = wm.sha(b"changed")
    elif issue == "path":
        portrait["thumbnail_path"] = str(Path("data/gold") / target.name)
    else:
        portrait["sha256"] = wm.sha(b"changed")
    with pytest.raises(AcquisitionError):
        pending(tmp_path, [portrait])
    assert (tmp_path / source).read_bytes() == b"preview"
