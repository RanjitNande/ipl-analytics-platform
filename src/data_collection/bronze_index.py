"""Compare the complete read-only acquisition index with the approved sources."""

import hashlib
import sqlite3
import zipfile
from pathlib import Path

from .archives import validate_zip
from .bronze_io import Inputs
from .formats import MATCH_ID, MAX_JSON, READABLE
from .inventory import require
from .manifest import _timestamp
from .storage import GIB, available_memory
from .wikimedia import encode, parse

PILOTS = {"cricsheet-2001", "cricsheet-2003", "cricsheet-wpl", "cricsheet-hnd"}


def version_digest(db: sqlite3.Connection) -> str:
    """Hash logical versions in a fixed order. SQLite page layout is irrelevant."""
    digest = hashlib.sha256()
    for row in db.execute("SELECT match_id,digest,revision,status,path,details FROM versions "
                          "ORDER BY match_id,digest"):
        digest.update(encode(row))
    return digest.hexdigest()


def check_archive(root: Path, db: sqlite3.Connection, aid: str, receipt: dict, tables: dict) -> int:
    """Consume one exact membership per file, including overlaps and earlier revisions."""
    path = root / receipt["local_path"]
    hashes = validate_zip(path)
    with zipfile.ZipFile(path) as archive:
        expanded = sum(item.file_size for item in archive.infolist())
    members = {k: v for k, v in hashes.items() if k.endswith(".json")}
    notices = {k: v for k, v in hashes.items() if k not in members}
    source = receipt["source_id"]
    summary = dict(source_id=source, sha256=receipt["sha256"], members=len(members),
                   expanded=expanded, notices=notices)
    if source in PILOTS:
        summary["registers"] = {"cricsheet-" + k: v["acquisition_id"] for k, v in tables.items()}
    record = db.execute("SELECT source,summary,detected FROM archives WHERE id=? "
                        "AND typeof(detected)='text' AND octet_length(detected)=32 "
                        "AND octet_length(source) <= 128 AND typeof(summary)='text' "
                        "AND octet_length(summary) <= 16384", (aid,)).fetchone()
    require(record and record[0] == source and encode(parse(record[1])) == encode(summary),
            "Invalid archive summary or notices")
    # Match manifest.now() exactly, including a real calendar date and UTC offset.
    _timestamp(record[2])
    for name, mid, digest in db.execute("SELECT name,match_id,digest FROM members WHERE archive=?", (aid,)):
        require(mid and MATCH_ID.fullmatch(mid) and name == mid + ".json" and digest
                and members.pop(name, None) == digest, "Extra or conflicting archive member")
    require(not members, "Missing archive member")
    return summary["members"]


def reconcile(files: Inputs, db: sqlite3.Connection, archives: dict, tables: dict,
              snapshot: dict, approved_versions: str) -> int:
    """Run before creating any checkpoints. Include older databases with nullable keys."""
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 128 * 1024)
    db.execute("BEGIN")
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            and not db.execute("PRAGMA foreign_key_check").fetchone(), "Damaged Bronze inventory")
    require(not db.execute("SELECT 1 FROM members WHERE archive IS NULL OR name IS NULL "
                           "OR match_id IS NULL OR digest IS NULL LIMIT 1").fetchone(),
            "Null archive membership")
    require(not db.execute("SELECT 1 FROM members GROUP BY archive,name HAVING count(*) != 1 LIMIT 1")
            .fetchone(), "Repeated archive membership")
    require(version_digest(db) == approved_versions, "Unapproved match version or details")
    games = snapshot["matches"]
    require({mid: digest for mid, digest in db.execute("SELECT match_id,canonical FROM matches")}
            == {mid: game["sha256"] for mid, game in games.items()}, "Unapproved match selection")
    count = 0
    for aid, receipt in archives.items():
        require(available_memory() >= 2 * GIB + GIB // 2, "Memory reserve")
        count += check_archive(files.root, db, aid, receipt, tables)
    require(count == snapshot["originals"]["memberships"]
            == db.execute("SELECT count(*) FROM members").fetchone()[0], "Membership total mismatch")
    require({aid for aid, in db.execute("SELECT id FROM archives")} == archives.keys(),
            "Unexpected archive observation")
    # A calendar archive can be observed again after a revision. Count years, not receipts.
    require(not db.execute("SELECT match_id FROM members JOIN archives ON archive=id GROUP BY match_id "
                           "HAVING count(DISTINCT source) FILTER "
                           "(WHERE source GLOB 'cricsheet-[0-9][0-9][0-9][0-9]') != 1 LIMIT 1")
            .fetchone(), "Missing or conflicting annual membership")
    require(db.execute("SELECT count(*)=count(DISTINCT digest) AND count(*)=count(DISTINCT path) "
                       "FROM versions").fetchone() == (1,), "Duplicate version or missing path")
    previous = 0
    for mid, digest, revision, status, path in db.execute(
            "SELECT match_id,digest,revision,v.status,path FROM versions v JOIN matches USING(match_id) "
            "WHERE digest != canonical"):
        require(status in READABLE and revision < games[mid]["revision"]
                and Path(path).is_relative_to("data/bronze/matches"), "Invalid prior revision")
        raw = files.checked(Path(path), digest, MAX_JSON)
        require(parse(raw)["meta"]["revision"] == revision, "Changed prior revision")
        previous += 1
    return previous
