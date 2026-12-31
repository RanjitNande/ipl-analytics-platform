"""Inventory Cricsheet JSON without applying one competition's rules to all matches."""

import json
import math
import re
from collections import Counter
from collections.abc import Iterator
from datetime import date

from common.security import (
    AcquisitionError, identifier, invalid_constant, number, require, sequence, text,
    unique_fields,
)


FORMATS = {"Test": "test", "MDM": "multi_day", "ODI": "odi", "ODM": "one_day",
           "T20": "t20", "IT20": "t20i"}
READABLE = {"valid", "valid_with_warnings"}
MAX_JSON = 2 * 1024**2
# Reviewed Cricsheet filename stems, including the West Indies T20 Blaze series.
MATCH_ID = re.compile(r"(?:[1-9][0-9]{0,39}|wi_[0-9]{6})")


def delivery_id(match_id: str, revision: int, innings: int, over: int, event: int) -> str:
    """Use zero-based array positions, never the scorer's ball label."""
    require(MATCH_ID.fullmatch(match_id), "Invalid match ID")
    number(revision, 1)
    for index in (innings, over, event):
        number(index)
    return f"cricsheet:{match_id}:{revision}:{innings}:{over}:{event}"


def delivery_ids(row: dict) -> Iterator[str]:
    """Expand a canonical version's compact per-over event counts in source order."""
    require(row["status"] in READABLE, "Unresolved match version")
    for innings, overs in enumerate(row["event_counts"]):
        for over, count in enumerate(overs):
            for event in range(count):
                yield delivery_id(row["match_id"], row["revision"], innings, over, event)


def _object(value: object) -> dict:
    require(isinstance(value, dict), "Expected JSON object")
    return value


def _array(value: object) -> list:
    require(isinstance(value, list), "Expected array")
    return value


def _labels(values: object) -> None:
    for value in sequence(values):
        text(value)


def _result(outcome: dict, teams: list[str], kind: str) -> None:
    """Check the recorded decision, without deriving a winner from the score."""
    if "method" in outcome:
        text(outcome["method"])
    for field in ("winner", "eliminator", "bowl_out"):
        if field in outcome:
            require(text(outcome[field]) in teams, "Unknown result team")
    deciders = outcome.keys() & {"eliminator", "bowl_out"}
    if "result" in outcome:
        result = text(outcome["result"])
        require(result in {"tie", "draw", "no result", "abandoned"}
                and "winner" not in outcome and "by" not in outcome
                and (not deciders or (result == "tie" and len(deciders) == 1)),
                "Conflicting result")
        return
    require("winner" in outcome and not deciders, "Missing or conflicting winner")
    if "by" not in outcome:
        # Some provider decisions (for example awarded games) give only a method.
        require("method" in outcome, "Missing victory margin")
        return
    margin = _object(outcome["by"])
    require(margin.keys() in ({"runs"}, {"wickets"}, {"innings", "runs"}),
            "Conflicting victory margin")
    for amount in margin.values():
        number(amount, 1)
    if "innings" in margin:
        require(kind in {"Test", "MDM"} and margin["innings"] == 1, "Invalid innings margin")
    if "wickets" in margin:
        require(margin["wickets"] <= 10, "Invalid wicket margin")


def _optional_info(info: dict, teams: list[str]) -> None:
    """Validate known optional fields without dropping unknown provider extensions."""
    for key in ("city", "venue"):
        if key in info:
            text(info[key])
    if "match_type_number" in info:
        number(info["match_type_number"], 1)
    if "player_of_match" in info:
        _labels(info["player_of_match"])
    for labels in _object(info.get("officials", {})).values():
        _labels(labels)
    for gap in _array(info.get("missing", [])):
        if isinstance(gap, str):
            text(gap)
            continue
        require(_object(gap), "Empty missing-field declaration")
        for field, details in gap.items():
            text(field)
            if field == "powerplays":
                require(_object(details), "Missing powerplay innings")
                for innings, labels in details.items():
                    require(re.fullmatch("[1-9][0-9]*", innings), "Invalid missing innings")
                    _labels(labels)
            else:
                _labels(details)
    event = _object(info.get("event", {}))
    for key in ("name", "stage", "sub_name", "group", "match_number"):
        if key in event:
            if key in {"group", "match_number"} and type(event[key]) is int:
                number(event[key])
            else:
                text(event[key])
    if "outcome" in info:
        _result(_object(info["outcome"]), teams, info["match_type"])
    if "toss" in info:
        toss = _object(info["toss"])
        require(text(toss["decision"]) in {"bat", "field"} and text(toss["winner"]) in teams,
                "Invalid toss decision or team")
        require(type(toss.get("uncontested", False)) is bool, "Invalid toss flag")
    for attempt in _array(info.get("bowl_out", [])):
        text(_object(attempt)["bowler"])
        text(attempt["outcome"])


def _inspect_play(doc: dict, row: dict, masters: dict[str, set[str]]) -> None:
    info = doc["info"]
    teams = row["teams"]
    warnings = set()
    metrics = Counter(dict.fromkeys(("innings", "overs", "deliveries", "legal", "runs",
                                     "wickets", "innings_penalties"), 0))
    registry = _object(info.get("registry", {}))
    people = _object(registry.get("people", {}))
    venues = _object(registry.get("venues", {}))
    for value in (*people.values(), *venues.values()):
        identifier(value)
    venue = venues.get(info.get("venue"))
    missing = set()
    if venue not in masters["venues"]:
        warnings.add("venue_unresolved")

    def person(name: str) -> None:
        key = people.get(text(name))
        if key is None:
            warnings.add("missing_person_id")
        elif key not in masters["people"]:
            missing.add(key)
            warnings.add("person_unresolved")

    rosters = _object(info["players"])
    require(set(rosters) == set(teams), "Inconsistent roster teams")
    roster_ids = set()
    roster_names = set()
    ambiguous = set()
    for names in rosters.values():
        for name in sequence(names):
            person(name)
            key = people.get(name)
            if name in roster_names or key in roster_ids:
                warnings.add("roster_conflict")
                if key:
                    ambiguous.add(key)
            roster_names.add(name)
            if key:
                roster_ids.add(key)
    if ambiguous:
        row["ambiguous_roster_ids"] = sorted(ambiguous)
    for name in _object(info.get("supersubs", {})).values():
        person(name)
    outcome = _object(info.get("outcome", {}))
    if info.get("missing"):
        warnings.add("source_gaps")
    if row["format"] == "the_hundred" and (
            row["balls_per_over"] != 5 or row["scheduled_overs"] != 20):
        warnings.add("unusual_hundred_schedule")
    if outcome.get("method"):
        warnings.add("adjusted_result")
    innings = _array(doc["innings"])
    if not innings or outcome.get("result") in ("no result", "abandoned"):
        warnings.add("incomplete_or_no_result")
    event_counts = []
    for item in innings:
        inn = _object(item)
        if "absent_hurt" in inn:
            _labels(inn["absent_hurt"])
        require(inn["team"] in teams, "Unknown innings team")
        batting = set(rosters[inn["team"]])
        metrics["innings"] += 1
        for flag in ("declared", "forfeited", "super_over"):
            require(type(inn.get(flag, False)) is bool, "Invalid innings flag")
            if inn.get(flag):
                metrics[flag] += 1
        penalties = _object(inn.get("penalty_runs", {}))
        metrics["innings_penalties"] += sum(number(penalties.get(k, 0)) for k in ("pre", "post"))
        if "target" in inn:
            target = _object(inn["target"])
            number(target["runs"], 1)
            if "overs" in target:
                limit = target["overs"]
                require(type(limit) in (float, int) and math.isfinite(limit) and limit > 0,
                        "Invalid chase limit")
            metrics["targets"] += 1
        for play in _array(inn.get("powerplays", [])):
            text(play["type"])
            require(all(type(play[k]) in (int, float) and math.isfinite(play[k])
                        for k in ("from", "to")) and 0 <= play["from"] <= play["to"],
                    "Invalid powerplay")
            metrics["powerplays"] += 1
        miscounts = {}
        for label, detail in _object(inn.get("miscounted_overs", {})).items():
            require(label.isascii() and label.isdecimal(), "Invalid miscount label")
            count = _object(detail)["balls"]
            if "umpire" in detail:
                text(detail["umpire"])
            if isinstance(count, str):
                require(re.fullmatch("[0-9]+", count), "Invalid miscount count")
                count = int(count)
                warnings.add("text_miscount")
            miscounts[label] = number(count, 1)
            warnings.add("recorded_miscount")
        overs = _array(inn.get("overs", []) if inn.get("forfeited") else inn["overs"])
        if not overs and not inn.get("forfeited"):
            warnings.add("empty_innings")
        if row["scheduled_overs"] and len(overs) > row["scheduled_overs"]:
            warnings.add("beyond_schedule")
        event_counts.append([])
        for pos, over in enumerate(overs):
            ordinal = number(over["over"])
            if ordinal != pos:
                warnings.add("over_sequence")
            metrics["overs"] += 1
            legal = 0
            deliveries = sequence(over["deliveries"])
            event_counts[-1].append(len(deliveries))
            for ball in deliveries:
                if "actual_delivery" in ball:
                    if text(ball["actual_delivery"]) != f"{ordinal}.{legal + 1}":
                        warnings.add("delivery_label")
                else:
                    warnings.add("missing_delivery_label")
                for role in ("batter", "non_striker", "bowler"):
                    person(ball[role])
                require(ball["batter"] != ball["non_striker"], "Duplicate batting partners")
                if (ball["batter"] not in batting or ball["non_striker"] not in batting
                        or ball["bowler"] not in roster_names or ball["bowler"] in batting):
                    warnings.add("roster_role")
                runs = _object(ball["runs"])
                if "non_boundary" in runs:
                    require(type(runs["non_boundary"]) is bool, "Invalid boundary flag")
                extras = _object(ball.get("extras", {}))
                require(not {"wides", "noballs"} <= extras.keys(), "Conflicting extras")
                if extras.get("legbyes") == 0:
                    warnings.add("zero_legbyes")
                require(sum(number(v, 0 if k == "legbyes" else 1) for k, v in extras.items())
                        == number(runs["extras"])
                        and number(runs["batter"]) + runs["extras"] == number(runs["total"]),
                        "Unbalanced runs")
                if extras.keys() - {"wides", "noballs", "byes", "legbyes", "penalty"}:
                    warnings.add("unknown_extra")
                legal += not ("wides" in extras or "noballs" in extras)
                metrics["deliveries"] += 1
                metrics["runs"] += runs["total"]
                for wicket in _array(ball.get("wickets", [])):
                    text(wicket["kind"])
                    person(wicket["player_out"])
                    for fielder in _array(wicket.get("fielders", [])):
                        require(type(_object(fielder).get("substitute", False)) is bool,
                                "Invalid substitute flag")
                        if "name" in _object(fielder):
                            person(fielder["name"])
                        elif fielder.get("substitute") is True:
                            warnings.add("unnamed_substitute")
                        else:
                            raise AcquisitionError("Missing fielder name")
                    metrics["wickets"] += 1
                if "review" in ball:
                    review = _object(ball["review"])
                    require(text(review["by"]) in teams and text(review["decision"]) in
                            {"upheld", "struck down", "technical failure"}, "Invalid review")
                    if "type" in review:
                        require(text(review["type"]) == "wicket", "Unreviewed decision type")
                    if "umpire" in review:
                        text(review["umpire"])
                    require(type(review.get("umpires_call", False)) is bool, "Invalid review flag")
                    person(review["batter"])
                    metrics["reviews"] += 1
                for kind, changes in _object(ball.get("replacements", {})).items():
                    for change in sequence(changes):
                        for field in ("role", "team", "reason"):
                            if field in _object(change):
                                text(change[field])
                        person(change["in"])
                        if "team" in change:
                            require(change["team"] in teams, "Unknown replacement team")
                        if kind == "role":
                            text(change["role"])
                        if kind == "match" or "out" in change:
                            person(change["out"])
                            require(change["in"] != change["out"], "Self replacement")
                        metrics["replacements"] += 1
            metrics["legal"] += legal
            expected = miscounts.pop(str(ordinal), None)
            if expected is not None:
                mismatch = legal != expected
            else:
                mismatch = legal > row["balls_per_over"] or (
                    pos + 1 < len(overs) and legal != row["balls_per_over"])
            if mismatch:
                warnings.add("over_length")
        if miscounts:
            warnings.add("unmatched_miscount")
    row.update(venue_id=venue, players=sorted(roster_ids), unresolved=sorted(missing),
               metrics=dict(metrics), event_counts=event_counts, warnings=sorted(warnings),
               status="valid_with_warnings" if warnings else "valid")


def inspect_match(raw: bytes, match_id: str, masters: dict[str, set[str]]) -> dict:
    """Preserve evidence for non-eligible members. Never emit names from parse errors."""
    row = dict(match_id=match_id, revision=None, schema=None)
    if len(raw) > MAX_JSON or not MATCH_ID.fullmatch(match_id):
        return dict(row, status="quarantined", reason="Member size or identity requires review")
    try:
        doc = _object(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                                 parse_constant=invalid_constant))
        meta = _object(doc["meta"])
        row["schema"] = text(meta["data_version"])
        if meta.get("revision") is not None:
            row["revision"] = number(meta["revision"], 1)
        if row["schema"] not in {"1.2.0", "1.3.0"}:
            return dict(row, status="unsupported", reason="Unknown schema")
        require(date.fromisoformat(text(meta["created"])).isoformat() == meta["created"],
                "Invalid creation date")
        info = _object(doc["info"])
        kind = text(info["match_type"])
        event = _object(info.get("event", {})).get("name")
        if event is not None:
            text(event)
        teams = sorted(text(team) for team in sequence(info["teams"]))
        require(len(teams) == len(set(teams)) == 2, "Invalid teams")
        _optional_info(info, teams)
        dates = [date.fromisoformat(text(day)).isoformat() for day in sequence(info["dates"])]
        require(dates == info["dates"] == sorted(set(dates)), "Invalid dates")
        season = info["season"]
        if type(season) is not int:
            text(season)
        balls = number(info["balls_per_over"], 1)
        scheduled = number(info["overs"], 1) if "overs" in info else None
        row.update(match_type=kind, team_type=text(info["team_type"]), event=event,
                   season=season, dates=dates, teams=teams, gender=text(info["gender"]),
                   balls_per_over=balls, scheduled_overs=scheduled)
        if kind not in FORMATS or row["team_type"] not in ("club", "international") or (
                row["gender"] not in ("male", "female")):
            return dict(row, status="unsupported", reason="Unreviewed match category")
        row["format"] = FORMATS[kind]
        if event in {"The Hundred", "The Hundred Men's Competition", "The Hundred Women's Competition"}:
            row["format"] = "the_hundred"
        _inspect_play(doc, row, masters)
        if row["revision"] is None:
            row.update(status="quarantined", reason="Missing revision")
    except (AcquisitionError, ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        row.update(status="structurally_invalid",
                   reason=str(exc) if isinstance(exc, AcquisitionError) else "Invalid JSON structure")
    return row


def select(versions: dict[str, dict]) -> dict:
    """One provider match, keyed by distinct content digests. Order is irrelevant."""
    revisions = [item["revision"] for item in versions.values()]
    if len(versions) > 1 and (None in revisions or len(set(revisions)) != len(revisions)):
        return dict(status="conflicting_revision", canonical=None)
    digest = max(versions, key=lambda key: versions[key]["revision"] or 0)
    status = versions[digest]["status"]
    return dict(status=status, canonical=digest if status in READABLE else None)
