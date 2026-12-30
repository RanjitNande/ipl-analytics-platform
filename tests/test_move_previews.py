"""Offline preview migration with synthetic files only."""

import runpy
from pathlib import Path

import pytest

from data_collection import portraits, wikimedia as wm
from data_collection.migrate import move
from data_collection.sources import ROOT, AcquisitionError

migration = runpy.run_path(str(ROOT / "scripts/move_previews.py"))
pending = migration["pending"]
legacy = migration["LEGACY"]


@pytest.fixture
def portrait(tmp_path, monkeypatch):
    # Test files live on a small temporary filesystem. Production preflight stays unchanged.
    monkeypatch.setattr("data_collection.history.check_disk", lambda *_: None)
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
    migration["clean_empty"](tmp_path)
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
