"""Verify jersey portraits and reconcile the complete media collection."""

import re
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from common.security import MIB, encode, parse, require, sha
from common.storage import preflight, worker_lock
from data_collection import photo_review, photos, portraits, profiles as players, stadiums
from data_collection.competitions import read_private
from data_collection.portraits import preview_path
from data_collection.wikimedia import MANIFESTS, PHOTOS, REPORTS, read, save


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
    articles = portraits.pinned(root, "article_review.json", photo_review.REVIEW)["decisions"]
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
        snapshot = photos.original(root, str(MANIFESTS / "expansion.json"), photo_review.SNAPSHOT)
        queue = photos.original(root, str(REPORTS / "backlog.json"), photo_review.BACKLOG)["players"]
        people = photos.population(root)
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
        photo_review.check_media(root, images)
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


PORTRAITS = "c418371f00d48cbd20310dddb6d9b478b6f6532df6bf80cfb2912ed1d364b73a"
STADIUMS = "34397eabf6529de2d44f1520c4d796205afaea686e6fe40dea606627232a2aed"
PREVIEWS = "d0f5e09c5dd117e23941b34b8222cf4bdcd978e6536a06eb0f0226db96d7a81d"


def check_people(people: dict, roles: dict, portraits: dict) -> None:
    expected = {key for key, row in roles.items() if row["group"] != "official_only"}
    require(people.keys() == expected and all(
        pid == p["player_id"] and p["group"] == roles[pid]["group"]
        and p["roles"] == roles[pid]["match_counts"] for pid, p in people.items()),
        "Player roles differ from match history")
    roster = {pid for pid in expected if people[pid]["group"] == "roster"}
    links = [p["wikidata"] for p in people.values() if p["status"] == "linked"]
    require(all(links) and len(links) == len(set(links)), "Shared or missing player identity")
    covered = set()
    for image in portraits["images"]:
        pid = image["player_id"]
        require(pid in roster and pid not in covered and image["is_primary"]
                and people[pid]["status"] == "linked" and people[pid]["wikidata"] == image["wikidata"],
                "Repeated or unresolved portrait owner")
        covered.add(pid)
    require(sorted(roster - covered) == portraits["missing"], "Incorrect player placeholder list")


def check_venues(venues: dict, images: list, matches: Counter) -> dict:
    require(matches.keys() <= venues.keys(), "Unregistered match venue")
    links = [v["profile"]["wikidata"] for v in venues.values() if v["status"] == "linked"]
    require(all(links) and len(links) == len(set(links)), "Shared or missing venue identity")
    views = {key: [] for key in venues}
    primary = Counter()
    for image in images:
        vid = image["venue_id"]
        require(vid in venues and venues[vid]["status"] == "linked"
                and venues[vid]["profile"]["wikidata"] == image["wikidata"], "Unresolved stadium view")
        views[vid].append(image["page_id"])
        primary[vid] += int(image["is_primary"])
    for vid, venue in venues.items():
        require(vid == venue["register"]["identifier"] and venue["register"]["matches"] == matches[vid]
                and views[vid] == venue["views"] and primary[vid] == int(bool(views[vid])),
                "Incorrect venue count, view or primary image")
    return dict(match_venues=stadiums.totals({vid: venues[vid] for vid in matches}),
                all=stadiums.totals(venues))


def check_media(root: Path, portraits: list, views: list) -> str:
    """Hash regenerated previews in page order, including transient stadium previews."""
    for layer in ("silver", "gold"):
        folder = root / "data" / layer
        require(not folder.is_symlink(), "Linked data layer")
        for path in folder.rglob("*"):
            require(not path.is_symlink() and path.suffix.lower() not in {
                ".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".svg", ".tif", ".tiff", ".bmp"
            }, "Unexpected link or image in a data layer")
    images = portraits + views
    for key in ("page_id", "original_image_url", "url", "original_sha1", "sha256", "local_path"):
        require(len({row[key] for row in images}) == len(images), "Repeated photo " + key)
    actual = {str(p.relative_to(root)) for p in (root / stadiums.MEDIA).rglob("*")
              if p.is_symlink() or not p.is_dir()}
    require(actual == {row["local_path"] for row in views}, "Unexpected stadium media")
    check_duplicates(portraits)
    previews = {}
    for image in sorted(images, key=lambda i: i["page_id"]):
        require(image["license_url"]
                and photos.license_url(image["license_name"], image["license_url"]) == image["license_url"]
                and image["page_revision"] and image["file_revision"]
                and all(image[k] and image[k] in image["attribution_text"]
                        for k in ("creator", "source_page_url", "license_name", "license_url")),
                "Incomplete image credit or licence")
        raw = read(root, Path(image["local_path"]), 2 * MIB)
        require(raw and sha(raw) == image["sha256"], "Changed image bytes")
        preview = photos.decode(raw, image)
        if "player_id" in image:
            path = preview_path(Path(image["local_path"]))
            require(image["thumbnail_path"] == str(path) and preview == read(root, path, 2 * MIB)
                    and sha(preview) == image["thumbnail_sha256"], "Changed portrait thumbnail")
        previews[image["page_id"]] = sha(preview)
    require(len(set(previews.values())) == len(images), "Repeated preview")
    return sha(encode(previews))


def audit_collection(root: Path) -> dict:
    with worker_lock(root):
        preflight(root, 32 * MIB)
        history = read_private(root, f"data/reports/historical_manifest_{players.HISTORY[:16]}.json",
                               players.HISTORY, 32 * MIB)
        portraits = read_private(root, str(MANIFESTS / "portraits_current.json"), PORTRAITS, 2 * MIB)
        grounds = read_private(root, str(stadiums.MANIFESTS / "stadiums.json"), STADIUMS, 2 * MIB)
        require(grounds["history"] == players.HISTORY, "Different venue snapshot")
        check_people(photos.population(root), history["readiness"]["people"], portraits)
        matches = Counter(m["venue_id"] for m in history["matches"].values())
        counts = check_venues(grounds["venues"], grounds["images"], matches)
        digest = check_media(root, portraits["images"], grounds["images"])
        require(digest == PREVIEWS, "Preview output changed. Review decoder and evidence")
        return dict(levels=history["levels"], totals=history["readiness"]["totals"], venues=counts,
                    portraits=len(portraits["images"]), missing=len(portraits["missing"]),
                    preview_sha256=digest)
