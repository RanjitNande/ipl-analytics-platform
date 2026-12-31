"""Enforce local resource limits, resolve paths and publish immutable files."""

import fcntl
import hashlib
import os
import re
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from common.security import AcquisitionError, _check_folder, require


GIB = 1024**3
CHUNK = 64 * 1024
RESERVE = 20 * GIB
BUDGET = 55 * GIB


@contextmanager
def worker_lock(workspace: Path, *, migrating: bool = False) -> Iterator[None]:
    """One nonblocking Linux lock on the checkout inode, including preflight."""
    fd = os.open(workspace, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise AcquisitionError("Acquisition workspace busy") from None
        if not migrating and os.path.lexists(workspace / "data/.moving"):
            raise AcquisitionError("Finish or roll back the data move first")
        yield
    finally:
        os.close(fd)


def check_disk(path: Path, required: int) -> None:
    if shutil.disk_usage(path).free < RESERVE + required:
        raise AcquisitionError("Insufficient disk space above reserve")


def available_memory() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0


def preflight(workspace: Path, required: int) -> int:
    # Editors and Git can retire temporary entries between listing and lstat.
    # Retry the entire accounting pass, never exclude a disappearing path.
    for _ in range(3):
        try:
            return _measure(workspace, required)
        except FileNotFoundError:
            continue
    raise AcquisitionError("Workspace changed during storage check")


def _measure(workspace: Path, required: int) -> int:
    if available_memory() < 2 * GIB + GIB // 2:
        raise AcquisitionError("Insufficient memory for one worker above reserve")
    check_disk(workspace, required)

    # Conservatively count even the existing environment and Git checkout.
    def fail(error: OSError) -> None:
        raise error

    used = 0
    for directory, _, names in os.walk(workspace, onerror=fail):
        used += os.stat(directory).st_blocks * 512
        for name in names:
            used += os.lstat(os.path.join(directory, name)).st_blocks * 512
        if used + required > BUDGET:
            raise AcquisitionError("Project storage budget exceeded")
    return BUDGET - used - required


def private_folder(workspace: Path, name: str, *, create: bool = True, wikidata: bool = False) -> Path:
    """Only called with fixed internal folder names, never a provider filename."""
    if name not in {"objects", "manifests", "extracted", "pilot"}:
        raise AcquisitionError("Invalid storage directory")
    path = workspace.resolve(strict=True)
    device = path.stat().st_dev
    provider = ("wikidata",) if wikidata else ()
    for part in ("data", "downloads", *provider, name):
        path = path / part
        if create and not os.path.lexists(path):
            path.mkdir(mode=0o700)
        if path.is_symlink() or not path.is_dir() or path.stat().st_dev != device:
            raise AcquisitionError("Unsafe downloads directory")
    return path


def sync(folder: Path) -> None:
    fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _publish(path: Path, raw: bytes, digest: str, bronze: Path, verify: bool) -> None:
    """Atomic create only. Never trust stored catalogue paths or replace another file."""
    folder = bronze
    for part in path.parent.relative_to(bronze).parts:
        require(part not in ("", ".", ".."), "Unsafe history path")
        folder /= part
        if not verify and not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        _check_folder(folder, bronze.stat().st_dev)
    if not os.path.lexists(path):
        require(not verify, "Missing history file")
        check_disk(bronze, len(raw) + CHUNK)
        with tempfile.NamedTemporaryFile(dir=bronze, suffix=".part") as stage:
            stage.write(raw)
            stage.flush()
            os.fchmod(stage.fileno(), 0o400)
            os.fsync(stage.fileno())
            stage.seek(0)
            require(hashlib.file_digest(stage.file, "sha256").hexdigest() == digest,
                    "History staging checksum mismatch")
            os.link(stage.name, path)
    require(not path.is_symlink() and path.is_file(), "Unsafe history file")
    info = path.stat()
    require(info.st_nlink == 1 and info.st_uid == os.getuid() and info.st_mode & 0o777 == 0o400
            and info.st_size == len(raw) and info.st_dev == bronze.stat().st_dev,
            "Unexpected history file")
    with path.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                "History checksum mismatch")


QUALITY = "e67998cf1d6a6648850c4653ae1331ae5581ae9a68d6c0e8d910366575ff0c3a"
PILOT = "f1cfb6fee740c11d239b2135300954f38288100694030d676a52fe67f1c315e4"
COVERAGE = "a1aa127332edd3bd6a1999f783c8791f4e85c4713b890ad4cf9ceb16f45a75a1"
REPORTS = {
    ("quality", False): QUALITY,
    ("coverage", True): PILOT,
    ("competitions", False): COVERAGE,
    ("coverage", False): "4fab9a0587119c68b28f6d6ca0a79ede7c0b2fc0cf2a1d7d1a5c4cfafcfa7b73",
}
# Only exact labels. Keep distinct competitions and sponsor variants separate.
EVENTS = {
    "cricket_ireland_inter_provincial_limited_over_cup": "ireland_interpro_cup",
    "cricket_ireland_inter_provincial_twenty20_trophy": "ireland_interpro_t20",
    "new_zealand_cricket_women_s_twenty20": "nz_womens_t20",
    "major_clubs_limited_over_tournament": "major_clubs_one_day",
    "major_clubs_t20_tournament": "major_clubs_t20",
    "women_s_t20_challenge_match": "womens_t20_challenge",
    "women_s_t20_blaze": "womens_t20_blaze",
    "women_s_super_smash": "womens_super_smash",
    "cg_united_women_s_super50": "cg_united_womens_super50",
    "ecb_women_s_one_day_cup": "ecb_womens_one_day_cup",
}
REFERENCES = {
    "q96365120": "womens_world_cup_final_1988",
    "q8406397": "mens_world_cup_final_1987_candidate",
    "q5262151": "mens_world_cup_final_1992_candidate",
    "q14422139": "mens_world_cup_final_1996_candidate",
    "q1139939": "mens_world_cup_1987",
    "q1580299": "womens_world_cup",
    "q192202": "tournament_on_hold",
    "q3107265": "border_gavaskar_trophy",
    "q583296": "england_in_australia_1998_99",
    "q963213": "womens_world_cup_1993",
}


def short_key(digest: str) -> str:
    # A display suffix only. Readers still verify full hashes or exact payloads.
    if not re.fullmatch("[a-f0-9]{64}", digest):
        raise AcquisitionError("Invalid snapshot key")
    return digest[:16]


def wpl_folder(digest: str) -> str:
    return "wpl_" + short_key(digest)


def report_path(name: str, digest: str, *, wikidata: bool = False) -> Path:
    if name not in {"coverage", "quality", "competitions", "historical_manifest"}:
        raise AcquisitionError("Unknown report name")
    suffix = short_key(digest)
    folder = Path("data/reports")
    if wikidata:
        folder /= "wikidata"
    if REPORTS.get((name, wikidata)) == digest:
        return folder / f"{name}.json"
    return folder / f"{name}_{suffix}.json"


def current_path(relative: str) -> str:
    """Resolve project-relative paths from immutable manifests. Never follow a user path."""
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] != "data":
        raise AcquisitionError("Invalid evidence path")
    parts = list(path.parts)
    if parts[:2] == ["data", "acquisition"]:
        parts[1] = "downloads"
        if len(parts) >= 4 and parts[2] in ("extracted", "pilot"):
            parts[3] = wpl_folder(parts[3])
    elif parts[:4] == ["data", "bronze", "historical_references", "wikidata"] and len(parts) == 6:
        key = path.stem
        name = REFERENCES.get(key)
        if name and parts[4] != "review":
            return f"data/bronze/wikidata/{name}_{key}.json"
        return f"data/bronze/wikidata/{parts[4]}/{path.name}"
    elif parts[:4] == ["data", "bronze", "matches", "domestic"] and len(parts) >= 6:
        parts[5] = EVENTS.get(parts[5], parts[5])
    elif parts[:3] == ["data", "bronze", "manifests"] and len(parts) == 4:
        match = re.fullmatch(r"(history_v2_|history_)?([a-f0-9]{64})\.json", path.name)
        if match:
            prefix = {None: "wpl_", "history_": "history_v1_", "history_v2_": "history_v2_"}
            parts[3] = prefix[match[1]] + short_key(match[2]) + ".json"
    elif parts[:2] == ["data", "reports"] and re.fullmatch("[a-f0-9]{64}", path.parent.name):
        return str(report_path(path.stem, path.parent.name, wikidata=parts[2] == "wikidata"))
    return str(Path(*parts))
