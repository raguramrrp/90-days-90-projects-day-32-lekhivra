"""Compact white top header bar matching Day 31 / LEKHIVRA layout (search + alerts + profile)."""

from __future__ import annotations

import streamlit as st

from database.repository import (
    count_unread_notifications,
    get_all_settings,
    list_notifications,
    mark_all_notifications_read,
)


def render_top_header(page_title: str = "", page_subtitle: str = "") -> str:
    """
    Render the shared compact top header across all LEKHIVRA pages.

    Contains global document search on the left and alerts/profile controls on the right,
    without redundant breadcrumb or description blocks.
    Returns the active global search query string.
    """
    settings = get_all_settings()
    user_name = settings.get("user_name", "Raguram")
    user_initials = settings.get("user_initials", "RG")[:2].upper()
    user_role = settings.get("user_role", "AI/DS Researcher")
    unread_count = count_unread_notifications()

    col_search, col_spacer, col_alerts, col_profile = st.columns(
        [3.8, 0.8, 1.05, 1.25],
        vertical_alignment="center",
    )

    with col_search:
        if "global_search_query" not in st.session_state:
            st.session_state.global_search_query = ""
        search_val = st.text_input(
            "Search documents",
            value=st.session_state.global_search_query,
            placeholder="Search documents...",
            label_visibility="collapsed",
            key="header_global_search_input",
        )
        if search_val != st.session_state.global_search_query:
            st.session_state.global_search_query = search_val

    with col_alerts:
        bell_label = f"Alerts ({unread_count})" if unread_count > 0 else "Alerts"
        with st.popover(bell_label, use_container_width=True):
            st.markdown("**Recent Notifications**")
            notifications = list_notifications(limit=10)
            if not notifications:
                st.caption("No notifications yet. Events appear here as you upload and process documents.")
            else:
                if unread_count > 0:
                    st.button(
                        "Mark all as read",
                        key="hdr_mark_read",
                        on_click=mark_all_notifications_read,
                        use_container_width=True,
                    )
                for n in notifications:
                    ts = n.created_at.strftime("%b %d, %H:%M") if n.created_at else ""
                    dot_color = {
                        "success": "#15966B",
                        "warning": "#D58A26",
                        "error": "#D34D4D",
                    }.get(n.level, "#337CC2")
                    st.markdown(
                        f'<div style="border-bottom:1px solid #DFE8F1;padding:6px 0;">'
                        f'<div style="font-size:12.5px;font-weight:600;color:#172B4D;">'
                        f'<span style="display:inline-block;width:7px;height:7px;border-radius:50%;background:{dot_color};margin-right:6px;"></span>'
                        f'{n.title}</div>'
                        f'<div style="font-size:12px;color:#52657D;margin-top:2px;">{n.message}</div>'
                        f'<div style="font-size:11px;color:#8292A6;margin-top:2px;">{ts}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    with col_profile:
        with st.popover(f"{user_initials}  {user_name.split()[0]}", use_container_width=True):
            st.markdown(
                f'<div style="padding-bottom:8px;border-bottom:1px solid #DFE8F1;margin-bottom:8px;">'
                f'<div style="font-size:13.5px;font-weight:600;color:#172B4D;">{user_name}</div>'
                f'<div style="font-size:12px;color:#52657D;">{user_role}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.button(
                "Open Settings",
                key="hdr_go_settings",
                on_click=lambda: st.session_state.__setitem__("active_page", "Settings"),
                use_container_width=True,
            )
            st.button(
                "View Archive",
                key="hdr_go_archive",
                on_click=lambda: st.session_state.__setitem__("active_page", "Archive"),
                use_container_width=True,
            )

    st.markdown('<div style="margin-bottom:8px;"></div>', unsafe_allow_html=True)
    return st.session_state.global_search_query
