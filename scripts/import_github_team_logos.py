"""
Import team logos from https://github.com/harsh241005/ipl-analytics (assets/logos/)
into assets/teams/<short_code>.webp cleanly.
"""

import io
from pathlib import Path
import re
import shutil
import sys
import zipfile
from PIL import Image
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import queries as q
from src.ask_ipl.entities import TEAM_ALIASES

REPO_ZIP_URL = "https://github.com/harsh241005/ipl-analytics/archive/refs/heads/main.zip"
EXTRACT_DIR = Path("/tmp/ipl_team_logos_repo")
TEAMS_OUT = PROJECT_ROOT / "assets/teams"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def resolve_team_code(stem: str):
    norm = re.sub(r"[_\-]+", " ", stem).strip().lower()
    norm = re.sub(r"\s+", " ", norm)
    # Remove trailing "logo" word if present (e.g. "csk logo" -> "csk")
    norm_clean = re.sub(r"\blogo\b", "", norm).strip()

    for cand in (norm, norm_clean):
        if cand in TEAM_ALIASES:
            return q.get_team_short_code(TEAM_ALIASES[cand]).lower()
        for full_name, code in q.TEAM_SHORT_CODES.items():
            if cand == code.lower() or cand == full_name.lower():
                return code.lower()
    return None


def main() -> None:
    print("Downloading team logos archive...")
    r = requests.get(REPO_ZIP_URL, timeout=120)
    r.raise_for_status()

    if EXTRACT_DIR.exists():
        shutil.rmtree(EXTRACT_DIR)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        z.extractall(EXTRACT_DIR)

    repo_root = next(EXTRACT_DIR.iterdir())
    logos_dir = repo_root / "assets/logos"
    if not logos_dir.exists():
        print("ERROR: assets/logos folder not found in repo!")
        return

    TEAMS_OUT.mkdir(parents=True, exist_ok=True)
    files = [f for f in logos_dir.rglob("*") if f.is_file() and f.suffix.lower() in IMAGE_EXTS]
    saved = []

    for f in files:
        code = resolve_team_code(f.stem)
        if not code:
            print(f"  Skipped unmatched file: {f.name}")
            continue
        # Remove any old extension for this team code
        for old_ext in IMAGE_EXTS:
            old_p = TEAMS_OUT / f"{code}{old_ext}"
            if old_p.exists():
                old_p.unlink()
        out_path = TEAMS_OUT / f"{code}.webp"
        with Image.open(f) as im:
            im = im.convert("RGBA")
            im.thumbnail((180, 180), Image.Resampling.LANCZOS)
            im.save(out_path, format="WEBP", quality=88, method=4)
        saved.append(f"{f.name} -> {out_path.name}")

    shutil.rmtree(EXTRACT_DIR, ignore_errors=True)
    print(f"Imported & optimized {len(saved)} team logos -> assets/teams/:")
    for line in sorted(saved):
        print("  ", line)


if __name__ == "__main__":
    main()
