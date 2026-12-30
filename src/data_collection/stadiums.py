"""Register evidence, Commons validation and the immutable twelve-view stadium pilot."""

import csv
import io
import re
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from urllib.parse import unquote

from . import photos, portraits
from .competitions import read_private
from .inventory import require
from .players import HISTORY
from .storage import preflight, worker_lock
from .wikimedia import Client, MIB, encode, parse, read, save, sha

CACHE = Path("data/downloads/stadiums")
MEDIA = Path("data/bronze/images/stadiums")
MANIFESTS = Path("data/bronze/manifests/stadiums")
REPORTS = Path("data/reports/stadiums")
SELECTION = "4effef146c5c9406b93b57de5bd7461110581059585cf941810e35e69a12fa6a"


class StadiumClient(Client):
    cache = CACHE


def register(root: Path) -> tuple[dict, dict]:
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


def profile(sample: dict, venue: dict, article: dict, locations: list, page: dict) -> dict:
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
    venues, others = register(root)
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
        item.update(profile(sample, venues[vid], by_item[sample["wikidata"]],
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
