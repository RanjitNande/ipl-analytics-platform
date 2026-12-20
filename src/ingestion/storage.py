"""Single-worker storage checks for a private, local Linux checkout."""

import os
import shutil
from pathlib import Path

from .sources import AcquisitionError

GIB = 1024**3
CHUNK = 64 * 1024
RESERVE = 20 * GIB
BUDGET = 55 * GIB


def check_disk(path: Path, required: int) -> None:
    if shutil.disk_usage(path).free < RESERVE + required:
        raise AcquisitionError("Insufficient disk space above reserve")


def available_memory() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0


def preflight(workspace: Path, required: int) -> int:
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


def private_folder(workspace: Path, name: str) -> Path:
    """Only called with fixed internal folder names, never a provider filename."""
    path = workspace.resolve(strict=True)
    device = path.stat().st_dev
    for part in ("data", "acquisition", name):
        path = path / part
        path.mkdir(mode=0o700, exist_ok=True)
        if path.is_symlink() or path.stat().st_dev != device:
            raise AcquisitionError("Unsafe acquisition directory")
    return path
