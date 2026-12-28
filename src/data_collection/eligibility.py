"""Record-scoped restrictions and Register readiness. No corrected statistics."""

from collections import Counter, defaultdict
from pathlib import Path

from .formats import delivery_ids
from .identities import Identities
from .inventory import require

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
