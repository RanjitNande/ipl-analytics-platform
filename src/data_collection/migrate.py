"""Plan and recover local path and preview migrations."""

import ctypes
import hashlib
import json
import os
import re
import sqlite3
import stat
import tempfile
from pathlib import Path

from bronze.validation import inventory
from common.security import MIB, _check_folder, encode, parse, require, sha
from common.storage import current_path, preflight, sync, worker_lock
from data_collection import photos, portraits
from data_collection.manifest import ROOT
from data_collection.wikimedia import MANIFESTS, PHOTOS, REPORTS, THUMBS, read


MAP = "data/path_map.json"
MARKER = "data/.moving"
MATCHES = "data/bronze/matches/"
LIMIT = 16 * 1024**2


def checksum(path: Path, device: int) -> str:
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_dev == device and info.st_uid == os.getuid()
            and not info.st_mode & 0o077, "Unsafe migration file")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def plan(root: Path) -> list[dict]:
    """Visit every data directory without following links. Record only changed files."""
    device = root.stat().st_dev
    pending = [root / "data"]
    rows = []
    while pending:
        folder = pending.pop()
        _check_folder(folder, device)
        for path in folder.iterdir():
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                pending.append(path)
                continue
            require(stat.S_ISREG(mode), "Unexpected link or special file")
            old = str(path.relative_to(root))
            new = current_path(old)
            if old == new:
                continue
            digest = checksum(path, device)
            if old.startswith("data/reports/"):
                require(digest == path.parent.name, "Report checksum mismatch")
            rows.append(dict(old=old, new=new, sha256=digest))
    require(rows and (root / "data/acquisition").is_dir(), "Missing original downloads")
    require(not os.path.lexists(root / "data/downloads"), "Downloads destination already exists")
    return sorted(rows, key=lambda row: row["old"])


def validate(root: Path, rows: list[dict], *, fresh: bool = False) -> None:
    """Require one intact copy per pair, including after an interrupted move."""
    device = root.stat().st_dev
    seen = set()
    for row in rows:
        old, new = row["old"], row["new"]
        require(current_path(old) == new and old != new and str(Path(old)) == old,
                "Invalid path mapping")
        for name in (old, new):
            require(name.casefold() not in seen, "Path collision")
            seen.add(name.casefold())
            for parent in reversed(Path(name).parents):
                if parent != Path(".") and os.path.lexists(root / parent):
                    _check_folder(root / parent, device)
        before, after = root / old, root / new
        present = os.path.lexists(before)
        require(present != os.path.lexists(after) and (present or not fresh),
                "Source missing or destination occupied")
        require(checksum(before if present else after, device) == row["sha256"],
                "Changed migration input")


def index_paths(db: sqlite3.Connection, rows: list[dict], *, undo: bool, write: bool) -> int:
    """Update both SQLite path fields in one transaction. Leave all identity keys intact."""
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            and not db.execute("PRAGMA foreign_key_check").fetchone(), "Invalid global inventory")
    changed = 0
    with db:
        for row in rows:
            old, new = row["old"], row["new"]
            if not old.startswith(MATCHES):
                continue
            matches = db.execute("SELECT path,digest,details FROM versions WHERE path IN (?,?)",
                                 (old, new)).fetchall()
            require(len(matches) == 1, "Missing or duplicate SQLite path")
            path, digest, raw = matches[0]
            details = json.loads(raw)
            require(details["path"] == path and digest == row["sha256"], "SQLite version mismatch")
            target = old if undo else new
            if path == target:
                continue
            changed += 1
            if write:
                details["path"] = target
                updated = db.execute("UPDATE versions SET path=?,details=? WHERE path=? AND digest=?",
                                     (target, json.dumps(details, sort_keys=True), path, digest))
                require(updated.rowcount == 1, "Concurrent index change")
        if write:
            require(not db.execute("PRAGMA foreign_key_check").fetchone(), "Invalid membership")
    return changed


def save_map(root: Path, rows: list[dict]) -> None:
    target = root / MAP
    raw = (json.dumps(rows, indent=1) + "\n").encode()
    require(len(raw) <= LIMIT, "Review path map size")
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".part") as stage:
        stage.write(raw)
        stage.flush()
        os.fchmod(stage.fileno(), 0o400)
        os.fsync(stage.fileno())
        os.link(stage.name, target)
    sync(target.parent)


def move(source: Path, target: Path) -> None:
    # Linux renameat2 with AT_FDCWD and RENAME_NOREPLACE. Never fall back to overwrite.
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    if rename(-100, os.fsencode(source), -100, os.fsencode(target), 1):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    sync(target.parent)
    sync(source.parent)


def relocate(root: Path, rows: list[dict], undo: bool) -> None:
    folders = set()
    for row in rows:
        source, target = root / row["old"], root / row["new"]
        if undo:
            source, target = target, source
        folders.update(source.relative_to(root).parents)
        if os.path.lexists(target):
            continue
        for parent in reversed(target.relative_to(root).parents):
            if parent == Path("."):
                continue
            directory = root / parent
            if not os.path.lexists(directory):
                directory.mkdir(mode=0o700)
                sync(directory.parent)
            _check_folder(directory, root.stat().st_dev)
        move(source, target)
    # Retire only empty source folders. Never remove a file or an unrelated directory.
    for folder in sorted(folders, key=lambda p: -len(p.parts)):
        path = root / folder
        if len(folder.parts) > 1 and path.is_dir() and not any(path.iterdir()):
            path.rmdir()
            sync(path.parent)


def run(mode: str, root: Path = ROOT) -> str:
    require(mode in ("plan", "apply", "undo", "verify"), "Invalid migration action")
    with worker_lock(root, migrating=True):
        preflight(root, 128 * 1024**2)
        _check_folder(root / "data", root.stat().st_dev)
        _check_folder(root / "data/bronze", root.stat().st_dev)
        marker, saved = root / MARKER, root / MAP
        fresh = not os.path.lexists(saved)
        if fresh:
            require(mode in ("plan", "apply") and not os.path.lexists(marker), "Missing path map")
            rows = plan(root)
        else:
            info = saved.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
                    and stat.S_IMODE(info.st_mode) == 0o400 and 0 < info.st_size <= LIMIT,
                    "Unsafe path map")
            rows = json.loads(saved.read_bytes())
            require(isinstance(rows, list) and rows, "Empty path map")
        validate(root, rows, fresh=fresh)
        undo = mode == "undo"
        bronze = root / "data/bronze"
        # Only an interrupted write may need SQLite to replay its rollback journal.
        recovering = mode in ("apply", "undo") and os.path.lexists(marker)
        require((bronze / "manifests/global.sqlite").is_file(), "Missing global inventory")
        with inventory(bronze, not recovering) as db:
            changes = index_paths(db, rows, undo=undo, write=False)
        if mode == "plan":
            return f"Checked {len(rows)} moves and {changes} SQLite path changes"
        if mode != "verify":
            if fresh:
                save_map(root, rows)
            if not os.path.lexists(marker):
                marker.touch(mode=0o600, exist_ok=False)
                sync(marker.parent)
            info = marker.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and not info.st_size
                    and info.st_nlink == 1, "Unsafe migration marker")
            relocate(root, rows, undo)
            if changes:
                with inventory(bronze, False) as db:
                    index_paths(db, rows, undo=undo, write=True)
            validate(root, rows)
        require(all((root / r["old" if undo else "new"]).is_file() for r in rows),
                "Incomplete migration")
        with inventory(bronze, True) as db:
            require(not index_paths(db, rows, undo=undo, write=False), "Incomplete index migration")
        if mode != "verify":
            marker.unlink()
            sync(marker.parent)
        require(not os.path.lexists(marker), "Resume the interrupted migration")
        return f"Verified {len(rows)} mapped files and SQLite paths ({mode})"


LEGACY = portraits.LEGACY_THUMBS
DRAFT = MANIFESTS / "review"
STADIUMS = THUMBS.parent / "stadiums"
PREVIEW_LIMIT = 4 * MIB

# Exact 378c9e4 inputs in dependency order. The output digest also covers gallery HTML.
ORIGINALS = {
    MANIFESTS / "images.json": "acc56537e04b6bef31d2ed2b4828761ad7e27ebdaa9952069bf9e0fe4483df2d",
    MANIFESTS / "jerseys.json": "fafb1cf518932262b5c40a106e5dc42bf39b204a634b64f3e22c2dc57ebed9b0",
    MANIFESTS / "expansion.json": "d7fedbbc09be433355f4b7036705da70106d48eeff9f55493eed638049006fc5",
    REPORTS / "backlog.json": "67a0c9f832830ac187e97793cbac87526c6faa0b8ed80495182d5beb7176af8c",
    MANIFESTS / "portraits_current.json": "d7fee996fe32372178d93be87ff10480d15af86bd9093971d511590b7d829fd7",
    REPORTS / "coverage.json": "1ca788576bee7d073839ca17115fec60802383999fec7d04ef2e98dd89b32219",
    REPORTS / "expanded.json": "d7b019c155d29e31a2a4f0856377d01ef823ee34e7781457a4bdb0556ddd964d",
    REPORTS / "photo_review.json": "baea859c8234d91609e2321e53aa61df2be816364986146e8abb30f8d8a8cafd",
    DRAFT / "draft_expansion.json": "ab301c311a81bd71f91db2b06a22345135acdfb159eb3c8c3efbfad19875ada5",
    DRAFT / "draft_expanded.json": "23b80a769ce6056cc68e0f2de1bf8137fccdeb3212ec0164927bb29c5f8bba92",
    REPORTS / "players.html": "5ff9fd0ed7561dc0355f1139e67cee3f5ccfb78aa26ec4572ca350d554e75fc0",
    REPORTS / "expanded.html": "775f18a3e076b88cb22b52095b9121c2d9686bc7e3d4d30f7153bc214c6ab06f",
    REPORTS / "jerseys.html": "f8b93e18a7b14b682520b9a6701655f7964d5e4d89d638dd24f18b6247079304",
    DRAFT / "draft_expanded.html": "b6d78c87cec434b78d5617fc986310a943b94a6421cf4167e9dccd19554d8f28",
}
RESULT = "f012dd71c7a55ca7d0d536edf6c6363314900fa03e86a2a736bccbdc41c17c4a"


def metadata(root: Path) -> dict[Path, bytes]:
    """Resolve old hashes in order. An interrupted run may already have some new files."""
    people = photos.population(root)
    updates, hashes, changed = {}, {}, {}
    for path, before in ORIGINALS.items():
        raw = read(root, path, PREVIEW_LIMIT)
        require(raw, "Missing preview metadata")
        if path.suffix == ".json":
            result = raw.replace(f"{LEGACY}/".encode(), f"{THUMBS}/".encode())
            for old, new in hashes.items():
                result = result.replace(old, new)
            hashes[before.encode()] = sha(result).encode()
        else:
            manifest, report = {
                "players": (MANIFESTS / "images.json", REPORTS / "coverage.json"),
                "expanded": (MANIFESTS / "expansion.json", REPORTS / "expanded.json"),
                "jerseys": (MANIFESTS / "portraits_current.json", REPORTS / "jerseys.json"),
                "draft_expanded": (DRAFT / "draft_expansion.json", DRAFT / "draft_expanded.json"),
            }[path.stem]
            items = [i for i in parse(updates[manifest])["images"] if i.get("thumbnail_path")]
            stats = parse(read(root, report, PREVIEW_LIMIT))
            result = portraits.gallery(people, items, stats.get("coverage", stats))
            if path.parent == DRAFT:
                result = result.replace(b'"../../', b'"../../../../')
        if raw != result:
            require(sha(raw) == before, "Unexpected preview metadata revision")
            changed[path] = result
        updates[path] = result
    require(sha(encode({str(p): sha(b) for p, b in updates.items()})) == RESULT,
            "Unexpected preview release")
    return changed


def pending(root: Path, images: list) -> list[tuple[Path, Path]]:
    """Require exactly one intact file per preview, including on restart."""
    moves, expected, digests = [], set(), set()
    for image in images:
        original = Path(image["local_path"])
        target = portraits.preview_path(original)
        raw = read(root, original, 2 * MIB)
        require(raw and sha(raw) == image["sha256"], "Changed Bronze portrait")
        require(image["thumbnail_path"] == str(target), "Incorrect preview path")
        source = LEGACY / target.name
        digest = image["thumbnail_sha256"]
        require(target.name not in expected and digest not in digests, "Repeated preview")
        expected.add(target.name)
        digests.add(digest)
        old = read(root, source, MIB)
        new = read(root, target, MIB)
        require((old is None) != (new is None), "Missing preview or destination conflict")
        require(sha(old or new) == digest, "Changed preview")
        if old:
            moves.append((source, target))
    for base in (LEGACY, THUMBS):
        folder = root / base
        if os.path.lexists(folder):
            _check_folder(folder, root.stat().st_dev)
            for path in folder.iterdir():
                if path.name not in expected:
                    _check_folder(path, root.stat().st_dev)
                    require(base == LEGACY and legacy_folder(path) and not any(path.iterdir()),
                            "Unexpected preview entry")
    return moves


def replace_metadata(root: Path, path: Path, payload: bytes) -> None:
    """Stage only derived metadata. Replace a verified old version atomically."""
    target = root / path
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".part", delete=False) as stage:
        temp = Path(stage.name)
        try:
            stage.write(payload)
            stage.flush()
            os.fchmod(stage.fileno(), 0o400)
            os.fsync(stage.fileno())
            require(temp.read_bytes() == payload and sha(read(root, path, PREVIEW_LIMIT)) == ORIGINALS[path],
                    "Preview metadata changed during migration")
            os.replace(temp, target)
            sync(target.parent)
        finally:
            temp.unlink(missing_ok=True)


def legacy_folder(path: Path) -> bool:
    return bool(re.fullmatch(r"file_[0-9]+_[0-9a-f]{16}", path.name))


def clean_empty(root: Path) -> None:
    """Only retire known empty file-ID directories and the empty legacy image path."""
    for folder in (root / LEGACY, root / PHOTOS):
        if folder.exists():
            _check_folder(folder, root.stat().st_dev)
            for path in folder.iterdir():
                if legacy_folder(path):
                    _check_folder(path, root.stat().st_dev)
                    if not any(path.iterdir()):
                        path.rmdir()
    for folder in (root / LEGACY, root / LEGACY.parent):
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()


def move_previews(root: Path, apply: bool) -> None:
    with worker_lock(root):
        preflight(root, 32 * MIB)
        changes = metadata(root)
        current = MANIFESTS / "portraits_current.json"
        images = parse(changes.get(current) or read(root, current, PREVIEW_LIMIT))["images"]
        moves = pending(root, images)
        print(f"{len(moves)} previews to move, {len(changes)} metadata files to update")
        if not apply:
            return
        for folder in (THUMBS.parent, THUMBS, STADIUMS):
            (root / folder).mkdir(mode=0o700, exist_ok=True)
            _check_folder(root / folder, root.stat().st_dev)
        for source, target in moves:
            move(root / source, root / target)
        for path, payload in changes.items():
            replace_metadata(root, path, payload)
        require(not pending(root, images) and not metadata(root), "Incomplete preview migration")
        clean_empty(root)
        print(f"Verified {len(images)} previews")
