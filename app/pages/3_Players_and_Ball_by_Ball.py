"""
Page 4: Players, Matchups & Ball-by-Ball Explorer
Searchable player pickers everywhere + strict context filtering with all-rounders included.
"""

import math
import sys
from pathlib import Path
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ui_components import (
    CYAN,
    ELECTRIC_BLUE,
    build_radar_chart,
    build_track_bar_chart,
    cached_all_players,
    cached_all_seasons,
    cached_all_teams,
    cached_all_bowlers_by_wickets,
    cached_batters_against_bowler,
    cached_batters_vs_team,
    cached_bowlers_vs_team,
    cached_batting_leaderboard,
    cached_bowling_leaderboard,
    cached_phase_bowlers,
    cached_player_radar,
    cached_players_by_context,
    inject_bento_css,
    render_sidebar_rail,
    render_attribution_footer,
    render_kpi_row,
    render_matchup_strip,
    render_spotlight_card,
    searchable_player_picker,
)
from src.analytics import queries as q

st.set_page_config(page_title="Players & Matchups | IPL Intelligence", page_icon="🏏", layout="wide")
inject_bento_css()
render_sidebar_rail("players")

st.title("🏏 Players & Matchups")

tab_lb, tab_prof, tab_bvt, tab_wvt, tab_bvb, tab_bbb = st.tabs(
    ["Leaderboards", "Profile & Radar", "Batter vs Team", "Bowler vs Team", "Bowler vs Batter", "Ball-by-Ball"]
)

# --- Tab 1: Leaderboards ---
with tab_lb:
    lc1, lc2 = st.columns(2)
    with lc1:
        bat_sort = st.selectbox("Batting Metric", ["runs", "sixes", "fours", "strike_rate", "batting_avg", "hundreds"], key="bat_sort")
        min_inn = st.slider("Min Innings", 1, 100, 20, key="bat_min_inn")
        bat_lb = cached_batting_leaderboard(min_inn, bat_sort, 10)
        st.plotly_chart(
            build_track_bar_chart(bat_lb["batsman"].tolist(), bat_lb[bat_sort].tolist(), f"Top 10 Batters ({bat_sort})", "h", ELECTRIC_BLUE, 320),
            use_container_width=True,
        )
        st.dataframe(bat_lb[["batsman", "innings", "runs", "batting_avg", "strike_rate", "sixes"]], use_container_width=True, hide_index=True)

    with lc2:
        bowl_sort = st.selectbox("Bowling Metric", ["wickets", "economy", "bowling_avg", "bowling_sr", "dot_ball_pct"], key="bowl_sort", help="Economy = runs/over; Dot Ball % = % of legal balls with 0 runs; Bowling Avg = runs conceded per wicket.")
        min_balls = st.slider("Min Legal Balls", 60, 1200, 300, step=60, key="bowl_min_balls")
        bowl_lb = cached_bowling_leaderboard(min_balls, bowl_sort, 10)
        st.plotly_chart(
            build_track_bar_chart(bowl_lb["bowler"].tolist(), bowl_lb[bowl_sort].tolist(), f"Top 10 Bowlers ({bowl_sort})", "h", CYAN, 320),
            use_container_width=True,
        )
        st.dataframe(bowl_lb[["bowler", "innings", "overs", "wickets", "economy", "bowling_avg"]], use_container_width=True, hide_index=True)

    ph_h1, ph_h2 = st.columns([2.2, 1])
    ph_h1.subheader("Phase Bowling Leaderboard (min 50 overs)")
    lb_phase = ph_h2.selectbox(
        "Phase",
        ["Powerplay", "Middle", "Death"],
        index=2,
        key="lb_bowl_phase",
        label_visibility="collapsed",
        help="Powerplay = overs 1–6, Middle = overs 7–15, Death = overs 16–20.",
    )
    st.dataframe(cached_phase_bowlers(lb_phase, 300, 12), use_container_width=True, hide_index=True)

# --- Tab 2: Player Spotlight & 6-Axis Radar (Searchable + All-Rounders) ---
with tab_prof:
    pf1, pf2, pf3 = st.columns(3)
    with pf1:
        team_ctx = st.selectbox("Squad Filter", ["All Teams"] + cached_all_teams(), key="prof_team")
    pool_p = cached_all_players() if team_ctx == "All Teams" else cached_players_by_context(None, team_ctx, None, role="all")

    with pf2:
        p1 = searchable_player_picker("Primary Player", pool_p, key="prof_p1", default_player="V Kohli")
    with pf3:
        p2 = searchable_player_picker("Compare Player", [p for p in pool_p if p != p1], key="prof_p2", include_all_option=True)

    if p1:
        rad1 = cached_player_radar(p1)
        bat1 = q.get_player_batting_stats(player=p1)
        bowl1 = q.get_player_bowling_stats(player=p1)

        c_spot, c_rad = st.columns([1, 1.35])
        with c_spot:
            initials = "".join([w[0] for w in p1.split()[:2]]).upper()
            if rad1["role"] == "Bowler" and not bowl1.empty:
                rb = bowl1.iloc[0]
                sub = f"{int(rb['innings'])} Inn • {rb['overs']} Ov • Econ {rb['economy']}"
                pill = f"{int(rb['wickets'])} Wickets"
            elif not bat1.empty:
                rt = bat1.iloc[0]
                sub = f"{int(rt['innings'])} Inn • Avg {rt['batting_avg']} • SR {rt['strike_rate']}"
                pill = f"{int(rt['runs']):,} Runs"
            else:
                sub, pill = "IPL Career", "Active"
            render_spotlight_card(rad1["role"].upper(), initials, p1, sub, pill)

        with c_rad:
            if rad1["axes"]:
                cmp_vals, cmp_name = None, None
                if p2:
                    rad2 = cached_player_radar(p2)
                    if rad2["role"] == rad1["role"] and rad2["axes"]:
                        cmp_vals, cmp_name = rad2["values"], p2
                st.plotly_chart(
                    build_radar_chart(rad1["axes"], rad1["values"], p1, f"{rad1['role']} 6-Axis Profile", cmp_vals, cmp_name, 305),
                    use_container_width=True,
                )

        phases = q.get_player_phase_splits(p1)
        pc1, pc2 = st.columns(2)
        if not phases["batting"].empty:
            pc1.plotly_chart(
                build_track_bar_chart(phases["batting"]["match_phase"].tolist(), phases["batting"]["strike_rate"].tolist(), f"{p1} Batting SR by Phase", "v", ELECTRIC_BLUE, 260),
                use_container_width=True,
            )
        if not phases["bowling"].empty:
            pc2.plotly_chart(
                build_track_bar_chart(phases["bowling"]["match_phase"].tolist(), phases["bowling"]["economy"].tolist(), f"{p1} Bowling Economy by Phase", "v", CYAN, 260),
                use_container_width=True,
            )

# --- Tab 3: Batter vs Team (Searchable + Context-Filtered) ---
with tab_bvt:
    bc1, bc2 = st.columns(2)
    with bc1:
        opp_bat = st.selectbox("Opponent Team", cached_all_teams(), index=cached_all_teams().index("Chennai Super Kings"), key="bvt_opp")
    bat_pool = cached_batters_vs_team(opp_bat)
    with bc2:
        sel_bat = searchable_player_picker("Batter", bat_pool, key="bvt_bat", default_player="V Kohli")

    if sel_bat:
        render_matchup_strip(sel_bat, opp_bat, "VS")
        hist = q.get_player_batting_vs_team(sel_bat, opp_bat)
        avg_s = "N/A" if hist["batting_avg"] is None else str(hist["batting_avg"])
        render_kpi_row(
            [
                ("Innings", str(hist["innings"]), f"HS: {hist['highest_score']}"),
                ("Runs", f"{hist['runs']:,}", f"{hist['fours']}x4, {hist['sixes']}x6"),
                ("Avg / SR", f"{avg_s} / {hist['strike_rate']}", f"{hist['fifties']}x50, {hist['hundreds']}x100"),
            ]
        )
        if not hist["innings_history"].empty:
            rec = hist["innings_history"].head(12).iloc[::-1]
            st.plotly_chart(
                build_track_bar_chart(rec["match_date"].tolist(), rec["runs"].tolist(), f"{sel_bat} vs {q.get_team_short_code(opp_bat)}", "v", ELECTRIC_BLUE, 280),
                use_container_width=True,
            )
            st.dataframe(hist["innings_history"], use_container_width=True, hide_index=True)

# --- Tab 4: Bowler vs Team (Searchable + Context-Filtered) ---
with tab_wvt:
    wc1, wc2 = st.columns(2)
    with wc1:
        opp_bowl = st.selectbox("Opponent Team", cached_all_teams(), index=cached_all_teams().index("Chennai Super Kings"), key="wvt_opp")
    bowl_pool = cached_bowlers_vs_team(opp_bowl)
    with wc2:
        sel_bowl = searchable_player_picker("Bowler", bowl_pool, key="wvt_bowl", default_player="JJ Bumrah")

    if sel_bowl:
        render_matchup_strip(sel_bowl, opp_bowl, "VS")
        bhist = q.get_player_bowling_vs_team(sel_bowl, opp_bowl)
        render_kpi_row(
            [
                ("Wickets", str(bhist["wickets"]), f"{bhist['innings']} Inn ({bhist['overs']} ov)"),
                ("Economy", str(bhist["economy"] or "N/A"), f"Dot %: {bhist['dot_ball_pct']}%"),
                ("Avg / SR", f"{bhist['bowling_avg'] or 'N/A'} / {bhist['bowling_sr'] or 'N/A'}", f"{bhist['fours_conceded']}x4, {bhist['sixes_conceded']}x6"),
            ]
        )
        if not bhist["spells_history"].empty:
            rec_sp = bhist["spells_history"].head(12).iloc[::-1]
            st.plotly_chart(
                build_track_bar_chart(rec_sp["match_date"].tolist(), rec_sp["wickets"].tolist(), f"{sel_bowl} vs {q.get_team_short_code(opp_bowl)}", "v", CYAN, 280),
                use_container_width=True,
            )
            st.dataframe(bhist["spells_history"], use_container_width=True, hide_index=True)

# --- Tab 5: Bowler vs Batter (Both Searchable + Context-Filtered) ---
with tab_bvb:
    all_bowlers = cached_all_bowlers_by_wickets()
    mc1, mc2 = st.columns(2)
    with mc1:
        m_bowler = searchable_player_picker("Bowler", all_bowlers, key="bvb_bowler", default_player="JJ Bumrah")
    if m_bowler:
        faced_batters = cached_batters_against_bowler(m_bowler)
        with mc2:
            m_batter = searchable_player_picker("Batter (Faced Bowler)", faced_batters, key="bvb_batter", default_player="V Kohli")

        if m_batter:
            render_matchup_strip(m_bowler, m_batter, "VS")
            h2h = q.get_bowler_vs_batter(m_bowler, m_batter)
            render_kpi_row(
                [
                    ("Runs / Balls", f"{h2h['runs']} ({h2h['balls']}b)", f"{h2h['matches']} matches"),
                    ("Dismissals", str(h2h["dismissals"]), f"Avg: {h2h['batting_avg'] or 'Not Out'}"),
                    ("SR / Economy", f"{h2h['strike_rate']} / {h2h['economy'] or 'N/A'}", f"Dot %: {h2h['dot_ball_pct']}%"),
                    ("Boundaries", f"{h2h['fours']}x4 / {h2h['sixes']}x6", f"Boundary %: {h2h['boundary_pct']}%"),
                ]
            )
            st.plotly_chart(
                build_track_bar_chart(
                    ["Runs", "Balls", "Dots", "4s", "6s"],
                    [h2h["runs"], h2h["balls"], h2h["dot_balls"], h2h["fours"], h2h["sixes"]],
                    f"{m_bowler} vs {m_batter}",
                    "v",
                    ELECTRIC_BLUE,
                    280,
                ),
                use_container_width=True,
            )
            if not h2h["phase_breakdown"].empty:
                st.dataframe(h2h["phase_breakdown"], use_container_width=True, hide_index=True)

# --- Tab 6: Paginated Ball-by-Ball (Searchable + Strict Context Filter, All-Rounders Included) ---
with tab_bbb:
    fc1, fc2, fc3 = st.columns(3)
    f_season = fc1.selectbox("Season", ["All"] + list(reversed(cached_all_seasons())), key="bbb_s")
    f_team = fc2.selectbox("Team", ["All"] + cached_all_teams(), key="bbb_t")
    f_phase = fc3.selectbox("Phase", ["All", "Powerplay", "Middle", "Death", "Super Over"], key="bbb_p", help="Super Over is a 1-over tie-breaker (inning > 2), excluded from standard career averages.")

    s_arg = None if f_season == "All" else int(f_season)
    t_arg = None if f_team == "All" else f_team
    p_arg = None if f_phase == "All" else f_phase

    ctx_players = cached_players_by_context(s_arg, t_arg, p_arg, role="all")
    pc_l, pc_r = st.columns([2, 1])
    with pc_l:
        f_bat = searchable_player_picker("Batter (In Active Filter)", ctx_players, key="bbb_bat", include_all_option=True)
    with pc_r:
        page_num = st.number_input("Page (50 rows)", min_value=1, value=1, step=1, key="bbb_pg")

    df_page, total_rows = q.get_ball_by_ball_page(
        season_year=s_arg, team=t_arg, batsman=f_bat, match_phase=p_arg, page=int(page_num), page_size=50
    )
    total_pages = max(1, math.ceil(total_rows / 50))
    st.caption(f"Page {int(page_num)} / {total_pages:,} • {total_rows:,} deliveries")
    st.dataframe(df_page, use_container_width=True, hide_index=True)

render_attribution_footer()
