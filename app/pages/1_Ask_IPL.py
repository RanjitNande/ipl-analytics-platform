"""
Page 2: Ask IPL — Natural Language Analyst (Midnight Bento + Spotlight Visual Card)
"""

import sys
import time
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ui_components import (
    ELECTRIC_BLUE,
    inject_bento_css,
    preload_ml_artifacts,
    render_attribution_footer,
    render_kpi_row,
    render_result_badge,
    render_sidebar_rail,
    render_spotlight_card,
)
from src.ask_ipl.formatters import build_chart_from_spec
from src.ask_ipl.router import answer_question

st.set_page_config(page_title="Ask IPL | Match Intelligence", page_icon="💬", layout="wide")
inject_bento_css()
render_sidebar_rail("ask")
preload_ml_artifacts()

st.title("💬 Ask IPL")

if "ask_ipl_query" not in st.session_state:
    st.session_state["ask_ipl_query"] = "2011 ka winner"

user_input = st.text_input(
    "Query",
    key="ask_ipl_query",
    label_visibility="collapsed",
    placeholder="Ask anything: 2011 ka winner • Bumrah vs Kohli • most IPL titles • 2024 orange cap • MI vs CSK winner prediction",
)

if user_input and user_input.strip():
    with st.spinner("Analyzing..."):
        t0 = time.perf_counter()
        res = answer_question(user_input)
        latency_ms = (time.perf_counter() - t0) * 1000

    spot = res.get("spotlight")
    if spot:
        main_col, spot_col = st.columns([2.2, 1])
        with main_col:
            with st.container(border=True):
                tl, tr = st.columns([4, 1])
                with tl:
                    render_result_badge(res["result_type"])
                    st.subheader(res["title"])
                with tr:
                    st.caption(f"⚡ {latency_ms:.1f} ms")
                st.markdown(res["summary"])
                if res.get("metrics"):
                    render_kpi_row([(lbl, val, None) for lbl, val in res["metrics"][:4]])
        with spot_col:
            render_spotlight_card(
                spot["ribbon"],
                spot["monogram"],
                spot["title"],
                spot["subtitle"],
                spot["pill"],
                spot.get("color", ELECTRIC_BLUE),
            )
    else:
        with st.container(border=True):
            render_result_badge(res["result_type"])
            st.subheader(res["title"])
            st.markdown(res["summary"])

    fig = build_chart_from_spec(res.get("chart_spec"))
    table = res.get("table")

    if fig is not None and table is not None and not table.empty:
        c_chart, c_tbl = st.columns([1.2, 1])
        with c_chart:
            with st.container(border=True):
                st.plotly_chart(fig, use_container_width=True)
        with c_tbl:
            with st.container(border=True):
                st.dataframe(table, use_container_width=True, hide_index=True, height=300)
    elif fig is not None:
        with st.container(border=True):
            st.plotly_chart(fig, use_container_width=True)
    elif table is not None and not table.empty:
        with st.container(border=True):
            st.dataframe(table, use_container_width=True, hide_index=True)

    if res.get("caveat"):
        st.caption(res["caveat"])

render_attribution_footer()
