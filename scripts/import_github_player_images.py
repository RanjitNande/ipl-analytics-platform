"""
Import player images from https://github.com/Sunny-Yadav-1729/IPL_Cricket_APP
into assets/players/, automatically mapping full player names (e.g., 'Virat Kohli.png')
to our canonical SQLite player slugs (e.g., 'v_kohli.png').
"""

import io
from pathlib import Path
import re
import shutil
import sys
import zipfile
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import queries as q
from src.ask_ipl.entities import PLAYER_ALIASES

REPO_ZIP_URL = "https://github.com/Sunny-Yadav-1729/IPL_Cricket_APP/archive/refs/heads/main.zip"
EXTRACT_DIR = Path("/tmp/ipl_cricket_app_media")
PLAYERS_OUT = PROJECT_ROOT / "assets/players"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def slugify(name: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_")


def clean_stem(stem: str) -> str:
    s = re.sub(r"[_\-]+", " ", stem).strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s


def build_player_lookup() -> tuple:
    all_players = q.get_all_players()
    exact_map = {p.lower(): p for p in all_players}
    # Map (first_initial, last_name) -> list of canonical players
    init_last_map = {}
    last_only_map = {}
    for p in all_players:
        parts = p.lower().split()
        if len(parts) >= 2:
            init_last_map.setdefault((parts[0][0], parts[-1]), []).append(p)
        if parts:
            last_only_map.setdefault(parts[-1], []).append(p)
    return exact_map, init_last_map, last_only_map


def match_canonical_player(stem: str, exact_map: dict, init_last_map: dict, last_only_map: dict):
    norm = clean_stem(stem)
    # 1. Exact canonical match
    if norm in exact_map:
        return exact_map[norm]
    # 2. Curated PLAYER_ALIASES match
    if norm in PLAYER_ALIASES and PLAYER_ALIASES[norm].lower() in exact_map:
        return PLAYER_ALIASES[norm]
    # 3. First-initial + surname match (e.g., "ravindra jadeja" -> "RA Jadeja")
    parts = norm.split()
    if len(parts) >= 2:
        cands = init_last_map.get((parts[0][0], parts[-1]), [])
        if len(cands) == 1:
            return cands[0]
    # 4. Unique surname fallback
    if parts:
        cands = last_only_map.get(parts[-1], [])
        if len(cands) == 1:
            return cands[0]
    return None


def main() -> None:
    print("Downloading repository archive...")
    r = requests.get(REPO_ZIP_URL, timeout=120)
    r.raise_for_status()

    if EXTRACT_DIR.exists():
        shutil.rmtree(EXTRACT_DIR)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        z.extractall(EXTRACT_DIR)
    print(f"Extracted archive ({len(r.content) / (1024*1024):.2f} MB) -> {EXTRACT_DIR}")

    # Show top-level folders so we know if team logos/stadiums are also in the repo
    repo_root = next(EXTRACT_DIR.iterdir())
    print("Top-level folders in repo:", [p.name for p in repo_root.iterdir() if p.is_dir()])

    img_dir = repo_root / "ipl_player_images"
    if not img_dir.exists():
        print("ERROR: ipl_player_images folder not found!")
        return

    PLAYERS_OUT.mkdir(parents=True, exist_ok=True)
    exact_map, init_last_map, last_only_map = build_player_lookup()

    img_files = [f for f in img_dir.rglob("*") if f.is_file() and f.suffix.lower() in IMAGE_EXTS]
    matched = 0
    unmatched = []

    for f in img_files:
        canon = match_canonical_player(f.stem, exact_map, init_last_map, last_only_map)
        if canon:
            slug = slugify(canon)
            # Remove older extension if replacing wiki .jpg with repo .png
            for old_ext in IMAGE_EXTS:
                old_p = PLAYERS_OUT / f"{slug}{old_ext}"
                if old_p.exists():
                    old_p.unlink()
            shutil.copy2(f, PLAYERS_OUT / f"{slug}{f.suffix.lower()}")
            matched += 1
        else:
            unmatched.append(f.name)

    print(f"Total images in repo folder : {len(img_files)}")
    print(f"Matched & copied to assets  : {matched}")
    print(f"Unmatched (not in 08-25 DB) : {len(unmatched)}")
    if unmatched[:10]:
        print("Sample unmatched filenames  :", unmatched[:10])


if __name__ == "__main__":
    main()
