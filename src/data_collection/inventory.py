"""Read-only checks for the WPL 1.3.0 pilot. Never rewrite provider records."""

import csv
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from .sources import AcquisitionError

ALIASES = ("identifier", "name")
MASTER = (*ALIASES, "unique_name")
HEADERS = {
    "people": (*MASTER, *(
        "key_bcci key_bcci_2 key_bigbash key_cricbuzz key_cricheroes key_crichq "
        "key_cricinfo key_cricinfo_2 key_cricinfo_3 key_cricingif key_cricketarchive "
        "key_cricketarchive_2 key_cricketworld key_nvplay key_nvplay_2 key_opta "
        "key_opta_2 key_pulse key_pulse_2"
    ).split()),
    "names": ALIASES,
    "venues": (*MASTER, "key_cricinfo", "key_cricinfo_2"),
    "venue-names": ALIASES,
}


def require(condition: object, reason: str) -> None:
    if not condition:
        raise AcquisitionError(reason)


def identifier(value: object) -> str:
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{8}", value), "Invalid ID")
    return str(value)


def registers(paths: dict[str, Path]) -> tuple[dict[str, set[str]], dict]:
    masters: dict[str, set[str]] = {}
    summary = {}
    for name, baseline in HEADERS.items():
        seen = set()
        identities = {}
        counts: Counter[str] = Counter()
        alias = baseline == ALIASES
        parent = "people" if name == "names" else "venues"
        try:
            with paths[name].open(encoding="utf-8-sig", newline="") as stream:
                rows = csv.reader(stream, strict=True)
                header = next(rows, [])
                required = ALIASES if alias else MASTER
                require(len(header) == len(set(header)) and set(required) <= set(header)
                        and all(col.strip() and col.isprintable() for col in header),
                        "Unexpected Register header")
                positions = [header.index(key) for key in required]
                for row in rows:
                    require(len(row) == len(header) and not any("\0" in s for s in row),
                            "Malformed Register row")
                    fields = [row[i] for i in positions]
                    ident = identifier(fields[0])
                    require(all(value.strip() for value in fields[1:]), "Missing name")
                    key = (ident, fields[1] if alias else "")
                    require(key not in seen, "Duplicate master ID or alias pair")
                    if alias:
                        require(ident in masters[parent], "Unresolved alias reference")
                    else:
                        require(identities.setdefault(fields[2], ident) == ident,
                                "Conflicting Register identity")
                    seen.add(key)
                    counts[ident] += 1
        except (UnicodeError, csv.Error):
            raise AcquisitionError("Invalid Register encoding or CSV syntax") from None
        require(seen, "Empty Register")
        if not alias:
            masters[name] = set(counts)
        summary[name] = dict(columns=list(header), rows=len(seen), identifiers=len(counts),
                             multiple_aliases=sum(n > 1 for n in counts.values()))
    return masters, summary


def text(value: object) -> str:
    require(isinstance(value, str) and value.strip(), "Expected nonempty text")
    return str(value)


def number(value: object, minimum: int = 0) -> int:
    require(type(value) is int and value >= minimum, "Invalid count")
    return int(value)


def sequence(value: Any) -> list:
    require(isinstance(value, list) and value, "Expected nonempty list")
    return value


def unique_fields(pairs: list[tuple[str, Any]]) -> dict:
    result = dict(pairs)
    require(len(pairs) == len(result), "Duplicate JSON key")
    return result


def invalid_constant(_: str) -> None:
    raise AcquisitionError("Invalid JSON number")


# Field presence is counted at the containing object's grain, including optional keys.
FIELDS = {
    "root": "meta info innings",
    "meta": "data_version created revision",
    "info": ("balls_per_over city dates event gender match_type officials outcome overs "
             "player_of_match players registry season team_type teams toss venue missing"),
    "event": "name match_number stage group",
    "registry": "people venues",
    "officials": "match_referees reserve_umpires tv_umpires umpires",
    "outcome": "winner by result eliminator method bowl_out",
    "by": "runs wickets innings",
    "toss": "decision winner uncontested",
    "innings": "team overs powerplays target super_over penalty_runs miscounted_overs",
    "target": "overs runs",
    "penalty_runs": "pre post",
    "powerplay": "from to type",
    "over": "over deliveries",
    "delivery": "actual_delivery batter bowler non_striker runs extras wickets review replacements",
    "runs": "batter extras total non_boundary",
    "extras": "byes legbyes noballs penalty wides",
    "wicket": "kind player_out fielders",
    "fielder": "name substitute",
    "review": "by umpire batter decision umpires_call type",
    "replacements": "match role",
    "replacement": "in out team reason role",
}
DISMISSALS = {"bowled", "caught", "caught and bowled", "lbw", "stumped", "run out",
              "hit wicket", "retired hurt", "retired out", "obstructing the field",
              "timed out", "handled the ball", "hit the ball twice"}


class Match:
    """Accumulate one member privately so rejected matches contribute no totals."""

    def __init__(self, match_id: str) -> None:
        self.match_id = match_id
        self.metrics = Counter()
        self.fields = Counter()
        self.unknown = Counter()
        self.players: set[str] = set()
        self.participants: set[str] = set()

    def obj(self, kind: str, item: Any) -> dict:
        require(isinstance(item, dict), "Expected JSON object")
        for key in item:
            self.fields[f"{kind}.{key}"] += 1
            if key not in FIELDS[kind].split():
                self.unknown[f"{kind}.{key}"] += 1
        return item

    def person(self, name: str) -> str:
        ident = identifier(self.people.get(text(name)))
        self.participants.add(ident)
        return ident

    def delivery(self, item: dict, label: str, group: str) -> bool:
        d = self.obj("delivery", item)
        require(text(d["actual_delivery"]) == label, "Inconsistent legal-ball label")
        batter, bowler, partner = (self.person(d[key]) for key in
                                   ("batter", "bowler", "non_striker"))
        require(batter != partner and {batter, partner} <= self.batting
                and bowler in self.players - self.batting, "Invalid delivery participants")
        runs = self.obj("runs", d["runs"])
        extras = self.obj("extras", d.get("extras", {}))
        require(not (extras.keys() - set(FIELDS["extras"].split())), "Unknown extra type")
        require(not ("wides" in extras and "noballs" in extras), "Conflicting extras")
        require(sum(number(n, 1) for n in extras.values()) == number(runs["extras"])
                and number(runs["batter"]) + runs["extras"] == number(runs["total"]),
                "Unbalanced runs")
        legal = "wides" not in extras and "noballs" not in extras
        self.metrics.update(deliveries=1, legal=int(legal), runs=runs["total"],
                            batter_runs=runs["batter"], extra_runs=runs["extras"])
        self.metrics.update({f"{group}.deliveries": 1, f"{group}.legal": int(legal),
                             f"{group}.runs": runs["total"]})
        for key, value in extras.items():
            self.metrics[f"extras.{key}"] += value
        for wicket in sequence(d["wickets"]) if "wickets" in d else []:
            w = self.obj("wicket", wicket)
            kind = text(w["kind"])
            require(kind in DISMISSALS, "Unsupported dismissal type")
            require(self.person(w["player_out"]) in self.batting, "Invalid dismissed player")
            self.metrics[f"dismissal.{kind}"] += 1
            self.metrics["wicket_events"] += 1
            self.metrics[f"{group}.wicket_events"] += 1
            if "fielders" in w:
                for f in sequence(w["fielders"]):
                    self.person(self.obj("fielder", f)["name"])
                    require(type(f.get("substitute", False)) is bool, "Invalid substitute")
        if "review" in d:
            review = self.obj("review", d["review"])
            require(review["by"] in self.teams, "Unknown reviewing team")
            self.person(review["batter"])
            text(review["umpire"])
            require(type(review.get("umpires_call", False)) is bool, "Invalid review flag")
            self.metrics["review." + text(review["decision"])] += 1
        if "replacements" in d:
            changes = self.obj("replacements", d["replacements"])
            for key in ("match", "role"):
                if key in changes:
                    for change in sequence(changes[key]):
                        self.person(self.obj("replacement", change)["in"])
                        if key == "match" or "out" in change:
                            self.person(change["out"])
                        if key == "match":
                            require(change["team"] in self.teams, "Invalid replacement team")
                        text(change["reason"])
        return legal

    def innings(self, item: dict, index: int) -> int:
        inn = self.obj("innings", item)
        require(inn["team"] in self.teams, "Invalid batting team")
        self.batting = self.rosters[inn["team"]]
        require(type(inn.get("super_over", False)) is bool, "Invalid super over")
        group = "super" if inn.get("super_over") else "regular"
        self.metrics["innings"] += 1
        self.metrics[group + ".innings"] += 1
        if "powerplays" in inn:
            for entry in sequence(inn["powerplays"]):
                play = self.obj("powerplay", entry)
                text(play["type"])
                require(all(type(play[k]) in (float, int) for k in ("from", "to"))
                        and 0 <= play["from"] <= play["to"] <= 20, "Invalid powerplay")
        penalties = 0
        if "penalty_runs" in inn:
            adjustments = self.obj("penalty_runs", inn["penalty_runs"])
            penalties = sum(number(adjustments.get(k, 0)) for k in ("pre", "post"))
            self.metrics["innings_penalty"] += penalties
        start = self.metrics["runs"]
        overs = sequence(inn["overs"])
        require(len(overs) <= (1 if group == "super" else 20), "Invalid WPL overs")
        require("miscounted_overs" not in inn, "Miscounted over needs rule review")
        for oi, item in enumerate(overs):
            over = self.obj("over", item)
            require(number(over["over"]) == oi, "Unexpected over order")
            self.metrics["overs"] += 1
            self.metrics[group + ".overs"] += 1
            ball = 1
            for di, d in enumerate(sequence(over["deliveries"])):
                # Source order identifies events even when actual_delivery repeats.
                self.position = (self.match_id, index, oi, di)
                require(ball <= 6, "Delivery after completed over requires review")
                ball += self.delivery(d, f"{oi}.{ball}", group)
            require(ball <= 7 and (oi == len(overs) - 1 or ball == 7),
                    "Over requires legal-ball review")
        # Keep delivery metrics separate from the score used to check a chase.
        return self.metrics["runs"] - start + penalties

    def inspect(self, raw: bytes) -> dict:
        doc = self.obj("root", json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                                          parse_constant=invalid_constant))
        meta = self.obj("meta", doc["meta"])
        require(meta["data_version"] == "1.3.0", "Unsupported schema")
        require(date.fromisoformat(text(meta["created"])).isoformat() == meta["created"],
                "Invalid creation date")
        number(meta["revision"], 1)
        info = self.obj("info", doc["info"])
        dates = [date.fromisoformat(text(day)).isoformat() for day in sequence(info["dates"])]
        require(dates == info["dates"] == sorted(set(dates)), "Invalid match dates")
        event = self.obj("event", info["event"])
        require(event["name"] == "Women's Premier League" and info["gender"] == "female"
                and info["match_type"] == "T20" and number(info["balls_per_over"]) == 6
                and number(info["overs"]) == 20,
                "Outside WPL scope")
        season = text(info["season"])
        require(re.fullmatch(r"[0-9]{4}(/[0-9]{2})?", season), "Invalid WPL season")
        self.teams = {text(team) for team in sequence(info["teams"])}
        require(len(self.teams) == len(info["teams"]) == 2, "Invalid teams")
        registry = self.obj("registry", info["registry"])
        self.people = registry["people"]
        require(isinstance(self.people, dict) and isinstance(registry["venues"], dict),
                "Invalid registry")
        venue = identifier(registry["venues"].get(text(info["venue"])))
        rosters = info["players"]
        require(isinstance(rosters, dict) and set(rosters) == self.teams, "Invalid rosters")
        self.rosters: dict[str, set[str]] = {}
        for team, roster in rosters.items():
            self.rosters[team] = set()
            for name in sequence(roster):
                pid = self.person(name)
                require(pid not in self.players, "Duplicate roster player")
                self.players.add(pid)
                self.rosters[team].add(pid)
        for key in ("officials", "toss", "outcome"):
            if key in info:
                self.obj(key, info[key])
        if "by" in info.get("outcome", {}):
            self.obj("by", info["outcome"]["by"])
        # Regulation and each successive Super Over have separate chase targets.
        scores: dict[bool, list[int]] = {False: [], True: []}
        for index, item in enumerate(sequence(doc["innings"])):
            score = self.innings(item, index)
            tiebreak = item.get("super_over", False)
            group = scores[tiebreak]
            if "target" in item:
                target = self.obj("target", item["target"])
                require(len(group) % 2 == 1, "Target without a preceding innings")
                limit = 1 if tiebreak else 20
                overs = target.get("overs", limit)
                require(type(overs) in (int, float) and 0 < overs <= limit, "Invalid target overs")
                if number(target["runs"], 1) != group[-1] + 1 or overs != limit:
                    self.metrics["changed_target_candidates"] += 1
            group.append(score)
        return dict(match_id=self.match_id, version=meta["data_version"],
                    revision=meta["revision"], created=meta["created"], dates=dates,
                    season=season, teams=sorted(self.teams), venue_id=venue,
                    metrics=dict(self.metrics))


def inventory(files: dict[str, Path], masters: dict[str, set[str]]) -> dict:
    """Reconcile the entire file population. Reject every copy of a repeated ID."""
    ids = Counter(p.stem for p in files.values())
    metrics, fields, unknown = Counter(), Counter(), Counter()
    seasons, versions, revisions = Counter(), Counter(), Counter()
    dates, members = [], []
    teams, players, participants, venues = set(), set(), set(), set()
    rejected = []
    for name, path in sorted(files.items()):
        match = Match(path.stem)
        try:
            require(re.fullmatch("[1-9][0-9]*", path.stem), "Invalid match ID")
            require(ids[path.stem] == 1, "Duplicate match ID")
            result = match.inspect(path.read_bytes())
        except (AcquisitionError, KeyError, ValueError, TypeError, RecursionError) as error:
            # Quarantine by immutable member reference. Never print raw parse errors.
            rejected.append(dict(member=name, position=getattr(match, "position", None),
                                 reason=str(error) if isinstance(error, AcquisitionError)
                                 else "Invalid structure: " + type(error).__name__))
            continue
        members.append(dict(member=name, **result))
        metrics.update(match.metrics)
        fields.update(match.fields)
        unknown.update(match.unknown)
        seasons[result["season"]] += 1
        versions[result["version"]] += 1
        revisions[str(result["revision"])] += 1
        dates.extend(result["dates"])
        teams.update(match.teams)
        players.update(match.players)
        participants.update(match.participants)
        venues.add(result["venue_id"])

    def mapping(local: set[str], table: str) -> dict:
        return dict(total=len(local), mapped=len(local & masters[table]),
                    unresolved=sorted(local - masters[table]))

    return dict(json_files=len(files), valid=len(members), rejected=rejected,
                duplicates=sorted(k for k, count in ids.items() if count > 1),
                seasons=seasons, versions=versions, revisions=revisions,
                first=min(dates, default=None), last=max(dates, default=None),
                team_labels=sorted(teams), players=mapping(players, "people"),
                participants=mapping(participants, "people"), venues=mapping(venues, "venues"),
                metrics=metrics, fields=fields, unknown=unknown, matches=members)
