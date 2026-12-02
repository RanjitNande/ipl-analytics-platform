"""
Page 5: ML Intelligence Lab
Offline Scikit-learn models (Match Winner, 4-Stage 1st Innings, Batter vs Team)
plus Statistical Baselines (Bowler vs Team, Bowler vs Batter) with searchable pickers.
"""

import sys
from pathlib import Path
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ui_components import (
    AMBER,
    build_track_bar_chart,
    cached_all_teams,
    cached_all_venues,
    cached_all_bowlers_by_wickets,
    cached_batters_against_bowler,
    cached_batters_vs_team,
    cached_bowlers_vs_team,
    inject_bento_css,
    render_sidebar_rail,
    preload_ml_artifacts,
    render_attribution_footer,
    render_kpi_row,
    render_matchup_strip,
    render_result_badge,
    searchable_player_picker,
)
from src.analytics import queries as q
from src.ml.predict import (
    predict_first_innings_score,
    predict_match_winner,
    predict_player_vs_team_runs,
    project_bowler_vs_batter,
    project_bowler_vs_team,
)

st.set_page_config(page_title="ML Intelligence Lab | IPL Intelligence", page_icon="🤖", layout="wide")
inject_bento_css()
render_sidebar_rail("ml")
metrics_data = preload_ml_artifacts()

st.title("🤖 ML Intelligence Lab")

teams = cached_all_teams()
venues = cached_all_venues()

tab_win, tab_score, tab_bat, tab_bowl, tab_eval = st.tabs(
    ["Match Winner", "1st Innings Score", "Batter vs Team", "Bowler Matchups", "Model Evaluation"]
)

# --- Tab 1: Match Winner ---
with tab_win:
    render_result_badge("ML Prediction")
    scenario = st.radio("Scenario", ["Pre-Toss", "Post-Toss"], horizontal=True, help="Pre-Toss uses pre-match form, H2H, and venue history; Post-Toss adds toss winner and bat/field decision.")
    wc1, wc2, wc3 = st.columns(3)
    t1 = wc1.selectbox("Team 1", teams, index=teams.index("Mumbai Indians"), key="ml_w_t1")
    t2 = wc2.selectbox("Team 2", [t for t in teams if t != t1], index=0, key="ml_w_t2")
    venue_w = wc3.selectbox("Venue", venues, index=venues.index("Wankhede Stadium, Mumbai"), key="ml_w_venue")

    toss_w, toss_d = None, None
    if scenario == "Post-Toss":
        tc1, tc2 = st.columns(2)
        toss_w = tc1.selectbox("Toss Winner", [t1, t2], key="ml_toss_w")
        toss_d = tc2.selectbox("Toss Decision", ["field", "bat"], key="ml_toss_d")

    render_matchup_strip(t1, t2, "VS", sub_right=venue_w.split(",")[0])
    if st.button("Predict Winner", type="primary", key="btn_win"):
        res = predict_match_winner(t1, t2, venue=venue_w, toss_winner=toss_w, toss_decision=toss_d)
        render_kpi_row(
            [
                ("Predicted Winner", q.get_team_short_code(res["predicted_winner"]), res["predicted_winner"]),
                (f"{q.get_team_short_code(t1)} Win %", f"{res['team1_win_prob']}%", res["scenario"]),
                (f"{q.get_team_short_code(t2)} Win %", f"{res['team2_win_prob']}%", f"Test Acc: {res['test_accuracy']}%"),
            ]
        )
        st.plotly_chart(
            build_track_bar_chart(
                [q.get_team_short_code(t1), q.get_team_short_code(t2)],
                [res["team1_win_prob"], res["team2_win_prob"]],
                "Win Probability (%)",
                "v",
                AMBER,
                270,
            ),
            use_container_width=True,
        )
        st.caption(res["caveat"])

# --- Tab 2: 1st Innings Score ---
with tab_score:
    render_result_badge("ML Prediction")
    sc1, sc2, sc3, sc4 = st.columns(4)
    bat_t = sc1.selectbox("Batting Team", teams, index=teams.index("Royal Challengers Bengaluru"), key="ml_s_bat")
    bowl_t = sc2.selectbox("Bowling Team", [t for t in teams if t != bat_t], index=0, key="ml_s_bowl")
    venue_s = sc3.selectbox("Venue", venues, index=venues.index("M Chinnaswamy Stadium, Bengaluru"), key="ml_s_v")
    stage = sc4.selectbox("Stage", [0, 6, 10, 15], format_func=lambda s: "Pre-Match" if s == 0 else f"After Over {s}", key="ml_s_stg", help="Training excludes D/L (rain-shortened Duckworth-Lewis) and abandoned matches; live stages use current over stats.")
    if stage == 0:
        st.warning("⚠️ Pre-match prediction underperforms the simple venue-average baseline on 2024–25 test data (Test R² -0.48 vs baseline -0.40). Shown for transparency — treat as unreliable until Over 6+ live stats are entered.")

    runs_now, wkts_now, bounds_now, rec_runs, rec_wkts = 0, 0, 0, None, None
    if stage > 0:
        lc1, lc2, lc3, lc4, lc5 = st.columns(5)
        runs_now = lc1.number_input("Runs", 0, 300, stage * 9)
        wkts_now = lc2.number_input("Wickets", 0, 9, min(3, stage // 5))
        bounds_now = lc3.number_input("Boundaries", 0, 60, stage)
        if stage >= 10:
            win_len = 4 if stage == 10 else 5
            rec_runs = lc4.number_input(f"Last {win_len} Ov Runs", 0, 120, win_len * 9)
            rec_wkts = lc5.number_input(f"Last {win_len} Ov Wkts", 0, int(wkts_now), min(1, int(wkts_now)))

    render_matchup_strip(bat_t, bowl_t, "1ST INN", sub_right=venue_s.split(",")[0])
    if st.button("Predict Score", type="primary", key="btn_score"):
        res = predict_first_innings_score(
            bat_t, bowl_t, venue_s, stage=stage,
            runs_so_far=int(runs_now), wickets_lost=int(wkts_now),
            boundaries_so_far=int(bounds_now), recent_runs=rec_runs, recent_wickets=rec_wkts,
        )
        render_kpi_row(
            [
                ("Projected Score", str(res["predicted_score"]), res["stage_label"]),
                ("Range (±MAE)", f"{res['expected_range_low']}–{res['expected_range_high']}", f"MAE ±{res['test_mae']}"),
                ("Venue Avg", str(res["venue_avg_prior"]), f"{res['model_name']} • R² {res['test_r2']}"),
            ]
        )

# --- Tab 3: Batter vs Team (Searchable + Context-Filtered) ---
with tab_bat:
    render_result_badge("ML Prediction")
    pc1, pc2, pc3 = st.columns(3)
    with pc1:
        opp_t = st.selectbox("Opponent Team", teams, index=teams.index("Chennai Super Kings"), key="ml_p_opp")
    ctx_bats = cached_batters_vs_team(opp_t)
    with pc2:
        batter = searchable_player_picker("Batter", ctx_bats, key="ml_p_bat", default_player="V Kohli")
    with pc3:
        venue_p = st.selectbox("Venue", ["Average IPL Venue"] + venues, key="ml_p_v")

    if batter:
        render_matchup_strip(batter, opp_t, "VS")
    if batter and st.button("Predict Batter Runs", type="primary", key="btn_bat"):
        v_arg = None if venue_p == "Average IPL Venue" else venue_p
        res = predict_player_vs_team_runs(batter, opp_t, venue=v_arg)
        render_kpi_row(
            [
                ("Projected Runs", str(res["predicted_runs"]), f"{batter} vs {q.get_team_short_code(opp_t)}"),
                ("Expected Range", f"{res['expected_range_low']}–{res['expected_range_high']}", f"MAE ±{res['test_mae']}"),
                ("Recent L5 Avg", str(res["recent_avg_last5"]), f"Career: {res['career_avg_smoothed']}"),
                ("Vs Opp Innings", str(res["vs_opp_innings"]), f"Vs Opp Avg: {res['vs_opp_avg_smoothed']}"),
            ]
        )
        st.caption(res["sample_size_note"])

# --- Tab 4: Bowler vs Team & Bowler vs Batter (Searchable Statistical Baselines) ---
with tab_bowl:
    render_result_badge("Statistical Projection (Baseline)")
    sub_bvt, sub_bvb = st.columns(2)

    with sub_bvt:
        st.subheader("Bowler vs Team (4-Over Spell)")
        st.caption("Same underlying match history as the Players page, smoothed with Bayesian shrinkage for small sample sizes — use this for low-sample players, use the Players page for raw career stats.")
        opp_b = st.selectbox("Opponent Team", teams, index=teams.index("Chennai Super Kings"), key="ml_bvt_opp")
        ctx_bowlers = cached_bowlers_vs_team(opp_b)
        sel_bw = searchable_player_picker("Bowler", ctx_bowlers, key="ml_bvt_bw", default_player="JJ Bumrah")

        if sel_bw:
            render_matchup_strip(sel_bw, opp_b, "VS")
        if sel_bw and st.button("Project Spell", type="primary", key="btn_bvt"):
            pr = project_bowler_vs_team(sel_bw, opp_b)
            render_kpi_row(
                [
                    ("Proj Economy", str(pr["projected_economy"]), f"~{pr['projected_runs_4ov']} runs / 4 ov"),
                    ("Proj Wickets", str(pr["projected_wickets"]), f"Past: {pr['historical_wickets']} wkts / {pr['historical_innings']} inn"),
                ]
            )
            st.caption(pr["caveat"])

    with sub_bvb:
        st.subheader("Bowler vs Batter (10-Ball Battle)")
        st.caption("Same underlying match history as the Players page, smoothed with Bayesian shrinkage for small sample sizes — use this for low-sample players, use the Players page for raw career stats.")
        all_bw = cached_all_bowlers_by_wickets()
        bw_m = searchable_player_picker("Bowler", all_bw, key="ml_bvb_bw", default_player="JJ Bumrah")
        if bw_m:
            faced = cached_batters_against_bowler(bw_m)
            bt_m = searchable_player_picker("Batter (Faced Bowler)", faced, key="ml_bvb_bt", default_player="V Kohli")
            if bt_m:
                render_matchup_strip(bw_m, bt_m, "VS")
            if bt_m and st.button("Project Matchup", type="primary", key="btn_bvb"):
                pm = project_bowler_vs_batter(bw_m, bt_m)
                render_kpi_row(
                    [
                        ("Proj Runs / 10b", str(pm["projected_runs_per_10_balls"]), f"Proj SR: {pm['projected_sr']}"),
                        ("Dismissal Risk (10b)", f"{pm['dismissal_prob_10_balls']}%", f"Past: {pm['historical_dismissals']} outs / {pm['historical_balls']}b"),
                    ]
                )
                st.caption(pm["caveat"])

# --- Tab 5: Honest Chronological Evaluation ---
with tab_eval:
    mw_rows = []
    for key, lbl in [("match_winner_pre_toss", "Pre-Toss"), ("match_winner_post_toss", "Post-Toss")]:
        sel = metrics_data[key]["selected_model"]
        models_dict = metrics_data[key]["models"]
        base_acc = models_dict["Baseline_Prior"]["test"]["accuracy"]
        for m_name, vals in models_dict.items():
            if m_name.startswith("Baseline_"):
                beats = "— (Baseline)"
            else:
                beats = "✅" if vals["test"]["accuracy"] > base_acc else "❌"
            mw_rows.append({
                "Scenario": lbl,
                "Model": f"{m_name} ★" if m_name == sel else m_name,
                "Val AUC": vals["val"]["roc_auc"],
                "Test Acc": vals["test"]["accuracy"],
                "Test AUC": vals["test"]["roc_auc"],
                "Test LogLoss": vals["test"]["log_loss"],
                "Beats Baseline?": beats,
            })
    st.markdown("**Match Winner (Train 08–22 | Val 23 | Test 24–25 — higher Test Acc is better)**")
    st.dataframe(pd.DataFrame(mw_rows), use_container_width=True, hide_index=True)

    s_rows = []
    for stg in ["stage_0", "stage_6", "stage_10", "stage_15"]:
        sel = metrics_data["first_innings_score"][stg]["selected_model"]
        models_dict = metrics_data["first_innings_score"][stg]["models"]
        base_key = next(k for k in models_dict if k.startswith("Baseline_"))
        base_mae = models_dict[base_key]["test"]["mae"]
        for m_name, vals in models_dict.items():
            if m_name.startswith("Baseline_"):
                beats = "— (Baseline)"
            else:
                beats = "✅" if vals["test"]["mae"] < base_mae else "❌"
            s_rows.append({
                "Stage": stg,
                "Model": f"{m_name} ★" if m_name == sel else m_name,
                "Val MAE": vals["val"]["mae"],
                "Test MAE": vals["test"]["mae"],
                "Test RMSE": vals["test"]["rmse"],
                "Test R²": vals["test"]["r2"],
                "Beats Baseline?": beats,
            })
    st.markdown("**First Innings Score (Stage-Wise — lower Test MAE is better)**")
    st.dataframe(pd.DataFrame(s_rows), use_container_width=True, hide_index=True)

    p_rows = []
    sel_p = metrics_data["player_vs_team_runs"]["selected_model"]
    p_models = metrics_data["player_vs_team_runs"]["models"]
    p_base_mae = p_models["Baseline_PriorCareerAvg"]["test"]["mae"]
    for m_name, vals in p_models.items():
        if m_name.startswith("Baseline_"):
            beats = "— (Baseline)"
        else:
            beats = "✅" if vals["test"]["mae"] < p_base_mae else "❌"
        p_rows.append({
            "Model": f"{m_name} ★" if m_name == sel_p else m_name,
            "Val MAE": vals["val"]["mae"],
            "Test MAE": vals["test"]["mae"],
            "Test RMSE": vals["test"]["rmse"],
            "Test R²": vals["test"]["r2"],
            "Beats Baseline?": beats,
        })
    st.markdown("**Batter vs Opponent Team Runs (lower Test MAE is better)**")
    st.dataframe(pd.DataFrame(p_rows), use_container_width=True, hide_index=True)

render_attribution_footer()
