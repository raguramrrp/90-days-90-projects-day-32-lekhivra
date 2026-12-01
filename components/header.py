"""Compact white top header bar with breadcrumb, global search, notifications, and profile."""

from __future__ import annotations

import streamlit as st

from components.icons import svg_icon
from database.repository import (
    count_unread_notifications,
    get_all_settings,
    list_notifications,
    mark_all_notifications_read,
)


def render_top_header(page_title: str, page_subtitle: str = "") -> str:
    """
    Render the shared top header across all LEKHIVRA pages.

    Returns the active global search query string.
    """
    settings = get_all_settings()
    user_name = settings.get("user_name", "Raguram")
    user_initials = settings.get("user_initials", "RG")[:2].upper()
    user_role = settings.get("user_role", "AI/DS Researcher")
    unread_count = count_unread_notifications()

    with st.container():
        col_left, col_search, col_right = st.columns([2.2, 2.3, 1.4], vertical_alignment="center")

        with col_left:
            st.markdown(
                f"""
                <div style="padding: 2px 0;">
                    <div class="lekhivra-breadcrumb">LEKHIVRA / {page_title}</div>
                    <div class="lekhivra-page-title">{page_title}</div>
                    {f'<div class="lekhivra-page-subtitle">{page_subtitle}</div>' if page_subtitle else ''}
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_search:
            if "global_search_query" not in st.session_state:
                st.session_state.global_search_query = ""
            search_val = st.text_input(
                "Search documents",
                value=st.session_state.global_search_query,
                placeholder="Search documents by name, category, or text...",
                label_visibility="collapsed",
                key="header_global_search_input",
            )
            if search_val != st.session_state.global_search_query:
                st.session_state.global_search_query = search_val

        with col_right:
            r_col1, r_col2 = st.columns([1.05, 1.35], vertical_alignment="center")
            with r_col1:
                bell_label = f"Alerts ({unread_count})" if unread_count > 0 else "Alerts"
                with st.popover(bell_label, use_container_width=True):
                    st.markdown("**Recent Notifications**")
                    notifications = list_notifications(limit=10)
                    if not notifications:
                        st.caption("No notifications yet. Events appear here as you upload and process documents.")
                    else:
                        if unread_count > 0:
                            if st.button("Mark all as read", key="hdr_mark_read", use_container_width=True):
                                mark_all_notifications_read()
                                st.rerun()
                        for n in notifications:
                            ts = n.created_at.strftime("%b %d, %H:%M") if n.created_at else ""
                            dot_color = {
                                "success": "#15966B",
                                "warning": "#D58A26",
                                "error": "#D34D4D",
                            }.get(n.level, "#337CC2")
                            st.markdown(
                                f"""
                                <div style="border-bottom: 1px solid #DFE8F1; padding: 6px 0;">
                                    <div style="font-size: 12.5px; font-weight: 600; color: #172B4D;">
                                        <span style="display:inline-block;width:7px;height:7px;border-radius:50%;background:{dot_color};margin-right:6px;"></span>
                                        {n.title}
                                    </div>
                                    <div style="font-size: 12px; color: #52657D; margin-top: 2px;">{n.message}</div>
                                    <div style="font-size: 11px; color: #8292A6; margin-top: 2px;">{ts}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

            with r_col2:
                with st.popover(f"{user_initials}  {user_name.split()[0]}", use_container_width=True):
                    st.markdown(
                        f"""
                        <div style="padding-bottom: 8px; border-bottom: 1px solid #DFE8F1; margin-bottom: 8px;">
                            <div style="font-size: 13.5px; font-weight: 600; color: #172B4D;">{user_name}</div>
                            <div style="font-size: 12px; color: #52657D;">{user_role}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Open Settings", key="hdr_go_settings", use_container_width=True):
                        st.session_state.active_page = "Settings"
                        st.rerun()
                    if st.button("View Archive", key="hdr_go_archive", use_container_width=True):
                        st.session_state.active_page = "Archive"
                        st.rerun()

    st.markdown('<div style="border-bottom: 1px solid #DFE8F1; margin: 2px 0 14px 0;"></div>', unsafe_allow_html=True)
    return st.session_state.global_search_query
