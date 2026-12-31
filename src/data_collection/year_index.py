"""A private, recoverable index over immutable Cricsheet observations."""

import json
import os
import sqlite3
import stat
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from . import manifest
from .bronze import _check_folder
from .history import select
from .inventory import require

SCHEMA = """
CREATE TABLE archives (
    id TEXT PRIMARY KEY, source TEXT NOT NULL, summary TEXT NOT NULL, detected TEXT NOT NULL
);
CREATE TABLE versions (
    match_id TEXT NOT NULL, digest TEXT NOT NULL, revision INTEGER, status TEXT NOT NULL,
    path TEXT UNIQUE, details TEXT NOT NULL, PRIMARY KEY(match_id, digest)
);
CREATE TABLE members (
    archive TEXT NOT NULL REFERENCES archives(id), name TEXT NOT NULL,
    match_id TEXT NOT NULL, digest TEXT NOT NULL,
    PRIMARY KEY(archive, name), FOREIGN KEY(match_id,digest) REFERENCES versions(match_id,digest)
);
CREATE INDEX by_version ON members(match_id,digest);
CREATE TABLE matches (
    match_id TEXT PRIMARY KEY, status TEXT NOT NULL, canonical TEXT,
    FOREIGN KEY(match_id,canonical) REFERENCES versions(match_id,digest)
);
"""


@contextmanager
def inventory(bronze: Path, verify: bool) -> Iterator[sqlite3.Connection]:
    """Only open an owner-private database under the existing exclusive worker lock."""
    path = bronze / "manifests/global.sqlite"
    device = bronze.stat().st_dev
    _check_folder(path.parent, device)
    if not os.path.lexists(path):
        require(not verify, "Missing global inventory")
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    for suffix in ("", "-journal", "-shm", "-wal"):
        item = path.with_name(path.name + suffix)
        if os.path.lexists(item):
            info = item.lstat()
            require(suffix in ("", "-journal") and stat.S_ISREG(info.st_mode)
                    and info.st_uid == os.getuid() and info.st_nlink == 1
                    and info.st_dev == device and stat.S_IMODE(info.st_mode) == 0o600,
                    "Unsafe global inventory")
    db = sqlite3.connect(path.as_uri() + ("?mode=ro" if verify else "?mode=rw"), uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA cache_size=-8192")
        db.execute("PRAGMA synchronous=FULL")
        require(db.execute("PRAGMA journal_mode").fetchone() == ("delete",), "Unexpected journal")
        version, = db.execute("PRAGMA user_version").fetchone()
        if version == 0 and not verify:
            require(not db.execute("SELECT 1 FROM sqlite_master").fetchone(), "Unknown inventory")
            db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "PRAGMA user_version=1; COMMIT;")
        else:
            require(version == 1, "Unsupported inventory")
        require(db.execute("PRAGMA quick_check").fetchone() == ("ok",)
                and not db.execute("PRAGMA foreign_key_check").fetchone(), "Damaged inventory")
        yield db
    finally:
        db.close()


def checkpoint(db: sqlite3.Connection, observation: str, summary: dict, verify: bool) -> bool:
    """Inside one transaction per archive. Return whether this is a new checkpoint."""
    metadata = summary["source_id"], json.dumps(summary, sort_keys=True)
    saved = db.execute("SELECT source,summary FROM archives WHERE id=?", (observation,)).fetchone()
    if saved:
        require(saved == metadata, "Archive checkpoint changed")
        return False
    require(not verify, "Missing archive checkpoint")
    db.execute("INSERT INTO archives VALUES(?,?,?,?)", (observation, *metadata, manifest.now()))
    return True


def choice(db: sqlite3.Connection, mid: str) -> tuple[str, str | None]:
    rows = db.execute("SELECT digest,revision,status FROM versions WHERE match_id=?", (mid,))
    candidates = {d: dict(revision=r, status=s) for d, r, s in rows}
    chosen = select(candidates)
    return chosen["status"], chosen["canonical"]


def record(db: sqlite3.Connection, observation: str, member: str, digest: str,
           row: dict, new: bool) -> None:
    """A digest can have many memberships. Only insert a distinct version once."""
    mid = row["match_id"]
    key = mid, digest
    fields = row["revision"], row["status"], row["path"], json.dumps(row, sort_keys=True)
    existing = db.execute("SELECT revision,status,path,details FROM versions "
                          "WHERE match_id=? AND digest=?", key).fetchone()
    if existing:
        require(existing == fields, "Match version changed")
    else:
        require(new, "Missing version")
        db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)", (*key, *fields))
        db.execute("INSERT OR REPLACE INTO matches VALUES(?,?,?)", (mid, *choice(db, mid)))
    if new:
        db.execute("INSERT INTO members VALUES(?,?,?,?)", (observation, member, *key))
    else:
        saved = db.execute("SELECT match_id,digest FROM members WHERE archive=? AND name=?",
                           (observation, member)).fetchone()
        require(saved == key, "Changed archive membership")


def check_index(db: sqlite3.Connection, root: Path, observations: set[str],
                *, seal: Callable[[Path], None] | None = None) -> None:
    require({a for a, in db.execute("SELECT id FROM archives")} == observations,
            "Unexpected observation")
    require(not db.execute("SELECT 1 FROM versions v LEFT JOIN members m USING(match_id,digest) "
                           "LEFT JOIN matches c USING(match_id) WHERE m.name IS NULL "
                           "OR c.status IS NULL LIMIT 1").fetchone(), "Unlinked version")
    for mid, status, digest in db.execute("SELECT * FROM matches"):
        require((status, digest) == choice(db, mid), "Invalid canonical selection")
    bronze = root / "data/bronze"
    device = bronze.stat().st_dev

    def visit(folder: Path) -> int:
        _check_folder(folder, device)
        if seal:
            seal(folder)
        count = 0
        for item in folder.iterdir():
            require(not item.is_symlink(), "Linked match entry")
            if item.is_dir():
                count += visit(item)
            else:
                require(db.execute("SELECT 1 FROM versions WHERE path=?",
                                   (str(item.relative_to(root)),)).fetchone(), "Unlisted match file")
                count += 1
        return count

    require(visit(bronze / "matches") == db.execute("SELECT count(path) FROM versions").fetchone()[0],
            "Incomplete physical membership")
