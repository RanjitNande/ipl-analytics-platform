"""Prepare a private, restartable Bronze manifest without copying source records."""

import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from itertools import batched
from pathlib import Path

from bronze.recovery import (
    Inputs, OUTPUT, PROFILE_LIMITS, Publication, committed, freeze_profiles, recover,
)
from bronze.schema import MATCH_ID, MAX_JSON, READABLE, inspect_match
from bronze.validation import check_index, inventory, reconcile
from common.security import AcquisitionError, MIB, encode, parse, require, sha
from common.storage import (
    COVERAGE, GIB, PILOT, QUALITY, available_memory, preflight, private_folder, report_path,
    short_key, worker_lock,
)
from data_collection import manifest, matches, media_audit, photos, profiles as players, stadiums
from data_collection.catalogue import PILOT as PILOT_SOURCES, REGISTERS
from data_collection.download import Downloader
from data_collection.reconcile import provenance
from data_collection.validation import registers
from data_collection.wikimedia import MANIFESTS


BRONZE = Path("data/bronze")
HISTORY = report_path("historical_manifest", players.HISTORY)
PROFILES = BRONZE / "profiles/players.json"
PORTRAITS = MANIFESTS / "portraits_current.json"
STADIUMS = stadiums.MANIFESTS / "stadiums.json"
INDEX = str(BRONZE / "manifests/global.sqlite")
# Reviewed (history, validation rules) -> logical version rows. Never pin generated output.
APPROVED = {
    ("f3627ae7cba99bda93bb56eb69d65a9f2ae4741f04a97110f44a15f8866b7872", 3):
        "8af2c59d989467c7bc8574be09ea14ebeb729619d4fa7149972b5cb3a2aa3294",
}
VERSION = 3
BATCH = 500
ALLOWANCE = 64 * MIB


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
        Publication(root, path, raw, False).publish()
        raise AcquisitionError(f"Review {path}. {reason}") from None


def sources(files: Inputs, receipts: dict, verify: bool) -> tuple[dict, dict, dict]:
    """Recheck acquisition observations, original bytes and readable Register files."""
    root = files.root
    job = Downloader(workspace=root)
    approved = job.sources | matches.sources(job) | {s.source_id: s for s, _ in matches.catalogue(job)}
    with quarantine(root, verify, "data/downloads/manifests"):
        objects = private_folder(root, "objects", create=False)
        folder = private_folder(root, "manifests", create=False)
        files.seal(folder)
        files.seal(objects)
        for entry in folder.iterdir():
            require(entry.suffix == ".json", "Unexpected acquisition manifest")
            files.watch(entry.relative_to(root), mode=0o600)
        records = {r["acquisition_id"]: r for r in manifest.observations(folder)
                   if r["status"] != "failed"}
        require(records.keys() == receipts.keys(), "Unreviewed or missing acquisition")
        require({entry.name for entry in objects.iterdir()} == {r["sha256"] for r in receipts.values()},
                "Unexpected acquisition object inventory")
    archives, tables = {}, {}
    for aid, receipt in receipts.items():
        record = records[aid]
        key = receipt["source_id"]
        with quarantine(root, verify, receipt["local_path"], receipt["sha256"]):
            files.watch(Path(receipt["local_path"]), links=2 if key in PILOT_SOURCES else 1)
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
            files.seal((root / table["path"]).parent)
            files.checked(Path(table["path"]), table["sha256"], 4 * MIB)
    with quarantine(root, verify, "Cricsheet Register"):
        masters, summary = registers({name: root / row["path"] for name, row in tables.items()})
        for name, row in tables.items():
            row.update(summary[name])
    return archives, tables, masters


def profiles(files: Inputs, snapshot: dict, masters: dict, verify: bool) -> dict:
    root = files.root
    for path in (PROFILES, PORTRAITS, STADIUMS):
        files.seal((root / path).parent)
    with quarantine(root, verify, str(PORTRAITS), media_audit.PORTRAITS):
        portraits = parse(files.checked(PORTRAITS, media_audit.PORTRAITS, 2 * MIB))
    with quarantine(root, verify, str(PROFILES), photos.PROFILES):
        release = parse(files.checked(PROFILES, photos.PROFILES, 16 * MIB))
        people = release["profiles"]
        require(release["history"] == players.HISTORY and people.keys() <= masters["people"],
                "Player snapshot mismatch")
        media_audit.check_people(people, snapshot["readiness"]["people"], portraits)
        for person in people.values():
            linked = person["status"] == "linked"
            require(person["status"] in {"linked", "unlinked", "identity_review"}
                    and linked == ("wikidata" in person) == ("profile" in person)
                    and isinstance(person["holds"], list), "Invalid player profile")
    with quarantine(root, verify, str(STADIUMS), media_audit.STADIUMS):
        grounds = parse(files.checked(STADIUMS, media_audit.STADIUMS, 2 * MIB))
        venues = grounds["venues"]
        require(grounds["history"] == players.HISTORY and venues.keys() == masters["venues"]
                and all((v["status"] == "linked") == ("profile" in v) for v in venues.values()),
                "Invalid stadium profile")
        counts = Counter(m["venue_id"] for m in snapshot["matches"].values())
        media_audit.check_venues(venues, grounds["images"], counts)
    with quarantine(root, verify, "Bronze images and previews", media_audit.PREVIEWS):
        for image in portraits["images"] + grounds["images"]:
            files.seal((root / image["local_path"]).parent)
            files.watch(Path(image["local_path"]))
            if "player_id" in image:
                files.seal((root / image["thumbnail_path"]).parent)
                files.watch(Path(image["thumbnail_path"]))
        preview = media_audit.check_media(root, portraits["images"], grounds["images"])
        require(preview == media_audit.PREVIEWS, "Changed image previews")
    return dict(players=dict(path=str(PROFILES), sha256=photos.PROFILES, rows=len(people),
                             groups=Counter(p["group"] for p in people.values())),
                portraits=dict(path=str(PORTRAITS), sha256=media_audit.PORTRAITS,
                               images=len(portraits["images"])),
                stadiums=dict(path=str(STADIUMS), sha256=media_audit.STADIUMS,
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


def process_batch(files: Inputs, db: sqlite3.Connection, games: dict, ids: tuple[str, ...],
                  masters: dict, register_key: str, verify: bool) -> tuple[dict, Counter, Publication]:
    root = files.root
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
    output = Publication(root, path, raw, verify)
    files.guard(path)
    cached = output.complete()
    totals = Counter()
    for row, details in rows:
        with quarantine(root, verify, row["path"], row["sha256"]):
            data = files.checked(Path(row["path"]), row["sha256"], MAX_JSON)
            if not cached:
                parsed = inspect_match(data, row["match_id"], masters)
                require(parsed["status"] in READABLE and
                        encode(dict(parsed, path=row["path"])) == encode(parse(details)),
                        "Match schema or inventory mismatch")
        totals.update(matches=1, deliveries=row["deliveries"], memberships=len(row["archives"]),
                      warnings=int(bool(row["warnings"])), missing=int(row["missing_fields"]))
    if not cached:
        output.prepare()
    return dict(path=str(path), sha256=digest, rows=len(rows), size=len(raw)), totals, output


def _process(files: Inputs, verify: bool) -> tuple[dict, list[dict]]:
    root = files.root
    versions = APPROVED.get((players.HISTORY, VERSION))
    require(versions, "Unapproved validation version or snapshot")
    preflight(root, ALLOWANCE)
    with quarantine(root, verify, str(HISTORY), players.HISTORY):
        snapshot = parse(files.checked(HISTORY, players.HISTORY, 32 * MIB))
        games = snapshot["matches"]
        require((snapshot["quality"], snapshot["coverage"], snapshot["pilot"]) ==
                (QUALITY, COVERAGE, PILOT), "Evidence and history disagree")
        require(snapshot["levels"]["L1"] == len(games) > 0 and
                all(r["analytics"] == "excluded" for r in snapshot["references"].values()),
                "Unexpected historical scope")
    for ref in snapshot["references"].values():
        for path in (ref["path"], ref["source"]["local_path"]):
            with quarantine(root, verify, path, ref["sha256"]):
                files.checked(Path(path), ref["sha256"], MIB)
    evidence = dict(history=dict(path=str(HISTORY), sha256=players.HISTORY))
    for name, digest in (("quality", QUALITY), ("competitions", COVERAGE), ("coverage", PILOT)):
        path = report_path(name, digest, wikidata=name == "coverage")
        with quarantine(root, verify, str(path), digest):
            files.checked(path, digest, 32 * MIB)
        evidence[name] = dict(path=str(path), sha256=digest)
    original = snapshot["originals"]
    archives, tables, masters = sources(files, original["receipts"], verify)
    media = profiles(files, snapshot, masters, verify)
    batches, outputs, totals = [], [], Counter()
    register_key = sha(encode(tables))
    remaining = ALLOWANCE - sum(PROFILE_LIMITS.values())
    with ExitStack() as stack:
        with quarantine(root, verify, INDEX):
            files.watch_index(Path(INDEX))
            db = stack.enter_context(inventory(root / BRONZE, True))
            previous = reconcile(files, db, archives, tables, snapshot, versions)
        files.prepare_output(verify)
        for ids in batched(sorted(games), BATCH):
            require(available_memory() >= 2 * GIB + GIB // 2, "Memory reserve")
            require(remaining >= 3 * MIB, "Review Bronze manifest allowance")
            batch, counts, output = process_batch(files, db, games, ids, masters, register_key, verify)
            remaining -= batch["size"] + 4096
            batches.append(batch)
            outputs.append(output)
            totals.update(counts)
        files.confirm()
        with quarantine(root, verify, INDEX):
            check_index(db, root, set(archives), seal=files.seal)
            require(totals["matches"] == original["canonical"]
                    and totals["deliveries"] == snapshot["readiness"]["totals"]["deliveries"],
                    "Inventory totals differ")
    protected, snapshots = committed(files, verify)
    freeze_profiles(files, media, verify, snapshots)
    raw = encode(dict(version=VERSION, versions_sha256=versions, evidence=evidence, registers=tables,
                      profiles=media, batches=batches, totals=totals, levels=snapshot["levels"],
                      superseded_versions=previous, all_memberships=original["memberships"]))
    digest = sha(raw)
    path = OUTPUT / f"ready_{short_key(digest)}.json"
    ready = Publication(root, path, raw, verify)
    # A durable list of every pending batch survives interruption during promotion.
    ready.ensure_plan()
    files.confirm()
    expected = recover(files, ready, batches, verify, protected)
    files.confirm()
    for batch, output in zip(batches, outputs, strict=True):
        output.publish(files.confirm_index)
        files.checked(Path(batch["path"]), batch["sha256"], 2 * MIB)
    files.seal(root / OUTPUT / "matches")
    require({item.name for item in (root / OUTPUT / "matches").iterdir()} == expected,
            "Unexpected batch inventory")
    files.seal(root / OUTPUT / "profiles")
    ready.publish(files.confirm)
    files.checked(path, digest, MIB)
    files.seal(root / OUTPUT)
    files.confirm()
    return dict(path=str(path), sha256=digest, batches=len(batches), **totals), batches


def run(root: Path, verify: bool = False) -> dict:
    with worker_lock(root):
        result, _ = _process(Inputs(root), verify)
        return result


def verified_matches(root: Path) -> Iterator[tuple[dict, bytes]]:
    """Consume only these bytes. Commit downstream results only after successful exhaustion."""
    with worker_lock(root):
        files = Inputs(root)
        _, batches = _process(files, True)
        for batch in batches:
            raw = files.checked(Path(batch["path"]), batch["sha256"], 2 * MIB)
            for line in raw.splitlines():
                row = parse(line)
                yield row, files.checked(Path(row["path"]), row["sha256"], MAX_JSON)
        files.confirm()
