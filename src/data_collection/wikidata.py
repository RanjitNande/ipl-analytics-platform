"""Collect and classify historical Wikidata references."""

import hashlib
import json
import os
import re
import sqlite3
import stat
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from common.security import _check_folder, invalid_constant, require, unique_fields
from common.storage import (
    _publish, current_path, preflight, private_folder, report_path, worker_lock,
)
from data_collection import manifest
from data_collection.download import Downloader
from data_collection.manifest import Source, WIKIDATA_IDS, WIKIDATA_URL


TYPES = {"Q1366722": "matches", "Q27020041": "editions", "Q500834": "tournaments",
         "Q50846468": "series", "Q119778717": "series"}
# Reviewed event context. Do not infer the gender, format or status of arbitrary labels.
FINALS = {
    "Q96365120": (1988, "women", {"Q5378062", "Q4823736"}),
    "Q8406397": (1987, "men", {"Q142555", "Q1321565"}),
    "Q5262151": (1992, "men", {"Q182538", "Q1321565"}),
    "Q14422139": (1996, "men", {"Q142555", "Q203092"}),
}
OUTCOMES = ("confirmed_existing", "verified_additional", "possible", "conflicting",
            "insufficient", "non_match")
UNKNOWN = "unknown"


def values(entity: dict, prop: str) -> list:
    """Retain every active value for conflict detection. Raw ranks are never discarded."""
    result = []
    claims = entity["claims"].get(prop, [])
    require(isinstance(claims, list), "Invalid statements")
    for claim in claims:
        require(claim["rank"] in {"normal", "preferred", "deprecated"}
                and claim["mainsnak"]["property"] == prop, "Unexpected statement")
        if claim["rank"] == "deprecated":
            continue
        snak = claim["mainsnak"]
        if snak["snaktype"] in {"somevalue", "novalue"}:
            result.append(None)
        else:
            require(snak["snaktype"] == "value", "Unknown snak")
            value = snak["datavalue"]["value"]
            if prop in {"P585", "P580", "P582", "P571"}:
                require(snak["datavalue"]["type"] == "time" and isinstance(value, dict), "Invalid time")
            elif prop != "P393":
                require(snak["datavalue"]["type"] == "wikibase-entityid", "Invalid linked value")
                value = value["id"]
                require(re.fullmatch(r"Q[1-9][0-9]*", value), "Invalid linked item")
            result.append(value)
    return result


def period(value: dict | None) -> str:
    if not value or value["precision"] not in (9, 10, 11):
        return UNKNOWN
    if (value.get("before") or value.get("after") or value.get("timezone")
            or value["calendarmodel"].split("/")[-1] != "Q1985727"):
        return UNKNOWN
    timestamp = value["time"]
    require(re.fullmatch(r"\+\d{4}-\d\d-\d\dT00:00:00Z", timestamp), "Unsupported date")
    length = {9: 4, 10: 7, 11: 10}[value["precision"]]
    stamp = timestamp[1:length + 1]
    date.fromisoformat(stamp + {4: "-01-01", 7: "-01", 10: ""}[length])
    return stamp


def catalogue(db: sqlite3.Connection) -> tuple[dict, dict]:
    """Index only canonical metadata. Group by provider label, season and class."""
    events = defaultdict(Counter)
    dates = defaultdict(list)
    sides = defaultdict(set)
    years = Counter()
    for mid, details in db.execute(
            "SELECT v.match_id,v.details FROM versions v JOIN matches m USING(match_id) "
            "WHERE v.digest=m.canonical ORDER BY v.match_id"):
        row = json.loads(details)
        require(row["match_id"] == mid, "Mismatched inventory ID")
        start = row["dates"][0]
        years[start[:4]] += 1
        group = " / ".join((str(row["season"]), row["gender"], row["team_type"], row["match_type"]))
        events[row["event"] or "(unlisted)"][group] += 1
        if row["event"] and row["team_type"] == "international":
            sides[row["event"], group].update(row["teams"])
        dates[start].append(mid)
    require(years and sum(years.values()) == db.execute("SELECT count(*) FROM matches").fetchone()[0],
            "Incomplete Cricsheet index")
    bilateral = defaultdict(dict)
    for (event, group), names in sides.items():
        if len(names) == 2:
            bilateral[event][group] = sorted(names)
    return dict(start_years=years, by_event_season=events, two_side_labels=bilateral), dates


def reconcile(entity: dict, stamp: str, dates: dict, *, reviewed_id: str | None = None) -> tuple:
    """No inferred ID crosswalk. A reviewed ID still needs an exact date and unique candidate."""
    teams = values(entity, "P1923")
    winners = values(entity, "P1346")
    if len(set(winners)) > 1 or (winners and winners[0] and all(teams)
                                 and teams and winners[0] not in teams):
        return "conflicting", "winner discrepancy", []
    if stamp == UNKNOWN or len(teams) != 2 or not all(teams) or teams[0] == teams[1]:
        return "insufficient", "need a date and two distinct sides", []
    candidates = sorted(mid for day, ids in dates.items() if day.startswith(stamp) for mid in ids)
    context = FINALS.get(entity["id"])
    if context and (str(context[0]) != stamp[:4] or set(teams) != context[2]):
        return "conflicting", "changed final participants or year", candidates
    if reviewed_id is not None:
        if len(stamp) == 10 and candidates == [reviewed_id]:
            return "confirmed_existing", "previously reviewed provider link", candidates
        return "conflicting", "reviewed link disagrees with dates", candidates
    if candidates or len(stamp) != 10:
        return "possible", "review dates, aliases and fixture identifiers", candidates
    # Phase 3C.4 documented the ICC account of this final. Verify existence only.
    if (entity["id"] == "Q96365120" and entity["lastrevid"] == 1990592054
            and stamp == "1988-12-18" and stamp < min(dates)
            and values(entity, "P276") == ["Q330136"] and values(entity, "P2094") == ["Q8031140"]):
        return "verified_additional", "1988 final corroborated in Phase 3C.4, L4 only", []
    return "possible", "no independently reviewed fixture evidence", []


def describe(entity: dict, record: dict, dates: dict) -> dict:
    key = entity["id"]
    types = {TYPES[t] for t in values(entity, "P31") if t in TYPES}
    kind = next(iter(types)) if len(types) == 1 else "review"
    stamps = values(entity, "P585") or values(entity, "P580") or values(entity, "P571")
    periods = {period(v) for v in stamps}
    stamp = next(iter(periods)) if len(periods) == 1 else UNKNOWN
    outcome, reason, candidates = "non_match", "context entity only", []
    if len(types) > 1 or len(periods) > 1:
        outcome, reason = "conflicting", "inconsistent classification or time"
    elif kind == "review" or values(entity, "P641") != ["Q5375"]:
        kind, outcome, reason = "review", "insufficient", "unconfirmed cricket type"
    elif kind == "matches":
        outcome, reason, candidates = reconcile(entity, stamp, dates)
        if outcome == "verified_additional" and record["sha256"] != (
                "658ed0f7ec61c60a3145920591c0e2093b9bc7a8c3910c7eec20d512b7ea3cbf"):
            outcome, reason = "possible", "review changed evidence"
    context = FINALS.get(key) if kind == "matches" else None
    gender = context[1] if context else UNKNOWN
    competition = ("Women's Cricket World Cup" if gender == "women" else "Cricket World Cup"
                   ) if context else UNKNOWN
    edition = str(context[0]) if context else UNKNOWN
    label = entity.get("labels", {}).get("en", {}).get("value")
    require(label is None or isinstance(label, str), "Invalid name")
    return dict(requested=record["entity_id"], returned=key, name=label, kind=kind,
                revision=entity["lastrevid"], retrieved=record["acquired_at_utc"],
                observation=record["acquisition_id"], sha256=record["sha256"],
                identity_hold=key != record["entity_id"], period=stamp, year=stamp[:4] if stamp != UNKNOWN else UNKNOWN,
                gender=gender, format="ODI context" if context else UNKNOWN,
                competition=competition, edition=edition, series=UNKNOWN,
                stage="final" if context else UNKNOWN, official_status=UNKNOWN,
                level="L4" if outcome == "verified_additional" else "unaccepted",
                outcome=outcome, reason=reason, date_candidates=candidates,
                claims={p: values(entity, p) for p in (
                    "P31", "P641", "P1923", "P585", "P580", "P582", "P571", "P276",
                    "P17", "P361", "P3450", "P527", "P3967", "P2094", "P1346", "P393")})


def summarize(rows: dict, overview: dict) -> dict:
    matches = [r for r in rows.values() if r["kind"] == "matches"]
    groups = {field: Counter(r[field] for r in matches)
              for field in ("year", "gender", "format", "competition", "edition", "series", "level")}
    outcomes = Counter(dict.fromkeys(OUTCOMES, 0))
    outcomes.update(r["outcome"] for r in rows.values())
    groups["level"].update(dict.fromkeys(("L1", "L2", "L3", "L4"), 0))
    return dict(acquired=len(rows), candidate_matches=len(matches), outcomes=outcomes,
                kinds=Counter(r["kind"] for r in rows.values()), candidate_groups=groups,
                entities=rows, cricsheet=overview,
                limits="No global denominator. Date candidates are not links. Context is not career eligibility.")


MIB = 1024**2
LIMIT = 16 * MIB
INPUTS = Path("data/downloads/wikidata")
BRONZE = Path("data/bronze/wikidata")
REPORTS = Path("data/reports/wikidata")


def source(qid: str) -> Source:
    require(qid in WIKIDATA_IDS, "Unreviewed item")
    return Source("wikidata-" + qid.lower(), "wikidata", "Historical cricket reference",
                  WIKIDATA_URL + qid + ".json", "application/json", 250_000, "CC0-1.0",
                  "https://creativecommons.org/publicdomain/zero/1.0/",
                  "Wikidata contributors", entity_id=qid)


def allocated(root: Path) -> int:
    device = root.stat().st_dev

    def usage(path: Path) -> int:
        info = path.lstat()
        blocks = info.st_blocks * 512
        if stat.S_ISDIR(info.st_mode):
            _check_folder(path, device)
            return blocks + sum(usage(child) for child in path.iterdir())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                and info.st_dev == device and info.st_nlink == 1 and not info.st_mode & 0o077,
                "Unsafe pilot file")
        return blocks

    total = 0
    for relative in (INPUTS, BRONZE, REPORTS):
        for parent in reversed(relative.parents):
            if parent != Path(".") and os.path.lexists(root / parent):
                _check_folder(root / parent, device)
        if os.path.lexists(root / relative):
            total += usage(root / relative)
    return total


def reserve(root: Path) -> None:
    # One response, manifest, readable copy and filesystem overhead or one report.
    require(allocated(root) + MIB <= LIMIT, "Pilot requires another MiB of headroom")
    preflight(root, MIB)


def parse(raw: bytes, qid: str) -> dict:
    require(qid in WIKIDATA_IDS, "Unreviewed item")
    require(0 < len(raw) <= 250_000, "Invalid response size")
    # One reviewed response returned a different ID. Keep it on hold, never follow it.
    if (qid == "Q10761906" and hashlib.sha256(raw).hexdigest()
            == "f95d7d3289f0de52cb38af252a015ad5861ad2fd42e1b0cf98d23caec600d5d9"):
        qid = "Q192202"
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                      parse_constant=invalid_constant)
    require(isinstance(data, dict) and isinstance(data.get("entities"), dict)
            and list(data["entities"]) == [qid], "Unexpected entity response")
    entity = data["entities"][qid]
    require(isinstance(entity, dict) and entity.get("id") == qid and entity.get("type") == "item"
            and type(entity.get("lastrevid")) is int and entity["lastrevid"] > 0
            and isinstance(entity.get("claims"), dict) and "redirects" not in entity,
            "Invalid item or revision")
    return entity


def retrieve(job: Downloader, qid: str, execute: bool) -> tuple[dict, dict, bytes]:
    """Caller holds the single checkout lock. Only an explicit execution may fetch."""
    root = job.workspace
    item = source(qid)
    reserve(root)
    if execute:
        record = job._acquire(item, False)
    else:
        record = manifest.cached(private_folder(root, "manifests", create=False, wikidata=True),
                                 private_folder(root, "objects", create=False, wikidata=True), item)
        require(record, "Missing cached item")
    obj = root / current_path(record["local_path"])
    manifest.verify_object(obj, item)
    if execute and obj.stat().st_mode & 0o777 == 0o600:
        obj.chmod(0o400)
    require(obj.stat().st_mode & 0o777 == 0o400, "Unsafe response mode")
    raw = obj.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == record["sha256"], "Response changed")
    return parse(raw, qid), record, raw


def run(job: Downloader, *, execute: bool = False) -> Path:
    """Execute resumes a fixed partition list. Default mode verifies every output offline."""
    from bronze.validation import inventory

    root = job.workspace
    with worker_lock(root):
        reserve(root)
        require(len(set(WIKIDATA_IDS)) == len(WIKIDATA_IDS) <= 10, "Invalid partition list")
        with inventory(root / "data/bronze", True) as db:
            overview, dates = catalogue(db)
        rows = {}
        expected = set()
        for qid in WIKIDATA_IDS:
            entity, record, raw = retrieve(job, qid, execute)
            key = entity["id"]
            require(key not in rows, "Repeated returned ID")
            row = describe(entity, record, dates)
            # The pinned reference and competition reports share this original evidence key.
            row["path"] = f"data/bronze/historical_references/wikidata/{row['kind']}/{key.lower()}.json"
            target = root / current_path(row["path"])
            _publish(target, raw, record["sha256"], root / "data/bronze", not execute)
            expected.add(target)
            rows[key] = row
        require({p for p in (root / BRONZE).rglob("*") if p.is_file()} == expected,
                "Unexpected reference file")
        report = summarize(rows, overview)
        raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        require(len(raw) <= 850_000, "Review report size")
        reserve(root)
        digest = hashlib.sha256(raw).hexdigest()
        path = root / report_path("coverage", digest, wikidata=True)
        _publish(path, raw, digest, root / "data", not execute)
        require(allocated(root) <= LIMIT, "Pilot allocation exceeded")
        return path
