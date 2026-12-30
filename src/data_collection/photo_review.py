"""Offline coverage by represented team, with separate player, title and search queues."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from . import discovery, expansion, photos, players, portraits
from .competitions import read_private
from .inventory import require
from .storage import preflight, worker_lock
from .wikimedia import MANIFESTS, MIB, REPORTS, encode, read, save, sha
from .year_index import inventory

SNAPSHOT = "7125a6e5c1232a40ed3e816256d17c750cfad810b12e8fd365da0ba7a3d060bc"
BACKLOG = "162ffbb47943a75640f5694dc78ddb4b7873355799c1b437618e8ea7985923ad"
# Fixed membership comparison for the observed international team labels, not historical status.
# See docs/photo_review.md for the regional directories and source aliases.
ASSOCIATES = set((
    "Argentina|Austria|Bahamas|Bahrain|Belgium|Belize|Bermuda|Bhutan|Botswana|Brazil|Bulgaria|"
    "Cambodia|Cameroon|Canada|Cayman Islands|Chile|China|Cook Islands|Costa Rica|Croatia|Cyprus|"
    "Czech Republic|Denmark|Estonia|Eswatini|Falkland Islands|Fiji|Finland|France|Gambia|Germany|"
    "Ghana|Gibraltar|Greece|Guernsey|Hong Kong|Hungary|Indonesia|Iran|Isle of Man|Israel|Italy|"
    "Ivory Coast|Japan|Jersey|Kenya|Kuwait|Lesotho|Luxembourg|Malawi|Malaysia|Maldives|Mali|Malta|"
    "Mexico|Mongolia|Mozambique|Myanmar|Namibia|Nepal|Netherlands|Nigeria|Norway|Oman|Panama|"
    "Papua New Guinea|Peru|Philippines|Portugal|Qatar|Romania|Rwanda|Samoa|Saudi Arabia|Scotland|"
    "Serbia|Seychelles|Sierra Leone|Singapore|Slovenia|South Korea|Spain|St Helena|Suriname|Swaziland|"
    "Sweden|Switzerland|Tanzania|Thailand|Timor-Leste|Turkey|Turks and Caicos Island|Uganda|"
    "United Arab Emirates|United States of America|Uzbekistan|Vanuatu|Zambia"
).split("|"))
SMAT = "Syed Mushtaq Ali Trophy"
CHALLENGE = {"Women's T20 Challenge", "Women's T20 Challenge Match"}
INDIA = {SMAT, "Indian Premier League", "Women's Premier League", *CHALLENGE}
EVENTS = INDIA | {"Ranji Trophy", "Duleep Trophy", "Irani Cup", "Irani Trophy",
                  "Vijay Hazare Trophy", "Senior Women's T20 Trophy", "Senior Women's One Day Trophy"}


def summary(ids: set, linked: set, covered: set) -> dict:
    def rate(count: int) -> float | None:
        return round(100 * count / len(ids), 3) if ids else None

    profiles, images = len(ids & linked), len(ids & covered)
    return dict(players=len(ids), profiles=profiles, photos=images, missing=len(ids) - images,
                profile_percent=rate(profiles), photo_percent=rate(images))


def associate_players(teams: set, ids: set, raw: bytes) -> set:
    """Only parse team lists when a match mixes comparison groups."""
    sides = teams & ASSOCIATES
    if not sides or sides == teams:
        return ids if sides else set()
    info = json.loads(raw)["info"]
    require(set(info["players"]) == teams, "Changed team evidence")
    by_name = info["registry"]["people"]
    return ids & {by_name[name] for team in sides for name in info["players"][team]}


def cohorts(root: Path, people: dict, covered: set) -> dict:
    history = read_private(root, f"data/reports/historical_manifest_{players.HISTORY[:16]}.json",
                           players.HISTORY, 32 * MIB)
    matches = history["matches"]
    groups = defaultdict(set, {event: set() for event in EVENTS})
    groups["Indian women outside leagues"] = set()
    counts = Counter()
    sides, seen = set(), set()
    with inventory(root / "data/bronze", True) as db:
        query = ("SELECT v.match_id,v.digest,v.details FROM versions v "
                 "JOIN matches m USING(match_id) WHERE v.digest=m.canonical")
        for mid, digest, details in db.execute(query):
            match, row = matches[mid], json.loads(details)
            raw = read(root, Path(match["path"]), 16 * MIB)
            require(mid not in seen and raw and sha(raw) == digest == match["sha256"],
                    "Duplicate or changed match")
            seen.add(mid)
            held = set(match["eligibility"]["holds"].get("disputed_roster", {}))
            ids = set(row["players"]) - held - set(row.get("ambiguous_roster_ids", []))
            require(ids <= people.keys(), "Unexpected roster participant")
            event, scope = row.get("event"), match["scope"]
            labels = {"all"}
            if row["gender"] == "female":
                labels.add("women")
            if scope == "international":
                labels.update(("international", match["status"]))
                teams = set(row["teams"])
                sides.update(teams)
                represented = associate_players(teams, ids, raw)
                if represented:
                    counts["associates"] += 1
                    groups["associates"].update(represented)
            elif scope == "leagues":
                labels.add("franchise")
            if event in EVENTS:
                labels.add(event)
                if scope == "domestic":
                    labels.add("Indian domestic")
                if event in INDIA:
                    labels.add("India including leagues")
                if row["gender"] == "female":
                    labels.add("Indian women including leagues")
                    if scope == "domestic":
                        labels.add("Indian women outside leagues")
                    if event in CHALLENGE:
                        labels.add("Challenge combined")
            for label in labels:
                counts[label] += 1
                groups[label].update(ids)
    require(seen == matches.keys() and groups["all"] == people.keys(), "Incomplete coverage")
    require(len(sides) == 113 and ASSOCIATES <= sides, "Review international team labels")
    for receipt in history["originals"]["receipts"].values():
        if receipt.get("bronze"):
            data = read(root, Path(receipt["bronze"]), 16 * MIB)
            require(data and sha(data) == receipt["sha256"], "Register evidence changed")
    linked = {pid for pid, person in people.items() if person["status"] == "linked"}
    require(covered <= linked, "Unlinked portrait")
    return {label: dict(matches=counts[label], **summary(ids, linked, covered))
            for label, ids in groups.items()}


def rights_reason(page: dict, manual: set) -> str:
    """One primary hold per file. Other restrictions still apply."""
    if page["pageid"] in manual:
        return "manual_permission"
    info = page["imageinfo"][0]
    grant = photos.metadata(info, "LicenseShortName")
    link = photos.license_url(grant, photos.metadata(info, "LicenseUrl"))
    if not link:
        return {"Public domain": "public_domain_label", "GODL-India": "government_terms"}.get(
            grant, "other_terms")
    issue = photos.rights_issue(info, link, photos.metadata(info, "Artist"), page.get("lastrevid"))
    return issue or "subject_or_permission"


def leads(root: Path, snapshot: dict, missing: dict) -> dict:
    """Replay pinned metadata only. Never use a name or a category as proof of identity."""
    by_item = {p["wikidata"]: pid for pid, p in missing.items() if p["status"] == "linked"}
    categories = defaultdict(set)
    for ref in snapshot["discovery"]["sources"]:
        if not Path(ref["path"]).name.startswith("links_"):
            continue
        for row in portraits.response(root, ref)["results"]["bindings"]:
            pid = by_item.get(row["p"]["value"].split("/")[-1])
            if pid and "cat" in row and row["rev"]["value"] in missing[pid]["profile"]["revision"]:
                categories[pid].add(row["cat"]["value"])
    return {pid: sorted(names) for pid, names in categories.items()}


def backlog(root: Path, snapshot: dict, missing: dict) -> dict:
    rows = snapshot["candidates"]
    review = portraits.pinned(root, "article_review.json", expansion.REVIEW)
    manual = set(review["rights_holds"])
    pages, titles = {}, defaultdict(list)
    holds, unavailable = {}, {}
    for title, row in rows.items():
        for pid in row["players"]:
            if pid in missing:
                titles[pid].append(title)
        if row["outcome"] == "unavailable":
            unavailable[title] = row["players"]
        if row["outcome"] != "rights_hold":
            continue
        ref = row["evidence"]
        if ref["path"] not in pages:
            pages[ref["path"]] = {p["title"][5:]: p for p in portraits.response(root, ref)["query"]["pages"]}
        page = pages[ref["path"]][title]
        require(page["pageid"] == row["page_id"], "Changed licensing evidence")
        holds[title] = rights_reason(page, manual)
    search = discovery.original(root, str(REPORTS / "search.json"), expansion.SEARCH)
    retry = discovery.original(root, str(REPORTS / "retry.json"), expansion.RETRY)
    pending = retry["pending"]
    require(pending == search["pending"] == snapshot["discovery"]["pending"]
            and len(set(pending)) == len(pending) == 6 and set(pending) <= set(discovery.RETRY),
            "Search checkpoint changed")
    categories = leads(root, snapshot, missing)
    queue = {}
    for pid, person in missing.items():
        action = ("resolve_identity" if person["status"] != "linked" else
                  "check_category" if pid in categories else "seek_new_evidence")
        queue[pid] = dict(action=action, status=person["status"], categories=categories.get(pid, []),
                          screened=sorted(titles[pid]))
    return dict(snapshot=SNAPSHOT, players=queue, rights=holds, unavailable=unavailable,
                searches=dict(pending=pending, checkpoint=expansion.RETRY, last_attempt=retry["at"]))


def reconcile(rows: dict, images: list) -> Counter:
    ids = [r["page_id"] for r in rows.values() if r["page_id"] is not None]
    require(len(rows) == 1354 and len(ids) == len(set(ids)) == 1338, "Repeated or missing title")
    for title, row in rows.items():
        require((row["page_id"] is None) == (row["outcome"] == "unavailable"), "Missing page mismatch")
        if row["outcome"] == "available":
            require(any(x["title"] == title and x["page_id"] == row["page_id"]
                        and x["player_id"] in row["players"] and x["sha256"] == row["image_id"]
                        for x in images), "Unverified addition")
    outcomes = Counter(r["outcome"] for r in rows.values())
    require(outcomes["available"] == 5 and outcomes["rights_hold"] == 368, "Changed title outcomes")
    return outcomes


def batch(root: Path, action: str, after: str | None) -> list[str]:
    """Page through a pinned queue by stable ID. A read never marks work complete."""
    queue = read_private(root, str(REPORTS / "backlog.json"), BACKLOG, 16 * MIB)
    ids = sorted(pid for pid, entry in queue["players"].items() if entry["action"] == action)
    require(ids and (after is None or after in ids), "Unknown queue or resume ID")
    start = 0 if after is None else ids.index(after) + 1
    return ids[start:start + 25]


def run(root: Path, *, build: bool = False) -> dict:
    expansion.run(root)
    with worker_lock(root):
        preflight(root, 32 * MIB)
        snapshot = read_private(root, str(MANIFESTS / "expansion.json"), SNAPSHOT, 16 * MIB)
        people = {k: p for k, p in discovery.population(root).items() if p["group"] == "roster"}
        covered = {img["player_id"] for img in snapshot["images"]}
        require(len(covered) == len(snapshot["images"]) == 25, "Portrait inventory changed")
        outcomes = reconcile(snapshot["candidates"], snapshot["images"])
        queue = backlog(root, snapshot, {pid: p for pid, p in people.items() if pid not in covered})
        payload = encode(queue)
        report = dict(snapshot=SNAPSHOT, backlog=sha(payload), outcomes=outcomes,
                      rights=Counter(queue["rights"].values()), pending=len(queue["searches"]["pending"]),
                      actions=Counter(item["action"] for item in queue["players"].values()),
                      cohorts=cohorts(root, people, covered))
        require(len(payload) < 16 * MIB and sha(payload) == BACKLOG, "Changed player backlog")
        save(root, REPORTS / "backlog.json", payload, not build)
        save(root, REPORTS / "photo_review.json", encode(report), not build)
        print("Photo review", sha(encode(report)), report["cohorts"]["all"])
        return report
