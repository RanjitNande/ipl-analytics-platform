"""Immutable profile snapshots and recovery across Bronze release changes."""

import os
import re
import stat
from pathlib import Path

from .bronze_io import Inputs, Publication, _read, retire
from .inventory import require
from .paths import short_key
from .storage import worker_lock
from .wikimedia import MIB, parse, sha

OUTPUT = Path("data/bronze/manifests/processing")
HELD = Path("data/quarantine/bronze/interrupted")
PROFILE_LIMITS = {"players": 16 * MIB, "portraits": 2 * MIB, "stadiums": 2 * MIB}
BATCH_NAME = re.compile(r"batch_[0-9a-f]{16}\.jsonl")
READY_NAME = re.compile(r"ready_[0-9a-f]{16}\.json")
PROFILE_NAME = re.compile(r"(players|portraits|stadiums)_[0-9a-f]{16}\.json")


def profile_path(name: str, digest: str) -> Path:
    return OUTPUT / "profiles" / f"{name}_{short_key(digest)}.json"


def freeze_profiles(files: Inputs, media: dict, verify: bool) -> None:
    """Keep one copy of each distinct approved metadata file. Never copy media."""
    for name, limit in PROFILE_LIMITS.items():
        row = media[name]
        digest = row["sha256"]
        path = profile_path(name, digest)
        raw = files.checked(Path(row["path"]), digest, limit)
        Publication(files.root, path, raw, verify).publish()
        files.checked(path, digest, limit)
        row["path"] = str(path)


def verified_profiles(root: Path, release_sha256: str) -> dict[str, bytes]:
    """Replay profile bytes from a trusted full release hash, independent of today's inputs."""
    with worker_lock(root):
        files = Inputs(root)
        path = OUTPUT / f"ready_{short_key(release_sha256)}.json"
        ready = parse(files.checked(path, release_sha256, MIB))
        result = {}
        for name, limit in PROFILE_LIMITS.items():
            row = ready["profiles"][name]
            digest = row["sha256"]
            # Versions 1 and 2 recorded mutable names. Resolve by checksum only.
            snapshot = profile_path(name, digest)
            require(ready["version"] in (1, 2) or row["path"] == str(snapshot),
                    "Unexpected profile path")
            result[name] = files.checked(snapshot, digest, limit)
        files.confirm()
        return result


def _private(path: Path, limit: int, *, partial: bool = False) -> bytes:
    info = path.lstat()
    require(info.st_uid == os.getuid() and info.st_dev == path.parent.stat().st_dev
            and stat.S_IMODE(info.st_mode) in ((0o400, 0o600) if partial else (0o400,))
            and info.st_nlink in (1, 2), "Unsafe release artifact")
    return _read(path, info, limit)


def _hold(files: Inputs, path: Path, raw: bytes) -> None:
    """Durably retain the evidence before retiring an unfinished, unshared name."""
    info = path.lstat()
    require(info.st_nlink == 1 and _read(path, info, len(raw)) == raw, "Changed pending output")
    name = path.name.lstrip(".") + "." + short_key(sha(raw))
    Publication(files.root, HELD / name, raw, False).publish()
    retire(path, info, files.parents)


def _recover_profiles(files: Inputs, verify: bool) -> None:
    """A complete content-addressed snapshot can be shared even after a failed run."""
    root = files.root
    for path in (root / OUTPUT / "profiles").iterdir():
        name = path.name.removeprefix(".").removesuffix(".part")
        match = PROFILE_NAME.fullmatch(name)
        require(match and path.name in {name, f".{name}.part"}, "Unexpected profile snapshot")
        if name == path.name:
            continue
        require(not verify, "Unfinished profile snapshot")
        kind = match[1]
        raw = _private(path, PROFILE_LIMITS[kind], partial=True)
        final = path.parent / name
        if os.path.lexists(final):
            require(profile_path(kind, sha(raw)).name == name, "Conflicting profile snapshot")
            Publication(root, final.relative_to(root), raw, False).complete()
        else:
            _hold(files, path, raw)


def _references(raw: bytes) -> dict[str, str]:
    refs = {}
    for row in parse(raw)["batches"]:
        path = Path(row["path"])
        require(path.parent == OUTPUT / "matches" and BATCH_NAME.fullmatch(path.name)
                and path.name not in refs, "Invalid batch reference")
        short_key(row["sha256"])
        refs[path.name] = row["sha256"]
    require(refs, "Empty release")
    return refs


def recover(files: Inputs, current: Publication, batches: list[dict], verify: bool) -> set[str]:
    """Protect all committed batches. Retire only verified abandoned promotions."""
    root = files.root
    folder = root / OUTPUT
    _recover_profiles(files, verify)
    active = {Path(b["path"]).name: b["sha256"] for b in batches}
    protected = active.copy()
    pending = {}
    stages = []
    # Keep each pending list until its batches have been secured, even across another crash.
    for path in folder.iterdir():
        if path.name in {"matches", "profiles"} or path == current.stage:
            continue
        if READY_NAME.fullmatch(path.name):
            raw = _private(path, MIB)
            require(path.name == f"ready_{short_key(sha(raw))}.json", "Changed historical release")
            Publication(root, path.relative_to(root), raw, verify).complete()
            files.watch(path.relative_to(root))
            for name, digest in _references(raw).items():
                require(protected.setdefault(name, digest) == digest, "Conflicting batch references")
        else:
            final = path.name.removeprefix(".").removesuffix(".part")
            require(not verify and READY_NAME.fullmatch(final) and path.name == f".{final}.part",
                    "Unexpected or unfinished release")
            if not os.path.lexists(folder / final):
                stages.append(path)
    for stage in stages:
        raw = _private(stage, MIB, partial=True)
        if stage.name == f".ready_{short_key(sha(raw))}.json.part":
            for name, digest in _references(raw).items():
                require(pending.setdefault(name, digest) == digest, "Conflicting pending batches")

    for path in (folder / "matches").iterdir():
        name = path.name.removeprefix(".").removesuffix(".part")
        require(BATCH_NAME.fullmatch(name) and path.name in {name, f".{name}.part"},
                "Unexpected batch entry")
        if path.name != name:
            if name not in protected and os.path.lexists(path) and not os.path.lexists(path.parent / name):
                require(not verify, "Unfinished batch")
                _hold(files, path, _private(path, 2 * MIB, partial=True))
            continue
        stage = path.with_name(f".{name}.part")
        if name in protected and not os.path.lexists(stage):
            continue
        require(not verify, "Unfinished or unlisted batch")
        raw = _private(path, 2 * MIB)
        require(sha(raw) == protected.get(name, pending.get(name)), "Unlisted or conflicting batch")
        Publication(root, path.relative_to(root), raw, False).complete()
        if name not in protected:
            _hold(files, path, raw)
    for stage in stages:
        _hold(files, stage, _private(stage, MIB, partial=True))
    for name in protected.keys() - active.keys():
        files.checked(OUTPUT / "matches" / name, protected[name], 2 * MIB)
    return set(protected)
