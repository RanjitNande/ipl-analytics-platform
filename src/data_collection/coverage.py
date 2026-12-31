"""Resolve identities and record coverage and analytical restrictions."""

import csv
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from bronze.schema import delivery_ids
from common.security import require
from common.storage import CHUNK, GIB, _publish, available_memory, preflight, report_path
from data_collection.catalogue import REGISTERS


class Register:
    """Read the verified, bounded CSV pair. Labels are evidence, never join keys."""

    def __init__(self, bronze: Path, master: str, aliases: str) -> None:
        self.primary = {}
        self.labels = defaultdict(set)
        self.observed = defaultdict(set)
        self.by_id = defaultdict(set)
        self.unlisted = defaultdict(set)
        self.aliases = 0
        self.distinct_display = 0
        for table in (master, aliases):
            with (bronze / REGISTERS[table]).open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream, strict=True):
                    key, label = row["identifier"], row["name"]
                    if table == master:
                        self.primary[key] = label
                        self.labels[row["unique_name"]].add(key)
                        self.distinct_display += label != row["unique_name"]
                    else:
                        require(key in self.primary, "Unlinked alias")
                        self.aliases += 1
                    self.labels[label].add(key)

    def observe(self, key: str, label: str, mid: str) -> None:
        require(key in self.primary, "Unresolved Register ID")
        self.observed[label].add(key)
        self.by_id[key].add(label)
        if key not in self.labels.get(label, ()):
            self.unlisted[key, label].add(mid)

    def results(self) -> dict:
        review = [dict(id=key, label=name, matches=sorted(mids),
                       other_register_ids=sorted(self.labels.get(name, ())))
                  for (key, name), mids in sorted(self.unlisted.items())]
        return dict(masters=len(self.primary), alias_rows=self.aliases,
                    distinct_display_names=self.distinct_display,
                    shared_register_labels=sum(len(v) > 1 for v in self.labels.values()),
                    observed_ids=len(self.by_id), observed_labels=len(self.observed),
                    shared={k: sorted(v) for k, v in self.observed.items() if len(v) > 1},
                    multiple_labels=sum(len(v) > 1 for v in self.by_id.values()),
                    alternate_pairs=sum(k != self.primary[i] for k, ids in self.observed.items()
                                        for i in ids), unlisted_pairs=review)


class Identities:
    def __init__(self, bronze: Path) -> None:
        self.people = Register(bronze, "people", "names")
        self.venues = Register(bronze, "venues", "venue-names")
        self.teams = defaultdict(set)
        self.roles = defaultdict(set)
        self.conflicts = {}
        self.cities = defaultdict(set)
        self.roster_labels = defaultdict(set)

    def add(self, mid: str, info: dict, participants: set, officials: set,
            row: dict, warnings: set) -> dict:
        names = info["registry"]["people"]
        venue = info["venue"]
        vid = info["registry"]["venues"][venue]
        require(vid == row["venue_id"], "Venue reference changed")
        self.venues.observe(vid, venue, mid)
        if info.get("city"):
            self.cities[vid].add(info["city"])
        sides = defaultdict(list)
        roster = set()
        for team, labels in info["players"].items():
            for label in labels:
                roster.add(label)
                sides[names[label]].append(team)
                self.roster_labels[label].add(names[label])
        disputed = {k: teams for k, teams in sides.items() if len(teams) > 1}
        require(sorted(disputed) == row.get("ambiguous_roster_ids", [])
                and sorted(sides) == row["players"], "Roster decision changed")
        if disputed:
            self.conflicts[mid] = disputed
            warnings.add("roster_conflict")
        for key, teams in sides.items():
            if key not in disputed:
                self.teams[key].update(teams)
        local = {"venues": {vid}}
        for role, labels in (("roster", roster), ("participants", participants | roster),
                             ("officials", officials)):
            local[role] = {names[n] for n in labels}
            for label in labels:
                self.people.observe(names[label], label, mid)
        for role, ids in local.items():
            self.roles[role].update(ids)
        return local

    def results(self) -> dict:
        # Similar names flag candidates only. Neither city nor punctuation proves equivalence.
        bases = defaultdict(set)
        for label, ids in self.venues.labels.items():
            base = "".join(c for c in label.split(",")[0].casefold() if c.isalnum())
            bases[base].update(ids & self.roles["venues"])
        similar = {key: {vid: sorted(self.cities[vid]) for vid in sorted(ids)}
                   for key, ids in bases.items() if len(ids) > 1}
        return dict(people=self.people.results(), venues=self.venues.results(),
                    roles={k: len(v) for k, v in self.roles.items()},
                    roster_shared=sum(len(v) > 1 for v in self.roster_labels.values()),
                    clear_roster=len(self.teams),
                    multiple_team_labels=sum(len(v) > 1 for v in self.teams.values()),
                    disputed=self.conflicts, similar_venue_names=similar,
                    venue_labels={k: sorted(v) for k, v in self.venues.by_id.items() if len(v) > 1},
                    multiple_city_labels=sum(len(v) > 1 for v in self.cities.values()))


# Keys are also used in the private manifest. The dictionary defines the field-level rules.
POLICY = {
    "match": "Recorded L1 facts only. Respect source gaps, adjustments and Super Overs.",
    "batting": "Confirmed participant and run split. Review balls faced and dismissals independently.",
    "bowling": "Verified credits and chargeable runs. Require validated units for rates.",
    "fielding": "Named confirmed credits only. Never impute assists or direct hits.",
    "official_career": "No automatic release. Verify sanction, format, participant and historical rules.",
    "competition": "Use reviewed scope only for confirmed comparisons. Keep provisional counts labelled.",
    "machine_learning": "No automatic release. Require verified target, cutoff, features and chronological split.",
    "squad": "Require confirmed player role, eligibility date, availability and applicable constraints.",
}


def restrictions(quality: dict) -> dict:
    """Index exceptions by match, preserving exact original coordinates."""
    result = defaultdict(dict)
    for event in quality["review_events"]:
        mid = event["key"].split(":")[1]
        result[mid].setdefault("scoring", []).append(event)
    for key in quality["penalty_events"]:
        result[key.split(":")[1]].setdefault("penalty_review", []).append(key)
    for item in quality["over_issues"]:
        result[item["match"]].setdefault("overs", []).append(item)
    ids = quality["identities"]
    for mid, disputed in ids["disputed"].items():
        result[mid]["disputed_roster"] = disputed
    for kind in ("people", "venues"):
        for pair in ids[kind]["unlisted_pairs"]:
            for mid in pair["matches"]:
                result[mid].setdefault("unlisted_" + kind, []).append([pair["id"], pair["label"]])
    return result


def eligibility(fixture: dict, identity: str, holds: dict) -> dict:
    """Rules qualify individual measures. Match totals survive disputed credits."""
    official = fixture["status"] == "provider_numbered"
    return dict(match="recorded", official_career="review" if official else "excluded",
                competition=identity, warnings=fixture["warnings"], holds=holds)


class Readiness:
    """Count role sets once per match. Keep people and venue namespaces separate."""

    def __init__(self, bronze: Path) -> None:
        self.register = Identities(bronze)
        self.roles = defaultdict(Counter)
        self.venue_counts = Counter()
        self.totals = Counter()

    def observe(self, doc: dict, row: dict, holds: dict) -> str:
        info = doc["info"]
        mid = row["match_id"]
        revision = doc["meta"]["revision"]
        require(row["revision"] == revision, "Wrong source revision")
        roster = {p for team in info["players"].values() for p in team}
        participants = set(roster)
        substitutes = set(info.get("supersubs", {}).values())
        officials = {p for labels in info.get("officials", {}).values() for p in labels}
        replacements = set()
        keys = delivery_ids(row)
        shape = []
        for i, innings in enumerate(doc["innings"]):
            if innings.get("super_over"):
                holds.setdefault("separate_super_overs", []).append(i)
            if innings.get("miscounted_overs"):
                holds.setdefault("review_annotations", []).append(i)
            overs = innings.get("overs", []) if innings.get("forfeited") else innings["overs"]
            shape.append([len(o["deliveries"]) for o in overs])
            for j, over in enumerate(overs):
                require(over["over"] == j, "Unexpected over position")
                for k, ball in enumerate(over["deliveries"]):
                    require(next(keys, None) == f"cricsheet:{mid}:{revision}:{i}:{j}:{k}",
                            "Unexpected delivery identifier")
                    participants.update((ball["batter"], ball["bowler"], ball["non_striker"]))
                    for wi, wicket in enumerate(ball.get("wickets", ())):
                        participants.add(wicket["player_out"])
                        fielders = wicket.get("fielders", ())
                        if not fielders and wicket["kind"] == "run out":
                            holds.setdefault("run_out_no_fielders", []).append([i, j, k, wi])
                            self.totals["run_out_no_fielders"] += 1
                        for fi, fielder in enumerate(fielders):
                            if "name" not in fielder:
                                require(fielder.get("substitute") is True, "Unknown fielder")
                                holds.setdefault("unnamed_substitute", []).append([i, j, k, wi, fi])
                                self.totals["unnamed"] += 1
                            else:
                                participants.add(fielder["name"])
                                if fielder.get("substitute"):
                                    substitutes.add(fielder["name"])
                    if "review" in ball:
                        review = ball["review"]
                        if "umpire" in review:
                            officials.add(review["umpire"])
                        if "batter" in review:
                            participants.add(review["batter"])
                    for changes in ball.get("replacements", {}).values():
                        for change in changes:
                            replacements.add(change["in"])
                            if "out" in change:
                                replacements.add(change["out"])
        # One unique (match, revision) prefix and exactly one key for every array position.
        require(next(keys, None) is None and shape == row["event_counts"], "Delivery coordinates changed")
        deliveries = sum(map(sum, shape))
        require(deliveries == row["metrics"]["deliveries"], "Delivery total mismatch")
        self.totals.update(matches=1, innings=len(shape), overs=sum(map(len, shape)),
                           deliveries=deliveries, distinct_delivery_keys=deliveries)
        participants.update(substitutes | replacements)
        local = self.register.add(mid, info, participants, officials, row, set())
        names = info["registry"]["people"]
        for role, labels in (("substitute", substitutes), ("replacement_in_or_out", replacements)):
            local[role] = {names[label] for label in labels}
        for role, ids in local.items():
            if role != "venues":
                for key in ids:
                    self.roles[key][role] += 1
        vid, = local["venues"]
        self.venue_counts[vid] += 1
        return vid

    def results(self, quality: dict) -> dict:
        evidence = self.register.results()
        expected = quality["counts"]["global"]
        require(evidence == quality["identities"], "Register roles or label holds changed")
        for key in ("matches", "innings", "overs", "deliveries", "unnamed"):
            require(self.totals[key] == expected[key], "Source recount mismatch")
        require(self.totals["distinct_delivery_keys"] == quality["inventory"]["distinct_delivery_keys"]
                and self.totals["run_out_no_fielders"] == quality["counts"]["no_fielders"]["run out"],
                "Delivery or missing credit mismatch")
        people = {}
        for key, roles in self.roles.items():
            group = ("roster" if roles["roster"] else
                     "other_participant" if roles["participants"] else "official_only")
            people[key] = dict(group=group, match_counts=roles,
                               labels=sorted(self.register.people.by_id[key]),
                               clear_roster=key in self.register.teams)
        venues = {key: dict(matches=count, labels=sorted(self.register.venues.by_id[key]),
                            cities=sorted(self.register.cities[key]))
                  for key, count in self.venue_counts.items()}
        return dict(people=people, venues=venues, roles=evidence["roles"],
                    person_groups=Counter(p["group"] for p in people.values()),
                    shared_labels=evidence["people"]["shared"],
                    similar_venues=evidence["similar_venue_names"], totals=self.totals)


class Coverage:
    """Keep counts and entity sets, never a population of individual delivery keys."""

    def __init__(self) -> None:
        self.groups: dict[str, Counter] = defaultdict(Counter)
        self.ids: dict[str, set] = defaultdict(set)
        self.missing: dict[str, set] = defaultdict(set)
        self.labels: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))

    def add(self, row: dict, doc: dict) -> None:
        info = doc["info"]
        mid = row["match_id"]
        groups = self.groups
        totals = groups["events"]
        totals.update(row["metrics"])
        groups["warnings"].update(row["warnings"])
        groups["teams"].update(info["teams"])
        if row["team_type"] == "international":
            groups["international_teams"].update(info["teams"])
        path = Path(row["path"]).parts
        offset = 5 if path[3] == "versions" else 3
        category = path[offset]
        if category == "leagues":
            groups["league"][path[offset + 1]] += 1
        for omission in info.get("missing", []):
            if isinstance(omission, str):
                groups["declared_gaps"][omission] += 1
            elif isinstance(omission, dict):
                groups["declared_gaps"].update(omission.keys())
        for name, value in (
            ("year", row["dates"][0][:4]), ("season", row["season"]),
            ("format", "t20i" if row["team_type"] == "international" and row["format"] == "t20"
             else row["format"]), ("source_type", row["match_type"]),
            ("gender", row["gender"]), ("team_type", row["team_type"]),
            ("category", category), ("competition", row["event"] or "(unlisted)"),
            ("schema", row["schema"]), ("revision", row["revision"]),
            ("balls_per_over", row["balls_per_over"]),
        ):
            groups[name][str(value)] += 1
        if row["dates"][0][:4] != row["dates"][-1][:4]:
            totals["cross_year_matches"] += 1
        for field in ("city", "event", "officials", "player_of_match", "venue",
                      "registry", "overs", "match_type_number"):
            if field not in info:
                groups["missing_info"][field] += 1

        registry = info.get("registry", {})
        people = registry.get("people", {})
        players = {name for names in info["players"].values() for name in names}
        participants = players | set(info.get("supersubs", {}).values())
        officials = {name for names in info.get("officials", {}).values() for name in names}
        venue = info.get("venue")
        if row["venue_id"]:
            self.ids["venues"].add(row["venue_id"])
            self.labels["venues"][venue].add(row["venue_id"])
        else:
            self.missing["venues"].add((mid, venue))

        for inn in doc["innings"]:
            totals["miscounted_overs"] += len(inn.get("miscounted_overs", {}))
            if "target" in inn:
                method = info.get("outcome", {}).get("method")
                if method:
                    totals["targets_in_adjusted_matches"] += 1
                    groups["target_methods"][method] += 1
                if inn["target"].get("overs", 0) and info.get("overs"):
                    totals["targets_shorter_than_schedule"] += int(
                        inn["target"]["overs"] < info["overs"])
            for over in inn.get("overs", []):
                for ball in over["deliveries"]:
                    participants.update(ball[k] for k in ("batter", "non_striker", "bowler"))
                    totals["batter_runs"] += ball["runs"]["batter"]
                    totals["extras"] += ball["runs"]["extras"]
                    groups["extras_by_type"].update(ball.get("extras", {}))
                    for wicket in ball.get("wickets", []):
                        groups["dismissals"][wicket["kind"]] += 1
                        participants.add(wicket["player_out"])
                        for fielder in wicket.get("fielders", []):
                            if "name" in fielder:
                                participants.add(fielder["name"])
                            else:
                                totals["unnamed_fielders"] += 1
                            totals["fielder_entries"] += 1
                            totals["substitute_fielders"] += int(fielder.get("substitute", False))
                    for changes in ball.get("replacements", {}).values():
                        for change in changes:
                            participants.update(change[k] for k in ("in", "out") if k in change)
                    review = ball.get("review", {})
                    if "batter" in review:
                        participants.add(review["batter"])
                    if "umpire" in review:
                        officials.add(review["umpire"])

        disputed = set(row.get("ambiguous_roster_ids", []))
        self.ids["disputed"].update(disputed)
        totals["disputed_match_id_pairs"] += len(disputed)
        for role, names in (("roster", players), ("participants", participants),
                            ("officials", officials)):
            for name in names:
                if name in people:
                    self.ids[role].add(people[name])
                    if people[name] not in disputed:
                        self.ids[role + "_clear"].add(people[name])
                    self.labels["people"][name].add(people[name])
                else:
                    self.missing[role].add((mid, name))

    def results(self, masters: dict) -> dict:
        identities = {}
        for role in ("roster", "participants", "officials", "venues"):
            ids = self.ids[role]
            registered = masters["venues" if role == "venues" else "people"]
            identities[role] = dict(distinct=len(ids), resolved=len(ids & registered),
                                    unresolved=len(ids - registered),
                                    missing_id_references=len(self.missing[role]))
            if role != "venues":
                identities[role]["resolved_outside_conflicts"] = len(
                    self.ids[role + "_clear"] & registered)
        collisions = {k: sum(len(ids) > 1 for ids in names.values())
                      for k, names in self.labels.items()}
        return dict(groups=self.groups, identities=identities, shared_labels=collisions,
                    disputed_roster_ids=len(self.ids["disputed"]))


def publish(db: sqlite3.Connection, root: Path, masters: dict) -> Path:
    """Only called after a verified replay under the same exclusive acquisition lock."""
    summary = Coverage()
    query = """SELECT v.path,v.digest,v.details FROM matches m JOIN versions v
               ON m.match_id=v.match_id AND m.canonical=v.digest"""
    for path, digest, details in db.execute(query):
        require(available_memory() >= 2 * GIB + GIB // 2, "Report memory reserve")
        raw = (root / path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, "Report input changed")
        summary.add(json.loads(details), json.loads(raw))
    report = summary.results(masters)
    report["validation"] = dict(db.execute("SELECT status,count(*) FROM matches GROUP BY status"))
    report["archives"] = {aid: json.loads(s) for aid, s in db.execute("SELECT id,summary FROM archives")}
    report["memberships"], = db.execute("SELECT count(*) FROM members").fetchone()
    report["versions"], = db.execute("SELECT count(*) FROM versions").fetchone()
    report["unique"] = sum(report["validation"].values())
    report["canonical"], = db.execute("SELECT count(canonical) FROM matches").fetchone()
    report["repeat_memberships"] = report["memberships"] - report["versions"]
    report["extra_versions"] = report["versions"] - report["unique"]
    report["membership_frequency"] = dict(db.execute(
        "SELECT n,count(*) FROM (SELECT count(*) n FROM members GROUP BY match_id) GROUP BY n"))
    report["archive_counts"] = dict(db.execute(
        "SELECT source,count(*) FROM members JOIN archives ON archive=id GROUP BY source"))
    report["version_status"] = dict(db.execute("SELECT status,count(*) FROM versions GROUP BY status"))
    totals = summary.groups["events"]
    require(sum(summary.groups["year"].values()) == report["canonical"]
            and totals["batter_runs"] + totals["extras"] == totals["runs"]
            and sum(summary.groups["dismissals"].values()) == totals["wickets"],
            "Unbalanced global coverage")
    raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    preflight(root, len(raw) + CHUNK)
    digest = hashlib.sha256(raw).hexdigest()
    target = root / report_path("coverage", digest)
    _publish(target, raw, digest, root / "data", False)
    return target
