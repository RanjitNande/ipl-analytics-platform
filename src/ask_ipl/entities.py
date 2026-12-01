"""
Phase 5 (Ask IPL): Entity Extraction & Normalization

Maps natural-language English and Hinglish references (abbreviations like MI/CSK,
full names like 'Virat Kohli' or 'Bhuvneshwar Kumar', nicknames like 'Bhuvi')
to canonical IPL names stored in data/gold/ipl_serving.db.
"""

import re
from difflib import get_close_matches
from typing import Dict, List, Optional, Tuple

from src.analytics.queries import get_all_players, get_all_teams, get_all_venues

# Module-level cache of canonical entities from SQLite (loaded once per process)
_ENTITY_CACHE: Dict[str, List[str]] = {}

# Team abbreviations, cities, and historical names -> canonical Silver/Gold team name
TEAM_ALIASES: Dict[str, str] = {
    "mi": "Mumbai Indians",
    "mumbai": "Mumbai Indians",
    "mumbai indians": "Mumbai Indians",
    "csk": "Chennai Super Kings",
    "chennai": "Chennai Super Kings",
    "chennai super kings": "Chennai Super Kings",
    "rcb": "Royal Challengers Bengaluru",
    "bangalore": "Royal Challengers Bengaluru",
    "bengaluru": "Royal Challengers Bengaluru",
    "royal challengers bangalore": "Royal Challengers Bengaluru",
    "royal challengers bengaluru": "Royal Challengers Bengaluru",
    "kkr": "Kolkata Knight Riders",
    "kolkata": "Kolkata Knight Riders",
    "kolkata knight riders": "Kolkata Knight Riders",
    "srh": "Sunrisers Hyderabad",
    "sunrisers": "Sunrisers Hyderabad",
    "hyderabad": "Sunrisers Hyderabad",
    "sunrisers hyderabad": "Sunrisers Hyderabad",
    "rr": "Rajasthan Royals",
    "rajasthan": "Rajasthan Royals",
    "rajasthan royals": "Rajasthan Royals",
    "dc": "Delhi Capitals",
    "dd": "Delhi Capitals",
    "delhi": "Delhi Capitals",
    "delhi capitals": "Delhi Capitals",
    "delhi daredevils": "Delhi Capitals",
    "pbks": "Punjab Kings",
    "kxip": "Punjab Kings",
    "punjab": "Punjab Kings",
    "punjab kings": "Punjab Kings",
    "kings xi punjab": "Punjab Kings",
    "gt": "Gujarat Titans",
    "gujarat titans": "Gujarat Titans",
    "lsg": "Lucknow Super Giants",
    "lucknow": "Lucknow Super Giants",
    "lucknow super giants": "Lucknow Super Giants",
    "gl": "Gujarat Lions",
    "gujarat lions": "Gujarat Lions",
    "deccan chargers": "Deccan Chargers",
    "pune warriors": "Pune Warriors",
    "rising pune supergiant": "Rising Pune Supergiant",
    "rps": "Rising Pune Supergiant",
    "kochi tuskers kerala": "Kochi Tuskers Kerala",
}

# Popular IPL player names & nicknames -> canonical Cricsheet initials in our DB
PLAYER_ALIASES: Dict[str, str] = {
    "virat kohli": "V Kohli",
    "virat": "V Kohli",
    "kohli": "V Kohli",
    "rohit sharma": "RG Sharma",
    "rohit": "RG Sharma",
    "jasprit bumrah": "JJ Bumrah",
    "bumrah": "JJ Bumrah",
    "bhuvneshwar kumar": "B Kumar",
    "bhuvneshwar": "B Kumar",
    "bhuvi": "B Kumar",
    "ms dhoni": "MS Dhoni",
    "dhoni": "MS Dhoni",
    "msd": "MS Dhoni",
    "mahendra singh dhoni": "MS Dhoni",
    "yuzvendra chahal": "YS Chahal",
    "chahal": "YS Chahal",
    "sunil narine": "SP Narine",
    "narine": "SP Narine",
    "lasith malinga": "SL Malinga",
    "malinga": "SL Malinga",
    "suresh raina": "SK Raina",
    "raina": "SK Raina",
    "shikhar dhawan": "S Dhawan",
    "dhawan": "S Dhawan",
    "david warner": "DA Warner",
    "warner": "DA Warner",
    "chris gayle": "CH Gayle",
    "gayle": "CH Gayle",
    "ab de villiers": "AB de Villiers",
    "de villiers": "AB de Villiers",
    "abd": "AB de Villiers",
    "ravindra jadeja": "RA Jadeja",
    "jadeja": "RA Jadeja",
    "hardik pandya": "HH Pandya",
    "hardik": "HH Pandya",
    "suryakumar yadav": "SA Yadav",
    "surya": "SA Yadav",
    "sky": "SA Yadav",
    "shubman gill": "Shubman Gill",
    "gill": "Shubman Gill",
    "kl rahul": "KL Rahul",
    "rishabh pant": "RR Pant",
    "pant": "RR Pant",
    "sanju samson": "SV Samson",
    "samson": "SV Samson",
    "shreyas iyer": "SS Iyer",
    "rashid khan": "Rashid Khan",
    "andre russell": "AD Russell",
    "russell": "AD Russell",
    "jos buttler": "JC Buttler",
    "buttler": "JC Buttler",
    "ravichandran ashwin": "R Ashwin",
    "ashwin": "R Ashwin",
    "mohammed shami": "Mohammed Shami",
    "shami": "Mohammed Shami",
    "mohammed siraj": "Mohammed Siraj",
    "siraj": "Mohammed Siraj",
    "arshdeep singh": "Arshdeep Singh",
    "arshdeep": "Arshdeep Singh",
    "yashasvi jaiswal": "YBK Jaiswal",
    "jaiswal": "YBK Jaiswal",
    "sai sudharsan": "B Sai Sudharsan",
    "rinku singh": "RK Singh",
    "mitchell starc": "MA Starc",
    "starc": "MA Starc",
    "trent boult": "TA Boult",
    "boult": "TA Boult",
    "pat cummins": "PJ Cummins",
    "cummins": "PJ Cummins",
    "ruturaj gaikwad": "RD Gaikwad",
    "gaikwad": "RD Gaikwad",
    "fabulous faf": "F du Plessis",
    "faf du plessis": "F du Plessis",
    "faf": "F du Plessis",
    "glenn maxwell": "GJ Maxwell",
    "maxwell": "GJ Maxwell",
    "sachin tendulkar": "SR Tendulkar",
    "tendulkar": "SR Tendulkar",
}

VENUE_ALIASES: Dict[str, str] = {
    "wankhede": "Wankhede Stadium, Mumbai",
    "chepauk": "MA Chidambaram Stadium, Chepauk, Chennai",
    "chidambaram": "MA Chidambaram Stadium, Chepauk, Chennai",
    "chinnaswamy": "M Chinnaswamy Stadium, Bengaluru",
    "eden gardens": "Eden Gardens, Kolkata",
    "arun jaitley": "Arun Jaitley Stadium, Delhi",
    "kotla": "Arun Jaitley Stadium, Delhi",
    "narendra modi": "Narendra Modi Stadium, Ahmedabad",
    "motera": "Narendra Modi Stadium, Ahmedabad",
    "ekana": "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow",
    "uppal": "Rajiv Gandhi International Stadium, Uppal, Hyderabad",
    "sawai mansingh": "Sawai Mansingh Stadium, Jaipur",
    "mohali": "Punjab Cricket Association IS Bindra Stadium, Mohali",
    "mullanpur": "Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur",
    "dharamsala": "Himachal Pradesh Cricket Association Stadium, Dharamsala",
    "brabourne": "Brabourne Stadium, Mumbai",
    "dy patil": "Dr DY Patil Sports Academy, Mumbai",
}


def get_cached_entities() -> Dict[str, List[str]]:
    """Load canonical teams, venues, and players from SQLite once per process."""
    if not _ENTITY_CACHE:
        _ENTITY_CACHE["teams"] = get_all_teams()
        _ENTITY_CACHE["venues"] = get_all_venues()
        _ENTITY_CACHE["players"] = get_all_players()
    return _ENTITY_CACHE


def normalize_query(text: str) -> str:
    """
    Lowercase, clean punctuation, and translate common Hinglish cricket phrases
    into consistent English keywords for clean rule-based routing.
    """
    q = text.lower().strip()
    q = re.sub(r"[?!.,;:'\"()]", " ", q)
    q = q.replace("-", " ")

    # Hinglish -> English cricket phrase normalizations
    hinglish_map = [
        (r"\bke against\b", " vs "),
        (r"\bke khilaf\b", " vs "),
        (r"\bke samne\b", " vs "),
        (r"\bkitne runs? bana sakta hai\b", " predict runs "),
        (r"\bkitne runs? banayega\b", " predict runs "),
        (r"\bkitne run marega\b", " predict runs "),
        (r"\bkitne runs? marega\b", " predict runs "),
        (r"\bkaun jeetega\b", " winner prediction "),
        (r"\bkon jeetega\b", " winner prediction "),
        (r"\bkaun jitega\b", " winner prediction "),
        (r"\bkon jitega\b", " winner prediction "),
        (r"\bsabse zyada\b", " most "),
        (r"\bsabse jyada\b", " most "),
        (r"\bsabse best\b", " best "),
        (r"\bkitne wickets?\b", " total wickets "),
        (r"\bkitne sixes?\b", " total sixes "),
        (r"\bka winner\b", " winner "),
        (r"\bka champion\b", " champion "),
        (r"\bkisne jeeta\b", " winner "),
        (r"\bkon jeeta\b", " winner "),
        (r"\bkaun jeeta\b", " winner "),
        (r"\bsabse zyada trophy\b", " most titles "),
        (r"\bkitni trophy\b", " most titles "),
        (r"\bsabse jyada chauke\b", " most fours "),
        (r"\bsabse zyada chauke\b", " most fours "),
    ]
    for pattern, replacement in hinglish_map:
        q = re.sub(pattern, replacement, q)

    q = re.sub(r"\s+", " ", q).strip()
    return q


def extract_teams(normalized_query: str) -> List[str]:
    """Find canonical IPL team names in order of appearance, verified against SQLite."""
    all_teams = set(get_cached_entities()["teams"])
    found: List[Tuple[int, str]] = []
    for alias in sorted(TEAM_ALIASES.keys(), key=len, reverse=True):
        canonical = TEAM_ALIASES[alias]
        if canonical not in all_teams:
            continue
        m = re.search(rf"\b{re.escape(alias)}\b", normalized_query)
        if m and canonical not in [t for _, t in found]:
            found.append((m.start(), canonical))
    found.sort(key=lambda x: x[0])
    return [t for _, t in found]


def extract_players(normalized_query: str) -> List[str]:
    """
    Find canonical IPL player names mentioned in the query.
    Priority: 1) Curated aliases, 2) Exact canonical DB name, 3) Unique surname match.
    """
    all_players = set(get_cached_entities()["players"])
    found: List[Tuple[int, str]] = []
    matched_spans: List[Tuple[int, int]] = []

    def overlaps(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in matched_spans)

    # 1. Curated popular IPL player aliases (longest first)
    for alias in sorted(PLAYER_ALIASES.keys(), key=len, reverse=True):
        canonical = PLAYER_ALIASES[alias]
        if canonical not in all_players:
            continue
        m = re.search(rf"\b{re.escape(alias)}\b", normalized_query)
        if m and not overlaps(m.start(), m.end()):
            if canonical not in [p for _, p in found]:
                found.append((m.start(), canonical))
                matched_spans.append((m.start(), m.end()))

    # 2. Exact canonical DB name match (e.g., "V Kohli", "JJ Bumrah", "KL Rahul")
    for player in sorted(all_players, key=len, reverse=True):
        p_low = player.lower()
        if len(p_low) < 4:
            continue
        m = re.search(rf"\b{re.escape(p_low)}\b", normalized_query)
        if m and not overlaps(m.start(), m.end()):
            if player not in [p for _, p in found]:
                found.append((m.start(), player))
                matched_spans.append((m.start(), m.end()))

    # 3. Unique surname fallback whenever fewer than 2 players matched (skips matched spans & cricket words)
    cricket_stopwords = {
        "stats", "wickets", "wicket", "bowlers", "bowler", "bowling", "batting",
        "overs", "death", "powerplay", "middle", "against", "compare", "prediction",
        "predict", "winner", "historical", "performance", "total", "sixes", "fours",
        "strike", "economy", "average", "score", "match", "season", "venue", "teams",
        "players", "highest", "lowest", "record", "runs",
    }
    if len(found) < 2:
        surname_map: Dict[str, List[str]] = {}
        for p in all_players:
            last = p.split()[-1].lower()
            if len(last) >= 5:
                surname_map.setdefault(last, []).append(p)

        for m in re.finditer(r"\b[a-z]{5,}\b", normalized_query):
            token = m.group(0)
            if token in cricket_stopwords or overlaps(m.start(), m.end()):
                continue
            if token in surname_map and len(surname_map[token]) == 1:
                cand = surname_map[token][0]
                if cand not in [p for _, p in found]:
                    found.append((m.start(), cand))
                    matched_spans.append((m.start(), m.end()))

    found.sort(key=lambda x: x[0])
    return [p for _, p in found]


def extract_venue(normalized_query: str) -> Optional[str]:
    """Extract a canonical IPL venue verified against SQLite if mentioned in the query."""
    all_venues = get_cached_entities()["venues"]
    all_venues_set = set(all_venues)
    for alias in sorted(VENUE_ALIASES.keys(), key=len, reverse=True):
        canonical = VENUE_ALIASES[alias]
        if canonical in all_venues_set and re.search(rf"\b{re.escape(alias)}\b", normalized_query):
            return canonical

    for v in all_venues:
        if v.lower() in normalized_query:
            return v
    return None


def extract_phase(normalized_query: str) -> Optional[str]:
    """Detect match phase keywords (Powerplay, Middle, Death)."""
    if any(k in normalized_query for k in ["death", "last 5 over", "slog over", "16 to 20"]):
        return "Death"
    if any(k in normalized_query for k in ["powerplay", "power play", "first 6 over"]):
        return "Powerplay"
    if any(k in normalized_query for k in ["middle over", "middle phase"]):
        return "Middle"
    return None


def suggest_similar_players(name_hint: str) -> List[str]:
    """Return close canonical player matches using difflib for helpful error messages."""
    players = get_cached_entities()["players"]
    return get_close_matches(name_hint, players, n=3, cutoff=0.6)


def extract_season_year(normalized_query: str) -> Optional[int]:
    """Extract an IPL season year (2008-2025) if mentioned in the query."""
    m = re.search(r"\b(200[89]|201[0-9]|202[0-5])\b", normalized_query)
    return int(m.group(1)) if m else None
