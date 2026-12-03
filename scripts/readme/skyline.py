"""nightshift: the contribution graph as a city. One building per week, one window per day, and a spider on patrol."""
from __future__ import annotations

import math
import random

from . import pixel as P
from .frame import THEMES, pane

W, H = 1000, 340
GROUND = 300
BW, GAP = 14, 4
X0 = (W - 52 * (BW + GAP) + GAP) / 2
WIN_H, WIN_STEP = 5, 8  # window height and floor pitch


def _levels(weeks):
    vals = sorted(v for col in weeks for v in col if v)
    if not vals:
        return [1, 2, 3]
    q = lambda f: vals[min(len(vals) - 1, int(len(vals) * f))]
    return [q(.25), q(.5), q(.75)]


def _roofs(weeks):
    tot = [sum(v or 0 for v in col) for col in weeks]
    top = max(tot) or 1
    return [GROUND - 7 * WIN_STEP - 14 - round(min(1, t / top) ** .7 * 150) for t in tot], tot


def _swing(roofs):
    """Spider route: hop rooftop to rooftop, each hop hanging from a web anchored above the tallest roof between."""
    rnd = random.Random(5)
    pts, anchors = [], []
    i = 0
    cx = lambda k: X0 + k * (BW + GAP) + BW / 2
    while i < 51:
        j = min(51, i + rnd.randint(4, 7))
        sx, sy = cx(i), roofs[i] - 6
        ex, ey = cx(j), roofs[j] - 6
        high = min(roofs[i:j + 1])
        ax, ay = (sx + ex) / 2, max(44, high - 70)
        for k in range(14):
            t = k / 13
            x = sx + (ex - sx) * t
            y = sy + (ey - sy) * t - (14 + (sy + ey) / 2 - high) * math.sin(math.pi * t) - 10 * math.sin(math.pi * t)
            pts.append((x, min(y, high - 10) if 0 < k < 13 else y))
            anchors.append((ax, ay))
        pts.append((ex, ey))  # pause on the roof
        anchors.append((ex, ey))
        i = j
    return pts, anchors


def render(s: dict, theme: str) -> str:
    T = THEMES["dark"]  # the city is always at night, whatever the page theme
    weeks = s["weeks"]
    lv = _levels(weeks)
    roofs, totals = _roofs(weeks)
    lit = ["#3a3f5f", "#8a6a2e", "#c9952f", "#ffc94a", "#ffeab0"]
    rnd = random.Random(9)
    out = []

    # sky
    out.append(f'<rect y="36" width="{W}" height="{GROUND - 36}" fill="url(#sky)"/>')
    for _ in range(46):
        x, y = rnd.uniform(10, W - 10), rnd.uniform(44, 150)
        dur = rnd.uniform(2, 5)
        out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="2" height="2" fill="#dfe3f5"><animate attributeName="opacity" values="1;.2;1" dur="{dur:.1f}s" '
                   f'begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></rect>')
    out.append(P.sprite(P.MOON, {"#": "#c9cde0", "Y": "#eef0f7", "g": "#b3b9d1"}, 4, W - 92, 52))

    # buildings
    best = max(range(52), key=lambda k: totals[k])
    for k, col in enumerate(weeks):
        x = X0 + k * (BW + GAP)
        top = roofs[k]
        out.append(f'<rect x="{x:.0f}" y="{top}" width="{BW}" height="{GROUND - top}" fill="#1b1f36"/>')
        out.append(f'<rect x="{x:.0f}" y="{top}" width="{BW}" height="2" fill="#2b3152"/>')
        # upper floors: unlit, a texture that grows with the week
        for fy in range(top + 6, GROUND - 7 * WIN_STEP - 4, WIN_STEP):
            out.append(f'<rect x="{x + 3:.0f}" y="{fy}" width="3" height="3" fill="#262b47"/><rect x="{x + 8:.0f}" y="{fy}" width="3" height="3" fill="#262b47"/>')
        for d, v in enumerate(col):  # Sunday on top, like GitHub's graph
            if v is None:
                continue
            wy = GROUND - (7 - d) * WIN_STEP - 2
            level = 0 if v == 0 else 1 + sum(v > q for q in lv)
            today = k == 51 and (d == 6 or col[d + 1] is None)
            blink = (f'<animate attributeName="fill" values="{lit[level]};#ff8fb1" dur="1s" calcMode="discrete" repeatCount="indefinite"/>' if today else "")
            out.append(f'<rect x="{x + 2:.0f}" y="{wy}" width="{BW - 4}" height="{WIN_H}" fill="{lit[level]}">{blink}</rect>')
        if k == best:  # the busiest week gets an antenna with a warning light
            ax = x + BW / 2 - 1
            out.append(f'<rect x="{ax:.0f}" y="{top - 18}" width="2" height="18" fill="#3a3f5f"/>'
                       f'<rect x="{ax - 1:.0f}" y="{top - 22}" width="4" height="4" fill="#e23b3b"><animate attributeName="opacity" values="1;0" dur="1.4s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    out.append(f'<rect y="{GROUND}" width="{W}" height="{H - GROUND}" fill="#0f1220"/>')
    out.append(f'<rect y="{GROUND}" width="{W}" height="2" fill="#2b3152"/>')

    # spider + web
    pts, anchors = _swing(roofs)
    dur = len(pts) * .16
    sx = ";".join(f"{x:.0f}" for x, _ in pts)
    sy = ";".join(f"{y:.0f}" for _, y in pts)
    ax = ";".join(f"{x:.0f}" for x, _ in anchors)
    ay = ";".join(f"{y:.0f}" for _, y in anchors)
    out.append(f'<line stroke="#c9cde0" stroke-width="1.5" opacity=".8">'
               f'<animate attributeName="x1" values="{ax}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
               f'<animate attributeName="y1" values="{ay}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
               f'<animate attributeName="x2" values="{sx}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
               f'<animate attributeName="y2" values="{sy}" dur="{dur:.1f}s" repeatCount="indefinite"/></line>')
    trans = ";".join(f"{x - 13.5:.0f} {y - 12:.0f}" for x, y in pts)
    out.append(f'<g>{P.sprite(P.SPIDER, P.SPIDER_PAL, 3, 0, 0)}'
               f'<animateTransform attributeName="transform" type="translate" values="{trans}" dur="{dur:.1f}s" repeatCount="indefinite"/></g>')

    # caption
    lit_days = sum(1 for col in weeks for v in col if v)
    out.append(f'<text x="20" y="{GROUND + 26}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">'
               f'<tspan fill="{T["fg"]}">{lit_days}</tspan> lit windows in 52 weeks. each building is a week, each window a day.</text>')
    out.append(f'<text x="{W - 20}" y="{GROUND + 26}" font-size="12.5" fill="{T["dim"]}" text-anchor="end">'
               f'busiest week <tspan fill="{T["fg"]}">{totals[best]}</tspan>   best day <tspan fill="{T["fg"]}">{s["best_day"]}</tspan></text>')
    defs = '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f1222"/><stop offset="1" stop-color="#252b52"/></linearGradient>'
    return pane(W, H, theme, [("1", "agent", False), ("2", "embi", False), ("3", "nightshift", True)], "".join(out), defs)
