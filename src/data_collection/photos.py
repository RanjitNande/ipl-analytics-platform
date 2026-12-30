"""Review Commons evidence before requesting a player's photo."""

import re
import subprocess
import unicodedata
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote, urlencode, urlsplit

from .inventory import require
from .sources import ROOT, AcquisitionError
from .wikimedia import MIB, Client, endpoint


def commons_url(titles: list[str]) -> str:
    require(0 < len(titles) <= 25 and all(t.isprintable() and "|" not in t for t in titles),
            "Unsafe file title")
    query = dict(action="query", prop="imageinfo|info", format="json", formatversion=2,
                 titles="|".join("File:" + t for t in titles), iilimit=1, iiurlwidth=500,
                 iiprop="url|extmetadata|size|mime|timestamp|sha1", iiextmetadatalanguage="en",
                 maxlag=5)
    return "https://commons.wikimedia.org/w/api.php?" + urlencode(query)


def files(client: Client, players: dict) -> tuple[dict, list]:
    titles = sorted({title for p in players.values() for title in p.get("profile", {}).get("photo", [])})
    pages, receipts = {}, []
    while titles:
        size = min(25, len(titles))
        while len(commons_url(titles[:size])) > 6800:
            size //= 2
        batch, titles = titles[:size], titles[size:]
        doc, receipt = client.metadata(commons_url(batch), "commons")
        query = doc["query"]
        mapping = {n["from"]: n["to"] for n in query.get("normalized", [])}
        by_title = {page["title"]: page for page in query["pages"]}
        for title in batch:
            name = "File:" + title
            page = by_title.get(mapping.get(name, name), {})
            pages[title] = dict(page, evidence=receipt["path"])
        receipts.append(receipt)
    return pages, receipts


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def metadata(info: dict, key: str) -> str:
    parser = Text()
    parser.feed(info["extmetadata"].get(key, {}).get("value", ""))
    parser.close()
    return " ".join(" ".join(parser.parts).split())


def words(label: str) -> str:
    plain = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall("[a-z0-9]+", plain))


def license_url(label: str, link: str) -> str | None:
    """Only exact, machine-readable open grants. Hold custom and ambiguous terms."""
    cc = re.fullmatch(r"CC (BY|BY-SA) (1\.0|2\.0|2\.5|3\.0|4\.0)", label)
    if cc:
        path = f"/licenses/{cc[1].lower()}/{cc[2]}"
    elif label == "CC0":
        path = "/publicdomain/zero/1.0"
    else:
        return None
    if re.fullmatch(r"https?://creativecommons\.org" + re.escape(path) + r"(?:/deed\.en)?/?", link):
        return "https://creativecommons.org" + path + "/"
    return None


def media_url(url: str, title: str, thumb: bool, width: int = 500) -> str:
    url = url.split("?")[0]
    endpoint(url, True)
    parts = unquote(urlsplit(url).path).split("/")
    expected = title.replace(" ", "_")
    require(("thumb" in parts[:4]) == thumb and parts[-2 if thumb else -1] == expected
            and (not thumb or parts[-1] == f"{width}px-" + expected), "Mismatched Commons filename")
    return url


def rights_issue(info: dict, link: str | None, creator: str, revision: int | None) -> str | None:
    """Check permission independently of subject, file size and thumbnail availability."""
    if not link or not creator or not metadata(info, "Credit") or not revision:
        return "unverified licence or credit"
    if metadata(info, "Restrictions") or metadata(info, "NonFree").lower() in ("true", "1"):
        return "additional rights review"
    categories = metadata(info, "Categories")
    if re.search("deletion|copyright violation|permission pending|unidentified (people|person)|disputed|no permission",
                 categories, re.I):
        return "Commons warning"
    return None


def decision(player: dict, title: str, page: dict, shared: bool) -> dict:
    item = dict(player_id=player["player_id"], title=title, evidence=page["evidence"],
                status="review", reason="missing or changed file", category="player")
    if (page.get("ns") != 6 or page.get("imagerepository") != "local"
            or page.get("title") != "File:" + title or not page.get("imageinfo")):
        return item
    info = page["imageinfo"][0]
    profile = player["profile"]
    name = profile.get("name", [""])[0]
    creator, credit = metadata(info, "Artist"), metadata(info, "Attribution")
    grant = metadata(info, "LicenseShortName")
    link = license_url(grant, metadata(info, "LicenseUrl"))
    item.update(page_id=page["pageid"], page_revision=page.get("lastrevid"),
                source="Wikimedia Commons", source_page_url="https://commons.wikimedia.org/?curid=" +
                str(page["pageid"]), file_revision=info["timestamp"], original_sha1=info["sha1"],
                license_name=grant, license_url=link, creator=creator or None,
                copyright_holder=metadata(info, "Copyright") or None, wikidata=player["wikidata"])
    issue = rights_issue(info, link, creator, item["page_revision"])
    if issue:
        return dict(item, status="restricted", reason=issue)
    categories = metadata(info, "Categories")
    description = metadata(info, "ImageDescription")
    label = words(name.split(" (")[0])
    # P18 and Register IDs are required upstream. Also require subject evidence on Commons.
    aliases = [words(c.split(" (")[0]) for c in categories.split("|")]
    description_words = " " + words(description) + " "
    register = words(player["register_name"]).split()
    tokens = label.split()
    if (shared or len(tokens) < 2 or not register or not set(register).intersection(tokens)
            or (label not in aliases and " " + label + " " not in description_words)
            or re.search(r"\b(group|team photo|collage|montage|and|with|left to right|signature|drawing|statue)\b| & ",
                         (title + " " + description).lower())):
        return dict(item, reason="ambiguous subject")
    years = profile.get("year", [])
    captured = metadata(info, "DateTimeOriginal")
    if (len(years) != 1 or not re.fullmatch("[12][0-9]{3}", years[0])
            or not re.match("[12][0-9]{3}", captured)
            or int(captured[:4]) - int(years[0]) < 19):
        return dict(item, reason="age at capture unconfirmed")
    mime = info["mime"]
    if mime not in ("image/jpeg", "image/png") or not title.lower().endswith((".jpg", ".jpeg", ".png")):
        return dict(item, reason="unsupported format")
    thumb = info["width"] > 500
    width, height = (info["thumbwidth"], info["thumbheight"]) if thumb else (info["width"], info["height"])
    if (not 64 <= width <= 500 or not 64 <= height <= 4000
            or width * height > 2_000_000 or (not thumb and info["size"] > 2 * MIB)):
        return dict(item, reason="rendition size")
    try:
        original = media_url(info["url"], title, False)
        url = media_url(info["thumburl"], title, True) if thumb else original
    except AcquisitionError:
        return dict(item, reason="unverified URL")
    attribution = f"{title} — {credit or creator} · {item['source_page_url']} · {grant} {link}"
    if credit and creator not in credit:
        attribution += " · " + creator
    attribution += " · Resized versions and thumbnails under the same terms"
    return dict(item, status="permitted", reason=None, original_image_url=original, url=url,
                original_size=info["size"], resized=thumb, mime_type=mime, width_px=width,
                height_px=height, attribution_text=attribution, match_confidence="verified",
                subject_evidence="Register external ID, Wikidata P18 and Commons category or description")


def _decode(raw: bytes, item: dict, fingerprint: bool) -> bytes:
    """Keep system Pillow outside the pinned project interpreter. No package installs."""
    kind = {"image/jpeg": "JPEG", "image/png": "PNG"}[item["mime_type"]]
    try:
        result = subprocess.run(["/usr/bin/python3", "-I", "-B", str(ROOT / "scripts/check_photo.py"),
                                 kind, str(item["width_px"]), str(item["height_px"]),
                                 *(["--dhash"] if fingerprint else map(str, item.get("frame", ())))],
                                input=raw, capture_output=True, timeout=8, env={"LANG": "C.UTF-8"})
    except subprocess.TimeoutExpired as error:
        raise ValueError("Image decoder timeout") from error
    valid = len(result.stdout) == 8 if fingerprint else result.stdout.startswith(b"\xff\xd8")
    if result.returncode or not valid:
        raise ValueError("Image failed full decode")
    return result.stdout


def decode(raw: bytes, item: dict) -> bytes:
    return _decode(raw, item, False)


def difference_hash(raw: bytes, item: dict) -> int:
    """A 64-bit similarity hint. Never infer player identity from it."""
    return int.from_bytes(_decode(raw, item, True), "big")


def review(players: dict, pages: dict) -> list[dict]:
    counts = Counter(t for p in players.values() for t in p.get("profile", {}).get("photo", []))
    result = []
    for pid, player in sorted(players.items()):
        titles = player.get("profile", {}).get("photo", [])
        for title in titles:
            result.append(decision(player, title, pages[title], counts[title] > 1))
        if not titles:
            result.append(dict(player_id=pid, status="missing" if player["status"] == "linked" else "unresolved"))
    return result
