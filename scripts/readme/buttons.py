"""8-bit link buttons with the bitmap font. Black face, white ink and a white rule, so they hold on either theme."""
from __future__ import annotations

from . import pixel as P

BUTTONS = {
    "contact": "EMAIL",
    "linkedin": "LINKEDIN",
    "portfolio": "PORTFOLIO",
}


def render(label: str) -> str:
    s = 2
    tw = P.text_width(label, s)
    w, h = int(tw + 52), 40
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" shape-rendering="crispEdges">
<rect x="4" y="0" width="{w-8}" height="{h}" fill="#ffffff"/><rect x="0" y="4" width="{w}" height="{h-8}" fill="#ffffff"/>
<rect x="4" y="2" width="{w-8}" height="{h-4}" fill="#000000"/><rect x="2" y="4" width="{w-4}" height="{h-8}" fill="#000000"/>
<rect x="6" y="6" width="{w-12}" height="1" fill="#5c5c5c"/>
<rect x="12" y="17" width="6" height="6" fill="#ffffff"/>
{P.bitmap_text(label, "#ffffff", s, w/2 + 6, 13, "middle")}
</svg>
"""
