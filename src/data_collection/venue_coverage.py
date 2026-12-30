"""Offline stadium release. A link, a licence and a visual decision are separate gates."""

import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote

from . import photos, portraits, stadiums as st
from .competitions import read_private
from .inventory import require
from .sources import AcquisitionError
from .storage import preflight, worker_lock
from .wikimedia import MIB, encode, parse, read, save, sha

REVIEW = "c48aeff9ca5dfe7bc589a1e62f2f999baf3fdd7083eb619a88f72ec893fdcd0a"
GROUND = re.compile(r"https?://(?:[a-z0-9-]+\.)*(?:espn)?cricinfo\.com/"
                    r"(?:(?:[a-z]+/)?content/ground/|cricket-grounds/[a-z0-9-]+-)([0-9]+)\b")
VIEWS = {"aerial", "ground", "exterior", "interior", "night", "panorama"}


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


def profiles(venues: dict, articles: dict, claims: dict, pilot: list) -> dict:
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


def documents(root: Path, review: dict):
    for entry in review["responses"]:
        path = Path(entry["path"])
        require(path.parent == st.CACHE and path.suffix == ".json", "Unexpected venue cache")
        # Pin the whole envelope, including the request URL and retrieval timestamp.
        raw = read(root, path, 12 * MIB)
        require(raw and sha(raw) == entry["hash"], "Changed venue response")
        receipt = parse(raw)["receipt"]
        ref = dict(path=str(path), retrieved=receipt["retrieved"], sha256=receipt["sha256"])
        yield path.stem.rsplit("_", 1)[0], st.evidence(root, ref), ref


def catalogue(root: Path, review: dict) -> tuple:
    articles, claims, links = {}, defaultdict(list), defaultdict(set)
    files, revisions = {}, {}
    for name, doc, ref in documents(root, review):
        if name == "categories":
            # Discovery only. Never infer the subject from a category search hit.
            continue
        if name in ("locations", "places"):
            for row in doc["results"]["bindings"]:
                claims[row["ground"]["value"].split("/")[-1]].append(row)
            continue
        for page in doc["query"]["pages"]:
            pid = page.get("pageid")
            if name in ("articles", "references", "grounds_full"):
                qid = page.get("pageprops", {}).get("wikibase_item")
                if qid and page.get("revisions"):
                    articles[qid] = page
            elif name == "alternatives":
                links[pid].update(r["title"][5:] for r in page.get("images", []))
            elif name == "licences":
                revisions[pid] = page["revisions"][0]
            elif name in ("photos", "angles", "options", "views", "grounds_media"):
                files.setdefault(page["title"], dict(page, evidence=ref))
                if page.get("revisions"):
                    revisions[pid] = page["revisions"][0]
    return articles, claims, links, files, revisions


def association(profile: dict, article: dict, page: dict, links: dict) -> str:
    title = page["title"][5:]
    if title in profile["images"]:
        return "Wikidata image"
    categories = photos.metadata(page["imageinfo"][0], "Categories").split("|")
    if set(profile["categories"]).intersection(categories):
        return "Commons category"
    if title in links.get(article["pageid"], set()):
        return "article illustration"
    images = re.findall(r"(?im)^\s*\|\s*(?:image|image_name|ground_image)\s*=\s*"
                        r"(?:\[\[)?(?:File:|Image:)?([^|\[\]\n{}<>]+?\.jpe?g)\b", content(article))
    require(title in {t.strip().replace("_", " ") for t in images}, "Unlinked image")
    return "article infobox"


def assign(item: dict, decision: dict, row: dict, pilot: dict, page: dict,
           articles: dict, links: dict) -> None:
    venue = row["register"]
    profile = row.get("profile", {})
    vid, qid = venue["identifier"], decision["wikidata"]
    require(profile.get("wikidata") == qid and decision["venue_id"] == vid
            and decision["view"] in VIEWS and decision["caption"].strip(), "Unverified visual decision")
    display = profile["display"]
    slug = pilot.get(vid, {}).get("slug") or "_".join(photos.words(display).split()[:5])
    require(re.fullmatch("[a-z0-9_]+", slug) and re.fullmatch("[a-f0-9]{8}", vid), "Invalid ground name")
    # This revision's artist field includes correspondence instructions. Use the
    # requested credit and Commons page link, retaining the original only in evidence.
    if (page["pageid"], item["page_revision"]) == (3289478, 1004724729):
        require("CC-by-sa PlaneMad/Wikimedia" in item["creator"], "Changed author request")
        item["creator"] = "CC-by-sa PlaneMad/Wikimedia"
    require("@" not in item["creator"], "Review contact details in credit")
    cities, countries = venue["cities"], profile["country_claims"]
    filename = f"{decision['view']}_{page['pageid']}_r{item['page_revision']}.jpg"
    item.update(decision, display=pilot.get(vid, {}).get("display", display), slug=slug,
                page_id=page["pageid"], register=venue, cricinfo=venue["key_cricinfo"],
                city=pilot.get(vid, {}).get("city") or (cities[0] if len(cities) == 1 else None),
                country=countries[0] if len(countries) == 1 else None,
                association=association(profile, articles[qid], page, links),
                local_path=str(st.MEDIA / f"{slug}_{vid}" / filename), status="reviewed")
    for field in ("article", "article_revision", "item_revision", "latitude", "longitude"):
        item[field] = profile[field]


def classify(page: dict, revisions: dict) -> tuple[str, dict]:
    pid = page.get("pageid")
    if not page.get("imageinfo"):
        return "unavailable", {}
    if pid not in revisions:
        return "no revision review", {}
    try:
        return "not selected", st.source(page, revisions[pid])
    except AcquisitionError as error:
        return str(error), {}


def verify_file(root: Path, pid: int, check: dict, item: dict, blocked: set) -> None:
    path = st.CACHE / "review" / f"view_{pid}.json"
    transfer = read_private(root, str(path), check["receipt_hash"], 65536)
    raw = read(root, Path(item.get("local_path", path.with_suffix(".jpg"))), 2 * MIB)
    portraits.check_bytes(raw, item, transfer, blocked)
    require(transfer["sha256"] == check["sha256"], "Changed reviewed photograph")
    if check["result"] == "reviewed":
        st.validate(raw, item)
        item.update(transfer=transfer, sha256=transfer["sha256"], size_bytes=len(raw))


def verify_views(root: Path, review: dict, rows: dict, pilot: list, catalogue_data: tuple) -> tuple:
    articles, _, links, files, revisions = catalogue_data
    approved = {s["venue_id"]: s for s in pilot}
    items = [dict(s, status="approved") for s in pilot]
    seen = {s["page_id"] for s in items}
    blocked = {s["sha256"] for s in items}
    outcomes, checked = {}, set()
    for title, page in files.items():
        pid = page.get("pageid")
        key = str(pid)
        reason, item = classify(page, revisions)
        if pid in seen:
            require(item and any(s["title"] == item["title"] and s["page_id"] == pid for s in pilot),
                    "Repeated or changed venue file")
            reason = "approved"
        elif key in review["checks"]:
            check = review["checks"][key]
            require(item and key not in checked, "Missing or duplicated rights evidence")
            checked.add(key)
            reason = check["result"]
            if reason == "reviewed":
                decision = check["decision"]
                assign(item, decision, rows[decision["venue_id"]], approved, page, articles, links)
                verify_file(root, pid, check, item, blocked)
                items.append(item)
                seen.add(pid)
                blocked.add(item["sha256"])
            else:
                require(reason in {"visual rejection", "subject hold", "decode failure",
                                   "transfer failure", "duplicate"}, "Invalid review outcome")
                if reason not in {"decode failure", "transfer failure"}:
                    verify_file(root, pid, check, item, set())
        outcomes[title] = dict(page_id=pid, result=reason, evidence=page["evidence"])
    require(checked == review["checks"].keys() and len(seen) == len(items)
            and len({s["original_sha1"] for s in items}) == len(items), "Incomplete or repeated views")
    items.sort(key=lambda s: (s["register"]["name"], s["status"], s["page_id"]))
    for item in items:
        row = rows[item["venue_id"]]
        require(row["profile"]["wikidata"] == item["wikidata"], "Unverified venue")
        item.update(is_primary=not row["views"], image_id=f"commons:{item['page_id']}",
                    attribution_text=" · ".join(item[k] for k in (
                        "title", "creator", "source_page_url", "license_name", "license_url")))
        row["views"].append(item["page_id"])
    return items, outcomes


def totals(rows: dict) -> dict:
    covered = sum(bool(row["views"]) for row in rows.values())
    return dict(venues=len(rows), linked=sum("profile" in r for r in rows.values()),
                with_photos=covered, without_photos=len(rows) - covered,
                percentage=round(100 * covered / len(rows), 2) if rows else None,
                multiple=sum(len(r["views"]) > 1 for r in rows.values()),
                photographs=sum(len(r["views"]) for r in rows.values()))


def breakdown(matches: dict, rows: dict) -> dict:
    """Distinct Register IDs within each overlapping historical slice."""
    groups = defaultdict(lambda: defaultdict(set))
    for match in matches.values():
        parts = Path(match["path"]).parts
        gender = "women" if parts[3:5] == ("leagues", "wpl") else parts[-3]
        require(gender in {"men", "women"} and re.fullmatch(r"\d{4}", parts[-2]),
                "Unknown historical partition")
        for group, key in (("competition", match["competition"]), ("category", parts[3]),
                           ("format", match["format"]), ("gender", gender),
                           ("decade", parts[-2][:3] + "0s")):
            groups[group][key].add(match["venue_id"])
    return {group: {key: totals({v: rows[v] for v in ids}) for key, ids in buckets.items()}
            for group, buckets in groups.items()}


def release(root: Path, build: bool = False) -> None:
    with worker_lock(root):
        preflight(root, 32 * MIB)
        inventory, pilot = st.samples(st.StadiumClient(root, False))
        require(sha(encode(pilot)) == st.PILOT, "Changed approved pilot")
        for name, data in (("samples", pilot), ("venues", inventory)):
            save(root, st.MANIFESTS / f"{name}.json", encode(data), True)
        save(root, st.REPORTS / "gallery.html", st.gallery(pilot), True)
        review = read_private(root, str(st.MANIFESTS / "review.json"), REVIEW, 4 * MIB)
        data = catalogue(root, review)
        rows = profiles(inventory["match_venues"] | inventory["register_only"], *data[:2], pilot)
        items, outcomes = verify_views(root, review, rows, pilot, data)
        summary = dict(all=totals(rows), bytes=sum(s["size_bytes"] for s in items),
                       licences=Counter(s["license_name"] for s in items),
                       outcomes=Counter(o["result"] for o in outcomes.values()),
                       profiles=Counter(row["status"] for row in rows.values()))
        for group in ("match_venues", "register_only"):
            summary[group] = totals({k: rows[k] for k in inventory[group]})
        history = read_private(root, f"data/reports/historical_manifest_{st.HISTORY[:16]}.json",
                               st.HISTORY, 32 * MIB)
        slices = breakdown(history["matches"], rows)
        del history
        manifest = dict(history=inventory["history"], attribution=inventory["attribution"],
                        review=REVIEW, pilot=st.PILOT, venues=rows, images=items, candidates=outcomes)
        backlog = {vid: dict(name=row["register"]["name"], status=row["status"],
                             placeholder="No verified stadium photograph")
                   for vid, row in rows.items() if not row["views"]}
        for path, raw in ((st.MANIFESTS / "stadiums.json", encode(manifest)),
                          (st.REPORTS / "coverage.json", encode(summary)),
                          (st.REPORTS / "groups.json", encode(slices)),
                          (st.REPORTS / "backlog.json", encode(backlog)),
                          (st.REPORTS / "stadiums.html", st.gallery(items, expanded=True))):
            save(root, path, raw, not build)
            print(path, sha(raw))
        print(encode(summary).decode().strip())
