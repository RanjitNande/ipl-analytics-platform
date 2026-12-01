"""
Unified Midnight Sports-Tech Plotly Chart Builder
Matches the reference dashboard: dark pill tracks (#111A33) with glowing electric-blue
active bars (#2563EB / #38BDF8) and hexagonal 6-axis Scatterpolar radar charts.
"""

from typing import Any, Dict, List, Optional
import plotly.express as px
import plotly.graph_objects as go

BG_COLOR = "#060A17"
CARD_COLOR = "#0B1124"
TRACK_COLOR = "#111A33"
ELECTRIC_BLUE = "#2563EB"
CYAN = "#38BDF8"
AMBER = "#F59E0B"
TEXT_COLOR = "#F1F5F9"
GRID_COLOR = "#1C2B4B"


def build_track_bar_chart(
    x_vals: List[Any],
    y_vals: List[float],
    title: str = "",
    orientation: str = "v",
    highlight_color: str = ELECTRIC_BLUE,
    height: int = 260,
    highlight_index: Optional[int] = None,
    thin_bars: bool = False,
) -> go.Figure:
    """Render glowing electric-blue bars layered over muted dark rounded tracks."""
    fig = go.Figure()
    max_val = max([abs(float(v)) for v in y_vals] + [1.0]) * 1.18
    bar_width = 0.26 if thin_bars else 0.44

    if highlight_index is not None:
        colors = [
            highlight_color if i == highlight_index else "rgba(30, 58, 138, 0.36)"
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
                hovertemplate="<b>%{x}</b><br>%{y}<extra></extra>",
                showlegend=False,
            )
        )

    fig.update_layout(
        barmode="overlay",
        title=dict(text=title, font=dict(size=13, color="#CBD5E1")) if title else None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8", family="Inter, sans-serif", size=11),
        margin=dict(l=8, r=8, t=26 if title else 8, b=24),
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
    height: int = 245,
) -> go.Figure:
    """Render hexagonal 6-axis Scatterpolar radar matching the reference dashboard."""
    fig = go.Figure()
    theta_closed = axes + [axes[0]]

    fig.add_trace(
        go.Scatterpolar(
            r=values + [values[0]],
            theta=theta_closed,
            fill="toself",
            name=name,
            line=dict(color=CYAN, width=1.8),
            fillcolor="rgba(56, 189, 248, 0.22)",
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
        margin=dict(l=28, r=28, t=24 if title else 12, b=22),
        height=height,
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            gridshape="linear",
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False, gridcolor=GRID_COLOR, linecolor=GRID_COLOR),
            angularaxis=dict(gridcolor=GRID_COLOR, linecolor=GRID_COLOR, tickfont=dict(color="#94A3B8", size=10)),
        ),
        showlegend=bool(compare_values),
        legend=dict(orientation="h", y=-0.16, x=0.5, xanchor="center", bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def build_chart_from_spec(chart_spec: Optional[Dict[str, Any]]) -> Optional[go.Figure]:
    """Build a midnight sports-tech Plotly figure from a router.py chart_spec."""
    if not chart_spec or chart_spec.get("df") is None or chart_spec["df"].empty:
        return None

    df = chart_spec["df"]
    chart_type = chart_spec.get("type", "bar")
    x_col = chart_spec["x"]
    y_col = chart_spec["y"]
    title = chart_spec.get("title", "")
    color = chart_spec.get("color", ELECTRIC_BLUE)

    if chart_type == "line":
        fig = px.line(df, x=x_col, y=y_col, markers=True, title=title)
        fig.update_traces(line=dict(color=CYAN, width=2.5), marker=dict(size=7, color=AMBER))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8", family="Inter, sans-serif", size=11),
            margin=dict(l=16, r=16, t=34, b=26),
            height=300,
            xaxis=dict(gridcolor=GRID_COLOR),
            yaxis=dict(gridcolor=GRID_COLOR),
        )
        return fig

    if chart_type == "hbar":
        vals = df[x_col].tolist()
        if all(float(v) >= 0 for v in vals):
            return build_track_bar_chart(df[y_col].tolist(), vals, title=title, orientation="h", highlight_color=color, height=300)
        fig = px.bar(df, x=x_col, y=y_col, orientation="h", title=title, text=x_col)
        fig.update_traces(marker_color=color, textposition="outside")
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8"), margin=dict(l=16, r=16, t=34, b=26), height=300,
            xaxis=dict(gridcolor=GRID_COLOR), yaxis=dict(gridcolor=GRID_COLOR),
        )
        return fig

    vals = df[y_col].tolist()
    if all(float(v) >= 0 for v in vals):
        return build_track_bar_chart(df[x_col].tolist(), vals, title=title, orientation="v", highlight_color=color, height=300)
    fig = px.bar(df, x=x_col, y=y_col, title=title, text=y_col)
    fig.update_traces(marker_color=color, textposition="outside")
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8"), margin=dict(l=16, r=16, t=34, b=26), height=300,
        xaxis=dict(gridcolor=GRID_COLOR), yaxis=dict(gridcolor=GRID_COLOR),
    )
    return fig
