"""Audit Register links by identifier, keeping uncertain labels separate."""

import csv
from collections import defaultdict
from pathlib import Path

from .bronze import REGISTERS
from .inventory import require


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
