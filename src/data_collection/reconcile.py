"""Reconcile only the reviewed historical snapshot. No acquisition or source edits."""

import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from bronze.schema import MATCH_ID, MAX_JSON
from bronze.validation import inventory
from common.security import require
from common.storage import (
    COVERAGE, GIB, PILOT, QUALITY, available_memory, current_path, preflight, private_folder,
    report_path, worker_lock,
)
from data_collection import competitions, manifest, matches as history, wikidata
from data_collection.catalogue import REGISTERS
from data_collection.competitions import LIMIT, read_private
from data_collection.coverage import POLICY, Readiness, eligibility, restrictions
from data_collection.download import Downloader, validate_zip
from data_collection.manifest import ROOT
from data_collection.quality import verify_index


def provenance(record: dict) -> dict:
    fields = ("source_id", "source_url", "acquired_at_utc", "sha256", "license_id",
              "license_url", "source_revision")
    source = {field: record[field] for field in fields}
    source["local_path"] = current_path(record["local_path"])
    return source


def originals(job: Downloader, db: sqlite3.Connection, audit: dict, coverage: dict) -> dict:
    """Bind every physical member to all retained archives via the acquisition ID."""
    root = job.workspace
    bronze = root / "data/bronze"
    objects = private_folder(root, "objects", create=False)
    sources = job.sources | history.sources(job) | {s.source_id: s for s, _ in history.catalogue(job)}
    # The calendar downloader skips the two years already held by the pilot.
    annual = {"cricsheet-" + row["year"] for row in json.loads((ROOT / "configs/years.json").read_bytes())}
    registers = {"cricsheet-" + k: path for k, path in REGISTERS.items()}
    inputs = audit["inventory"]["inputs"]
    require(set(inputs) == set(annual) | set(registers) | {"cricsheet-wpl", "cricsheet-hnd"}
            and {p.name for p in objects.iterdir()} == set(inputs.values()), "Unexpected input set")
    receipts = {}
    memberships = defaultdict(list)
    for record in manifest.observations(private_folder(root, "manifests", create=False)):
        if record["status"] == "failed":
            continue
        key, aid = record["source_id"], record["acquisition_id"]
        require(aid not in receipts and inputs[key] == record["sha256"]
                and manifest.verified_record(record, objects, sources[key]), "Invalid original")
        receipts[aid] = provenance(record)
        path = root / current_path(record["local_path"])
        if key in registers:
            copy = bronze / registers[key]
            history._publish(copy, path.read_bytes(), inputs[key], bronze, True)
            receipts[aid]["bronze"] = str(copy.relative_to(root))
            continue
        require(coverage["archives"][aid] == key, "Wrong archive source")
        source, summary = db.execute("SELECT source,summary FROM archives WHERE id=?", (aid,)).fetchone()
        require(source == key and json.loads(summary)["sha256"] == inputs[key], "Archive mismatch")
        hashes = validate_zip(path, job.limits)
        members = {name: sha for name, sha in hashes.items() if name.endswith(".json")}
        for mid, name, sha in db.execute("SELECT match_id,name,digest FROM members WHERE archive=?", (aid,)):
            require(name == mid + ".json" and members.pop(name, None) == sha
                    == coverage["fixtures"][mid]["digest"], "Archive member mismatch")
            memberships[mid].append(aid)
        require(not members, "Unindexed member")
    require(Counter(r["source_id"] for r in receipts.values()) == Counter(inputs.keys()),
            "Missing or duplicate source")
    fixtures = coverage["fixtures"]
    count = verify_index(db, root, set(coverage["archives"]))
    require(count == len(fixtures) and set(memberships) == set(fixtures)
            and all(sorted(ids) == fixtures[mid]["archives"] for mid, ids in memberships.items()),
            "Fixture links changed")
    totals = dict(annual=len(annual), archives=len(coverage["archives"]),
                  memberships=sum(map(len, memberships.values())), canonical=count)
    totals["overlaps"] = totals["memberships"] - count
    require(all(v == audit["inventory"][k] for k, v in totals.items()), "Inventory mismatch")
    return dict(receipts=receipts, physical_datasets=count + len(registers), **totals)


def reference_identity(item: dict, first: str) -> str | None:
    """The only corroborated additional identity predates all accepted L1 play."""
    if item["level"] == "unaccepted":
        require(item["outcome"] in ("non_match", "possible"), "Unreviewed reference")
        return None
    require(item["level"] == "L4" and item["outcome"] == "verified_additional"
            and item["requested"] == item["returned"] == "Q96365120"
            and item["period"] == "1988-12-18" < first and item["stage"] == "final"
            and not item["date_candidates"] and not item["identity_hold"], "Review identity overlap")
    return "wikidata:" + item["returned"]


def references(job: Downloader, coverage: dict) -> dict:
    first = min(min(f["dates"]) for f in coverage["fixtures"].values())
    result = {}
    for key, item in coverage["references"].items():
        entity, record, raw = wikidata.retrieve(job, item["requested"], False)
        require(entity["id"] == key == item["returned"] and entity["lastrevid"] == item["revision"]
                and item["observation"] == record["acquisition_id"] and item["sha256"] == record["sha256"],
                "Reference provenance mismatch")
        path = current_path(item["path"])
        history._publish(job.workspace / path, raw, item["sha256"],
                         job.workspace / "data/bronze", True)
        link = reference_identity(item, first)
        result[key] = dict(item, path=path, canonical=link, analytics="excluded", source=provenance(record))
    require(Counter(k for e in coverage["editions"].values() for k in e["references"])
            == Counter(k for k, ref in result.items() if ref["canonical"]) == Counter(["Q96365120"]),
            "Reference scope mismatch")
    return result


def partition(groups: dict, fixtures: dict) -> dict:
    reverse = {}
    for key, group in groups.items():
        for mid in group["matches"]:
            require(mid not in reverse, "Repeated assignment")
            reverse[mid] = key
    require(reverse.keys() == fixtures.keys(), "Incomplete partition")
    return reverse


def backlog(editions: dict, actions: dict) -> dict:
    """One work item per scope. Never sum ordinals across comparison methods."""
    require(set(actions) == {key for key, e in editions.items() if e["percentage"] != 100},
            "Backlog scope mismatch")
    pending = {}
    for key, action in actions.items():
        entry = editions[key]
        slots = entry["missing_slots"] or []
        require(len(set(slots)) == len(slots), "Repeated slot")
        item = dict(action=action, candidates=entry["ambiguous"])
        if slots:
            basis = entry["denominator_basis"]
            require(basis in ("played", "scheduled") and len(slots) == entry[basis] - len(entry["matches"]),
                    "Unbalanced slots")
            item.update(slots=slots, unit="ODI league" if entry["identity"] == "reviewed_edition"
                        else "Test")
        pending[key] = item
    return pending


def number_gaps(fixtures: dict, gender: str, kind: str, end: int) -> list[int]:
    present = [f["number"] for f in fixtures.values() if f["gender"] == gender
               and f["format"] == kind and f["scope"] == "international"
               and f["number"] and 1 <= f["number"] <= end]
    require(len(present) == len(set(present)), "Review repeated international numbers")
    return sorted(set(range(1, end + 1)) - set(present))


def scopes(coverage: dict, pilot: dict) -> dict:
    fixtures = coverage["fixtures"]
    rebuilt = competitions.build(fixtures, pilot)
    require(all(v == coverage[k] for k, v in rebuilt.items()), "Competition replay changed")
    editions = coverage["editions"]
    groups = coverage["groups"]
    pending = backlog(editions, coverage["backlog"])
    fields = ("name", "period", "gender", "competition", "labels", "identity", "level_counts",
              "scheduled", "played", "observed_play", "percentage", "denominator_basis",
              "references", "status", "abandoned", "cancelled", "no_result")
    return dict(provider_groups=len(groups), two_side_leads=sum(g["two_sides"] for g in groups.values()),
                observed_families=len({e["competition"] for e in editions.values() if e["labels"]}),
                counts=Counter(e["identity"] for e in editions.values()),
                unknown_denominators=sum(e["percentage"] is None for e in editions.values()),
                editions={key: {k: e.get(k) for k in fields} for key, e in editions.items()},
                backlog=pending, slot_leads=sum(len(x.get("slots", [])) for x in pending.values()),
                separate_comparisons=dict(
                    mens_test_1_2000=number_gaps(fixtures, "male", "Test", 2000),
                    womens_odi_1_999=number_gaps(fixtures, "female", "ODI", 999),
                    documented_only=dict(omission_entries=2934, comparison_keys=2932, withheld=388,
                                         evidence="docs/global_coverage.md")),
                limitations="Overlapping leads only. Domestic, associate, youth and historical scope open.")


def matches(db: sqlite3.Connection, root: Path, audit: dict, coverage: dict) -> tuple[dict, dict]:
    fixtures = coverage["fixtures"]
    groups = partition(coverage["groups"], fixtures)
    editions = partition(coverage["editions"], fixtures)
    holds = restrictions(audit)
    require(holds.keys() <= fixtures.keys(), "Orphan restriction")
    ready = Readiness(root / "data/bronze")
    result = {}
    query = ("SELECT v.match_id,v.path,v.digest,v.revision,v.details FROM versions v "
             "JOIN matches m USING(match_id) WHERE v.digest=m.canonical ORDER BY v.match_id")
    for mid, path, digest, revision, details in db.execute(query):
        if len(result) % 250 == 0:
            require(available_memory() >= 2 * GIB + GIB // 2, "Memory reserve")
        game = fixtures[mid]
        row = json.loads(details)
        require(MATCH_ID.fullmatch(mid) and mid == row["match_id"] and mid not in result
                and digest == game["digest"] and revision == game["revision"]
                and path.startswith("data/bronze/matches/") and path.endswith("_" + mid + ".json"),
                "Match linkage changed")
        doc = read_private(root, path, digest, MAX_JSON)
        venue = ready.observe(doc, row, holds[mid])
        observed = competitions.fixture(doc["info"], row["metrics"]["deliveries"])
        require(all(game[k] == v for k, v in observed.items()), "Fixture facts changed")
        eid = editions[mid]
        scope = coverage["editions"][eid]
        result[mid] = dict(canonical="cricsheet:" + mid, level="L1", path=path, sha256=digest,
                           revision=revision, archives=game["archives"], venue_id=venue,
                           format=game["format"], scope=game["scope"], status=game["status"],
                           number=game["number"], provider_group=groups[mid], edition_or_series=eid,
                           competition=scope["competition"], missing_fields=game["missing"],
                           eligibility=eligibility(game, scope["identity"], holds[mid]))
    require(result.keys() == fixtures.keys(), "Unaccounted L1 fixture")
    return result, ready.results(audit)


def publish(root: Path, report: dict, verify: bool) -> Path:
    raw = (json.dumps(report, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    require(len(raw) <= LIMIT, "Review manifest allocation")
    preflight(root, len(raw) + 65536)
    digest = hashlib.sha256(raw).hexdigest()
    target = root / report_path("historical_manifest", digest)
    history._publish(target, raw, digest, root / "data", verify)
    return target


def run(root: Path = ROOT, verify: bool = False) -> Path:
    job = Downloader(workspace=root)
    with worker_lock(root):
        preflight(root, LIMIT)
        audit = read_private(root, str(report_path("quality", QUALITY)), QUALITY, LIMIT)
        pilot = read_private(root, str(report_path("coverage", PILOT, wikidata=True)), PILOT, LIMIT)
        coverage = read_private(root, str(report_path("competitions", COVERAGE)), COVERAGE, LIMIT)
        require(coverage["quality"] == QUALITY and coverage["pilot"] == PILOT
                and coverage["restrictions"] == audit["restrictions"], "Evidence changed")
        scope = scopes(coverage, pilot)
        refs = references(job, coverage)
        with inventory(root / "data/bronze", True) as db:
            sources = originals(job, db, audit, coverage)
            games, readiness = matches(db, root, audit, coverage)
        levels = dict(L1=len(games), L2=0, L3=0, L4=sum(bool(x["canonical"]) for x in refs.values()))
        report = dict(quality=QUALITY, pilot=PILOT, coverage=COVERAGE, attribution=coverage["attribution"],
                      levels=levels, verified_identities=sum(levels.values()), originals=sources,
                      matches=games, references=refs, competitions=scope, readiness=readiness,
                      policy=POLICY, restrictions=audit["restrictions"])
        return publish(root, report, verify)
