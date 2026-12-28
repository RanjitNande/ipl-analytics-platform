"""One-time offline path migration on native Linux. Move bytes only within this checkout."""

import ctypes
import hashlib
import json
import os
import sqlite3
import stat
import tempfile
from pathlib import Path

from .bronze import _check_folder
from .inventory import require
from .paths import current_path
from .sources import ROOT
from .storage import preflight, worker_lock
from .year_index import inventory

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


def sync(folder: Path) -> None:
    fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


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
