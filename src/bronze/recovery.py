"""Read stable inputs, publish batches safely and recover interrupted releases."""

import os
import re
import stat
from collections.abc import Callable, Iterator
from pathlib import Path

from common.security import MIB, _check_folder, parse, require, sha
from common.storage import CHUNK, check_disk, short_key, sync, worker_lock


def _identity(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns,
            info.st_uid, info.st_mode, info.st_nlink)


def _parent(root: Path, relative: Path, create: bool = False,
            parents: dict[Path, tuple[int, int]] | None = None) -> Path:
    require(not relative.is_absolute() and relative.parts[:1] == ("data",)
            and ".." not in relative.parts, "Unsafe Bronze path")
    folder = root
    device = root.stat().st_dev
    for part in relative.parent.parts:
        folder /= part
        if create and not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
        identity = _directory_id(folder)
        require(identity[0] == device, "Unexpected Bronze filesystem")
        if parents is not None:
            require(parents.setdefault(folder, identity) == identity,
                    "Directory changed during processing")
        if create:
            # The preceding worker may have created this entry but failed its first sync.
            sync(folder.parent)
    return folder / relative.name


def _directory_id(folder: Path) -> tuple[int, int]:
    require(os.path.lexists(folder), "Missing Bronze directory")
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077, "Unsafe Bronze directory")
    return info.st_dev, info.st_ino


def _confirm_parents(parents: dict[Path, tuple[int, int]]) -> None:
    for folder, identity in parents.items():
        require(_directory_id(folder) == identity, "Directory changed during processing")


def retire(path: Path, info: os.stat_result, parents: dict[Path, tuple[int, int]]) -> None:
    """Remove a verified temporary name through the directory we actually checked."""
    _confirm_parents(parents)
    fd = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        directory = os.fstat(fd)
        require((directory.st_dev, directory.st_ino) == parents[path.parent],
                "Changed cleanup directory")
        current = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
        require(_identity(current) == _identity(info), "Changed cleanup target")
        os.unlink(path.name, dir_fd=fd)
        os.fsync(fd)
    finally:
        os.close(fd)


def _read(path: Path, info: os.stat_result, limit: int) -> bytes:
    """Do not follow a substituted link, block on a FIFO or read beyond the approved size."""
    require(stat.S_ISREG(info.st_mode) and 0 <= info.st_size <= limit, "Unsafe Bronze size or type")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        require(_identity(os.fstat(stream.fileno())) == _identity(info), "Changed Bronze file")
        raw = stream.read(info.st_size + 1)
        require(len(raw) == info.st_size and _identity(os.fstat(stream.fileno())) == _identity(info),
                "Input changed while reading")
    return raw


class Inputs:
    """One run's identity set. Readers must also check the bytes they actually consume."""

    def __init__(self, root: Path):
        self.root = root
        self.files: dict[Path, tuple[int, ...]] = {}
        self.parents: dict[Path, tuple[int, int]] = {}
        self.folders: dict[Path, tuple[int, ...]] = {}
        self.index: Path | None = None

    def seal(self, folder: Path) -> None:
        """Detect changes to directory entries, including additions after enumeration."""
        require(os.path.lexists(folder), "Missing input directory")
        _check_folder(folder, self.root.stat().st_dev)
        identity = _identity(folder.lstat())
        require(self.folders.setdefault(folder, identity) == identity,
                "Inventory changed during processing")

    def watch_index(self, relative: Path) -> None:
        self.watch(relative, mode=0o600)
        self.index = self.root / relative
        self.confirm_index()

    def confirm_index(self) -> None:
        """A Bronze reader expects a quiescent DELETE-mode database."""
        index = self.index
        if index is None:
            return
        # Directory identity also catches a sidecar that appeared and disappeared.
        self.seal(index.parent)
        for suffix in ("-wal", "-shm", "-journal"):
            require(not os.path.lexists(index.with_name(index.name + suffix)),
                    "Unexpected SQLite sidecar")

    def prepare_output(self, verify: bool) -> None:
        """Only the first build may add the processing directory beside the index."""
        self.confirm_index()
        folder = self.root / OUTPUT
        if not verify and not os.path.lexists(folder):
            folder.mkdir(mode=0o700)
            sync(folder.parent)
            # Our mkdir changed the directory timestamps. Resume tracking immediately.
            del self.folders[folder.parent]
            self.confirm_index()

    def guard(self, relative: Path) -> None:
        """Remember output directories even before the final names exist."""
        _parent(self.root, relative, parents=self.parents)

    def watch(self, relative: Path, *, mode: int = 0o400, links: int = 1) -> os.stat_result:
        path = _parent(self.root, relative, parents=self.parents)
        require(os.path.lexists(path), "Missing input")
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                and info.st_dev == self.root.stat().st_dev and info.st_nlink == links
                and stat.S_IMODE(info.st_mode) == mode, "Unsafe Bronze input")
        identity = _identity(info)
        require(self.files.setdefault(path, identity) == identity, "Input changed during processing")
        return info

    def checked(self, relative: Path, digest: str, limit: int) -> bytes:
        info = self.watch(relative)
        raw = _read(self.root / relative, info, limit)
        require(raw and sha(raw) == digest, "Input checksum mismatch")
        return raw

    def confirm(self) -> None:
        _confirm_parents(self.parents)
        for path, identity in self.files.items():
            require(os.path.lexists(path) and _identity(path.lstat()) == identity,
                    "Input changed during processing")
        for path, identity in self.folders.items():
            require(_identity(path.lstat()) == identity, "Inventory changed during processing")
        self.confirm_index()


class Publication:
    """One deterministic stage per output. Never overwrite a conflicting final name."""

    def __init__(self, root: Path, relative: Path, raw: bytes, verify: bool):
        self.parents: dict[Path, tuple[int, int]] = {}
        self.path = _parent(root, relative, create=not verify, parents=self.parents)
        self.stage = self.path.with_name("." + self.path.name + ".part")
        self.raw = raw
        self.verify = verify

    def _contents(self, item: Path, links: int, *, partial: bool = False) -> bytes:
        info = item.lstat()
        require(info.st_dev == self.path.parent.stat().st_dev and info.st_uid == os.getuid()
                and info.st_nlink == links and stat.S_IMODE(info.st_mode) in
                ((0o400, 0o600) if partial else (0o400,)), "Unsafe publication file")
        raw = _read(item, info, len(self.raw))
        require(raw == self.raw or (partial and self.raw.startswith(raw)), "Conflicting manifest")
        return raw

    def complete(self) -> bool:
        """Recover the link-before-unlink window only for our exact, verified stage."""
        _confirm_parents(self.parents)
        staged = os.path.lexists(self.stage)
        if os.path.lexists(self.path):
            if staged:
                require(not self.verify and self.stage.lstat().st_ino == self.path.lstat().st_ino,
                        "Conflicting publication stage")
                info = self.stage.lstat()
                self._contents(self.stage, 2)
                self._contents(self.path, 2)
                sync(self.path.parent)
                retire(self.stage, info, self.parents)
            self._contents(self.path, 1)
            return True
        require(not self.verify, "Missing processing manifest")
        if staged:
            info = self.stage.lstat()
            raw = self._contents(self.stage, 1, partial=True)
            if raw == self.raw and stat.S_IMODE(self.stage.lstat().st_mode) == 0o400:
                return True
            # Only an owner-private, exact prefix with no other links can be discarded.
            retire(self.stage, info, self.parents)
        return False

    def prepare(self) -> None:
        _confirm_parents(self.parents)
        check_disk(self.path.parent, len(self.raw) + CHUNK)
        fd = os.open(self.stage, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(self.raw)
            stream.flush()
            os.fchmod(fd, 0o400)
            os.fsync(fd)
        sync(self.path.parent)

    def _sync_stage(self) -> None:
        # A previous worker may have died between chmod and fsync.
        self._contents(self.stage, 1)
        fd = os.open(self.stage, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def ensure_plan(self) -> None:
        """Make even a recovered batch list durable before promoting its first batch."""
        if not self.complete():
            self.prepare()
        elif not self.verify and not os.path.lexists(self.path):
            self._sync_stage()
            sync(self.path.parent)

    def publish(self, confirm: Callable[[], None] | None = None) -> None:
        if not self.complete():
            self.prepare()
        if not os.path.lexists(self.path):
            require(not self.verify, "Missing processing manifest")
            self._sync_stage()
            if confirm:
                confirm()
            _confirm_parents(self.parents)
            os.link(self.stage, self.path, follow_symlinks=False)
            sync(self.path.parent)
            info = self.stage.lstat()
            require(info.st_ino == self.path.lstat().st_ino,
                    "Changed publication stage")
            self._contents(self.path, 2)
            retire(self.stage, info, self.parents)
        elif not self.verify:
            # Also cover a predecessor that died between unlink and directory sync.
            sync(self.path.parent)
        self._contents(self.path, 1)
        if confirm:
            confirm()


OUTPUT = Path("data/bronze/manifests/processing")
HELD = Path("data/quarantine/bronze/interrupted")
PROFILE_LIMITS = {"players": 16 * MIB, "portraits": 2 * MIB, "stadiums": 2 * MIB}
BATCH_NAME = re.compile(r"batch_[0-9a-f]{16}\.jsonl")
READY_NAME = re.compile(r"ready_[0-9a-f]{16}\.json")
PROFILE_NAME = re.compile(r"(players|portraits|stadiums)_[0-9a-f]{16}\.json")


def profile_path(name: str, digest: str) -> Path:
    return OUTPUT / "profiles" / f"{name}_{short_key(digest)}.json"


def _profile_refs(ready: dict) -> Iterator[tuple[str, Path, str]]:
    """Versions 1 and 2 recorded mutable names. Always resolve by full checksum."""
    version = ready.get("version")
    require(type(version) is int and version > 0, "Invalid profile reference version")
    profiles = ready.get("profiles")
    require(isinstance(profiles, dict), "Missing profile references")
    for name in PROFILE_LIMITS:
        row = profiles.get(name)
        require(isinstance(row, dict) and isinstance(row.get("sha256"), str),
                "Invalid profile reference")
        digest = row["sha256"]
        snapshot = profile_path(name, digest)
        require(version in (1, 2) or row.get("path") == str(snapshot),
                "Unexpected profile path")
        yield name, snapshot, digest


def freeze_profiles(files: Inputs, media: dict, verify: bool,
                    previous: dict[Path, tuple[str, str]]) -> None:
    """Keep one copy of each distinct approved metadata file. Never copy media."""
    for path, (name, digest) in previous.items():
        if digest != media[name]["sha256"]:
            files.checked(path, digest, PROFILE_LIMITS[name])
    for name, limit in PROFILE_LIMITS.items():
        row = media[name]
        digest = row["sha256"]
        path = profile_path(name, digest)
        raw = files.checked(Path(row["path"]), digest, limit)
        # Never rebuild a missing committed snapshot from today's mutable input.
        require(previous.get(path, (name, digest)) == (name, digest), "Conflicting profile references")
        output = Publication(files.root, path, raw, verify or path in previous)
        output.publish(files.confirm_index)
        files.checked(path, digest, limit)
        row["path"] = str(path)


def verified_profiles(root: Path, release_sha256: str) -> dict[str, bytes]:
    """Replay profile bytes from a trusted full release hash, independent of today's inputs."""
    with worker_lock(root):
        files = Inputs(root)
        path = OUTPUT / f"ready_{short_key(release_sha256)}.json"
        ready = parse(files.checked(path, release_sha256, MIB))
        result = {name: files.checked(path, digest, PROFILE_LIMITS[name])
                  for name, path, digest in _profile_refs(ready)}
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


def _references(ready: dict) -> dict[str, str]:
    refs = {}
    for row in ready["batches"]:
        path = Path(row["path"])
        require(path.parent == OUTPUT / "matches" and BATCH_NAME.fullmatch(path.name)
                and path.name not in refs, "Invalid batch reference")
        short_key(row["sha256"])
        refs[path.name] = row["sha256"]
    require(refs, "Empty release")
    return refs


def committed(files: Inputs, verify: bool) -> tuple[dict[str, str], dict[Path, tuple[str, str]]]:
    """Collect distinct immutable references before publishing any new snapshots."""
    root = files.root
    batches = {}
    profiles = {}
    for path in (root / OUTPUT).iterdir():
        if not READY_NAME.fullmatch(path.name):
            continue
        raw = _private(path, MIB)
        require(path.name == f"ready_{short_key(sha(raw))}.json", "Changed historical release")
        Publication(root, path.relative_to(root), raw, verify).complete()
        files.watch(path.relative_to(root))
        ready = parse(raw)
        for name, digest in _references(ready).items():
            require(batches.setdefault(name, digest) == digest, "Conflicting batch references")
        for kind, snapshot, digest in _profile_refs(ready):
            ref = kind, digest
            require(profiles.setdefault(snapshot, ref) == ref, "Conflicting profile references")
    return batches, profiles


def recover(files: Inputs, current: Publication, batches: list[dict], verify: bool,
            protected: dict[str, str]) -> set[str]:
    """Protect all committed batches. Retire only verified abandoned promotions."""
    root = files.root
    folder = root / OUTPUT
    _recover_profiles(files, verify)
    active = {Path(b["path"]).name: b["sha256"] for b in batches}
    for name, digest in active.items():
        require(protected.setdefault(name, digest) == digest, "Conflicting batch references")
    pending = {}
    stages = []
    # Keep each pending list until its batches have been secured, even across another crash.
    for path in folder.iterdir():
        if path.name in {"matches", "profiles"} or path == current.stage:
            continue
        if READY_NAME.fullmatch(path.name):
            require(path in files.files, "Unexpected committed release")
        else:
            final = path.name.removeprefix(".").removesuffix(".part")
            require(not verify and READY_NAME.fullmatch(final) and path.name == f".{final}.part",
                    "Unexpected or unfinished release")
            if not os.path.lexists(folder / final):
                stages.append(path)
    for stage in stages:
        raw = _private(stage, MIB, partial=True)
        if stage.name == f".ready_{short_key(sha(raw))}.json.part":
            for name, digest in _references(parse(raw)).items():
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
