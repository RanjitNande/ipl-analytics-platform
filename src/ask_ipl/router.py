"""
Phase 5+ (Ask IPL): Comprehensive Rule-Based Natural Language Query Router

Handles English & Hinglish IPL questions across:
- Season Champions & Finals ("2011 ka winner", "most IPL titles")
- Orange Cap, Purple Cap & Season summaries ("2016 orange cap", "2024 season stats")
- Player stats, comparisons, Bowler vs Batter, Batter/Bowler vs Team
- All major IPL records (most runs, wickets, sixes, fours, 100s, 50s, best economy, best SR, highest team score, most PoM)
- Team stats, H2H, phase dominance, venues, toss impact
- ML Predictions (Match Winner, 1st Innings Score, Batter vs Team Runs)
Every response includes a `spotlight` dict so the UI renders a visual card for the subject.
"""

import time
from typing import Any, Dict, List, Optional
import pandas as pd

from src.analytics.queries import (
    compare_two_players,
    get_phase_bowling_leaderboard,
    get_bowler_vs_batter,
    get_h2h_recent_matches,
    get_head_to_head,
    get_player_batting_stats,
    get_player_batting_vs_team,
    get_player_bowling_stats,
    get_player_bowling_vs_team,
    get_player_phase_splits,
    get_season_champions,
    get_season_trends,
    get_team_phase_stats,
    get_team_season_performance,
    get_team_short_code,
    get_team_stats,
    get_toss_overall_summary,
    get_venue_stats,
    run_query,
)
from src.ask_ipl.entities import (
    TEAM_ALIASES,
    VENUE_ALIASES,
    extract_phase,
    extract_players,
    extract_season_year,
    extract_teams,
    extract_venue,
    get_cached_entities,
    normalize_query,
)
from src.ml.predict import (
    predict_first_innings_score,
    predict_match_winner,
    predict_player_vs_team_runs,
)

PREDICTION_KEYWORDS = [
    "predict", "prediction", "forecast", "chance", "probability",
    "who will win", "winner prediction", "will win", "expected runs",
    "can score", "might score", "banayegi", "banayega",
]


def fmt_val(val: Any) -> str:
    """Format None/NaN stats cleanly as 'N/A'."""
    if val is None or pd.isna(val):
        return "N/A"
    return str(val)


def is_prediction_query(q: str) -> bool:
    """Return True if the normalized query asks for an ML prediction rather than history."""
    return any(kw in q for kw in PREDICTION_KEYWORDS)


def _initials(name: str) -> str:
    parts = [w[0] for w in name.split() if w]
    return "".join(parts[:2]).upper() if parts else "IPL"


def answer_question(user_query: str) -> Dict[str, Any]:
    """Route any IPL English/Hinglish query strictly to verified SQLite queries or offline ML."""
    if not user_query or not user_query.strip():
        return _unsupported_response("Please type an IPL question.")

    q = normalize_query(user_query)
    players = extract_players(q)
    teams = extract_teams(q)
    venue = extract_venue(q)
    phase = extract_phase(q)
    season_year = extract_season_year(q)
    wants_pred = is_prediction_query(q)

    # 1. ML Prediction: Player vs Team Runs
    if wants_pred and len(players) >= 1 and len(teams) >= 1:
        batter, opp = players[0], teams[0]
        pred = predict_player_vs_team_runs(batter, opp, venue=venue)
        hist = get_player_batting_vs_team(batter, opp)
        chart_df = pd.DataFrame(
            [
                {"Metric": "Predicted", "Value": pred["predicted_runs"]},
                {"Metric": "Last-5 Avg", "Value": pred["recent_avg_last5"]},
                {"Metric": "Career Avg", "Value": pred["career_avg_smoothed"]},
                {"Metric": "Vs Opp Avg", "Value": pred["vs_opp_avg_smoothed"]},
            ]
        )
        return {
            "status": "ok",
            "result_type": "ML Prediction",
            "intent": "predict_player_vs_team_runs",
            "title": f"Predicted Runs: {batter} vs {get_team_short_code(opp)}",
            "summary": (
                f"**ML Prediction:** **{batter}** is projected to score **{pred['predicted_runs']} runs** "
                f"(range **{pred['expected_range_low']}–{pred['expected_range_high']}**) vs **{opp}**. "
                f"Historically: **{hist['runs']} runs** in **{hist['innings']} innings** (avg **{fmt_val(hist['batting_avg'])}**, SR **{hist['strike_rate']}**)."
            ),
            "spotlight": {
                "ribbon": "ML",
                "monogram": _initials(batter),
                "title": batter,
                "subtitle": f"vs {opp} • {pred['venue']}",
                "pill": f"Proj: {pred['predicted_runs']} Runs",
                "color": "#F59E0B",
            },
            "metrics": [
                ("Projected Runs", str(pred["predicted_runs"])),
                ("Expected Range", f"{pred['expected_range_low']}–{pred['expected_range_high']}"),
                ("Past Innings", str(hist["innings"])),
                ("Model MAE", f"±{pred['test_mae']}"),
            ],
            "table": hist["innings_history"].head(10),
            "chart_spec": {"type": "bar", "x": "Metric", "y": "Value", "title": f"{batter} vs {get_team_short_code(opp)}", "df": chart_df, "color": "#F59E0B"},
            "caveat": pred["sample_size_note"],
        }

    # 2. ML Prediction: 1st Innings Score OR Match Winner
    if wants_pred and len(teams) >= 2:
        t1, t2 = teams[0], teams[1]
        v = venue or "Wankhede Stadium, Mumbai"
        if any(k in q for k in ["score", "runs", "total", "1st innings", "first innings"]):
            sc = predict_first_innings_score(t1, t2, v, stage=0)
            chart_df = pd.DataFrame(
                [
                    {"Metric": "Low Range", "Value": sc["expected_range_low"]},
                    {"Metric": "Projected", "Value": sc["predicted_score"]},
                    {"Metric": "High Range", "Value": sc["expected_range_high"]},
                    {"Metric": "Venue Avg", "Value": sc["venue_avg_prior"]},
                ]
            )
            return {
                "status": "ok",
                "result_type": "ML Prediction",
                "intent": "predict_first_innings_score",
                "title": f"1st Innings Score Projection: {get_team_short_code(t1)} vs {get_team_short_code(t2)}",
                "summary": (
                    f"**ML Prediction (Pre-Match at {v}):** **{t1}** is projected to post **{sc['predicted_score']}** "
                    f"(range **{sc['expected_range_low']}–{sc['expected_range_high']}**; prior venue avg **{sc['venue_avg_prior']}**)."
                ),
                "spotlight": {
                    "ribbon": "SCORE",
                    "monogram": get_team_short_code(t1),
                    "title": t1,
                    "subtitle": f"vs {get_team_short_code(t2)} • {v.split(',')[0]}",
                    "pill": f"Proj: {sc['predicted_score']}",
                    "color": "#F59E0B",
                },
                "metrics": [
                    ("Projected Score", str(sc["predicted_score"])),
                    ("Expected Range", f"{sc['expected_range_low']}–{sc['expected_range_high']}"),
                    ("Venue Avg", str(sc["venue_avg_prior"])),
                    ("Model", sc["model_name"]),
                ],
                "table": pd.DataFrame([sc])[["batting_team", "bowling_team", "venue", "predicted_score", "expected_range_low", "expected_range_high"]],
                "chart_spec": {"type": "bar", "x": "Metric", "y": "Value", "title": "1st Innings Score Projection", "df": chart_df, "color": "#F59E0B"},
                "caveat": f"Pre-match estimate (Test MAE ±{sc['test_mae']}).",
            }

        pred = predict_match_winner(t1, t2, venue=v)
        h2h = get_head_to_head(t1, t2)
        prob_df = pd.DataFrame(
            [
                {"Team": get_team_short_code(t1), "Win %": pred["team1_win_prob"]},
                {"Team": get_team_short_code(t2), "Win %": pred["team2_win_prob"]},
            ]
        )
        win_short = get_team_short_code(pred["predicted_winner"])
        return {
            "status": "ok",
            "result_type": "ML Prediction",
            "intent": "predict_match_winner",
            "title": f"Match Winner Prediction: {get_team_short_code(t1)} vs {get_team_short_code(t2)}",
            "summary": (
                f"**ML Prediction ({pred['scenario']} at {v}):** **{pred['predicted_winner']}** has the edge — "
                f"**{get_team_short_code(t1)}: {pred['team1_win_prob']}%** vs **{get_team_short_code(t2)}: {pred['team2_win_prob']}%**."
            ),
            "spotlight": {
                "ribbon": "EDGE",
                "monogram": win_short,
                "title": pred["predicted_winner"],
                "subtitle": f"vs {get_team_short_code(t2 if pred['predicted_winner'] == t1 else t1)} • {v.split(',')[0]}",
                "pill": f"{max(pred['team1_win_prob'], pred['team2_win_prob'])}% Win Prob",
                "color": "#F59E0B",
            },
            "metrics": [
                ("Predicted Winner", win_short),
                (f"{get_team_short_code(t1)} Win %", f"{pred['team1_win_prob']}%"),
                (f"{get_team_short_code(t2)} Win %", f"{pred['team2_win_prob']}%"),
                ("Model", pred["model_name"]),
            ],
            "table": h2h,
            "chart_spec": {"type": "bar", "x": "Team", "y": "Win %", "title": f"Win Probability: {get_team_short_code(t1)} vs {get_team_short_code(t2)}", "df": prob_df, "color": "#F59E0B"},
            "caveat": pred["caveat"],
        }

    # 3. Season Winner / Champion / Orange Cap / Purple Cap / Specific Year (e.g., "2011 ka winner", "2024 orange cap")
    if season_year is not None and not players and not teams:
        champs = get_season_champions()
        trends = get_season_trends(season_year, season_year)
        c_row = champs[champs["season_year"] == season_year]
        if not c_row.empty and not trends.empty:
            cr = c_row.iloc[0]
            tr = trends.iloc[0]
            if any(k in q for k in ["orange cap", "top scorer", "most runs", "highest run"]):
                return {
                    "status": "ok",
                    "result_type": "Historical Data",
                    "intent": "season_orange_cap",
                    "title": f"IPL {season_year} Orange Cap Winner",
                    "summary": f"**{tr['top_run_scorer']}** won the IPL {season_year} Orange Cap with **{int(tr['top_runs'])} runs** (Season Champion: **{cr['champion']}**).",
                    "spotlight": {"ribbon": str(season_year), "monogram": _initials(tr["top_run_scorer"]), "title": tr["top_run_scorer"], "subtitle": f"IPL {season_year} Orange Cap", "pill": f"{int(tr['top_runs'])} Runs", "color": "#F59E0B"},
                    "metrics": [("Orange Cap", tr["top_run_scorer"]), ("Runs", str(int(tr["top_runs"]))), ("Champion", cr["champion_short"]), ("Avg 1st Inn", str(tr["avg_first_innings_score"]))],
                    "table": trends,
                    "chart_spec": None,
                    "caveat": None,
                }
            if any(k in q for k in ["purple cap", "top wicket", "most wicket", "highest wicket"]):
                return {
                    "status": "ok",
                    "result_type": "Historical Data",
                    "intent": "season_purple_cap",
                    "title": f"IPL {season_year} Purple Cap Winner",
                    "summary": f"**{tr['top_wicket_taker']}** won the IPL {season_year} Purple Cap with **{int(tr['top_wickets'])} wickets** (Season Champion: **{cr['champion']}**).",
                    "spotlight": {"ribbon": str(season_year), "monogram": _initials(tr["top_wicket_taker"]), "title": tr["top_wicket_taker"], "subtitle": f"IPL {season_year} Purple Cap", "pill": f"{int(tr['top_wickets'])} Wickets", "color": "#7C3AED"},
                    "metrics": [("Purple Cap", tr["top_wicket_taker"]), ("Wickets", str(int(tr["top_wickets"]))), ("Champion", cr["champion_short"]), ("Matches", str(int(tr["matches_played"])))],
                    "table": trends,
                    "chart_spec": None,
                    "caveat": None,
                }
            # Default for any year query (including "2011 ka winner", "IPL 2025", "2023 champion")
            return {
                "status": "ok",
                "result_type": "Historical Data",
                "intent": "season_champion",
                "title": f"IPL {season_year} Champion — {cr['champion']}",
                "summary": (
                    f"**{cr['champion']} ({cr['champion_short']})** won **IPL {season_year}**, defeating **{cr['runner_up']} ({cr['runner_up_short']})** "
                    f"in the final on **{cr['final_date']}** at **{cr['final_venue']}**. "
                    f"Orange Cap: **{tr['top_run_scorer']}** ({int(tr['top_runs'])} runs) • Purple Cap: **{tr['top_wicket_taker']}** ({int(tr['top_wickets'])} wkts)."
                ),
                "spotlight": {
                    "ribbon": f"{season_year}",
                    "monogram": cr["champion_short"],
                    "title": cr["champion"],
                    "subtitle": f"Final vs {cr['runner_up_short']} • {cr['final_date']}",
                    "pill": "IPL Champion",
                    "color": "#2563EB",
                },
                "metrics": [
                    ("Champion", cr["champion_short"]),
                    ("Runner-Up", cr["runner_up_short"]),
                    ("Orange Cap", f"{tr['top_run_scorer']} ({int(tr['top_runs'])})"),
                    ("Purple Cap", f"{tr['top_wicket_taker']} ({int(tr['top_wickets'])})"),
                ],
                "table": pd.DataFrame([{"Season": season_year, "Champion": cr["champion"], "Runner-Up": cr["runner_up"], "Final Date": cr["final_date"], "Venue": cr["final_venue"], "Avg 1st Inn": tr["avg_first_innings_score"], "Sixes": int(tr["total_sixes"])}]),
                "chart_spec": None,
                "caveat": "Season champion derived from the final decided match of that season.",
            }

    # 4. All IPL Winners / Most Titles / Trophies
    if not players and not teams and any(k in q for k in ["most title", "most troph", "all winner", "all champion", "winners list", "champions list", "who won most ipl"]):
        champs = get_season_champions()
        counts = champs.groupby(["champion", "champion_short"]).size().reset_index(name="titles").sort_values("titles", ascending=False)
        top = counts.iloc[0]
        return {
            "status": "ok",
            "result_type": "Historical Data",
            "intent": "ipl_champions_list",
            "title": "IPL Champions & Most Titles (2008–2025)",
            "summary": f"**{top['champion']} ({top['champion_short']})** leads the title chart with **{int(top['titles'])} IPL championships** across 2008–2025.",
            "spotlight": {"ribbon": f"{int(top['titles'])}x", "monogram": top["champion_short"], "title": top["champion"], "subtitle": "Most IPL Championships", "pill": f"{int(top['titles'])} Titles", "color": "#2563EB"},
            "metrics": [(r["champion_short"], f"{int(r['titles'])} Titles") for _, r in counts.head(4).iterrows()],
            "table": champs.sort_values("season_year", ascending=False)[["season_year", "champion_short", "champion", "runner_up_short", "final_date"]],
            "chart_spec": {"type": "bar", "x": "champion_short", "y": "titles", "title": "IPL Titles by Franchise (2008–2025)", "df": counts, "color": "#2563EB"},
            "caveat": None,
        }

    # 5. Two Players: Bowler vs Batter Matchup OR Side-by-Side Comparison
    if len(players) >= 2:
        p1, p2 = players[0], players[1]
        is_explicit_compare = any(k in q for k in ["compare", "comparison", "better", "and"])
        if "vs" in q and not is_explicit_compare:
            m_12 = get_bowler_vs_batter(p1, p2)
            m_21 = get_bowler_vs_batter(p2, p1)
            if m_12["balls"] > 0 or m_21["balls"] > 0:
                h2h = m_12 if m_12["balls"] >= m_21["balls"] else m_21
                bwl, bat = h2h["bowler"], h2h["batter"]
                chart_df = pd.DataFrame(
                    [
                        {"Metric": "Runs", "Value": h2h["runs"]},
                        {"Metric": "Balls", "Value": h2h["balls"]},
                        {"Metric": "Dots", "Value": h2h["dot_balls"]},
                        {"Metric": "4s", "Value": h2h["fours"]},
                        {"Metric": "6s", "Value": h2h["sixes"]},
                    ]
                )
                return {
                    "status": "ok",
                    "result_type": "Historical Data",
                    "intent": "bowler_vs_batter",
                    "title": f"Matchup: {bwl} vs {bat}",
                    "summary": (
                        f"In **{h2h['matches']} IPL matches** ({h2h['balls']} balls), **{bat}** scored **{h2h['runs']} runs** "
                        f"off **{bwl}** (SR **{h2h['strike_rate']}**, Econ **{fmt_val(h2h['economy'])}**), "
                        f"with **{h2h['dismissals']} dismissals**, **{h2h['dot_balls']} dots**, **{h2h['fours']} fours**, and **{h2h['sixes']} sixes**."
                    ),
                    "spotlight": {"ribbon": "H2H", "monogram": f"{_initials(bwl)}v{_initials(bat)}"[:4], "title": f"{bwl} vs {bat}", "subtitle": f"{h2h['balls']} balls • {h2h['dismissals']} dismissals", "pill": f"SR {h2h['strike_rate']}", "color": "#2563EB"},
                    "metrics": [
                        ("Runs / Balls", f"{h2h['runs']} ({h2h['balls']}b)"),
                        ("Dismissals", str(h2h["dismissals"])),
                        ("SR / Economy", f"{h2h['strike_rate']} / {fmt_val(h2h['economy'])}"),
                        ("Dots / Boundaries", f"{h2h['dot_balls']} / {h2h['fours']}x4, {h2h['sixes']}x6"),
                    ],
                    "table": h2h["phase_breakdown"],
                    "chart_spec": {"type": "bar", "x": "Metric", "y": "Value", "title": f"{bwl} vs {bat}", "df": chart_df, "color": "#2563EB"},
                    "caveat": None,
                }

        comp = compare_two_players(p1, p2)
        bat_df, bowl_df = comp["batting"], comp["bowling"]
        wants_bowling_comp = any(k in q for k in ["wicket", "economy", "bowl"])
        bowl_balls_total = (bowl_df["overs"].sum() * 6.0) if not bowl_df.empty else 0.0
        bat_balls_total = float(bat_df["balls_faced"].sum()) if not bat_df.empty else 0.0
        use_bowling = not bowl_df.empty and (wants_bowling_comp or bat_df.empty or bowl_balls_total > bat_balls_total)
        primary_df = bowl_df if use_bowling else bat_df
        metric_col = "wickets" if use_bowling else "runs"
        return {
            "status": "ok",
            "result_type": "Historical Data",
            "intent": "compare_two_players",
            "title": f"Player Comparison: {p1} vs {p2}",
            "summary": f"IPL career comparison between **{p1}** and **{p2}** (2008–2025).",
            "spotlight": {"ribbon": "VS", "monogram": _initials(p1), "title": f"{p1} vs {p2}", "subtitle": "Career Comparison", "pill": "Bowling" if use_bowling else "Batting", "color": "#38BDF8"},
            "metrics": [("Player 1", p1), ("Player 2", p2), ("View", "Bowling" if use_bowling else "Batting")],
            "table": primary_df,
            "chart_spec": {"type": "bar", "x": "player", "y": metric_col, "title": f"{p1} vs {p2} ({metric_col.title()})", "df": primary_df, "color": "#2563EB"},
            "caveat": None,
        }

    # 6. Player vs Team (Auto-routes Bowler vs Team and Batter vs Team)
    if len(players) >= 1 and len(teams) >= 1:
        player, opp = players[0], teams[0]
        bowl_car = get_player_bowling_stats(player=player)
        bat_car = get_player_batting_stats(player=player)
        bowl_balls = int(bowl_car.iloc[0]["legal_balls"]) if not bowl_car.empty else 0
        bat_balls = int(bat_car.iloc[0]["balls_faced"]) if not bat_car.empty else 0
        wants_bowl = any(k in q for k in ["wicket", "economy", "bowl", "spell"])
        wants_bat = any(k in q for k in ["run", "six", "four", "bat", "strike rate", "highest"])

        if (wants_bowl and bowl_balls > 0) or (not wants_bat and bowl_balls > bat_balls):
            bhist = get_player_bowling_vs_team(player, opp)
            if bhist["innings"] > 0:
                rec_sp = bhist["spells_history"].head(12).iloc[::-1]
                return {
                    "status": "ok",
                    "result_type": "Historical Data",
                    "intent": "bowler_vs_team",
                    "title": f"{player} vs {get_team_short_code(opp)} — Bowling",
                    "summary": (
                        f"In **{bhist['innings']} innings** ({bhist['overs']} ov) vs **{opp}**, **{player}** took "
                        f"**{bhist['wickets']} wickets** at economy **{fmt_val(bhist['economy'])}** and avg **{fmt_val(bhist['bowling_avg'])}**."
                    ),
                    "spotlight": {"ribbon": "BOWL", "monogram": _initials(player), "title": player, "subtitle": f"vs {opp} • {bhist['innings']} Inn", "pill": f"{bhist['wickets']} Wickets", "color": "#2563EB"},
                    "metrics": [("Wickets", str(bhist["wickets"])), ("Overs", str(bhist["overs"])), ("Economy", fmt_val(bhist["economy"])), ("Dot %", f"{bhist['dot_ball_pct']}%")],
                    "table": bhist["spells_history"].head(15),
                    "chart_spec": {"type": "bar", "x": "match_date", "y": "wickets", "title": f"{player} vs {get_team_short_code(opp)} — Wickets", "df": rec_sp, "color": "#2563EB"},
                    "caveat": None,
                }

        hist = get_player_batting_vs_team(player, opp)
        recent_df = hist["innings_history"].head(12).iloc[::-1]
        return {
            "status": "ok",
            "result_type": "Historical Data",
            "intent": "player_vs_team",
            "title": f"{player} vs {get_team_short_code(opp)} — Batting",
            "summary": (
                f"In **{hist['innings']} innings** vs **{opp}**, **{player}** scored **{hist['runs']:,} runs** "
                f"(avg **{fmt_val(hist['batting_avg'])}**, SR **{hist['strike_rate']}**, HS **{hist['highest_score']}**, **{hist['sixes']} sixes**)."
            ),
            "spotlight": {"ribbon": "BAT", "monogram": _initials(player), "title": player, "subtitle": f"vs {opp} • {hist['innings']} Inn", "pill": f"{hist['runs']:,} Runs", "color": "#2563EB"},
            "metrics": [("Innings", str(hist["innings"])), ("Runs", f"{hist['runs']:,}"), ("Avg / SR", f"{fmt_val(hist['batting_avg'])} / {hist['strike_rate']}"), ("HS / 6s", f"{hist['highest_score']} / {hist['sixes']}")],
            "table": hist["innings_history"].head(15),
            "chart_spec": {"type": "bar", "x": "match_date", "y": "runs", "title": f"{player} vs {get_team_short_code(opp)}", "df": recent_df, "color": "#2563EB"},
            "caveat": None,
        }

    # 7. Head-to-Head Between Two Teams
    if len(teams) >= 2:
        t1, t2 = teams[0], teams[1]
        h2h = get_head_to_head(t1, t2)
        recent = get_h2h_recent_matches(t1, t2, limit=10)
        if h2h.empty:
            return _unsupported_response(f"No IPL matches found between {t1} and {t2}.")
        r = h2h.iloc[0]
        lead = t1 if int(r["team_a_wins"]) >= int(r["team_b_wins"]) else t2
        chart_df = pd.DataFrame([{"Team": get_team_short_code(t1), "Wins": int(r["team_a_wins"])}, {"Team": get_team_short_code(t2), "Wins": int(r["team_b_wins"])}])
        return {
            "status": "ok",
            "result_type": "Historical Data",
            "intent": "head_to_head",
            "title": f"Head-to-Head: {get_team_short_code(t1)} vs {get_team_short_code(t2)}",
            "summary": f"**{t1}** ({int(r['team_a_wins'])} wins) vs **{t2}** ({int(r['team_b_wins'])} wins) across **{int(r['matches_played'])} matches**.",
            "spotlight": {"ribbon": "H2H", "monogram": get_team_short_code(lead), "title": f"{get_team_short_code(t1)} vs {get_team_short_code(t2)}", "subtitle": f"{int(r['matches_played'])} IPL Matches", "pill": f"{get_team_short_code(lead)} Leads", "color": "#2563EB"},
            "metrics": [("Matches", str(int(r["matches_played"]))), (f"{get_team_short_code(t1)} Wins", str(int(r["team_a_wins"]))), (f"{get_team_short_code(t2)} Wins", str(int(r["team_b_wins"]))), (f"{get_team_short_code(t1)} Win %", f"{r['team_a_win_pct']}%")],
            "table": recent,
            "chart_spec": {"type": "bar", "x": "Team", "y": "Wins", "title": "Head-to-Head Wins", "df": chart_df, "color": "#2563EB"},
            "caveat": None,
        }

    # 8. League-Level Records & Phase Leaderboards (guarded by `not players`)
    if not players:
        if phase == "Death" and any(k in q for k in ["bowler", "bowling", "economy", "wicket"]):
            df = get_phase_bowling_leaderboard("Death", min_balls=300, limit=10)
            top = df.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "best_death_bowlers",
                "title": "Best Death-Over Bowlers (Overs 16–20)",
                "summary": f"**{top['bowler']}** leads death-over economy (**{top['economy']}**, {int(top['wickets'])} wkts, min 50 ov).",
                "spotlight": {"ribbon": "DEATH", "monogram": _initials(top["bowler"]), "title": top["bowler"], "subtitle": f"{int(top['wickets'])} Death Wickets", "pill": f"Econ {top['economy']}", "color": "#2563EB"},
                "metrics": [("Best Economy", f"{top['bowler']} ({top['economy']})"), ("Most Death Wkts", f"{df.loc[df['wickets'].idxmax(), 'bowler']} ({int(df['wickets'].max())})")],
                "table": df, "chart_spec": {"type": "hbar", "x": "economy", "y": "bowler", "title": "Death-Over Economy (Lower is Better)", "df": df, "color": "#38BDF8"}, "caveat": None,
            }

        if phase is not None and any(k in q for k in ["team", "franchise", "performs best", "best in"]):
            df = get_team_phase_stats(match_phase=phase)
            top = df.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "team_phase_performance",
                "title": f"Best Teams in {phase} Overs",
                "summary": f"**{top['team']}** leads {phase} overs with Net RR **{top['net_phase_rr']:+.2f}** (Bat RR {top['bat_run_rate']} vs Bowl {top['bowl_economy']}).",
                "spotlight": {"ribbon": phase.upper()[:5], "monogram": get_team_short_code(top["team"]), "title": top["team"], "subtitle": f"{phase} Overs Leader", "pill": f"Net RR {top['net_phase_rr']:+.2f}", "color": "#2563EB"},
                "metrics": [("Leader", get_team_short_code(top["team"])), ("Net RR", f"{top['net_phase_rr']:+.2f}"), ("Bat / Bowl RR", f"{top['bat_run_rate']} / {top['bowl_economy']}")],
                "table": df, "chart_spec": {"type": "hbar", "x": "net_phase_rr", "y": "team", "title": f"{phase} Net Run Rate", "df": df.head(10), "color": "#2563EB"}, "caveat": None,
            }

        if any(k in q for k in ["highest team score", "highest total", "highest score in ipl", "biggest score"]):
            df = run_query(
                """
                SELECT d.season_year, m.match_date, d.batting_team, d.bowling_team, m.venue,
                       SUM(d.total_runs) AS team_score, SUM(d.is_wicket) AS wickets
                FROM deliveries d JOIN matches m ON d.match_id = m.match_id
                WHERE d.is_super_over = 0
                GROUP BY d.match_id, d.inning, d.season_year, m.match_date, d.batting_team, d.bowling_team, m.venue
                ORDER BY team_score DESC LIMIT 10
                """
            )
            top = df.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "highest_team_scores",
                "title": "Highest Team Totals in IPL History",
                "summary": f"**{top['batting_team']}** posted the highest IPL total: **{int(top['team_score'])}/{int(top['wickets'])}** vs {top['bowling_team']} ({int(top['season_year'])}).",
                "spotlight": {"ribbon": str(int(top["season_year"])), "monogram": get_team_short_code(top["batting_team"]), "title": top["batting_team"], "subtitle": f"vs {get_team_short_code(top['bowling_team'])}", "pill": f"{int(top['team_score'])}/{int(top['wickets'])}", "color": "#2563EB"},
                "metrics": [("Highest Total", f"{int(top['team_score'])}/{int(top['wickets'])}"), ("Team", get_team_short_code(top["batting_team"])), ("Season", str(int(top["season_year"])))],
                "table": df, "chart_spec": {"type": "hbar", "x": "team_score", "y": "batting_team", "title": "Top 10 Team Totals", "df": df, "color": "#2563EB"}, "caveat": None,
            }

        if any(k in q for k in ["player of the match", "man of the match", "most mom", "most pom"]):
            df = run_query(
                """
                SELECT player_of_match AS player, COUNT(*) AS awards
                FROM matches WHERE player_of_match IS NOT NULL
                GROUP BY player_of_match ORDER BY awards DESC LIMIT 10
                """
            )
            top = df.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "most_pom",
                "title": "Most Player of the Match Awards in IPL",
                "summary": f"**{top['player']}** leads IPL history with **{int(top['awards'])} Player of the Match awards**.",
                "spotlight": {"ribbon": "MVP", "monogram": _initials(top["player"]), "title": top["player"], "subtitle": "Most PoM Awards", "pill": f"{int(top['awards'])} Awards", "color": "#2563EB"},
                "metrics": [("Leader", top["player"]), ("Awards", str(int(top["awards"]))), ("2nd Place", f"{df.iloc[1]['player']} ({int(df.iloc[1]['awards'])})")],
                "table": df, "chart_spec": {"type": "hbar", "x": "awards", "y": "player", "title": "Top 10 PoM Award Winners", "df": df, "color": "#2563EB"}, "caveat": None,
            }

        lb_checks = [
            (["most six", "top six", "maximum six", "sixes in ipl"], "sixes", "Most Sixes in IPL", 1),
            (["most four", "top four", "maximum four", "fours in ipl"], "fours", "Most Fours in IPL", 1),
            (["most hundred", "most centur", "top centur"], "hundreds", "Most Centuries in IPL", 1),
            (["most fift", "most 50"], "fifties", "Most Fifties in IPL", 1),
            (["highest strike rate", "best strike rate"], "strike_rate", "Highest Strike Rate (min 20 inn)", 20),
            (["best batting average", "highest batting average", "highest average"], "batting_avg", "Best Batting Average (min 20 inn)", 20),
            (["most runs", "top run", "highest run", "orange cap", "leading run"], "runs", "All-Time Leading Run Scorers", 1),
        ]
        for kws, col, title, min_inn in lb_checks:
            if any(k in q for k in kws):
                df = get_player_batting_stats(min_innings=min_inn, sort_by=col, limit=10)
                top = df.iloc[0]
                return {
                    "status": "ok", "result_type": "Historical Data", "intent": f"leaderboard_{col}",
                    "title": title,
                    "summary": f"**{top['batsman']}** leads with **{top[col]} {col.replace('_', ' ')}** ({int(top['runs']):,} runs in {int(top['innings'])} inn).",
                    "spotlight": {"ribbon": "#1", "monogram": _initials(top["batsman"]), "title": top["batsman"], "subtitle": title, "pill": f"{top[col]} {col.replace('_', ' ')}", "color": "#2563EB"},
                    "metrics": [("Leader", top["batsman"]), (col.replace("_", " ").title(), str(top[col])), ("2nd Place", f"{df.iloc[1]['batsman']} ({df.iloc[1][col]})")],
                    "table": df[["batsman", "innings", "runs", "batting_avg", "strike_rate", "fours", "sixes", "hundreds"]],
                    "chart_spec": {"type": "hbar", "x": col, "y": "batsman", "title": title, "df": df, "color": "#2563EB"}, "caveat": None,
                }

        if any(k in q for k in ["best economy", "lowest economy"]):
            df = get_player_bowling_stats(min_balls=300, sort_by="economy", limit=10)
            top = df.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "leaderboard_economy",
                "title": "Best Economy Rate in IPL (min 50 ov)",
                "summary": f"**{top['bowler']}** leads IPL economy at **{top['economy']}** ({int(top['wickets'])} wkts in {top['overs']} ov).",
                "spotlight": {"ribbon": "#1", "monogram": _initials(top["bowler"]), "title": top["bowler"], "subtitle": "Best IPL Economy", "pill": f"Econ {top['economy']}", "color": "#38BDF8"},
                "metrics": [("Leader", top["bowler"]), ("Economy", str(top["economy"])), ("Wickets", str(int(top["wickets"])))],
                "table": df[["bowler", "innings", "overs", "wickets", "economy", "bowling_avg"]],
                "chart_spec": {"type": "hbar", "x": "economy", "y": "bowler", "title": "Best Economy (min 50 ov)", "df": df, "color": "#38BDF8"}, "caveat": None,
            }

        if any(k in q for k in ["most wicket", "top wicket", "highest wicket", "purple cap", "leading wicket"]):
            df = get_player_bowling_stats(sort_by="wickets", limit=10)
            top = df.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "leaderboard_wickets",
                "title": "All-Time Leading Wicket Takers in IPL",
                "summary": f"**{top['bowler']}** leads IPL history with **{int(top['wickets'])} wickets** (econ **{top['economy']}**, avg **{fmt_val(top['bowling_avg'])}**).",
                "spotlight": {"ribbon": "#1", "monogram": _initials(top["bowler"]), "title": top["bowler"], "subtitle": "All-Time Top Wicket Taker", "pill": f"{int(top['wickets'])} Wickets", "color": "#38BDF8"},
                "metrics": [("Leader", top["bowler"]), ("Wickets", str(int(top["wickets"]))), ("Economy", str(top["economy"]))],
                "table": df[["bowler", "innings", "overs", "wickets", "economy", "bowling_avg"]],
                "chart_spec": {"type": "hbar", "x": "wickets", "y": "bowler", "title": "Top 10 Wicket Takers", "df": df, "color": "#38BDF8"}, "caveat": None,
            }

    # 9. Single Player Stats (Workload-aware: specialist bowlers vs batters)
    if len(players) == 1:
        player = players[0]
        bat = get_player_batting_stats(player=player)
        bowl = get_player_bowling_stats(player=player)
        phases = get_player_phase_splits(player)

        wants_bowling = any(k in q for k in ["wicket", "economy", "bowl", "over"])
        wants_batting = any(k in q for k in ["run", "six", "four", "bat", "strike rate", "century", "fifty", "highest"])
        bowl_balls = int(bowl.iloc[0]["legal_balls"]) if not bowl.empty else 0
        bat_balls = int(bat.iloc[0]["balls_faced"]) if not bat.empty else 0

        if (wants_bowling and not bowl.empty) or (not wants_batting and not bowl.empty and bowl_balls > bat_balls):
            r = bowl.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "player_bowling_stats",
                "title": f"{player} — IPL Career Bowling",
                "summary": f"**{player}** has taken **{int(r['wickets'])} wickets** in **{int(r['innings'])} innings** ({r['overs']} ov) at economy **{r['economy']}** and avg **{fmt_val(r['bowling_avg'])}**.",
                "spotlight": {"ribbon": "BOWL", "monogram": _initials(player), "title": player, "subtitle": f"{int(r['innings'])} Inn • Econ {r['economy']}", "pill": f"{int(r['wickets'])} Wickets", "color": "#38BDF8"},
                "metrics": [("Wickets", str(int(r["wickets"]))), ("Overs", str(r["overs"])), ("Economy", str(r["economy"])), ("Avg / SR", f"{fmt_val(r['bowling_avg'])} / {fmt_val(r['bowling_sr'])}")],
                "table": phases["bowling"] if not phases["bowling"].empty else bowl,
                "chart_spec": {"type": "bar", "x": "match_phase", "y": "economy", "title": f"{player} — Economy by Phase", "df": phases["bowling"], "color": "#38BDF8"} if not phases["bowling"].empty else None,
                "caveat": None,
            }

        if not bat.empty:
            r = bat.iloc[0]
            return {
                "status": "ok", "result_type": "Historical Data", "intent": "player_batting_stats",
                "title": f"{player} — IPL Career Batting",
                "summary": f"**{player}** has scored **{int(r['runs']):,} runs** in **{int(r['innings'])} innings** (avg **{fmt_val(r['batting_avg'])}**, SR **{r['strike_rate']}**, **{int(r['sixes'])} sixes**, HS **{int(r['highest_score'])}**).",
                "spotlight": {"ribbon": "BAT", "monogram": _initials(player), "title": player, "subtitle": f"{int(r['innings'])} Inn • SR {r['strike_rate']}", "pill": f"{int(r['runs']):,} Runs", "color": "#2563EB"},
                "metrics": [("Runs", f"{int(r['runs']):,}"), ("Innings", str(int(r["innings"]))), ("Avg / SR", f"{fmt_val(r['batting_avg'])} / {r['strike_rate']}"), ("50s / 100s / 6s", f"{int(r['fifties'])} / {int(r['hundreds'])} / {int(r['sixes'])}")],
                "table": phases["batting"] if not phases["batting"].empty else bat,
                "chart_spec": {"type": "bar", "x": "match_phase", "y": "strike_rate", "title": f"{player} — Strike Rate by Phase", "df": phases["batting"], "color": "#2563EB"} if not phases["batting"].empty else None,
                "caveat": None,
            }

    # 10. Venue, Toss, Season Trends, Single Team (incl. Team in specific Season)
    if venue is not None:
        df = get_venue_stats(venue=venue)
        if df.empty:
            return _unsupported_response(f"No venue stats found for '{venue}'.")
        r = df.iloc[0]
        return {
            "status": "ok", "result_type": "Historical Data", "intent": "venue_stats",
            "title": f"Venue: {venue}",
            "summary": f"**{venue}** hosted **{int(r['matches_played'])} matches** — avg 1st inn **{r['avg_first_innings_score']}**, chase win **{r['chase_win_pct']}%**.",
            "spotlight": {"ribbon": "VENUE", "monogram": venue[:2].upper(), "title": venue.split(",")[0], "subtitle": f"{int(r['matches_played'])} IPL Matches", "pill": f"Avg {r['avg_first_innings_score']}", "color": "#2563EB"},
            "metrics": [("Matches", str(int(r["matches_played"]))), ("Avg 1st Inn", str(r["avg_first_innings_score"])), ("Bat 1st %", f"{r['bat_first_win_pct']}%"), ("Chase %", f"{r['chase_win_pct']}%")],
            "table": df, "chart_spec": None, "caveat": None,
        }

    if "toss" in q:
        df = get_toss_overall_summary()
        return {
            "status": "ok", "result_type": "Historical Data", "intent": "toss_impact",
            "title": "IPL Toss Impact (2008–2025)",
            "summary": "Overall IPL toss decisions and match win rates for toss-winning captains.",
            "spotlight": {"ribbon": "TOSS", "monogram": "TS", "title": "Toss Impact", "subtitle": "2008–2025 IPL", "pill": f"Field: {df.iloc[0]['toss_win_pct']}%", "color": "#38BDF8"},
            "metrics": [(f"Chose {r['toss_decision'].title()}", f"{int(r['matches'])} M ({r['toss_win_pct']}%)") for _, r in df.iterrows()],
            "table": df, "chart_spec": {"type": "bar", "x": "toss_decision", "y": "toss_win_pct", "title": "Toss Win %", "df": df, "color": "#38BDF8"}, "caveat": None,
        }

    if any(k in q for k in ["season trend", "seasons", "year by year", "scoring trend"]):
        df = get_season_trends()
        return {
            "status": "ok", "result_type": "Historical Data", "intent": "season_trends",
            "title": "IPL Season Trends (2008–2025)",
            "summary": f"Avg 1st-innings scores climbed from **{df.iloc[0]['avg_first_innings_score']}** (2008) to **{df.iloc[-1]['avg_first_innings_score']}** (2025).",
            "spotlight": {"ribbon": "18 YRS", "monogram": "IPL", "title": "Season Trends", "subtitle": "2008–2025 Evolution", "pill": f"2025: {df.iloc[-1]['avg_first_innings_score']}", "color": "#2563EB"},
            "metrics": [("2008 Avg", str(df.iloc[0]["avg_first_innings_score"])), ("2025 Avg", str(df.iloc[-1]["avg_first_innings_score"])), ("2025 Sixes", f"{int(df.iloc[-1]['total_sixes']):,}")],
            "table": df, "chart_spec": {"type": "line", "x": "season_year", "y": "avg_first_innings_score", "title": "Avg 1st-Innings Score by Season", "df": df, "color": "#38BDF8"}, "caveat": None,
        }

    if len(teams) == 1:
        team = teams[0]
        if season_year is not None:
            st_df = get_team_season_performance(team)
            row_y = st_df[st_df["season_year"] == season_year]
            if not row_y.empty:
                ry = row_y.iloc[0]
                return {
                    "status": "ok", "result_type": "Historical Data", "intent": "team_season_stats",
                    "title": f"{team} in IPL {season_year}",
                    "summary": f"In **IPL {season_year}**, **{team}** played **{int(ry['matches_played'])} matches** — **{int(ry['wins'])} wins**, **{int(ry['losses'])} losses**.",
                    "spotlight": {"ribbon": str(season_year), "monogram": get_team_short_code(team), "title": team, "subtitle": f"IPL {season_year} Season", "pill": f"{int(ry['wins'])} Wins", "color": "#2563EB"},
                    "metrics": [("Season", str(season_year)), ("Matches", str(int(ry["matches_played"]))), ("Wins", str(int(ry["wins"]))), ("Losses", str(int(ry["losses"])))],
                    "table": row_y, "chart_spec": None, "caveat": None,
                }

        df = get_team_stats(team=team)
        if df.empty:
            return _unsupported_response(f"No team stats found for '{team}'.")
        r = df.iloc[0]
        return {
            "status": "ok", "result_type": "Historical Data", "intent": "team_stats",
            "title": f"{team} — IPL Record",
            "summary": f"**{team}** played **{int(r['matches_played'])} matches**, won **{int(r['wins'])}** ({r['win_pct']}% win rate).",
            "spotlight": {"ribbon": get_team_short_code(team), "monogram": get_team_short_code(team), "title": team, "subtitle": f"{int(r['matches_played'])} IPL Matches", "pill": f"{r['win_pct']}% Win", "color": "#2563EB"},
            "metrics": [("Matches", str(int(r["matches_played"]))), ("Wins / Losses", f"{int(r['wins'])} / {int(r['losses'])}"), ("Win %", f"{r['win_pct']}%"), ("Avg 1st Inn", str(r["avg_first_innings_score"]))],
            "table": df, "chart_spec": None, "caveat": None,
        }

    return _unsupported_response(f"Couldn't map '{user_query}' to an IPL query.")


def _unsupported_response(reason: str) -> Dict[str, Any]:
    return {
        "status": "unsupported",
        "result_type": "Unsupported Query",
        "intent": "unsupported",
        "title": "Try Another IPL Question",
        "summary": (
            f"{reason}\n\n"
            "Try: `2011 ka winner`, `most IPL titles`, `2024 orange cap`, `Bumrah vs Kohli`, "
            "`Virat Kohli vs CSK`, `highest team score`, `MI vs CSK winner prediction`, or `Virat Kohli CSK ke against kitne runs bana sakta hai?`"
        ),
        "spotlight": None,
        "metrics": [],
        "table": pd.DataFrame(),
        "chart_spec": None,
        "caveat": None,
    }


def _run_ask_ipl_tests() -> None:
    test_queries = [
        "2011 ka winner",
        "2025 champion",
        "most IPL titles",
        "2016 orange cap",
        "highest team score",
        "most player of the match",
        "Bumrah vs Kohli",
        "Bumrah vs CSK",
        "Virat Kohli CSK ke against kitne runs bana sakta hai?",
        "MI vs CSK winner prediction",
        "MI vs CSK score prediction",
        "CSK 2023",
    ]
    print("=" * 76)
    print(f"ASK IPL UPGRADED VERIFICATION ({len(test_queries)} QUERIES)")
    print("=" * 76)
    for q in test_queries:
        t0 = time.perf_counter()
        res = answer_question(q)
        ms = (time.perf_counter() - t0) * 1000
        has_spot = "YES" if res.get("spotlight") else "NO"
        print(f"[{res['result_type']:<15}] {ms:6.2f} ms | spot={has_spot} | intent={res['intent']:<26} | Q: {q}")
    print("=" * 76)


if __name__ == "__main__":
    _run_ask_ipl_tests()
