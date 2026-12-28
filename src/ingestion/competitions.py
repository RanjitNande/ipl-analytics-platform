"""Offline competition evidence for the reviewed 3C.3 and 3C.5A snapshots."""

import hashlib
import json
import os
import sqlite3
import stat
from collections import Counter, defaultdict
from pathlib import Path

from . import manifest
from .audit import verify_index
from .bronze import _check_folder
from .formats import MATCH_ID, MAX_JSON
from .history import _publish
from .inventory import require
from .quality import classify
from .sources import ROOT
from .storage import GIB, available_memory, preflight, private_folder, worker_lock
from .year_index import inventory

QUALITY = "e67998cf1d6a6648850c4653ae1331ae5581ae9a68d6c0e8d910366575ff0c3a"
PILOT = "f1cfb6fee740c11d239b2135300954f38288100694030d676a52fe67f1c315e4"
LIMIT = 48 * 1024**2


def read_private(root: Path, relative: str, digest: str, limit: int) -> dict:
    require(not Path(relative).is_absolute() and ".." not in Path(relative).parts, "Unsafe input path")
    path = root / relative
    device = root.stat().st_dev
    for parent in reversed(Path(relative).parents):
        if parent != Path("."):
            _check_folder(root / parent, device)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_dev == device and info.st_nlink == 1
            and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o400
            and 0 < info.st_size <= limit, "Unsafe coverage input")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, "Changed coverage input")
    return json.loads(raw)


def delivery_count(innings: list[dict]) -> int:
    return sum(len(over["deliveries"]) for part in innings
               for over in (part.get("overs", []) if part.get("forfeited") else part["overs"]))


def fixture(info: dict, deliveries: int) -> dict:
    scope, kind = classify(info)
    event = info.get("event", {})
    result = info["outcome"].get("result")
    warm = "warm up" in " ".join(str(x) for x in event.values()).lower().replace("-", " ")
    status = "unknown"
    if warm:
        status = "warm_up"
    elif kind == "IT20":
        status = "non_official"
    elif scope == "international" and kind in ("Test", "ODI", "T20") and info.get("match_type_number"):
        status = "provider_numbered"
    return dict(event=event, season=info["season"], gender=info["gender"], scope=scope,
                format=kind, source_format=info["match_type"], teams=sorted(info["teams"]),
                dates=info["dates"], venue=info.get("venue"), status=status,
                number=info.get("match_type_number"), deliveries=deliveries,
                result=result or ("winner" if "winner" in info["outcome"] else "unknown"),
                missing=bool(info.get("missing")))


def fixtures(root: Path, db: sqlite3.Connection, quality: dict) -> tuple[dict, dict]:
    records = {r["acquisition_id"]: r for r in manifest.observations(
        private_folder(root, "manifests", create=False)) if r["status"] != "failed"}
    archives = {}
    for aid, source, summary in db.execute("SELECT id,source,summary FROM archives"):
        require(records[aid]["source_id"] == source and records[aid]["sha256"]
                == json.loads(summary)["sha256"] == quality["inventory"]["inputs"][source],
                "Unreviewed source archive")
        archives[aid] = source
    require(len(archives) == quality["inventory"]["archives"] == len(set(archives.values())),
            "Unexpected archive identifiers")
    count = verify_index(db, root, set(archives))
    require(count == quality["inventory"]["canonical"], "Unexpected match count")
    warnings = defaultdict(list)
    for label, ids in quality["warning_matches"].items():
        for mid in ids:
            warnings[mid].append(label)
    rows = {}
    query = ("SELECT v.match_id,v.path,v.digest,v.revision,v.details FROM versions v "
             "JOIN matches m USING(match_id) WHERE v.digest=m.canonical ORDER BY v.match_id")
    for mid, path, digest, revision, details in db.execute(query):
        if len(rows) % 250 == 0:
            require(available_memory() >= 2 * GIB + GIB // 2, "Memory reserve")
        require(MATCH_ID.fullmatch(mid) and Path(path).parts[:3] == ("data", "bronze", "matches")
                and ".." not in Path(path).parts and path.endswith("_" + mid + ".json"),
                "Unexpected fixture path")
        doc = read_private(root, path, digest, MAX_JSON)
        info = doc["info"]
        deliveries = delivery_count(doc["innings"])
        row = fixture(info, deliveries)
        stored = json.loads(details)
        require(mid not in rows and doc["meta"]["revision"] == revision
                and stored["metrics"]["deliveries"] == deliveries
                and stored["dates"] == row["dates"] and stored["event"] == row["event"].get("name")
                and stored["gender"] == row["gender"] and stored["season"] == row["season"]
                and stored["match_type"] == row["source_format"]
                and sorted(stored["teams"]) == row["teams"], "Inconsistent canonical fixture")
        rows[mid] = dict(row, digest=digest, revision=revision, archives=[], warnings=warnings[mid])
    for mid, digest, aid, name in db.execute("SELECT match_id,digest,archive,name FROM members ORDER BY archive"):
        require(name == mid + ".json" and rows[mid]["digest"] == digest, "Divergent membership")
        rows[mid]["archives"].append(aid)
    require(len(rows) == count and sum(r["deliveries"] for r in rows.values())
            == quality["counts"]["global"]["deliveries"], "Coverage totals changed")
    return rows, archives


# Exact display families only. Never substitute these for team or fixture identities.
FAMILIES = {
    "Men's ODI World Cup": ("ICC World Cup", "ICC Cricket World Cup", "World Cup"),
    "Women's ODI World Cup": ("ICC Women's World Cup",),
    "Men's T20 World Cup": ("ICC World Twenty20", "World T20", "ICC Men's T20 World Cup"),
    "Women's T20 World Cup": ("ICC Women's World Twenty20", "Women's World T20", "ICC Women's T20 World Cup"),
    "ICC Men's T20 World Cup Asia Qualifier Final": ("ICC Men's T20 World Cup Asia Qualifier Final",
                                                     "ICC Men’s T20 World Cup Asia Qualifier Final"),
    "Men's T20 World Cup Qualifier": ("ICC World Twenty20 Qualifier", "ICC Men's T20 World Cup Qualifier"),
    "Men's T20 World Cup Qualifier A": ("ICC Men's T20 World Cup Qualifier A", "ICC Men’s T20 World Cup Qualifier A"),
    "Women's T20 World Cup Qualifier": ("ICC Women's World Twenty20 Qualifier", "ICC Women's T20 Qualifier",
                                        "ICC Women's T20 World Cup Qualifier", "Women's T20 World Cup Qualifier"),
    "County Championship": ("County Championship", "LV= County Championship", "Specsavers County Championship"),
    "Sheffield Shield": ("Sheffield Shield", "Marsh Sheffield Shield"),
    "Men's Asia Cup": ("Asia Cup", "Men's T20 Asia Cup"),
    "Women's Asia Cup": ("Women's Asia Cup", "Women's Twenty20 Asia Cup",
                         "Asian Cricket Council Women's Twenty20 Asia Cup"),
    "Men's ODI World Cup Qualifier": ("ICC World Cup Qualifiers", "ICC Cricket World Cup Qualifier",
                                      "ICC Cricket World Cup Qualifier (ICC Trophy)"),
    "Women's ODI World Cup Qualifier": ("ICC Women's World Cup Qualifying Series",
                                        "ICC Women's World Cup Qualifier",
                                        "ICC Women's Cricket World Cup Qualifier"),
}
NAMES = {alias: name for name, aliases in FAMILIES.items() for alias in aliases}
PROGRAMME = {1975: 15, 1979: 15, 1983: 27, 1987: 27, 1992: 39, 1996: 37, 1999: 42}
YEARS = {
    "Men's ODI World Cup": [*PROGRAMME, 2003, 2007, 2011, 2015, 2019, 2023],
    "Women's ODI World Cup": [1973, 1978, 1982, 1988, 1993, 1997, 2000, 2005, 2009, 2013, 2017, 2022, 2025],
    "Men's T20 World Cup": [2007, 2009, 2010, 2012, 2014, 2016, 2021, 2022, 2024, 2026],
    "Women's T20 World Cup": [2009, 2010, 2012, 2014, 2016, 2018, 2020, 2023, 2024, 2026],
    "ICC Champions Trophy": [1998, 2000, 2002, 2004, 2006, 2009, 2013, 2017, 2025],
    "Men's U19 World Cup": [1988, *range(1998, 2027, 2)],
    "Women's U19 T20 World Cup": [2023, 2025],
    "Men's ODI World Cup Qualifier": [1979, 1982, 1986, 1990, 1994, 1997, 2001, 2005, 2009, 2014, 2018, 2023],
    "Women's ODI World Cup Qualifier": [2003, 2008, 2011, 2017, 2021, 2025],
    "Men's T20 World Cup Qualifier": [2008, 2010, 2012, 2013, 2015, 2019, 2022],
    "Men's T20 World Cup Qualifier A": [2022],
    "Women's T20 World Cup Qualifier": [2013, 2015, 2018, 2019, 2022, 2024, 2026],
    "ICC World Test Championship": [2021, 2023, 2025],
}
CYCLES = {
    "ICC Intercontinental Cup": ("2004", "2005", "2006-07", "2007-08", "2009-10", "2011-13", "2015-17"),
    "ICC World Cricket League Championship": ("2011-13", "2015-17"),
}


def edition_period(name: str, game: dict) -> str:
    year = game["dates"][0][:4]
    if name in CYCLES:
        # The two early seasons overlap in calendar 2007. Keep source season boundaries.
        if year in {"2006", "2007"}:
            return str(game["season"]).replace("/", "-")
        for first, last in ((2011, 2013), (2015, 2017)):
            if first <= int(year) <= last:
                return f"{first}-{last % 100}"
        raise ValueError("Review tournament cycle")
    return year if name in YEARS else str(game["season"])


# Series scopes with independently reviewed schedules. IDs are never inferred from a range.
SERIES = {
    ("The Ashes", "2002/03"): ({"England", "Australia"}, {"Test": 5}),
    ("The Ashes", "2006/07"): ({"England", "Australia"}, {"Test": 5}),
    ("The Ashes", "2017/18"): ({"England", "Australia"}, {"Test": 5}),
    ("The Ashes", "2005"): ({"England", "Australia"}, {"Test": 5}),
    ("The Ashes", "2023"): ({"England", "Australia"}, {"Test": 5}),
    ("Women's Ashes", "2023"): ({"England", "Australia"}, {"Test": 1, "T20": 3, "ODI": 3}),
    **{("Border-Gavaskar Trophy", season): ({"India", "Australia"}, {"Test": 4})
       for season in ("2003/04", "2004/05", "2007/08", "2016/17", "2018/19", "2020/21", "2022/23")},
    ("Border-Gavaskar Trophy", "2024/25"): ({"India", "Australia"}, {"Test": 5}),
}
# Only these tournament-specific Test slices of mixed tours are reviewed.
TOUR_IDS = {
    ("The Ashes", "2002/03"): {"64012", "64013"},
    ("The Ashes", "2006/07"): {"249222", "249223", "249224", "249225", "249226"},
    ("The Ashes", "2017/18"): {"1072305", "1072306", "1072307", "1072308", "1072309"},
    ("Border-Gavaskar Trophy", "2007/08"): {"291351", "291352", "291353", "291354"},
    ("The Ashes", "2005"): {"213856", "215010", "216994", "218383"},
    ("Border-Gavaskar Trophy", "2003/04"): {"64059", "64062"},
    ("Border-Gavaskar Trophy", "2004/05"): {"64100", "64102"},
    ("Border-Gavaskar Trophy", "2016/17"): {"1062573", "1062574", "1062575", "1062576"},
    ("Border-Gavaskar Trophy", "2018/19"): {"1144993", "1144994", "1144995", "1144996"},
    ("Border-Gavaskar Trophy", "2020/21"): {"1223869", "1223870", "1223871", "1223872"},
    ("Border-Gavaskar Trophy", "2022/23"): {"1348652", "1348653", "1348654", "1348655"},
    ("Border-Gavaskar Trophy", "2024/25"): {"1426555", "1426556", "1426557", "1426558", "1426559"},
}
TOURS = {mid: key for key, ids in TOUR_IDS.items() for mid in ids}


def family(mid: str, row: dict) -> str:
    name = row["event"].get("name")
    if mid in TOURS:
        trophy, season = TOURS[mid]
        require(str(row["season"]) == season and row["format"] == "Test"
                and row["gender"] == "male" and set(row["teams"]) == SERIES[trophy, season][0],
                "Review trophy alias")
        return trophy
    if row["season"] == "2019" and name == "Australia Women tour of England" and (
            row["gender"] == "female" and set(row["teams"]) == {"Australia", "England"}
            and "2019-07-02" <= row["dates"][0] <= "2019-07-31"):
        return "Women's Ashes"
    if not name:
        return "Unlisted " + mid
    return NAMES.get(name, name)


def identifier(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:24]


def summarize(rows: dict, ids: list[str]) -> dict:
    require(len(ids) == len(set(ids)), "Duplicate fixture")
    games = [rows[mid] for mid in ids]
    dates = [day for game in games for day in game["dates"]]
    return dict(matches=sorted(ids), acquired=len(ids), level_counts=dict(L1=len(ids), L2=0, L3=0, L4=0),
                teams=sorted({t for game in games for t in game["teams"]}),
                first=min(dates, default=None), last=max(dates, default=None),
                stages=Counter(g["event"].get("stage") or
                               ("group" if "group" in g["event"] else "unspecified") for g in games),
                status=Counter(g["status"] for g in games), formats=Counter(g["format"] for g in games),
                observed_play=sum(g["deliveries"] > 0 for g in games),
                no_result=sum(g["result"] == "no result" for g in games),
                missing_fields=sum(g["missing"] for g in games),
                scheduled=None, played=None, cancelled=None, abandoned=None,
                ambiguous=[], missing_slots=None, percentage=None, evidence=None)


def coverage(summary: dict, expected: int, source: str) -> None:
    count = summary["acquired"]
    require(type(expected) is int and 0 <= count <= expected and expected > 0 and source
            and summary["status"] == {"provider_numbered": count}, "Invalid denominator or scope")
    summary.update(scheduled=expected, percentage=round(100 * count / expected, 2), evidence=source)


def league_slots(games: list[dict], size: int) -> list[int]:
    numbers = []
    pairs = set()
    knockout = Counter()
    for game in games:
        event = game["event"]
        if event.get("stage"):
            knockout[event["stage"]] += 1
            continue
        slot = event.get("match_number")
        pair = tuple(sorted(game["teams"]))
        require(type(slot) is int and 1 <= slot <= size and slot not in numbers
                and len(set(pair)) == 2 and pair not in pairs, "Invalid or repeated league fixture")
        numbers.append(slot)
        pairs.add(pair)
    require(knockout == {"Semi Final": 2, "Final": 1}, "Unverified knockout scope")
    return sorted(set(range(1, size + 1)) - set(numbers))


# Jurisdiction of the competition, never an assertion about a particular host ground.
REGIONS = {
    "International franchise": "FairBreak Invitational Tournament",
    "Australia": "Big Bash League|Women's Big Bash League|Sheffield Shield|The Marsh Cup|One-Day Cup (Australia)",
    "New Zealand": "Plunket Shield|Super Smash|Women's Super Smash|New Zealand Cricket Women's Twenty20|HRV Cup|HRV Twenty20",
    "England and Wales": "One-Day Cup|County Championship|Bob Willis Trophy|Charlotte Edwards Cup|ECB Women's One-Day Cup|NatWest T20 Blast|Royal London One-Day Cup|Rachael Heyhoe Flint Trophy|Vitality Blast|Vitality Blast Men|Vitality Blast Women|The Hundred Men's Competition|The Hundred Women's Competition|Women's Cricket Super League",
    "India": "Indian Premier League|Women's Premier League|Syed Mushtaq Ali Trophy|Women's T20 Challenge|Women's T20 Challenge Match",
    "Caribbean": "Caribbean Premier League|Women's Caribbean Premier League|CG United Women's Super50|T20 Blaze|Women's T20 Blaze",
    "Pakistan": "Pakistan Super League",
    "Sri Lanka": "Lanka Premier League|Major Clubs Limited Over Tournament|Major Clubs T20 Tournament|Major League Tournament",
    "South Africa": "SA20|CSA Pro20|CSA T20 Challenge|MiWAY T20 Challenge|Mzansi Super League|Ram Slam T20 Challenge",
    "Bangladesh": "Bangladesh Premier League", "Nepal": "Nepal Premier League",
    "United States": "Major League Cricket", "United Arab Emirates": "International League T20",
    "Ireland": "Cricket Ireland Inter-Provincial Limited Over Cup|Cricket Ireland Inter-Provincial Twenty20 Trophy",
    "Europe": "European T20 Premier League", "Asia": "Men's Asia Cup|Women's Asia Cup",
}
REGION = {name: region for region, labels in REGIONS.items() for name in labels.split("|")}


def review_series(name: str, season: str, summary: dict, rows: dict) -> None:
    teams, formats = SERIES[name, season]
    require(set(summary["teams"]) == teams and set(summary["formats"]) == set(formats),
            "Review series scope")
    missing = []
    for kind, count in formats.items():
        subset = [rows[mid] for mid in summary["matches"] if rows[mid]["format"] == kind]
        require(all(game["deliveries"] > 0 and game["gender"] == (
            "female" if name == "Women's Ashes" else "male") for game in subset),
            "Series eligibility changed")
        if count > 1:
            slots = {game["event"].get("match_number") for game in subset}
            expected = set(range(1, count + 1))
            require(len(slots) == len(subset) and slots <= expected, "Review series numbers")
            missing.extend(sorted(expected - slots))
    if (name, season) in TOUR_IDS:
        require(set(summary["matches"]) == TOUR_IDS[name, season], "Review linked Tests")
    else:
        require(not missing, "Review series numbers")
    coverage(summary, sum(formats.values()), name + " " + season)
    summary.update(identity="reviewed_series", played=sum(formats.values()), missing_slots=missing)
    if missing:
        # Historical accounts give a played series length, not the original fixture list.
        summary.update(scheduled=None, denominator_basis="played")
    else:
        summary["denominator_basis"] = "series_length"


def benchmark(name: str, year: str, summary: dict, rows: dict) -> None:
    if name == "Men's ODI World Cup" and int(year) in PROGRAMME:
        summary.update(scheduled=PROGRAMME[int(year)], evidence="ICC programme " + year)
    if (name, year) in {("Women's U19 T20 World Cup", "2025"), ("Men's U19 World Cup", "2026")}:
        summary.update(scheduled=41, evidence="ICC youth schedule " + year)
    sizes = {("Women's ODI World Cup", "2022"): 28, ("Men's ODI World Cup", "2023"): 45}
    size = sizes.get((name, year))
    if size:
        games = [rows[mid] for mid in summary["matches"]]
        require(all(g["format"] == "ODI" and g["scope"] == "international"
                    and g["gender"] == ("female" if size == 28 else "male") for g in games),
                "Invalid World Cup scope")
        require(len({g["number"] for g in games}) == len(games), "Repeated ODI number")
        holes = league_slots(games, size)
        coverage(summary, size + 3, "ICC schedule " + year)
        summary.update(identity="reviewed_edition", missing_slots=holes, denominator_basis="scheduled",
                       league_slots=size, knockout_count=3)
        if not holes and summary["observed_play"] == size + 3:
            summary["played"] = size + 3


def build(rows: dict, pilot: dict) -> dict:
    """Keep the legacy label partition separate from the reviewed edition view."""
    labels = defaultdict(list)
    editions = defaultdict(list)
    competitions = {}
    for mid, game in rows.items():
        event = game["event"].get("name")
        gender, scope = game["gender"], game["scope"]
        team_type = "international" if scope == "international" else "club"
        season = str(game["season"])
        key = " / ".join((season, gender, team_type, game["source_format"]))
        labels[event or "(unlisted)", key].append(mid)
        name = family(mid, game)
        period = edition_period(name, game)
        editions[name, gender, period].append(mid)
    groups = {}
    previous = pilot["cricsheet"]
    observed, bilateral = defaultdict(dict), defaultdict(dict)
    for (label, key), ids in labels.items():
        summary = summarize(rows, ids)
        observed[label][key] = len(ids)
        game = rows[ids[0]]
        two = (label != "(unlisted)" and game["scope"] == "international"
               and len(summary["teams"]) == 2)
        if two:
            bilateral[label][key] = summary["teams"]
        groups[identifier(label, key)] = dict(label=label, partition=key, two_sides=two,
                                               identity="unassigned" if label == "(unlisted)"
                                               else "provider_group", **summary)
    require(observed == previous["by_event_season"] and bilateral == previous["two_side_labels"]
            and len(groups) == len(labels), "Legacy group mismatch")

    for name, years in (YEARS | CYCLES).items():
        gender = "female" if name.startswith("Women's") else "male"
        for year in years:
            editions.setdefault((name, gender, str(year)), [])
    output = {}
    sections = defaultdict(list)
    for (name, gender, period), ids in sorted(editions.items()):
        cid = identifier(name, gender)
        eid = identifier(name, gender, period)
        require(eid not in output, "Repeated edition key")
        summary = summarize(rows, ids)
        scope = {rows[mid]["scope"] for mid in ids} or {"international"}
        require(len(scope) == 1, "Mixed event scope")
        section = next(iter(scope))
        region = REGION.get(name)
        if section == "international":
            region = region or (" / ".join(summary["teams"]) if len(summary["teams"]) == 2
                                else "international")
        comp = competitions.setdefault(cid, dict(name=name, gender=gender, scope=section,
                                                 labels=set(), editions=[]))
        require(comp["name"] == name and comp["scope"] == section, "Competition collision")
        comp["editions"].append(eid)
        names = sorted({rows[mid]["event"]["name"] for mid in ids if rows[mid]["event"].get("name")})
        comp["labels"].update(names)
        summary.update(competition=cid, name=name, period=period, gender=gender, region=region,
                       seasons=sorted({str(rows[mid]["season"]) for mid in ids}), labels=names,
                       identity="provisional" if names else ("unassigned" if ids else "reference_scope"),
                       references=[])
        if (name, period) in SERIES:
            review_series(name, period, summary, rows)
        if name in YEARS or name in CYCLES:
            benchmark(name, period, summary, rows)
        if name == "Women's Ashes" and period == "2019":
            summary["scope_note"] = "One ODI lacks event ordinal. Keep the July tour association provisional."
        if name == "ICC World Test Championship":
            summary["scope_note"] = "Final label only. League matches retain their series."
        if name in YEARS or name in CYCLES:
            summary["period_basis"] = "cycle" if name in CYCLES else "start_year"
        else:
            summary["period_basis"] = "source_season"
        if not ids:
            summary["target_format"] = ("T20" if "T20" in name else "multi_day"
                                        if name == "ICC Intercontinental Cup" else "one_day")
        output[eid] = summary
        sections[section].append(eid)
        if name in YEARS or name.startswith("ICC "):
            sections["icc"].append(eid)
        if "Qualif" in name or "Region" in name:
            sections["qualification_leads"].append(eid)
        if section == "international" and len(summary["teams"]) == 2 and names:
            sections["two_side_scopes"].append(eid)
        if "Triangular" in name or "Quadrangular" in name or "Tri-Series" in name:
            sections["multi_team_series_leads"].append(eid)
        if name in YEARS and "World Cup" in name:
            sections["world_cups"].append(eid)
    for comp in competitions.values():
        comp["labels"] = sorted(comp["labels"])
    require(set(SERIES) <= {(e["name"], e["period"]) for e in output.values()
                            if e["identity"] == "reviewed_series"}, "Missing reviewed series")
    for key, item in pilot["entities"].items():
        if item["kind"] != "matches":
            continue
        name = item["gender"].title() + "'s ODI World Cup"
        gender = "female" if item["gender"] == "women" else "male"
        summary = output[identifier(name, gender, item["edition"])]
        if item["level"] == "L4":
            require(not summary["matches"] and not item["identity_hold"]
                    and item["outcome"] == "verified_additional", "Review reference overlap")
            summary["references"].append(key)
            summary["level_counts"]["L4"] += 1
            summary["acquired"] += 1
        else:
            summary["ambiguous"].append(key)
    for e in output.values():
        if not e["matches"] and e["references"]:
            e["identity"] = "reference_only"
    require(Counter(mid for e in output.values() for mid in e["matches"]) == Counter(rows.keys()),
            "Edition membership mismatch")
    backlog = {key: "review identity" if e["ambiguous"] or e["identity"] == "unassigned"
               else "check fixture slots" if e["missing_slots"]
               else "obtain schedule" if e["scheduled"] is None else "reconcile programme"
               for key, e in output.items() if e["percentage"] != 100}
    pair_dates = defaultdict(list)
    for mid, game in rows.items():
        pair_dates[game["dates"][0], tuple(game["teams"]), game["gender"], game["format"]].append(mid)
    collisions = sorted(sorted(ids) for ids in pair_dates.values() if len(ids) > 1)
    absent = ["Ranji Trophy", "Duleep Trophy", "Vijay Hazare Trophy", "Abu Dhabi T10"]
    missing_names = [name for name in absent if name not in observed]
    return dict(same_day_review=collisions, unlocated_labels=missing_names,
                competitions=competitions, editions=output, groups=groups, sections=sections,
                fixtures=rows, backlog=backlog, references=pilot["entities"])


def run(root: Path = ROOT, verify: bool = False) -> Path:
    with worker_lock(root):
        preflight(root, LIMIT)
        quality = read_private(root, f"data/reports/{QUALITY}/quality.json", QUALITY, LIMIT)
        pilot = read_private(root, f"data/reports/wikidata/{PILOT}/coverage.json", PILOT, LIMIT)
        with inventory(root / "data/bronze", True) as db:
            rows, archives = fixtures(root, db, quality)
        report = build(rows, pilot)
        report.update(archives=archives, quality=QUALITY, pilot=PILOT,
                      attribution="Cricsheet https://cricsheet.org/ ODC-By 1.0 https://opendatacommons.org/licenses/by/1-0/; Wikidata contributors CC0; ICC schedule references in docs/phase3c5d_acceptance.md",
                      restrictions=quality["restrictions"])
        raw = (json.dumps(report, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode()
        require(len(raw) <= LIMIT, "Review competition report allocation")
        preflight(root, len(raw) + 65536)
        digest = hashlib.sha256(raw).hexdigest()
        target = root / "data/reports" / digest / "competitions.json"
        _publish(target, raw, digest, root / "data", verify)
        return target
