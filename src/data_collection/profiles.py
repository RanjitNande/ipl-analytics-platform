"""Match players and venues to Register IDs and verified source records."""

import csv
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlencode

from bronze.validation import inventory
from common.security import AcquisitionError, MIB, encode, require, sha
from common.storage import preflight, worker_lock
from data_collection import photos
from data_collection.competitions import read_private
from data_collection.photos import files, review, words
from data_collection.portraits import REVIEW, SAMPLES, gallery, release
from data_collection.wikimedia import Client, MANIFESTS, REPORTS, read, save


HISTORY = "f3627ae7cba99bda93bb56eb69d65a9f2ae4741f04a97110f44a15f8866b7872"
PILOT = ("be150fc8", "4ec07775", "5d2eda89", "d7c6af50", "ba607b88", "d2c2b2d5",
         "6b19d823", "0942d272", "54690147", "3c34c9e1", "cdb82f1c", "8a75e999",
         "2e8994e7", "b410bd3d")
PROPERTIES = {"P2697": "key_cricinfo", "P2698": "key_cricketarchive"}


def roster(root: Path) -> tuple[dict, dict, dict]:
    history = read_private(root, f"data/reports/historical_manifest_{HISTORY[:16]}.json",
                           HISTORY, 32 * MIB)
    people = history["readiness"]["people"]
    receipt, = [v for v in history["originals"]["receipts"].values()
                if v["source_id"] == "cricsheet-people"]
    raw = read(root, Path(receipt["bronze"]), 4 * MIB)
    require(raw and sha(raw) == receipt["sha256"], "Register changed")
    rows = {}
    for row in csv.DictReader(raw.decode("utf-8-sig").splitlines(), strict=True):
        pid = row["identifier"]
        require(re.fullmatch("[a-f0-9]{8}", pid) and pid not in rows, "Invalid Register ID")
        rows[pid] = row
    players = {}
    for pid, roles in people.items():
        if roles["group"] == "official_only":
            continue
        row = rows[pid]
        players[pid] = dict(player_id=pid, register_name=row["name"], unique_name=row["unique_name"],
                            group=roles["group"], roles=roles["match_counts"],
                            external={k: v for k, v in row.items() if k.startswith("key_") and v},
                            holds=[], status="unlinked", photo_status="pending")
    for mid, game in history["matches"].items():
        holds = game["eligibility"]["holds"]
        for pid in holds.get("disputed_roster", {}):
            players[pid]["holds"].append([mid, "roster"])
        for pid, label in holds.get("unlisted_people", []):
            if pid in players:
                players[pid]["holds"].append([mid, "label", label])
    require(sum(p["group"] == "roster" for p in players.values()) == 14137,
            "Unexpected player population")
    categories(root, players, history["matches"])
    return players, rows, history["matches"]


def identifiers(row: dict, prop: str) -> set[str]:
    field = PROPERTIES[prop]
    return {value for key, value in row.items() if value and
            (key == field or key.startswith(field + "_")) and re.fullmatch("[0-9]+", value)}


def lookup(prop: str, keys: list[str]) -> str:
    require(prop in PROPERTIES and 0 < len(keys) <= 260 and
            all(re.fullmatch("[0-9]{1,12}", key) for key in keys), "Invalid player query")
    values = " ".join(f'"{key}"' for key in keys)
    query = f"""SELECT ?id ?p ?rev ?name ?ci ?ca ?year ?gender ?country ?role ?photo WHERE {{
 VALUES ?id {{ {values} }}
 ?p wdt:{prop} ?id; wdt:P31 wd:Q5; schema:version ?rev .
 OPTIONAL {{?p rdfs:label ?name FILTER(LANG(?name)="en")}}
 OPTIONAL {{?p wdt:P2697 ?ci}} OPTIONAL {{?p wdt:P2698 ?ca}}
 OPTIONAL {{?p wdt:P569 ?dob BIND(YEAR(?dob) AS ?year)}}
 OPTIONAL {{?p wdt:P21 ?gender}} OPTIONAL {{?p wdt:P27 ?nation .
 ?nation rdfs:label ?country FILTER(LANG(?country)="en")}}
 OPTIONAL {{?p wdt:P413 ?position . ?position rdfs:label ?role FILTER(LANG(?role)="en")}}
 OPTIONAL {{?p wdt:P18 ?photo}}
}}"""
    return "https://query.wikidata.org/sparql?" + urlencode(dict(format="json", query=query))


def collect_rows(target: dict, doc: dict, prop: str, keys: list[str], receipt: dict) -> None:
    for binding in doc["results"]["bindings"]:
        data = {k: v["value"] for k, v in binding.items()}
        match = re.fullmatch(r"https?://www.wikidata.org/entity/(Q[1-9][0-9]*)", data["p"])
        require(match and data["id"] in keys and data["rev"].isdecimal(), "Unexpected player binding")
        qid = match[1]
        values = target.setdefault(qid, defaultdict(set))
        values["evidence"].add(receipt["path"])
        values[prop].add(data["id"])
        for field, key in (("ci", "P2697"), ("ca", "P2698"), ("year", "year"), ("rev", "revision"),
                           ("name", "name"), ("country", "country"), ("role", "position_claim")):
            if field in data:
                values[key].add(data[field])
        if "gender" in data:
            values["gender"].add(data["gender"].rsplit("/", 1)[-1])
        if "photo" in data:
            file = re.fullmatch(r"https?://commons.wikimedia.org/wiki/Special:FilePath/(.+)", data["photo"])
            if file:
                title = unquote(file[1], errors="strict").replace("_", " ")
                if title.isprintable() and not re.search(r"[|/\\#]", title) and len(title) <= 255:
                    values["photo"].add(title)


def resolve(players: dict, rows: dict, items: dict) -> None:
    """Require a unique external key in both directions, including non-player owners."""
    owners = defaultdict(set)
    for pid, row in rows.items():
        for prop in PROPERTIES:
            for key in identifiers(row, prop):
                owners[prop, key].add(pid)
    choices = defaultdict(set)
    conflicts = set()
    for qid, item in items.items():
        linked = {pid for prop in PROPERTIES for key in item[prop] for pid in owners[prop, key]}
        for pid in linked:
            choices[pid].add(qid)
            if len(linked) != 1 or len(item["revision"]) != 1:
                conflicts.add(pid)
            for prop in PROPERTIES:
                local = identifiers(rows[pid], prop)
                if local and item[prop] and not item[prop] <= local:
                    conflicts.add(pid)
    for pid, player in players.items():
        candidates = choices[pid]
        if not candidates:
            continue
        if pid in conflicts or len(candidates) != 1:
            player.update(status="identity_review", candidates=sorted(candidates))
            continue
        qid, = candidates
        item = items[qid]
        matched = sorted(prop for prop in PROPERTIES if item[prop] & identifiers(rows[pid], prop))
        player.update(status="linked", wikidata=qid,
                      profile={k: sorted(v) for k, v in item.items() if v},
                      matched_by=matched)


def player_profiles(client: Client, pilot: bool) -> tuple[dict, list, dict]:
    players, rows, matches = roster(client.root)
    if pilot:
        players = {pid: players[pid] for pid in PILOT}
    items, sources = {}, []
    for prop in PROPERTIES:
        keys = sorted({k for pid in players for k in identifiers(rows[pid], prop)})
        for start in range(0, len(keys), 240):
            batch = keys[start:start + 240]
            doc, receipt = client.metadata(lookup(prop, batch), f"players_{prop.lower()}_{start//240+1:03}")
            collect_rows(items, doc, prop, batch, receipt)
            sources.append(receipt)
            if start % 2400 == 0:
                print(prop, min(start + 240, len(keys)), "of", len(keys), flush=True)
    resolve(players, rows, items)
    return players, sources, matches


def flag_conflicts(players: dict) -> None:
    """Withhold uncertain profiles before any attribution or photo request."""
    for player in players.values():
        if player["status"] != "linked":
            continue
        profile = player["profile"]
        name = words(player["register_name"]).split()
        labels = profile.get("name", [])
        # One shared first name or initial cannot clear a spelling conflict.
        if len(player["matched_by"]) == 1 and labels and not any(
                name and len(name[-1]) > 1 and name[-1] in words(label.split(" (")[0]).split()
                for label in labels):
            player.update(status="identity_review", candidates=[player.pop("wikidata")])
            del player["profile"], player["matched_by"]


def categories(root: Path, players: dict, matches: dict) -> None:
    """Observed cricket categories are separate from personal gender and citizenship."""
    groups = defaultdict(set)
    competitions, decades = defaultdict(set), defaultdict(set)
    found = set()
    with inventory(root / "data/bronze", True) as db:
        query = ("SELECT v.match_id,v.digest,v.details FROM versions v "
                 "JOIN matches m USING(match_id) WHERE v.digest=m.canonical")
        for mid, digest, raw in db.execute(query):
            require(mid in matches and digest == matches[mid]["sha256"], "Historical match changed")
            found.add(mid)
            row = json.loads(raw)
            decade = row["dates"][0][:3] + "0s"
            for pid in row["players"]:
                if pid in players and pid not in row.get("ambiguous_roster_ids", []):
                    groups[pid].add(row["gender"])
                    decades[pid].add(decade)
                    competitions[pid].add(matches[mid]["competition"] or "unknown")
    require(found == matches.keys(), "Incomplete match inventory")
    for pid, person in players.items():
        person.update(cricket_categories=sorted(groups[pid]), decades=sorted(decades[pid]),
                      competitions=sorted(competitions[pid]))


def coverage(players: dict, records: list) -> dict:
    def totals(items):
        count = len(items)
        linked = sum(p["status"] == "linked" for p in items)
        covered = sum(p["photo_status"] == "available" for p in items)
        return dict(total=count, linked=linked, unresolved=count - linked, photographed=covered,
                    missing=count - covered, percent=round(100 * covered / count, 3) if count else None)

    roster_rows = [p for p in players.values() if p["group"] == "roster"]
    stats = dict(roster=totals(roster_rows), all_participants=totals(players.values()),
                 substitutes_only=totals([p for p in players.values() if p["group"] != "roster"]),
                 outcomes=Counter(r["status"] for r in records),
                 restricted_files=len({r["page_id"] for r in records if r["status"] == "restricted"}),
                 bytes=sum(r["size_bytes"] + r["thumbnail_bytes"] for r in records if r["status"] == "available"))
    for name, field in (("citizenship", "country"), ("gender", "gender"),
                        ("category", "cricket_categories"), ("competition", "competitions"),
                        ("decade", "decades")):
        groups = defaultdict(list)
        for player in roster_rows:
            values = (player[field] if field in player else player.get("profile", {}).get(field))
            for value in values or ["unknown"]:
                if name == "gender":
                    value = {"Q6581097": "male", "Q6581072": "female"}.get(value, value)
                groups[value].append(player)
        stats[name] = {key: totals(rows) for key, rows in groups.items()}
    return stats


DISCOVERY = "04e966fd0059a20edec81d20230e92908d46c36e8804dc98ad2ef68cef18dadd"


def assign(people: dict, records: list, accepted: list, excluded: set) -> list:
    """A file passing discovery still needs a positive visual decision."""
    by_page = {(r["player_id"], r["page_id"]): r for r in accepted}
    covered = {r["player_id"] for r in accepted}
    require(len(accepted) == len(covered) == len({r["sha256"] for r in accepted}),
            "Conflicting primary portraits")
    for row in accepted:
        person = people[row["player_id"]]
        require(person["status"] == "linked" and person["wikidata"] == row["wikidata"]
                and row["status"] == "available" and row.get("visual_review") in (SAMPLES, REVIEW)
                and row["width_px"] >= 600 and row["height_px"] >= 800
                and row["license_url"] and row["attribution_text"], "Unverified portrait assignment")
        person.update(primary_image=row["sha256"], photo_status="available")
    result = list(accepted)
    for record in records:
        pid = record["player_id"]
        page_id = record.get("page_id")
        if (pid, page_id) in by_page or (pid in covered and record["status"] == "missing"):
            continue
        if page_id in excluded:
            record.update(status="excluded", reason="Prior removal or visual rejection")
        elif record["status"] == "permitted":
            record.update(status="review", reason="No approved professional jersey portrait")
        record.update(is_primary=False, attempts=0)
        result.append(record)
    for pid, person in people.items():
        if pid not in covered:
            person.pop("primary_image", None)
            person.update(photo_status="missing", placeholder="No verified player portrait")
    return result


def run(root: Path, *, build: bool = False, pilot: bool = False) -> dict:
    """Build or independently compare the private snapshot. All API access is offline."""
    with worker_lock(root):
        client = Client(root, False)
        people, sources, matches = player_profiles(client, pilot)
        pages, commons = files(client, people)
        flag_conflicts(people)
        records = review(people, pages)
        print("Cached responses", len(sources) + len(commons), "requests", client.requests)
        if pilot:
            print("Original discovery sample only", Counter(p["status"] for p in people.values()))
            return {}
        require(sha(encode(sources + commons)) == DISCOVERY, "Discovery evidence changed")
        accepted, excluded = release(root, people, matches, not build)
        records = assign(people, records, accepted, excluded)
        stats = coverage(people, records)
        stats.update(licences=Counter(r["license_name"] for r in accepted),
                     duplicates=len(accepted) - len({r["sha256"] for r in accepted}),
                     failed=sum(r["status"] == "failed" for r in records),
                     profile_status=Counter(p["status"] for p in people.values() if p["group"] == "roster"))
        snapshot = dict(history=HISTORY, sources=sources + commons, samples=SAMPLES, decisions=REVIEW,
                        attribution="Cricsheet https://cricsheet.org/ ODC-By 1.0 "
                        "https://opendatacommons.org/licenses/by/1-0/ · Wikidata contributors CC0 · "
                        "Wikimedia Commons per-file credits required")
        remaining = 64 * MIB
        preflight(root, remaining)
        for key, path, payload in (
            ("profiles", Path("data/bronze/profiles/players.json"), people),
            ("images", MANIFESTS / "images.json", records),
            ("coverage", REPORTS / "coverage.json", stats),
        ):
            raw = encode(dict(snapshot, **{key: payload}))
            remaining -= len(raw)
            require(remaining >= 0, "Player snapshot size limit")
            save(root, path, raw, not build)
            snapshot[key + "_file"] = dict(path=str(path), sha256=sha(raw))
            print(path, sha(raw))
        save(root, REPORTS / "players.html", gallery(people, accepted, stats), not build)
        print(stats["roster"], stats["licences"])
        return stats


def venue_register(root: Path) -> tuple[dict, dict]:
    history = read_private(root, f"data/reports/historical_manifest_{HISTORY[:16]}.json",
                           HISTORY, 32 * MIB)
    counts = Counter(m["venue_id"] for m in history["matches"].values())
    observed = history["readiness"]["venues"]
    require(counts == {vid: v["matches"] for vid, v in observed.items()} and len(counts) == 550,
            "Changed match venues")

    def rows(source: str) -> list:
        receipt, = [r for r in history["originals"]["receipts"].values() if r["source_id"] == source]
        raw = read(root, Path(receipt["bronze"]), MIB)
        require(raw and sha(raw) == receipt["sha256"], "Changed stadium register")
        return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True))

    grounds = rows("cricsheet-venues")
    venues = {r["identifier"]: r for r in grounds}
    require(len(grounds) == len(venues) == 598 and counts.keys() <= venues.keys(),
            "Changed stadium IDs")
    aliases = defaultdict(list)
    for row in rows("cricsheet-venue-names"):
        require(row["identifier"] in venues, "Unknown venue alias")
        aliases[row["identifier"]].append(row["name"])
    for vid, item in venues.items():
        item.update(matches=counts[vid], aliases=aliases[vid], cities=observed.get(vid, {}).get("cities", []))
    return ({k: v for k, v in venues.items() if k in counts},
            {k: v for k, v in venues.items() if k not in counts})


def pilot_venue(sample: dict, venue: dict, article: dict, locations: list, page: dict) -> dict:
    key, qid = sample["cricinfo"], sample["wikidata"]
    rev = article["revisions"][0]
    pattern = (r"https?://(?:[a-z0-9-]+\.)*(?:espn)?cricinfo\.com/"
               r"(?:(?:[a-z]+/)?content/ground/|cricket-grounds/[a-z0-9-]+-)" + re.escape(key) + r"\b")
    require(venue["identifier"] == sample["venue_id"] and key == venue["key_cricinfo"]
            and sample["city"] in venue["cities"] and article["pageprops"]["wikibase_item"] == qid
            and re.search(pattern, rev["slots"]["main"]["content"]), "Unverified ground ID or city")
    url = "https://en.wikipedia.org/wiki/" + article["title"].replace(" ", "_")
    claims = [row for row in locations if row["ground"]["value"] == "http://www.wikidata.org/entity/" + qid
              and unquote(row["article"]["value"]) == url]
    require(claims and all(row.get("id", {}).get("value", key) == key for row in claims),
            "Conflicting Wikidata ground")
    coords = {row["coord"]["value"] for row in claims}
    require(len(coords) == 1, "Conflicting stadium locations")
    lon, lat = map(float, coords.pop().removeprefix("Point(").removesuffix(")").split())
    require(-90 <= lat <= 90 and -180 <= lon <= 180 and all(
        abs(c["lat"] - lat) < .01 and abs(c["lon"] - lon) < .01 for c in article.get("coordinates", [])),
        "Unverified stadium coordinates")
    categories = photos.metadata(page["imageinfo"][0], "Categories").split("|")
    linked = any(row["cat"]["value"] in categories or
                 unquote(row.get("photo", {}).get("value", "").split("Special:FilePath/")[-1])
                 == page["title"][5:] for row in claims)
    require(linked, "No Commons category or direct stadium image link")
    return dict(**sample, register=venue, article=url, article_revision=rev["revid"],
                item_revision=claims[0]["rev"]["value"], country=claims[0]["countryLabel"]["value"],
                latitude=lat, longitude=lon)


GROUND = re.compile(r"https?://(?:[a-z0-9-]+\.)*(?:espn)?cricinfo\.com/"
                    r"(?:(?:[a-z]+/)?content/ground/|cricket-grounds/[a-z0-9-]+-)([0-9]+)\b")


def content(page: dict) -> str:
    return page["revisions"][0]["slots"]["main"]["content"]


def ground_id(page: dict, keys: dict) -> str | None:
    # Pilot exceptions with multiple ground links are verified separately by st.selection.
    ids = set(GROUND.findall(content(page)))
    if len(ids) == 1 and "cricket" in content(page).lower():
        return keys.get(ids.pop())
    return None


def location(article: dict, rows: list, key: str) -> dict:
    """Keep source claims separate from historical match facts."""
    url = "https://en.wikipedia.org/wiki/" + article["title"].replace(" ", "_")

    def values(field: str) -> list:
        return sorted({r[field]["value"] for r in rows if field in r})

    require(rows and all(unquote(r["article"]["value"]) == url for r in rows)
            and values("id") in ([], [key]) and len(values("rev")) == 1,
            "Conflicting ground reference")
    require(len(values("coord")) == 1, "Missing or conflicting location")
    point = re.fullmatch(r"Point\(([-.\d]+) ([-.\d]+)\)", values("coord")[0])
    require(point, "Invalid ground coordinates")
    lon, lat = map(float, point.groups())
    require(-90 <= lat <= 90 and -180 <= lon <= 180 and all(
        c.get("globe", "earth") == "earth" and abs(c["lat"] - lat) < .01 and abs(c["lon"] - lon) < .01
        for c in article.get("coordinates", [])), "Location disagreement")
    return dict(article=url, article_revision=article["revisions"][0]["revid"],
                wikidata=article["pageprops"]["wikibase_item"], item_revision=values("rev")[0],
                display=article["title"], latitude=lat, longitude=lon,
                country_claims=values("countryLabel"), capacity_claims=values("capacity"),
                opening_claims=values("opened"), categories=values("cat"),
                images=[unquote(t.split("Special:FilePath/")[-1]) for t in values("photo")])


def venue_profiles(venues: dict, articles: dict, claims: dict, pilot: list) -> dict:
    keys = {v["key_cricinfo"]: k for k, v in venues.items() if v["key_cricinfo"]}
    require(len(keys) == sum(bool(v["key_cricinfo"]) for v in venues.values()), "Shared ground key")
    approved = {s["wikidata"]: s["venue_id"] for s in pilot}
    candidates = defaultdict(dict)
    for qid, page in articles.items():
        vid = approved.get(qid) or ground_id(page, keys)
        if vid:
            candidates[vid][qid] = page
    result = {}
    for vid, venue in venues.items():
        options = candidates[vid]
        row = result[vid] = dict(register=venue, candidates=sorted(options), views=[],
                                 status="no verified ground link")
        if vid == "eef26f35":
            row.update(status="Delhi label hold")
            continue
        if not options:
            continue
        if len(options) > 1:
            # Only the reviewed current Motera site may represent this Register ID.
            row.update(status="competing identities")
            options = {q: p for q, p in options.items() if approved.get(q) == vid}
            if len(options) != 1:
                continue
        qid, = options
        try:
            profile = location(options[qid], claims.get(qid, []), venue["key_cricinfo"])
        except AcquisitionError as error:
            row.update(status=str(error))
            continue
        row.update(status="linked", profile=profile)
    return result
