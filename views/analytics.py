"""Page 6 — Document Analytics: Database-backed operational metrics, trends, and breakdowns."""

from __future__ import annotations

from datetime import timedelta

import streamlit as st

from components.charts import (
    build_category_distribution_chart,
    build_correction_activity_chart,
    build_duration_chart,
    build_processed_vs_corrected_chart,
    build_status_breakdown_chart,
)
from components.metric_cards import render_metric_card
from database.models import utc_now
from services.analytics_service import (
    compute_dashboard_kpis,
    get_analytics_breakdowns,
    get_processing_trend_df,
)


def render_analytics_page(search_query: str = "") -> None:
    """Render Page 6 — Document Analytics."""
    kpis = compute_dashboard_kpis()

    # Date filter bar
    with st.container(border=True):
        f_col1, f_col2, f_col3 = st.columns([1.4, 1.2, 1.8], vertical_alignment="center")
        with f_col1:
            range_choice = st.selectbox(
                "Reporting Window",
                options=["Last 7 days", "Last 30 days", "Last 90 days", "Custom date range"],
                index=1,
                key="an_range_choice",
            )
        start_dt = None
        end_dt = None
        days: int | None = 30
        now_date = utc_now().date()
        if range_choice == "Last 7 days":
            days = 7
        elif range_choice == "Last 30 days":
            days = 30
        elif range_choice == "Last 90 days":
            days = 90
        else:
            days = None
            with f_col2:
                start_dt = st.date_input("Start Date", value=now_date - timedelta(days=14), key="an_start_dt")
            with f_col3:
                end_dt = st.date_input("End Date", value=now_date, key="an_end_dt")
                if start_dt > end_dt:
                    st.warning("Start Date cannot be after End Date. Adjusting automatically.")
                    start_dt, end_dt = end_dt, start_dt

    # 6 KPI summary tiles
    r1 = st.columns(3)
    with r1[0]:
        render_metric_card("Total Documents", str(kpis["total_documents"]), "file-text", "#E8F2FC", "#267EAD")
    with r1[1]:
        render_metric_card("Pages Processed", str(kpis["pages_processed"]), "files", "#F0F5FA", "#174F75")
    with r1[2]:
        render_metric_card("Successful Jobs", str(kpis["successful_jobs"]), "check-circle", "#E7F7F3", "#15966B")

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    r2 = st.columns(3)
    with r2[0]:
        render_metric_card("Failed Jobs", str(kpis["failed_jobs"]), "x-circle", "#FDECEC", "#D34D4D")
    with r2[1]:
        render_metric_card(
            "Avg. Processing Time",
            f"{kpis['avg_processing_time_sec']:.2f}s",
            "clock",
            "#FEF6E7",
            "#D58A26",
        )
    with r2[2]:
        render_metric_card(
            "Manual Corrections",
            str(kpis["manual_correction_events"]),
            "edit",
            "#E7F7F3",
            "#25A58B",
            subtext=f"{kpis['corrected_documents']} doc(s) edited",
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    breakdowns = get_analytics_breakdowns(days=days, start_date=start_dt, end_date=end_dt)
    trend_df = get_processing_trend_df(days=days or 14, start_date=start_dt, end_date=end_dt)

    if breakdowns["filtered_docs"].empty:
        st.markdown(
            """
            <div class="lekhivra-empty-state">
                <div style="font-size:15px;font-weight:600;color:#172B4D;">No analytics data in the selected window</div>
                <div style="font-size:13px;color:#52657D;margin-top:4px;">
                    Process documents in Workspace or Batch Processing to view real database trends and duration charts.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    c_top1, c_top2 = st.columns(2, gap="medium")
    with c_top1:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading">Document Processing Trend</div>', unsafe_allow_html=True)
            st.plotly_chart(build_processed_vs_corrected_chart(trend_df, height=270), use_container_width=True, config={"displayModeBar": False})

    with c_top2:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading">Category Distribution</div>', unsafe_allow_html=True)
            st.plotly_chart(build_category_distribution_chart(breakdowns["categories"], height=270), use_container_width=True, config={"displayModeBar": False})

    c_mid1, c_mid2 = st.columns(2, gap="medium")
    with c_mid1:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading">Processing Status Breakdown</div>', unsafe_allow_html=True)
            st.plotly_chart(build_status_breakdown_chart(breakdowns["statuses"], height=270), use_container_width=True, config={"displayModeBar": False})

    with c_mid2:
        with st.container(border=True):
            st.markdown('<div class="lekhivra-section-heading">Processing Duration by Document</div>', unsafe_allow_html=True)
            if breakdowns["durations"].empty:
                st.caption("No completed processing timings recorded yet.")
            else:
                st.plotly_chart(build_duration_chart(breakdowns["durations"], height=270), use_container_width=True, config={"displayModeBar": False})

    with st.container(border=True):
        st.markdown('<div class="lekhivra-section-heading">Correction Activity</div>', unsafe_allow_html=True)
        if breakdowns["corrections"].empty:
            st.caption("No manual transcription corrections logged in this period.")
        else:
            st.plotly_chart(build_correction_activity_chart(breakdowns["corrections"], height=250), use_container_width=True, config={"displayModeBar": False})

    st.caption("Note: LEKHIVRA reports observed processing metrics from SQLite records and does not fabricate OCR accuracy without ground-truth evaluation text.")
