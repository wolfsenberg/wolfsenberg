"""Inventory hotbar: ten items earned from GitHub stats, each with bronze / silver / gold tiers."""
from __future__ import annotations

from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, pane

METAL = {"dark": ["#c07a4a", "#b8c0d8", "#ffd66b"], "light": ["#a5582a", "#6e7794", "#a87400"]}


def items(s: dict):
    d, t = s["data"], s["data"]["totals"]
    return [  # (icon, name, what it counts, value, tiers)
        ("commits", "ember", "commits", t["commits"] + t["private"], [100, 500, 2000]),
        ("prs", "blade", "pull requests", t["prs"], [10, 75, 250]),
        ("issues", "ladybug", "issues opened", t["issues"], [10, 50, 200]),
        ("langs", "babel", "languages", s["n_langs"], [4, 8, 14]),
        ("repos", "keep", "repositories", d["repos"], [10, 30, 75]),
        ("stars", "starshard", "stars earned", d["stars"], [5, 50, 250]),
        ("followers", "pawprint", "followers", d["followers"], [10, 50, 200]),
        ("streak", "almanac", "best streak", s["best_streak"], [7, 30, 100]),
        ("bestday", "overclock", "best day", s["best_day"], [10, 25, 50]),
        ("weekend", "moonlight", "weekend work", s["weekend"], [25, 100, 300]),
    ]


def _star(x, y, color):
    return P.sprite([".#.", "###", "#.#"], color, 2, x, y)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    metal = METAL[theme]
    its = items(s)
    slot, gap = 84, 10
    x0 = (1000 - (10 * slot + 9 * gap)) / 2
    y0 = 74
    out = []
    got = sum(1 for *_, v, th in its if v >= th[0])
    out.append(f'<text x="{x0}" y="60" font-size="13.5" fill="{T["pink"]}">❯ <tspan fill="{T["fg"]}">inventory</tspan>'
               f'<tspan fill="{T["dim"]}">   {got} of {len(its)} items found, {sum(1 for *_, v, th in its if v >= th[2])} at gold</tspan></text>')
    for k, (icon, name, what, v, th) in enumerate(its):
        x = x0 + k * (slot + gap)
        tier = sum(1 for q in th if v >= q)
        # bevelled 8-bit slot: light edge top-left, dark edge bottom-right
        out.append(f'<rect x="{x:.0f}" y="{y0}" width="{slot}" height="{slot}" fill="{T["bar"]}"/>'
                   f'<rect x="{x:.0f}" y="{y0}" width="{slot}" height="3" fill="{T["tab"]}"/><rect x="{x:.0f}" y="{y0}" width="3" height="{slot}" fill="{T["tab"]}"/>'
                   f'<rect x="{x:.0f}" y="{y0 + slot - 3}" width="{slot}" height="3" fill="{T["faint"]}"/><rect x="{x + slot - 3:.0f}" y="{y0}" width="3" height="{slot}" fill="{T["faint"]}"/>')
        if tier:
            out.append(f'<rect x="{x - 2:.0f}" y="{y0 - 2}" width="{slot + 4}" height="{slot + 4}" fill="none" stroke="{metal[tier - 1]}" stroke-width="2"/>')
        pal = P.ICON_PAL if tier else T["faint"]
        out.append(P.sprite(P.ICONS[icon], pal, 5, x + slot / 2 - 30, y0 + 10))
        for j in range(3):
            out.append(_star(x + slot / 2 - 13 + j * 9, y0 + slot - 12, metal[j] if j < tier else T["faint"]))
        out.append(f'<text x="{x + slot/2:.0f}" y="{y0 + slot + 22}" font-size="12.5" fill="{T["fg"] if tier else T["dim"]}" text-anchor="middle">{escape(name if tier else "???")}</text>')
        nxt = th[tier] if tier < 3 else None
        out.append(f'<text x="{x + slot/2:.0f}" y="{y0 + slot + 39}" font-size="10.5" fill="{T["dim"]}" text-anchor="middle">{f"{v:,}/{nxt:,}" if nxt else f"{v:,} max"}</text>')
        out.append(f'<text x="{x + slot/2:.0f}" y="{y0 + slot + 54}" font-size="10.5" fill="{T["faint"] if theme == "dark" else T["dim"]}" text-anchor="middle">{escape(what)}</text>')
    return pane(1000, 244, theme, [("4", "inventory", True)], "".join(out))
