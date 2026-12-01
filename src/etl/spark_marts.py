"""
Phase 3 (Step 3A): Silver -> Gold Analytics Marts (PySpark Local Mode)

Reads cleaned Silver Parquet tables, builds 10 pre-aggregated Gold Parquet
marts under data/gold/marts/, reconciles Gold totals against Silver, and
prints cricket sanity spot-checks.
"""

import logging
from pathlib import Path
from typing import Dict
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

SILVER_MATCHES = "data/silver/matches_silver.parquet"
SILVER_DELIVERIES = "data/silver/deliveries_silver.parquet"
GOLD_MARTS_DIR = Path("data/gold/marts")


def create_spark_session() -> SparkSession:
    """
    Start a lightweight local-mode PySpark session for Gold aggregations.
    Input: none.
    Output: SparkSession with 2 cores and 2 GB driver memory.
    Why: Keeps memory usage safe on our Ubuntu 18 VM while running fast local jobs.
    """
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("IPL_Silver_to_Gold_Marts")
        .config("spark.driver.memory", "2g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def build_team_stats(matches: DataFrame, deliv_reg: DataFrame) -> DataFrame:
    """
    Build overall performance metrics for all 15 canonical IPL franchises.
    Input: matches_silver and regular-play deliveries (is_super_over == 0).
    Output: gold_team_stats DataFrame (1 row per team).
    Why: Powers Team Performance Analytics. Wins/losses include Super Over outcomes,
    so wins + losses + no_results == matches_played; super_over_ties tracks how many
    matches went to a Super Over.
    """
    # Stack team1 and team2 into one team-match view (2 rows per match)
    t1 = matches.select(
        "match_id",
        F.col("team1").alias("team"),
        "effective_winner",
        "is_tie",
        "is_no_result",
    )
    t2 = matches.select(
        "match_id",
        F.col("team2").alias("team"),
        "effective_winner",
        "is_tie",
        "is_no_result",
    )
    team_matches = t1.unionByName(t2)

    match_agg = team_matches.groupBy("team").agg(
        F.count("*").alias("matches_played"),
        F.sum(F.when(F.col("effective_winner") == F.col("team"), 1).otherwise(0)).alias("wins"),
        F.sum(
            F.when(
                (F.col("is_no_result") == 0) & (F.col("effective_winner") != F.col("team")),
                1,
            ).otherwise(0)
        ).alias("losses"),
        F.sum("is_tie").alias("super_over_ties"),
        F.sum("is_no_result").alias("no_results"),
    )

    # Batting totals from regular-play deliveries
    bat_agg = deliv_reg.groupBy(F.col("batting_team").alias("team")).agg(
        F.sum("total_runs").alias("total_runs"),
        F.sum("is_four").alias("total_fours"),
        F.sum("is_six").alias("total_sixes"),
        F.sum("is_legal_ball").alias("legal_balls"),
    )

    # Average 1st-innings score (exclude DLS and no-result matches for fair baseline)
    valid_m = matches.filter((F.col("is_no_result") == 0) & (F.col("is_dls") == 0)).select("match_id")
    first_inn = (
        deliv_reg.filter(F.col("inning") == 1)
        .join(valid_m, on="match_id", how="inner")
        .groupBy("match_id", F.col("batting_team").alias("team"))
        .agg(F.sum("total_runs").alias("inn1_runs"))
        .groupBy("team")
        .agg(F.round(F.avg("inn1_runs"), 2).alias("avg_first_innings_score"))
    )

    df = match_agg.join(bat_agg, on="team", how="left").join(first_inn, on="team", how="left")
    decided = F.col("matches_played") - F.col("no_results")
    df = df.withColumn(
        "win_pct",
        F.when(decided > 0, F.round((F.col("wins") * 100.0) / decided, 2)).otherwise(0.0),
    )
    df = df.withColumn(
        "run_rate",
        F.when(
            F.col("legal_balls") > 0,
            F.round(F.col("total_runs") / (F.col("legal_balls") / 6.0), 2),
        ).otherwise(0.0),
    )
    return df.orderBy(F.desc("wins"))


def build_player_batting(deliv_reg: DataFrame) -> DataFrame:
    """
    Build career batting statistics for every IPL batter (excluding Super Overs).
    Input: regular-play deliveries DataFrame.
    Output: gold_player_batting DataFrame (1 row per batter).
    Why: Counts actual dismissals via player_dismissed while excluding 'retired hurt'
    (which is not an out in cricket) for accurate batting averages.
    """
    career = deliv_reg.groupBy("batsman").agg(
        F.countDistinct("match_id").alias("innings"),
        F.sum("batsman_runs").alias("runs"),
        F.sum("is_batter_ball").alias("balls_faced"),
        F.sum("is_four").alias("fours"),
        F.sum("is_six").alias("sixes"),
        F.sum("is_dot_ball").alias("dot_balls"),
    )

    # Count actual outs using player_dismissed, excluding 'retired hurt'
    dismissals = (
        deliv_reg.filter(
            F.col("player_dismissed").isNotNull()
            & (F.lower(F.col("dismissal_kind")) != "retired hurt")
        )
        .groupBy(F.col("player_dismissed").alias("batsman"))
        .agg(F.count("*").alias("dismissals"))
    )

    # Per-match innings scores for highest score, 50s, and 100s
    innings_scores = (
        deliv_reg.groupBy("batsman", "match_id")
        .agg(F.sum("batsman_runs").alias("inn_runs"))
        .groupBy("batsman")
        .agg(
            F.max("inn_runs").alias("highest_score"),
            F.sum(F.when((F.col("inn_runs") >= 50) & (F.col("inn_runs") < 100), 1).otherwise(0)).alias("fifties"),
            F.sum(F.when(F.col("inn_runs") >= 100, 1).otherwise(0)).alias("hundreds"),
        )
    )

    df = career.join(dismissals, on="batsman", how="left").join(innings_scores, on="batsman", how="left")
    df = df.withColumn("dismissals", F.coalesce(F.col("dismissals"), F.lit(0)))

    df = df.withColumn(
        "batting_avg",
        F.when(F.col("dismissals") > 0, F.round(F.col("runs") / F.col("dismissals"), 2)).otherwise(F.lit(None)),
    )
    df = df.withColumn(
        "strike_rate",
        F.when(F.col("balls_faced") > 0, F.round((F.col("runs") * 100.0) / F.col("balls_faced"), 2)).otherwise(0.0),
    )
    df = df.withColumn(
        "dot_ball_pct",
        F.when(F.col("balls_faced") > 0, F.round((F.col("dot_balls") * 100.0) / F.col("balls_faced"), 2)).otherwise(0.0),
    )
    return df.orderBy(F.desc("runs"))


def build_player_bowling(deliv_reg: DataFrame) -> DataFrame:
    """
    Build career bowling statistics for every IPL bowler (excluding Super Overs).
    Input: regular-play deliveries DataFrame.
    Output: gold_player_bowling DataFrame (1 row per bowler).
    Why: Uses bowler_runs_conceded, is_legal_ball, and is_bowler_wicket for exact cricket math.
    """
    career = deliv_reg.groupBy("bowler").agg(
        F.countDistinct("match_id").alias("innings"),
        F.sum("is_legal_ball").alias("legal_balls"),
        F.sum("bowler_runs_conceded").alias("runs_conceded"),
        F.sum("is_bowler_wicket").alias("wickets"),
        F.sum("is_dot_ball").alias("dot_balls"),
    )

    match_wkts = (
        deliv_reg.groupBy("bowler", "match_id")
        .agg(F.sum("is_bowler_wicket").alias("m_wkts"))
        .groupBy("bowler")
        .agg(
            F.sum(F.when(F.col("m_wkts") == 4, 1).otherwise(0)).alias("four_w_hauls"),
            F.sum(F.when(F.col("m_wkts") >= 5, 1).otherwise(0)).alias("five_w_hauls"),
        )
    )

    df = career.join(match_wkts, on="bowler", how="left")
    df = df.withColumn("overs", F.round(F.col("legal_balls") / 6.0, 2))
    df = df.withColumn(
        "economy",
        F.when(F.col("legal_balls") > 0, F.round(F.col("runs_conceded") / (F.col("legal_balls") / 6.0), 2)).otherwise(F.lit(None)),
    )
    df = df.withColumn(
        "bowling_avg",
        F.when(F.col("wickets") > 0, F.round(F.col("runs_conceded") / F.col("wickets"), 2)).otherwise(F.lit(None)),
    )
    df = df.withColumn(
        "bowling_sr",
        F.when(F.col("wickets") > 0, F.round(F.col("legal_balls") / F.col("wickets"), 2)).otherwise(F.lit(None)),
    )
    df = df.withColumn(
        "dot_ball_pct",
        F.when(F.col("legal_balls") > 0, F.round((F.col("dot_balls") * 100.0) / F.col("legal_balls"), 2)).otherwise(0.0),
    )
    return df.orderBy(F.desc("wickets"))


def build_batter_phase_stats(deliv_reg: DataFrame) -> DataFrame:
    """
    Build Powerplay / Middle / Death batting splits per batter.
    Input: regular-play deliveries DataFrame.
    Output: gold_batter_phase_stats DataFrame.
    Why: Powers phase-wise batter analytics and Ask IPL phase questions instantly.
    """
    df = deliv_reg.groupBy("batsman", "match_phase").agg(
        F.countDistinct("match_id").alias("innings"),
        F.sum("batsman_runs").alias("runs"),
        F.sum("is_batter_ball").alias("balls_faced"),
        F.sum("is_four").alias("fours"),
        F.sum("is_six").alias("sixes"),
        F.sum("is_dot_ball").alias("dot_balls"),
    )
    df = df.withColumn(
        "strike_rate",
        F.when(F.col("balls_faced") > 0, F.round((F.col("runs") * 100.0) / F.col("balls_faced"), 2)).otherwise(0.0),
    )
    df = df.withColumn(
        "dot_ball_pct",
        F.when(F.col("balls_faced") > 0, F.round((F.col("dot_balls") * 100.0) / F.col("balls_faced"), 2)).otherwise(0.0),
    )
    return df


def build_bowler_phase_stats(deliv_reg: DataFrame) -> DataFrame:
    """
    Build Powerplay / Middle / Death bowling splits per bowler.
    Input: regular-play deliveries DataFrame.
    Output: gold_bowler_phase_stats DataFrame.
    Why: Answers 'Best death-over bowlers' in milliseconds without scanning 278k rows.
    """
    df = deliv_reg.groupBy("bowler", "match_phase").agg(
        F.countDistinct("match_id").alias("innings"),
        F.sum("is_legal_ball").alias("legal_balls"),
        F.sum("bowler_runs_conceded").alias("runs_conceded"),
        F.sum("is_bowler_wicket").alias("wickets"),
        F.sum("is_dot_ball").alias("dot_balls"),
    )
    df = df.withColumn("overs", F.round(F.col("legal_balls") / 6.0, 2))
    df = df.withColumn(
        "economy",
        F.when(F.col("legal_balls") > 0, F.round(F.col("runs_conceded") / (F.col("legal_balls") / 6.0), 2)).otherwise(F.lit(None)),
    )
    df = df.withColumn(
        "bowling_sr",
        F.when(F.col("wickets") > 0, F.round(F.col("legal_balls") / F.col("wickets"), 2)).otherwise(F.lit(None)),
    )
    df = df.withColumn(
        "dot_ball_pct",
        F.when(F.col("legal_balls") > 0, F.round((F.col("dot_balls") * 100.0) / F.col("legal_balls"), 2)).otherwise(0.0),
    )
    return df


def build_team_phase_stats(deliv_reg: DataFrame) -> DataFrame:
    """
    Build team-level batting and bowling performance by match phase.
    Input: regular-play deliveries DataFrame.
    Output: gold_team_phase_stats DataFrame (team x Powerplay/Middle/Death).
    Why: Uses total_runs on both batting and bowling sides so net_phase_rr compares
    the exact same run definition, with NULLs safely coalesced to 0 after outer join.
    """
    bat = deliv_reg.groupBy(F.col("batting_team").alias("team"), "match_phase").agg(
        F.sum("total_runs").alias("bat_runs"),
        F.sum("is_legal_ball").alias("bat_legal_balls"),
        F.sum("is_wicket").alias("wickets_lost"),
        F.sum(F.col("is_four") + F.col("is_six")).alias("boundaries"),
    )
    bowl = deliv_reg.groupBy(F.col("bowling_team").alias("team"), "match_phase").agg(
        F.sum("total_runs").alias("bowl_runs_conceded"),
        F.sum("is_legal_ball").alias("bowl_legal_balls"),
        F.sum("is_wicket").alias("wickets_taken"),
    )

    df = bat.join(bowl, on=["team", "match_phase"], how="outer")
    for col_name in [
        "bat_runs", "bat_legal_balls", "wickets_lost", "boundaries",
        "bowl_runs_conceded", "bowl_legal_balls", "wickets_taken",
    ]:
        df = df.withColumn(col_name, F.coalesce(F.col(col_name), F.lit(0)))

    df = df.withColumn(
        "bat_run_rate",
        F.when(F.col("bat_legal_balls") > 0, F.round(F.col("bat_runs") / (F.col("bat_legal_balls") / 6.0), 2)).otherwise(0.0),
    )
    df = df.withColumn(
        "bowl_economy",
        F.when(F.col("bowl_legal_balls") > 0, F.round(F.col("bowl_runs_conceded") / (F.col("bowl_legal_balls") / 6.0), 2)).otherwise(0.0),
    )
    df = df.withColumn(
        "net_phase_rr",
        F.round(F.col("bat_run_rate") - F.col("bowl_economy"), 2),
    )
    return df


def build_venue_stats(matches: DataFrame, deliv_reg: DataFrame) -> DataFrame:
    """
    Build venue-level scoring and bat-first vs chase win statistics across all 36 stadiums.
    Input: matches_silver and regular-play deliveries.
    Output: gold_venue_stats DataFrame (36 rows).
    Why: Powers Venue Analytics with clean non-DLS/non-no-result innings baselines.
    """
    inn1_team = (
        deliv_reg.filter(F.col("inning") == 1)
        .select("match_id", F.col("batting_team").alias("bat_first_team"))
        .dropDuplicates(["match_id"])
    )

    m_with_bat1 = matches.join(inn1_team, on="match_id", how="left")
    venue_wins = m_with_bat1.groupBy("venue").agg(
        F.count("*").alias("matches_played"),
        F.sum(F.when((F.col("is_no_result") == 0) & (F.col("is_tie") == 0), 1).otherwise(0)).alias("decided_non_tie"),
        F.sum(
            F.when(
                (F.col("is_no_result") == 0) & (F.col("is_tie") == 0) & (F.col("winner") == F.col("bat_first_team")),
                1,
            ).otherwise(0)
        ).alias("bat_first_wins"),
        F.sum(
            F.when(
                (F.col("is_no_result") == 0) & (F.col("is_tie") == 0) & (F.col("winner") != F.col("bat_first_team")),
                1,
            ).otherwise(0)
        ).alias("chase_wins"),
    )

    # Innings totals on completed non-DLS matches
    valid_m = matches.filter((F.col("is_no_result") == 0) & (F.col("is_dls") == 0)).select("match_id")
    inn_totals = (
        deliv_reg.filter(F.col("inning").isin([1, 2]))
        .join(valid_m, on="match_id", how="inner")
        .groupBy("venue", "match_id", "inning")
        .agg(F.sum("total_runs").alias("inn_runs"))
    )

    inn1_stats = (
        inn_totals.filter(F.col("inning") == 1)
        .groupBy("venue")
        .agg(
            F.round(F.avg("inn_runs"), 2).alias("avg_first_innings_score"),
            F.max("inn_runs").alias("highest_first_innings"),
            F.min("inn_runs").alias("lowest_first_innings"),
        )
    )
    inn2_stats = (
        inn_totals.filter(F.col("inning") == 2)
        .groupBy("venue")
        .agg(F.round(F.avg("inn_runs"), 2).alias("avg_second_innings_score"))
    )

    df = venue_wins.join(inn1_stats, on="venue", how="left").join(inn2_stats, on="venue", how="left")
    df = df.withColumn(
        "bat_first_win_pct",
        F.when(F.col("decided_non_tie") > 0, F.round((F.col("bat_first_wins") * 100.0) / F.col("decided_non_tie"), 2)).otherwise(0.0),
    )
    df = df.withColumn(
        "chase_win_pct",
        F.when(F.col("decided_non_tie") > 0, F.round((F.col("chase_wins") * 100.0) / F.col("decided_non_tie"), 2)).otherwise(0.0),
    )
    return df.orderBy(F.desc("matches_played"))


def build_toss_impact(matches: DataFrame) -> DataFrame:
    """
    Build season-by-season toss decision and toss-winner match win percentages.
    Input: matches_silver DataFrame.
    Output: gold_toss_impact DataFrame (season_year x toss_decision).
    Why: Powers Toss Impact Analysis across seasons and bat-vs-field choices.
    """
    decided = matches.filter(F.col("is_no_result") == 0)
    df = decided.groupBy("season_year", "toss_decision").agg(
        F.count("*").alias("matches"),
        F.sum(F.when(F.col("toss_winner") == F.col("effective_winner"), 1).otherwise(0)).alias("toss_winner_won"),
    )
    df = df.withColumn(
        "toss_win_pct",
        F.when(F.col("matches") > 0, F.round((F.col("toss_winner_won") * 100.0) / F.col("matches"), 2)).otherwise(0.0),
    )
    return df.orderBy("season_year", "toss_decision")


def build_head_to_head(matches: DataFrame) -> DataFrame:
    """
    Build symmetric head-to-head records for every pair of IPL teams.
    Input: matches_silver DataFrame.
    Output: gold_head_to_head DataFrame (both (A, B) and (B, A) rows).
    Why: Storing both directions lets any H2H query filter WHERE team_a=? AND team_b=? directly.
    """
    ab = matches.select(
        F.col("team1").alias("team_a"),
        F.col("team2").alias("team_b"),
        "effective_winner",
        "is_tie",
        "is_no_result",
    )
    ba = matches.select(
        F.col("team2").alias("team_a"),
        F.col("team1").alias("team_b"),
        "effective_winner",
        "is_tie",
        "is_no_result",
    )
    both = ab.unionByName(ba)

    df = both.groupBy("team_a", "team_b").agg(
        F.count("*").alias("matches_played"),
        F.sum(F.when(F.col("effective_winner") == F.col("team_a"), 1).otherwise(0)).alias("team_a_wins"),
        F.sum(F.when(F.col("effective_winner") == F.col("team_b"), 1).otherwise(0)).alias("team_b_wins"),
        F.sum("is_tie").alias("super_over_ties"),
        F.sum("is_no_result").alias("no_results"),
    )
    decided = F.col("matches_played") - F.col("no_results")
    df = df.withColumn(
        "team_a_win_pct",
        F.when(decided > 0, F.round((F.col("team_a_wins") * 100.0) / decided, 2)).otherwise(0.0),
    )
    return df.orderBy("team_a", F.desc("matches_played"))


def build_season_trends(matches: DataFrame, deliv_reg: DataFrame) -> DataFrame:
    """
    Build season-by-season IPL evolution metrics (2008-2025) including Orange/Purple Cap leaders.
    Input: matches_silver and regular-play deliveries.
    Output: gold_season_trends DataFrame (18 rows).
    Why: Powers IPL Season Trends and Executive Overview charts.
    """
    m_agg = matches.groupBy("season_year").agg(F.count("*").alias("matches_played"))

    d_agg = deliv_reg.groupBy("season_year").agg(
        F.sum("total_runs").alias("total_runs"),
        F.sum("is_legal_ball").alias("legal_balls"),
        F.sum("is_four").alias("total_fours"),
        F.sum("is_six").alias("total_sixes"),
        F.sum("is_wicket").alias("total_wickets"),
    )

    valid_m = matches.filter((F.col("is_no_result") == 0) & (F.col("is_dls") == 0)).select("match_id")
    inn1_avg = (
        deliv_reg.filter(F.col("inning") == 1)
        .join(valid_m, on="match_id", how="inner")
        .groupBy("season_year", "match_id")
        .agg(F.sum("total_runs").alias("inn1_runs"))
        .groupBy("season_year")
        .agg(F.round(F.avg("inn1_runs"), 2).alias("avg_first_innings_score"))
    )

    # Season top run-scorer (Orange Cap)
    bat_season = deliv_reg.groupBy("season_year", "batsman").agg(F.sum("batsman_runs").alias("runs"))
    w_bat = Window.partitionBy("season_year").orderBy(F.desc("runs"), F.asc("batsman"))
    top_bat = (
        bat_season.withColumn("rn", F.row_number().over(w_bat))
        .filter(F.col("rn") == 1)
        .select("season_year", F.col("batsman").alias("top_run_scorer"), F.col("runs").alias("top_runs"))
    )

    # Season top wicket-taker (Purple Cap)
    bowl_season = deliv_reg.groupBy("season_year", "bowler").agg(F.sum("is_bowler_wicket").alias("wickets"))
    w_bowl = Window.partitionBy("season_year").orderBy(F.desc("wickets"), F.asc("bowler"))
    top_bowl = (
        bowl_season.withColumn("rn", F.row_number().over(w_bowl))
        .filter(F.col("rn") == 1)
        .select("season_year", F.col("bowler").alias("top_wicket_taker"), F.col("wickets").alias("top_wickets"))
    )

    df = (
        m_agg.join(d_agg, on="season_year", how="left")
        .join(inn1_avg, on="season_year", how="left")
        .join(top_bat, on="season_year", how="left")
        .join(top_bowl, on="season_year", how="left")
    )
    df = df.withColumn(
        "run_rate",
        F.when(F.col("legal_balls") > 0, F.round(F.col("total_runs") / (F.col("legal_balls") / 6.0), 2)).otherwise(0.0),
    )
    return df.orderBy("season_year")


def save_and_verify_marts(
    marts: Dict[str, DataFrame],
    matches: DataFrame,
    deliv_reg: DataFrame,
) -> None:
    """
    Cache, write, and reconcile all Gold marts against Silver before unpersisting.
    Input: dictionary of Gold DataFrames plus Silver matches and regular deliveries.
    Output: Gold Parquet folders under data/gold/marts/ + reconciliation & spot-check printout.
    Why: Caching avoids redundant Spark recomputation across count/write/reconcile/show,
    and reconciliation proves Gold aggregates match Silver totals exactly.
    """
    GOLD_MARTS_DIR.mkdir(parents=True, exist_ok=True)

    # Cache each mart once so count(), write(), reconcile, and show() reuse results
    cached_marts = {name: df.cache() for name, df in marts.items()}

    try:
        print("\n" + "=" * 72)
        print("GOLD MARTS SUMMARY & SILVER -> GOLD RECONCILIATION")
        print("=" * 72)
        for name, df in cached_marts.items():
            out_path = str(GOLD_MARTS_DIR / f"{name}.parquet")
            row_cnt = df.count()
            assert row_cnt > 0, f"Gold mart {name} is empty!"
            df.coalesce(1).write.mode("overwrite").parquet(out_path)
            print(f"  {name:<26} : {row_cnt:>6,} rows -> {out_path}")

        # Silver baselines
        s_matches_cnt = matches.count()
        s_deliv_totals = deliv_reg.agg(
            F.sum("batsman_runs").alias("batsman_runs"),
            F.sum("is_bowler_wicket").alias("bowler_wickets"),
        ).collect()[0]

        # Gold totals
        g_team_cnt = cached_marts["gold_team_stats"].count()
        g_team_sums = cached_marts["gold_team_stats"].agg(
            F.sum("matches_played").alias("matches_played"),
            F.sum(F.col("wins") + F.col("losses") + F.col("no_results")).alias("outcomes_sum"),
        ).collect()[0]
        g_bat_runs = cached_marts["gold_player_batting"].agg(F.sum("runs")).collect()[0][0]
        g_bowl_wkts = cached_marts["gold_player_bowling"].agg(F.sum("wickets")).collect()[0][0]
        g_season_matches = cached_marts["gold_season_trends"].agg(F.sum("matches_played")).collect()[0][0]
        g_venue_matches = cached_marts["gold_venue_stats"].agg(F.sum("matches_played")).collect()[0][0]

        print("\n--- Silver -> Gold Reconciliation Checks ---")
        print(f"  gold_team_stats rows         : {g_team_cnt} (exp 15)")
        print(f"  Team matches sum             : {g_team_sums['matches_played']:,} (exp 2 * {s_matches_cnt:,} = {2 * s_matches_cnt:,})")
        print(f"  Team wins+losses+NR sum      : {g_team_sums['outcomes_sum']:,} (exp {g_team_sums['matches_played']:,})")
        print(f"  Player batting runs sum      : {g_bat_runs:,} (Silver {s_deliv_totals['batsman_runs']:,})")
        print(f"  Player bowling wickets sum   : {g_bowl_wkts:,} (Silver {s_deliv_totals['bowler_wickets']:,})")
        print(f"  Season trends matches sum    : {g_season_matches:,} (Silver {s_matches_cnt:,})")
        print(f"  Venue stats matches sum      : {g_venue_matches:,} (Silver {s_matches_cnt:,})")

        assert g_team_cnt == 15, f"Expected 15 teams in gold_team_stats, got {g_team_cnt}"
        assert g_team_sums["matches_played"] == 2 * s_matches_cnt, "Team matches_played sum != 2 * Silver matches!"
        assert g_team_sums["outcomes_sum"] == g_team_sums["matches_played"], "wins+losses+no_results != matches_played!"
        assert g_bat_runs == s_deliv_totals["batsman_runs"], "Gold batting runs != Silver batsman_runs!"
        assert g_bowl_wkts == s_deliv_totals["bowler_wickets"], "Gold bowling wickets != Silver bowler wickets!"
        assert g_season_matches == s_matches_cnt, "Season trends matches sum != Silver matches!"
        assert g_venue_matches == s_matches_cnt, "Venue stats matches sum != Silver matches!"
        print("SILVER -> GOLD RECONCILIATION PASSED!")

        print("\n--- Spot-Check: Top 5 IPL Run Scorers ---")
        cached_marts["gold_player_batting"].select("batsman", "innings", "runs", "batting_avg", "strike_rate", "sixes").show(5, truncate=False)

        print("--- Spot-Check: Top 5 IPL Wicket Takers ---")
        cached_marts["gold_player_bowling"].select("bowler", "innings", "wickets", "economy", "bowling_avg").show(5, truncate=False)

        print("--- Spot-Check: Top 5 IPL Teams by Wins ---")
        cached_marts["gold_team_stats"].select("team", "matches_played", "wins", "losses", "super_over_ties", "win_pct", "avg_first_innings_score").show(5, truncate=False)

        print("--- Spot-Check: Latest 5 Seasons Trends ---")
        cached_marts["gold_season_trends"].orderBy(F.desc("season_year")).select(
            "season_year", "matches_played", "avg_first_innings_score", "total_sixes", "top_run_scorer", "top_runs", "top_wicket_taker", "top_wickets"
        ).show(5, truncate=False)
        print("=" * 72)
    finally:
        for df in cached_marts.values():
            df.unpersist()


def main() -> None:
    """Run Silver -> Gold PySpark marts pipeline and stop Spark cleanly."""
    spark = create_spark_session()
    try:
        logger.info("Reading Silver Parquet tables...")
        matches = spark.read.parquet(SILVER_MATCHES).cache()
        deliveries = spark.read.parquet(SILVER_DELIVERIES)
        deliv_reg = deliveries.filter(F.col("is_super_over") == 0).cache()

        logger.info("Building 10 Gold analytics marts...")
        marts = {
            "gold_team_stats": build_team_stats(matches, deliv_reg),
            "gold_player_batting": build_player_batting(deliv_reg),
            "gold_player_bowling": build_player_bowling(deliv_reg),
            "gold_batter_phase_stats": build_batter_phase_stats(deliv_reg),
            "gold_bowler_phase_stats": build_bowler_phase_stats(deliv_reg),
            "gold_team_phase_stats": build_team_phase_stats(deliv_reg),
            "gold_venue_stats": build_venue_stats(matches, deliv_reg),
            "gold_toss_impact": build_toss_impact(matches),
            "gold_head_to_head": build_head_to_head(matches),
            "gold_season_trends": build_season_trends(matches, deliv_reg),
        }

        save_and_verify_marts(marts, matches, deliv_reg)
    finally:
        spark.stop()
        logger.info("Spark session stopped cleanly.")


if __name__ == "__main__":
    main()
