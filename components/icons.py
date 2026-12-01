"""Minimal Lucide-style SVG icons and brand illustrations for LEKHIVRA (zero emojis)."""

from __future__ import annotations

from pathlib import Path

from config.settings import ASSETS_DIR


def load_brand_logo_svg() -> str:
    """Load the LEKHIVRA feather-and-document SVG mark."""
    logo_path = Path(ASSETS_DIR) / "logo.svg"
    if logo_path.exists():
        return logo_path.read_text(encoding="utf-8")
    return ""


def svg_icon(name: str, color: str = "#174F75", size: int = 18) -> str:
    """Return a clean Lucide-style inline SVG icon."""
    icons = {
        "home": '<path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1V9.5z"/>',
        "scan": '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><line x1="7" y1="12" x2="17" y2="12"/>',
        "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 1 1 3 3L7 19l-4 1 1-4Z"/>',
        "folder": '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
        "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
        "bar-chart": '<line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/>',
        "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.78 1 1.51 1H21a2 2 0 0 1 0 4h-.09c-.73 0-1.25.4-1.51 1z"/>',
        "file-text": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
        "files": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
        "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
        "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
        "shield-check": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
        "lock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
        "lightbulb": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
        "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
        "x-circle": '<circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>',
        "bell": '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
        "zoom-in": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/>',
        "zoom-out": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/>',
        "rotate-ccw": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
        "rotate-cw": '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
    }
    body = icons.get(name, icons["file-text"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def welcome_banner_illustration_svg() -> str:
    """Subtle clean document-to-digital SVG illustration for the Overview welcome banner."""
    return """
<svg xmlns="http://www.w3.org/2000/svg" width="235" height="108" viewBox="0 0 235 108" fill="none">
  <!-- Handwritten notepad -->
  <g transform="rotate(-6 52 54)">
    <rect x="14" y="10" width="76" height="88" rx="6" fill="#FFFFFF" stroke="#B9CDE0" stroke-width="1.5"/>
    <line x1="22" y1="30" x2="82" y2="30" stroke="#E4EEF7" stroke-width="1.2"/>
    <line x1="22" y1="45" x2="82" y2="45" stroke="#E4EEF7" stroke-width="1.2"/>
    <line x1="22" y1="60" x2="82" y2="60" stroke="#E4EEF7" stroke-width="1.2"/>
    <line x1="22" y1="75" x2="82" y2="75" stroke="#E4EEF7" stroke-width="1.2"/>
    <text x="24" y="39" fill="#174F75" font-size="9.5" font-style="italic" font-family="Georgia, serif">Knowledge</text>
    <text x="29" y="54" fill="#267EAD" font-size="9" font-style="italic" font-family="Georgia, serif">in every</text>
    <text x="21" y="69" fill="#174F75" font-size="9" font-style="italic" font-family="Georgia, serif">handwriting...</text>
  </g>
  <!-- Conversion arrow -->
  <path d="M102 44C116 34 128 34 140 43" stroke="#174F75" stroke-width="2" stroke-linecap="round"/>
  <polyline points="134 38 141 44 134 48" fill="none" stroke="#174F75" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <!-- Digitized document card -->
  <g transform="rotate(5 182 54)">
    <rect x="148" y="12" width="72" height="84" rx="7" fill="#FFFFFF" stroke="#B9CDE0" stroke-width="1.5"/>
    <rect x="159" y="25" width="38" height="5" rx="2.5" fill="#174F75" fill-opacity="0.8"/>
    <rect x="159" y="36" width="50" height="4" rx="2" fill="#8292A6" fill-opacity="0.45"/>
    <rect x="159" y="45" width="44" height="4" rx="2" fill="#8292A6" fill-opacity="0.45"/>
    <rect x="159" y="54" width="48" height="4" rx="2" fill="#8292A6" fill-opacity="0.45"/>
    <rect x="159" y="63" width="32" height="4" rx="2" fill="#8292A6" fill-opacity="0.45"/>
    <circle cx="206" cy="80" r="11" fill="#25A58B"/>
    <polyline points="201 80 205 84 212 76" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
</svg>
"""
