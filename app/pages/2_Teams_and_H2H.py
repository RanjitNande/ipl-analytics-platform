"""
Page 3: Teams, Head-to-Head & Venue Intelligence
Compact midnight bento visuals with team short aliases and full Venue Selector view.
"""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ui_components import (
    AMBER,
    CYAN,
    ELECTRIC_BLUE,
    TEAM_COLORS,
    apply_bento_plotly_theme,
    build_track_bar_chart,
    cached_all_teams,
    cached_all_venues,
    cached_team_phase_stats,
    cached_team_stats,
    cached_toss_impact,
    cached_toss_summary,
    cached_venue_bundle,
    cached_venue_stats,
    inject_bento_css,
    render_sidebar_rail,
    render_attribution_footer,
    render_kpi_row,
    render_spotlight_card,
    render_matchup_strip,
    render_team_badge,
)
from src.analytics import queries as q

st.set_page_config(page_title="Teams & Venues | IPL Intelligence", page_icon="🏟️", layout="wide")
inject_bento_css()
render_sidebar_rail("teams")

st.title("🏟️ Teams, H2H & Venues")

tab_teams, tab_h2h, tab_venues, tab_toss = st.tabs(["Teams & Phases", "Head-to-Head", "Venue Intelligence", "Toss Impact"])

# --- Tab 1: Teams & Phases ---
with tab_teams:
    teams_df = cached_team_stats().copy()
    teams_df.insert(0, "Short", teams_df["team"].map(q.get_team_short_code))
    top_team = teams_df.iloc[0]

    c1, c2 = st.columns([2, 1])
    with c1:
        fig_w = build_track_bar_chart(
            x_vals=teams_df.head(10)["Short"].tolist(),
            y_vals=teams_df.head(10)["wins"].tolist(),
            title="Top 10 Franchises by Total Wins",
            orientation="v",
            highlight_color=ELECTRIC_BLUE,
            height=300,
        )
        st.plotly_chart(fig_w, use_container_width=True)
    with c2:
        render_spotlight_card(
            ribbon_text="#1 WINS",
            monogram=top_team["Short"],
            title=top_team["team"],
            subtitle=f"{int(top_team['wins'])} wins in {int(top_team['matches_played'])} matches • Avg 1st Inn: {top_team['avg_first_innings_score']}",
            pill_text=f"Win Rate: {top_team['win_pct']}%",
            accent_color=TEAM_COLORS.get(top_team["team"], ELECTRIC_BLUE),
        )

    p_l, p_r = st.columns(2)
    with p_l:
        phase_choice = st.selectbox("Phase", ["Death", "Powerplay", "Middle"], key="tm_phase", help="Net RR = Batting Run Rate minus Bowling Run Rate in Powerplay (overs 1–6), Middle (7–15), or Death (16–20).")
        phase_df = cached_team_phase_stats(phase_choice).copy()
        phase_df["Short"] = phase_df["team"].map(q.get_team_short_code)
        fig_p = px.bar(
            phase_df.head(10),
            x="net_phase_rr",
            y="Short",
            orientation="h",
            text="net_phase_rr",
            title=f"{phase_choice} Overs Net Run Rate",
            labels={"net_phase_rr": "Net RR", "Short": ""},
        )
        fig_p.update_traces(marker_color=CYAN, texttemplate="%{text:+.2f}", textposition="outside")
        fig_p.update_yaxes(autorange="reversed")
        st.plotly_chart(apply_bento_plotly_theme(fig_p, height=320), use_container_width=True)

    with p_r:
        sel_team = st.selectbox("Franchise Trajectory", cached_all_teams(), index=cached_all_teams().index("Mumbai Indians"))
        st.markdown(render_team_badge(sel_team), unsafe_allow_html=True)
        season_t = q.get_team_season_performance(sel_team)
        fig_ts = px.bar(
            season_t,
            x="season_year",
            y=["wins", "losses"],
            barmode="group",
            color_discrete_map={"wins": ELECTRIC_BLUE, "losses": "#334155"},
            title=f"{q.get_team_short_code(sel_team)} — Wins vs Losses",
        )
        st.plotly_chart(apply_bento_plotly_theme(fig_ts, height=320), use_container_width=True)

    st.dataframe(
        teams_df[["Short", "team", "matches_played", "wins", "losses", "win_pct", "avg_first_innings_score", "run_rate", "total_sixes"]],
        use_container_width=True,
        hide_index=True,
    )

# --- Tab 2: Head-to-Head ---
with tab_h2h:
    all_teams = cached_all_teams()
    hc1, hc2 = st.columns(2)
    team_a = hc1.selectbox("Team A", all_teams, index=all_teams.index("Mumbai Indians"), key="h2h_a")
    team_b = hc2.selectbox("Team B", all_teams, index=all_teams.index("Chennai Super Kings"), key="h2h_b")

    if team_a == team_b:
        st.warning("Select two different teams.")
    else:
        render_matchup_strip(team_a, team_b, "H2H")
        h2h = q.get_head_to_head(team_a, team_b)
        if h2h.empty:
            st.info("No historical IPL meetings found.")
        else:
            r = h2h.iloc[0]
            render_kpi_row(
                [
                    ("Matches", str(int(r["matches_played"])), f"Super Over ties: {int(r['super_over_ties'])}"),
                    (f"{q.get_team_short_code(team_a)} Wins", str(int(r["team_a_wins"])), f"{r['team_a_win_pct']}%"),
                    (f"{q.get_team_short_code(team_b)} Wins", str(int(r["team_b_wins"])), f"NR: {int(r['no_results'])}"),
                ]
            )
            recent = q.get_h2h_recent_matches(team_a, team_b, limit=12).copy()
            recent["effective_winner"] = recent["effective_winner"].map(q.get_team_short_code)
            recent["toss_winner"] = recent["toss_winner"].map(q.get_team_short_code)
            st.dataframe(
                recent[["season_year", "match_date", "venue", "toss_winner", "toss_decision", "effective_winner", "player_of_match"]],
                use_container_width=True,
                hide_index=True,
            )

# --- Tab 3: Venue Intelligence (With Full Venue Selector) ---
with tab_venues:
    venues_list = cached_all_venues()
    def_v = venues_list.index("Wankhede Stadium, Mumbai") if "Wankhede Stadium, Mumbai" in venues_list else 0
    sel_venue = st.selectbox("Select Venue", venues_list, index=def_v, key="venue_detail_sel")

    bundle = cached_venue_bundle(sel_venue)
    v_sum = bundle["summary"].iloc[0]

    render_kpi_row(
        [
            ("Matches", str(int(v_sum["matches_played"])), f"Bat 1st Win: {v_sum['bat_first_win_pct']}%"),
            ("Avg 1st Inn", str(v_sum["avg_first_innings_score"]), f"Avg 2nd Inn: {v_sum['avg_second_innings_score']}"),
            ("High / Low 1st Inn", f"{int(v_sum['highest_first_innings'])} / {int(v_sum['lowest_first_innings'])}", "Excl. D/L & NR"),
            ("Chase Win %", f"{v_sum['chase_win_pct']}%", f"{int(v_sum['chase_wins'])} chase wins"),
        ]
    )

    vc1, vc2 = st.columns(2)
    with vc1:
        toss_v = bundle["toss"]
        if not toss_v.empty:
            fig_vt = build_track_bar_chart(
                x_vals=[d.title() for d in toss_v["toss_decision"].tolist()],
                y_vals=toss_v["toss_win_pct"].tolist(),
                title=f"Toss Winner Win % at {sel_venue.split(',')[0]}",
                orientation="v",
                highlight_color=CYAN,
                height=290,
            )
            st.plotly_chart(fig_vt, use_container_width=True)
    with vc2:
        top_bat = bundle["top_batters"]
        if not top_bat.empty:
            fig_vb = build_track_bar_chart(
                x_vals=top_bat.head(6)["batsman"].tolist(),
                y_vals=top_bat.head(6)["runs"].tolist(),
                title="Top Run-Scorers at Venue",
                orientation="h",
                highlight_color=ELECTRIC_BLUE,
                height=290,
            )
            st.plotly_chart(fig_vb, use_container_width=True)

    t1_v, t2_v = st.columns(2)
    with t1_v:
        st.markdown("**Top Bowlers at Venue**")
        st.dataframe(bundle["top_bowlers"], use_container_width=True, hide_index=True)
    with t2_v:
        st.markdown("**Recent Matches**")
        rec_v = bundle["recent_matches"].copy()
        rec_v["team1"] = rec_v["team1"].map(q.get_team_short_code)
        rec_v["team2"] = rec_v["team2"].map(q.get_team_short_code)
        rec_v["effective_winner"] = rec_v["effective_winner"].map(q.get_team_short_code)
        st.dataframe(rec_v[["season_year", "match_date", "team1", "team2", "effective_winner", "player_of_match"]], use_container_width=True, hide_index=True)


# --- Tab 4: Dedicated Toss Impact Analysis (Section D.12) ---
with tab_toss:
    toss_sum = cached_toss_summary()
    toss_by_yr = cached_toss_impact()

    # Season-wise overall toss-winner match win %
    season_toss = (
        toss_by_yr.groupby("season_year", as_index=False)
        .agg(matches=("matches", "sum"), toss_winner_won=("toss_winner_won", "sum"))
    )
    season_toss["toss_win_pct"] = (season_toss["toss_winner_won"] * 100.0 / season_toss["matches"]).round(2)

    field_row = toss_sum[toss_sum["toss_decision"] == "field"].iloc[0]
    bat_row = toss_sum[toss_sum["toss_decision"] == "bat"].iloc[0]
    overall_pct = round((toss_sum["toss_winner_won"].sum() * 100.0) / toss_sum["matches"].sum(), 2)
    render_kpi_row(
        [
            ("Overall Toss Win %", f"{overall_pct}%", f"{int(toss_sum['matches'].sum()):,} decided matches"),
            ("Chose Field First", f"{field_row['toss_win_pct']}%", f"{int(field_row['matches'])} matches"),
            ("Chose Bat First", f"{bat_row['toss_win_pct']}%", f"{int(bat_row['matches'])} matches"),
        ]
    )

    tc1, tc2 = st.columns([1.4, 1])
    with tc1:
        fig_trend = px.line(
            season_toss,
            x="season_year",
            y="toss_win_pct",
            markers=True,
            title="Season-Wise Toss Winner Match Win % (2008–2025)",
            labels={"season_year": "Season", "toss_win_pct": "Toss Win %"},
        )
        fig_trend.add_hline(y=50, line_dash="dot", line_color="#64748B")
        fig_trend.update_traces(line=dict(color=CYAN, width=2.5), marker=dict(size=7, color=AMBER))
        st.plotly_chart(apply_bento_plotly_theme(fig_trend, height=320), use_container_width=True)

    with tc2:
        st.plotly_chart(
            build_track_bar_chart(
                [d.title() for d in toss_sum["toss_decision"].tolist()],
                toss_sum["toss_win_pct"].tolist(),
                title="Bat First vs Field First Win %",
                orientation="v",
                highlight_color=ELECTRIC_BLUE,
                height=320,
            ),
            use_container_width=True,
        )

    st.dataframe(toss_by_yr.sort_values(["season_year", "toss_decision"], ascending=[False, True]), use_container_width=True, hide_index=True)

render_attribution_footer()
