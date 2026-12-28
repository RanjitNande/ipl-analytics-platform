"""Single-worker storage checks for a private, local Linux checkout."""

import fcntl
import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .sources import AcquisitionError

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
