"""Relocate the reviewed player previews offline. Default to a read-only plan."""

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_collection import discovery, portraits
from data_collection.bronze import _check_folder
from data_collection.inventory import require
from data_collection.migrate import move, sync
from data_collection.sources import ROOT, AcquisitionError
from data_collection.storage import preflight, worker_lock
from data_collection.wikimedia import MANIFESTS, MIB, PHOTOS, REPORTS, THUMBS, encode, parse, read, sha

LEGACY = portraits.LEGACY_THUMBS
DRAFT = MANIFESTS / "review"
STADIUMS = THUMBS.parent / "stadiums"
LIMIT = 4 * MIB

# Exact 378c9e4 inputs in dependency order. The output digest also covers gallery HTML.
ORIGINALS = {
    MANIFESTS / "images.json": "acc56537e04b6bef31d2ed2b4828761ad7e27ebdaa9952069bf9e0fe4483df2d",
    MANIFESTS / "jerseys.json": "fafb1cf518932262b5c40a106e5dc42bf39b204a634b64f3e22c2dc57ebed9b0",
    MANIFESTS / "expansion.json": "d7fedbbc09be433355f4b7036705da70106d48eeff9f55493eed638049006fc5",
    REPORTS / "backlog.json": "67a0c9f832830ac187e97793cbac87526c6faa0b8ed80495182d5beb7176af8c",
    MANIFESTS / "portraits_current.json": "d7fee996fe32372178d93be87ff10480d15af86bd9093971d511590b7d829fd7",
    REPORTS / "coverage.json": "1ca788576bee7d073839ca17115fec60802383999fec7d04ef2e98dd89b32219",
    REPORTS / "expanded.json": "d7b019c155d29e31a2a4f0856377d01ef823ee34e7781457a4bdb0556ddd964d",
    REPORTS / "photo_review.json": "baea859c8234d91609e2321e53aa61df2be816364986146e8abb30f8d8a8cafd",
    DRAFT / "draft_expansion.json": "ab301c311a81bd71f91db2b06a22345135acdfb159eb3c8c3efbfad19875ada5",
    DRAFT / "draft_expanded.json": "23b80a769ce6056cc68e0f2de1bf8137fccdeb3212ec0164927bb29c5f8bba92",
    REPORTS / "players.html": "5ff9fd0ed7561dc0355f1139e67cee3f5ccfb78aa26ec4572ca350d554e75fc0",
    REPORTS / "expanded.html": "775f18a3e076b88cb22b52095b9121c2d9686bc7e3d4d30f7153bc214c6ab06f",
    REPORTS / "jerseys.html": "f8b93e18a7b14b682520b9a6701655f7964d5e4d89d638dd24f18b6247079304",
    DRAFT / "draft_expanded.html": "b6d78c87cec434b78d5617fc986310a943b94a6421cf4167e9dccd19554d8f28",
}
RESULT = "f012dd71c7a55ca7d0d536edf6c6363314900fa03e86a2a736bccbdc41c17c4a"


def metadata(root: Path) -> dict[Path, bytes]:
    """Resolve old hashes in order. An interrupted run may already have some new files."""
    people = discovery.population(root)
    updates, hashes, changed = {}, {}, {}
    for path, before in ORIGINALS.items():
        raw = read(root, path, LIMIT)
        require(raw, "Missing preview metadata")
        if path.suffix == ".json":
            result = raw.replace(f"{LEGACY}/".encode(), f"{THUMBS}/".encode())
            for old, new in hashes.items():
                result = result.replace(old, new)
            hashes[before.encode()] = sha(result).encode()
        else:
            manifest, report = {
                "players": (MANIFESTS / "images.json", REPORTS / "coverage.json"),
                "expanded": (MANIFESTS / "expansion.json", REPORTS / "expanded.json"),
                "jerseys": (MANIFESTS / "portraits_current.json", REPORTS / "jerseys.json"),
                "draft_expanded": (DRAFT / "draft_expansion.json", DRAFT / "draft_expanded.json"),
            }[path.stem]
            items = [i for i in parse(updates[manifest])["images"] if i.get("thumbnail_path")]
            stats = parse(read(root, report, LIMIT))
            result = portraits.gallery(people, items, stats.get("coverage", stats))
            if path.parent == DRAFT:
                result = result.replace(b'"../../', b'"../../../../')
        if raw != result:
            require(sha(raw) == before, "Unexpected preview metadata revision")
            changed[path] = result
        updates[path] = result
    require(sha(encode({str(p): sha(b) for p, b in updates.items()})) == RESULT,
            "Unexpected preview release")
    return changed


def pending(root: Path, images: list) -> list[tuple[Path, Path]]:
    """Require exactly one intact file per preview, including on restart."""
    moves, expected, digests = [], set(), set()
    for image in images:
        original = Path(image["local_path"])
        target = portraits.preview_path(original)
        raw = read(root, original, 2 * MIB)
        require(raw and sha(raw) == image["sha256"], "Changed Bronze portrait")
        require(image["thumbnail_path"] == str(target), "Incorrect preview path")
        source = LEGACY / target.name
        digest = image["thumbnail_sha256"]
        require(target.name not in expected and digest not in digests, "Repeated preview")
        expected.add(target.name)
        digests.add(digest)
        old = read(root, source, MIB)
        new = read(root, target, MIB)
        require((old is None) != (new is None), "Missing preview or destination conflict")
        require(sha(old or new) == digest, "Changed preview")
        if old:
            moves.append((source, target))
    for base in (LEGACY, THUMBS):
        folder = root / base
        if os.path.lexists(folder):
            _check_folder(folder, root.stat().st_dev)
            for path in folder.iterdir():
                if path.name not in expected:
                    _check_folder(path, root.stat().st_dev)
                    require(base == LEGACY and legacy_folder(path) and not any(path.iterdir()),
                            "Unexpected preview entry")
    return moves


def replace_metadata(root: Path, path: Path, payload: bytes) -> None:
    """Stage only derived metadata. Replace a verified old version atomically."""
    target = root / path
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".part", delete=False) as stage:
        temp = Path(stage.name)
        try:
            stage.write(payload)
            stage.flush()
            os.fchmod(stage.fileno(), 0o400)
            os.fsync(stage.fileno())
            require(temp.read_bytes() == payload and sha(read(root, path, LIMIT)) == ORIGINALS[path],
                    "Preview metadata changed during migration")
            os.replace(temp, target)
            sync(target.parent)
        finally:
            temp.unlink(missing_ok=True)


def legacy_folder(path: Path) -> bool:
    return bool(re.fullmatch(r"file_[0-9]+_[0-9a-f]{16}", path.name))


def clean_empty(root: Path) -> None:
    """Only retire known empty file-ID directories and the empty legacy image path."""
    for folder in (root / LEGACY, root / PHOTOS):
        if folder.exists():
            _check_folder(folder, root.stat().st_dev)
            for path in folder.iterdir():
                if legacy_folder(path):
                    _check_folder(path, root.stat().st_dev)
                    if not any(path.iterdir()):
                        path.rmdir()
    for folder in (root / LEGACY, root / LEGACY.parent):
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()


def run(root: Path, apply: bool) -> None:
    with worker_lock(root):
        preflight(root, 32 * MIB)
        changes = metadata(root)
        current = MANIFESTS / "portraits_current.json"
        images = parse(changes.get(current) or read(root, current, LIMIT))["images"]
        moves = pending(root, images)
        print(f"{len(moves)} previews to move, {len(changes)} metadata files to update")
        if not apply:
            return
        for folder in (THUMBS.parent, THUMBS, STADIUMS):
            (root / folder).mkdir(mode=0o700, exist_ok=True)
            _check_folder(root / folder, root.stat().st_dev)
        for source, target in moves:
            move(root / source, root / target)
        for path, payload in changes.items():
            replace_metadata(root, path, payload)
        require(not pending(root, images) and not metadata(root), "Incomplete preview migration")
        clean_empty(root)
        print(f"Verified {len(images)} previews")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--apply", action="store_true", help="Move files or resume an interrupted move")
    try:
        run(ROOT, parser.parse_args().apply)
    except (AcquisitionError, OSError, ValueError, TypeError, LookupError) as error:
        sys.exit(f"Preview migration stopped ({type(error).__name__}). Check the private snapshot.")
