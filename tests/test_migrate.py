"""Temporary, synthetic data only. Exercise moves, interruption and exact rollback."""

import hashlib
import json
import os

import pytest

from data_collection import migrate
from data_collection.paths import current_path, report_path, QUALITY
from data_collection.sources import AcquisitionError
from data_collection.storage import worker_lock
from data_collection.year_index import inventory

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
