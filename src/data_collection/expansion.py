"""Replay article and category discovery offline. Only pinned decisions can add portraits."""

import re
from collections import Counter, defaultdict
from pathlib import Path

from . import discovery, photos, players, portraits
from .inventory import require
from .sources import AcquisitionError
from .storage import worker_lock
from .wikimedia import Client, MANIFESTS, MIB, PHOTOS, REPORTS, THUMBS, encode, read, save, sha

REVIEW = "13814935c8dba591c176b9022ca01afbc55432ea40b728354976a617a141609e"
SEARCH = "80ae877632807da2dc617cb105d7e489e53519ce82732c43c1fe41843f5ec682"
RETRY = "97c9c8e45f0a51c438f5f6350d94b28abea30c9704ba82b3a8b244192d3e6431"
SOURCES = "fd24f3e41f4fb5808aec4773c25b9befeb85892a0c125bc186d18f0793c8a86e"


def catalogue(client: Client, people: dict, review: dict) -> tuple[dict, dict, dict, dict]:
    """Reconstruct the title sets in the original batch order, including unsuccessful searches."""
    require(not client.online, "Offline replay required")
    root = client.root
    articles, links = discovery.sitelinks(client, people)
    leads, queries = discovery.article_files(client, people, articles)
    old = discovery.old_titles(root)
    titles = set().union(*leads.values()) - old
    pages, files = discovery.get_files(client, titles, "article_files")
    require(len(articles) == 6760 and titles == pages.keys() and len(pages) == 1265,
            "Incomplete article catalogue")
    owners = defaultdict(set)
    for pid, group in leads.items():
        for title in group & titles:
            owners[title].add(pid)

    names, categories = discovery.listings(client)
    search = discovery.original(root, str(REPORTS / "search.json"), SEARCH)
    retry = discovery.original(root, str(REPORTS / "retry.json"), RETRY)
    for ref in search["refs"]:
        portraits.response(root, ref)
    require(search["pending"] == retry["pending"] and not retry["refs"] and not retry["names"],
            "Changed retry evidence")
    matches = discovery.regional_leads(people, (names | set(search["names"])) - old - titles)
    regional, regions = discovery.get_files(client, set(matches), "regional_files")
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


def run(root: Path, *, build: bool = False) -> dict:
    players.run(root)  # Verify the unchanged baseline and its original thumbnails first.
    with worker_lock(root):
        client = Client(root, False)
        people = discovery.population(root)
        snapshot = discovery.original(root, str(MANIFESTS / "images.json"), discovery.IMAGES)
        active = [r for r in snapshot["images"] if r["status"] == "available"]
        require(len(active) == 20, "Changed original portraits")
        prior = discovery.prior_candidates(root, people, active)
        review = portraits.pinned(root, "article_review.json", REVIEW)
        pages, owners, regional, evidence = catalogue(client, people, review)
        rows = {t: dict(page_id=p.get("pageid"), players=sorted(owners[t]), evidence=p["evidence"],
                        route="regional" if t in regional else "article",
                        outcome=outcome(p, owners[t], people, t in regional, review))
                for t, p in pages.items()}
        added = additions(root, people, active, review, pages, rows, evidence["articles"], not build)
        images = active + added
        check_media(root, images)
        manifest = encode(dict(profiles=discovery.PROFILES, baseline=discovery.IMAGES, review=REVIEW,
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
