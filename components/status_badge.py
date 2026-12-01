"""Accessible status and category badges (never communicating state by colour alone)."""

from __future__ import annotations

STATUS_STYLES = {
    "Completed": {"bg": "#E7F7F3", "fg": "#15966B", "dot": "#15966B", "prefix": "✓"},
    "Completed with warnings": {"bg": "#FEF6E7", "fg": "#B87216", "dot": "#D58A26", "prefix": "!"},
    "Processing": {"bg": "#E8F2FC", "fg": "#174F75", "dot": "#337CC2", "prefix": "●"},
    "Preparing document": {"bg": "#E8F2FC", "fg": "#174F75", "dot": "#337CC2", "prefix": "●"},
    "Queued": {"bg": "#F0F5FA", "fg": "#52657D", "dot": "#8292A6", "prefix": "○"},
    "Waiting": {"bg": "#F0F5FA", "fg": "#52657D", "dot": "#8292A6", "prefix": "○"},
    "Failed": {"bg": "#FDECEC", "fg": "#C03939", "dot": "#D34D4D", "prefix": "×"},
}

CATEGORY_STYLES = {
    "Academic Notes": {"bg": "#E8F2FC", "fg": "#174F75", "border": "#CFE2F5"},
    "Forms": {"bg": "#F0F5FA", "fg": "#337CC2", "border": "#D9E6F2"},
    "Meeting Notes": {"bg": "#E7F7F3", "fg": "#15966B", "border": "#C5EAE0"},
    "Reports": {"bg": "#FEF6E7", "fg": "#B87216", "border": "#F5DFBA"},
    "Letters": {"bg": "#F2F7FD", "fg": "#267EAD", "border": "#D4E5F7"},
    "Receipts": {"bg": "#F0F5FA", "fg": "#52657D", "border": "#DFE8F1"},
    "General": {"bg": "#F0F5FA", "fg": "#52657D", "border": "#DFE8F1"},
}


def render_status_badge_html(status: str) -> str:
    """Return an accessible HTML status indicator with dot, symbol, and label."""
    style = STATUS_STYLES.get(status, STATUS_STYLES["Waiting"])
    return (
        f'<span class="lekhivra-badge" style="background-color: {style["bg"]}; color: {style["fg"]};" '
        f'aria-label="Status: {status}">'
        f'<span class="lekhivra-badge-dot" style="background-color: {style["dot"]};"></span>'
        f'{status}</span>'
    )


def render_category_badge_html(category: str) -> str:
    """Return a muted pale category pill."""
    style = CATEGORY_STYLES.get(category, CATEGORY_STYLES["General"])
    return (
        f'<span class="lekhivra-cat-badge" '
        f'style="background-color: {style["bg"]}; color: {style["fg"]}; border-color: {style["border"]};">'
        f'{category}</span>'
    )
