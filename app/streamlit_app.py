"""
Page 1: IPL Summary — Midnight Bento Dashboard
Includes:
- Top Header (Title | Live Player Search Pill | Dark Mode Status)
- Slim 4-Metric KPI Strip (Matches, Runs, Sixes, Players/Venues)
- Row 1: Active Action (Electric-Blue Track Bars + Highlight Callout) + Spotlight Card
- Row 2: Champion Feature Card (Full Name) + 6-Axis Radar + Ask IPL Card (Contained CTA)
- Row 3: Interactive Season Results Table + Phase/Toss/Era-Shift Statistics
"""

import sys
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ui_components import (
    AMBER,
    CYAN,
    ELECTRIC_BLUE,
    build_radar_chart,
    build_track_bar_chart,
    cached_all_players,
    cached_overview_kpis,
    cached_player_radar,
    cached_season_champions,
    cached_season_trends,
    cached_single_player_batting,
    cached_single_player_bowling,
    cached_single_team_phase,
    cached_single_team_stats,
    cached_team_phase_stats,
    cached_toss_summary,
    inject_bento_css,
    render_attribution_footer,
    render_kpi_row,
    render_sidebar_rail,
    render_spotlight_card,
)
from src.analytics import queries as q
from src.ask_ipl.entities import PLAYER_ALIASES

st.set_page_config(
    page_title="IPL Summary | Match Intelligence",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_bento_css()
render_sidebar_rail("overview")

# --- Load Verified Gold Data ---
kpis = cached_overview_kpis()
trends_all = cached_season_trends(2008, 2025)
champs_all = cached_season_champions()
season_full = trends_all.merge(champs_all, on="season_year", how="left")

# --- Row 0: Top Header Bar ---
tb1, tb2, tb3 = st.columns([1.4, 2.0, 1.2])
with tb1:
    st.markdown(
        '<div class="top-title">IPL Summary</div>'
        f'<div class="top-sub">{kpis["total_matches"]:,} matches • {kpis["season_range"]}</div>',
        unsafe_allow_html=True,
    )
with tb2:
    quick_search = st.text_input(
        "Search",
        key="top_search_bar",
        label_visibility="collapsed",
        placeholder="🔍  Search player for spotlight & radar (kohli, bumrah, dhoni)...",
    ).strip()
with tb3:
    st.markdown(
        '<div class="status-pill"><span class="status-dot"></span>Dark Mode • SQLite</div>',
        unsafe_allow_html=True,
    )

# Resolve spotlight player from search bar
all_players = cached_all_players()
if quick_search:
    low = quick_search.lower()
    alias_hits = {canon for alias, canon in PLAYER_ALIASES.items() if low in alias}
    matches = [p for p in all_players if low in p.lower() or p in alias_hits]
    spot_player = matches[0] if matches else "MS Dhoni"
else:
    spot_player = "MS Dhoni"

# --- Fix #3: Slim 4-Metric KPI Strip ---
render_kpi_row(
    [
        ("Matches", f"{kpis['total_matches']:,}", f"Seasons {kpis['season_range']}"),
        ("Total Runs", f"{kpis['total_runs']:,}", f"{kpis['total_fours']:,} fours"),
        ("Total Sixes", f"{kpis['total_sixes']:,}", f"{kpis['total_wickets']:,} wickets"),
        ("Players & Venues", f"{kpis['total_players']:,}", f"{kpis['total_venues']} stadiums"),
    ]
)

# --- Row 1: Active Action Track Chart (with Fix #4 Highlight Callout) + Player Spotlight ---
r1_l, r1_r = st.columns([2.15, 1])

with r1_l:
    with st.container(border=True):
        ah1, ah2, ah3 = st.columns([2.0, 1.1, 0.9])
        ah1.markdown('<div class="card-hdr">Active Action</div>', unsafe_allow_html=True)
        metric_map = {
            "Avg 1st Inn": "avg_first_innings_score",
            "Total Sixes": "total_sixes",
            "Run Rate": "run_rate",
        }
        chosen_metric = ah2.selectbox("Metric", list(metric_map.keys()), label_visibility="collapsed", key="r1_metric")
        focus_season = ah3.selectbox("Highlight", list(reversed(range(2008, 2026))), label_visibility="collapsed", key="r1_season")

        recent12 = season_full.tail(12).reset_index(drop=True)
        years_str = [str(y) for y in recent12["season_year"].tolist()]
        y_vals = recent12[metric_map[chosen_metric]].tolist()
        hi_idx = years_str.index(str(focus_season)) if str(focus_season) in years_str else len(years_str) - 1

        fig_active = build_track_bar_chart(
            x_vals=years_str,
            y_vals=y_vals,
            orientation="v",
            highlight_color=ELECTRIC_BLUE,
            height=235,
            highlight_index=hi_idx,
        )
        # Fix #4: Floating callout badge directly above the glowing active season bar
        fig_active.add_annotation(
            x=years_str[hi_idx],
            y=y_vals[hi_idx],
            text=f"<b>{years_str[hi_idx]}: {y_vals[hi_idx]}</b>",
            showarrow=True,
            arrowhead=0,
            arrowcolor="#38BDF8",
            ax=0,
            ay=-24,
            bgcolor="#131E38",
            bordercolor="#2563EB",
            borderwidth=1,
            borderpad=5,
            font=dict(color="#FFFFFF", size=11),
        )
        st.plotly_chart(fig_active, use_container_width=True)

with r1_r:
    rad_p = cached_player_radar(spot_player)
    bat_p = cached_single_player_batting(spot_player)
    bowl_p = cached_single_player_bowling(spot_player)
    initials = "".join([w[0] for w in spot_player.split()[:2]]).upper()

    if rad_p["role"] == "Bowler" and not bowl_p.empty:
        rb = bowl_p.iloc[0]
        ribbon = f"{int(rb['wickets'])}W"
        sub = f"Bowler • Econ {rb['economy']}"
        pill = f"{int(rb['innings'])} Inn"
    elif not bat_p.empty:
        rt = bat_p.iloc[0]
        ribbon = f"{int(rt['hundreds'])}x100" if int(rt["hundreds"]) > 0 else "BAT"
        sub = f"Batter • SR {rt['strike_rate']}"
        pill = f"{int(rt['runs']):,} Runs"
    else:
        ribbon, sub, pill = "IPL", "Player", "Stats"

    render_spotlight_card(ribbon, initials, spot_player, sub, pill, ELECTRIC_BLUE)

# --- Row 2: Champion Card (Fix #1 Full Name) + 6-Axis Radar + Ask IPL Card (Fix #2 Contained CTA) ---
r2_c1, r2_c2, r2_c3 = st.columns([1.0, 1.15, 1.0])
sel_s_row = season_full[season_full["season_year"] == focus_season].iloc[0]

with r2_c1:
    champ_short = sel_s_row["champion_short"]
    champ_full = sel_s_row["champion"]
    runner_short = sel_s_row["runner_up_short"]
    champ_html = (
        '<div class="feature-card">'
        '<div style="position:absolute;top:14px;right:16px;">'
        '<svg viewBox="0 0 90 90" width="72" height="72" xmlns="http://www.w3.org/2000/svg">'
        '<defs><radialGradient id="ballGrad" cx="35%" cy="30%" r="70%">'
        '<stop offset="0%" stop-color="#BAE6FD"/><stop offset="55%" stop-color="#2563EB"/><stop offset="100%" stop-color="#0F172A"/>'
        '</radialGradient></defs>'
        '<circle cx="45" cy="45" r="36" fill="url(#ballGrad)" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/>'
        '<path d="M 18 24 Q 45 45 72 66" fill="none" stroke="rgba(255,255,255,0.75)" stroke-width="2" stroke-dasharray="3 3"/>'
        '<path d="M 22 20 Q 49 41 76 62" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="1.5" stroke-dasharray="3 3"/>'
        '</svg></div>'
        '<div>'
        f'<div class="feature-kicker">IPL {focus_season} Champion • Final vs {runner_short}</div>'
        f'<div class="feature-title" style="font-size:1.35rem;">{champ_short} • {champ_full}</div>'
        f'<div style="font-size:0.76rem;color:#94A3B8;margin-bottom:14px;">'
        f'Orange: {sel_s_row["top_run_scorer"]} ({int(sel_s_row["top_runs"])}) • Purple: {sel_s_row["top_wicket_taker"]} ({int(sel_s_row["top_wickets"])})'
        '</div></div>'
        f'<div><span class="glow-btn">Avg 1st Inn: {sel_s_row["avg_first_innings_score"]}</span></div>'
        '</div>'
    )
    st.markdown(champ_html, unsafe_allow_html=True)

with r2_c2:
    with st.container(border=True):
        st.markdown(f'<div class="card-hdr">Player Stats • {spot_player}</div>', unsafe_allow_html=True)
        if rad_p["axes"]:
            st.plotly_chart(
                build_radar_chart(rad_p["axes"], rad_p["values"], spot_player, height=235),
                use_container_width=True,
            )

with r2_c3:
    # Fix #2: Place icon, title, subtitle AND Start Chat button neatly inside one bento card
    with st.container(border=True):
        ask_html = (
            '<div style="display:flex;flex-direction:column;align-items:center;text-align:center;padding:18px 8px 10px 8px;">'
            '<svg viewBox="0 0 80 80" width="64" height="64" xmlns="http://www.w3.org/2000/svg">'
            '<defs><linearGradient id="chatGrad" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0%" stop-color="#93C5FD"/><stop offset="100%" stop-color="#2563EB"/>'
            '</linearGradient></defs>'
            '<rect x="12" y="16" width="56" height="40" rx="14" fill="url(#chatGrad)"/>'
            '<polygon points="24,54 24,68 38,54" fill="#2563EB"/>'
            '<circle cx="30" cy="36" r="3.5" fill="#0B1124"/>'
            '<circle cx="40" cy="36" r="3.5" fill="#0B1124"/>'
            '<circle cx="50" cy="36" r="3.5" fill="#0B1124"/>'
            '</svg>'
            '<div style="font-size:1.18rem;font-weight:700;color:#FFFFFF;margin-top:10px;">Ask IPL Analyst</div>'
            '<div style="font-size:0.78rem;color:#94A3B8;margin-top:3px;margin-bottom:16px;">English & Hinglish • SQLite + ML</div>'
            '</div>'
        )
        st.markdown(ask_html, unsafe_allow_html=True)
        st.page_link("pages/1_Ask_IPL.py", label="Start Chat →", use_container_width=True)

# --- Row 3: Interactive Results Table + Phase/Toss/Era-Shift Statistics (Fix #5) ---
r3_l, r3_r = st.columns([1.15, 1.25])

with r3_l:
    with st.container(border=True):
        rh1, rh2 = st.columns([1.4, 1.4])
        rh1.markdown('<div class="card-hdr">Season Results</div>', unsafe_allow_html=True)
        col_preset = rh2.selectbox(
            "View",
            ["Champions & Finals", "Orange & Purple Caps", "Scoring & Sixes"],
            label_visibility="collapsed",
            key="r3_table_view",
        )

        recent_tbl = season_full.sort_values("season_year", ascending=False).head(8)
        if col_preset == "Champions & Finals":
            cols = [("Season", "season_year"), ("Champion", "champion_short"), ("Runner-Up", "runner_up_short"), ("Avg 1st Inn", "avg_first_innings_score")]
        elif col_preset == "Orange & Purple Caps":
            cols = [("Season", "season_year"), ("Orange Cap", "top_run_scorer"), ("Runs", "top_runs"), ("Purple Cap", "top_wicket_taker")]
        else:
            cols = [("Season", "season_year"), ("Matches", "matches_played"), ("Run Rate", "run_rate"), ("Sixes", "total_sixes")]

        th_html = "".join(f"<th>{lbl}</th>" for lbl, _ in cols)
        rows_html = ""
        for _, r in recent_tbl.iterrows():
            tds = "".join(f"<td>{r[c]}</td>" for _, c in cols)
            rows_html += f"<tr>{tds}</tr>"
        st.markdown(
            f'<table class="bento-table"><thead><tr>{th_html}</tr></thead><tbody>{rows_html}</tbody></table>',
            unsafe_allow_html=True,
        )

with r3_r:
    with st.container(border=True):
        sh1, sh2 = st.columns([1.8, 1.2])
        sh1.markdown('<div class="card-hdr">Phase & Era Statistics</div>', unsafe_allow_html=True)
        stat_view = sh2.selectbox(
            "Mode",
            ["Death Overs", "Powerplay", "Era Shift (08–22 vs 23–25)", "Toss Win %"],
            label_visibility="collapsed",
            key="r3_stat",
        )

        if stat_view == "Era Shift (08–22 vs 23–25)":
            pre_era = season_full[season_full["season_year"] <= 2022]
            imp_era = season_full[season_full["season_year"] >= 2023]
            era_x = ["Pre-Impact (08–22)", "Impact Era (23–25)"]
            era_y = [
                round(float(pre_era["avg_first_innings_score"].mean()), 1),
                round(float(imp_era["avg_first_innings_score"].mean()), 1),
            ]
            fig_s = build_track_bar_chart(era_x, era_y, title="Avg 1st-Innings Score Surge", orientation="v", highlight_color=AMBER, height=260, thin_bars=False)
        elif stat_view == "Toss Win %":
            ts = cached_toss_summary()
            fig_s = build_track_bar_chart(
                [d.title() for d in ts["toss_decision"].tolist()],
                ts["toss_win_pct"].tolist(),
                orientation="v",
                highlight_color=CYAN,
                height=260,
                thin_bars=True,
            )
        else:
            ph = "Death" if stat_view == "Death Overs" else "Powerplay"
            tp = cached_team_phase_stats(ph).head(10).copy()
            tp["Short"] = tp["team"].map(q.get_team_short_code)
            fig_s = build_track_bar_chart(
                tp["Short"].tolist(),
                tp["bat_run_rate"].tolist(),
                orientation="v",
                highlight_color=ELECTRIC_BLUE,
                height=260,
                thin_bars=True,
            )
        st.plotly_chart(fig_s, use_container_width=True)

render_attribution_footer()
