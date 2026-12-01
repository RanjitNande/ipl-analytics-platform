"""
Phase 2: Bronze -> Silver PySpark ETL Pipeline (Local Mode)

Reads the two original Bronze CSV files (without modifying them), cleans and
standardizes team/venue/season values, creates cricket-specific columns,
verifies counts/totals against Bronze, and writes Silver Parquet files.
"""

import logging
from pathlib import Path
from typing import List
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Input paths (Bronze layer - read-only)
BRONZE_MATCHES = "data/bronze/matches_updated_ipl_upto_2025.csv"
BRONZE_DELIVERIES = "data/bronze/deliveries_updated_ipl_upto_2025.csv"

# Output paths (Silver layer - cleaned Parquet)
SILVER_MATCHES_OUT = "data/silver/matches_silver.parquet"
SILVER_DELIVERIES_OUT = "data/silver/deliveries_silver.parquet"

# Documented Phase 1 audit baselines (verified in docs/DATA_AUDIT.md for 2008-2025)
PHASE1_AUDIT_EXPECTED_TEAMS = 15
PHASE1_AUDIT_EXPECTED_VENUES = 36

# Valid domain values for derived columns
VALID_LEGAL_BALL_VALUES = [0, 1]
VALID_MATCH_PHASES = ["Powerplay", "Middle", "Death", "Super Over"]

# 19 raw team names -> 15 canonical franchises
TEAM_NAME_MAP = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}

# 59 raw venue strings -> 36 canonical stadiums (23 variant spellings mapped)
VENUE_NAME_MAP = {
    "Arun Jaitley Stadium": "Arun Jaitley Stadium, Delhi",
    "Feroz Shah Kotla": "Arun Jaitley Stadium, Delhi",
    "Brabourne Stadium": "Brabourne Stadium, Mumbai",
    "Dr DY Patil Sports Academy": "Dr DY Patil Sports Academy, Mumbai",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": (
        "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam"
    ),
    "Eden Gardens": "Eden Gardens, Kolkata",
    "Himachal Pradesh Cricket Association Stadium": (
        "Himachal Pradesh Cricket Association Stadium, Dharamsala"
    ),
    "M Chinnaswamy Stadium": "M Chinnaswamy Stadium, Bengaluru",
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium, Bengaluru",
    "MA Chidambaram Stadium": "MA Chidambaram Stadium, Chepauk, Chennai",
    "MA Chidambaram Stadium, Chepauk": "MA Chidambaram Stadium, Chepauk, Chennai",
    "Maharaja Yadavindra Singh International Cricket Stadium, New Chandigarh": (
        "Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur"
    ),
    "Maharashtra Cricket Association Stadium": (
        "Maharashtra Cricket Association Stadium, Pune"
    ),
    "Subrata Roy Sahara Stadium": "Maharashtra Cricket Association Stadium, Pune",
    "Sardar Patel Stadium, Motera": "Narendra Modi Stadium, Ahmedabad",
    "Punjab Cricket Association IS Bindra Stadium": (
        "Punjab Cricket Association IS Bindra Stadium, Mohali"
    ),
    "Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh": (
        "Punjab Cricket Association IS Bindra Stadium, Mohali"
    ),
    "Punjab Cricket Association Stadium, Mohali": (
        "Punjab Cricket Association IS Bindra Stadium, Mohali"
    ),
    "Rajiv Gandhi International Stadium": (
        "Rajiv Gandhi International Stadium, Uppal, Hyderabad"
    ),
    "Rajiv Gandhi International Stadium, Uppal": (
        "Rajiv Gandhi International Stadium, Uppal, Hyderabad"
    ),
    "Sawai Mansingh Stadium": "Sawai Mansingh Stadium, Jaipur",
    "Sheikh Zayed Stadium": "Zayed Cricket Stadium, Abu Dhabi",
    "Wankhede Stadium": "Wankhede Stadium, Mumbai",
}

# Slash-format seasons mapped to their actual calendar year (verified by date range)
SEASON_YEAR_MAP = {
    "2007/08": "2008",
    "2009/10": "2010",
    "2020/21": "2020",
}

# Dismissals credited to the bowler (excludes run out, retired hurt/out, obstructing)
BOWLER_DISMISSAL_KINDS = [
    "caught",
    "bowled",
    "lbw",
    "caught and bowled",
    "stumped",
    "hit wicket",
]


def create_spark_session() -> SparkSession:
    """
    Start a local-mode PySpark session sized safely for our Ubuntu 18 VM.
    Input: none.
    Output: SparkSession running on 2 local CPU cores with 2 GB driver memory.
    Why: We limit memory and shuffle partitions so Spark runs fast without
    overloading our VM's RAM.
    """
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("IPL_Bronze_to_Silver_ETL")
        .config("spark.driver.memory", "2g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def trim_string_columns(df: DataFrame, cols: List[str]) -> DataFrame:
    """
    Clean leading/trailing spaces and turn empty strings ("") into proper NULLs.
    Input: a Spark DataFrame and a list of text column names.
    Output: the same DataFrame with trimmed text columns.
    Why: Extra spaces or blank strings can cause missed joins or wrong null checks.
    """
    for col_name in cols:
        trimmed = F.trim(F.col(col_name))
        df = df.withColumn(
            col_name,
            F.when(trimmed == "", F.lit(None)).otherwise(trimmed),
        )
    return df


def clean_matches(raw_matches: DataFrame) -> DataFrame:
    """
    Clean and standardize the raw match-level CSV into the Silver matches schema.
    Input: raw Bronze matches DataFrame.
    Output: cleaned Silver matches DataFrame with canonical teams, venues,
    integer season_year, and tie/no-result/DLS flags.
    Why: Downstream analytics and ML models need one consistent team name,
    stadium name, and date format across all 18 IPL seasons.
    """
    text_cols = [
        "season", "venue", "city", "team1", "team2",
        "toss_winner", "toss_decision", "winner", "eliminator",
        "outcome", "method", "player_of_match",
    ]
    df = trim_string_columns(raw_matches, text_cols)

    # Rename camelCase matchId to snake_case match_id and cast to integer
    df = df.withColumnRenamed("matchId", "match_id")
    df = df.withColumn("match_id", F.col("match_id").cast("int"))

    # Keep original season string as season_raw, and parse match date
    df = df.withColumnRenamed("season", "season_raw")
    df = df.withColumn("match_date", F.to_date(F.col("date"), "yyyy-MM-dd"))

    # Convert slash-format seasons (e.g. "2007/08") into integer year (2008)
    df = df.withColumn("season_year_str", F.col("season_raw"))
    df = df.replace(SEASON_YEAR_MAP, subset=["season_year_str"])
    df = df.withColumn("season_year", F.col("season_year_str").cast("int"))

    # Standardize renamed franchises across every team column using built-in replace
    team_cols = ["team1", "team2", "toss_winner", "winner", "eliminator"]
    df = df.replace(TEAM_NAME_MAP, subset=team_cols)

    # Standardize all 59 raw venue spellings into 36 canonical stadium names
    df = df.replace(VENUE_NAME_MAP, subset=["venue"])

    # Combine regular winner and super-over eliminator into one effective_winner column
    df = df.withColumn("effective_winner", F.coalesce(F.col("winner"), F.col("eliminator")))

    # Tie = winner is null AND eliminator is present
    df = df.withColumn(
        "is_tie",
        F.when(F.col("winner").isNull() & F.col("eliminator").isNotNull(), 1).otherwise(0),
    )

    # No result = both winner and eliminator are null
    df = df.withColumn(
        "is_no_result",
        F.when(F.col("winner").isNull() & F.col("eliminator").isNull(), 1).otherwise(0),
    )

    # D/L match flag (verified exact string "D/L")
    df = df.withColumn(
        "is_dls",
        F.when(F.col("method") == "D/L", 1).otherwise(0),
    )

    # CSV numbers sometimes arrive as decimal text like "140.0", so casting straight
    # to int can return NULL; going through double first converts them safely to int
    df = df.withColumn("winner_runs", F.col("winner_runs").cast("double").cast("int"))
    df = df.withColumn("winner_wickets", F.col("winner_wickets").cast("double").cast("int"))

    return df.select(
        "match_id",
        "season_raw",
        "season_year",
        "match_date",
        "city",
        "venue",
        "team1",
        "team2",
        "toss_winner",
        "toss_decision",
        "winner",
        "eliminator",
        "effective_winner",
        "winner_runs",
        "winner_wickets",
        "outcome",
        "method",
        "player_of_match",
        "is_tie",
        "is_no_result",
        "is_dls",
    )


def clean_deliveries(raw_deliveries: DataFrame, matches_silver: DataFrame) -> DataFrame:
    """
    Deduplicate, clean, and enrich the raw ball-by-ball CSV into Silver deliveries.
    Input: raw Bronze deliveries DataFrame and cleaned matches_silver DataFrame.
    Output: cleaned Silver deliveries DataFrame with cricket flags and match context.
    Why: Raw deliveries contain exact duplicate rows, 0-indexed overs, and
    run-count extras columns that must be standardized once for accurate stats.
    """
    # Drop exact duplicate rows strictly on raw Bronze columns first
    # (before renaming or adding any derived columns)
    df = raw_deliveries.dropDuplicates()

    text_cols = [
        "batting_team", "bowling_team", "batsman", "non_striker",
        "bowler", "dismissal_kind", "player_dismissed",
    ]
    df = trim_string_columns(df, text_cols)

    # Rename matchId to match_id and cast core numeric columns to integers
    df = df.withColumnRenamed("matchId", "match_id")
    df = df.withColumn("match_id", F.col("match_id").cast("int"))
    df = df.withColumn("inning", F.col("inning").cast("int"))
    df = df.withColumn("over", F.col("over").cast("int"))
    df = df.withColumn("ball", F.col("ball").cast("int"))
    df = df.withColumn("batsman_runs", F.col("batsman_runs").cast("int"))
    df = df.withColumn("extras", F.col("extras").cast("int"))

    # Standardize team names using the same canonical franchise dictionary
    df = df.replace(TEAM_NAME_MAP, subset=["batting_team", "bowling_team"])

    # Extras columns store run counts as decimal text (e.g., "1.0") or NULL;
    # cast through double->int safely and replace NULLs with 0
    df = df.withColumn("wide_runs", F.coalesce(F.col("isWide").cast("double").cast("int"), F.lit(0)))
    df = df.withColumn("noball_runs", F.coalesce(F.col("isNoBall").cast("double").cast("int"), F.lit(0)))
    df = df.withColumn("bye_runs", F.coalesce(F.col("Byes").cast("double").cast("int"), F.lit(0)))
    df = df.withColumn("legbye_runs", F.coalesce(F.col("LegByes").cast("double").cast("int"), F.lit(0)))
    df = df.withColumn("penalty_runs", F.coalesce(F.col("Penalty").cast("double").cast("int"), F.lit(0)))

    # over is 0-indexed (0-19) in raw data, so add 1 to get real over number (1-20)
    df = df.withColumn("over_number", F.col("over") + 1)

    # Match phase: check Super Over first (inning > 2), then Powerplay / Middle / Death
    df = df.withColumn(
        "match_phase",
        F.when(F.col("inning") > 2, "Super Over")
        .when(F.col("over_number").between(1, 6), "Powerplay")
        .when(F.col("over_number").between(7, 15), "Middle")
        .when(F.col("over_number").between(16, 20), "Death")
        .otherwise(F.lit(None)),
    )

    # Total runs scored on this delivery (batter runs + all extras)
    df = df.withColumn("total_runs", F.col("batsman_runs") + F.col("extras"))

    # Legal ball for bowler overs/economy: neither a wide nor a no-ball
    df = df.withColumn(
        "is_legal_ball",
        F.when((F.col("wide_runs") == 0) & (F.col("noball_runs") == 0), 1).otherwise(0),
    )

    # Batter ball faced: excludes wides, includes no-balls (standard cricket rule)
    df = df.withColumn(
        "is_batter_ball",
        F.when(F.col("wide_runs") == 0, 1).otherwise(0),
    )

    # Runs charged to the bowler: batter runs + wides + no-balls (excludes byes/legbyes/penalty)
    df = df.withColumn(
        "bowler_runs_conceded",
        F.col("batsman_runs") + F.col("wide_runs") + F.col("noball_runs"),
    )

    # Boundary and dot-ball convenience flags for fast Gold aggregations
    df = df.withColumn("is_four", F.when(F.col("batsman_runs") == 4, 1).otherwise(0))
    df = df.withColumn("is_six", F.when(F.col("batsman_runs") == 6, 1).otherwise(0))
    df = df.withColumn(
        "is_dot_ball",
        F.when((F.col("total_runs") == 0) & (F.col("is_legal_ball") == 1), 1).otherwise(0),
    )

    # Wicket indicators: any dismissal vs bowler-credited dismissal
    df = df.withColumn("is_wicket", F.when(F.col("dismissal_kind").isNotNull(), 1).otherwise(0))
    df = df.withColumn(
        "is_bowler_wicket",
        F.when(F.col("dismissal_kind").isin(BOWLER_DISMISSAL_KINDS), 1).otherwise(0),
    )

    # Super over flag: innings 3, 4, 5, 6 are super overs (filter out for standard career stats)
    df = df.withColumn("is_super_over", F.when(F.col("inning") > 2, 1).otherwise(0))

    # Pull season_year, match_date, and canonical venue directly from matches_silver
    # so both Silver tables always share identical match-level metadata
    match_context = matches_silver.select("match_id", "season_year", "match_date", "venue")
    df = df.join(match_context, on="match_id", how="left")

    return df.select(
        "match_id",
        "season_year",
        "match_date",
        "venue",
        "inning",
        "over",
        "over_number",
        "ball",
        "match_phase",
        "batting_team",
        "bowling_team",
        "batsman",
        "non_striker",
        "bowler",
        "batsman_runs",
        "extras",
        "total_runs",
        "bowler_runs_conceded",
        "wide_runs",
        "noball_runs",
        "bye_runs",
        "legbye_runs",
        "penalty_runs",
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
    )


def reconcile_bronze_vs_silver(
    raw_matches: DataFrame,
    raw_deliveries: DataFrame,
    matches_silver: DataFrame,
    deliveries_silver: DataFrame,
) -> None:
    """
    Compare key totals, domain validity, and null counts between Bronze and Silver.
    Input: Bronze raw DataFrames and Silver cleaned DataFrames.
    Output: prints a clear PASS/FAIL report and raises AssertionError if any check fails.
    Why: Uses single-pass .agg() queries for speed, derives expected counts dynamically
    from trimmed Bronze rules, and explicitly audits dropped duplicates.
    """
    # 1. Dynamically measure exact duplicate rows and their runs in Bronze deliveries
    dup_groups = (
        raw_deliveries.groupBy(raw_deliveries.columns)
        .count()
        .filter(F.col("count") > 1)
    )
    dup_summary = dup_groups.select(
        F.coalesce(F.sum(F.col("count") - 1), F.lit(0)).alias("dropped_rows"),
        F.coalesce(
            F.sum(
                (F.col("count") - 1)
                * (F.col("batsman_runs").cast("int") + F.col("extras").cast("int"))
            ),
            F.lit(0),
        ).alias("dropped_runs"),
    ).collect()[0]
    expected_dup_rows = int(dup_summary["dropped_rows"])
    expected_dup_runs = int(dup_summary["dropped_runs"])

    # 2. Single-pass Bronze matches metrics (trimming raw strings before null/text checks)
    raw_m_trimmed = trim_string_columns(raw_matches, ["winner", "eliminator", "method", "outcome"])
    b_m = raw_m_trimmed.agg(
        F.count("*").alias("rows"),
        F.sum(F.when(F.col("winner").isNull() & F.col("eliminator").isNotNull(), 1).otherwise(0)).alias("ties"),
        F.sum(F.when(F.col("winner").isNull() & F.col("eliminator").isNull(), 1).otherwise(0)).alias("no_result"),
        F.sum(F.when(F.lower(F.col("outcome")) == "tie", 1).otherwise(0)).alias("outcome_ties"),
        F.sum(F.when(F.lower(F.col("outcome")) == "no result", 1).otherwise(0)).alias("outcome_no_result"),
        F.sum(F.when(F.col("method") == "D/L", 1).otherwise(0)).alias("dls"),
    ).collect()[0]

    # 3. Single-pass Bronze deliveries metrics (raw total + deduplicated wicket/super-over checks)
    b_d_raw = raw_deliveries.agg(
        F.count("*").alias("rows"),
        F.sum(F.col("batsman_runs").cast("int") + F.col("extras").cast("int")).alias("total_runs"),
    ).collect()[0]

    raw_d_dedup = trim_string_columns(raw_deliveries.dropDuplicates(), ["dismissal_kind"])
    b_d_dedup = raw_d_dedup.agg(
        F.sum(F.when(F.col("dismissal_kind").isNotNull(), 1).otherwise(0)).alias("wickets"),
        F.sum(F.when(F.col("dismissal_kind").isin(BOWLER_DISMISSAL_KINDS), 1).otherwise(0)).alias("bowler_wickets"),
        F.sum(F.when(F.col("inning").cast("int") > 2, 1).otherwise(0)).alias("super_over"),
    ).collect()[0]

    # 4. Single-pass Silver matches metrics (counts, PK uniqueness, flags, nulls)
    s_m = matches_silver.agg(
        F.count("*").alias("rows"),
        F.countDistinct("match_id").alias("unique_match_ids"),
        F.countDistinct("venue").alias("unique_venues"),
        F.sum("is_tie").alias("ties"),
        F.sum("is_no_result").alias("no_result"),
        F.sum("is_dls").alias("dls"),
        F.sum(F.when(F.col("match_id").isNull(), 1).otherwise(0)).alias("null_match_id"),
        F.sum(F.when(F.col("match_date").isNull(), 1).otherwise(0)).alias("null_match_date"),
        F.sum(F.when(F.col("season_year").isNull(), 1).otherwise(0)).alias("null_season_year"),
        F.sum(F.when(F.col("venue").isNull(), 1).otherwise(0)).alias("null_venue"),
    ).collect()[0]

    # 5. Single-pass Silver deliveries metrics (totals, validity, extras reconciliation, nulls)
    extras_sum_expr = (
        F.col("wide_runs") + F.col("noball_runs") + F.col("bye_runs")
        + F.col("legbye_runs") + F.col("penalty_runs")
    )
    s_d = deliveries_silver.agg(
        F.count("*").alias("rows"),
        F.sum("total_runs").alias("total_runs"),
        F.sum("is_wicket").alias("wickets"),
        F.sum("is_bowler_wicket").alias("bowler_wickets"),
        F.sum("is_super_over").alias("super_over"),
        F.sum(F.when(extras_sum_expr != F.col("extras"), 1).otherwise(0)).alias("extras_mismatch"),
        F.sum(
            F.when(
                F.col("is_legal_ball").isNull() | ~F.col("is_legal_ball").isin(VALID_LEGAL_BALL_VALUES),
                1,
            ).otherwise(0)
        ).alias("invalid_legal_ball"),
        F.sum(
            F.when(
                F.col("match_phase").isNull() | ~F.col("match_phase").isin(VALID_MATCH_PHASES),
                1,
            ).otherwise(0)
        ).alias("invalid_match_phase"),
        F.sum(F.when(F.col("match_id").isNull(), 1).otherwise(0)).alias("null_match_id"),
        F.sum(F.when(F.col("season_year").isNull(), 1).otherwise(0)).alias("null_season_year"),
        F.sum(F.when(F.col("match_date").isNull(), 1).otherwise(0)).alias("null_match_date"),
        F.sum(F.when(F.col("inning").isNull(), 1).otherwise(0)).alias("null_inning"),
        F.sum(F.when(F.col("over").isNull(), 1).otherwise(0)).alias("null_over"),
        F.sum(F.when(F.col("batsman").isNull(), 1).otherwise(0)).alias("null_batsman"),
        F.sum(F.when(F.col("bowler").isNull(), 1).otherwise(0)).alias("null_bowler"),
        F.sum(F.when(F.col("total_runs").isNull(), 1).otherwise(0)).alias("null_total_runs"),
        F.sum(F.when(F.col("is_legal_ball").isNull(), 1).otherwise(0)).alias("null_is_legal_ball"),
        F.sum(F.when(F.col("match_phase").isNull(), 1).otherwise(0)).alias("null_match_phase"),
    ).collect()[0]

    # 6. Distinct canonical teams and FK orphan check
    s_teams_m = matches_silver.select("team1").union(matches_silver.select("team2")).distinct().count()
    s_teams_d = deliveries_silver.select("batting_team").union(deliveries_silver.select("bowling_team")).distinct().count()
    orphan_deliveries = deliveries_silver.join(
        matches_silver.select("match_id"), on="match_id", how="left_anti"
    ).count()

    null_checks = {
        "matches.match_id": s_m["null_match_id"],
        "matches.match_date": s_m["null_match_date"],
        "matches.season_year": s_m["null_season_year"],
        "matches.venue": s_m["null_venue"],
        "deliveries.match_id": s_d["null_match_id"],
        "deliveries.inning": s_d["null_inning"],
        "deliveries.over": s_d["null_over"],
        "deliveries.season_year": s_d["null_season_year"],
        "deliveries.match_date": s_d["null_match_date"],
        "deliveries.batsman": s_d["null_batsman"],
        "deliveries.bowler": s_d["null_bowler"],
        "deliveries.total_runs": s_d["null_total_runs"],
        "deliveries.is_legal_ball": s_d["null_is_legal_ball"],
        "deliveries.match_phase": s_d["null_match_phase"],
    }

    print("\n" + "=" * 72)
    print("BRONZE -> SILVER RECONCILIATION REPORT")
    print("=" * 72)
    print(f"Matches rows             : Bronze {b_m['rows']:,} | Silver {s_m['rows']:,} | Unique match_id {s_m['unique_match_ids']:,}")
    print(f"Deliveries rows          : Bronze {b_d_raw['rows']:,} | Silver {s_d['rows']:,} | Delta {s_d['rows'] - b_d_raw['rows']}")
    print(f"Total runs               : Bronze {b_d_raw['total_runs']:,} | Silver {s_d['total_runs']:,} | Delta {s_d['total_runs'] - b_d_raw['total_runs']}")
    print(f"Dropped rows audit       : Reason = Exact duplicate rows in Bronze | Dropped = {expected_dup_rows} rows, {expected_dup_runs} runs")
    print(f"Total wickets            : Bronze(dedup) {b_d_dedup['wickets']:,} | Silver {s_d['wickets']:,} | Delta {s_d['wickets'] - b_d_dedup['wickets']}")
    print(f"Bowler wickets           : Bronze(dedup) {b_d_dedup['bowler_wickets']:,} | Silver {s_d['bowler_wickets']:,} | Delta {s_d['bowler_wickets'] - b_d_dedup['bowler_wickets']}")
    print(f"Super-over deliveries    : Bronze(dedup) {b_d_dedup['super_over']:,} | Silver {s_d['super_over']:,} | Delta {s_d['super_over'] - b_d_dedup['super_over']}")
    print(f"Outcome cross-check      : ties={s_m['ties']} (null-rule {b_m['ties']}, outcome 'tie' {b_m['outcome_ties']}) | no_result={s_m['no_result']} (null-rule {b_m['no_result']}, outcome 'no result' {b_m['outcome_no_result']}) | dls={s_m['dls']}/{b_m['dls']}")
    print(f"Canonical entities       : teams(m)={s_teams_m}, teams(d)={s_teams_d} (Phase 1 baseline {PHASE1_AUDIT_EXPECTED_TEAMS}) | venues={s_m['unique_venues']} (Phase 1 baseline {PHASE1_AUDIT_EXPECTED_VENUES})")
    print(f"Extras component check   : mismatched rows = {s_d['extras_mismatch']} (exp 0)")
    print(f"Domain validity          : invalid is_legal_ball={s_d['invalid_legal_ball']} (exp 0) | invalid match_phase={s_d['invalid_match_phase']} (exp 0)")
    print(f"Orphan deliveries FK     : {orphan_deliveries} (exp 0)")
    print(f"Critical key/player nulls: {null_checks}")

    assert s_m["rows"] == b_m["rows"], "Match count mismatch between Bronze and Silver!"
    assert s_m["unique_match_ids"] == s_m["rows"], "Duplicate match_id found in matches_silver!"
    assert (b_d_raw["rows"] - s_d["rows"]) == expected_dup_rows, "Dropped delivery row count does not match Bronze duplicates!"
    assert (b_d_raw["total_runs"] - s_d["total_runs"]) == expected_dup_runs, "Dropped runs total does not match Bronze duplicates!"
    assert s_d["wickets"] == b_d_dedup["wickets"], "Total wicket count mismatch!"
    assert s_d["bowler_wickets"] == b_d_dedup["bowler_wickets"], "Bowler wicket count mismatch!"
    assert s_d["super_over"] == b_d_dedup["super_over"], "Super-over delivery count mismatch!"
    assert s_m["ties"] == b_m["ties"] == b_m["outcome_ties"], "Tie count mismatch against null-rule or outcome column!"
    assert s_m["no_result"] == b_m["no_result"] == b_m["outcome_no_result"], "No-result count mismatch against null-rule or outcome column!"
    assert s_m["dls"] == b_m["dls"], "D/L count mismatch!"
    assert s_teams_m == PHASE1_AUDIT_EXPECTED_TEAMS and s_teams_d == PHASE1_AUDIT_EXPECTED_TEAMS, "Canonical team baseline mismatch!"
    assert s_m["unique_venues"] == PHASE1_AUDIT_EXPECTED_VENUES, "Canonical venue baseline mismatch!"
    assert s_d["extras_mismatch"] == 0, f"Extras component mismatch in {s_d['extras_mismatch']} rows!"
    assert s_d["invalid_legal_ball"] == 0, f"Invalid is_legal_ball rows found: {s_d['invalid_legal_ball']}"
    assert s_d["invalid_match_phase"] == 0, f"Invalid match_phase rows found: {s_d['invalid_match_phase']}"
    assert orphan_deliveries == 0, "Orphan delivery match_ids found!"
    assert all(v == 0 for v in null_checks.values()), f"Nulls found in critical columns: {null_checks}"
    print("ALL RECONCILIATION CHECKS PASSED!")
    print("=" * 72)


def write_silver_parquet(matches_silver: DataFrame, deliveries_silver: DataFrame) -> None:
    """
    Save the cleaned Silver DataFrames to disk in compressed Parquet format.
    Input: cleaned matches_silver and deliveries_silver DataFrames.
    Output: Parquet folders under data/silver/.
    Why: Parquet preserves column types and compresses ~30 MB of CSV down to a
    few megabytes for fast downstream Gold and ML reads.
    """
    Path("data/silver").mkdir(parents=True, exist_ok=True)
    matches_silver.coalesce(1).write.mode("overwrite").parquet(SILVER_MATCHES_OUT)
    deliveries_silver.coalesce(2).write.mode("overwrite").parquet(SILVER_DELIVERIES_OUT)
    logger.info("Saved %s and %s", SILVER_MATCHES_OUT, SILVER_DELIVERIES_OUT)


def main() -> None:
    """
    Run the complete Bronze -> Silver pipeline and always stop Spark cleanly.
    Input: none (reads Bronze CSV paths defined at top of file).
    Output: verified Silver Parquet tables on disk.
    Why: Putting spark.stop() in a finally block guarantees JVM resources are
    freed even if a validation assertion fails.
    """
    spark = create_spark_session()
    try:
        logger.info("Reading Bronze CSV files...")
        raw_matches = spark.read.option("header", "true").csv(BRONZE_MATCHES)
        raw_deliveries = spark.read.option("header", "true").csv(BRONZE_DELIVERIES)

        logger.info("Cleaning Matches -> Silver...")
        matches_silver = clean_matches(raw_matches).cache()

        logger.info("Cleaning Deliveries -> Silver...")
        deliveries_silver = clean_deliveries(raw_deliveries, matches_silver).cache()

        reconcile_bronze_vs_silver(raw_matches, raw_deliveries, matches_silver, deliveries_silver)
        write_silver_parquet(matches_silver, deliveries_silver)
    finally:
        spark.stop()
        logger.info("Spark session stopped cleanly.")


if __name__ == "__main__":
    main()
