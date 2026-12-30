"""Prepare a private, restartable Bronze manifest without copying source records."""

import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from itertools import batched
from pathlib import Path

from . import collection_audit, discovery, history, manifest, players, stadiums, years
from .audit import verify_index
from .bronze import REGISTERS
from .download import Downloader
from .formats import MATCH_ID, MAX_JSON, READABLE, inspect_match
from .inventory import registers, require
from .paths import COVERAGE, PILOT, QUALITY, report_path, short_key
from .reconcile import provenance
from .sources import AcquisitionError
from .storage import GIB, available_memory, preflight, private_folder, worker_lock
from .wikimedia import MANIFESTS, MIB, encode, parse, read, save, sha
from .year_index import inventory

BRONZE = Path("data/bronze")
OUTPUT = BRONZE / "manifests/processing"
HISTORY = report_path("historical_manifest", players.HISTORY)
PROFILES = BRONZE / "profiles/players.json"
PORTRAITS = MANIFESTS / "portraits_current.json"
STADIUMS = stadiums.MANIFESTS / "stadiums.json"
INDEX = str(BRONZE / "manifests/global.sqlite")
# Accepted output of the full schema pass, independent of the local batch cache.
READY = "f5a93f24e544116671279c9687100614fad9e4625f6192bd3ace9d572a18866d"
# Advance this when changing the validation rules or the handoff schema.
VERSION = 1
BATCH = 500
ALLOWANCE = 64 * MIB


def checked(root: Path, path: Path, digest: str, limit: int) -> bytes:
    raw = read(root, path, limit)
    require(raw, "Missing input")
    require(sha(raw) == digest, "Input checksum mismatch")
    return raw


@contextmanager
def quarantine(root: Path, verify: bool, source: str, digest: str | None = None) -> Iterator[None]:
    """Stop at the first bad input. Retain only a trusted pointer and a safe reason."""
    try:
        yield
    except (AcquisitionError, OSError, sqlite3.Error, LookupError, ValueError, TypeError,
            RecursionError, AttributeError) as error:
        reason = str(error) if isinstance(error, AcquisitionError) else type(error).__name__
        if verify:
            raise AcquisitionError(f"Check {source}. {reason}") from None
        raw = encode(dict(version=VERSION, history=players.HISTORY, source=source,
                          expected_sha256=digest, reason=reason))
        path = Path("data/quarantine/bronze") / f"issue_{short_key(sha(raw))}.json"
        save(root, path, raw)
        raise AcquisitionError(f"Review {path}. {reason}") from None


def sources(root: Path, receipts: dict, verify: bool) -> tuple[dict, dict, dict]:
    """Recheck acquisition observations, original bytes and readable Register files."""
    job = Downloader(workspace=root)
    approved = job.sources | history.sources(job) | {s.source_id: s for s, _ in years.catalogue(job)}
    with quarantine(root, verify, "data/downloads/manifests"):
        objects = private_folder(root, "objects", create=False)
        folder = private_folder(root, "manifests", create=False)
        records = {r["acquisition_id"]: r for r in manifest.observations(folder)
                   if r["status"] != "failed"}
        require(records.keys() == receipts.keys(), "Unreviewed or missing acquisition")
    archives, tables = {}, {}
    for aid, receipt in receipts.items():
        record = records[aid]
        key = receipt["source_id"]
        with quarantine(root, verify, receipt["local_path"], receipt["sha256"]):
            require(manifest.verified_record(record, objects, approved[key]), "Invalid source")
            original = provenance(record)
            if "bronze" in receipt:
                name = key.removeprefix("cricsheet-")
                path = BRONZE / REGISTERS[name]
                original["bronze"] = str(path)
                tables[name] = dict(path=str(path), sha256=receipt["sha256"], acquisition_id=aid)
            else:
                archives[aid] = receipt
            require(original == receipt, "Changed acquisition receipt")
    with quarantine(root, verify, "Cricsheet Register"):
        require(tables.keys() == REGISTERS.keys(), "Incomplete Register")
    for table in tables.values():
        with quarantine(root, verify, table["path"], table["sha256"]):
            checked(root, Path(table["path"]), table["sha256"], 4 * MIB)
    with quarantine(root, verify, "Cricsheet Register"):
        masters, summary = registers({name: root / row["path"] for name, row in tables.items()})
        for name, row in tables.items():
            row.update(summary[name])
    return archives, tables, masters


def profiles(root: Path, snapshot: dict, masters: dict, verify: bool) -> dict:
    with quarantine(root, verify, str(PORTRAITS), collection_audit.PORTRAITS):
        portraits = parse(checked(root, PORTRAITS, collection_audit.PORTRAITS, 2 * MIB))
    with quarantine(root, verify, str(PROFILES), discovery.PROFILES):
        release = parse(checked(root, PROFILES, discovery.PROFILES, 16 * MIB))
        people = release["profiles"]
        require(release["history"] == players.HISTORY and people.keys() <= masters["people"],
                "Player snapshot mismatch")
        collection_audit.check_people(people, snapshot["readiness"]["people"], portraits)
        for person in people.values():
            linked = person["status"] == "linked"
            require(person["status"] in {"linked", "unlinked", "identity_review"}
                    and linked == ("wikidata" in person) == ("profile" in person)
                    and isinstance(person["holds"], list), "Invalid player profile")
    with quarantine(root, verify, str(STADIUMS), collection_audit.STADIUMS):
        grounds = parse(checked(root, STADIUMS, collection_audit.STADIUMS, 2 * MIB))
        venues = grounds["venues"]
        require(grounds["history"] == players.HISTORY and venues.keys() == masters["venues"]
                and all((v["status"] == "linked") == ("profile" in v) for v in venues.values()),
                "Invalid stadium profile")
        counts = Counter(m["venue_id"] for m in snapshot["matches"].values())
        collection_audit.check_venues(venues, grounds["images"], counts)
    with quarantine(root, verify, "Bronze images and previews", collection_audit.PREVIEWS):
        preview = collection_audit.check_media(root, portraits["images"], grounds["images"])
        require(preview == collection_audit.PREVIEWS, "Changed image previews")
    return dict(players=dict(path=str(PROFILES), sha256=discovery.PROFILES, rows=len(people),
                             groups=Counter(p["group"] for p in people.values())),
                portraits=dict(path=str(PORTRAITS), sha256=collection_audit.PORTRAITS,
                               images=len(portraits["images"])),
                stadiums=dict(path=str(STADIUMS), sha256=collection_audit.STADIUMS,
                              rows=len(venues), images=len(grounds["images"])), previews=preview)


def match_row(db: sqlite3.Connection, mid: str, game: dict) -> tuple[dict, str]:
    """Join the approved revision and all its observations, never a filename guess."""
    require(MATCH_ID.fullmatch(mid) and game["level"] == "L1"
            and game["canonical"] == "cricsheet:" + mid, "Invalid provider ID")
    require(Path(game["path"]).is_relative_to(BRONZE / "matches")
            and game["path"].endswith("_" + mid + ".json"), "Unexpected match path")
    entry = db.execute("SELECT v.details,v.status FROM versions v JOIN matches m USING(match_id) "
                       "WHERE v.match_id=? AND v.digest=? AND v.digest=m.canonical "
                       "AND v.revision=? AND v.path=? AND v.status=m.status "
                       "AND length(CAST(v.details AS BLOB)) <= 65536",
                       (mid, game["sha256"], game["revision"], game["path"])).fetchone()
    require(entry and entry[1] in READABLE, "Unresolved match version")
    members = db.execute("SELECT archive,name FROM members WHERE match_id=? AND digest=? "
                         "ORDER BY archive", (mid, game["sha256"])).fetchall()
    require(members and members == [(a, mid + ".json") for a in game["archives"]],
            "Changed archive membership")
    details = parse(entry[0])
    require(details["match_id"] == mid and details["status"] == entry[1]
            and details["revision"] == game["revision"] and details["path"] == game["path"]
            and details["venue_id"] == game["venue_id"], "Inconsistent match metadata")
    rules = game["eligibility"]
    row = dict(match_id=mid, revision=game["revision"], path=game["path"], sha256=game["sha256"],
               schema=details["schema"], deliveries=details["metrics"]["deliveries"],
               venue_id=game["venue_id"], archives=game["archives"], status=game["status"],
               format=game["format"], scope=game["scope"], competition=game["competition"],
               edition_or_series=game["edition_or_series"], match_use=rules["match"],
               missing_fields=game["missing_fields"], warnings=rules["warnings"],
               schema_warnings=details["warnings"], official_career=rules["official_career"],
               competition_scope=rules["competition"], holds_json=encode(rules["holds"]).decode().strip(),
               details_sha256=sha(entry[0].encode()))
    return row, entry[0]


def process_batch(root: Path, db: sqlite3.Connection, games: dict, ids: tuple[str, ...],
                  masters: dict, register_key: str, verify: bool) -> tuple[dict, Counter]:
    rows = []
    for mid in ids:
        game = games[mid]
        with quarantine(root, verify, game["path"], game["sha256"]):
            rows.append(match_row(db, mid, game))
    raw = b"".join(encode(row) for row, _ in rows)
    require(0 < len(raw) <= 2 * MIB, "Review Bronze batch size")
    digest = sha(raw)
    key = sha(encode([VERSION, register_key, digest]))
    path = OUTPUT / "matches" / f"batch_{short_key(key)}.jsonl"
    cached = read(root, path, 2 * MIB)
    require(cached is None or cached == raw, "Conflicting batch manifest")
    require(cached or not verify, "Missing batch manifest")
    totals = Counter()
    for row, details in rows:
        with quarantine(root, verify, row["path"], row["sha256"]):
            data = checked(root, Path(row["path"]), row["sha256"], MAX_JSON)
            if not cached:
                parsed = inspect_match(data, row["match_id"], masters)
                require(parsed["status"] in READABLE and
                        encode(dict(parsed, path=row["path"])) == encode(parse(details)),
                        "Match schema or inventory mismatch")
        totals.update(matches=1, deliveries=row["deliveries"], memberships=len(row["archives"]),
                      warnings=int(bool(row["warnings"])), missing=int(row["missing_fields"]))
    if not cached:
        save(root, path, raw)
    return dict(path=str(path), sha256=digest, rows=len(rows), size=len(raw)), totals


def run(root: Path, verify: bool = False) -> dict:
    with worker_lock(root):
        preflight(root, ALLOWANCE)
        with quarantine(root, verify, str(HISTORY), players.HISTORY):
            snapshot = parse(checked(root, HISTORY, players.HISTORY, 32 * MIB))
            games = snapshot["matches"]
            require(snapshot["levels"]["L1"] == len(games) > 0 and
                    all(r["analytics"] == "excluded" for r in snapshot["references"].values()),
                    "Unexpected historical scope")
        for ref in snapshot["references"].values():
            for path in (ref["path"], ref["source"]["local_path"]):
                with quarantine(root, verify, path, ref["sha256"]):
                    checked(root, Path(path), ref["sha256"], MIB)
        evidence = dict(history=dict(path=str(HISTORY), sha256=players.HISTORY))
        for name, digest in (("quality", QUALITY), ("competitions", COVERAGE), ("coverage", PILOT)):
            path = report_path(name, digest, wikidata=name == "coverage")
            with quarantine(root, verify, str(path), digest):
                checked(root, path, digest, 32 * MIB)
            evidence[name] = dict(path=str(path), sha256=digest)
        original = snapshot["originals"]
        archives, tables, masters = sources(root, original["receipts"], verify)
        media = profiles(root, snapshot, masters, verify)
        batches, totals = [], Counter()
        register_key = sha(encode(tables))
        remaining = ALLOWANCE
        with ExitStack() as stack:
            with quarantine(root, verify, INDEX):
                db = stack.enter_context(inventory(root / BRONZE, True))
            for ids in batched(sorted(games), BATCH):
                require(available_memory() >= 2 * GIB + GIB // 2, "Memory reserve")
                require(remaining >= 3 * MIB, "Review Bronze manifest allowance")
                batch, counts = process_batch(root, db, games, ids, masters, register_key, verify)
                remaining -= batch["size"] + 4096
                batches.append(batch)
                totals.update(counts)
            with quarantine(root, verify, INDEX):
                for aid, receipt in archives.items():
                    source, summary = db.execute("SELECT source,summary FROM archives WHERE id=?",
                                                 (aid,)).fetchone()
                    require(source == receipt["source_id"] and parse(summary)["sha256"] == receipt["sha256"],
                            "Changed archive identity")
                require(verify_index(db, root, set(archives)) == totals["matches"] == original["canonical"]
                        and totals["memberships"] == original["memberships"]
                        and totals["deliveries"] == snapshot["readiness"]["totals"]["deliveries"],
                        "Inventory totals differ")
        raw = encode(dict(version=VERSION, evidence=evidence, registers=tables, profiles=media,
                          batches=batches, totals=totals, levels=snapshot["levels"]))
        digest = sha(raw)
        require(digest == READY, "Unexpected Bronze release. Review the snapshot and validation rules")
        path = OUTPUT / f"ready_{short_key(digest)}.json"
        save(root, path, raw, verify)
        return dict(path=str(path), sha256=digest, batches=len(batches), **totals)
