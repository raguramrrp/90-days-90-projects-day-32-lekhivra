"""Plotly charts adhering strictly to LEKHIVRA colour tokens (no purple, no gradients)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go


def _apply_base_layout(fig: go.Figure, height: int = 270) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=14, r=14, t=24, b=24),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Noto Sans Tamil, sans-serif", size=12, color="#52657D"),
        xaxis=dict(
            showgrid=False,
            linecolor="#DFE8F1",
            tickfont=dict(color="#52657D", size=11),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="#EEF3F8",
            zeroline=False,
            tickfont=dict(color="#52657D", size=11),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=12, color="#172B4D"),
        ),
    )
    return fig


def build_processed_vs_corrected_chart(df: pd.DataFrame, height: int = 265) -> go.Figure:
    """Grouped bar chart of Processed vs Corrected documents over time."""
    fig = go.Figure()
    if df.empty:
        return _apply_base_layout(fig, height=height)

    fig.add_trace(
        go.Bar(
            name="Processed",
            x=df["date_str"],
            y=df["processed"],
            marker_color="#267EAD",
            marker_line_width=0,
            hovertemplate="%{x}<br>Processed: %{y}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Corrected",
            x=df["date_str"],
            y=df["corrected"],
            marker_color="#25A58B",
            marker_line_width=0,
            hovertemplate="%{x}<br>Corrected: %{y}<extra></extra>",
        )
    )
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.12)
    return _apply_base_layout(fig, height=height)


def build_category_distribution_chart(cat_df: pd.DataFrame, height: int = 260) -> go.Figure:
    """Horizontal bar chart of document count by category."""
    fig = go.Figure()
    if cat_df.empty:
        return _apply_base_layout(fig, height=height)

    ordered = cat_df.sort_values("count", ascending=True)
    fig.add_trace(
        go.Bar(
            x=ordered["count"],
            y=ordered["category"],
            orientation="h",
            marker_color="#174F75",
            hovertemplate="%{y}: %{x} document(s)<extra></extra>",
        )
    )
    fig.update_layout(showlegend=False)
    fig.update_xaxes(showgrid=True, gridcolor="#EEF3F8")
    fig.update_yaxes(showgrid=False)
    return _apply_base_layout(fig, height=height)


def build_status_breakdown_chart(status_df: pd.DataFrame, height: int = 260) -> go.Figure:
    """Clean donut chart of processing statuses using LEKHIVRA status palette."""
    fig = go.Figure()
    if status_df.empty:
        return _apply_base_layout(fig, height=height)

    color_map = {
        "Completed": "#15966B",
        "Completed with warnings": "#D58A26",
        "Processing": "#337CC2",
        "Waiting": "#8292A6",
        "Failed": "#D34D4D",
    }
    colors = [color_map.get(s, "#267EAD") for s in status_df["status"]]
    fig.add_trace(
        go.Pie(
            labels=status_df["status"],
            values=status_df["count"],
            hole=0.56,
            marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
            textinfo="label+value",
            textfont=dict(size=12, color="#172B4D"),
            hovertemplate="%{label}: %{value} (%{percent})<extra></extra>",
        )
    )
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=16, b=16),
        paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, Noto Sans Tamil, sans-serif", size=12, color="#172B4D"),
        showlegend=True,
        legend=dict(orientation="h", y=-0.08),
    )
    return fig


def build_duration_chart(dur_df: pd.DataFrame, height: int = 260) -> go.Figure:
    """Bar chart of OCR processing duration (seconds) per document."""
    fig = go.Figure()
    if dur_df.empty:
        return _apply_base_layout(fig, height=height)

    trimmed = dur_df.head(15).copy()
    trimmed["short_name"] = trimmed["filename"].apply(lambda s: s[:18] + "..." if len(s) > 20 else s)
    fig.add_trace(
        go.Bar(
            x=trimmed["short_name"],
            y=trimmed["processing_time_sec"],
            marker_color="#337CC2",
            hovertemplate="%{x}<br>Duration: %{y:.2f}s<extra></extra>",
        )
    )
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title_text="Seconds")
    return _apply_base_layout(fig, height=height)


def build_correction_activity_chart(corr_df: pd.DataFrame, height: int = 260) -> go.Figure:
    """Line + marker chart of manual transcription correction edits over time."""
    fig = go.Figure()
    if corr_df.empty:
        return _apply_base_layout(fig, height=height)

    fig.add_trace(
        go.Scatter(
            x=corr_df["date_str"],
            y=corr_df["edits"],
            mode="lines+markers",
            line=dict(color="#25A58B", width=2.5),
            marker=dict(color="#174F75", size=7),
            hovertemplate="%{x}<br>Edits: %{y}<extra></extra>",
        )
    )
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title_text="Corrections")
    return _apply_base_layout(fig, height=height)
