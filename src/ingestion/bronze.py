"""Offline logical paths over the verified pilot. Never open a user-supplied path."""

import hashlib
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

from .download import Downloader
from .inventory import require
from .pilot import inspect_snapshot, path_name
from .storage import check_disk, preflight, worker_lock

REGISTERS = {
    "people": "players/players.csv",
    "names": "players/player_names.csv",
    "venues": "stadiums/stadiums.csv",
    "venue-names": "stadiums/stadium_names.csv",
}
# Reviewed WPL display aliases only. The source labels remain in the inventory.
WPL_ALIASES = {"Royal Challengers Bangalore": "rcb", "Royal Challengers Bengaluru": "rcb"}


def team_name(label: str) -> str:
    normalized = unicodedata.normalize("NFKD", label)
    require(label.isprintable() and not any(c in normalized for c in ("/", "\\", "..")),
            "Unsafe team label")
    require(all(c.isascii() or not c.isalnum() for c in normalized),
            "Team needs a reviewed display alias")
    plain_name = "".join(c for c in normalized if not unicodedata.combining(c)).lower()
    name = re.sub("[^a-z0-9]+", "_", plain_name).strip("_")
    require(0 < len(name) <= 80, "Unusable team name")
    return name


def match_path(match: dict, competition: str, aliases: dict[str, str]) -> str:
    """Use the first verified playing date, independent of the provider season label."""
    require(re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", competition)
            and len(competition) <= 64, "Invalid competition key")
    first, second = (team_name(aliases.get(team, team)) for team in match["teams"])
    day = match["dates"][0]
    match_id = match["match_id"]
    require(first != second and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day)
            and re.fullmatch(r"[1-9][0-9]{0,39}", match_id), "Ambiguous or unsafe match name")
    filename = f"{first}_vs_{second}_{day}_{match_id}.json"
    return f"data/bronze/matches/leagues/{competition}/{day[:4]}/{filename}"


def _entries(report: dict) -> dict[str, dict]:
    coverage = report["coverage"]
    require(coverage["valid"] and not coverage["rejected"]
            and not any(coverage[key]["unresolved"] for key in ("players", "participants", "venues")),
            "Inspect rejected matches or unresolved identities")
    entries = {}
    for key, name in REGISTERS.items():
        source_id = "cricsheet-" + key
        record = report["inputs"][source_id]
        entries["data/bronze/" + name] = dict(
            source_id=source_id, original=path_name(key), path=record["local_path"],
            sha256=record["sha256"], revision=record["source_revision"])

    archive = report["inputs"]["cricsheet-wpl"]
    require(archive["competition_id"] == "wpl", "Unexpected pilot competition")
    for match in coverage["matches"]:
        name = match_path(match, archive["competition_id"], WPL_ALIASES)
        member = match["member"]
        require(name not in entries, "Duplicate Bronze path")
        entries[name] = dict(
            source_id=archive["source_id"], original=member,
            path=f"data/acquisition/extracted/{archive['sha256']}/{member}",
            sha256=report["members"][member]["sha256"], revision=match["revision"])
    return entries


def _catalogue(job: Downloader, build: bool) -> dict[str, dict]:
    root = job.workspace
    inventory, report = inspect_snapshot(job)
    entries = _entries(report)
    document = dict(inventory=str(inventory.relative_to(root)), files=entries)
    payload = (json.dumps(document, sort_keys=True, indent=2) + "\n").encode()
    if build:
        preflight(root, len(payload) + 65536)

    folder = root / "data"
    for part in ("bronze", "manifests"):
        folder /= part
        if build and not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        require(not folder.is_symlink() and folder.is_dir()
                and folder.stat().st_dev == root.stat().st_dev
                and not folder.stat().st_mode & 0o077, "Missing or unsafe Bronze folder")

    # Each reconciled observation set has its own namespace, even for unchanged names.
    target = folder / (inventory.parent.name + ".json")
    if os.path.lexists(target):
        require(not target.is_symlink() and target.is_file() and target.stat().st_mode & 0o777 == 0o400
                and target.stat().st_size == len(payload) and target.read_bytes() == payload,
                "Bronze catalogue mismatch")
    else:
        require(build, "Build the Bronze catalogue first")
        check_disk(folder, len(payload) + 4096)
        with tempfile.NamedTemporaryFile(dir=folder, suffix=".part") as stage:
            stage.write(payload)
            stage.flush()
            os.fchmod(stage.fileno(), 0o400)
            os.fsync(stage.fileno())
            os.link(stage.name, target)
    return entries


def catalogue(job: Downloader, *, build: bool = False) -> dict[str, dict]:
    """List verified references. Only an explicit build can publish metadata."""
    with worker_lock(job.workspace):
        return _catalogue(job, build)


def read_dataset(job: Downloader, name: str) -> bytes:
    """Read an exact logical key from the reconstructed, verified mapping."""
    with worker_lock(job.workspace):
        entries = _catalogue(job, False)
        require(name in entries, "Unknown Bronze path")
        entry = entries[name]
        content = (job.workspace / entry["path"]).read_bytes()
        require(hashlib.sha256(content).hexdigest() == entry["sha256"], "Bronze source changed")
        return content
