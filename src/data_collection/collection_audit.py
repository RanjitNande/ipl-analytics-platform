"""Read-only checks across the frozen history, player and stadium releases."""

from collections import Counter
from pathlib import Path

from . import discovery, jerseys, photos, players, stadiums, venue_coverage
from .competitions import read_private
from .inventory import require
from .portraits import preview_path
from .storage import preflight, worker_lock
from .wikimedia import MANIFESTS, MIB, encode, read, sha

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
    return dict(match_venues=venue_coverage.totals({vid: venues[vid] for vid in matches}),
                all=venue_coverage.totals(venues))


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
    jerseys.check_duplicates(portraits)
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


def run(root: Path) -> dict:
    with worker_lock(root):
        preflight(root, 32 * MIB)
        history = read_private(root, f"data/reports/historical_manifest_{players.HISTORY[:16]}.json",
                               players.HISTORY, 32 * MIB)
        portraits = read_private(root, str(MANIFESTS / "portraits_current.json"), PORTRAITS, 2 * MIB)
        grounds = read_private(root, str(stadiums.MANIFESTS / "stadiums.json"), STADIUMS, 2 * MIB)
        require(grounds["history"] == players.HISTORY, "Different venue snapshot")
        check_people(discovery.population(root), history["readiness"]["people"], portraits)
        matches = Counter(m["venue_id"] for m in history["matches"].values())
        counts = check_venues(grounds["venues"], grounds["images"], matches)
        digest = check_media(root, portraits["images"], grounds["images"])
        require(digest == PREVIEWS, "Preview output changed. Review decoder and evidence")
        return dict(levels=history["levels"], totals=history["readiness"]["totals"], venues=counts,
                    portraits=len(portraits["images"]), missing=len(portraits["missing"]),
                    preview_sha256=digest)
