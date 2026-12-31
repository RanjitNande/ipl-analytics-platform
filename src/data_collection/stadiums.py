"""Verify the stadium pilot and additional approved views."""

import re
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

from common.security import AcquisitionError, MIB, encode, parse, require, sha
from common.storage import preflight, worker_lock
from data_collection import photos, portraits
from data_collection.competitions import read_private
from data_collection.profiles import (
    HISTORY, content, ground_id, location, pilot_venue, venue_profiles, venue_register,
)
from data_collection.wikimedia import Client, read, save


CACHE = Path("data/downloads/stadiums")
MEDIA = Path("data/bronze/images/stadiums")
MANIFESTS = Path("data/bronze/manifests/stadiums")
REPORTS = Path("data/reports/stadiums")
SELECTION = "4effef146c5c9406b93b57de5bd7461110581059585cf941810e35e69a12fa6a"


class StadiumClient(Client):
    cache = CACHE


def evidence(root: Path, ref: dict) -> dict:
    path = Path(ref["path"])
    require(path.parent == CACHE, "Unexpected stadium evidence path")
    raw = read(root, path, 12 * MIB)
    require(raw, "Missing stadium evidence")
    cached = parse(raw)
    body, receipt = cached["body"].encode(), cached["receipt"]
    require(sha(body) == receipt["sha256"] == ref["sha256"] and len(body) == receipt["file_size"]
            and receipt["retrieved"] == ref["retrieved"], "Changed stadium evidence")
    return parse(body)


def source(page: dict, revision: dict) -> dict:
    require(page["ns"] == 6 and page["imagerepository"] == "local" and page["title"].startswith("File:")
            and len(page["imageinfo"]) == 1 and page["lastrevid"] == revision["revid"],
            "Changed stadium file page")
    info = page["imageinfo"][0]
    title = page["title"][5:]
    grant = photos.metadata(info, "LicenseShortName")
    link = photos.license_url(grant, photos.metadata(info, "LicenseUrl"))
    artist = photos.metadata(info, "Artist")
    require(not photos.rights_issue(info, link, artist, page["lastrevid"])
            and not photos.metadata(info, "Attribution"), "Unverified stadium rights or attribution")
    body = revision["slots"]["main"]["content"].lower()
    tag = grant.lower().replace(" ", "-")
    own = re.search(r"\{\{self\|" + re.escape(tag) + r"(?=\s*[|}])", body) and "{{own}}" in body
    reviewed = ("{{cc-by-2.0}}" in body and tag == "cc-by-2.0" and "flickr.com/photos/" in body
                and ("flickreviewr/reviewed-pass" in body or "flickreviewr|status=passed" in body))
    require(own or reviewed, "Missing licence confirmation")
    original = photos.media_url(info["url"], title, False)
    resized = info["width"] > info["thumbwidth"]
    url = photos.media_url(info["thumburl"], title, True, info["thumbwidth"]) if resized else original
    width, height = ((info["thumbwidth"], info["thumbheight"]) if resized else
                     (info["width"], info["height"]))
    require(info["mime"] == "image/jpeg" and width >= 960 and height >= 400
            and width * height <= 2_000_000 and (resized or info["size"] <= 2 * MIB),
            "Stadium image outside limits")
    return dict(title=title, page_revision=page["lastrevid"], file_revision=info["timestamp"],
                source="Wikimedia Commons", source_page_url=f"https://commons.wikimedia.org/?curid={page['pageid']}",
                creator=artist, license_name=grant, license_url=link, original_image_url=original,
                original_size=info["size"], original_sha1=info["sha1"], url=url, mime_type=info["mime"],
                width_px=width, height_px=height, credit=photos.metadata(info, "Credit"),
                date=photos.metadata(info, "DateTimeOriginal"), evidence=page["evidence"])


def selection(root: Path) -> tuple[dict, list]:
    venues, others = venue_register(root)
    spec = read_private(root, str(MANIFESTS / "selection.json"), SELECTION, MIB)
    articles, locations, licences, *files = [evidence(root, ref) for ref in spec["sources"]]
    by_item = {p["pageprops"]["wikibase_item"]: p for p in articles["query"]["pages"]}
    revisions = {p["pageid"]: p["revisions"][0] for p in licences["query"]["pages"]}
    pages = {}
    for doc, ref in zip(files, spec["sources"][3:], strict=True):
        for p in doc["query"]["pages"]:
            if p.get("pageid") in revisions:
                pages.setdefault(p["pageid"], dict(p, evidence=ref))
    samples = spec["samples"]
    require(len(samples) == len({s["page_id"] for s in samples}) == 12, "Changed sample count")
    items = []
    for sample in samples:
        key, vid = sample["page_id"], sample["venue_id"]
        page = pages[key]
        item = source(page, revisions[key])
        item.update(pilot_venue(sample, venues[vid], by_item[sample["wikidata"]],
                            locations["results"]["bindings"], page))
        folder = sample["slug"] + "_" + vid
        name = f"{sample['view']}_{key}_r{item['page_revision']}.jpg"
        item.update(local_path=str(MEDIA / folder / name), status="pending_visual_approval")
        items.append(item)
    require(len({r["original_sha1"] for r in items}) == 12, "Repeated source image")
    inventory = dict(history=HISTORY, match_venues=venues, register_only=others,
                     attribution="Cricsheet Register, ODC-By 1.0 · Wikidata, CC0 · Commons per-file terms")
    return inventory, items


def validate(raw: bytes, item: dict) -> None:
    """Commons can round the scaled height differently from the metadata service."""
    try:
        photos.decode(raw, item)
    except ValueError:
        if item["url"] == item["original_image_url"]:
            raise
        height = item["height_px"]
        for actual in (height - 1, height + 1):
            if actual < 400 or actual * item["width_px"] > 2_000_000:
                continue
            try:
                photos.decode(raw, dict(item, height_px=actual))
            except ValueError:
                continue
            item.update(reported_height=height, height_px=actual)
            return
        raise


def samples(client: StadiumClient) -> tuple[dict, list]:
    """Only the fixed shortlist can be retrieved. A receipt never approves a photograph."""
    root = client.root
    inventory, items = selection(root)
    blocked = set()
    for item in items:
        path = Path(item["local_path"])
        receipt = MANIFESTS / "receipts" / (path.stem + ".json")
        previous = read(root, receipt, 64 * 1024)
        if previous:
            transfer = parse(previous)
            raw = read(root, path, 2 * MIB)
        else:
            raw, transfer = client.request(item["url"], True)
        portraits.check_bytes(raw, item, transfer, blocked)
        validate(raw, item)
        blocked.add(transfer["sha256"])
        save(root, path, raw, bool(previous))
        save(root, receipt, encode(transfer), bool(previous))
        item.update(transfer=transfer, sha256=transfer["sha256"], size_bytes=len(raw))
    return inventory, items

# Pins exact subject, licence, revision, download receipt and content hash for each sample.
PILOT = "3d374b1e450ca2be0eb1a224b1eb2274effa46732d0dbf644c79306c372483b2"


def gallery(items: list, *, expanded: bool = False) -> bytes:
    """Private gallery. Use original aspect ratios and explicit links, with no remote embeds."""
    cards = []
    heading = "REVIEWED VIEWS" if expanded else "FOR VISUAL APPROVAL"
    count = len({row["venue_id"] for row in items})
    summary = f"{len(items)} photographs · {count} venues" if expanded else "12 photographs · 8 countries"
    note = "Private gallery." if expanded else "Private samples only."
    for number, item in enumerate(items, 1):
        path = escape(str(Path(item["local_path"]).relative_to("data")))
        name = escape(item["display"])
        source = escape(item["source_page_url"])
        label = f"{number:02}"
        location = ", ".join(filter(None, (item["city"], item["country"])))
        cards.append(f"""<article id="view-{label}">
<a class="photo" href="../../{path}" aria-label="Open full image of {name}">
<img src="../../{path}"{' loading="lazy"' if expanded else ''} alt="{name} · {escape(item['caption'])}"></a>
<section><strong>{label} &nbsp; / &nbsp; {escape(item['view'].upper())}</strong>
<h2>{name}</h2>
<p>{escape(location)} · {item['width_px']} × {item['height_px']}</p>
<p>{escape(item['caption'])}</p>
<footer><a href="{source}">{escape(item['title'])}</a> · {escape(item['creator'])}<br>
<a href="{escape(item['license_url'])}">{escape(item['license_name'])}</a> · Wikimedia Commons</footer>
<details><summary>Venue evidence</summary>
<p>Cricsheet {item['venue_id']} · {item['register']['matches']} recorded matches</p>
<p>{item['latitude']:.5f}, {item['longitude']:.5f}</p>
<a href="https://www.wikidata.org/wiki/{item['wikidata']}">{item['wikidata']}</a> ·
<a href="{escape(item['article'])}">Ground reference</a> · Cricinfo {item['cricinfo']}
</details></section></article>""")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src 'self' file:;style-src 'unsafe-inline';base-uri 'none'">
<title>CricIntel · Stadium review</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#edf2ef;color:#0c343a;font:16px/1.48 system-ui,sans-serif}}
header{{background:#092f36;color:white;padding:2.3rem 5%}}h1,h2,p{{margin:.3em 0}}
h1{{font:500 clamp(2em,4vw,3.35em) Georgia,serif}}header strong{{color:#f1c671}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,365px),1fr));gap:1.35rem;
 margin:2rem auto;width:92%;max-width:1560px}}article{{background:white;overflow:hidden;border-radius:.65rem}}
.photo{{display:block;background:#071f24}}img{{display:block;aspect-ratio:16/10;width:100%;object-fit:contain}}
strong{{color:#00665e;font-size:.8em;letter-spacing:.12em}}section{{padding:1.25rem}}
h2{{font-size:1.35rem;line-height:1.16}}a{{color:#066050}}footer,details,aside{{font-size:.87rem}}
footer{{border-top:1px solid #dce6e2;margin-top:1rem;padding-top:.85rem;overflow-wrap:anywhere}}
summary{{cursor:pointer;margin-top:.7rem}}aside{{margin:1rem 5% 3rem}}article:target{{outline:3px solid #008475}}
</style><header><strong>CRICINTEL &nbsp; / &nbsp; PHASE 3E &nbsp; / &nbsp; {heading}</strong>
<h1>Cricket grounds around the world</h1>
<p>{summary} · Select any photograph for the full local image.</p></header>
<main>{''.join(cards)}</main><aside>{note} Images scaled to fit without cropping.
Original credits and licences apply. Venue records from the Cricsheet Register (ODC-By 1.0) and
Wikidata contributors (CC0). Match counts describe this snapshot. Source links open externally.</aside></html>""".encode()


def run(root: Path, *, build: bool = False) -> None:
    with worker_lock(root):
        preflight(root, 16 * MIB)
        inventory, items = samples(StadiumClient(root, False))
        require(sha(encode(items)) == PILOT, "Changed stadium pilot")
        for path, raw in ((MANIFESTS / "venues.json", encode(inventory)),
                          (MANIFESTS / "samples.json", encode(items)),
                          (REPORTS / "gallery.html", gallery(items))):
            save(root, path, raw, not build)
            print(path, sha(raw))


REVIEW = "c48aeff9ca5dfe7bc589a1e62f2f999baf3fdd7083eb619a88f72ec893fdcd0a"


VIEWS = {"aerial", "ground", "exterior", "interior", "night", "panorama"}


def documents(root: Path, review: dict):
    for entry in review["responses"]:
        path = Path(entry["path"])
        require(path.parent == CACHE and path.suffix == ".json", "Unexpected venue cache")
        # Pin the whole envelope, including the request URL and retrieval timestamp.
        raw = read(root, path, 12 * MIB)
        require(raw and sha(raw) == entry["hash"], "Changed venue response")
        receipt = parse(raw)["receipt"]
        ref = dict(path=str(path), retrieved=receipt["retrieved"], sha256=receipt["sha256"])
        yield path.stem.rsplit("_", 1)[0], evidence(root, ref), ref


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
                local_path=str(MEDIA / f"{slug}_{vid}" / filename), status="reviewed")
    for field in ("article", "article_revision", "item_revision", "latitude", "longitude"):
        item[field] = profile[field]


def classify(page: dict, revisions: dict) -> tuple[str, dict]:
    pid = page.get("pageid")
    if not page.get("imageinfo"):
        return "unavailable", {}
    if pid not in revisions:
        return "no revision review", {}
    try:
        return "not selected", source(page, revisions[pid])
    except AcquisitionError as error:
        return str(error), {}


def verify_file(root: Path, pid: int, check: dict, item: dict, blocked: set) -> None:
    path = CACHE / "review" / f"view_{pid}.json"
    transfer = read_private(root, str(path), check["receipt_hash"], 65536)
    raw = read(root, Path(item.get("local_path", path.with_suffix(".jpg"))), 2 * MIB)
    portraits.check_bytes(raw, item, transfer, blocked)
    require(transfer["sha256"] == check["sha256"], "Changed reviewed photograph")
    if check["result"] == "reviewed":
        validate(raw, item)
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
        inventory, pilot = samples(StadiumClient(root, False))
        require(sha(encode(pilot)) == PILOT, "Changed approved pilot")
        for name, data in (("samples", pilot), ("venues", inventory)):
            save(root, MANIFESTS / f"{name}.json", encode(data), True)
        save(root, REPORTS / "gallery.html", gallery(pilot), True)
        review = read_private(root, str(MANIFESTS / "review.json"), REVIEW, 4 * MIB)
        data = catalogue(root, review)
        rows = venue_profiles(inventory["match_venues"] | inventory["register_only"], *data[:2], pilot)
        items, outcomes = verify_views(root, review, rows, pilot, data)
        summary = dict(all=totals(rows), bytes=sum(s["size_bytes"] for s in items),
                       licences=Counter(s["license_name"] for s in items),
                       outcomes=Counter(o["result"] for o in outcomes.values()),
                       profiles=Counter(row["status"] for row in rows.values()))
        for group in ("match_venues", "register_only"):
            summary[group] = totals({k: rows[k] for k in inventory[group]})
        history = read_private(root, f"data/reports/historical_manifest_{HISTORY[:16]}.json",
                               HISTORY, 32 * MIB)
        slices = breakdown(history["matches"], rows)
        del history
        manifest = dict(history=inventory["history"], attribution=inventory["attribution"],
                        review=REVIEW, pilot=PILOT, venues=rows, images=items, candidates=outcomes)
        backlog = {vid: dict(name=row["register"]["name"], status=row["status"],
                             placeholder="No verified stadium photograph")
                   for vid, row in rows.items() if not row["views"]}
        for path, raw in ((MANIFESTS / "stadiums.json", encode(manifest)),
                          (REPORTS / "coverage.json", encode(summary)),
                          (REPORTS / "groups.json", encode(slices)),
                          (REPORTS / "backlog.json", encode(backlog)),
                          (REPORTS / "stadiums.html", gallery(items, expanded=True))):
            save(root, path, raw, not build)
            print(path, sha(raw))
        print(encode(summary).decode().strip())
