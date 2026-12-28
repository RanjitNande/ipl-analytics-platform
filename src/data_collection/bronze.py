"""Offline catalogue and independent, read-only copies of the verified pilot."""

import hashlib
import json
import os
import re
import stat
import tempfile
import unicodedata
from pathlib import Path

from .download import Downloader
from .formats import MATCH_ID
from .inventory import require
from .paths import current_path, wpl_folder
from .pilot import inspect_snapshot, path_name, snapshot_key
from .storage import CHUNK, check_disk, preflight, worker_lock

REGISTERS = {
    "people": "players/players.csv",
    "names": "players/player_names.csv",
    "venues": "stadiums/stadiums.csv",
    "venue-names": "stadiums/stadium_names.csv",
}
# Reviewed WPL display aliases only. The source labels remain in the inventory.
WPL_ALIASES = {"Royal Challengers Bangalore": "rcb", "Royal Challengers Bengaluru": "rcb"}


# Exact competition labels only. Other club events use their own names under format.
LEAGUES = {
    "Indian Premier League": "ipl", "Big Bash League": "bbl", "Women's Big Bash League": "wbbl",
    "Pakistan Super League": "psl", "Caribbean Premier League": "cpl",
    "Women's Caribbean Premier League": "wcpl", "SA20": "sa20",
    "Bangladesh Premier League": "bpl", "Lanka Premier League": "lpl",
    "Women's Premier League": "wpl", "Major League Cricket": "mlc",
    "International League T20": "ilt20", "Nepal Premier League": "npl",
    "Mzansi Super League": "mzansi_super_league",
    "European T20 Premier League": "etpl", "FairBreak Invitational Tournament": "fairbreak",
    "Women's Cricket Super League": "wcsl", "Women's T20 Challenge": "wtc",
    "Women's T20 Challenge Match": "wtc",
}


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


def match_filename(match: dict, aliases: dict[str, str]) -> str:
    first, second = (team_name(aliases.get(team, team)) for team in match["teams"])
    day = match["dates"][0]
    match_id = match["match_id"]
    require(first != second and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day)
            and MATCH_ID.fullmatch(match_id), "Ambiguous or unsafe match name")
    return f"{first}_vs_{second}_{day}_{match_id}.json"


def match_path(match: dict, competition: str, aliases: dict[str, str]) -> str:
    """Use the first verified playing date, independent of the provider season label."""
    require(re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", competition)
            and len(competition) <= 64, "Invalid competition key")
    filename = match_filename(match, aliases)
    return f"data/bronze/matches/leagues/{competition}/{match['dates'][0][:4]}/{filename}"


def catalogue_entries(report: dict) -> dict[str, dict]:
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
    # Reproduce immutable, pre-migration catalogue bytes before resolving physical paths.
    folder = f"data/downloads/extracted/{wpl_folder(archive['sha256'])}"
    if archive["local_path"].startswith("data/acquisition/"):
        folder = f"data/acquisition/extracted/{archive['sha256']}"
    for match in coverage["matches"]:
        name = match_path(match, archive["competition_id"], WPL_ALIASES)
        member = match["member"]
        require(name not in entries, "Duplicate Bronze path")
        entries[name] = dict(
            source_id=archive["source_id"], original=member,
            path=f"{folder}/{member}",
            sha256=report["members"][member]["sha256"], revision=match["revision"])
    return entries


def _catalogue(job: Downloader, build: bool) -> dict[str, dict]:
    root = job.workspace
    inventory, report = inspect_snapshot(job)
    entries = catalogue_entries(report)
    inventory_key = str(inventory.relative_to(root))
    if report["inputs"]["cricsheet-wpl"]["local_path"].startswith("data/acquisition/"):
        inventory_key = f"data/acquisition/pilot/{snapshot_key(report)}/inventory.json"
    document = dict(inventory=inventory_key, files=entries)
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
    return {key: dict(row, path=current_path(row["path"])) for key, row in entries.items()}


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


def _check_folder(folder: Path, device: int) -> None:
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_dev == device
            and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "Unsafe Bronze destination directory")


def _missing_copies(root: Path, entries: dict[str, dict]) -> dict[Path, dict]:
    """Check the entire destination tree before writing, including stale revisions."""
    bronze = root / "data/bronze"
    targets = {root / name: entry for name, entry in entries.items()}
    folders = set()
    for target in targets:
        require(bronze in target.parent.parents and ".." not in target.parts, "Unsafe Bronze path")
        for parent in target.parents:
            if parent == bronze:
                break
            folders.add(parent)

    device = bronze.stat().st_dev
    # Other competitions have their own catalogue. Still check shared ancestors.
    siblings = {bronze / "matches" / part for part in
                ("international", "domestic", "leagues/the_hundred", "versions")}
    for folder in sorted(folders):
        if not os.path.lexists(folder):
            continue
        _check_folder(folder, device)
        for child in folder.iterdir():
            if child in siblings or (
                    folder == bronze / "matches/leagues" and child.name != "wpl"
                    and child.name in LEAGUES.values()):
                _check_folder(child, device)
            else:
                require(child in folders or child in targets,
                        "Unexpected Bronze file or directory. Inspect before continuing")

    missing = {}
    for target, entry in targets.items():
        if not os.path.lexists(target):
            missing[target] = entry
            continue
        info = target.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_dev == device
                and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o400,
                f"Unsafe Bronze copy: {target.name}")
        require(info.st_size == (root / entry["path"]).stat().st_size,
                f"Bronze size mismatch: {target.name}")
        with target.open("rb") as saved:
            require(hashlib.file_digest(saved, "sha256").hexdigest() == entry["sha256"],
                    f"Bronze checksum mismatch: {target.name}")
    return missing


def _publish_copy(source: Path, target: Path, digest: str, bronze: Path) -> None:
    """Link only the staged copy into place. Never link an acquisition inode."""
    check_disk(bronze, source.stat().st_size + CHUNK)
    folder = bronze
    for part in target.parent.relative_to(bronze).parts:
        folder /= part
        if not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        _check_folder(folder, bronze.stat().st_dev)
    with tempfile.NamedTemporaryFile(dir=bronze, suffix=".part") as stage:
        with source.open("rb") as original:
            while block := original.read(CHUNK):
                stage.write(block)
        stage.flush()
        os.fchmod(stage.fileno(), 0o400)
        os.fsync(stage.fileno())
        stage.seek(0)
        require(hashlib.file_digest(stage.file, "sha256").hexdigest() == digest,
                "Bronze staging checksum mismatch")
        os.link(stage.name, target)


def verify_files(job: Downloader, *, materialize: bool = False) -> int:
    """Verify physical files and optionally publish missing copies without replacement."""
    root = job.workspace
    with worker_lock(root):
        entries = _catalogue(job, False)
        missing = _missing_copies(root, entries)
        if missing:
            require(materialize, "Missing Bronze files. Run materialize")
            required = sum((root / entry["path"]).stat().st_size + CHUNK for entry in missing.values())
            preflight(root, required)
            for target, entry in missing.items():
                _publish_copy(root / entry["path"], target, entry["sha256"], root / "data/bronze")
            require(not _missing_copies(root, entries), "Incomplete Bronze publication")
        return len(entries)
