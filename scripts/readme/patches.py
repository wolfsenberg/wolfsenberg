"""Sheet 4: mission patches. Each achievement is an embroidered patch; the ring's thread is the tier."""
from __future__ import annotations

from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, sheet

THREAD = ["#c07a4a", "#c5cbe0", "#ffd66b"]  # bronze, silver, gold
FIELD = "#172041"


def patches(s: dict):
    d, t = s["data"], s["data"]["totals"]
    return [  # (icon, name, unit, value, tiers)
        ("commits", "ember", "commits", t["commits"] + t["private"], [100, 500, 2000]),
        ("prs", "blade", "pull requests", t["prs"], [10, 75, 250]),
        ("issues", "ladybug", "issues", t["issues"], [10, 50, 200]),
        ("langs", "babel", "languages", s["n_langs"], [4, 8, 14]),
        ("repos", "keep", "repositories", d["repos"], [10, 30, 75]),
        ("stars", "starshard", "stars", d["stars"], [5, 50, 250]),
        ("followers", "pawprint", "followers", d["followers"], [10, 50, 200]),
        ("streak", "almanac", "day streak", s["best_streak"], [7, 30, 100]),
        ("bestday", "overclock", "in one day", s["best_day"], [10, 25, 50]),
        ("weekend", "moonlight", "on weekends", s["weekend"], [25, 100, 300]),
    ]


def _patch(i, cx, cy, icon, name, unit, v, th, T):
    r, rr = 58, 52.5
    tier = sum(1 for q in th if v >= q)
    top_id, bot_id = f"t{i}", f"b{i}"
    paths = (f'<path id="{top_id}" d="M{cx - rr},{cy} A{rr},{rr} 0 0 1 {cx + rr},{cy}" fill="none"/>'
             f'<path id="{bot_id}" d="M{cx - rr},{cy} A{rr},{rr} 0 0 0 {cx + rr},{cy}" fill="none"/>')
    nxt = th[tier] if tier < 3 else None
    if tier:
        metal = THREAD[tier - 1]
        body = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{metal}"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{r - 11}" fill="{FIELD}"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{r - 13}" fill="none" stroke="{metal}" stroke-width="1" stroke-dasharray="2 3" opacity=".7"/>'
                f'<ellipse cx="{cx}" cy="{cy + 4}" rx="38" ry="12" transform="rotate(-22 {cx} {cy + 4})" fill="none" stroke="#ffffff" stroke-opacity=".28"/>'
                + "".join(f'<rect x="{cx + dx}" y="{cy + dy}" width="2" height="2" fill="#fff" opacity=".7"/>' for dx, dy in [(-30, -14), (24, -26), (30, 10), (-20, 26)]))
        ink, sub = FIELD, FIELD
        label_top, label_bot = name.upper(), f"{v:,} {unit}".upper()
        icon_svg = P.sprite(P.ICONS[icon], P.ICON_PAL, 4, cx - 24, cy - 24)
    else:
        body = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{T["dim"]}" stroke-dasharray="6 5"/>'
        ink, sub = T["dim"], T["dim"]
        label_top, label_bot = "NOT YET EARNED", f"{v:,} OF {th[0]:,} {unit}".upper()
        icon_svg = P.sprite(P.ICONS[icon], T["faint"], 4, cx - 24, cy - 24)
    text = (f'<text font-size="10" font-weight="700" letter-spacing="1.5" fill="{ink}" dy="3.5"><textPath xlink:href="#{top_id}" startOffset="50%" text-anchor="middle">{escape(label_top)}</textPath></text>'
            f'<text font-size="9" font-weight="700" letter-spacing="1" fill="{sub}" dy="3.5"><textPath xlink:href="#{bot_id}" startOffset="50%" text-anchor="middle">{escape(label_bot)}</textPath></text>')
    hint = f"next thread at {nxt:,}" if nxt else "gold thread, complete"
    return (f'<g shape-rendering="geometricPrecision">{paths}{body}{text}</g>{icon_svg}'
            f'<text x="{cx}" y="{cy + r + 22}" font-size="11" fill="{T["dim"]}" text-anchor="middle">{hint}</text>')


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    ps = patches(s)
    earned = sum(1 for *_, v, th in ps if v >= th[0])
    gold = sum(1 for *_, v, th in ps if v >= th[2])
    out = [f'<text x="32" y="84" font-size="13" fill="{T["dim"]}"><tspan fill="{T["fg"]}">{earned} of {len(ps)}</tspan> patches earned, {gold} in gold thread. '
           f'the ring\'s thread is the tier: bronze, silver, gold.</text>']
    for i, (icon, name, unit, v, th) in enumerate(ps):
        row, col = divmod(i, 5)
        out.append(_patch(i, 110 + col * 195, 180 + row * 172, icon, name, unit, v, th, T))
    return sheet(1000, 450, theme, 4, "mission patches", s["sync"], "".join(out))
