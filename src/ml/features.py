"""
Phase 4 (Step 4A): Leakage-Free Chronological Feature Engineering

Reads cleaned Silver Parquet tables sorted strictly by (match_date, match_id)
and builds training/validation/test feature datasets for all 3 ML tasks using
ONLY information available prior to each prediction point.

Also exports a compact latest_feature_state dictionary so predict.py can run
fast, zero-skew inference on Streamlit Cloud without needing Silver Parquet.
"""

import logging
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SILVER_MATCHES = PROJECT_ROOT / "data/silver/matches_silver.parquet"
SILVER_DELIVERIES = PROJECT_ROOT / "data/silver/deliveries_silver.parquet"

# Chronological split boundaries (identical across all 3 ML tasks)
TRAIN_END_YEAR = 2022
VAL_YEAR = 2023
TEST_START_YEAR = 2024

# Sensible neutral priors used when a team, venue, or batter has 0 prior matches
DEFAULT_WIN_PCT = 0.50
DEFAULT_TEAM_RUNS = 160.0
DEFAULT_VENUE_SCORE = 160.0
DEFAULT_BATTER_AVG = 22.0
DEFAULT_BATTER_SR = 125.0
DEFAULT_BOWL_ECON = 8.2

FIRST_INNINGS_STAGES = [0, 6, 10, 15]


def assign_split(season_year: int) -> str:
    """Map an integer season_year to train / val / test chronologically."""
    if season_year <= TRAIN_END_YEAR:
        return "train"
    if season_year == VAL_YEAR:
        return "val"
    return "test"


def shrunk_rate(successes: float, trials: int, prior_rate: float, m: float = 3.0) -> float:
    """
    Compute an empirical-Bayes smoothed rate so tiny sample sizes don't overfit.
    Example: 1 win in 1 match -> (1 + 3*0.5) / (1 + 3) = 0.625 instead of 1.00.
    """
    return round((successes + m * prior_rate) / (trials + m), 4)


def load_silver_tables() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load Silver matches and regular-play deliveries sorted chronologically."""
    matches = pd.read_parquet(SILVER_MATCHES)
    matches["match_date"] = pd.to_datetime(matches["match_date"])
    matches = matches.sort_values(["match_date", "match_id"]).reset_index(drop=True)

    deliveries = pd.read_parquet(SILVER_DELIVERIES)
    deliveries = deliveries[deliveries["is_super_over"] == 0].copy()
    return matches, deliveries


def build_match_winner_dataset(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Build leakage-free Pre-Toss and Post-Toss features for Task A (Match Winner).
    Walks through matches in strict chronological order, computing features BEFORE
    recording the outcome of the current match into running history.
    """
    # Precompute team runs per match from regular-play deliveries (for recent scoring form)
    team_match_runs = (
        deliveries.groupby(["match_id", "batting_team"])["total_runs"]
        .sum()
        .to_dict()
    )

    # Identify which team batted first in each match (from inning == 1)
    inn1_bat_team = (
        deliveries[deliveries["inning"] == 1]
        .drop_duplicates("match_id")
        .set_index("match_id")["batting_team"]
        .to_dict()
    )

    # Running historical trackers (updated ONLY AFTER each match's features are recorded)
    team_recent_wins: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10))
    team_overall_wins: Dict[str, int] = defaultdict(int)
    team_overall_played: Dict[str, int] = defaultdict(int)
    team_recent_runs: Dict[str, deque] = defaultdict(lambda: deque(maxlen=5))

    # H2H tracker: (team_a, team_b) -> [team_a_wins, total_decided_matches]
    h2h_stats: Dict[Tuple[str, str], List[int]] = defaultdict(lambda: [0, 0])
    # Team-at-venue tracker: (team, venue) -> [wins, decided_matches]
    team_venue_stats: Dict[Tuple[str, str], List[int]] = defaultdict(lambda: [0, 0])
    # Venue bat-first tracker: venue -> [bat_first_wins, decided_non_tie_matches]
    venue_bat_first_stats: Dict[str, List[int]] = defaultdict(lambda: [0, 0])

    rows = []

    for row in matches.itertuples(index=False):
        mid = int(row.match_id)
        t1 = row.team1
        t2 = row.team2
        venue = row.venue
        toss_w = row.toss_winner
        toss_d = row.toss_decision

        # --- 1. Compute STRICTLY PRIOR features BEFORE seeing current match outcome ---
        t1_last5 = list(team_recent_wins[t1])[-5:]
        t2_last5 = list(team_recent_wins[t2])[-5:]
        t1_last10 = list(team_recent_wins[t1])
        t2_last10 = list(team_recent_wins[t2])

        t1_win_l5 = shrunk_rate(sum(t1_last5), len(t1_last5), DEFAULT_WIN_PCT, m=3.0)
        t2_win_l5 = shrunk_rate(sum(t2_last5), len(t2_last5), DEFAULT_WIN_PCT, m=3.0)
        t1_win_l10 = shrunk_rate(sum(t1_last10), len(t1_last10), DEFAULT_WIN_PCT, m=3.0)
        t2_win_l10 = shrunk_rate(sum(t2_last10), len(t2_last10), DEFAULT_WIN_PCT, m=3.0)

        t1_overall = shrunk_rate(team_overall_wins[t1], team_overall_played[t1], DEFAULT_WIN_PCT, m=5.0)
        t2_overall = shrunk_rate(team_overall_wins[t2], team_overall_played[t2], DEFAULT_WIN_PCT, m=5.0)

        h2h_w, h2h_n = h2h_stats[(t1, t2)]
        h2h_t1_win_pct = shrunk_rate(h2h_w, h2h_n, DEFAULT_WIN_PCT, m=3.0)

        tv1_w, tv1_n = team_venue_stats[(t1, venue)]
        tv2_w, tv2_n = team_venue_stats[(t2, venue)]
        t1_venue_win_pct = shrunk_rate(tv1_w, tv1_n, DEFAULT_WIN_PCT, m=3.0)
        t2_venue_win_pct = shrunk_rate(tv2_w, tv2_n, DEFAULT_WIN_PCT, m=3.0)

        t1_runs_l5 = float(np.mean(team_recent_runs[t1])) if team_recent_runs[t1] else DEFAULT_TEAM_RUNS
        t2_runs_l5 = float(np.mean(team_recent_runs[t2])) if team_recent_runs[t2] else DEFAULT_TEAM_RUNS

        vbf_w, vbf_n = venue_bat_first_stats[venue]
        venue_bat_first_win_pct = shrunk_rate(vbf_w, vbf_n, DEFAULT_WIN_PCT, m=5.0)

        # Post-toss features (explicitly includes team1_bats_first)
        toss_winner_is_t1 = 1 if toss_w == t1 else 0
        team1_bats_first = 1 if ((toss_w == t1 and toss_d == "bat") or (toss_w == t2 and toss_d == "field")) else 0

        # Record training/eval row only for decided matches (exclude 8 no_result matches)
        if int(row.is_no_result) == 0 and pd.notna(row.effective_winner):
            rows.append(
                {
                    "match_id": mid,
                    "season_year": int(row.season_year),
                    "match_date": row.match_date,
                    "split": assign_split(int(row.season_year)),
                    "team1": t1,
                    "team2": t2,
                    "venue": venue,
                    "team1_win_pct_last5": t1_win_l5,
                    "team2_win_pct_last5": t2_win_l5,
                    "team1_win_pct_last10": t1_win_l10,
                    "team2_win_pct_last10": t2_win_l10,
                    "team1_overall_win_pct": t1_overall,
                    "team2_overall_win_pct": t2_overall,
                    "h2h_team1_win_pct": h2h_t1_win_pct,
                    "team1_venue_win_pct": t1_venue_win_pct,
                    "team2_venue_win_pct": t2_venue_win_pct,
                    "team1_avg_runs_last5": round(t1_runs_l5, 2),
                    "team2_avg_runs_last5": round(t2_runs_l5, 2),
                    # Post-toss additions
                    "toss_winner_is_team1": toss_winner_is_t1,
                    "toss_decision": toss_d,
                    "team1_bats_first": team1_bats_first,
                    "venue_bat_first_win_pct": venue_bat_first_win_pct,
                    # Target
                    "team1_won": 1 if row.effective_winner == t1 else 0,
                }
            )

        # --- 2. Update running historical trackers AFTER recording this match ---
        if int(row.is_no_result) == 0 and int(row.is_dls) == 0:
            if (mid, t1) in team_match_runs:
                team_recent_runs[t1].append(float(team_match_runs[(mid, t1)]))
            if (mid, t2) in team_match_runs:
                team_recent_runs[t2].append(float(team_match_runs[(mid, t2)]))

        if int(row.is_no_result) == 0 and pd.notna(row.effective_winner):
            t1_won = 1 if row.effective_winner == t1 else 0
            t2_won = 1 - t1_won

            team_recent_wins[t1].append(t1_won)
            team_recent_wins[t2].append(t2_won)
            team_overall_wins[t1] += t1_won
            team_overall_wins[t2] += t2_won
            team_overall_played[t1] += 1
            team_overall_played[t2] += 1

            h2h_stats[(t1, t2)][0] += t1_won
            h2h_stats[(t1, t2)][1] += 1
            h2h_stats[(t2, t1)][0] += t2_won
            h2h_stats[(t2, t1)][1] += 1

            team_venue_stats[(t1, venue)][0] += t1_won
            team_venue_stats[(t1, venue)][1] += 1
            team_venue_stats[(t2, venue)][0] += t2_won
            team_venue_stats[(t2, venue)][1] += 1

            if int(row.is_tie) == 0 and mid in inn1_bat_team:
                bat_first_won = 1 if row.winner == inn1_bat_team[mid] else 0
                venue_bat_first_stats[venue][0] += bat_first_won
                venue_bat_first_stats[venue][1] += 1

    # Snapshot latest state for zero-skew inference in predict.py
    latest_match_state = {
        "team_recent_wins": {k: list(v) for k, v in team_recent_wins.items()},
        "team_overall_wins": dict(team_overall_wins),
        "team_overall_played": dict(team_overall_played),
        "team_recent_runs": {k: list(v) for k, v in team_recent_runs.items()},
        "h2h_stats": {f"{k[0]}|||{k[1]}": v for k, v in h2h_stats.items()},
        "team_venue_stats": {f"{k[0]}|||{k[1]}": v for k, v in team_venue_stats.items()},
        "venue_bat_first_stats": dict(venue_bat_first_stats),
    }

    return pd.DataFrame(rows), latest_match_state


def build_first_innings_datasets(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> Tuple[Dict[int, pd.DataFrame], Dict[str, Any]]:
    """
    Build leakage-free stage-specific datasets (stages 0, 6, 10, 15) for Task B.
    Excludes no_result, DLS, and truly abandoned 1st innings (max_over < 20 AND
    total_wickets < 10), while preserving legitimate 10-wicket all-out innings.
    """
    inn1 = deliveries[deliveries["inning"] == 1].copy()

    # Summarize each 1st innings to check completeness and final score
    inn1_summary = (
        inn1.groupby("match_id")
        .agg(
            batting_team=("batting_team", "first"),
            bowling_team=("bowling_team", "first"),
            final_score=("total_runs", "sum"),
            total_wickets=("is_wicket", "sum"),
            max_over=("over_number", "max"),
        )
        .reset_index()
    )

    m_inn1 = matches.merge(inn1_summary, on="match_id", how="inner")
    m_inn1 = m_inn1.sort_values(["match_date", "match_id"]).reset_index(drop=True)

    # Precompute cumulative per-over snapshots for fast checkpoint lookup
    over_agg = (
        inn1.groupby(["match_id", "over_number"])
        .agg(
            over_runs=("total_runs", "sum"),
            over_wickets=("is_wicket", "sum"),
            over_boundaries=("is_four", "sum"),
            over_sixes=("is_six", "sum"),
        )
        .reset_index()
    )
    over_agg["over_boundaries"] = over_agg["over_boundaries"] + over_agg["over_sixes"]
    over_groups = {mid: grp for mid, grp in over_agg.groupby("match_id")}

    # Running strictly-prior trackers
    venue_inn1_scores: Dict[str, List[float]] = defaultdict(list)
    bat_team_inn1_last5: Dict[str, deque] = defaultdict(lambda: deque(maxlen=5))
    bowl_team_inn1_last5: Dict[str, deque] = defaultdict(lambda: deque(maxlen=5))

    stage_rows: Dict[int, List[Dict[str, Any]]] = {s: [] for s in FIRST_INNINGS_STAGES}

    for row in m_inn1.itertuples(index=False):
        mid = int(row.match_id)
        venue = row.venue
        bat_t = row.batting_team
        bowl_t = row.bowling_team
        final_score = int(row.final_score)
        total_wkts = int(row.total_wickets)
        max_ov = int(row.max_over)

        # Keep legitimate 20-over innings AND legitimate 10-wicket all-outs;
        # exclude only no_result, DLS, or truly abandoned innings (max_over < 20 AND wkts < 10)
        is_abandoned_inn1 = (max_ov < 20) and (total_wkts < 10)
        is_valid_training_inn1 = (
            int(row.is_no_result) == 0
            and int(row.is_dls) == 0
            and not is_abandoned_inn1
        )

        # Compute strictly prior pre-match context BEFORE updating history
        v_scores = venue_inn1_scores[venue]
        venue_avg_prior = (
            round((sum(v_scores) + 3.0 * DEFAULT_VENUE_SCORE) / (len(v_scores) + 3.0), 2)
            if v_scores
            else DEFAULT_VENUE_SCORE
        )
        bat_avg_l5 = float(np.mean(bat_team_inn1_last5[bat_t])) if bat_team_inn1_last5[bat_t] else DEFAULT_TEAM_RUNS
        bowl_avg_l5 = float(np.mean(bowl_team_inn1_last5[bowl_t])) if bowl_team_inn1_last5[bowl_t] else DEFAULT_TEAM_RUNS

        if is_valid_training_inn1:
            base_record = {
                "match_id": mid,
                "season_year": int(row.season_year),
                "match_date": row.match_date,
                "split": assign_split(int(row.season_year)),
                "batting_team": bat_t,
                "bowling_team": bowl_t,
                "venue": venue,
                "venue_avg_inn1_prior": venue_avg_prior,
                "bat_team_avg_inn1_last5": round(bat_avg_l5, 2),
                "bowl_team_avg_conceded_last5": round(bowl_avg_l5, 2),
                "final_score": final_score,
            }

            # Stage 0: Pre-match (no live innings info; _audit_ column is audit-only, never a feature)
            stage0_rec = dict(base_record)
            stage0_rec["_audit_total_wickets_final"] = total_wkts
            stage_rows[0].append(stage0_rec)

            # Stages 6, 10, 15: Live match checkpoints (exclude if already all-out before stage)
            m_overs = over_groups[mid]
            for stg in [6, 10, 15]:
                if max_ov < stg:
                    continue
                up_to = m_overs[m_overs["over_number"] <= stg]
                wkts_so_far = int(up_to["over_wickets"].sum())
                if wkts_so_far >= 10:
                    continue

                runs_so_far = int(up_to["over_runs"].sum())
                bounds_so_far = int(up_to["over_boundaries"].sum())
                curr_rr = round(runs_so_far / float(stg), 2)

                rec = dict(base_record)
                rec["runs_so_far"] = runs_so_far
                rec["wickets_lost"] = wkts_so_far
                rec["current_run_rate"] = curr_rr
                rec["boundaries_so_far"] = bounds_so_far

                if stg >= 10:
                    recent_window = 4 if stg == 10 else 5
                    rec_slice = m_overs[
                        (m_overs["over_number"] > stg - recent_window)
                        & (m_overs["over_number"] <= stg)
                    ]
                    rec["recent_runs"] = int(rec_slice["over_runs"].sum())
                    rec["recent_wickets"] = int(rec_slice["over_wickets"].sum())

                stage_rows[stg].append(rec)

            # Update running trackers ONLY AFTER recording this match
            venue_inn1_scores[venue].append(float(final_score))
            bat_team_inn1_last5[bat_t].append(float(final_score))
            bowl_team_inn1_last5[bowl_t].append(float(final_score))

    stage_dfs = {s: pd.DataFrame(rows) for s, rows in stage_rows.items()}
    latest_inn1_state = {
        "venue_inn1_scores": dict(venue_inn1_scores),
        "bat_team_inn1_last5": {k: list(v) for k, v in bat_team_inn1_last5.items()},
        "bowl_team_inn1_last5": {k: list(v) for k, v in bowl_team_inn1_last5.items()},
    }
    return stage_dfs, latest_inn1_state


def build_player_vs_team_dataset(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Build leakage-free Batter vs Opponent Team features for Task C.
    Excludes 'retired hurt' from prior dismissals and drops 'inning' so Ask IPL
    pre-match queries work cleanly without needing toss/innings order.
    """
    valid_matches = matches[(matches["is_no_result"] == 0) & (matches["is_dls"] == 0)][
        ["match_id", "season_year", "match_date", "venue"]
    ]
    d_clean = deliveries.drop(columns=["season_year", "match_date", "venue"], errors="ignore")
    d_valid = d_clean.merge(valid_matches, on="match_id", how="inner")

    # Per-match batter innings totals
    bat_inn = (
        d_valid.groupby(["match_id", "season_year", "match_date", "venue", "batsman", "bowling_team"])
        .agg(
            runs=("batsman_runs", "sum"),
            balls=("is_batter_ball", "sum"),
        )
        .reset_index()
    )

    # Exact cricket dismissals per (match_id, player_dismissed) excluding 'retired hurt'
    dismissed_flags = (
        d_valid[
            d_valid["player_dismissed"].notna()
            & (d_valid["dismissal_kind"].fillna("").str.lower() != "retired hurt")
        ]
        .groupby(["match_id", "player_dismissed"])
        .size()
        .reset_index(name="was_out")
    )
    dismissed_flags["was_out"] = 1
    bat_inn = bat_inn.merge(
        dismissed_flags,
        left_on=["match_id", "batsman"],
        right_on=["match_id", "player_dismissed"],
        how="left",
    )
    bat_inn["was_out"] = bat_inn["was_out"].fillna(0).astype(int)
    bat_inn = bat_inn.drop(columns=["player_dismissed"])
    bat_inn = bat_inn.sort_values(["match_date", "match_id", "batsman"]).reset_index(drop=True)

    # Team bowling economy per match (for opponent recent bowling strength)
    team_bowl_match = (
        d_valid.groupby(["match_id", "bowling_team"])
        .agg(runs_conceded=("bowler_runs_conceded", "sum"), legal_balls=("is_legal_ball", "sum"))
        .reset_index()
    )
    team_bowl_match["match_econ"] = np.where(
        team_bowl_match["legal_balls"] > 0,
        team_bowl_match["runs_conceded"] / (team_bowl_match["legal_balls"] / 6.0),
        DEFAULT_BOWL_ECON,
    )
    bowl_econ_lookup = team_bowl_match.set_index(["match_id", "bowling_team"])["match_econ"].to_dict()

    # Venue 1st-innings score lookup per match (for prior venue scoring environment)
    venue_inn1_lookup = (
        d_valid[d_valid["inning"] == 1]
        .groupby("match_id")["total_runs"]
        .sum()
        .to_dict()
    )

    # Running strictly-prior batter, opponent, and venue trackers
    batter_career: Dict[str, List[float]] = defaultdict(lambda: [0.0, 0, 0, 0])  # [runs, balls, outs, innings]
    batter_recent_runs: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10))
    batter_recent_balls: Dict[str, deque] = defaultdict(lambda: deque(maxlen=5))
    batter_vs_opp: Dict[Tuple[str, str], List[float]] = defaultdict(lambda: [0.0, 0, 0])  # [runs, outs, innings]
    opp_recent_econ: Dict[str, deque] = defaultdict(lambda: deque(maxlen=5))
    venue_scores: Dict[str, List[float]] = defaultdict(list)

    rows = []

    # Process match-by-match in strict chronological order so same-match teammates never leak
    for (m_date, mid), grp in bat_inn.groupby(["match_date", "match_id"], sort=True):
        venue = grp["venue"].iloc[0]
        season_y = int(grp["season_year"].iloc[0])

        v_hist = venue_scores[venue]
        venue_avg_prior = (
            round((sum(v_hist) + 3.0 * DEFAULT_VENUE_SCORE) / (len(v_hist) + 3.0), 2)
            if v_hist
            else DEFAULT_VENUE_SCORE
        )

        # 1. Compute STRICTLY PRIOR features for every batter in this match
        for r in grp.itertuples(index=False):
            batter = r.batsman
            opp = r.bowling_team

            c_runs, c_balls, c_outs, c_inns = batter_career[batter]
            career_avg_prior = round((c_runs + 5.0 * DEFAULT_BATTER_AVG) / (c_outs + 5.0), 2)
            career_sr_prior = (
                round(((c_runs + 30.0 * (DEFAULT_BATTER_SR / 100.0)) * 100.0) / (c_balls + 30.0), 2)
                if c_balls > 0
                else DEFAULT_BATTER_SR
            )

            rec_runs_10 = list(batter_recent_runs[batter])
            rec_runs_5 = rec_runs_10[-5:]
            rec_balls_5 = list(batter_recent_balls[batter])

            recent_avg_l5 = round(float(np.mean(rec_runs_5)), 2) if rec_runs_5 else career_avg_prior
            recent_avg_l10 = round(float(np.mean(rec_runs_10)), 2) if rec_runs_10 else career_avg_prior
            total_rec_balls = sum(rec_balls_5)
            recent_sr_l5 = (
                round(
                    ((sum(rec_runs_5) + 15.0 * (career_sr_prior / 100.0)) * 100.0)
                    / (total_rec_balls + 15.0),
                    2,
                )
                if total_rec_balls > 0
                else career_sr_prior
            )

            vo_runs, vo_outs, vo_inns = batter_vs_opp[(batter, opp)]
            vs_opp_avg_prior = round((vo_runs + 5.0 * career_avg_prior) / (vo_outs + 5.0), 2)

            opp_econ_prior = (
                round(float(np.mean(opp_recent_econ[opp])), 2)
                if opp_recent_econ[opp]
                else DEFAULT_BOWL_ECON
            )

            rows.append(
                {
                    "match_id": int(mid),
                    "season_year": season_y,
                    "match_date": m_date,
                    "split": assign_split(season_y),
                    "batsman": batter,
                    "opponent_team": opp,
                    "venue": venue,
                    "career_innings_prior": int(c_inns),
                    "career_avg_prior": career_avg_prior,
                    "career_sr_prior": career_sr_prior,
                    "recent_avg_last5": recent_avg_l5,
                    "recent_avg_last10": recent_avg_l10,
                    "recent_sr_last5": recent_sr_l5,
                    "vs_opp_innings_prior": int(vo_inns),
                    "vs_opp_avg_prior": vs_opp_avg_prior,
                    "venue_avg_inn1_prior": venue_avg_prior,
                    "opp_bowling_econ_last5": opp_econ_prior,
                    "innings_runs": int(r.runs),
                }
            )

        # 2. Update running trackers AFTER all batters in this match are recorded
        for r in grp.itertuples(index=False):
            batter = r.batsman
            opp = r.bowling_team
            batter_career[batter][0] += float(r.runs)
            batter_career[batter][1] += int(r.balls)
            batter_career[batter][2] += int(r.was_out)
            batter_career[batter][3] += 1

            batter_recent_runs[batter].append(float(r.runs))
            batter_recent_balls[batter].append(int(r.balls))

            batter_vs_opp[(batter, opp)][0] += float(r.runs)
            batter_vs_opp[(batter, opp)][1] += int(r.was_out)
            batter_vs_opp[(batter, opp)][2] += 1

        for opp_team in grp["bowling_team"].unique():
            if (int(mid), opp_team) in bowl_econ_lookup:
                opp_recent_econ[opp_team].append(float(bowl_econ_lookup[(int(mid), opp_team)]))

        if int(mid) in venue_inn1_lookup:
            venue_scores[venue].append(float(venue_inn1_lookup[int(mid)]))

    latest_player_state = {
        "batter_career": dict(batter_career),
        "batter_recent_runs": {k: list(v) for k, v in batter_recent_runs.items()},
        "batter_recent_balls": {k: list(v) for k, v in batter_recent_balls.items()},
        "batter_vs_opp": {f"{k[0]}|||{k[1]}": v for k, v in batter_vs_opp.items()},
        "opp_recent_econ": {k: list(v) for k, v in opp_recent_econ.items()},
        "venue_scores": dict(venue_scores),
    }

    return pd.DataFrame(rows), latest_player_state


def build_all_ml_datasets() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build all 3 ML datasets plus the combined latest_feature_state for deployment."""
    matches, deliveries = load_silver_tables()
    logger.info("Building Task A (Match Winner Pre/Post-Toss) features...")
    df_winner, state_winner = build_match_winner_dataset(matches, deliveries)

    logger.info("Building Task B (First Innings Score 4-Stage) features...")
    dfs_inn1, state_inn1 = build_first_innings_datasets(matches, deliveries)

    logger.info("Building Task C (Player vs Team Runs) features...")
    df_player, state_player = build_player_vs_team_dataset(matches, deliveries)

    datasets = {
        "match_winner": df_winner,
        "first_innings": dfs_inn1,
        "player_vs_team": df_player,
    }
    latest_state = {
        "match_winner": state_winner,
        "first_innings": state_inn1,
        "player_vs_team": state_player,
    }
    return datasets, latest_state


def run_leakage_and_split_audit(datasets: Dict[str, Any]) -> None:
    """Verify strict chronological boundaries, cold-start priors, all-out handling, and 0 nulls."""
    print("\n" + "=" * 72)
    print("PHASE 4A — CHRONOLOGICAL & DATA LEAKAGE AUDIT")
    print("=" * 72)

    def check_split_dates(df: pd.DataFrame, label: str) -> None:
        tr = df[df["split"] == "train"]
        va = df[df["split"] == "val"]
        te = df[df["split"] == "test"]
        assert len(tr) > 0 and len(va) > 0 and len(te) > 0, f"{label}: empty split!"
        assert tr["match_date"].max() < va["match_date"].min(), f"{label}: train/val date overlap!"
        assert va["match_date"].max() < te["match_date"].min(), f"{label}: val/test date overlap!"
        assert int(df.isna().sum().sum()) == 0, f"{label}: NaNs found in feature table!"
        print(
            f"  {label:<24} | Train {len(tr):>6,} | Val {len(va):>5,} | Test {len(te):>5,} | "
            f"Nulls: 0 | Chrono: PASS"
        )

    df_w = datasets["match_winner"]
    check_split_dates(df_w, "Task A: Match Winner")

    # Cold-start check on IPL match #1 (2008-04-18): must have neutral priors (zero future leakage)
    first_m = df_w.iloc[0]
    assert first_m["team1_win_pct_last5"] == DEFAULT_WIN_PCT, "Leakage in match #1 team1_win_pct_last5!"
    assert first_m["h2h_team1_win_pct"] == DEFAULT_WIN_PCT, "Leakage in match #1 h2h_team1_win_pct!"
    assert first_m["venue_bat_first_win_pct"] == DEFAULT_WIN_PCT, "Leakage in match #1 venue_bat_first_win_pct!"
    assert set(df_w["team1_bats_first"].unique()) == {0, 1}, "team1_bats_first must be binary 0/1!"

    for stg, df_s in datasets["first_innings"].items():
        check_split_dates(df_s, f"Task B: Inn1 Stage {stg:>2}")
        if stg == 0:
            all_outs = int((df_s["_audit_total_wickets_final"] == 10).sum())
            assert all_outs > 0, "Legitimate 10-wicket all-out innings were accidentally dropped!"
            print(f"    -> Verified legitimate 10-wicket all-out innings preserved in Stage 0: {all_outs}")
            assert df_s.iloc[0]["venue_avg_inn1_prior"] == DEFAULT_VENUE_SCORE, "Leakage in Inn1 match #1 venue avg!"
        else:
            assert int((df_s["wickets_lost"] >= 10).sum()) == 0, f"Stage {stg} contains already all-out innings!"

    df_p = datasets["player_vs_team"]
    check_split_dates(df_p, "Task C: Player vs Team")
    assert "inning" not in df_p.columns, "Task C should not depend on inning for pre-match Ask IPL!"
    first_p = df_p.iloc[0]
    assert first_p["career_innings_prior"] == 0 and first_p["vs_opp_innings_prior"] == 0, (
        "Leakage in first batter innings!"
    )

    print("ALL CHRONOLOGICAL & ANTI-LEAKAGE CHECKS PASSED!")
    print("=" * 72)


if __name__ == "__main__":
    all_datasets, _ = build_all_ml_datasets()
    run_leakage_and_split_audit(all_datasets)
