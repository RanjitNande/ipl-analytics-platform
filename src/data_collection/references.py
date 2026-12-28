"""Conservative reference decisions. Original Wikibase statements remain in Bronze."""

import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date

from .inventory import require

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
