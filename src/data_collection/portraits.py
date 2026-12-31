"""Store only private, reviewed portrait candidates. Bind final decisions to exact bytes."""

import hashlib
import re
from pathlib import Path

from common.security import MIB, encode, parse, require, sha
from data_collection.photos import decode, license_url, media_url, metadata, words
from data_collection.wikimedia import Client, MANIFESTS, PHOTOS, THUMBS, read, save


LEGACY_THUMBS = Path("data/silver/images/players")


def source(person: dict, page: dict, evidence: dict) -> dict:
    """Check the exact Commons revision again, including non-P18 club photographs."""
    require(person["status"] == "linked" and person["matched_by"] and
            re.fullmatch("[a-f0-9]{8}", person["player_id"]), "Unresolved player")
    require(page.get("ns") == 6 and page.get("imagerepository") == "local"
            and page.get("lastrevid") and page["title"].startswith("File:")
            and len(page.get("imageinfo", ())) == 1, "Incomplete Commons record")
    title = page["title"][5:]
    info = page["imageinfo"][0]
    grant = metadata(info, "LicenseShortName")
    link = license_url(grant, metadata(info, "LicenseUrl"))
    author = metadata(info, "Artist")
    credit = metadata(info, "Attribution")
    require(link and author and metadata(info, "Credit") and not metadata(info, "Restrictions")
            and metadata(info, "NonFree").lower() in ("", "false", "0")
            and not re.search("deletion|copyright violation|permission pending|unidentified "
                              "(men|women|people|person)|disputed|no permission",
                              metadata(info, "Categories"), re.I), "Unclear file permission or subject")
    year = person["profile"].get("year", [])
    date = metadata(info, "DateTimeOriginal")
    captured = re.match(r"(?:[0-9]{1,2} [A-Za-z]+ )?([12][0-9]{3})\b", date)
    require(captured and len(year) == 1 and int(captured[1]) - int(year[0]) >= 19,
            "Age at capture unconfirmed")
    original = media_url(info["url"], title, False)
    resized = info["width"] > info["thumbwidth"]
    width, height = ((info["thumbwidth"], info["thumbheight"]) if resized
                     else (info["width"], info["height"]))
    require(info["mime"] in ("image/jpeg", "image/png") and 600 <= width <= 1280
            and height >= 800 and width * height <= 2_000_000
            and (resized or info["size"] <= 2 * MIB), "Unsupported portrait size or format")
    url = media_url(info["thumburl"], title, True, width) if resized else original
    page_url = "https://commons.wikimedia.org/?curid=" + str(page["pageid"])
    attribution = f"{title} — {author} · {page_url} · {grant} {link}"
    if credit:
        attribution += " · " + credit
    attribution += " · Resized and framed 3:4 under the same licence"
    return dict(player_id=person["player_id"], wikidata=person["wikidata"], title=title,
                category="player", source="Wikimedia Commons", page_id=page["pageid"],
                source_page_url=page_url, page_revision=page["lastrevid"], evidence=evidence,
                original_image_url=original, original_size=info["size"], original_sha1=info["sha1"],
                file_revision=info["timestamp"], creator=author, license_url=link, license_name=grant,
                copyright_holder=metadata(info, "Copyright") or None, attribution_text=attribution,
                mime_type=info["mime"], width_px=width, height_px=height, url=url)


def filename(person: dict, item: dict) -> str:
    stem = words(person["profile"]["name"][0]).replace(" ", "_")[:72].rstrip("_")
    require(stem and item["player_id"] == person["player_id"]
            and re.fullmatch("[a-f0-9]{8}", item["player_id"]), "Invalid portrait name")
    return stem + "_" + item["player_id"] + (".jpg" if item["mime_type"] == "image/jpeg" else ".png")


def check_bytes(raw: bytes, item: dict, transfer: dict, blocked: set[str]) -> None:
    require(raw and len(raw) <= 2 * MIB and transfer["url"] == item["url"]
            and transfer["file_size"] == len(raw) and transfer["content_type"] == item["mime_type"]
            and sha(raw) == transfer["sha256"] and transfer["sha256"] not in blocked,
            "Portrait changed, excluded or duplicated")
    if item["url"] == item["original_image_url"]:
        # Commons supplies SHA-1 for originals. Always keep independent SHA-256 too.
        require(len(raw) == item["original_size"] and
                hashlib.sha1(raw).hexdigest() == item["original_sha1"], "Source revision changed")


def collect(client: Client, person: dict, page: dict, evidence: dict, blocked: set[str]) -> dict:
    """One screened candidate. Save a receipt last. Never assign a photo on download."""
    item = source(person, page, evidence)
    name = filename(person, item)
    path = PHOTOS / name
    receipt = MANIFESTS / "candidates" / (path.stem + ".json")
    prior = read(client.root, receipt, 128 * 1024)
    if prior:
        record = parse(prior)
        require(record["source"] == item, "Changed candidate evidence")
        raw = read(client.root, path, 2 * MIB)
        transfer = record["transfer"]
        client.hits += 1
    else:
        raw, transfer = client.request(item["url"], True)
    check_bytes(raw, item, transfer, blocked)
    decode(raw, item)
    record = dict(source=item, transfer=transfer, local_path=str(path))
    save(client.root, path, raw, bool(prior))
    save(client.root, receipt, encode(record), bool(prior))
    return record

# Only these local evidence sets have been reviewed. A cache hit is never an approval.
SAMPLES = "046169754249836fd69be8f4e4cec0489b2951c083d006b70f3f6399268fc42f"
REVIEW = "d23c640c206a1de9f08642f89d52329f098b9b6478bc48617228723529b56a59"
REMOVED = "e31db8d51cd3ea273c5ca6c60c0fe0881023e397d57d3cac691190432f365cd5"
JERSEYS = "7b65188b1b690e3c8ec9f330a6b20c573e326130ff1927b2fb3fb8b997252cc2"
EXCLUDED = "fb0870e3b37436cb5799c2f23fef249eacf29842f3adbfb46264d180708e4cf7"
TEAMS = "b4ad46140dc243e52cb11a1b7e85c99becb6fce34b4afbd8194f0fec8acdd524"
# Percent zoom and vertical offset of the three tighter crops in the approved gallery.
FRAMES = {"3051fcc6": (150, 37), "948beb1f": (124, 74), "8d1ade08": (148, 61)}


def pinned(root: Path, name: str, digest: str) -> dict:
    raw = read(root, MANIFESTS / name, 4 * MIB)
    require(raw and sha(raw) == digest, "Missing or changed portrait review")
    return parse(raw)


def additional_paths(root: Path, field: str) -> set[str]:
    """Allow only exact reviewed files alongside the older 25-photo snapshot."""
    raw = read(root, MANIFESTS / "jerseys.json", 4 * MIB)
    if raw is None:
        return set()
    require(sha(raw) == JERSEYS, "Changed jersey review")
    paths = set()
    for row in parse(raw)["decisions"]:
        if row["status"] == "approved":
            data = read(root, Path(row[field]), 2 * MIB)
            digest = row["transfer"]["sha256"] if field == "local_path" else row["thumbnail_sha256"]
            require(data and sha(data) == digest, "Missing or changed additional portrait")
            paths.add(row[field])
    return paths


def response(root: Path, evidence: dict) -> dict:
    path = Path(evidence["path"])
    require(path.parent == Path("data/downloads/players"), "Invalid photo evidence path")
    raw = read(root, path, 12 * MIB)
    require(raw, "Missing portrait evidence")
    cached = parse(raw)
    body = cached["body"].encode()
    require(sha(body) == evidence["sha256"] == cached["receipt"]["sha256"]
            and len(body) == cached["receipt"]["file_size"], "Photo response mismatch")
    return parse(body)


def corroborate(root: Path, person: dict, page: dict, team: list, matches: dict, links: list) -> None:
    """Additional subjects outside P18 need independent team evidence and visual review."""
    mid, side = team
    match = matches[mid]
    raw = read(root, Path(match["path"]), 16 * MIB)
    require(raw and sha(raw) == match["sha256"], "Changed roster evidence")
    info = parse(raw)["info"]
    pid = person["player_id"]
    require(pid in {info["registry"]["people"][n] for n in info["players"][side]}
            and not any(hold[0] == mid for hold in person["holds"]), "Unconfirmed team membership")
    rows = [b for b in links if b["p"]["value"].rsplit("/", 1)[-1] == person["wikidata"]
            and b["rev"]["value"] in person["profile"]["revision"]]
    require(rows, "Missing independent identity evidence")
    articles = {b["article"]["value"].split("/")[-1] for b in rows}
    linked = any(a["wiki"] == "en.wikipedia.org" and a["title"] in articles
                 for a in page.get("globalusage", []))
    data = page["imageinfo"][0]
    description = metadata(data, "ImageDescription")
    club = any(side in b.get("club", {}).get("value", "") for b in rows)
    same_session = (side == "Mizoram" and metadata(data, "Artist") == "G.Lalbiakvela"
                    and metadata(data, "DateTimeOriginal").startswith("2021-08-24")
                    and description in person["profile"]["name"])
    require(linked or (club and side in description) or same_session, "Unconfirmed club photo")


def release(root: Path, people: dict, matches: dict, verify: bool) -> tuple[list, set]:
    samples = pinned(root, "portraits.json", SAMPLES)
    review = pinned(root, "visual_review.json", REVIEW)
    removed = pinned(root, "removed.json", REMOVED)["receipts"]
    rejected = pinned(root, "review_exclusions.json", EXCLUDED)["removed"]
    blocked = {r["transfer"]["sha256"] for r in removed + rejected}
    excluded_pages = {r["candidate"]["page_id"] for r in removed} | {r["page_id"] for r in rejected}
    require(len(removed) == 505, "Incomplete removal evidence")
    links = response(root, dict(path="data/downloads/players/portrait_teams_bf5e83b673d1.json",
                                sha256=TEAMS))["results"]["bindings"]
    decisions = []
    for row in samples["images"]:
        note = samples["notes"].get(row["player_id"], "Register ID, Wikidata P18 and Commons credit")
        decisions.append((row, row, note, None))
    for entry in review["decisions"]:
        record = entry["record"]
        if not entry["accepted"]:
            blocked.add(record["transfer"]["sha256"])
            excluded_pages.add(record["source"]["page_id"])
            continue
        decisions.append((record["source"], record, entry["note"], entry["team"]))

    pages, published, owners = {}, [], set()
    for expected, record, note, team in decisions:
        pid = expected["player_id"]
        person = people[pid]
        require(pid not in owners and person["group"] == "roster" and person["status"] == "linked"
                and person["wikidata"] == expected["wikidata"], "Unconfirmed or repeated portrait")
        evidence = expected["evidence"]
        key = evidence["sha256"]
        if key not in pages:
            pages[key] = {p["pageid"]: p for p in response(root, evidence)["query"]["pages"]}
        page = pages[key][expected["page_id"]]
        item = source(person, page, evidence)
        for field in ("title", "page_revision", "file_revision", "original_sha1",
                      "license_url", "license_name", "creator", "width_px", "height_px"):
            require(item[field] == expected[field], "Changed subject or file rights")
        if team:
            corroborate(root, person, page, team, matches, links)
        else:
            require(item["title"] in person["profile"].get("photo", []), "P18 mismatch")
        sample = "register_evidence" in expected
        require(sample or item["page_id"] not in excluded_pages, "Removed photograph")
        name = filename(person, item)
        path = (PHOTOS / "review" if sample else PHOTOS) / name
        require(str(path) == record["local_path"], "Unexpected portrait path")
        raw = read(root, path, 2 * MIB)
        transfer = record["transfer"]
        check_bytes(raw, item, transfer, blocked)
        digest = transfer["sha256"]
        blocked.add(digest)
        owners.add(pid)
        published.append(finish(root, item, path, raw, transfer, FRAMES.get(pid, (100, 0)),
                                note, team, SAMPLES if sample else REVIEW, verify))
    return published, excluded_pages


def preview_path(original: Path) -> Path:
    """Keep the readable Bronze stem for each player preview."""
    require(original.is_relative_to(PHOTOS) and ".." not in original.parts, "Invalid portrait path")
    return THUMBS / (original.stem + ".jpg")


def finish(root: Path, item: dict, path: Path, raw: bytes, transfer: dict,
           frame: tuple[int, int], note: str, team: list | None, review: str, verify: bool) -> dict:
    """Create or verify the reviewed display crop without changing the original."""
    thumb = preview_path(path)
    if not verify:
        require(read(root, LEGACY_THUMBS / thumb.name, MIB) is None,
                "Move the existing preview with scripts/process.py bronze previews before rebuilding")
    digest = transfer["sha256"]
    item["frame"] = frame
    small = decode(raw, item)
    save(root, thumb, small, verify)
    item.update(status="available", is_primary=True, match_confidence="verified",
                subject_evidence=note, team_evidence=team, visual_review=review,
                local_path=str(path), thumbnail_path=str(thumb), thumbnail_sha256=sha(small),
                thumbnail_bytes=len(small), size_bytes=len(raw), sha256=digest, image_id=digest,
                attempts=transfer["attempts"], retrieved_at_utc=transfer["retrieved"])
    return item


def gallery(people: dict, accepted: list, stats: dict) -> bytes:
    """Private static review page. Only user-selected credit links can leave the checkout."""
    from html import escape

    cards = []
    for row in sorted(accepted, key=lambda item: item["local_path"].split("/")[-1]):
        person = people[row["player_id"]]
        name = escape(person["profile"]["name"][0])
        original = Path(row["local_path"])
        preview = preview_path(original)
        require(row["thumbnail_path"] == str(preview), "Unexpected portrait preview")
        path = escape(str(original.relative_to("data")))
        small = escape(str(preview.relative_to("data")))
        cards.append(f"""<article>
<a class="frame" href="../../{path}"><img src="../../{small}" alt="{name}"></a>
<h2>{name}</h2><small>{row['player_id']} · {row['width_px']} × {row['height_px']} px</small>
<p><a href="{escape(row['source_page_url'])}">{escape(row['title'])}</a><br>
{escape(row['creator'])}<br><a href="{escape(row['license_url'])}">{escape(row['license_name'])}</a></p>
</article>""")
    tables = []
    for title, dimension in (("Wikidata citizenship", "citizenship"), ("Wikidata gender", "gender"),
                             ("Cricket category", "category")):
        lines = []
        for key, group in sorted(stats[dimension].items()):
            lines.append(f"<tr><th>{escape(key)}</th><td>{group['total']}</td><td>{group['linked']}</td>"
                         f"<td>{group['photographed']}</td><td>{group['missing']}</td>"
                         f"<td>{group['percent']}%</td></tr>")
        tables.append(f"""<details><summary>{title}</summary><table><thead><tr>
<th>{title}</th><th>Players</th><th>Linked</th><th>Portraits</th><th>Missing</th><th>Coverage</th>
</tr></thead><tbody>{''.join(lines)}</tbody></table></details>""")
    roster = stats["roster"]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src 'self' file:;style-src 'unsafe-inline';base-uri 'none'">
<title>CricIntel · Player portraits</title>
<style>
body{{margin:2rem auto;width:94%;max-width:1400px;background:#f5f8f8;color:#083334;font:16px/1.4 system-ui}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:1.5rem;margin-top:2rem}}
.frame{{display:block;overflow:hidden}}img{{display:block;width:100%;aspect-ratio:3/4;object-fit:cover;object-position:50% 0}}
h2{{font-size:1.15rem;margin:.5rem 0 0}}a{{color:#036359}}article{{overflow-wrap:anywhere}}
details{{overflow:auto}}summary{{cursor:pointer;padding:.4rem 0;font-weight:bold}}
td,th{{text-align:right;padding:.3rem .7rem;border-bottom:1px solid #d4e2df}}th:first-child{{text-align:left}}
</style><header><strong>CRICINTEL &nbsp; / &nbsp; PRIVATE PLAYER INVENTORY</strong>
<h1>{roster['photographed']:,} jersey portraits · {roster['total']:,} roster players</h1>
<p>{roster['linked']:,} linked profiles · {roster['missing']:,} placeholders · {roster['percent']}% photo coverage</p>
<p>Cricsheet Register (ODC-By 1.0) · Wikidata contributors (CC0) · Wikimedia Commons.
Each view is resized and framed 3:4 under the indicated licence. Select the portrait to inspect the source file.</p>
<p>Citizenship can overlap and differs from team representation. Cricket categories can overlap.
Missing source values remain unknown.</p></header>{''.join(tables)}<main>{''.join(cards)}</main></html>""".encode()
