"""Verify the Commons category review offline. Keep prior releases immutable."""

import re
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import discovery, expansion, photo_review, photos, players, portraits
from .inventory import require
from .storage import preflight, worker_lock
from .wikimedia import MANIFESTS, MIB, PHOTOS, REPORTS, encode, parse, read, save, sha


def eligible(person: dict) -> bool:
    """An external ID corroborates identity. It does not grant rights to a photo."""
    key = person["external"].get("key_cricinfo")
    return bool(key and person["group"] == "roster" and person["status"] == "linked"
                and not person["holds"] and "P2697" in person["matched_by"]
                and person["profile"].get("P2697") == [key])


def confirm(person: dict, category: str, page: dict, evidence: dict) -> dict:
    require(eligible(person) and person["photo_status"] == "missing", "Ineligible player")
    item = portraits.source(person, page, evidence)
    info = page["imageinfo"][0]
    label, = person["profile"]["name"]
    description = photos.metadata(info, "ImageDescription")
    require(label == category and category in photos.metadata(info, "Categories").split("|")
            and re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", description),
            "Unconfirmed Commons subject")
    revision, = page["revisions"]
    body = revision["slots"]["main"]["content"]
    require(revision["revid"] == item["page_revision"] and item["license_name"] == "CC BY-SA 4.0"
            and photos.metadata(info, "Credit") == "Own work"
            and "{{own}}" in body and "{{self|cc-by-sa-4.0}}" in body,
            "Unconfirmed Commons grant")
    return item


def exclusions(root: Path) -> tuple[set, set]:
    removed = portraits.pinned(root, "removed.json", portraits.REMOVED)["receipts"]
    rejected = portraits.pinned(root, "review_exclusions.json", portraits.EXCLUDED)["removed"]
    prior = portraits.pinned(root, "visual_review.json", portraits.REVIEW)["decisions"]
    articles = portraits.pinned(root, "article_review.json", expansion.REVIEW)["decisions"]
    denied = [d["record"] for d in prior + articles if not d["accepted"]]
    # Four early exclusions kept the rendition URL only in the transfer receipt.
    sources = [r["candidate"] for r in removed] + [r["source"] for r in denied]
    sources.extend(dict(r, url=r["transfer"]["url"]) for r in rejected)
    blocked = {r["transfer"]["sha256"] for r in removed + rejected + denied}
    blocked.update(r["thumbnail_sha256"] for r in removed)
    return {v for s in sources for v in source_keys(s)}, blocked


def source_keys(item: dict) -> set:
    return {item["page_id"], item["original_sha1"], item["url"], item["original_image_url"]}


def check_duplicates(images: list) -> None:
    """Check one primary image per player. Similar images need a separate review."""
    owners, keys, hashes, visual = set(), set(), set(), set()
    for image in images:
        source = source_keys(image)
        digests = {image["sha256"], image["thumbnail_sha256"]}
        code = int(image["dhash"], 16)
        require(image["player_id"] not in owners and not keys.intersection(source)
                and len(digests) == 2 and not hashes.intersection(digests), "Duplicate portrait")
        require(all((code ^ other).bit_count() > 5 for other in visual), "Similar portrait on hold")
        owners.add(image["player_id"])
        keys.update(source)
        hashes.update(digests)
        visual.add(code)


def evidence(root: Path, review: dict, categories: set) -> tuple[dict, dict]:
    """Count repeated Commons page IDs once across overlapping category results."""
    hits, names, pages = [], [], {}
    for ref in review["searches"]:
        result = portraits.response(root, ref)
        receipt = parse(read(root, Path(ref["path"]), 12 * MIB))["receipt"]
        query, = parse_qs(urlsplit(receipt["url"]).query)["srsearch"]
        names.extend(query.removeprefix('incategory:"').removesuffix('"').split("|"))
        require("continue" not in result, "Incomplete category search")
        hits.extend(row["pageid"] for row in result["query"]["search"])
    require(set(names) == categories and len(names) == len(categories), "Changed category scope")
    distinct = set(hits)
    for ref in review["files"]:
        for page in portraits.response(root, ref)["query"]["pages"]:
            key = page["pageid"]
            require(key in distinct and key not in pages, "Unexpected or repeated file")
            pages[key] = page, ref
    return pages, dict(categories=len(names), search_hits=len(hits), unique_pages=len(distinct),
                       repeated_hits=len(hits) - len(distinct), screened=len(pages))


def run(root: Path, *, build: bool = False) -> dict:
    with worker_lock(root):
        preflight(root, 32 * MIB)
        snapshot = discovery.original(root, str(MANIFESTS / "expansion.json"), photo_review.SNAPSHOT)
        queue = discovery.original(root, str(REPORTS / "backlog.json"), photo_review.BACKLOG)["players"]
        people = discovery.population(root)
        roster = {k: p for k, p in people.items() if p["group"] == "roster"}
        categories = {k: q["categories"][0] for k, q in queue.items() if q["categories"] and eligible(roster[k])}
        review = portraits.pinned(root, "jerseys.json", portraits.JERSEYS)
        pages, counts = evidence(root, review, set(categories.values()))
        images = snapshot["images"]
        denied, blocked = exclusions(root)
        for item in images:
            raw = read(root, Path(item["local_path"]), 2 * MIB)
            thumb = read(root, Path(item["thumbnail_path"]), 2 * MIB)
            require(raw and thumb and sha(raw) == item["sha256"] and sha(thumb) == item["thumbnail_sha256"],
                    "Prior portrait changed")
            item["dhash"] = f'{photos.difference_hash(raw, item):016x}'
        require(set(queue) == roster.keys() - {i["player_id"] for i in images}, "Changed backlog")
        decisions = review["decisions"]
        require(len({row["page_id"] for row in decisions}) == len(decisions), "Repeated decision")
        blocked.update(r["transfer"]["sha256"] for r in decisions
                       if r["status"] != "approved" and r["transfer"])
        for row in decisions:
            page, ref = pages[row["page_id"]]
            pid = row["player_id"]
            require(ref == row["evidence"] and pid in categories, "Changed candidate evidence")
            if row["status"] != "approved":
                continue
            person = roster[pid]
            item = confirm(person, categories[pid], page, ref)
            require(not denied.intersection(source_keys(item)), "Excluded portrait")
            if "parent_page" in row:
                parent, parent_ref = pages[row["parent_page"]]
                original, = parent["imageinfo"]
                require(photos.license_url(photos.metadata(original, "LicenseShortName"),
                                           photos.metadata(original, "LicenseUrl")) == item["license_url"]
                        and photos.metadata(original, "Artist") == item["creator"]
                        and photos.metadata(original, "LicenseShortName") == item["license_name"]
                        and parent["title"][5:] in page["revisions"][0]["slots"]["main"]["content"],
                        "Unverified parent photo")
                item.update(parent_page=row["parent_page"], parent_evidence=parent_ref)
            path = PHOTOS / "jerseys" / portraits.filename(person, item)
            require(str(path) == row["local_path"], "Changed jersey path")
            raw = read(root, path, 2 * MIB)
            portraits.check_bytes(raw, item, row["transfer"], blocked)
            item["dhash"] = f'{photos.difference_hash(raw, item):016x}'
            item.update(sha256=sha(raw), thumbnail_sha256=row["thumbnail_sha256"])
            require(item["thumbnail_sha256"] not in blocked, "Excluded thumbnail")
            images.append(item)
        check_duplicates(images)
        approvals = {row["page_id"]: row for row in decisions if row["status"] == "approved"}
        for item in images:
            if row := approvals.get(item["page_id"]):
                path = Path(row["local_path"])
                portraits.finish(root, item, path, read(root, path, 2 * MIB), row["transfer"],
                                 tuple(row["frame"]), row["note"], None, portraits.JERSEYS, not build)
                require(item["thumbnail_sha256"] == row["thumbnail_sha256"], "Changed display crop")
            person = roster[item["player_id"]]
            person.pop("placeholder", None)
            person.update(photo_status="available", primary_image=item["sha256"])
        expansion.check_media(root, images)
        covered = {i["player_id"] for i in images}
        stats = players.coverage(people, images)
        stats.update(counts, outcomes=Counter(r["status"] for r in review["decisions"]),
                     licences=Counter(i["license_name"] for i in images),
                     cohorts=photo_review.cohorts(root, roster, covered))
        manifest = dict(previous=photo_review.SNAPSHOT, review=portraits.JERSEYS, images=images,
                        attribution=snapshot["attribution"], backlog=photo_review.BACKLOG,
                        missing=sorted(roster.keys() - covered))
        for path, raw in ((MANIFESTS / "portraits_current.json", encode(manifest)),
                          (REPORTS / "jerseys.json", encode(stats)),
                          (REPORTS / "jerseys.html", portraits.gallery(people, images, stats))):
            save(root, path, raw, not build)
            print(path, sha(raw))
        print(counts, stats["roster"], stats["outcomes"])
        return stats
