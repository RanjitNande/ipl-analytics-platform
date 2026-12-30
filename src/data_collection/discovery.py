"""Discover independent Commons leads by article identity. No image rights assumed."""

from collections import defaultdict
import re
import time
from pathlib import Path
from urllib.parse import urlencode

from .inventory import require
from .photos import commons_url, words
from .wikimedia import Busy, Client, MIB, parse, read, sha

PROFILES = "3663ae7714cc642342e9851b9757ce0af0d7d08ebe5f1b619266f4df85471832"
IMAGES = "6671f6d5df13794b07400ddf4915cadb3ee99e4386474810db0307f0d3d9da89"
ENGLISH = "https://en.wikipedia.org/w/api.php?"


def original(root: Path, path: str, digest: str) -> dict:
    raw = read(root, Path(path), 16 * MIB)
    require(raw and sha(raw) == digest, "Changed Phase 3D snapshot")
    return parse(raw)


def population(root: Path) -> dict:
    return original(root, "data/bronze/profiles/players.json", PROFILES)["profiles"]


def sitelinks(client: Client, people: dict) -> tuple[dict, list]:
    targets = {p["wikidata"]: pid for pid, p in people.items()
               if p["status"] == "linked" and p["photo_status"] == "missing"}
    require(len(targets) == sum(p["status"] == "linked" and p["photo_status"] == "missing"
                                for p in people.values()), "Duplicate article owner")
    identifiers = sorted(targets)
    evidence = []
    articles = {}
    for start in range(0, len(identifiers), 300):
        batch = identifiers[start:start + 300]
        require(all(re.fullmatch("Q[1-9][0-9]*", q) for q in batch), "Invalid Wikidata identifier")
        values = " ".join("wd:" + q for q in batch)
        query = f"""SELECT ?p ?rev ?title ?cat WHERE {{
 VALUES ?p {{ {values} }}
 ?p schema:version ?rev .
 OPTIONAL {{?article schema:about ?p; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?title .}}
 OPTIONAL {{?p wdt:P373 ?cat}}
}}"""
        url = "https://query.wikidata.org/sparql?" + urlencode(dict(format="json", query=query))
        doc, receipt = client.metadata(url, f"links_{start//300+1:02}")
        evidence.append(receipt)
        for row in doc["results"]["bindings"]:
            qid = row["p"]["value"].rsplit("/", 1)[-1]
            require(qid in batch, "Unexpected article owner")
            pid = targets[qid]
            if row["rev"]["value"] not in people[pid]["profile"]["revision"]:
                continue
            title = row.get("title", {}).get("value")
            if title and title.isprintable() and "|" not in title and len(title) <= 255:
                require(articles.setdefault(title, pid) == pid, "Article identity conflict")
    return articles, evidence


def article_files(client: Client, people: dict, articles: dict) -> tuple[dict, list]:
    leads = defaultdict(set)
    evidence = []
    titles = sorted(articles)
    for start in range(0, len(titles), 50):
        batch = titles[start:start + 50]
        options = dict(action="query", format="json", formatversion=2, prop="pageprops|images",
                       ppprop="wikibase_item", imlimit=500, titles="|".join(batch), maxlag=5)
        url = ENGLISH + urlencode(options)
        doc, receipt = client.metadata(url, f"articles_{start//50+1:03}")
        evidence.append(receipt)
        for page in doc["query"]["pages"]:
            name = page["title"]
            if name not in batch or page["ns"] != 0:
                continue
            pid = articles[name]
            if page.get("pageprops", {}).get("wikibase_item") != people[pid]["wikidata"]:
                continue
            for file in page.get("images", []):
                title = file["title"]
                if (file["ns"] == 6 and title.startswith("File:") and title.isprintable()
                        and not re.search(r"[|/\\#]", title) and len(title) <= 250
                        and title.lower().endswith((".jpg", ".jpeg", ".png"))):
                    leads[pid].add(title[5:])
    return leads, evidence


COMMONS = "https://commons.wikimedia.org/w/api.php?"
# Broad file listings and targeted category checks supplement individually linked articles.
REGIONS = ("India", "Pakistan", "Bangladesh", "Nepal", "Sri Lanka", "Australia", "England",
           "New Zealand", "South Africa", "the West Indies", "Zimbabwe", "Ireland", "Afghanistan",
           "Scotland", "the Netherlands", "the United Arab Emirates", "Oman", "Canada", "Kenya",
           "Thailand", "Uganda", "the United States", "Malaysia", "Namibia", "Hong Kong", "Singapore")
RETRY = ('"press day" cricket', '"photoshoot" cricket', '"cricket" "headshot"',
         '"cricketer" "portrait"', '"cricket" "profile picture"', '"cricket" "photo shoot"',
         'incategory:"Portraits of men" cricket', 'intitle:cricketer jersey', 'intitle:cricketer "portrait"')


def listings(client: Client) -> tuple[set, list]:
    names, evidence = set(), []
    for region in REGIONS:
        for prefix in ("Cricketers", "Women cricketers"):
            category = f"Category:{prefix} from {region}"
            options = dict(action="query", format="json", formatversion=2, list="categorymembers",
                           cmtitle=category, cmtype="file", cmlimit=500, maxlag=5)
            for _ in range(4):
                doc, ref = client.metadata(COMMONS + urlencode(options), "country", paginate=True)
                evidence.append(ref)
                names.update(p["title"][5:] for p in doc["query"]["categorymembers"] if p["ns"] == 6)
                if "continue" not in doc:
                    break
                require(set(doc["continue"]) == {"continue", "cmcontinue"}, "Unexpected continuation")
                options.update(doc["continue"])
    return names, evidence


def old_titles(root: Path) -> set:
    previous = original(root, "data/bronze/manifests/players/players_images.json",
                        "228861f4908cd6844e3ec0b2b821c2c29eb14d28604cca2542ee181188b26cd0")
    names = {r["title"] for r in previous["images"] if "title" in r}
    names.update(r["title"] for r in original(root, "data/bronze/manifests/players/images.json",
                                             IMAGES)["images"] if "title" in r)
    return names


def get_files(client: Client, titles: set[str], name: str) -> tuple[dict, list]:
    pages, refs = {}, []
    queue = sorted(t for t in titles if t.isprintable() and not re.search(r"[|/\\#]", t)
                   and 0 < len(t) <= 250 and t.lower().endswith((".jpg", ".jpeg", ".png")))
    while queue:
        size = min(25, len(queue))
        while len(commons_url(queue[:size])) > 6600:
            require(size > 1, "Oversized Commons query")
            size //= 2
        batch, queue = queue[:size], queue[size:]
        url = commons_url(batch).replace("iiurlwidth=500", "iiurlwidth=960")
        if name == "regional_files":
            url = url.replace("imageinfo%7Cinfo", "imageinfo%7Cinfo%7Cglobalusage") + "&gulimit=100"
        doc, ref = client.metadata(url, name, paginate=name == "regional_files")
        refs.append(ref)
        for page in doc["query"]["pages"]:
            title = page["title"][5:]
            if title in batch and page["ns"] == 6:
                require(title not in pages, "Duplicate Commons result")
                pages[title] = dict(page, evidence=ref)
    return pages, refs


def retry_searches(client: Client, terms: tuple[str, ...]) -> tuple[set, list, list]:
    """Replay successes. Retry only busy queries, never interpret an outage as zero hits."""
    names, evidence, pending = set(), [], []
    require(len(set(terms)) == len(terms) and set(terms) <= set(RETRY), "Unexpected search")
    for term in terms:
        options = dict(action="query", format="json", list="search", srsearch=term + " filetype:bitmap",
                       srnamespace=6, srlimit=50, srprop="", maxlag=5)
        url = COMMONS + urlencode(options)
        for attempt in range(2):
            try:
                doc, ref = client.metadata(url, "retry", paginate=True)
            except Busy:
                if attempt == 0:
                    time.sleep(6)
                    continue
                pending.append(term)
                break
            names.update(x["title"][5:] for x in doc["query"]["search"] if x["ns"] == 6)
            evidence.append(ref)
            break
    return names, evidence, pending


def prior_candidates(root: Path, profile: dict, assets: list) -> list:
    """Reconcile the original eligibility queue separately from the final portrait inventory."""
    from .portraits import EXCLUDED, REMOVED, REVIEW, pinned, response

    old = original(root, "data/bronze/manifests/players/players_images.json",
                   "228861f4908cd6844e3ec0b2b821c2c29eb14d28604cca2542ee181188b26cd0")
    removed = {r["candidate"]["page_id"] for r in pinned(root, "removed.json", REMOVED)["receipts"]}
    rejected = {r["page_id"] for r in pinned(root, "review_exclusions.json", EXCLUDED)["removed"]}
    rejected.update(d["record"]["source"]["page_id"]
                    for d in pinned(root, "visual_review.json", REVIEW)["decisions"] if not d["accepted"])
    active = {(a["player_id"], a["page_id"]) for a in assets if a["status"] == "available"}
    sizes = {}
    for ref in old["sources"]:
        if Path(ref["path"]).name.startswith("commons_"):
            for page in response(root, ref)["query"]["pages"]:
                if page.get("imageinfo"):
                    info = page["imageinfo"][0]
                    sizes[page["pageid"]] = info["width"], info["height"]
    results = []
    for row in old["images"]:
        if not row.get("attribution_text"):
            continue
        pid, key = row["player_id"], row["page_id"]
        width, height = sizes[key]
        if (pid, key) in active:
            reason = "retained"
        elif key in removed:
            reason = "deleted"
        elif key in rejected:
            reason = "visual_rejection"
        elif row["status"] == "failed":
            reason = "invalid_binary"
        elif width < 600 or height < 800:
            reason = "low_resolution"
        elif profile[pid]["status"] != "linked":
            reason = "identity_hold"
        else:
            reason = "unconfirmed_portrait_or_kit"
        results.append(dict(player_id=pid, page_id=key, title=row["title"], width=width, height=height,
                            previous=row.get("previous_status", row["status"]), outcome=reason,
                            evidence=row["evidence"], deleted_rendition=key in removed))
    require(len(results) == len({r["page_id"] for r in results}) == 768, "Changed discovery queue")
    return results


def regional_leads(people: dict, titles: set) -> dict:
    """Generate leads only. A title can never authorise an assignment."""
    labels = defaultdict(set)
    for pid, person in people.items():
        if person["photo_status"] != "missing":
            continue
        for name in [person["register_name"], person["unique_name"],
                     *person.get("profile", {}).get("name", [])]:
            label = words(name.split(" (")[0])
            if len(label.replace(" ", "")) >= 6:
                labels[label].add(pid)
    matches = defaultdict(set)
    for title in sorted(titles):
        tokens = words(title.rsplit(".", 1)[0]).split()
        for start in range(len(tokens)):
            for length in range(1, min(len(tokens) - start, 6) + 1):
                key = " ".join(tokens[start:start + length])
                if key in labels:
                    matches[title].update(labels[key])
    return matches
