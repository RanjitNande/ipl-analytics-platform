"""
Midnight Sports-Tech Bento UI System (Exact Visual Match to Reference Dashboard)
Deep obsidian canvas (#060A17), bordered glass bento cards (#0C1326), electric-blue
active bars (#2563EB / #38BDF8) over muted dark pill tracks, hexagonal 6-axis radar,
and royal-blue spotlight cards. 100% grounded in SQLite + offline ML.
"""

import base64
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import queries as q
from src.ask_ipl.entities import PLAYER_ALIASES
from src.ml.predict import get_model_metrics, load_artifact

BG_COLOR = "#060A17"
CARD_COLOR = "#0B1124"
CARD_TOP = "#0E162E"
TRACK_COLOR = "#111A33"
BORDER_COLOR = "rgba(59, 130, 246, 0.16)"
ELECTRIC_BLUE = "#2563EB"
BRIGHT_BLUE = "#3B82F6"
CYAN = "#38BDF8"
AMBER = "#F59E0B"
TEXT_COLOR = "#F1F5F9"
MUTED_COLOR = "#64748B"

TEAM_COLORS: Dict[str, str] = {
    "Mumbai Indians": "#004BA0",
    "Chennai Super Kings": "#D97706",
    "Royal Challengers Bengaluru": "#DC2626",
    "Kolkata Knight Riders": "#6D28D9",
    "Sunrisers Hyderabad": "#EA580C",
    "Rajasthan Royals": "#DB2777",
    "Delhi Capitals": "#2563EB",
    "Punjab Kings": "#E11D48",
    "Gujarat Titans": "#0F766E",
    "Lucknow Super Giants": "#0284C7",
    "Deccan Chargers": "#475569",
    "Gujarat Lions": "#D97706",
    "Pune Warriors": "#0891B2",
    "Rising Pune Supergiant": "#7C3AED",
    "Kochi Tuskers Kerala": "#9333EA",
}


def inject_bento_css() -> None:
    """Inject exact dark-glass bento styling matching the reference dashboard."""
    st.markdown(
        f"""
        <style>
        /* Hide default Streamlit chrome & default text nav so our slim icon rail shines */
        [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
        [data-testid="stSidebarNav"], #MainMenu, footer {{
            display: none !important;
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
            height: 0.5rem !important;
        }}
        .stApp {{
            background: radial-gradient(circle at 20% 0%, #0E1733 0%, {BG_COLOR} 55%);
            color: {TEXT_COLOR};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        section[data-testid="stSidebar"] {{
            background: #070C1B !important;
            border-right: 1px solid rgba(59, 130, 246, 0.15);
            min-width: 96px !important;
            max-width: 108px !important;
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding: 1.2rem 0.45rem !important;
            text-align: center;
        }}
        section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {{
            justify-content: center;
            padding: 10px 6px !important;
            border-radius: 12px !important;
            margin-bottom: 8px !important;
            background: transparent;
            border: 1px solid transparent;
            color: #64748B !important;
            font-size: 0.72rem !important;
        }}
        section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {{
            background: rgba(37, 99, 235, 0.18) !important;
            color: #FFFFFF !important;
        }}
        .rail-logo {{
            font-size: 1.45rem;
            font-weight: 900;
            font-style: italic;
            letter-spacing: -0.04em;
            color: #FFFFFF;
            margin-bottom: 24px;
            text-shadow: 0 0 18px rgba(56, 189, 248, 0.45);
        }}
        .rail-active {{
            background: linear-gradient(135deg, #3B82F6, #2563EB);
            color: #FFFFFF;
            border-radius: 12px;
            padding: 9px 6px;
            margin-bottom: 10px;
            font-size: 0.72rem;
            font-weight: 700;
            box-shadow: 0 0 20px rgba(37, 99, 235, 0.65);
        }}
        .block-container {{
            padding-top: 2.0rem !important;
            padding-bottom: 1.5rem !important;
            max-width: 1420px;
        }}

        /* Style every st.container(border=True) as a sleek midnight bento card */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: linear-gradient(155deg, {CARD_TOP} 0%, {CARD_COLOR} 100%);
            border: 1px solid {BORDER_COLOR} !important;
            border-radius: 18px !important;
            padding: 14px 16px !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
        }}

        /* Pill search bar styling */
        div[data-testid="stTextInput"] input {{
            background-color: rgba(13, 21, 44, 0.85) !important;
            border: 1px solid rgba(59, 130, 246, 0.22) !important;
            border-radius: 999px !important;
            color: {TEXT_COLOR} !important;
            padding: 8px 16px !important;
            font-size: 0.86rem !important;
        }}
        div[data-testid="stSelectbox"] > div > div {{
            background-color: rgba(13, 21, 44, 0.9) !important;
            border: 1px solid rgba(59, 130, 246, 0.22) !important;
            border-radius: 12px !important;
            font-size: 0.84rem !important;
        }}

        /* Top bar title & status pill */
        .top-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0;
            line-height: 1.2;
        }}
        .top-sub {{
            font-size: 0.78rem;
            color: {MUTED_COLOR};
            margin-top: 2px;
        }}
        .status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(13, 21, 44, 0.9);
            border: 1px solid rgba(59, 130, 246, 0.22);
            border-radius: 999px;
            padding: 6px 14px;
            font-size: 0.78rem;
            color: #CBD5E1;
            float: right;
        }}
        .status-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: {CYAN};
            box-shadow: 0 0 8px {CYAN};
        }}

        /* Card section headers */
        .card-hdr {{
            font-size: 0.96rem;
            font-weight: 600;
            color: #F8FAFC;
            margin-bottom: 6px;
        }}

        /* Compact KPI Cards */
        .bento-kpi {{
            background: linear-gradient(155deg, {CARD_TOP} 0%, {CARD_COLOR} 100%);
            border: 1px solid {BORDER_COLOR};
            border-radius: 14px;
            padding: 13px 16px;
            margin-bottom: 10px;
        }}
        .bento-label {{
            font-size: 0.70rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: {MUTED_COLOR};
            margin-bottom: 4px;
        }}
        .bento-value {{
            font-size: 1.38rem;
            font-weight: 700;
            color: #FFFFFF;
            line-height: 1.2;
        }}
        .bento-sub {{
            font-size: 0.74rem;
            color: {CYAN};
            margin-top: 3px;
        }}

        /* Spotlight Card (Exact Toni Kroos visual twin) */
        .spotlight-card {{
            position: relative;
            background: radial-gradient(circle at 68% 42%, rgba(37, 99, 235, 0.52) 0%, #0D1633 58%, #080E21 100%);
            border: 1px solid rgba(59, 130, 246, 0.28);
            border-radius: 18px;
            padding: 18px 20px;
            min-height: 315px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            overflow: hidden;
            box-shadow: 0 12px 34px rgba(0, 0, 0, 0.4);
        }}
        .spotlight-ribbon {{
            position: absolute;
            top: 0;
            left: 20px;
            background: linear-gradient(180deg, #60A5FA 0%, #2563EB 100%);
            color: #FFFFFF;
            font-weight: 800;
            font-size: 0.85rem;
            padding: 10px 12px 14px 12px;
            clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 82%, 0 100%);
            box-shadow: 0 6px 16px rgba(37, 99, 235, 0.45);
        }}
        .spotlight-footer {{
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            gap: 10px;
            z-index: 2;
        }}
        .spotlight-title {{
            font-size: 1.28rem;
            font-weight: 700;
            color: #FFFFFF;
            line-height: 1.15;
        }}
        .spotlight-sub {{
            font-size: 0.78rem;
            color: #94A3B8;
            margin-top: 3px;
        }}
        .spotlight-pill {{
            background: linear-gradient(90deg, #2563EB 0%, #3B82F6 100%);
            color: #FFFFFF;
            font-size: 0.76rem;
            font-weight: 600;
            padding: 6px 14px;
            border-radius: 999px;
            white-space: nowrap;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.45);
        }}

        /* Feature Card (Exact Adidas Ball card twin) */
        .feature-card {{
            position: relative;
            background: radial-gradient(circle at 85% 20%, rgba(56, 189, 248, 0.22) 0%, #0C142B 55%, #090E1E 100%);
            border: 1px solid {BORDER_COLOR};
            border-radius: 18px;
            padding: 20px;
            min-height: 292px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            overflow: hidden;
        }}
        .feature-kicker {{
            font-size: 0.76rem;
            color: #94A3B8;
            margin-top: 38px;
        }}
        .feature-title {{
            font-size: 1.55rem;
            font-weight: 800;
            color: #FFFFFF;
            line-height: 1.18;
            margin: 4px 0 14px 0;
        }}
        .glow-btn {{
            display: inline-block;
            padding: 8px 22px;
            border-radius: 10px;
            font-size: 0.82rem;
            font-weight: 600;
            color: #38BDF8;
            background: rgba(15, 28, 58, 0.75);
            border: 1px solid rgba(56, 189, 248, 0.42);
            text-decoration: none;
            box-shadow: 0 0 18px rgba(37, 99, 235, 0.22);
        }}

        /* Support / Ask IPL Card (Exact Get Support card twin) */
        .ask-card {{
            background: radial-gradient(circle at 50% 30%, rgba(59, 130, 246, 0.16) 0%, #0C142B 60%, #090E1E 100%);
            border: 1px solid {BORDER_COLOR};
            border-radius: 18px;
            padding: 22px 20px;
            min-height: 292px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            gap: 6px;
        }}

        /* Clean dark results table */
        .bento-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.83rem;
        }}
        .bento-table th {{
            text-align: left;
            color: {MUTED_COLOR};
            font-weight: 500;
            padding: 8px 10px;
            border-bottom: 1px solid rgba(59, 130, 246, 0.16);
        }}
        .bento-table td {{
            color: #E2E8F0;
            padding: 9px 10px;
            border-bottom: 1px solid rgba(30, 41, 59, 0.55);
        }}
        .bento-table tr:hover td {{
            background: rgba(37, 99, 235, 0.08);
        }}

        .badge-pill {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.70rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            margin-bottom: 6px;
        }}
        .badge-hist {{ background: rgba(56, 189, 248, 0.14); color: {CYAN}; border: 1px solid rgba(56, 189, 248, 0.4); }}
        .badge-ml {{ background: rgba(245, 158, 11, 0.14); color: {AMBER}; border: 1px solid rgba(245, 158, 11, 0.4); }}
        .badge-base {{ background: rgba(37, 99, 235, 0.20); color: #93C5FD; border: 1px solid rgba(59, 130, 246, 0.45); }}
        .team-pill {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 6px;
            font-size: 0.74rem;
            font-weight: 700;
            color: #FFFFFF;
            margin-right: 6px;
        }}
        .footer-note {{
            margin-top: 20px;
            padding-top: 8px;
            border-top: 1px solid rgba(30, 41, 59, 0.7);
            font-size: 0.73rem;
            color: {MUTED_COLOR};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_rail(active_key: str) -> None:
    """Render the exact slim dark icon-rail sidebar across all 5 pages."""
    nav_items = [
        ("overview", "streamlit_app.py", "📊 Home"),
        ("ask", "pages/1_Ask_IPL.py", "💬 Ask"),
        ("teams", "pages/2_Teams_and_H2H.py", "🏟️ Teams"),
        ("players", "pages/3_Players_and_Ball_by_Ball.py", "🏏 Stats"),
        ("ml", "pages/4_ML_Intelligence_Lab.py", "🤖 ML"),
    ]
    with st.sidebar:
        st.markdown('<div class="rail-logo">🏏</div>', unsafe_allow_html=True)
        for key, page_path, label in nav_items:
            if key == active_key:
                st.markdown(f'<div class="rail-active">{label}</div>', unsafe_allow_html=True)
            else:
                st.page_link(page_path, label=label, use_container_width=True)


def build_track_bar_chart(
    x_vals: List[Any],
    y_vals: List[float],
    title: str = "",
    orientation: str = "v",
    highlight_color: str = ELECTRIC_BLUE,
    height: int = 270,
    highlight_index: Optional[int] = None,
    thin_bars: bool = False,
) -> go.Figure:
    """
    Exact visual twin of the reference dashboard's dark-track glowing-blue bar chart.
    When highlight_index is set, that single bar glows bright electric blue while
    other bars stay subtle translucent navy (just like the CM bar in the reference).
    """
    fig = go.Figure()
    max_val = max([abs(float(v)) for v in y_vals] + [1.0]) * 1.18
    bar_width = 0.28 if thin_bars else 0.44

    if highlight_index is not None:
        colors = [
            highlight_color if i == highlight_index else "rgba(30, 58, 138, 0.35)"
            for i in range(len(y_vals))
        ]
    else:
        colors = [highlight_color] * len(y_vals)

    if orientation == "h":
        fig.add_trace(
            go.Bar(
                y=x_vals,
                x=[max_val] * len(x_vals),
                orientation="h",
                width=bar_width,
                marker=dict(color=TRACK_COLOR, cornerradius=10),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Bar(
                y=x_vals,
                x=y_vals,
                orientation="h",
                width=bar_width,
                text=[f"{v}" for v in y_vals],
                textposition="outside",
                textfont=dict(color="#CBD5E1", size=11),
                marker=dict(color=colors, cornerradius=10),
                showlegend=False,
            )
        )
        fig.update_yaxes(autorange="reversed")
    else:
        fig.add_trace(
            go.Bar(
                x=x_vals,
                y=[max_val] * len(x_vals),
                width=bar_width,
                marker=dict(color=TRACK_COLOR, cornerradius=12),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Bar(
                x=x_vals,
                y=y_vals,
                width=bar_width,
                marker=dict(color=colors, cornerradius=12),
                hovertemplate="<b>%{x}</b><br>Value: %{y}<extra></extra>",
                showlegend=False,
            )
        )

    fig.update_layout(
        barmode="overlay",
        title=dict(text=title, font=dict(size=13, color="#CBD5E1")) if title else None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8", family="Inter, sans-serif", size=11),
        margin=dict(l=8, r=8, t=28 if title else 8, b=24),
        height=height,
        xaxis=dict(showgrid=False, zeroline=False, tickfont=dict(color="#64748B", size=10)),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=(orientation == "h")),
        hoverlabel=dict(bgcolor="#131E38", bordercolor="#2563EB", font=dict(color="#FFFFFF", size=12)),
    )
    return fig


def build_radar_chart(
    axes: List[str],
    values: List[float],
    name: str,
    title: str = "",
    compare_values: Optional[List[float]] = None,
    compare_name: Optional[str] = None,
    height: int = 250,
) -> go.Figure:
    """Exact visual twin of the reference dashboard's hexagonal 6-axis radar chart."""
    fig = go.Figure()
    theta_closed = axes + [axes[0]]

    fig.add_trace(
        go.Scatterpolar(
            r=values + [values[0]],
            theta=theta_closed,
            fill="toself",
            name=name,
            line=dict(color=CYAN, width=1.8),
            fillcolor="rgba(56, 189, 248, 0.20)",
        )
    )

    if compare_values and compare_name:
        fig.add_trace(
            go.Scatterpolar(
                r=compare_values + [compare_values[0]],
                theta=theta_closed,
                fill="toself",
                name=compare_name,
                line=dict(color=ELECTRIC_BLUE, width=1.8),
                fillcolor="rgba(37, 99, 235, 0.28)",
            )
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color="#CBD5E1")) if title else None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8", family="Inter, sans-serif", size=10),
        margin=dict(l=30, r=30, t=24 if title else 14, b=24),
        height=height,
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            gridshape="linear",
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor="#1C2B4B", linecolor="#1C2B4B"),
            angularaxis=dict(gridcolor="#1C2B4B", linecolor="#1C2B4B", tickfont=dict(color="#94A3B8", size=10)),
        ),
        showlegend=bool(compare_values),
        legend=dict(orientation="h", y=-0.16, x=0.5, xanchor="center", bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def render_kpi_row(items: List[Tuple[str, str, Optional[str]]]) -> None:
    """Render a compact row of midnight bento KPI cards."""
    if not items:
        return
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        label, value = item[0], item[1]
        sub = item[2] if len(item) > 2 else None
        sub_html = f'<div class="bento-sub">{sub}</div>' if sub else ""
        col.markdown(
            f'<div class="bento-kpi"><div class="bento-label">{label}</div>'
            f'<div class="bento-value">{value}</div>{sub_html}</div>',
            unsafe_allow_html=True,
        )


@st.cache_data(ttl=3600)
def _find_local_asset_data_uri(name: str, short_code: Optional[str] = None) -> Optional[str]:
    """Search assets/players, assets/teams, and assets/venues for a matching local image."""
    slug = "".join(ch if ch.isalnum() else "_" for ch in str(name).lower()).strip("_")
    slugs = [slug]
    if short_code:
        slugs.append(str(short_code).lower().strip())
    t_code = q.TEAM_SHORT_CODES.get(str(name))
    if t_code:
        slugs.append(t_code.lower())

    for sub in ["assets/players", "assets/teams", "assets/venues"]:
        folder = PROJECT_ROOT / sub
        if not folder.exists():
            continue
        for s in slugs:
            for ext, mime in [("webp", "image/webp"), ("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg")]:
                candidate = folder / f"{s}.{ext}"
                if candidate.exists():
                    encoded = base64.b64encode(candidate.read_bytes()).decode("ascii")
                    return f"data:{mime};base64,{encoded}"
    return None


def render_spotlight_card(
    ribbon_text: str,
    monogram: str,
    title: str,
    subtitle: str,
    pill_text: str,
    accent_color: str = ELECTRIC_BLUE,
) -> None:
    """Exact visual twin of the royal-blue spotlight card (zero-indent HTML to prevent Markdown code blocks)."""
    img_uri = _find_local_asset_data_uri(title, short_code=monogram)
    safe_id = "".join(ch for ch in monogram if ch.isalnum()) or "CR"
    if img_uri:
        visual_html = (
            '<div style="display:flex;justify-content:flex-end;margin-top:8px;">'
            f'<img src="{img_uri}" style="width:136px;height:136px;border-radius:50%;object-fit:cover;'
            f'border:2px solid rgba(56,189,248,0.45);box-shadow:0 0 36px rgba(37,99,235,0.55);" /></div>'
        )
    else:
        visual_html = (
            '<div style="display:flex;justify-content:flex-end;margin-top:6px;">'
            '<svg viewBox="0 0 180 150" width="170" height="142" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><radialGradient id="glow_{safe_id}" cx="55%" cy="45%" r="55%">'
            f'<stop offset="0%" stop-color="{accent_color}" stop-opacity="0.92"/>'
            '<stop offset="100%" stop-color="#0D1633" stop-opacity="0.08"/>'
            '</radialGradient></defs>'
            '<g stroke="rgba(148,163,184,0.16)" stroke-width="1" fill="none">'
            '<polygon points="90,8 158,44 158,114 90,146 22,114 22,44"/>'
            '<line x1="90" y1="8" x2="90" y2="146"/>'
            '<line x1="22" y1="44" x2="158" y2="114"/>'
            '<line x1="158" y1="44" x2="22" y2="114"/>'
            '</g>'
            f'<circle cx="96" cy="76" r="50" fill="url(#glow_{safe_id})" stroke="rgba(255,255,255,0.24)" stroke-width="1.5"/>'
            f'<text x="96" y="86" text-anchor="middle" fill="#FFFFFF" font-family="Inter, sans-serif" font-size="28" font-weight="800">{monogram}</text>'
            '</svg></div>'
        )

    html = (
        '<div class="spotlight-card">'
        f'<div class="spotlight-ribbon">{ribbon_text}</div>'
        f'{visual_html}'
        '<div class="spotlight-footer">'
        '<div>'
        f'<div class="spotlight-title">{title}</div>'
        f'<div class="spotlight-sub">{subtitle}</div>'
        '</div>'
        f'<span class="spotlight-pill">{pill_text}</span>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_team_badge(team_name: str) -> str:
    """Return inline HTML with real team logo (if present in assets/teams/) + short code + canonical name."""
    code = q.get_team_short_code(team_name)
    color = TEAM_COLORS.get(team_name, "#334155")
    logo_uri = _find_local_asset_data_uri(team_name, short_code=code)
    if logo_uri:
        icon = f'<img src="{logo_uri}" style="width:28px;height:28px;object-fit:contain;vertical-align:middle;margin-right:8px;border-radius:6px;" />'
    else:
        icon = f'<span class="team-pill" style="background:{color};">{code}</span>'
    return f'{icon}<strong>{team_name}</strong> ({code})'


def render_matchup_strip(left_name: str, right_name: str, center_text: str = "VS", sub_right: str = "") -> None:
    """Render a sleek midnight banner showing real photos/logos of two selected entities side-by-side."""
    l_code = q.TEAM_SHORT_CODES.get(left_name, "".join(w[0] for w in left_name.split()[:2]).upper())
    r_code = q.TEAM_SHORT_CODES.get(right_name, "".join(w[0] for w in right_name.split()[:2]).upper())
    l_uri = _find_local_asset_data_uri(left_name, short_code=l_code)
    r_uri = _find_local_asset_data_uri(right_name, short_code=r_code)

    def _avatar(uri: Optional[str], code: str, color: str) -> str:
        if uri:
            return f'<img src="{uri}" style="width:52px;height:52px;object-fit:cover;border-radius:50%;border:2px solid {color};background:#0B1124;" />'
        return f'<div style="width:52px;height:52px;border-radius:50%;background:{color};color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:0.95rem;">{code}</div>'

    l_av = _avatar(l_uri, l_code, TEAM_COLORS.get(left_name, ELECTRIC_BLUE))
    r_av = _avatar(r_uri, r_code, TEAM_COLORS.get(right_name, CYAN))
    sub_html = f'<div style="font-size:0.74rem;color:#94A3B8;">{sub_right}</div>' if sub_right else ""

    html = (
        '<div style="display:flex;align-items:center;justify-content:space-between;background:linear-gradient(155deg,#0E162E,#0B1124);'
        'border:1px solid rgba(59,130,246,0.22);border-radius:14px;padding:12px 20px;margin:8px 0 12px 0;">'
        f'<div style="display:flex;align-items:center;gap:12px;">{l_av}<div><div style="font-weight:700;color:#FFF;font-size:1.0rem;">{left_name}</div></div></div>'
        f'<div style="font-weight:800;color:#38BDF8;font-size:0.9rem;padding:4px 12px;border-radius:999px;background:rgba(37,99,235,0.18);">{center_text}</div>'
        f'<div style="display:flex;align-items:center;gap:12px;text-align:right;"><div><div style="font-weight:700;color:#FFF;font-size:1.0rem;">{right_name}</div>{sub_html}</div>{r_av}</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_result_badge(result_type: str) -> None:
    """Render compact badge distinguishing Historical Data, ML Prediction, and Statistical Baseline."""
    if result_type == "ML Prediction":
        cls, label = "badge-ml", "ML PREDICTION"
    elif "Baseline" in result_type or "Statistical" in result_type:
        cls, label = "badge-base", "STATISTICAL BASELINE"
    else:
        cls, label = "badge-hist", result_type.upper()
    st.markdown(f'<span class="badge-pill {cls}">{label}</span>', unsafe_allow_html=True)


def apply_bento_plotly_theme(fig: go.Figure, height: int = 310) -> go.Figure:
    """Apply consistent transparent-on-card midnight styling to any Plotly figure."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8", family="Inter, sans-serif", size=11),
        title=dict(font=dict(size=13, color="#CBD5E1")),
        margin=dict(l=16, r=16, t=34, b=24),
        height=height,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#CBD5E1")),
        xaxis=dict(gridcolor="#1C2B4B", zerolinecolor="#1C2B4B"),
        yaxis=dict(gridcolor="#1C2B4B", zerolinecolor="#1C2B4B"),
    )
    return fig


def searchable_player_picker(
    label: str,
    pool: List[str],
    key: str,
    default_player: Optional[str] = None,
    include_all_option: bool = False,
) -> Optional[str]:
    """Search-enabled player selector matching canonical DB names & popular aliases."""
    if not pool:
        return None

    term = st.text_input(
        f"Search {label}",
        key=f"{key}_search",
        placeholder="Search player (kohli, bumrah, jadeja, dhoni)...",
    ).strip().lower()

    if term:
        alias_hits = {canon for alias, canon in PLAYER_ALIASES.items() if term in alias}
        filtered = [p for p in pool if term in p.lower() or p in alias_hits]
        if not filtered:
            filtered = pool
    else:
        filtered = pool

    options = (["All"] + filtered) if include_all_option else filtered
    default_idx = options.index(default_player) if (default_player and default_player in options and not term) else 0
    selected = st.selectbox(label, options, index=default_idx, key=f"{key}_select")
    return None if (include_all_option and selected == "All") else selected


def render_attribution_footer() -> None:
    """Compact ODC-BY 1.0 attribution footer."""
    st.markdown(
        '<div class="footer-note">'
        'Source: Cricsheet.org (2008–2025) • '
        '<a href="https://cricsheet.org/licensing/" target="_blank" style="color:#38BDF8;">ODC-BY 1.0</a>'
        '</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Cached Data & Model Loaders
# ---------------------------------------------------------------------------

@st.cache_data(ttl=3600)
def cached_overview_kpis() -> Dict[str, Any]:
    return q.get_overview_kpis()

@st.cache_data(ttl=3600)
def cached_all_teams() -> List[str]:
    return q.get_all_teams()

@st.cache_data(ttl=3600)
def cached_all_venues() -> List[str]:
    return q.get_all_venues()

@st.cache_data(ttl=3600)
def cached_all_seasons() -> List[int]:
    return q.get_all_seasons()

@st.cache_data(ttl=3600)
def cached_all_players() -> List[str]:
    return q.get_all_players()

@st.cache_data(ttl=3600)
def cached_season_trends(start_year: int = 2008, end_year: int = 2025) -> pd.DataFrame:
    return q.get_season_trends(start_year, end_year)

@st.cache_data(ttl=3600)
def cached_season_champions() -> pd.DataFrame:
    return q.get_season_champions()

@st.cache_data(ttl=3600)
def cached_toss_impact() -> pd.DataFrame:
    return q.get_toss_impact()

@st.cache_data(ttl=3600)
def cached_toss_summary() -> pd.DataFrame:
    return q.get_toss_overall_summary()

@st.cache_data(ttl=3600)
def cached_team_stats() -> pd.DataFrame:
    return q.get_team_stats()

@st.cache_data(ttl=3600)
def cached_team_phase_stats(phase: Optional[str] = None) -> pd.DataFrame:
    return q.get_team_phase_stats(match_phase=phase)

@st.cache_data(ttl=3600)
def cached_venue_stats() -> pd.DataFrame:
    return q.get_venue_stats()

@st.cache_data(ttl=3600)
def cached_venue_bundle(venue: str) -> Dict[str, Any]:
    return q.get_venue_detail_bundle(venue)

@st.cache_data(ttl=3600)
def cached_batting_leaderboard(min_innings: int, sort_by: str, limit: int) -> pd.DataFrame:
    return q.get_player_batting_stats(min_innings=min_innings, sort_by=sort_by, limit=limit)

@st.cache_data(ttl=3600)
def cached_bowling_leaderboard(min_balls: int, sort_by: str, limit: int) -> pd.DataFrame:
    return q.get_player_bowling_stats(min_balls=min_balls, sort_by=sort_by, limit=limit)

@st.cache_data(ttl=3600)
def cached_death_bowlers(min_balls: int = 300, limit: int = 15) -> pd.DataFrame:
    return q.get_best_death_bowlers(min_balls=min_balls, limit=limit)

@st.cache_data(ttl=3600)
def cached_players_by_context(
    season_year: Optional[int], team: Optional[str], match_phase: Optional[str], role: str = "all"
) -> List[str]:
    return q.get_players_by_context(season_year=season_year, team=team, match_phase=match_phase, role=role)

@st.cache_data(ttl=3600)
def cached_batters_against_bowler(bowler: str) -> List[str]:
    return q.get_batters_against_bowler(bowler)

@st.cache_data(ttl=3600)
def cached_player_radar(player: str) -> Dict[str, Any]:
    return q.get_player_radar_metrics(player)

@st.cache_resource
def preload_ml_artifacts() -> Dict[str, Any]:
    for fname in [
        "latest_feature_state.joblib",
        "match_winner_pre_toss.joblib",
        "match_winner_post_toss.joblib",
        "first_innings_score.joblib",
        "player_vs_team_runs.joblib",
    ]:
        load_artifact(fname)
    return get_model_metrics()


@st.cache_data(ttl=3600)
def cached_batters_vs_team(opponent_team: str) -> List[str]:
    return q.run_query(
        "SELECT DISTINCT batsman FROM deliveries WHERE is_super_over = 0 AND bowling_team = ? ORDER BY batsman ASC",
        (opponent_team,),
    )["batsman"].tolist()


@st.cache_data(ttl=3600)
def cached_bowlers_vs_team(opponent_team: str) -> List[str]:
    return q.run_query(
        "SELECT DISTINCT bowler FROM deliveries WHERE is_super_over = 0 AND batting_team = ? ORDER BY bowler ASC",
        (opponent_team,),
    )["bowler"].tolist()


@st.cache_data(ttl=3600)
def cached_all_bowlers_by_wickets() -> List[str]:
    return q.run_query("SELECT bowler FROM gold_player_bowling ORDER BY wickets DESC")["bowler"].tolist()


@st.cache_data(ttl=3600)
def cached_single_player_batting(player: str) -> pd.DataFrame:
    return q.get_player_batting_stats(player=player)


@st.cache_data(ttl=3600)
def cached_single_player_bowling(player: str) -> pd.DataFrame:
    return q.get_player_bowling_stats(player=player)


@st.cache_data(ttl=3600)
def cached_single_team_stats(team: str) -> pd.DataFrame:
    return q.get_team_stats(team=team)


@st.cache_data(ttl=3600)
def cached_single_team_phase(team: str) -> pd.DataFrame:
    return q.get_team_phase_stats(team=team)
