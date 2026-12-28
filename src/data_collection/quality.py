"""Recount original match arrays independently of the ingestion validator."""

from collections import Counter, defaultdict
from pathlib import Path

from .bronze import LEAGUES
from .formats import delivery_ids
from .identities import Identities
from .inventory import require

SEVERITY = {
    "recorded_miscount": "context", "text_miscount": "context",
    "adjusted_result": "context", "zero_legbyes": "context",
    "source_gaps": "partial", "incomplete_or_no_result": "partial",
    "unnamed_substitute": "partial", "roster_conflict": "restrict",
    "roster_role": "restrict", "over_length": "restrict", "unmatched_miscount": "restrict",
}
BOWLER_KINDS = {"bowled", "caught", "caught and bowled", "hit wicket", "lbw", "stumped"}
HUNDRED = {"The Hundred", "The Hundred Men's Competition", "The Hundred Women's Competition"}


def classify(info: dict) -> tuple[str, str]:
    """Use provider categories only. No independent official status is inferred."""
    kind, event = info["match_type"], info.get("event", {}).get("name")
    if info["team_type"] == "international":
        require(kind in {"Test", "MDM", "ODI", "ODM", "T20", "IT20"}, "Unknown format")
        return "international", kind
    require(info["team_type"] == "club" and kind in {"MDM", "ODM", "T20"}, "Unknown club type")
    if event in HUNDRED:
        require(kind == "T20" and info["balls_per_over"] == 5, "Review Hundred rules")
        return "leagues", "Hundred"
    return ("leagues" if event in LEAGUES else "domestic"), kind


def score(ball: dict, counts: Counter, warnings: set) -> bool:
    """Return the wide/no-ball proxy. Penalty reasons are unavailable."""
    runs = ball["runs"]
    bat, extra, total = runs["batter"], runs["extras"], runs["total"]
    parts = ball.get("extras", {})
    require(all(type(n) is int and n >= 0 for n in (bat, extra, total))
            and bat + extra == total, "Run mismatch")
    require(not ("wides" in parts and "noballs" in parts), "Incompatible extras")
    for kind, value in parts.items():
        require(kind in ("wides", "noballs", "byes", "legbyes", "penalty")
                and type(value) is int and (value > 0 or (kind == "legbyes" and value == 0)),
                "Invalid extra")
        counts[kind] += value
        counts[kind + "_events"] += 1
    require(sum(parts.values()) == extra, "Run mismatch")
    if parts.get("legbyes") == 0:
        warnings.add("zero_legbyes")
    counts["batter_runs"] += bat
    counts["extras"] += extra
    counts["runs"] += total
    if bat in (4, 6):
        counts["non_boundary" if runs.get("non_boundary") else "bat_" + str(bat)] += 1
    elif not bat and total in (4, 6):
        counts["extras_only_four_or_six"] += 1
    return "wides" not in parts and "noballs" not in parts


class Quality:
    def __init__(self, bronze: Path) -> None:
        self.identities = Identities(bronze)
        self.groups = defaultdict(Counter)
        self.breakdown = defaultdict(dict)
        self.warning_ids = defaultdict(list)
        self.over_issues = []
        self.penalties = []
        self.review_events = []
        self.pilot_ids = defaultdict(set)

    def _wickets(self, ball: dict, players: set, counts: Counter, warnings: set,
                 event: str) -> None:
        for wicket in ball.get("wickets", ()):
            kind = wicket["kind"]
            players.add(wicket["player_out"])
            counts["wickets"] += 1
            counts["bowler_kind" if kind in BOWLER_KINDS else "other_kind"] += 1
            self.groups["wicket_kind"][kind] += 1
            extras = ball.get("extras", {})
            invalid_wide = "wides" in extras and kind not in {"stumped", "hit wicket"}
            if kind in BOWLER_KINDS and ("noballs" in extras or invalid_wide):
                counts["held_dismissals"] += 1
                self.review_events.append(dict(key=event, kind=kind, hold="dismissal and fielding"))
            if not wicket.get("fielders"):
                self.groups["no_fielders"][kind] += 1
            for fielder in wicket.get("fielders", ()):
                counts["fielders"] += 1
                if fielder.get("substitute"):
                    counts["substitutes"] += 1
                if "name" in fielder:
                    players.add(fielder["name"])
                    counts["named"] += 1
                else:
                    require(fielder.get("substitute") is True, "Unknown fielding entry")
                    counts["unnamed"] += 1
                    self.groups["unnamed_by_kind"][kind] += 1
                    warnings.add("unnamed_substitute")

    def _events(self, doc: dict, row: dict, players: set, officials: set, warnings: set) -> Counter:
        info = doc["info"]
        roster = {n for side in info["players"].values() for n in side}
        mid, rev = row["match_id"], doc["meta"]["revision"]
        keys = delivery_ids(row)
        counts = Counter(matches=1, innings=len(doc["innings"]))
        shape = []
        for i, innings in enumerate(doc["innings"]):
            side = set(info["players"][innings["team"]])
            for flag in ("super_over", "declared", "forfeited"):
                counts[flag] += int(innings.get(flag, False))
            counts["innings_penalties"] += sum(innings.get("penalty_runs", {}).values())
            counts["powerplays"] += len(innings.get("powerplays", ()))
            if "target" in innings:
                counts["targets"] += 1
                if info.get("outcome", {}).get("method"):
                    counts["adjusted_targets"] += 1
                if innings["target"].get("overs", 0) and info.get("overs"):
                    counts["shorter_targets"] += innings["target"]["overs"] < info["overs"]
            overs = innings.get("overs", [])
            counts["overs"] += len(overs)
            shape.append([len(o["deliveries"]) for o in overs])
            miscounts = dict(innings.get("miscounted_overs", {}))
            if miscounts:
                warnings.add("recorded_miscount")
                counts["miscounts"] += len(miscounts)
                if any(isinstance(v["balls"], str) for v in miscounts.values()):
                    warnings.add("text_miscount")
            for j, over in enumerate(overs):
                legal = 0
                require(over["over"] == j, "Review over sequence")
                for k, ball in enumerate(over["deliveries"]):
                    # Compare every key in order against a unique source coordinate.
                    expected = f"cricsheet:{mid}:{rev}:{i}:{j}:{k}"
                    require(next(keys, None) == expected, "Delivery key mismatch")
                    legal += score(ball, counts, warnings)
                    if "penalty" in ball.get("extras", {}):
                        self.penalties.append(expected)
                        self.groups["penalty_values"][str(ball["extras"]["penalty"])] += 1
                    if ball["runs"]["batter"] and ball.get("extras") and any(
                            ball["extras"].get(part) for part in ("wides", "byes", "legbyes")):
                        counts["held_batter_runs"] += ball["runs"]["batter"]
                        self.review_events.append(dict(key=expected, hold="batter and extras split"))
                    batter, partner, bowler = ball["batter"], ball["non_striker"], ball["bowler"]
                    players.update((batter, partner, bowler))
                    if (batter not in side or partner not in side
                            or bowler in side or bowler not in roster):
                        warnings.add("roster_role")
                    self._wickets(ball, players, counts, warnings, expected)
                    if "review" in ball:
                        counts["reviews"] += 1
                        review = ball["review"]
                        if "umpire" in review:
                            officials.add(review["umpire"])
                        if "batter" in review:
                            players.add(review["batter"])
                    for kind, changes in ball.get("replacements", {}).items():
                        counts["replacements"] += len(changes)
                        self.groups["replacement_type"][kind] += len(changes)
                        for change in changes:
                            players.add(change["in"])
                            if "out" in change:
                                players.add(change["out"])
                counts["deliveries"] += len(over["deliveries"])
                counts["legal"] += legal
                recorded = miscounts.pop(str(j), None)
                expected_balls = int(recorded["balls"]) if recorded else info["balls_per_over"]
                partial = not recorded and j == len(overs) - 1 and legal < expected_balls
                if legal != expected_balls and not partial:
                    warnings.add("over_length")
                    self.over_issues.append(dict(match=mid, innings=i, over=j, observed=legal,
                                                 expected=expected_balls))
            for number, record in miscounts.items():
                warnings.add("unmatched_miscount")
                self.over_issues.append(dict(match=mid, innings=i, over=int(number),
                                             overs=len(overs), annotation=record["balls"]))
        require(next(keys, None) is None and shape == row["event_counts"], "Delivery shape mismatch")
        return counts

    def _warnings(self, mid: str, reasons: set, dimensions: dict) -> None:
        self.groups["validation"]["warning" if reasons else "valid"] += 1
        if not reasons:
            return
        for reason in sorted(reasons):
            self.warning_ids[reason].append(mid)
        for dimension, value in dimensions.items():
            bucket = self.breakdown[dimension].setdefault(value, Counter())
            bucket["matches"] += 1
            bucket.update(reasons)
        for severity in {SEVERITY[k] for k in reasons}:
            bucket = self.breakdown["severity"].setdefault(severity, Counter())
            bucket["matches"] += 1
            bucket.update(k for k in reasons if SEVERITY[k] == severity)

    def add(self, doc: dict, row: dict, pilots: set) -> None:
        mid = row["match_id"]
        info = doc["info"]
        outcome = info.get("outcome", {})
        category, kind = classify(info)
        event = info.get("event", {}).get("name")
        formats = {"Test": "test", "MDM": "multi_day", "ODI": "odi", "ODM": "one_day",
                   "T20": "t20", "IT20": "t20i", "Hundred": "the_hundred"}
        require(row["format"] == formats[kind] and row["scheduled_overs"] == info.get("overs"),
                "Indexed format mismatch")
        require((row["match_type"], row["team_type"], row["event"], row["season"], row["teams"],
                 row["balls_per_over"], row["dates"], row["gender"]) ==
                (info["match_type"], info["team_type"], event, info["season"], sorted(info["teams"]),
                 info["balls_per_over"], info["dates"], info["gender"])
                and Path(row["path"]).parts[3] == category, "Classification mismatch")
        group = self.groups
        group["category"][category] += 1
        group["format"][category + "/" + kind] += 1
        group["balls_per_over"][str(info["balls_per_over"])] += 1
        group["revision"][str(doc["meta"]["revision"])] += 1
        if category == "international":
            number = " supplied" if "match_type_number" in info else " absent"
            group["match_type_number"][kind + number] += 1
        for field in ("city", "venue", "event", "officials", "player_of_match"):
            if field not in info:
                group["absent"][field] += 1
        warnings = set()
        if info.get("missing"):
            warnings.add("source_gaps")
            for gap in info["missing"]:
                group["declared_missing"].update([gap] if isinstance(gap, str) else gap.keys())
        if outcome.get("method"):
            warnings.add("adjusted_result")
            group["method"][outcome["method"]] += 1
        if not doc["innings"] or outcome.get("result") in ("no result", "abandoned"):
            warnings.add("incomplete_or_no_result")
        players = set(info.get("supersubs", {}).values())
        officials = {n for names in info.get("officials", {}).values() for n in names}
        counts = self._events(doc, row, players, officials, warnings)
        ids = self.identities.add(mid, info, players, officials, row, warnings)
        require(sorted(warnings) == row["warnings"] and
                row["status"] == ("valid_with_warnings" if warnings else "valid"),
                "Warning decision mismatch")
        for key in ("innings", "overs", "deliveries", "legal", "runs", "wickets", "reviews",
                    "replacements", "powerplays", "targets", "declared", "forfeited",
                    "innings_penalties", "super_over"):
            require(counts[key] == row["metrics"].get(key, 0), "Indexed metric mismatch")
        dimensions = dict(format=category + "/" + kind, season=str(info["season"]),
                          competition=event or "(unlisted)")
        self._warnings(mid, warnings, dimensions)
        group["global"].update(counts)
        for pilot in pilots:
            group[pilot].update(counts)
            for role, keys in ids.items():
                self.pilot_ids[pilot + "/" + role].update(keys)

    def results(self) -> dict:
        warned = {mid for matches in self.warning_ids.values() for mid in matches}
        reviewed = {item["key"].split(":")[1] for item in self.review_events}
        return dict(counts=self.groups, warnings=self.breakdown, warning_matches=self.warning_ids,
                    matches_with_warnings_or_scoring_holds=len(warned | reviewed),
                    occurrences=sum(map(len, self.warning_ids.values())), over_issues=self.over_issues,
                    review_events=self.review_events, penalty_events=self.penalties,
                    identities=self.identities.results(),
                    pilot_ids={k: len(v) for k, v in self.pilot_ids.items()},
                    restrictions=dict(legal="Wide/no-ball proxy only. Check penalty context.",
                                      credit="Withhold review_events from affected player metrics.",
                                      identity="Hold disputed pairs, unlisted labels and unnamed fielders.",
                                      rates="Review flagged overs, missing fields and format rules.",
                                      outcomes="Separate Super Overs, incomplete games and adjustments.",
                                      status="Provider classifications only. Ratification unknown."))
