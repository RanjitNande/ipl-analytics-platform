"""
Phase 3 (Step 3C): Shared Safe Analytics Query Layer

All 7 Streamlit dashboard modules and the Ask IPL engine call these exact same
parameterized, read-only SQLite functions—guaranteeing consistent cricket metrics,
sub-second performance, and zero arbitrary SQL execution.
"""

from contextlib import closing
import gzip
import os
import shutil
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_DB_PATH = PROJECT_ROOT / "data/gold/ipl_serving.db"
COMPRESSED_DB_PATH = PROJECT_ROOT / "data/gold/ipl_serving.db.gz"

# Strict whitelists prevent untrusted strings from ever entering SQL ORDER BY clauses
BAT_SORT_WHITELIST = {
    "runs": "runs DESC",
    "strike_rate": "strike_rate DESC",
    "batting_avg": "batting_avg DESC",
    "sixes": "sixes DESC",
    "fours": "fours DESC",
    "highest_score": "highest_score DESC",
    "hundreds": "hundreds DESC",
    "fifties": "fifties DESC",
}

BOWL_SORT_WHITELIST = {
    "wickets": "wickets DESC",
    "economy": "(economy IS NULL) ASC, economy ASC",
    "bowling_avg": "(bowling_avg IS NULL) ASC, bowling_avg ASC",
    "bowling_sr": "(bowling_sr IS NULL) ASC, bowling_sr ASC",
    "dot_ball_pct": "dot_ball_pct DESC",
}


def resolve_db_path() -> Path:
    """
    Return the active SQLite serving DB path.
    Uses local data/gold/ipl_serving.db when present; otherwise atomically extracts
    ipl_serving.db.gz into /tmp/ipl_serving.db whenever missing or newer (st_mtime).
    """
    if LOCAL_DB_PATH.exists():
        return LOCAL_DB_PATH

    if COMPRESSED_DB_PATH.exists():
        extracted = Path(tempfile.gettempdir()) / "ipl_serving.db"
        needs_extract = (
            not extracted.exists()
            or COMPRESSED_DB_PATH.stat().st_mtime > extracted.stat().st_mtime
        )
        if needs_extract:
            tmp_path = extracted.with_name(f"ipl_serving.db.tmp.{os.getpid()}.{threading.get_ident()}")
            try:
                with gzip.open(COMPRESSED_DB_PATH, "rb") as src, open(tmp_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                tmp_path.replace(extracted)
            except Exception:
                if tmp_path.exists():
                    tmp_path.unlink()
                raise
        return extracted

    raise FileNotFoundError(
        f"Serving DB not found at {LOCAL_DB_PATH} or {COMPRESSED_DB_PATH}. "
        "Run src/etl/build_sqlite.py first."
    )


def run_query(sql: str, params: Tuple[Any, ...] = ()) -> pd.DataFrame:
    """
    Execute a parameterized read-only SQL query and return a Pandas DataFrame.
    Opens a fresh read-only connection per call inside a closing() with-block
    so no global connection is ever shared across Streamlit threads.
    """
    db_path = resolve_db_path()
    with closing(sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)) as conn:
        return pd.read_sql_query(sql, conn, params=params)


# ---------------------------------------------------------------------------
# Metadata & Dropdown Helpers
# ---------------------------------------------------------------------------

def get_overview_kpis() -> Dict[str, Any]:
    """Return high-level IPL dataset KPIs (matches, seasons, runs, wickets, sixes, players)."""
    m = run_query(
        """
        SELECT COUNT(*) AS total_matches,
               MIN(season_year) AS first_season,
               MAX(season_year) AS last_season,
               COUNT(DISTINCT season_year) AS total_seasons,
               COUNT(DISTINCT venue) AS total_venues
        FROM matches
        """
    ).iloc[0]

    s = run_query(
        """
        SELECT SUM(total_runs) AS total_runs,
               SUM(total_sixes) AS total_sixes,
               SUM(total_fours) AS total_fours,
               SUM(total_wickets) AS total_wickets
        FROM gold_season_trends
        """
    ).iloc[0]

    p = run_query(
        """
        SELECT COUNT(*) AS total_players FROM (
            SELECT batsman AS player FROM gold_player_batting
            UNION
            SELECT bowler AS player FROM gold_player_bowling
        )
        """
    ).iloc[0]

    return {
        "total_matches": int(m["total_matches"]),
        "total_seasons": int(m["total_seasons"]),
        "season_range": f"{int(m['first_season'])}–{int(m['last_season'])}",
        "total_venues": int(m["total_venues"]),
        "total_runs": int(s["total_runs"]),
        "total_sixes": int(s["total_sixes"]),
        "total_fours": int(s["total_fours"]),
        "total_wickets": int(s["total_wickets"]),
        "total_players": int(p["total_players"]),
    }


def get_all_teams() -> List[str]:
    """Return sorted list of all 15 canonical IPL franchises."""
    df = run_query("SELECT team FROM gold_team_stats ORDER BY team ASC")
    return df["team"].tolist()


def get_all_venues() -> List[str]:
    """Return sorted list of all 36 canonical IPL venues."""
    df = run_query("SELECT venue FROM gold_venue_stats ORDER BY venue ASC")
    return df["venue"].tolist()


def get_all_seasons() -> List[int]:
    """Return sorted list of all IPL season years (2008-2025)."""
    df = run_query("SELECT season_year FROM gold_season_trends ORDER BY season_year ASC")
    return [int(y) for y in df["season_year"].tolist()]


def get_all_players() -> List[str]:
    """Return sorted list of all unique batters and bowlers."""
    df = run_query(
        """
        SELECT player FROM (
            SELECT batsman AS player FROM gold_player_batting
            UNION
            SELECT bowler AS player FROM gold_player_bowling
        )
        ORDER BY player ASC
        """
    )
    return df["player"].tolist()


# ---------------------------------------------------------------------------
# Module 1: Team Performance Analytics
# ---------------------------------------------------------------------------

def get_team_stats(team: Optional[str] = None) -> pd.DataFrame:
    """Return overall team stats from gold_team_stats (all teams or one specific team)."""
    if team:
        return run_query("SELECT * FROM gold_team_stats WHERE team = ?", (team,))
    return run_query("SELECT * FROM gold_team_stats ORDER BY wins DESC")


def get_team_phase_stats(
    match_phase: Optional[str] = None,
    team: Optional[str] = None,
) -> pd.DataFrame:
    """Return team batting/bowling phase splits (Powerplay, Middle, Death)."""
    clauses = []
    params: List[Any] = []
    if match_phase:
        clauses.append("match_phase = ?")
        params.append(match_phase)
    if team:
        clauses.append("team = ?")
        params.append(team)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT *
        FROM gold_team_phase_stats
        {where_sql}
        ORDER BY net_phase_rr DESC
    """
    return run_query(sql, tuple(params))


def get_team_season_performance(team: str) -> pd.DataFrame:
    """Return season-by-season matches played and wins for one canonical team."""
    return run_query(
        """
        SELECT season_year,
               COUNT(*) AS matches_played,
               SUM(CASE WHEN effective_winner = ? THEN 1 ELSE 0 END) AS wins,
               SUM(CASE WHEN is_no_result = 0 AND effective_winner != ? THEN 1 ELSE 0 END) AS losses,
               SUM(is_no_result) AS no_results
        FROM matches
        WHERE team1 = ? OR team2 = ?
        GROUP BY season_year
        ORDER BY season_year ASC
        """,
        (team, team, team, team),
    )


# ---------------------------------------------------------------------------
# Module 2: Player Performance Analytics
# ---------------------------------------------------------------------------

def get_player_batting_stats(
    player: Optional[str] = None,
    min_innings: int = 1,
    sort_by: str = "runs",
    limit: int = 20,
) -> pd.DataFrame:
    """Return career batting stats for one player or a filtered leaderboard."""
    if player:
        return run_query("SELECT * FROM gold_player_batting WHERE batsman = ?", (player,))

    order_clause = BAT_SORT_WHITELIST.get(sort_by, "runs DESC")
    sql = f"""
        SELECT *
        FROM gold_player_batting
        WHERE innings >= ?
        ORDER BY {order_clause}
        LIMIT ?
    """
    return run_query(sql, (int(min_innings), int(limit)))


def get_player_bowling_stats(
    player: Optional[str] = None,
    min_innings: int = 1,
    min_balls: int = 0,
    sort_by: str = "wickets",
    limit: int = 20,
) -> pd.DataFrame:
    """Return career bowling stats for one player or a filtered leaderboard."""
    if player:
        return run_query("SELECT * FROM gold_player_bowling WHERE bowler = ?", (player,))

    order_clause = BOWL_SORT_WHITELIST.get(sort_by, "wickets DESC")
    sql = f"""
        SELECT *
        FROM gold_player_bowling
        WHERE innings >= ? AND legal_balls >= ?
        ORDER BY {order_clause}
        LIMIT ?
    """
    return run_query(sql, (int(min_innings), int(min_balls), int(limit)))


def get_phase_bowling_leaderboard(
    match_phase: str = "Death",
    min_balls: int = 300,
    limit: int = 15,
) -> pd.DataFrame:
    """Return top bowlers for any match phase (Powerplay, Middle, Death) ranked by economy."""
    safe_phase = match_phase if match_phase in ("Powerplay", "Middle", "Death") else "Death"
    return run_query(
        """
        SELECT bowler, innings, overs, legal_balls, runs_conceded,
               wickets, economy, bowling_sr, dot_ball_pct
        FROM gold_bowler_phase_stats
        WHERE match_phase = ? AND legal_balls >= ?
        ORDER BY (economy IS NULL) ASC, economy ASC, wickets DESC
        LIMIT ?
        """,
        (safe_phase, int(min_balls), int(limit)),
    )


def get_player_phase_splits(player: str) -> Dict[str, pd.DataFrame]:
    """Return both batting and bowling Powerplay/Middle/Death splits for a player."""
    bat = run_query(
        """
        SELECT match_phase, innings, runs, balls_faced, fours, sixes, strike_rate, dot_ball_pct
        FROM gold_batter_phase_stats
        WHERE batsman = ?
        ORDER BY CASE match_phase WHEN 'Powerplay' THEN 1 WHEN 'Middle' THEN 2 ELSE 3 END
        """,
        (player,),
    )
    bowl = run_query(
        """
        SELECT match_phase, innings, overs, runs_conceded, wickets, economy, bowling_sr, dot_ball_pct
        FROM gold_bowler_phase_stats
        WHERE bowler = ?
        ORDER BY CASE match_phase WHEN 'Powerplay' THEN 1 WHEN 'Middle' THEN 2 ELSE 3 END
        """,
        (player,),
    )
    return {"batting": bat, "bowling": bowl}


def get_player_batting_vs_team(player: str, opponent_team: str) -> Dict[str, Any]:
    """
    Return complete historical batting stats for a batter against a specific opponent team.
    Uses indexed deliveries (excluding Super Overs) and excludes 'retired hurt' from dismissals.
    """
    summary_df = run_query(
        """
        SELECT COUNT(DISTINCT match_id) AS innings,
               COALESCE(SUM(batsman_runs), 0) AS runs,
               COALESCE(SUM(is_batter_ball), 0) AS balls_faced,
               COALESCE(SUM(is_four), 0) AS fours,
               COALESCE(SUM(is_six), 0) AS sixes
        FROM deliveries
        WHERE is_super_over = 0
          AND batsman = ?
          AND bowling_team = ?
        """,
        (player, opponent_team),
    )

    dismiss_df = run_query(
        """
        SELECT COUNT(*) AS dismissals
        FROM deliveries
        WHERE is_super_over = 0
          AND player_dismissed = ?
          AND bowling_team = ?
          AND LOWER(COALESCE(dismissal_kind, '')) != 'retired hurt'
        """,
        (player, opponent_team),
    )

    innings_df = run_query(
        """
        SELECT d.match_id,
               d.season_year,
               m.match_date,
               m.venue,
               SUM(d.batsman_runs) AS runs,
               SUM(d.is_batter_ball) AS balls,
               SUM(d.is_four) AS fours,
               SUM(d.is_six) AS sixes
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0
          AND d.batsman = ?
          AND d.bowling_team = ?
        GROUP BY d.match_id, d.season_year, m.match_date, m.venue
        ORDER BY m.match_date DESC
        """,
        (player, opponent_team),
    )

    row = summary_df.iloc[0]
    innings = int(row["innings"])
    runs = int(row["runs"])
    balls = int(row["balls_faced"])
    dismissals = int(dismiss_df.iloc[0]["dismissals"])

    avg = round(runs / dismissals, 2) if dismissals > 0 else None
    sr = round((runs * 100.0) / balls, 2) if balls > 0 else 0.0
    highest = int(innings_df["runs"].max()) if not innings_df.empty else 0
    fifties = int(((innings_df["runs"] >= 50) & (innings_df["runs"] < 100)).sum()) if not innings_df.empty else 0
    hundreds = int((innings_df["runs"] >= 100).sum()) if not innings_df.empty else 0

    return {
        "player": player,
        "opponent_team": opponent_team,
        "innings": innings,
        "runs": runs,
        "balls_faced": balls,
        "dismissals": dismissals,
        "batting_avg": avg,
        "strike_rate": sr,
        "fours": int(row["fours"]),
        "sixes": int(row["sixes"]),
        "highest_score": highest,
        "fifties": fifties,
        "hundreds": hundreds,
        "innings_history": innings_df,
    }


def compare_two_players(player1: str, player2: str) -> Dict[str, pd.DataFrame]:
    """Return side-by-side career batting and bowling comparison tables for two players."""
    bat = run_query(
        """
        SELECT batsman AS player, innings, runs, balls_faced, batting_avg,
               strike_rate, fours, sixes, fifties, hundreds, highest_score
        FROM gold_player_batting
        WHERE batsman IN (?, ?)
        """,
        (player1, player2),
    )
    bowl = run_query(
        """
        SELECT bowler AS player, innings, overs, runs_conceded, wickets,
               economy, bowling_avg, bowling_sr, dot_ball_pct, four_w_hauls, five_w_hauls
        FROM gold_player_bowling
        WHERE bowler IN (?, ?)
        """,
        (player1, player2),
    )
    return {"batting": bat, "bowling": bowl}


# ---------------------------------------------------------------------------
# Module 3: Venue Analytics
# ---------------------------------------------------------------------------

def get_venue_stats(venue: Optional[str] = None, min_matches: int = 1) -> pd.DataFrame:
    """Return venue scoring and bat-first vs chase win statistics."""
    if venue:
        return run_query("SELECT * FROM gold_venue_stats WHERE venue = ?", (venue,))
    return run_query(
        """
        SELECT *
        FROM gold_venue_stats
        WHERE matches_played >= ?
        ORDER BY matches_played DESC
        """,
        (int(min_matches),),
    )


# ---------------------------------------------------------------------------
# Module 4: Toss Impact Analysis
# ---------------------------------------------------------------------------

def get_toss_impact(season_year: Optional[int] = None) -> pd.DataFrame:
    """Return toss decision counts and toss-winner match win percentages."""
    if season_year is not None:
        return run_query(
            "SELECT * FROM gold_toss_impact WHERE season_year = ? ORDER BY toss_decision",
            (int(season_year),),
        )
    return run_query("SELECT * FROM gold_toss_impact ORDER BY season_year ASC, toss_decision ASC")


def get_toss_overall_summary() -> pd.DataFrame:
    """Return overall bat-vs-field toss impact summary across all IPL seasons."""
    return run_query(
        """
        SELECT toss_decision,
               SUM(matches) AS matches,
               SUM(toss_winner_won) AS toss_winner_won,
               ROUND((SUM(toss_winner_won) * 100.0) / SUM(matches), 2) AS toss_win_pct
        FROM gold_toss_impact
        GROUP BY toss_decision
        ORDER BY matches DESC
        """
    )


# ---------------------------------------------------------------------------
# Module 5: Ball-by-Ball Analytics (Strictly Paginated)
# ---------------------------------------------------------------------------

def get_match_list(
    season_year: Optional[int] = None,
    team: Optional[str] = None,
    limit: int = 100,
) -> pd.DataFrame:
    """Return recent matches matching optional season/team filters for match selector dropdowns."""
    clauses = []
    params: List[Any] = []
    if season_year is not None:
        clauses.append("season_year = ?")
        params.append(int(season_year))
    if team:
        clauses.append("(team1 = ? OR team2 = ?)")
        params.extend([team, team])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(int(limit))
    sql = f"""
        SELECT match_id, season_year, match_date, team1, team2, venue, effective_winner
        FROM matches
        {where_sql}
        ORDER BY match_date DESC, match_id DESC
        LIMIT ?
    """
    return run_query(sql, tuple(params))


def get_ball_by_ball_page(
    match_id: Optional[int] = None,
    team: Optional[str] = None,
    batsman: Optional[str] = None,
    bowler: Optional[str] = None,
    season_year: Optional[int] = None,
    match_phase: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
) -> Tuple[pd.DataFrame, int]:
    """
    Return a single paginated slice of ball-by-ball deliveries plus total matching row count.
    Never loads the full 278k deliveries table into memory.
    """
    clauses = []
    params: List[Any] = []
    if match_id is not None:
        clauses.append("match_id = ?")
        params.append(int(match_id))
    if team:
        clauses.append("(batting_team = ? OR bowling_team = ?)")
        params.extend([team, team])
    if batsman:
        clauses.append("batsman = ?")
        params.append(batsman)
    if bowler:
        clauses.append("bowler = ?")
        params.append(bowler)
    if season_year is not None:
        clauses.append("season_year = ?")
        params.append(int(season_year))
    if match_phase:
        clauses.append("match_phase = ?")
        params.append(match_phase)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    total_rows = int(
        run_query(f"SELECT COUNT(*) AS cnt FROM deliveries {where_sql}", tuple(params)).iloc[0]["cnt"]
    )

    safe_page = max(1, int(page))
    safe_size = min(200, max(10, int(page_size)))
    offset = (safe_page - 1) * safe_size

    data_sql = f"""
        SELECT match_id, season_year, inning, over_number, ball, match_phase,
               batting_team, bowling_team, batsman, bowler,
               batsman_runs, extras, total_runs, dismissal_kind, player_dismissed
        FROM deliveries
        {where_sql}
        ORDER BY season_year DESC, match_id DESC, inning ASC, over_number ASC, ball ASC
        LIMIT ? OFFSET ?
    """
    df = run_query(data_sql, tuple(params + [safe_size, offset]))
    return df, total_rows


# ---------------------------------------------------------------------------
# Module 6: Head-to-Head Analysis
# ---------------------------------------------------------------------------

def get_head_to_head(team_a: str, team_b: str) -> pd.DataFrame:
    """Return head-to-head summary between two canonical teams."""
    return run_query(
        """
        SELECT *
        FROM gold_head_to_head
        WHERE team_a = ? AND team_b = ?
        """,
        (team_a, team_b),
    )


def get_h2h_recent_matches(team_a: str, team_b: str, limit: int = 10) -> pd.DataFrame:
    """Return the most recent meetings between two canonical teams."""
    return run_query(
        """
        SELECT match_id, season_year, match_date, venue, toss_winner, toss_decision,
               effective_winner, winner_runs, winner_wickets, player_of_match
        FROM matches
        WHERE (team1 = ? AND team2 = ?) OR (team1 = ? AND team2 = ?)
        ORDER BY match_date DESC
        LIMIT ?
        """,
        (team_a, team_b, team_b, team_a, int(limit)),
    )


# ---------------------------------------------------------------------------
# Module 7: IPL Season Trends
# ---------------------------------------------------------------------------

def get_season_trends(start_year: int = 2008, end_year: int = 2025) -> pd.DataFrame:
    """Return season-by-season IPL scoring and leader trends within a year range."""
    return run_query(
        """
        SELECT *
        FROM gold_season_trends
        WHERE season_year BETWEEN ? AND ?
        ORDER BY season_year ASC
        """,
        (int(start_year), int(end_year)),
    )


def _run_smoke_tests() -> None:
    """Verify all 7 analytics modules and measure real query latency in milliseconds."""
    print("=" * 72)
    print("SHARED ANALYTICS QUERIES — 7-MODULE SMOKE & LATENCY TEST")
    print("=" * 72)

    tests = [
        ("Overview KPIs", lambda: get_overview_kpis()),
        ("Mod 1: Team Stats (15 rows)", lambda: get_team_stats()),
        ("Mod 1: Best Death-Over Teams", lambda: get_team_phase_stats("Death").head(3)),
        ("Mod 2: JJ Bumrah Bowling", lambda: get_player_bowling_stats(player="JJ Bumrah")),
        ("Mod 2: B Kumar Wickets", lambda: get_player_bowling_stats(player="B Kumar")),
        ("Mod 2: Most Sixes Top 5", lambda: get_player_batting_stats(sort_by="sixes", limit=5)),
        ("Mod 2: Best Death Bowlers", lambda: get_phase_bowling_leaderboard("Death", min_balls=300, limit=5)),
        ("Mod 2: Bowling Avg NULL-last", lambda: get_player_bowling_stats(min_balls=300, sort_by="bowling_avg", limit=5)),
        ("Mod 2: V Kohli vs CSK", lambda: get_player_batting_vs_team("V Kohli", "Chennai Super Kings")),
        ("Mod 2: Compare Kohli vs Rohit", lambda: compare_two_players("V Kohli", "RG Sharma")),
        ("Mod 3: Venue Stats (36 rows)", lambda: get_venue_stats()),
        ("Mod 4: Toss Overall Summary", lambda: get_toss_overall_summary()),
        ("Mod 5: Ball-by-Ball Page 1", lambda: get_ball_by_ball_page(season_year=2025, match_phase="Death", page=1, page_size=20)),
        ("Mod 6: MI vs CSK H2H", lambda: get_head_to_head("Mumbai Indians", "Chennai Super Kings")),
        ("Mod 7: Season Trends (18 rows)", lambda: get_season_trends()),
    ]

    for label, fn in tests:
        t0 = time.perf_counter()
        res = fn()
        ms = (time.perf_counter() - t0) * 1000
        if isinstance(res, pd.DataFrame):
            summary = f"{len(res)} rows"
        elif isinstance(res, tuple):
            summary = f"{len(res[0])} rows on page (total {res[1]:,})"
        elif isinstance(res, dict) and "runs" in res:
            summary = f"{res['innings']} inn, {res['runs']} runs, avg {res['batting_avg']}, SR {res['strike_rate']}, {res['sixes']} sixes"
        elif isinstance(res, dict) and "total_matches" in res:
            summary = f"{res['total_matches']} matches, {res['total_runs']:,} runs, {res['total_players']} players"
        else:
            summary = f"keys={list(res.keys())}"
        print(f"  {label:<32} | {ms:6.2f} ms | {summary}")

    top_bavg = get_player_bowling_stats(min_balls=300, sort_by="bowling_avg", limit=5)
    assert pd.notna(top_bavg.iloc[0]["bowling_avg"]) and top_bavg.iloc[0]["wickets"] > 0, (
        "NULL-last bowling_avg check (min_balls=300) failed!"
    )
    top_bavg_all = get_player_bowling_stats(min_balls=0, sort_by="bowling_avg", limit=5)
    assert pd.notna(top_bavg_all.iloc[0]["bowling_avg"]) and top_bavg_all.iloc[0]["wickets"] > 0, (
        "NULL-last bowling_avg check (min_balls=0, incl. 0-wicket bowlers) failed!"
    )
    print(f"  NULL-last check PASS | Top bowler by avg (min 300 balls): {top_bavg.iloc[0]['bowler']} ({top_bavg.iloc[0]['bowling_avg']}, {int(top_bavg.iloc[0]['wickets'])} wkts)")
    print("ALL 7 ANALYTICS MODULES VERIFIED!")
    print("=" * 72)


if __name__ == "__main__":
    _run_smoke_tests()


# ---------------------------------------------------------------------------
# Phase 6+ Visual & Matchup Upgrades (Strictly Grounded in Existing SQLite)
# ---------------------------------------------------------------------------

TEAM_SHORT_CODES: Dict[str, str] = {
    "Mumbai Indians": "MI",
    "Chennai Super Kings": "CSK",
    "Royal Challengers Bengaluru": "RCB",
    "Kolkata Knight Riders": "KKR",
    "Sunrisers Hyderabad": "SRH",
    "Rajasthan Royals": "RR",
    "Delhi Capitals": "DC",
    "Punjab Kings": "PBKS",
    "Gujarat Titans": "GT",
    "Lucknow Super Giants": "LSG",
    "Deccan Chargers": "DEC",
    "Gujarat Lions": "GL",
    "Pune Warriors": "PWI",
    "Rising Pune Supergiant": "RPS",
    "Kochi Tuskers Kerala": "KTK",
}


def get_team_short_code(team_name: Optional[str]) -> str:
    """Return official-style short alias (MI, CSK, RCB, etc.) for a canonical team."""
    if not team_name or pd.isna(team_name):
        return "-"
    return TEAM_SHORT_CODES.get(str(team_name), str(team_name)[:3].upper())


def get_season_champions() -> pd.DataFrame:
    """
    Derive each IPL season's champion from the final decided match of that season_year
    (latest match_date, then highest match_id). Clearly reflects the season final winner.
    """
    df = run_query(
        """
        WITH ranked AS (
            SELECT season_year,
                   match_date,
                   match_id,
                   effective_winner AS champion,
                   CASE
                       WHEN effective_winner = team1 THEN team2
                       ELSE team1
                   END AS runner_up,
                   venue AS final_venue,
                   ROW_NUMBER() OVER (
                       PARTITION BY season_year
                       ORDER BY match_date DESC, match_id DESC
                   ) AS rn
            FROM matches
            WHERE is_no_result = 0 AND effective_winner IS NOT NULL
        )
        SELECT season_year, champion, runner_up, match_date AS final_date, final_venue
        FROM ranked
        WHERE rn = 1
        ORDER BY season_year ASC
        """
    )
    if not df.empty:
        df["champion_short"] = df["champion"].map(get_team_short_code)
        df["runner_up_short"] = df["runner_up"].map(get_team_short_code)
    return df


def get_players_by_context(
    season_year: Optional[int] = None,
    team: Optional[str] = None,
    match_phase: Optional[str] = None,
    role: str = "all",
) -> List[str]:
    """
    Return players active within the selected season/team/phase context.
    role='all' unions batters and bowlers so all-rounders are always included.
    """
    def _build_where(team_col: str) -> Tuple[str, List[Any]]:
        clauses = []
        params: List[Any] = []
        if season_year is not None:
            clauses.append("season_year = ?")
            params.append(int(season_year))
        if team:
            clauses.append(f"{team_col} = ?")
            params.append(team)
        if match_phase:
            clauses.append("match_phase = ?")
            params.append(match_phase)
        return (f"WHERE {' AND '.join(clauses)}" if clauses else ""), params

    if role == "all":
        w_bat, p_bat = _build_where("batting_team")
        w_bowl, p_bowl = _build_where("bowling_team")
        sql = f"""
            SELECT player FROM (
                SELECT DISTINCT batsman AS player FROM deliveries {w_bat}
                UNION
                SELECT DISTINCT bowler AS player FROM deliveries {w_bowl}
            )
            ORDER BY player ASC
        """
        df = run_query(sql, tuple(p_bat + p_bowl))
        return df["player"].tolist()

    col = "batsman" if role == "batsman" else "bowler"
    team_col = "batting_team" if role == "batsman" else "bowling_team"
    w_sql, params = _build_where(team_col)
    df = run_query(f"SELECT DISTINCT {col} AS player FROM deliveries {w_sql} ORDER BY player ASC", tuple(params))
    return df["player"].tolist()


def get_batters_against_bowler(bowler: str, min_balls: int = 1) -> List[str]:
    """Return batters who have actually faced the selected bowler in IPL."""
    df = run_query(
        """
        SELECT batsman, SUM(is_batter_ball) AS balls
        FROM deliveries
        WHERE is_super_over = 0 AND bowler = ?
        GROUP BY batsman
        HAVING SUM(is_batter_ball) >= ?
        ORDER BY balls DESC, batsman ASC
        """,
        (bowler, int(min_balls)),
    )
    return df["batsman"].tolist()


def get_bowlers_against_batter(batter: str, min_balls: int = 1) -> List[str]:
    """Return bowlers who have actually bowled to the selected batter in IPL."""
    df = run_query(
        """
        SELECT bowler, SUM(is_batter_ball) AS balls
        FROM deliveries
        WHERE is_super_over = 0 AND batsman = ?
        GROUP BY bowler
        HAVING SUM(is_batter_ball) >= ?
        ORDER BY balls DESC, bowler ASC
        """,
        (batter, int(min_balls)),
    )
    return df["bowler"].tolist()


def get_player_bowling_vs_team(bowler: str, opponent_team: str) -> Dict[str, Any]:
    """
    Return complete historical bowling stats for a bowler against a specific opponent team.
    Uses indexed deliveries (idx_deliv_bowler_batteam), excluding Super Overs.
    """
    summary_df = run_query(
        """
        SELECT COUNT(DISTINCT match_id) AS innings,
               COALESCE(SUM(is_legal_ball), 0) AS legal_balls,
               COALESCE(SUM(bowler_runs_conceded), 0) AS runs_conceded,
               COALESCE(SUM(is_bowler_wicket), 0) AS wickets,
               COALESCE(SUM(is_dot_ball), 0) AS dot_balls,
               COALESCE(SUM(is_four), 0) AS fours_conceded,
               COALESCE(SUM(is_six), 0) AS sixes_conceded
        FROM deliveries
        WHERE is_super_over = 0
          AND bowler = ?
          AND batting_team = ?
        """,
        (bowler, opponent_team),
    )

    spells_df = run_query(
        """
        SELECT d.match_id,
               d.season_year,
               m.match_date,
               m.venue,
               ROUND(SUM(d.is_legal_ball) / 6.0, 2) AS overs,
               SUM(d.bowler_runs_conceded) AS runs,
               SUM(d.is_bowler_wicket) AS wickets,
               SUM(d.is_dot_ball) AS dots
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0
          AND d.bowler = ?
          AND d.batting_team = ?
        GROUP BY d.match_id, d.season_year, m.match_date, m.venue
        ORDER BY m.match_date DESC
        """,
        (bowler, opponent_team),
    )

    r = summary_df.iloc[0]
    balls = int(r["legal_balls"])
    runs = int(r["runs_conceded"])
    wkts = int(r["wickets"])
    dots = int(r["dot_balls"])

    return {
        "bowler": bowler,
        "opponent_team": opponent_team,
        "innings": int(r["innings"]),
        "legal_balls": balls,
        "overs": round(balls / 6.0, 2),
        "runs_conceded": runs,
        "wickets": wkts,
        "economy": round(runs / (balls / 6.0), 2) if balls > 0 else None,
        "bowling_avg": round(runs / wkts, 2) if wkts > 0 else None,
        "bowling_sr": round(balls / wkts, 2) if wkts > 0 else None,
        "dot_ball_pct": round((dots * 100.0) / balls, 2) if balls > 0 else 0.0,
        "fours_conceded": int(r["fours_conceded"]),
        "sixes_conceded": int(r["sixes_conceded"]),
        "spells_history": spells_df,
    }


def get_bowler_vs_batter(bowler: str, batter: str) -> Dict[str, Any]:
    """
    Return complete Bowler vs Batter head-to-head matchup stats (excluding Super Overs).
    Uses bowler-credited wickets on player_dismissed == batter for exact matchup dismissals.
    """
    summary_df = run_query(
        """
        SELECT COUNT(DISTINCT match_id) AS matches,
               COALESCE(SUM(is_batter_ball), 0) AS balls_faced,
               COALESCE(SUM(is_legal_ball), 0) AS legal_balls,
               COALESCE(SUM(batsman_runs), 0) AS runs_scored,
               COALESCE(SUM(bowler_runs_conceded), 0) AS bowler_runs,
               COALESCE(SUM(is_dot_ball), 0) AS dot_balls,
               COALESCE(SUM(is_four), 0) AS fours,
               COALESCE(SUM(is_six), 0) AS sixes,
               COALESCE(SUM(CASE WHEN is_bowler_wicket = 1 AND player_dismissed = ? THEN 1 ELSE 0 END), 0) AS dismissals
        FROM deliveries
        WHERE is_super_over = 0
          AND bowler = ?
          AND batsman = ?
        """,
        (batter, bowler, batter),
    )

    phase_df = run_query(
        """
        SELECT match_phase,
               SUM(is_batter_ball) AS balls,
               SUM(batsman_runs) AS runs,
               SUM(CASE WHEN is_bowler_wicket = 1 AND player_dismissed = ? THEN 1 ELSE 0 END) AS dismissals,
               SUM(is_dot_ball) AS dots,
               SUM(is_four) AS fours,
               SUM(is_six) AS sixes
        FROM deliveries
        WHERE is_super_over = 0
          AND bowler = ?
          AND batsman = ?
        GROUP BY match_phase
        ORDER BY CASE match_phase WHEN 'Powerplay' THEN 1 WHEN 'Middle' THEN 2 ELSE 3 END
        """,
        (batter, bowler, batter),
    )

    r = summary_df.iloc[0]
    balls = int(r["balls_faced"])
    legal_balls = int(r["legal_balls"])
    runs = int(r["runs_scored"])
    b_runs = int(r["bowler_runs"])
    outs = int(r["dismissals"])
    dots = int(r["dot_balls"])
    fours = int(r["fours"])
    sixes = int(r["sixes"])

    return {
        "bowler": bowler,
        "batter": batter,
        "matches": int(r["matches"]),
        "balls": balls,
        "runs": runs,
        "dismissals": outs,
        "dot_balls": dots,
        "dot_ball_pct": round((dots * 100.0) / legal_balls, 2) if legal_balls > 0 else 0.0,
        "fours": fours,
        "sixes": sixes,
        "boundary_pct": round(((fours + sixes) * 100.0) / balls, 2) if balls > 0 else 0.0,
        "strike_rate": round((runs * 100.0) / balls, 2) if balls > 0 else 0.0,
        "economy": round(b_runs / (legal_balls / 6.0), 2) if legal_balls > 0 else None,
        "batting_avg": round(runs / outs, 2) if outs > 0 else None,
        "phase_breakdown": phase_df,
    }


def get_venue_detail_bundle(venue: str) -> Dict[str, Any]:
    """
    Return full grounded intelligence for one selected venue:
    Gold summary, venue toss bias, top run-scorers, top wicket-takers, and recent matches.
    """
    summary = get_venue_stats(venue=venue)
    toss_df = run_query(
        """
        SELECT toss_decision,
               COUNT(*) AS matches,
               SUM(CASE WHEN toss_winner = effective_winner THEN 1 ELSE 0 END) AS toss_winner_won,
               ROUND((SUM(CASE WHEN toss_winner = effective_winner THEN 1 ELSE 0 END) * 100.0) / COUNT(*), 2) AS toss_win_pct
        FROM matches
        WHERE venue = ? AND is_no_result = 0
        GROUP BY toss_decision
        ORDER BY matches DESC
        """,
        (venue,),
    )
    top_batters = run_query(
        """
        SELECT d.batsman,
               COUNT(DISTINCT d.match_id) AS innings,
               SUM(d.batsman_runs) AS runs,
               ROUND((SUM(d.batsman_runs) * 100.0) / NULLIF(SUM(d.is_batter_ball), 0), 2) AS strike_rate,
               SUM(d.is_six) AS sixes
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0 AND m.venue = ?
        GROUP BY d.batsman
        ORDER BY runs DESC
        LIMIT 8
        """,
        (venue,),
    )
    top_bowlers = run_query(
        """
        SELECT d.bowler,
               COUNT(DISTINCT d.match_id) AS innings,
               SUM(d.is_bowler_wicket) AS wickets,
               ROUND(SUM(d.bowler_runs_conceded) / NULLIF(SUM(d.is_legal_ball) / 6.0, 0), 2) AS economy
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0 AND m.venue = ?
        GROUP BY d.bowler
        ORDER BY wickets DESC, economy ASC
        LIMIT 8
        """,
        (venue,),
    )
    recent_matches = run_query(
        """
        SELECT season_year, match_date, team1, team2, toss_winner, toss_decision,
               effective_winner, player_of_match
        FROM matches
        WHERE venue = ?
        ORDER BY match_date DESC
        LIMIT 10
        """,
        (venue,),
    )
    return {
        "summary": summary,
        "toss": toss_df,
        "top_batters": top_batters,
        "top_bowlers": top_bowlers,
        "recent_matches": recent_matches,
    }


def get_player_radar_metrics(player: str) -> Dict[str, Any]:
    """
    Build 6 normalized (0-100) axes for the reference-style 6-axis Scatterpolar radar.
    Uses batting axes for batters/all-rounders and bowling axes for specialist bowlers.
    """
    bat = get_player_batting_stats(player=player)
    bowl = get_player_bowling_stats(player=player)
    bowl_balls = int(bowl.iloc[0]["legal_balls"]) if not bowl.empty else 0
    bat_balls = int(bat.iloc[0]["balls_faced"]) if not bat.empty else 0

    def clamp100(val: float) -> float:
        return round(max(0.0, min(100.0, val)), 1)

    if not bowl.empty and bowl_balls > bat_balls:
        r = bowl.iloc[0]
        econ = float(r["economy"]) if pd.notna(r["economy"]) else 10.0
        bavg = float(r["bowling_avg"]) if pd.notna(r["bowling_avg"]) else 45.0
        bsr = float(r["bowling_sr"]) if pd.notna(r["bowling_sr"]) else 30.0
        return {
            "role": "Bowler",
            "axes": ["Wickets", "Economy", "Strike Rate", "Dot Ball %", "Average", "Workload"],
            "values": [
                clamp100((float(r["wickets"]) / 200.0) * 100.0),
                clamp100(((11.0 - econ) / 5.0) * 100.0),
                clamp100(((32.0 - bsr) / 18.0) * 100.0),
                clamp100((float(r["dot_ball_pct"]) / 50.0) * 100.0),
                clamp100(((45.0 - bavg) / 28.0) * 100.0),
                clamp100((float(r["overs"]) / 650.0) * 100.0),
            ],
        }

    if not bat.empty:
        r = bat.iloc[0]
        bavg = float(r["batting_avg"]) if pd.notna(r["batting_avg"]) else 20.0
        sr = float(r["strike_rate"]) if pd.notna(r["strike_rate"]) else 100.0
        balls = max(1.0, float(r["balls_faced"]))
        boundary_pct = ((float(r["fours"]) + float(r["sixes"])) * 100.0) / balls
        return {
            "role": "Batter",
            "axes": ["Runs", "Average", "Strike Rate", "Power (6s)", "Boundary %", "Low Dots"],
            "values": [
                clamp100((float(r["runs"]) / 7500.0) * 100.0),
                clamp100((bavg / 45.0) * 100.0),
                clamp100(((sr - 90.0) / 80.0) * 100.0),
                clamp100((float(r["sixes"]) / 300.0) * 100.0),
                clamp100((boundary_pct / 25.0) * 100.0),
                clamp100(((55.0 - float(r["dot_ball_pct"])) / 35.0) * 100.0),
            ],
        }

    return {"role": "Player", "axes": [], "values": []}


# ---------------------------------------------------------------------------
# Phase 6+ Visual & Matchup Upgrades (Strictly Grounded in Existing SQLite)
# ---------------------------------------------------------------------------

TEAM_SHORT_CODES: Dict[str, str] = {
    "Mumbai Indians": "MI",
    "Chennai Super Kings": "CSK",
    "Royal Challengers Bengaluru": "RCB",
    "Kolkata Knight Riders": "KKR",
    "Sunrisers Hyderabad": "SRH",
    "Rajasthan Royals": "RR",
    "Delhi Capitals": "DC",
    "Punjab Kings": "PBKS",
    "Gujarat Titans": "GT",
    "Lucknow Super Giants": "LSG",
    "Deccan Chargers": "DEC",
    "Gujarat Lions": "GL",
    "Pune Warriors": "PWI",
    "Rising Pune Supergiant": "RPS",
    "Kochi Tuskers Kerala": "KTK",
}


def get_team_short_code(team_name: Optional[str]) -> str:
    """Return official-style short alias (MI, CSK, RCB, etc.) for a canonical team."""
    if not team_name or pd.isna(team_name):
        return "-"
    return TEAM_SHORT_CODES.get(str(team_name), str(team_name)[:3].upper())


def get_season_champions() -> pd.DataFrame:
    """
    Derive each IPL season's champion from the final decided match of that season_year
    (latest match_date, then highest match_id). Clearly reflects the season final winner.
    """
    df = run_query(
        """
        WITH ranked AS (
            SELECT season_year,
                   match_date,
                   match_id,
                   effective_winner AS champion,
                   CASE
                       WHEN effective_winner = team1 THEN team2
                       ELSE team1
                   END AS runner_up,
                   venue AS final_venue,
                   ROW_NUMBER() OVER (
                       PARTITION BY season_year
                       ORDER BY match_date DESC, match_id DESC
                   ) AS rn
            FROM matches
            WHERE is_no_result = 0 AND effective_winner IS NOT NULL
        )
        SELECT season_year, champion, runner_up, match_date AS final_date, final_venue
        FROM ranked
        WHERE rn = 1
        ORDER BY season_year ASC
        """
    )
    if not df.empty:
        df["champion_short"] = df["champion"].map(get_team_short_code)
        df["runner_up_short"] = df["runner_up"].map(get_team_short_code)
    return df


def get_players_by_context(
    season_year: Optional[int] = None,
    team: Optional[str] = None,
    match_phase: Optional[str] = None,
    role: str = "batsman",
) -> List[str]:
    """
    Return only players who actually batted or bowled within the active filter context.
    Prevents dumping all 768 players when a user filters by a specific team or season.
    """
    col = "batsman" if role == "batsman" else "bowler"
    team_col = "batting_team" if role == "batsman" else "bowling_team"
    clauses = []
    params: List[Any] = []

    if season_year is not None:
        clauses.append("season_year = ?")
        params.append(int(season_year))
    if team:
        clauses.append(f"{team_col} = ?")
        params.append(team)
    if match_phase:
        clauses.append("match_phase = ?")
        params.append(match_phase)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    df = run_query(f"SELECT DISTINCT {col} AS player FROM deliveries {where_sql} ORDER BY player ASC", tuple(params))
    return df["player"].tolist()


def get_batters_against_bowler(bowler: str, min_balls: int = 1) -> List[str]:
    """Return batters who have actually faced the selected bowler in IPL."""
    df = run_query(
        """
        SELECT batsman, SUM(is_batter_ball) AS balls
        FROM deliveries
        WHERE is_super_over = 0 AND bowler = ?
        GROUP BY batsman
        HAVING SUM(is_batter_ball) >= ?
        ORDER BY balls DESC, batsman ASC
        """,
        (bowler, int(min_balls)),
    )
    return df["batsman"].tolist()


def get_bowlers_against_batter(batter: str, min_balls: int = 1) -> List[str]:
    """Return bowlers who have actually bowled to the selected batter in IPL."""
    df = run_query(
        """
        SELECT bowler, SUM(is_batter_ball) AS balls
        FROM deliveries
        WHERE is_super_over = 0 AND batsman = ?
        GROUP BY bowler
        HAVING SUM(is_batter_ball) >= ?
        ORDER BY balls DESC, bowler ASC
        """,
        (batter, int(min_balls)),
    )
    return df["bowler"].tolist()


def get_player_bowling_vs_team(bowler: str, opponent_team: str) -> Dict[str, Any]:
    """
    Return complete historical bowling stats for a bowler against a specific opponent team.
    Uses indexed deliveries (idx_deliv_bowler_batteam), excluding Super Overs.
    """
    summary_df = run_query(
        """
        SELECT COUNT(DISTINCT match_id) AS innings,
               COALESCE(SUM(is_legal_ball), 0) AS legal_balls,
               COALESCE(SUM(bowler_runs_conceded), 0) AS runs_conceded,
               COALESCE(SUM(is_bowler_wicket), 0) AS wickets,
               COALESCE(SUM(is_dot_ball), 0) AS dot_balls,
               COALESCE(SUM(is_four), 0) AS fours_conceded,
               COALESCE(SUM(is_six), 0) AS sixes_conceded
        FROM deliveries
        WHERE is_super_over = 0
          AND bowler = ?
          AND batting_team = ?
        """,
        (bowler, opponent_team),
    )

    spells_df = run_query(
        """
        SELECT d.match_id,
               d.season_year,
               m.match_date,
               m.venue,
               ROUND(SUM(d.is_legal_ball) / 6.0, 2) AS overs,
               SUM(d.bowler_runs_conceded) AS runs,
               SUM(d.is_bowler_wicket) AS wickets,
               SUM(d.is_dot_ball) AS dots
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0
          AND d.bowler = ?
          AND d.batting_team = ?
        GROUP BY d.match_id, d.season_year, m.match_date, m.venue
        ORDER BY m.match_date DESC
        """,
        (bowler, opponent_team),
    )

    r = summary_df.iloc[0]
    balls = int(r["legal_balls"])
    runs = int(r["runs_conceded"])
    wkts = int(r["wickets"])
    dots = int(r["dot_balls"])

    return {
        "bowler": bowler,
        "opponent_team": opponent_team,
        "innings": int(r["innings"]),
        "legal_balls": balls,
        "overs": round(balls / 6.0, 2),
        "runs_conceded": runs,
        "wickets": wkts,
        "economy": round(runs / (balls / 6.0), 2) if balls > 0 else None,
        "bowling_avg": round(runs / wkts, 2) if wkts > 0 else None,
        "bowling_sr": round(balls / wkts, 2) if wkts > 0 else None,
        "dot_ball_pct": round((dots * 100.0) / balls, 2) if balls > 0 else 0.0,
        "fours_conceded": int(r["fours_conceded"]),
        "sixes_conceded": int(r["sixes_conceded"]),
        "spells_history": spells_df,
    }


def get_bowler_vs_batter(bowler: str, batter: str) -> Dict[str, Any]:
    """
    Return complete Bowler vs Batter head-to-head matchup stats (excluding Super Overs).
    Uses bowler-credited wickets on player_dismissed == batter for exact matchup dismissals.
    """
    summary_df = run_query(
        """
        SELECT COUNT(DISTINCT match_id) AS matches,
               COALESCE(SUM(is_batter_ball), 0) AS balls_faced,
               COALESCE(SUM(is_legal_ball), 0) AS legal_balls,
               COALESCE(SUM(batsman_runs), 0) AS runs_scored,
               COALESCE(SUM(bowler_runs_conceded), 0) AS bowler_runs,
               COALESCE(SUM(is_dot_ball), 0) AS dot_balls,
               COALESCE(SUM(is_four), 0) AS fours,
               COALESCE(SUM(is_six), 0) AS sixes,
               COALESCE(SUM(CASE WHEN is_bowler_wicket = 1 AND player_dismissed = ? THEN 1 ELSE 0 END), 0) AS dismissals
        FROM deliveries
        WHERE is_super_over = 0
          AND bowler = ?
          AND batsman = ?
        """,
        (batter, bowler, batter),
    )

    phase_df = run_query(
        """
        SELECT match_phase,
               SUM(is_batter_ball) AS balls,
               SUM(batsman_runs) AS runs,
               SUM(CASE WHEN is_bowler_wicket = 1 AND player_dismissed = ? THEN 1 ELSE 0 END) AS dismissals,
               SUM(is_dot_ball) AS dots,
               SUM(is_four) AS fours,
               SUM(is_six) AS sixes
        FROM deliveries
        WHERE is_super_over = 0
          AND bowler = ?
          AND batsman = ?
        GROUP BY match_phase
        ORDER BY CASE match_phase WHEN 'Powerplay' THEN 1 WHEN 'Middle' THEN 2 ELSE 3 END
        """,
        (batter, bowler, batter),
    )

    r = summary_df.iloc[0]
    balls = int(r["balls_faced"])
    legal_balls = int(r["legal_balls"])
    runs = int(r["runs_scored"])
    b_runs = int(r["bowler_runs"])
    outs = int(r["dismissals"])
    dots = int(r["dot_balls"])
    fours = int(r["fours"])
    sixes = int(r["sixes"])

    return {
        "bowler": bowler,
        "batter": batter,
        "matches": int(r["matches"]),
        "balls": balls,
        "runs": runs,
        "dismissals": outs,
        "dot_balls": dots,
        "dot_ball_pct": round((dots * 100.0) / legal_balls, 2) if legal_balls > 0 else 0.0,
        "fours": fours,
        "sixes": sixes,
        "boundary_pct": round(((fours + sixes) * 100.0) / balls, 2) if balls > 0 else 0.0,
        "strike_rate": round((runs * 100.0) / balls, 2) if balls > 0 else 0.0,
        "economy": round(b_runs / (legal_balls / 6.0), 2) if legal_balls > 0 else None,
        "batting_avg": round(runs / outs, 2) if outs > 0 else None,
        "phase_breakdown": phase_df,
    }


def get_venue_detail_bundle(venue: str) -> Dict[str, Any]:
    """
    Return full grounded intelligence for one selected venue:
    Gold summary, venue toss bias, top run-scorers, top wicket-takers, and recent matches.
    """
    summary = get_venue_stats(venue=venue)
    toss_df = run_query(
        """
        SELECT toss_decision,
               COUNT(*) AS matches,
               SUM(CASE WHEN toss_winner = effective_winner THEN 1 ELSE 0 END) AS toss_winner_won,
               ROUND((SUM(CASE WHEN toss_winner = effective_winner THEN 1 ELSE 0 END) * 100.0) / COUNT(*), 2) AS toss_win_pct
        FROM matches
        WHERE venue = ? AND is_no_result = 0
        GROUP BY toss_decision
        ORDER BY matches DESC
        """,
        (venue,),
    )
    top_batters = run_query(
        """
        SELECT d.batsman,
               COUNT(DISTINCT d.match_id) AS innings,
               SUM(d.batsman_runs) AS runs,
               ROUND((SUM(d.batsman_runs) * 100.0) / NULLIF(SUM(d.is_batter_ball), 0), 2) AS strike_rate,
               SUM(d.is_six) AS sixes
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0 AND m.venue = ?
        GROUP BY d.batsman
        ORDER BY runs DESC
        LIMIT 8
        """,
        (venue,),
    )
    top_bowlers = run_query(
        """
        SELECT d.bowler,
               COUNT(DISTINCT d.match_id) AS innings,
               SUM(d.is_bowler_wicket) AS wickets,
               ROUND(SUM(d.bowler_runs_conceded) / NULLIF(SUM(d.is_legal_ball) / 6.0, 0), 2) AS economy
        FROM deliveries d
        JOIN matches m ON d.match_id = m.match_id
        WHERE d.is_super_over = 0 AND m.venue = ?
        GROUP BY d.bowler
        ORDER BY wickets DESC, economy ASC
        LIMIT 8
        """,
        (venue,),
    )
    recent_matches = run_query(
        """
        SELECT season_year, match_date, team1, team2, toss_winner, toss_decision,
               effective_winner, player_of_match
        FROM matches
        WHERE venue = ?
        ORDER BY match_date DESC
        LIMIT 10
        """,
        (venue,),
    )
    return {
        "summary": summary,
        "toss": toss_df,
        "top_batters": top_batters,
        "top_bowlers": top_bowlers,
        "recent_matches": recent_matches,
    }


def get_player_radar_metrics(player: str) -> Dict[str, Any]:
    """
    Build 6 normalized (0-100) axes for the reference-style 6-axis Scatterpolar radar.
    Uses batting axes for batters/all-rounders and bowling axes for specialist bowlers.
    """
    bat = get_player_batting_stats(player=player)
    bowl = get_player_bowling_stats(player=player)
    bowl_balls = int(bowl.iloc[0]["legal_balls"]) if not bowl.empty else 0
    bat_balls = int(bat.iloc[0]["balls_faced"]) if not bat.empty else 0

    def clamp100(val: float) -> float:
        return round(max(0.0, min(100.0, val)), 1)

    if not bowl.empty and bowl_balls > bat_balls:
        r = bowl.iloc[0]
        econ = float(r["economy"]) if pd.notna(r["economy"]) else 10.0
        bavg = float(r["bowling_avg"]) if pd.notna(r["bowling_avg"]) else 45.0
        bsr = float(r["bowling_sr"]) if pd.notna(r["bowling_sr"]) else 30.0
        return {
            "role": "Bowler",
            "axes": ["Wickets", "Economy", "Strike Rate", "Dot Ball %", "Average", "Workload"],
            "values": [
                clamp100((float(r["wickets"]) / 200.0) * 100.0),
                clamp100(((11.0 - econ) / 5.0) * 100.0),
                clamp100(((32.0 - bsr) / 18.0) * 100.0),
                clamp100((float(r["dot_ball_pct"]) / 50.0) * 100.0),
                clamp100(((45.0 - bavg) / 28.0) * 100.0),
                clamp100((float(r["overs"]) / 650.0) * 100.0),
            ],
        }

    if not bat.empty:
        r = bat.iloc[0]
        bavg = float(r["batting_avg"]) if pd.notna(r["batting_avg"]) else 20.0
        sr = float(r["strike_rate"]) if pd.notna(r["strike_rate"]) else 100.0
        balls = max(1.0, float(r["balls_faced"]))
        boundary_pct = ((float(r["fours"]) + float(r["sixes"])) * 100.0) / balls
        return {
            "role": "Batter",
            "axes": ["Runs", "Average", "Strike Rate", "Power (6s)", "Boundary %", "Low Dots"],
            "values": [
                clamp100((float(r["runs"]) / 7500.0) * 100.0),
                clamp100((bavg / 45.0) * 100.0),
                clamp100(((sr - 90.0) / 80.0) * 100.0),
                clamp100((float(r["sixes"]) / 300.0) * 100.0),
                clamp100((boundary_pct / 25.0) * 100.0),
                clamp100(((55.0 - float(r["dot_ball_pct"])) / 35.0) * 100.0),
            ],
        }

    return {"role": "Player", "axes": [], "values": []}
