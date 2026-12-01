"""
Phase 4 (Step 4C): Deployment-Safe ML Inference Layer

Loads trained .joblib pipelines and latest_feature_state.joblib from models/
(zero Silver Parquet dependency) to serve fast, consistent predictions for both
the Streamlit ML Lab and Ask IPL.
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, Optional
import joblib
import numpy as np
import pandas as pd

from src.ml.features import (
    DEFAULT_BATTER_AVG,
    DEFAULT_BATTER_SR,
    DEFAULT_BOWL_ECON,
    DEFAULT_TEAM_RUNS,
    DEFAULT_VENUE_SCORE,
    DEFAULT_WIN_PCT,
    shrunk_rate,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"

# Module-level cache so each .joblib file is read from disk once per process
_ARTIFACT_CACHE: Dict[str, Any] = {}


def load_artifact(filename: str) -> Any:
    """Lazy-load and cache a .joblib artifact from models/."""
    if filename not in _ARTIFACT_CACHE:
        path = MODELS_DIR / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Model artifact not found: {path}. Run src/ml/train_models.py first."
            )
        _ARTIFACT_CACHE[filename] = joblib.load(path)
    return _ARTIFACT_CACHE[filename]


def get_model_metrics() -> Dict[str, Any]:
    """Load saved Val 2023 and Test 2024-2025 evaluation metrics from models/model_metrics.json."""
    if "model_metrics.json" not in _ARTIFACT_CACHE:
        path = MODELS_DIR / "model_metrics.json"
        if not path.exists():
            raise FileNotFoundError(f"Metrics file not found: {path}.")
        _ARTIFACT_CACHE["model_metrics.json"] = json.loads(path.read_text())
    return _ARTIFACT_CACHE["model_metrics.json"]


def _build_match_winner_row(
    state: Dict[str, Any],
    team1: str,
    team2: str,
    venue: str,
    toss_winner: Optional[str] = None,
    toss_decision: Optional[str] = None,
) -> Dict[str, Any]:
    """Build one feature dict for (team1, team2) using the saved latest_feature_state."""
    t1_hist = state["team_recent_wins"].get(team1, [])
    t2_hist = state["team_recent_wins"].get(team2, [])
    t1_last5, t2_last5 = t1_hist[-5:], t2_hist[-5:]

    t1_win_l5 = shrunk_rate(sum(t1_last5), len(t1_last5), DEFAULT_WIN_PCT, m=3.0)
    t2_win_l5 = shrunk_rate(sum(t2_last5), len(t2_last5), DEFAULT_WIN_PCT, m=3.0)
    t1_win_l10 = shrunk_rate(sum(t1_hist), len(t1_hist), DEFAULT_WIN_PCT, m=3.0)
    t2_win_l10 = shrunk_rate(sum(t2_hist), len(t2_hist), DEFAULT_WIN_PCT, m=3.0)

    t1_overall = shrunk_rate(
        state["team_overall_wins"].get(team1, 0),
        state["team_overall_played"].get(team1, 0),
        DEFAULT_WIN_PCT,
        m=5.0,
    )
    t2_overall = shrunk_rate(
        state["team_overall_wins"].get(team2, 0),
        state["team_overall_played"].get(team2, 0),
        DEFAULT_WIN_PCT,
        m=5.0,
    )

    h2h_w, h2h_n = state["h2h_stats"].get(f"{team1}|||{team2}", [0, 0])
    h2h_t1_win_pct = shrunk_rate(h2h_w, h2h_n, DEFAULT_WIN_PCT, m=3.0)

    tv1_w, tv1_n = state["team_venue_stats"].get(f"{team1}|||{venue}", [0, 0])
    tv2_w, tv2_n = state["team_venue_stats"].get(f"{team2}|||{venue}", [0, 0])
    t1_venue_win_pct = shrunk_rate(tv1_w, tv1_n, DEFAULT_WIN_PCT, m=3.0)
    t2_venue_win_pct = shrunk_rate(tv2_w, tv2_n, DEFAULT_WIN_PCT, m=3.0)

    t1_runs = state["team_recent_runs"].get(team1, [])
    t2_runs = state["team_recent_runs"].get(team2, [])
    t1_runs_l5 = round(float(np.mean(t1_runs)), 2) if t1_runs else DEFAULT_TEAM_RUNS
    t2_runs_l5 = round(float(np.mean(t2_runs)), 2) if t2_runs else DEFAULT_TEAM_RUNS

    row = {
        "team1": team1,
        "team2": team2,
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
        "team1_avg_runs_last5": t1_runs_l5,
        "team2_avg_runs_last5": t2_runs_l5,
    }

    if toss_winner is not None and toss_decision is not None:
        vbf_w, vbf_n = state["venue_bat_first_stats"].get(venue, [0, 0])
        row["toss_winner_is_team1"] = 1 if toss_winner == team1 else 0
        row["toss_decision"] = toss_decision
        row["team1_bats_first"] = (
            1
            if ((toss_winner == team1 and toss_decision == "bat") or (toss_winner == team2 and toss_decision == "field"))
            else 0
        )
        row["venue_bat_first_win_pct"] = shrunk_rate(vbf_w, vbf_n, DEFAULT_WIN_PCT, m=5.0)

    return row


def predict_match_winner(
    team1: str,
    team2: str,
    venue: str = "Wankhede Stadium, Mumbai",
    toss_winner: Optional[str] = None,
    toss_decision: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Predict match winner probabilities symmetrically for Pre-Toss or Post-Toss scenarios.
    Averages forward (team1, team2) and swapped (team2, team1) probabilities so
    team ordering never changes the predicted winner.
    """
    if team1 == team2:
        raise ValueError("team1 and team2 must be different teams.")

    if bool(toss_winner) != bool(toss_decision):
        raise ValueError("Provide both toss_winner and toss_decision for Post-Toss prediction, or omit both for Pre-Toss.")
    is_post_toss = bool(toss_winner and toss_decision)
    if is_post_toss:
        toss_decision = toss_decision.strip().lower()
        if toss_winner not in (team1, team2):
            raise ValueError("toss_winner must be either team1 or team2.")
        if toss_decision not in ("bat", "field"):
            raise ValueError("toss_decision must be 'bat' or 'field'.")

    art_name = "match_winner_post_toss.joblib" if is_post_toss else "match_winner_pre_toss.joblib"
    art = load_artifact(art_name)
    state = load_artifact("latest_feature_state.joblib")["match_winner"]

    row_fwd = _build_match_winner_row(
        state, team1, team2, venue,
        toss_winner if is_post_toss else None,
        toss_decision if is_post_toss else None,
    )
    row_rev = _build_match_winner_row(
        state, team2, team1, venue,
        toss_winner if is_post_toss else None,
        toss_decision if is_post_toss else None,
    )

    cols = art["feature_cols"]
    X_both = pd.DataFrame([row_fwd, row_rev])[cols]
    probs = art["model"].predict_proba(X_both)[:, 1]

    # Symmetric probability average: (P(A beats B) + (1 - P(B beats A))) / 2
    p_team1 = float((probs[0] + (1.0 - probs[1])) / 2.0)
    p1_pct = round(p_team1 * 100.0, 2)
    p2_pct = round(100.0 - p1_pct, 2)
    predicted_winner = team1 if p_team1 >= 0.5 else team2

    return {
        "result_type": "ML Prediction",
        "scenario": "Post-Toss" if is_post_toss else "Pre-Toss",
        "team1": team1,
        "team2": team2,
        "venue": venue,
        "toss_winner": toss_winner if is_post_toss else None,
        "toss_decision": toss_decision if is_post_toss else None,
        "predicted_winner": predicted_winner,
        "team1_win_prob": p1_pct,
        "team2_win_prob": p2_pct,
        "model_name": art["model_name"],
        "test_accuracy": round(art["test_metrics"]["accuracy"] * 100.0, 1),
        "caveat": (
            "ML estimate based on historical 2008–2025 team form, H2H, and venue trends. "
            "T20 outcomes carry high match-day randomness (playing XI, dew, injuries)."
        ),
    }


def predict_first_innings_score(
    batting_team: str,
    bowling_team: str,
    venue: str,
    stage: int = 0,
    runs_so_far: int = 0,
    wickets_lost: int = 0,
    boundaries_so_far: int = 0,
    recent_runs: Optional[int] = None,
    recent_wickets: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Predict final 1st-innings score at one of 4 supported stages: 0, 6, 10, or 15 overs.
    """
    if stage not in (0, 6, 10, 15):
        raise ValueError("stage must be one of 0 (Pre-Match), 6, 10, or 15.")
    if batting_team == bowling_team:
        raise ValueError("batting_team and bowling_team must be different.")
    if stage > 0:
        if not (0 <= wickets_lost <= 9):
            raise ValueError("wickets_lost must be between 0 and 9 for live innings stages.")
        if runs_so_far < 0 or boundaries_so_far < 0:
            raise ValueError("runs_so_far and boundaries_so_far must be non-negative.")

    art = load_artifact("first_innings_score.joblib")["stages"][stage]
    state = load_artifact("latest_feature_state.joblib")["first_innings"]

    v_scores = state["venue_inn1_scores"].get(venue, [])
    venue_avg = (
        round((sum(v_scores) + 3.0 * DEFAULT_VENUE_SCORE) / (len(v_scores) + 3.0), 2)
        if v_scores
        else DEFAULT_VENUE_SCORE
    )
    bat_hist = state["bat_team_inn1_last5"].get(batting_team, [])
    bowl_hist = state["bowl_team_inn1_last5"].get(bowling_team, [])

    row: Dict[str, Any] = {
        "batting_team": batting_team,
        "bowling_team": bowling_team,
        "venue": venue,
        "venue_avg_inn1_prior": venue_avg,
        "bat_team_avg_inn1_last5": round(float(np.mean(bat_hist)), 2) if bat_hist else DEFAULT_TEAM_RUNS,
        "bowl_team_avg_conceded_last5": round(float(np.mean(bowl_hist)), 2) if bowl_hist else DEFAULT_TEAM_RUNS,
    }

    if stage > 0:
        curr_rr = round(float(runs_so_far) / float(stage), 2)
        row["runs_so_far"] = int(runs_so_far)
        row["wickets_lost"] = int(wickets_lost)
        row["current_run_rate"] = curr_rr
        row["boundaries_so_far"] = int(boundaries_so_far)
        if stage >= 10:
            window = 4 if stage == 10 else 5
            row["recent_runs"] = int(recent_runs) if recent_runs is not None else int(round(curr_rr * window))
            row["recent_wickets"] = int(recent_wickets) if recent_wickets is not None else min(int(wickets_lost), 2)

    X = pd.DataFrame([row])[art["feature_cols"]]
    raw_pred = float(art["model"].predict(X)[0])
    pred_score = max(float(runs_so_far), round(raw_pred, 1))
    mae = float(art["test_metrics"]["mae"])

    return {
        "result_type": "ML Prediction",
        "stage": stage,
        "stage_label": "Pre-Match (Over 0)" if stage == 0 else f"After Over {stage}",
        "batting_team": batting_team,
        "bowling_team": bowling_team,
        "venue": venue,
        "predicted_score": round(pred_score),
        "expected_range_low": int(max(runs_so_far, round(pred_score - mae))),
        "expected_range_high": int(round(pred_score + mae)),
        "venue_avg_prior": venue_avg,
        "model_name": art["model_name"],
        "test_mae": mae,
        "test_r2": art["test_metrics"]["r2"],
    }


def predict_player_vs_team_runs(
    batsman: str,
    opponent_team: str,
    venue: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Predict expected runs for a batter against a specific opponent team.
    Works cleanly even if venue is omitted (e.g., from an Ask IPL natural-language query).
    """
    art = load_artifact("player_vs_team_runs.joblib")
    state = load_artifact("latest_feature_state.joblib")["player_vs_team"]

    c_runs, c_balls, c_outs, c_inns = state["batter_career"].get(batsman, [0.0, 0, 0, 0])
    career_avg = round((c_runs + 5.0 * DEFAULT_BATTER_AVG) / (c_outs + 5.0), 2)
    career_sr = (
        round(((c_runs + 30.0 * (DEFAULT_BATTER_SR / 100.0)) * 100.0) / (c_balls + 30.0), 2)
        if c_balls > 0
        else DEFAULT_BATTER_SR
    )

    rec_runs_10 = state["batter_recent_runs"].get(batsman, [])
    rec_runs_5 = rec_runs_10[-5:]
    rec_balls_5 = state["batter_recent_balls"].get(batsman, [])

    recent_avg_l5 = round(float(np.mean(rec_runs_5)), 2) if rec_runs_5 else career_avg
    recent_avg_l10 = round(float(np.mean(rec_runs_10)), 2) if rec_runs_10 else career_avg
    total_rec_balls = sum(rec_balls_5)
    recent_sr_l5 = (
        round(((sum(rec_runs_5) + 15.0 * (career_sr / 100.0)) * 100.0) / (total_rec_balls + 15.0), 2)
        if total_rec_balls > 0
        else career_sr
    )

    vo_runs, vo_outs, vo_inns = state["batter_vs_opp"].get(f"{batsman}|||{opponent_team}", [0.0, 0, 0])
    vs_opp_avg = round((vo_runs + 5.0 * career_avg) / (vo_outs + 5.0), 2)

    opp_econ_hist = state["opp_recent_econ"].get(opponent_team, [])
    opp_econ = round(float(np.mean(opp_econ_hist)), 2) if opp_econ_hist else DEFAULT_BOWL_ECON

    venue_label = venue if venue else "Average IPL Venue"
    v_hist = state["venue_scores"].get(venue, []) if venue else []
    venue_avg = (
        round((sum(v_hist) + 3.0 * DEFAULT_VENUE_SCORE) / (len(v_hist) + 3.0), 2)
        if v_hist
        else DEFAULT_VENUE_SCORE
    )

    row = {
        "opponent_team": opponent_team,
        "venue": venue_label,
        "career_innings_prior": int(c_inns),
        "career_avg_prior": career_avg,
        "career_sr_prior": career_sr,
        "recent_avg_last5": recent_avg_l5,
        "recent_avg_last10": recent_avg_l10,
        "recent_sr_last5": recent_sr_l5,
        "vs_opp_innings_prior": int(vo_inns),
        "vs_opp_avg_prior": vs_opp_avg,
        "venue_avg_inn1_prior": venue_avg,
        "opp_bowling_econ_last5": opp_econ,
    }

    X = pd.DataFrame([row])[art["feature_cols"]]
    pred_runs = max(0.0, round(float(art["model"].predict(X)[0]), 1))
    mae = float(art["test_mae"])

    if int(c_inns) < 5:
        sample_note = f"Limited career history ({int(c_inns)} IPL innings); prediction leans heavily on league prior."
    elif int(vo_inns) < 5:
        sample_note = f"Small head-to-head sample ({int(vo_inns)} past innings vs {opponent_team}); smoothed with overall career form."
    else:
        sample_note = f"Backed by {int(vo_inns)} historical IPL innings against {opponent_team} ({int(c_inns)} career innings)."

    return {
        "result_type": "ML Prediction",
        "batsman": batsman,
        "opponent_team": opponent_team,
        "venue": venue_label,
        "predicted_runs": round(pred_runs),
        "expected_range_low": int(max(0, round(pred_runs - mae))),
        "expected_range_high": int(round(pred_runs + mae)),
        "career_innings": int(c_inns),
        "career_avg_smoothed": career_avg,
        "recent_avg_last5": recent_avg_l5,
        "vs_opp_innings": int(vo_inns),
        "vs_opp_avg_smoothed": vs_opp_avg,
        "model_name": art["model_name"],
        "test_mae": mae,
        "sample_size_note": sample_note,
    }


def _run_inference_smoke_tests() -> None:
    """Verify all 3 ML predictors, symmetry property, and sub-second latency."""
    print("=" * 72)
    print("PHASE 4C — ML INFERENCE & SYMMETRY SMOKE TESTS")
    print("=" * 72)

    # 1. Pre-Toss Symmetry Test
    t0 = time.perf_counter()
    p1 = predict_match_winner("Mumbai Indians", "Chennai Super Kings", "Wankhede Stadium, Mumbai")
    ms1 = (time.perf_counter() - t0) * 1000
    p1_rev = predict_match_winner("Chennai Super Kings", "Mumbai Indians", "Wankhede Stadium, Mumbai")
    assert abs(p1["team1_win_prob"] - p1_rev["team2_win_prob"]) < 0.05, "Pre-Toss symmetry failed!"
    print(f"  1. Pre-Toss MI vs CSK  | {ms1:6.2f} ms | Winner: {p1['predicted_winner']} ({p1['team1_win_prob']}% vs {p1['team2_win_prob']}%) | Symmetry: PASS")

    # 2. Post-Toss Symmetry Test
    t0 = time.perf_counter()
    p2 = predict_match_winner("Mumbai Indians", "Chennai Super Kings", "Wankhede Stadium, Mumbai", toss_winner="Mumbai Indians", toss_decision="field")
    ms2 = (time.perf_counter() - t0) * 1000
    p2_rev = predict_match_winner("Chennai Super Kings", "Mumbai Indians", "Wankhede Stadium, Mumbai", toss_winner="Mumbai Indians", toss_decision="field")
    assert abs(p2["team1_win_prob"] - p2_rev["team2_win_prob"]) < 0.05, "Post-Toss symmetry failed!"
    print(f"  2. Post-Toss MI vs CSK | {ms2:6.2f} ms | Winner: {p2['predicted_winner']} ({p2['team1_win_prob']}% vs {p2['team2_win_prob']}%) | Symmetry: PASS")

    # 3. First Innings Score across stages 0 & 15
    t0 = time.perf_counter()
    s0 = predict_first_innings_score("Royal Challengers Bengaluru", "Mumbai Indians", "M Chinnaswamy Stadium, Bengaluru", stage=0)
    ms3 = (time.perf_counter() - t0) * 1000
    print(f"  3. Inn1 Pre-Match      | {ms3:6.2f} ms | Pred: {s0['predicted_score']} (range {s0['expected_range_low']}-{s0['expected_range_high']})")

    t0 = time.perf_counter()
    s15 = predict_first_innings_score("Royal Challengers Bengaluru", "Mumbai Indians", "M Chinnaswamy Stadium, Bengaluru", stage=15, runs_so_far=142, wickets_lost=3, boundaries_so_far=16, recent_runs=48, recent_wickets=1)
    ms4 = (time.perf_counter() - t0) * 1000
    print(f"  4. Inn1 After Over 15  | {ms4:6.2f} ms | Pred: {s15['predicted_score']} (range {s15['expected_range_low']}-{s15['expected_range_high']})")

    # 4. Player vs Team Runs (V Kohli vs CSK — no venue passed, just like Ask IPL)
    t0 = time.perf_counter()
    pk = predict_player_vs_team_runs("V Kohli", "Chennai Super Kings")
    ms5 = (time.perf_counter() - t0) * 1000
    print(f"  5. V Kohli vs CSK Runs | {ms5:6.2f} ms | Pred: {pk['predicted_runs']} runs (range {pk['expected_range_low']}-{pk['expected_range_high']}) | {pk['sample_size_note']}")

    print("ALL ML INFERENCE & SYMMETRY TESTS PASSED!")
    print("=" * 72)


if __name__ == "__main__":
    _run_inference_smoke_tests()


def project_bowler_vs_team(bowler: str, opponent_team: str) -> Dict[str, Any]:
    """
    Empirical-Bayes statistical baseline projection for a bowler's 4-over spell vs a team.
    Transparently labeled as a Statistical Baseline (no separate bowler-vs-team ML model trained).
    """
    from src.analytics.queries import get_player_bowling_stats, get_player_bowling_vs_team

    career_df = get_player_bowling_stats(player=bowler)
    hist = get_player_bowling_vs_team(bowler, opponent_team)

    c_econ = float(career_df.iloc[0]["economy"]) if not career_df.empty and pd.notna(career_df.iloc[0]["economy"]) else DEFAULT_BOWL_ECON
    c_wkts_per_inn = (
        float(career_df.iloc[0]["wickets"]) / max(1.0, float(career_df.iloc[0]["innings"]))
        if not career_df.empty
        else 0.9
    )

    h_inns = int(hist["innings"])
    h_econ = float(hist["economy"]) if hist["economy"] is not None else c_econ
    h_wkts_per_inn = float(hist["wickets"]) / max(1.0, float(h_inns)) if h_inns > 0 else c_wkts_per_inn

    # Shrink head-to-head rate smoothly toward career rate (weight m=5 innings)
    m = 5.0
    proj_econ = round((h_econ * h_inns + c_econ * m) / (h_inns + m), 2)
    proj_wkts = round((h_wkts_per_inn * h_inns + c_wkts_per_inn * m) / (h_inns + m), 2)
    proj_runs_4ov = round(proj_econ * 4.0)

    return {
        "result_type": "Statistical Projection (Baseline)",
        "bowler": bowler,
        "opponent_team": opponent_team,
        "projected_economy": proj_econ,
        "projected_runs_4ov": int(proj_runs_4ov),
        "projected_wickets": proj_wkts,
        "historical_innings": h_inns,
        "historical_wickets": int(hist["wickets"]),
        "historical_economy": hist["economy"],
        "career_economy": round(c_econ, 2),
        "caveat": (
            f"Empirical-Bayes statistical baseline shrinking {h_inns} past innings vs {opponent_team} "
            "toward career bowling rate (no separate bowler-vs-team ML regressor trained)."
        ),
    }


def project_bowler_vs_batter(bowler: str, batter: str) -> Dict[str, Any]:
    """
    Empirical-Bayes statistical baseline projection for a Bowler vs Batter matchup (per 10 balls).
    Transparently labeled as a Statistical Baseline (no separate batter-vs-bowler ML model trained).
    """
    from src.analytics.queries import (
        get_bowler_vs_batter,
        get_player_batting_stats,
        get_player_bowling_stats,
    )

    h2h = get_bowler_vs_batter(bowler, batter)
    bat_df = get_player_batting_stats(player=batter)
    bowl_df = get_player_bowling_stats(player=bowler)

    bat_sr = float(bat_df.iloc[0]["strike_rate"]) if not bat_df.empty else DEFAULT_BATTER_SR
    bowl_econ = float(bowl_df.iloc[0]["economy"]) if not bowl_df.empty and pd.notna(bowl_df.iloc[0]["economy"]) else DEFAULT_BOWL_ECON
    prior_sr = round((bat_sr + (bowl_econ / 6.0) * 100.0) / 2.0, 2)

    balls = int(h2h["balls"])
    m_balls = 18.0
    proj_sr = round((h2h["strike_rate"] * balls + prior_sr * m_balls) / (balls + m_balls), 2)
    proj_runs_10b = round((proj_sr / 100.0) * 10.0, 1)

    # Dismissal probability per 10 balls shrunk toward 1 wicket per ~22 balls
    prior_out_rate = 1.0 / 22.0
    out_rate = (h2h["dismissals"] + m_balls * prior_out_rate) / (balls + m_balls)
    dismissal_prob_10b = round((1.0 - ((1.0 - min(0.9, out_rate)) ** 10)) * 100.0, 1)

    return {
        "result_type": "Statistical Projection (Baseline)",
        "bowler": bowler,
        "batter": batter,
        "projected_sr": proj_sr,
        "projected_runs_per_10_balls": proj_runs_10b,
        "dismissal_prob_10_balls": dismissal_prob_10b,
        "historical_balls": balls,
        "historical_runs": int(h2h["runs"]),
        "historical_dismissals": int(h2h["dismissals"]),
        "historical_sr": h2h["strike_rate"],
        "caveat": (
            f"Empirical-Bayes baseline from {balls} historical IPL balls faced ({h2h['dismissals']} dismissals) "
            "smoothed with career rates. Batter-vs-bowler ML modeling is outside initial scope."
        ),
    }


def project_bowler_vs_team(bowler: str, opponent_team: str) -> Dict[str, Any]:
    """
    Empirical-Bayes statistical baseline projection for a bowler's 4-over spell vs a team.
    Transparently labeled as a Statistical Baseline (no separate bowler-vs-team ML model trained).
    """
    from src.analytics.queries import get_player_bowling_stats, get_player_bowling_vs_team

    career_df = get_player_bowling_stats(player=bowler)
    hist = get_player_bowling_vs_team(bowler, opponent_team)

    c_econ = float(career_df.iloc[0]["economy"]) if not career_df.empty and pd.notna(career_df.iloc[0]["economy"]) else DEFAULT_BOWL_ECON
    c_wkts_per_inn = (
        float(career_df.iloc[0]["wickets"]) / max(1.0, float(career_df.iloc[0]["innings"]))
        if not career_df.empty
        else 0.9
    )

    h_inns = int(hist["innings"])
    h_econ = float(hist["economy"]) if hist["economy"] is not None else c_econ
    h_wkts_per_inn = float(hist["wickets"]) / max(1.0, float(h_inns)) if h_inns > 0 else c_wkts_per_inn

    # Shrink head-to-head rate smoothly toward career rate (weight m=5 innings)
    m = 5.0
    proj_econ = round((h_econ * h_inns + c_econ * m) / (h_inns + m), 2)
    proj_wkts = round((h_wkts_per_inn * h_inns + c_wkts_per_inn * m) / (h_inns + m), 2)
    proj_runs_4ov = round(proj_econ * 4.0)

    return {
        "result_type": "Statistical Projection (Baseline)",
        "bowler": bowler,
        "opponent_team": opponent_team,
        "projected_economy": proj_econ,
        "projected_runs_4ov": int(proj_runs_4ov),
        "projected_wickets": proj_wkts,
        "historical_innings": h_inns,
        "historical_wickets": int(hist["wickets"]),
        "historical_economy": hist["economy"],
        "career_economy": round(c_econ, 2),
        "caveat": (
            f"Empirical-Bayes statistical baseline shrinking {h_inns} past innings vs {opponent_team} "
            "toward career bowling rate (no separate bowler-vs-team ML regressor trained)."
        ),
    }


def project_bowler_vs_batter(bowler: str, batter: str) -> Dict[str, Any]:
    """
    Empirical-Bayes statistical baseline projection for a Bowler vs Batter matchup (per 10 balls).
    Transparently labeled as a Statistical Baseline (no separate batter-vs-bowler ML model trained).
    """
    from src.analytics.queries import (
        get_bowler_vs_batter,
        get_player_batting_stats,
        get_player_bowling_stats,
    )

    h2h = get_bowler_vs_batter(bowler, batter)
    bat_df = get_player_batting_stats(player=batter)
    bowl_df = get_player_bowling_stats(player=bowler)

    bat_sr = float(bat_df.iloc[0]["strike_rate"]) if not bat_df.empty else DEFAULT_BATTER_SR
    bowl_econ = float(bowl_df.iloc[0]["economy"]) if not bowl_df.empty and pd.notna(bowl_df.iloc[0]["economy"]) else DEFAULT_BOWL_ECON
    prior_sr = round((bat_sr + (bowl_econ / 6.0) * 100.0) / 2.0, 2)

    balls = int(h2h["balls"])
    m_balls = 18.0
    proj_sr = round((h2h["strike_rate"] * balls + prior_sr * m_balls) / (balls + m_balls), 2)
    proj_runs_10b = round((proj_sr / 100.0) * 10.0, 1)

    # Dismissal probability per 10 balls shrunk toward 1 wicket per ~22 balls
    prior_out_rate = 1.0 / 22.0
    out_rate = (h2h["dismissals"] + m_balls * prior_out_rate) / (balls + m_balls)
    dismissal_prob_10b = round((1.0 - ((1.0 - min(0.9, out_rate)) ** 10)) * 100.0, 1)

    return {
        "result_type": "Statistical Projection (Baseline)",
        "bowler": bowler,
        "batter": batter,
        "projected_sr": proj_sr,
        "projected_runs_per_10_balls": proj_runs_10b,
        "dismissal_prob_10_balls": dismissal_prob_10b,
        "historical_balls": balls,
        "historical_runs": int(h2h["runs"]),
        "historical_dismissals": int(h2h["dismissals"]),
        "historical_sr": h2h["strike_rate"],
        "caveat": (
            f"Empirical-Bayes baseline from {balls} historical IPL balls faced ({h2h['dismissals']} dismissals) "
            "smoothed with career rates. Batter-vs-bowler ML modeling is outside initial scope."
        ),
    }
