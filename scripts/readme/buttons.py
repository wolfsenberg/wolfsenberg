"""8-bit link buttons with the bitmap font, instead of shields.io badges."""
from __future__ import annotations

from . import pixel as P

BUTTONS = {
    "contact": ("LET'S TALK", "#226448", "#7ee0a8", "#153f2e"),
    "linkedin": ("LINKEDIN", "#3d5fd6", "#6f9bff", "#1f3a96"),
    "portfolio": ("PORTFOLIO", "#c62828", "#ff6b6b", "#7a1616"),
}


def render(label: str, face: str, light: str, dark: str) -> str:
    s = 2
    tw = P.text_width(label, s)
    w, h = int(tw + 44), 40
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" shape-rendering="crispEdges">
<rect x="4" y="0" width="{w-8}" height="{h}" fill="#141726"/><rect x="0" y="4" width="{w}" height="{h-8}" fill="#141726"/>
<rect x="4" y="4" width="{w-8}" height="{h-8}" fill="{face}"/>
<rect x="4" y="4" width="{w-8}" height="4" fill="{light}"/><rect x="4" y="4" width="4" height="{h-8}" fill="{light}"/>
<rect x="4" y="{h-8}" width="{w-8}" height="4" fill="{dark}"/><rect x="{w-8}" y="4" width="4" height="{h-8}" fill="{dark}"/>
{P.bitmap_text(label, dark, s, w/2 + 2, 15, "middle")}{P.bitmap_text(label, "#ffffff", s, w/2, 13, "middle")}
</svg>
"""
