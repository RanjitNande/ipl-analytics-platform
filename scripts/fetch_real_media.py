"""
Full Resumable Media Fetcher (All 768 IPL Players + All 36 Stadiums + All 15 Teams)
Queries Wikipedia's public Search + REST Summary API to download lightweight thumbnails
into assets/players/, assets/venues/, and assets/teams/ with attribution in assets/media_credits.json.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import threading
from typing import Dict, Optional, Tuple
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import queries as q

PLAYERS_DIR = PROJECT_ROOT / "assets/players"
VENUES_DIR = PROJECT_ROOT / "assets/venues"
TEAMS_DIR = PROJECT_ROOT / "assets/teams"
CREDITS_PATH = PROJECT_ROOT / "assets/media_credits.json"

HEADERS = {
    "User-Agent": "IPLAnalyticsPortfolioProject/1.0 (CDAC-BDA-Educational)"
}

# Exact Wikipedia overrides for top stars (avoids disambiguation misses)
PLAYER_WIKI_OVERRIDES: Dict[str, str] = {
    "V Kohli": "Virat_Kohli",
    "RG Sharma": "Rohit_Sharma",
    "JJ Bumrah": "Jasprit_Bumrah",
    "MS Dhoni": "MS_Dhoni",
    "B Kumar": "Bhuvneshwar_Kumar",
    "YS Chahal": "Yuzvendra_Chahal",
    "SP Narine": "Sunil_Narine",
    "SL Malinga": "Lasith_Malinga",
    "SK Raina": "Suresh_Raina",
    "S Dhawan": "Shikhar_Dhawan",
    "DA Warner": "David_Warner_(cricketer)",
    "CH Gayle": "Chris_Gayle",
    "AB de Villiers": "AB_de_Villiers",
    "RA Jadeja": "Ravindra_Jadeja",
    "HH Pandya": "Hardik_Pandya",
    "SA Yadav": "Suryakumar_Yadav",
    "Shubman Gill": "Shubman_Gill",
    "KL Rahul": "KL_Rahul",
    "RR Pant": "Rishabh_Pant",
    "SV Samson": "Sanju_Samson",
    "SS Iyer": "Shreyas_Iyer",
    "Rashid Khan": "Rashid_Khan_(cricketer)",
    "AD Russell": "Andre_Russell",
    "JC Buttler": "Jos_Buttler",
    "R Ashwin": "Ravichandran_Ashwin",
    "Mohammed Shami": "Mohammed_Shami",
    "Mohammed Siraj": "Mohammed_Siraj",
    "Arshdeep Singh": "Arshdeep_Singh_(cricketer)",
    "YBK Jaiswal": "Yashasvi_Jaiswal",
    "B Sai Sudharsan": "Sai_Sudharsan",
    "RK Singh": "Rinku_Singh_(cricketer)",
    "MA Starc": "Mitchell_Starc",
    "TA Boult": "Trent_Boult",
    "PJ Cummins": "Pat_Cummins",
    "RD Gaikwad": "Ruturaj_Gaikwad",
    "F du Plessis": "Faf_du_Plessis",
    "GJ Maxwell": "Glenn_Maxwell",
    "SR Tendulkar": "Sachin_Tendulkar",
    "PP Chawla": "Piyush_Chawla",
    "DJ Bravo": "Dwayne_Bravo",
}

VENUE_WIKI_OVERRIDES: Dict[str, str] = {
    "Wankhede Stadium, Mumbai": "Wankhede_Stadium",
    "MA Chidambaram Stadium, Chepauk, Chennai": "M._A._Chidambaram_Stadium",
    "M Chinnaswamy Stadium, Bengaluru": "M._Chinnaswamy_Stadium",
    "Eden Gardens, Kolkata": "Eden_Gardens",
    "Arun Jaitley Stadium, Delhi": "Arun_Jaitley_Cricket_Stadium",
    "Narendra Modi Stadium, Ahmedabad": "Narendra_Modi_Stadium",
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow": "Ekana_Cricket_Stadium",
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": "Rajiv_Gandhi_International_Cricket_Stadium",
    "Sawai Mansingh Stadium, Jaipur": "Sawai_Mansingh_Stadium",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "Inderjit_Singh_Bindra_Stadium",
    "Himachal Pradesh Cricket Association Stadium, Dharamsala": "Himachal_Pradesh_Cricket_Association_Stadium",
    "Maharashtra Cricket Association Stadium, Pune": "Maharashtra_Cricket_Association_Stadium",
    "Brabourne Stadium, Mumbai": "Brabourne_Stadium",
    "Dr DY Patil Sports Academy, Mumbai": "DY_Patil_Stadium",
    "Dubai International Cricket Stadium": "Dubai_International_Cricket_Stadium",
    "Sharjah Cricket Stadium": "Sharjah_Cricket_Stadium",
    "Zayed Cricket Stadium, Abu Dhabi": "Sheikh_Zayed_Cricket_Stadium",
    "Barsapara Cricket Stadium, Guwahati": "Assam_Cricket_Association_Stadium",
}

_lock = threading.Lock()


def slugify(name: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_")


def search_wiki_title(query: str) -> Optional[str]:
    """Find best matching Wikipedia article title using the free MediaWiki search API."""
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": 1,
                "format": "json",
            },
            headers=HEADERS,
            timeout=12,
        )
        if r.status_code != 200:
            return None
        hits = r.json().get("query", {}).get("search", [])
        if hits:
            return hits[0]["title"].replace(" ", "_")
    except Exception:
        return None
    return None


def fetch_one(
    canonical_name: str,
    save_stem: str,
    out_dir: Path,
    search_suffix: str,
    override_title: Optional[str],
    credits: Dict[str, dict],
) -> Tuple[str, bool]:
    """Download thumbnail for one entity (skips if already saved)."""
    for existing_ext in ("jpg", "png", "webp"):
        if (out_dir / f"{save_stem}.{existing_ext}").exists():
            return canonical_name, True

    wiki_title = override_title or search_wiki_title(f"{canonical_name} {search_suffix}")
    if not wiki_title:
        return canonical_name, False

    api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{wiki_title}"
    try:
        r = requests.get(api_url, headers=HEADERS, timeout=12)
        if r.status_code != 200:
            return canonical_name, False
        data = r.json()
        thumb_url = data.get("thumbnail", {}).get("source")
        if not thumb_url:
            return canonical_name, False

        img_r = requests.get(thumb_url, headers=HEADERS, timeout=15)
        if img_r.status_code != 200 or len(img_r.content) < 800:
            return canonical_name, False

        ctype = img_r.headers.get("Content-Type", "").lower()
        ext = "png" if "png" in ctype else "jpg"
        out_file = out_dir / f"{save_stem}.{ext}"
        out_file.write_bytes(img_r.content)

        with _lock:
            credits[canonical_name] = {
                "file": str(out_file.relative_to(PROJECT_ROOT)),
                "source_page": data.get("content_urls", {}).get("desktop", {}).get("page", api_url),
            }
        return canonical_name, True
    except Exception:
        return canonical_name, False


def main() -> None:
    PLAYERS_DIR.mkdir(parents=True, exist_ok=True)
    VENUES_DIR.mkdir(parents=True, exist_ok=True)
    TEAMS_DIR.mkdir(parents=True, exist_ok=True)
    credits = json.loads(CREDITS_PATH.read_text()) if CREDITS_PATH.exists() else {}

    all_teams = q.get_all_teams()
    all_venues = q.get_all_venues()
    all_players = q.get_all_players()

    print(f"Starting media fetch: {len(all_teams)} teams, {len(all_venues)} venues, {len(all_players)} players...")

    # 1. Teams (save by short code e.g. csk.png, mi.png, rcb.png)
    t_ok = 0
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [
            ex.submit(fetch_one, t, q.get_team_short_code(t).lower(), TEAMS_DIR, "IPL cricket team", t.replace(" ", "_"), credits)
            for t in all_teams
        ]
        for f in as_completed(futs):
            if f.result()[1]:
                t_ok += 1
    print(f"Teams fetched   : {t_ok}/{len(all_teams)} -> assets/teams/")

    # 2. All 36 Stadiums
    v_ok = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [
            ex.submit(fetch_one, v, slugify(v), VENUES_DIR, "cricket stadium", VENUE_WIKI_OVERRIDES.get(v), credits)
            for v in all_venues
        ]
        for f in as_completed(futs):
            if f.result()[1]:
                v_ok += 1
    print(f"Venues fetched  : {v_ok}/{len(all_venues)} -> assets/venues/")

    # 3. All 768 Players
    p_ok = 0
    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [
            ex.submit(fetch_one, p, slugify(p), PLAYERS_DIR, "cricketer IPL", PLAYER_WIKI_OVERRIDES.get(p), credits)
            for p in all_players
        ]
        for f in as_completed(futs):
            done += 1
            if f.result()[1]:
                p_ok += 1
            if done % 150 == 0 or done == len(all_players):
                print(f"  Players progress: {done}/{len(all_players)} checked ({p_ok} photos saved)")

    CREDITS_PATH.write_text(json.dumps(credits, indent=2))
    print(f"DONE! Saved attribution log -> {CREDITS_PATH}")


if __name__ == "__main__":
    main()
