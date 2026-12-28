"""Small local coverage summaries from verified canonical match versions."""

import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from .history import _publish
from .inventory import require
from .paths import report_path
from .storage import CHUNK, GIB, available_memory, preflight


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
