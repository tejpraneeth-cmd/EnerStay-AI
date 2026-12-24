"""Reusable UI components, status badges, and Plotly chart builders."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def status_badge(label: str, level: str = "normal") -> str:
    """Return accessible HTML badge with green/amber/red color and text label."""
    colors = {
        "normal": ("#1b5e20", "#e8f5e9", "NORMAL"),
        "warning": ("#8d4e00", "#fff8e1", "WARNING"),
        "fault": ("#b71c1c", "#ffebee", "FAULT"),
    }
    fg, bg, _ = colors.get(level, colors["normal"])
    return (
        f'<span style="background-color:{bg};color:{fg};padding:2px 8px;'
        f'border-radius:4px;font-weight:600;font-size:0.85em;border:1px solid {fg};">'
        f"{label}</span>"
    )


def render_simulation_banner() -> None:
    """Render persistent simulation prototype notice."""
    st.info(
        "**Software Simulation Prototype** — All electrical readings, occupancy transitions, "
        "protective shutoffs, and energy savings are simulated in software. "
        "No physical sensors or mains switching hardware are connected."
    )


def build_threshold_timeseries_chart(
    df: pd.DataFrame,
    y_col: str,
    title: str,
    y_label: str,
    upper_limit: float | None = None,
    lower_limit: float | None = None,
) -> go.Figure:
    """Build a Plotly line chart with optional upper/lower threshold reference lines."""
    fig = go.Figure()
    if not df.empty:
        fig.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df[y_col],
                mode="lines+markers",
                name=y_label,
                line=dict(width=2, color="#1565c0"),
            )
        )
    if upper_limit is not None:
        fig.add_hline(
            y=upper_limit,
            line_dash="dash",
            line_color="#b71c1c",
            annotation_text=f"Upper Limit ({upper_limit})",
        )
    if lower_limit is not None:
        fig.add_hline(
            y=lower_limit,
            line_dash="dash",
            line_color="#e65100",
            annotation_text=f"Lower Limit ({lower_limit})",
        )
    fig.update_layout(
        title=title,
        xaxis_title="Simulated Time",
        yaxis_title=y_label,
        height=320,
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig
