"""Check additional portraits and maintain the review backlog."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from bronze.validation import inventory
from common.security import AcquisitionError, MIB, encode, require, sha
from common.storage import preflight, worker_lock
from data_collection import photos, portraits, profiles as players
from data_collection.competitions import read_private
from data_collection.wikimedia import Client, MANIFESTS, PHOTOS, REPORTS, THUMBS, read, save


REVIEW = "13814935c8dba591c176b9022ca01afbc55432ea40b728354976a617a141609e"
SEARCH = "80ae877632807da2dc617cb105d7e489e53519ce82732c43c1fe41843f5ec682"
RETRY = "97c9c8e45f0a51c438f5f6350d94b28abea30c9704ba82b3a8b244192d3e6431"
SOURCES = "fd24f3e41f4fb5808aec4773c25b9befeb85892a0c125bc186d18f0793c8a86e"


def catalogue(client: Client, people: dict, review: dict) -> tuple[dict, dict, dict, dict]:
    """Reconstruct the title sets in the original batch order, including unsuccessful searches."""
    require(not client.online, "Offline replay required")
    root = client.root
    articles, links = photos.sitelinks(client, people)
    leads, queries = photos.article_files(client, people, articles)
    old = photos.old_titles(root)
    titles = set().union(*leads.values()) - old
    pages, files = photos.get_files(client, titles, "article_files")
    require(len(articles) == 6760 and titles == pages.keys() and len(pages) == 1265,
            "Incomplete article catalogue")
    owners = defaultdict(set)
    for pid, group in leads.items():
        for title in group & titles:
            owners[title].add(pid)

    names, categories = photos.listings(client)
    search = photos.original(root, str(REPORTS / "search.json"), SEARCH)
    retry = photos.original(root, str(REPORTS / "retry.json"), RETRY)
    for ref in search["refs"]:
        portraits.response(root, ref)
    require(search["pending"] == retry["pending"] and not retry["refs"] and not retry["names"],
            "Changed retry evidence")
    matches = photos.regional_leads(people, (names | set(search["names"])) - old - titles)
    regional, regions = photos.get_files(client, set(matches), "regional_files")
    require(len(regional) == 89, "Incomplete category catalogue")
    pages.update(regional)
    owners.update(matches)

    sources = links + queries + files + categories + regions + search["refs"]
    sources.extend(review[key] for key in ("rights", "wide", "extra_rights", "caption"))
    require(sha(encode(sources)) == SOURCES, "Changed discovery evidence")
    for page in portraits.response(root, review["wide"])["query"]["pages"]:
        title = page["title"][5:]
        original = pages[title]
        require(page["pageid"] == original["pageid"] and page["lastrevid"] == original["lastrevid"]
                and page["imageinfo"][0]["sha1"] == original["imageinfo"][0]["sha1"],
                "Changed wide rendition")
        pages[title] = dict(page, evidence=review["wide"])
    evidence = dict(sources=sources, search=SEARCH, retry=RETRY, pending=retry["pending"],
                    articles=articles, players_with_leads=len(leads), article_pairs=sum(map(len, leads.values())))
    return pages, owners, regional, evidence


def outcome(page: dict, ids: set, people: dict, regional: bool, review: dict) -> str:
    """One outcome per title. Only a later positive review can change it to available."""
    if page.get("missing") or not page.get("imageinfo"):
        return "unavailable"
    key = page["pageid"]
    if key in review["rights_holds"]:
        return "rights_hold"
    if key in review["visual_rejections"]:
        return "visual_rejection"
    if len(ids) != 1:
        return "shared_subject"
    person = people[next(iter(ids))]
    if person["status"] != "linked":
        return "identity_hold"
    info = page["imageinfo"][0]
    link = photos.license_url(photos.metadata(info, "LicenseShortName"), photos.metadata(info, "LicenseUrl"))
    if photos.rights_issue(info, link, photos.metadata(info, "Artist"), page.get("lastrevid")):
        return "rights_hold"
    if info["width"] < 600 or info["height"] < 800:
        return "low_resolution"
    try:
        portraits.source(person, page, page["evidence"])
    except AcquisitionError as error:
        return {"Age at capture unconfirmed": "age_hold",
                "Unsupported portrait size or format": "rendition_limit",
                "Unclear file permission or subject": "rights_hold"}.get(str(error), "file_hold")
    return "identity_hold" if regional else "unconfirmed_portrait_or_kit"


def infobox(person: dict, title: str, caption: dict) -> bool:
    """Require the player ID and exact image in the same reviewed cricketer infobox."""
    external = person["external"].get("key_cricinfo", "")
    if (not external.isdecimal() or external not in person["profile"].get("P2697", [])
            or caption["title"] != person["profile"]["name"][0] or caption["ns"] != 0):
        return False
    text = caption["revisions"][0]["slots"]["main"]["content"]
    box = text.partition("{{Infobox cricketer")[2].partition("\n}}")[0]
    return (re.findall(r"(?m)^\|[ \t]*image[ \t]*=[ \t]*(.*)$", box) == [title]
            and re.findall(r"espncricinfo\.com/ci/content/player/([0-9]+)\.html", box) == [external])


def confirm(person: dict, page: dict, ids: set, articles: dict, record: dict,
            rights: dict, caption: dict) -> dict:
    """Neither an article illustration nor a matching filename proves the subject."""
    pid = person["player_id"]
    require(ids == {pid} and person["group"] == "roster" and person["photo_status"] == "missing"
            and person["status"] == "linked", "Unconfirmed or repeated owner")
    item = portraits.source(person, page, page["evidence"])
    require(item == record["source"], "Changed portrait evidence")
    label = person["profile"]["name"][0]
    info = page["imageinfo"][0]
    description = photos.metadata(info, "ImageDescription")
    categories = photos.metadata(info, "Categories").split("|")
    named = label in categories or re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", description)
    require(articles.get(label) == pid and (named or infobox(person, item["title"], caption)),
            "Missing independent subject evidence")
    if photos.metadata(info, "Credit") == "Own work":
        revision = rights[item["page_id"]]
        body = revision["slots"]["main"]["content"]
        grant = {"CC0": "cc-zero", "CC BY-SA 4.0": "cc-by-sa-4.0"}.get(item["license_name"])
        require(grant and revision["revid"] == item["page_revision"] and "{{own}}" in body
                and "{{self|" + grant + "}}" in body, "Missing own-work permission")
    else:
        require("Flickr images reviewed by FlickreviewR" in categories
                and photos.metadata(info, "Credit").startswith("https://www.flickr.com/photos/")
                and item["license_name"] == "CC BY-SA 2.0", "Unconfirmed external permission")
    return item


def additions(root: Path, people: dict, active: list, review: dict, pages: dict,
              rows: dict, articles: dict, verify: bool) -> list:
    removed = portraits.pinned(root, "removed.json", portraits.REMOVED)["receipts"]
    rejected = portraits.pinned(root, "review_exclusions.json", portraits.EXCLUDED)["removed"]
    prior = portraits.pinned(root, "visual_review.json", portraits.REVIEW)["decisions"]
    denied = [d["record"] for d in prior + review["decisions"] if not d["accepted"]]
    excluded = [r["candidate"] for r in removed] + rejected + [r["source"] for r in denied]
    blocked = {r["transfer"]["sha256"] for r in removed + rejected + denied}
    blocked.update(r["thumbnail_sha256"] for r in removed)
    blocked.update(r["sha256"] for r in active)
    rights = {p["pageid"]: p["revisions"][0] for key in ("rights", "extra_rights")
              for p in portraits.response(root, review[key])["query"]["pages"]}
    caption, = portraits.response(root, review["caption"])["query"]["pages"]
    added = []
    for decision in review["decisions"]:
        record = decision["record"]
        expected = record["source"]
        pid, title = expected["player_id"], expected["title"]
        row, person = rows[title], people[pid]
        item = confirm(person, pages[title], set(row["players"]), articles, record, rights, caption)
        path = PHOTOS / portraits.filename(person, item)
        receipt = MANIFESTS / "candidates" / (path.stem + ".json")
        require(str(path) == record["local_path"] and read(root, receipt, 128 * 1024) == encode(record),
                "Changed portrait receipt")
        raw = read(root, path, 2 * MIB)
        if not decision["accepted"]:
            require(raw is None, "Rejected binary restored")
            row.update(outcome="visual_rejection", reason=decision["note"])
            continue
        require(row["route"] == "article" and row["outcome"] == "unconfirmed_portrait_or_kit"
                and all(item["page_id"] != x["page_id"] and item["original_sha1"] != x["original_sha1"]
                        for x in excluded + active + added), "Excluded or duplicate source")
        transfer = record["transfer"]
        portraits.check_bytes(raw, item, transfer, blocked)
        blocked.add(transfer["sha256"])
        image = portraits.finish(root, item, path, raw, transfer, tuple(decision["frame"]),
                                 decision["note"], None, REVIEW, verify)
        require(image["thumbnail_sha256"] not in blocked, "Excluded or repeated thumbnail")
        blocked.add(image["thumbnail_sha256"])
        added.append(image)
        row.update(outcome="available", image_id=image["sha256"])
        person.pop("placeholder", None)
        person.update(photo_status="available", primary_image=image["sha256"])
    return added


def check_media(root: Path, images: list) -> None:
    """Reject stray files and symlinks, including rejected candidates."""
    for folder, field in [(PHOTOS, "local_path"), (THUMBS, "thumbnail_path")]:
        actual = {str(p.relative_to(root)) for p in (root / folder).rglob("*")
                  if p.is_symlink() or not p.is_dir()}
        expected = {r[field] for r in images} | portraits.additional_paths(root, field)
        require(actual == expected, "Unexpected retained media")


def expand(root: Path, *, build: bool = False) -> dict:
    players.run(root)  # Verify the unchanged baseline and its original thumbnails first.
    with worker_lock(root):
        client = Client(root, False)
        people = photos.population(root)
        snapshot = photos.original(root, str(MANIFESTS / "images.json"), photos.IMAGES)
        active = [r for r in snapshot["images"] if r["status"] == "available"]
        require(len(active) == 20, "Changed original portraits")
        prior = photos.prior_candidates(root, people, active)
        review = portraits.pinned(root, "article_review.json", REVIEW)
        pages, owners, regional, evidence = catalogue(client, people, review)
        rows = {t: dict(page_id=p.get("pageid"), players=sorted(owners[t]), evidence=p["evidence"],
                        route="regional" if t in regional else "article",
                        outcome=outcome(p, owners[t], people, t in regional, review))
                for t, p in pages.items()}
        added = additions(root, people, active, review, pages, rows, evidence["articles"], not build)
        images = active + added
        check_media(root, images)
        manifest = encode(dict(profiles=photos.PROFILES, baseline=photos.IMAGES, review=REVIEW,
                               attribution=snapshot["attribution"], discovery=evidence, prior=prior,
                               candidates=rows, images=images))
        stats = players.coverage(people, images)
        # The shared helper only saw the final images. Count restrictions over the leads instead.
        stats["restricted_files"] = sum(r["outcome"] == "rights_hold" for r in rows.values())
        stats.update(manifest=sha(manifest), added=len(added), sources=Counter(r["source"] for r in images),
                     licences=Counter(r["license_name"] for r in images), pending=evidence["pending"],
                     prior=Counter(r["outcome"] for r in prior),
                     article=Counter(r["outcome"] for r in rows.values() if r["route"] == "article"),
                     regional=Counter(r["outcome"] for r in rows.values() if r["route"] == "regional"))
        require(len(manifest) <= 16 * MIB and client.requests == 0, "Unexpected expansion workload")
        for path, payload in ((MANIFESTS / "expansion.json", manifest),
                              (REPORTS / "expanded.json", encode(stats)),
                              (REPORTS / "expanded.html", portraits.gallery(people, images, stats))):
            save(root, path, payload, not build)
            print(path, sha(payload))
        print(stats["roster"], stats["licences"], "requests", client.requests)
        return stats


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
    review = portraits.pinned(root, "article_review.json", REVIEW)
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
    search = photos.original(root, str(REPORTS / "search.json"), SEARCH)
    retry = photos.original(root, str(REPORTS / "retry.json"), RETRY)
    pending = retry["pending"]
    require(pending == search["pending"] == snapshot["discovery"]["pending"]
            and len(set(pending)) == len(pending) == 6 and set(pending) <= set(photos.RETRY),
            "Search checkpoint changed")
    categories = leads(root, snapshot, missing)
    queue = {}
    for pid, person in missing.items():
        action = ("resolve_identity" if person["status"] != "linked" else
                  "check_category" if pid in categories else "seek_new_evidence")
        queue[pid] = dict(action=action, status=person["status"], categories=categories.get(pid, []),
                          screened=sorted(titles[pid]))
    return dict(snapshot=SNAPSHOT, players=queue, rights=holds, unavailable=unavailable,
                searches=dict(pending=pending, checkpoint=RETRY, last_attempt=retry["at"]))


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
    expand(root)
    with worker_lock(root):
        preflight(root, 32 * MIB)
        snapshot = read_private(root, str(MANIFESTS / "expansion.json"), SNAPSHOT, 16 * MIB)
        people = {k: p for k, p in photos.population(root).items() if p["group"] == "roster"}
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
