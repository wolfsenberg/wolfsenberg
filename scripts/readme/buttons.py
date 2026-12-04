"""Link buttons: a hairline frame, bitmap label and a small arrow. Black and white, readable on either theme."""
from __future__ import annotations

from . import pixel as P

BUTTONS = {
    "contact": "CONTACT ME",
    "linkedin": "LINKEDIN",
    "portfolio": "PORTFOLIO",
}
ARROW = ["..####", "....##", "...#.#", "..#..#", ".#....", "#....."]  # north-east arrow, 6x6


def render(label: str) -> str:
    s = 2
    tw = P.text_width(label, s)
    w, h = int(tw + 64), 44
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" shape-rendering="crispEdges">
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="#000000" stroke="#ffffff"/>
<rect x="3.5" y="3.5" width="{w - 7}" height="{h - 7}" fill="none" stroke="#3a3a3a"/>
{P.bitmap_text(label, "#ffffff", s, 20, 15)}
{P.sprite(ARROW, "#ffffff", 2, w - 32, 16)}
</svg>
"""
