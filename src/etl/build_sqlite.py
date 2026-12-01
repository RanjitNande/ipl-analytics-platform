"""
Phase 3 (Step 3B): Build Compact, Indexed SQLite Serving Database

Loads the 10 Gold Parquet marts plus Silver matches and lean deliveries into a
temporary SQLite file, creates targeted B-tree indexes, runs verification checks,
and atomically swaps it into data/gold/ipl_serving.db on success.
"""

import logging
import sqlite3
import time
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

SILVER_MATCHES = Path("data/silver/matches_silver.parquet")
SILVER_DELIVERIES = Path("data/silver/deliveries_silver.parquet")
GOLD_MARTS_DIR = Path("data/gold/marts")
SERVING_DB = Path("data/gold/ipl_serving.db")

GOLD_MART_NAMES = [
    "gold_team_stats",
    "gold_player_batting",
    "gold_player_bowling",
    "gold_batter_phase_stats",
    "gold_bowler_phase_stats",
    "gold_team_phase_stats",
    "gold_venue_stats",
    "gold_toss_impact",
    "gold_head_to_head",
    "gold_season_trends",
]

# Lean serving columns for deliveries (keeps ipl_serving.db compact for Streamlit Cloud)
DELIVERIES_SERVING_COLS = [
    "match_id",
    "season_year",
    "inning",
    "over_number",
    "ball",
    "match_phase",
    "batting_team",
    "bowling_team",
    "batsman",
    "bowler",
    "batsman_runs",
    "extras",
    "total_runs",
    "bowler_runs_conceded",
    "is_legal_ball",
    "is_batter_ball",
    "is_four",
    "is_six",
    "is_dot_ball",
    "dismissal_kind",
    "player_dismissed",
    "is_wicket",
    "is_bowler_wicket",
    "is_super_over",
]

INDEX_STATEMENTS = [
    "CREATE UNIQUE INDEX idx_matches_id ON matches (match_id);",
    "CREATE INDEX idx_matches_season ON matches (season_year);",
    "CREATE INDEX idx_matches_venue ON matches (venue);",
    "CREATE INDEX idx_deliv_match_inning ON deliveries (match_id, inning, over_number, ball);",
    "CREATE INDEX idx_deliv_batsman_bowlteam ON deliveries (batsman, bowling_team);",
    "CREATE INDEX idx_deliv_bowler_batteam ON deliveries (bowler, batting_team);",
    "CREATE INDEX idx_deliv_batting_team ON deliveries (batting_team, season_year);",
    "CREATE INDEX idx_deliv_bowling_team ON deliveries (bowling_team, season_year);",
    "CREATE INDEX idx_deliv_player_dismissed ON deliveries (player_dismissed, bowling_team);",
    "CREATE INDEX idx_deliv_season_phase ON deliveries (season_year, match_phase);",
    "CREATE INDEX idx_gold_bat_phase ON gold_batter_phase_stats (match_phase, batsman);",
    "CREATE INDEX idx_gold_bowl_phase ON gold_bowler_phase_stats (match_phase, bowler);",
    "CREATE INDEX idx_gold_h2h ON gold_head_to_head (team_a, team_b);",
]


def load_parquet_to_sqlite(
    conn: sqlite3.Connection,
    parquet_path: Path,
    table_name: str,
    columns: Optional[List[str]] = None,
) -> int:
    """
    Read a Parquet folder with Pandas and write it into a SQLite table.
    Input: SQLite connection, Parquet path, target table name, optional column subset.
    Output: number of rows written.
    Why: Keeps the serving DB load simple, deterministic, and fast.
    """
    df = pd.read_parquet(parquet_path, columns=columns)

    if "match_date" in df.columns:
        df["match_date"] = pd.to_datetime(df["match_date"]).dt.strftime("%Y-%m-%d")

    df.to_sql(table_name, conn, if_exists="replace", index=False)
    return len(df)


def create_indexes_and_optimize(conn: sqlite3.Connection) -> None:
    """
    Create targeted B-tree indexes, update query planner stats, and compact the DB.
    Input: SQLite connection.
    Output: none.
    Why: Indexes keep player-vs-team and ball-by-ball queries under a few milliseconds,
    and VACUUM minimizes the final file size for GitHub & Streamlit Cloud.
    """
    cur = conn.cursor()
    for sql in INDEX_STATEMENTS:
        cur.execute(sql)
    cur.execute("ANALYZE;")
    conn.commit()
    cur.execute("VACUUM;")
    conn.commit()


def verify_sqlite_db(
    conn: sqlite3.Connection,
    expected_counts: Dict[str, int],
    db_path: Path,
) -> None:
    """
    Verify every SQLite table matches its Parquet row count and run 3 timed test queries.
    Input: SQLite connection, expected row counts dict, and path to the DB file being verified.
    Output: prints verification table, file size, and sample query latencies.
    Why: Proves zero rows were dropped during SQLite export and validates sub-second speed
    before atomically publishing the final database file.
    """
    cur = conn.cursor()
    print("\n" + "=" * 72)
    print("SQLITE SERVING DATABASE VERIFICATION")
    print("=" * 72)

    for table_name, exp_rows in expected_counts.items():
        actual_rows = cur.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        print(f"  {table_name:<26} : {actual_rows:>8,} rows (exp {exp_rows:>8,})")
        assert actual_rows == exp_rows, f"Row count mismatch in SQLite table {table_name}!"

    size_mb = db_path.stat().st_size / (1024 * 1024)
    print(f"\nFinal SQLite DB Size : {size_mb:.2f} MB ({SERVING_DB})")
    assert size_mb < 90.0, f"SQLite DB is too large for GitHub/Streamlit Cloud ({size_mb:.2f} MB)!"

    # Timed smoke-test queries
    print("\n--- Timed Indexed Query Smoke Tests ---")
    t0 = time.perf_counter()
    vk_csk = cur.execute(
        """
        SELECT COUNT(DISTINCT match_id) AS innings,
               SUM(batsman_runs) AS runs,
               SUM(is_batter_ball) AS balls,
               SUM(is_six) AS sixes
        FROM deliveries
        WHERE is_super_over = 0
          AND batsman = ?
          AND bowling_team = ?
        """,
        ("V Kohli", "Chennai Super Kings"),
    ).fetchone()
    ms1 = (time.perf_counter() - t0) * 1000
    print(f"  1. V Kohli vs CSK (indexed deliveries) : {vk_csk} | {ms1:.2f} ms")

    t0 = time.perf_counter()
    death_top = cur.execute(
        """
        SELECT bowler, wickets, economy, overs
        FROM gold_bowler_phase_stats
        WHERE match_phase = 'Death' AND legal_balls >= 300
        ORDER BY economy ASC
        LIMIT 3
        """
    ).fetchall()
    ms2 = (time.perf_counter() - t0) * 1000
    print(f"  2. Best Death Bowlers (Gold mart)      : {death_top} | {ms2:.2f} ms")

    t0 = time.perf_counter()
    mi_csk = cur.execute(
        """
        SELECT team_a, team_b, matches_played, team_a_wins, team_b_wins, team_a_win_pct
        FROM gold_head_to_head
        WHERE team_a = ? AND team_b = ?
        """,
        ("Mumbai Indians", "Chennai Super Kings"),
    ).fetchone()
    ms3 = (time.perf_counter() - t0) * 1000
    print(f"  3. MI vs CSK H2H (Gold mart)           : {mi_csk} | {ms3:.2f} ms")

    print("ALL SQLITE VERIFICATION CHECKS PASSED!")
    print("=" * 72)


def main() -> None:
    """Build and verify data/gold/ipl_serving.db atomically via a .tmp file."""
    SERVING_DB.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = SERVING_DB.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    expected_counts: Dict[str, int] = {}
    conn: Optional[sqlite3.Connection] = None
    try:
        conn = sqlite3.connect(str(tmp_db))

        logger.info("Loading 10 Gold marts into temporary SQLite DB...")
        for mart_name in GOLD_MART_NAMES:
            mart_path = GOLD_MARTS_DIR / f"{mart_name}.parquet"
            expected_counts[mart_name] = load_parquet_to_sqlite(conn, mart_path, mart_name)

        logger.info("Loading Silver matches and lean deliveries into temporary SQLite DB...")
        expected_counts["matches"] = load_parquet_to_sqlite(conn, SILVER_MATCHES, "matches")
        expected_counts["deliveries"] = load_parquet_to_sqlite(
            conn, SILVER_DELIVERIES, "deliveries", columns=DELIVERIES_SERVING_COLS
        )

        logger.info("Creating 13 B-tree indexes and running ANALYZE + VACUUM...")
        create_indexes_and_optimize(conn)

        verify_sqlite_db(conn, expected_counts, tmp_db)
        conn.close()
        conn = None

        # Atomically replace the final serving DB only after all checks pass
        tmp_db.replace(SERVING_DB)
        logger.info("Atomically published %s", SERVING_DB)
    except Exception:
        if conn is not None:
            conn.close()
        if tmp_db.exists():
            tmp_db.unlink()
            logger.warning("Cleaned up failed temporary DB %s", tmp_db)
        raise


if __name__ == "__main__":
    main()
