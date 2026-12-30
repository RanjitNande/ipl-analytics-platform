"""Offline Bronze tests with isolated synthetic pilot inputs."""

import hashlib
import json
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from data_collection.bronze import WPL_ALIASES, catalogue, match_path, read_dataset, verify_files
from data_collection.download import Downloader
from data_collection.pilot import PILOT, collect, reconcile
from data_collection.sources import ROOT, AcquisitionError
from data_collection.storage import worker_lock
from test_download import Network, net, worker
from test_pilot import bodies, csvs, example

MATCH = "data/bronze/matches/leagues/wpl/2025/one_vs_two_2025-01-01_123.json"
PLAYERS = "data/bronze/players/players.csv"


@pytest.fixture
def snapshot(worker: Downloader, net: Network) -> Path:
    net.queue.extend(bodies(csvs(worker.workspace)))
    return reconcile(worker, collect(worker, PILOT, execute=True))


def originals(root: Path) -> dict:
    return {path: (path.stat().st_ino, path.stat().st_nlink, path.stat().st_mode,
                   hashlib.sha256(path.read_bytes()).hexdigest())
            for path in (root / "data/downloads").rglob("*") if path.is_file()}


def test_verified_access_and_cached_rerun(worker: Downloader, snapshot: Path, net: Network) -> None:
    root = worker.workspace
    before = originals(root)
    entries = catalogue(worker, build=True)
    names = {PLAYERS: "people.csv", "data/bronze/players/player_names.csv": "names.csv",
             "data/bronze/stadiums/stadiums.csv": "venues.csv",
             "data/bronze/stadiums/stadium_names.csv": "venue_names.csv"}
    assert entries.keys() == {*names, MATCH}
    assert json.loads(read_dataset(worker, MATCH)) == example()
    for key, original in names.items():
        assert read_dataset(worker, key) == (snapshot.parent / original).read_bytes()
    saved, = [p for p in (root / "data/bronze").rglob("*") if p.is_file()]
    assert not saved.is_symlink() and saved.stat().st_nlink == 1
    assert saved.stat().st_mode & 0o777 == 0o400
    assert json.loads(saved.read_bytes())["inventory"] == str(snapshot.relative_to(root))
    inode = saved.stat().st_ino
    assert catalogue(worker, build=True) == entries and saved.stat().st_ino == inode
    assert reconcile(worker, collect(worker, PILOT, execute=True)) == snapshot
    assert originals(root) == before and len(net.requests) == 5


def test_new_revision_preserves_old_catalogue(worker: Downloader, snapshot: Path, net: Network) -> None:
    first = catalogue(worker, build=True)
    previous, = worker.workspace.glob("data/bronze/manifests/*.json")
    original = previous.read_bytes()
    net.queue.extend(bodies(csvs(worker.workspace), revision=2))
    records = collect(worker, PILOT, execute=True, refresh=True)
    with pytest.raises(AcquisitionError, match="Unsafe extraction tree"):
        catalogue(worker, build=True)
    revised = reconcile(worker, records)
    second = catalogue(worker, build=True)
    assert first[MATCH]["revision"] == 1 and second[MATCH]["revision"] == 2
    assert first[MATCH]["sha256"] != second[MATCH]["sha256"]
    assert previous.read_bytes() == original and revised.parent.name != previous.stem
    assert json.loads(read_dataset(worker, MATCH))["meta"]["revision"] == 2


def test_match_names_use_ids_and_first_playing_date() -> None:
    match = dict(teams=["Café Stars", "Royal Challengers Bangalore"], season="2024/25",
                 dates=["2024-12-31", "2025-01-01"], match_id="45")
    path = match_path(match, "cup_women", WPL_ALIASES)
    assert path.endswith("/cup_women/2024/cafe_stars_vs_rcb_2024-12-31_45.json")
    assert path != match_path(match, "cup_men", WPL_ALIASES)
    assert path != match_path(dict(match, match_id="46"), "cup_women", WPL_ALIASES)
    match["teams"][1] = "Royal Challengers Bengaluru"
    assert path == match_path(dict(match, season="2024"), "cup_women", WPL_ALIASES)


@pytest.mark.parametrize("label", ["../bad", "/abs", "a\\b", "A\x00B", "…", "Club 東", "a" * 81, "Red-Club"])
def test_reject_unsafe_or_colliding_team_names(label: str) -> None:
    match = dict(teams=[label, "Red Club"], dates=["2025-01-01"], match_id="9")
    with pytest.raises(AcquisitionError):
        match_path(match, "cup", {})


@pytest.mark.parametrize("field", ["match_id", "dates", "competition"])
def test_reject_path_fields(field: str) -> None:
    match = dict(teams=["A", "B"], dates=["2025-01-01"], match_id="9", competition="cup")
    match[field] = ["../escape"] if field == "dates" else "../escape"
    with pytest.raises(AcquisitionError):
        match_path(match, match["competition"], {})


def test_duplicate_match_id_blocks_publication(worker: Downloader, net: Network) -> None:
    import io
    import zipfile
    from test_download import response

    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as package:
        for name in ("123.json", "other/123.json"):
            package.writestr(name, json.dumps(example()))
    net.queue.extend([response(archive.getvalue(), mime="application/zip"),
                      *bodies(csvs(worker.workspace))[1:]])
    with pytest.raises(AcquisitionError, match="rejected"):
        reconcile(worker, collect(worker, PILOT, execute=True))
    with pytest.raises(AcquisitionError, match="rejected"):
        catalogue(worker, build=True)
    assert not (worker.workspace / "data/bronze").exists()


def test_exact_lookup_and_tamper_rejection(worker: Downloader, snapshot: Path) -> None:
    catalogue(worker, build=True)
    for key in ("/etc/passwd", "data/bronze/../downloads", MATCH.replace("/", "//"), "123.json"):
        with pytest.raises(AcquisitionError, match="Unknown Bronze"):
            read_dataset(worker, key)
    saved, = worker.workspace.glob("data/bronze/manifests/*.json")
    saved.chmod(0o600)
    saved.write_bytes(saved.read_bytes().replace(b"players.csv", b"secrets.csv"))
    saved.chmod(0o400)
    with pytest.raises(AcquisitionError, match="mismatch"):
        read_dataset(worker, MATCH)
    with pytest.raises(AcquisitionError, match="mismatch"):
        catalogue(worker, build=True)


@pytest.mark.parametrize("target", ["bronze", "manifests", "catalogue"])
def test_no_redirected_storage(worker: Downloader, snapshot: Path, target: str) -> None:
    folder = worker.workspace / "data/bronze"
    if target == "bronze":
        folder.symlink_to(worker.workspace)
    elif target == "manifests":
        folder.mkdir(mode=0o700)
        (folder / "manifests").symlink_to(worker.workspace)
    else:
        catalogue(worker, build=True)
        saved, = folder.glob("manifests/*.json")
        saved.unlink()
        saved.symlink_to(snapshot)
    with pytest.raises(AcquisitionError):
        catalogue(worker, build=True)


@pytest.mark.parametrize("pattern", ["objects/*", "manifests/*.json", "pilot/*/inventory.json",
                                     "extracted/*/123.json"])
def test_damaged_inputs_block_access(worker: Downloader, snapshot: Path, pattern: str) -> None:
    catalogue(worker, build=True)
    path = next((worker.workspace / "data/downloads").glob(pattern))
    path.chmod(0o600)
    path.write_bytes(b"{}")
    path.chmod(0o400)
    with pytest.raises(AcquisitionError):
        read_dataset(worker, MATCH)


def test_interrupted_build_and_restart(worker: Downloader, snapshot: Path,
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    folder = worker.workspace / "data/bronze/manifests"
    with worker_lock(worker.workspace), pytest.raises(AcquisitionError, match="busy"):
        catalogue(worker, build=True)
    with monkeypatch.context() as patch:
        def fail(*args: object) -> None:
            raise OSError("simulated publication failure")

        patch.setattr(os, "link", fail)
        with pytest.raises(OSError, match="simulated"):
            catalogue(worker, build=True)
    assert not list(folder.iterdir())
    (folder / "abandoned.part").write_bytes(b"partial")
    with pytest.raises(AcquisitionError):
        catalogue(worker)
    assert MATCH in catalogue(worker, build=True)
    assert (folder / "abandoned.part").read_bytes() == b"partial"


def test_empty_workspace_stays_offline(worker: Downloader, net: Network) -> None:
    with pytest.raises(AcquisitionError):
        catalogue(worker, build=True)
    assert not net.requests and not (worker.workspace / "data").exists()


def test_cli(worker: Downloader, snapshot: Path, monkeypatch: pytest.MonkeyPatch,
             capsysbinary: pytest.CaptureFixture) -> None:
    cli = runpy.run_path(str(ROOT / "scripts/bronze.py"))
    main = cli["main"]
    monkeypatch.setitem(main.__globals__, "Downloader", lambda: worker)
    monkeypatch.setattr(sys, "argv", ["bronze", "build"])
    assert main() == 0
    capsysbinary.readouterr()
    monkeypatch.setattr(sys, "argv", ["bronze", "list"])
    assert main() == 0 and MATCH.encode() in capsysbinary.readouterr().out.splitlines()
    monkeypatch.setattr(sys, "argv", ["bronze", "read", MATCH])
    assert main() == 0 and json.loads(capsysbinary.readouterr().out) == example()


def test_ignore_bronze() -> None:
    paths = [MATCH, PLAYERS, "data/bronze/manifests/example.json", "data/bronze/images/test.jpg",
             "data/previews/players/test.jpg", "data/previews/stadiums/test.jpg",
             "data/gold/player_stats/test.csv"]
    result = subprocess.run(["git", "check-ignore", "--no-index", *paths], cwd=ROOT,
                            check=True, text=True, capture_output=True)
    assert result.stdout.splitlines() == paths


@pytest.fixture
def entries(worker: Downloader, snapshot: Path) -> dict:
    return catalogue(worker, build=True)


def test_materialize_and_verify(worker: Downloader, entries: dict, net: Network) -> None:
    root = worker.workspace
    before = originals(root)
    with pytest.raises(AcquisitionError, match="Missing"):
        verify_files(worker)
    assert not (root / MATCH).parent.exists()
    assert verify_files(worker, materialize=True) == len(entries) == 5
    stats = {}
    for name, entry in entries.items():
        path = root / name
        assert not path.is_symlink() and path.stat().st_nlink == 1
        assert path.stat().st_mode & 0o777 == 0o400
        assert path.read_bytes() == (root / entry["path"]).read_bytes()
        stats[name] = (path.stat().st_ino, path.stat().st_mtime_ns)
    assert verify_files(worker) == verify_files(worker, materialize=True) == 5
    for name, saved in stats.items():
        info = (root / name).stat()
        assert (info.st_ino, info.st_mtime_ns) == saved
    assert originals(root) == before and len(net.requests) == 5


def test_detect_and_regenerate_copy(worker: Downloader, entries: dict) -> None:
    verify_files(worker, materialize=True)
    path = worker.workspace / MATCH
    original = path.read_bytes()
    path.chmod(0o600)
    path.write_bytes(b"!" + original[1:])
    path.chmod(0o400)
    for publish in (False, True):
        with pytest.raises(AcquisitionError, match="checksum mismatch"):
            verify_files(worker, materialize=publish)
    assert read_dataset(worker, MATCH) == original
    isolated = path.rename(worker.workspace / "damaged.json")
    assert verify_files(worker, materialize=True) == 5
    assert path.read_bytes() == original and isolated.read_bytes() != original


@pytest.mark.parametrize("collision", ["symlink", "hardlink", "directory", "extra", "unrelated"])
def test_copy_collisions_stop_before_writes(worker: Downloader, entries: dict, collision: str) -> None:
    root = worker.workspace
    path = root / PLAYERS
    source = root / entries[PLAYERS]["path"]
    if collision == "directory":
        path.parent.symlink_to(root)
    else:
        path.parent.mkdir(mode=0o700)
        if collision == "symlink":
            path.symlink_to(source)
        elif collision == "hardlink":
            os.link(source, path)
        else:
            if collision == "extra":
                path = path.with_name("notes.txt")
            path.write_bytes(b"user file")
    before = originals(root)
    with pytest.raises(AcquisitionError):
        verify_files(worker, materialize=True)
    assert originals(root) == before and not (root / MATCH).exists()
    if collision in ("unrelated", "extra"):
        assert path.read_bytes() == b"user file"


def test_copy_restart(worker: Downloader, entries: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    link = os.link
    published = []

    def interrupted(stage: str, target: Path) -> None:
        if published:
            raise KeyboardInterrupt
        link(stage, target)
        published.append(target)

    with monkeypatch.context() as patch:
        patch.setattr(os, "link", interrupted)
        with pytest.raises(KeyboardInterrupt):
            verify_files(worker, materialize=True)
    first, = published
    assert not list((worker.workspace / "data/bronze").glob("*.part"))
    inode = first.stat().st_ino
    with pytest.raises(AcquisitionError, match="Missing"):
        verify_files(worker)
    assert verify_files(worker, materialize=True) == 5 and first.stat().st_ino == inode


def test_late_collision_preserves_destination(worker: Downloader, entries: dict,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    link = os.link

    def collision(stage: str, target: Path) -> None:
        target.write_bytes(b"user file")
        link(stage, target)

    monkeypatch.setattr(os, "link", collision)
    with pytest.raises(FileExistsError):
        verify_files(worker, materialize=True)
    assert (worker.workspace / PLAYERS).read_bytes() == b"user file"


def test_source_corruption_never_falls_back_to_copy(worker: Downloader, entries: dict) -> None:
    verify_files(worker, materialize=True)
    source = worker.workspace / entries[MATCH]["path"]
    source.chmod(0o600)
    source.write_bytes(b"damaged")
    source.chmod(0o400)
    with pytest.raises(AcquisitionError, match="Extracted size mismatch"):
        verify_files(worker, materialize=True)
    assert json.loads((worker.workspace / MATCH).read_bytes()) == example()


def test_copy_rejects_stale_revision(worker: Downloader, entries: dict, net: Network) -> None:
    verify_files(worker, materialize=True)
    net.queue.extend(bodies(csvs(worker.workspace), revision=2))
    reconcile(worker, collect(worker, PILOT, execute=True, refresh=True))
    catalogue(worker, build=True)
    with pytest.raises(AcquisitionError, match="checksum mismatch"):
        verify_files(worker, materialize=True)
    assert json.loads((worker.workspace / MATCH).read_bytes())["meta"]["revision"] == 1
    assert json.loads(read_dataset(worker, MATCH))["meta"]["revision"] == 2


def test_copy_requires_lock_and_headroom(worker: Downloader, entries: dict,
                                         monkeypatch: pytest.MonkeyPatch) -> None:
    from data_collection import storage

    with worker_lock(worker.workspace), pytest.raises(AcquisitionError, match="busy"):
        verify_files(worker, materialize=True)
    monkeypatch.setattr(storage, "BUDGET", 250000)
    with pytest.raises(AcquisitionError, match="budget"):
        verify_files(worker, materialize=True)
    assert not (worker.workspace / PLAYERS).exists()


def test_archived_paths_still_verify(worker, net):
    """A legacy observation keeps its bytes while callers receive current file locations."""
    root = worker.workspace
    net.queue.extend(bodies(csvs(root)))
    records = collect(worker, PILOT, execute=True)
    for record in records.values():
        record["local_path"] = record["local_path"].replace("data/downloads/", "data/acquisition/")
        path = root / "data/downloads/manifests" / (record["acquisition_id"] + ".json")
        path.write_text(json.dumps(record))
    snapshot = reconcile(worker, records)
    before = originals(root)
    entries = catalogue(worker, build=True)
    assert all(row["path"].startswith("data/downloads/") for row in entries.values())
    assert json.loads(read_dataset(worker, MATCH)) == example()
    assert json.loads(snapshot.read_bytes())["inputs"] == records
    assert originals(root) == before and len(net.requests) == 5
