"""Sheet 3: flight log. Mission elapsed time, the mission profile through embi's stages, and the culture plate."""
from __future__ import annotations

import datetime as dt

from . import pixel as P
from .data import STAGES
from .frame import THEMES, sheet

W, H = 1000, 590
GLOW = ["#ffcf7a", "#ffb547", "#ff8a2a", "#ff5f1f"]  # dim to hot, like something alive in the well


def _f(sparks: int) -> float:
    """Sparks -> 0..1 along the profile, with the five stages evenly spaced."""
    th = [need for _, need in STAGES]
    if sparks >= th[-1]:
        return 1.0
    k = max(i for i, t in enumerate(th) if sparks >= t)
    return (k + (sparks - th[k]) / (th[k + 1] - th[k])) / 4


def _pt(f: float) -> tuple[float, float]:
    return 80 + 820 * f, 330 - 150 * (1 - (1 - f) ** 2.2)


def _met(s, T) -> str:
    d = s["met"]
    days, rem = d.days, d.seconds
    clock = f"{days:03d}:{rem // 3600:02d}:{rem % 3600 // 60:02d}"
    nxt = s["next_need"]
    out = [P.bitmap_text("MISSION ELAPSED TIME", T["dim"], 1.5, 32, 74),
           P.bitmap_text(clock, T["orange"], 5, 32, 92),
           P.bitmap_text("DAYS        HRS     MIN", T["dim"], 1.5, 34, 134)]
    facts = [("launch", f"{s['launch'].strftime('%d %b %Y')}, the day the account was made"),
             ("phase", f"{s['stage_name']}, {s['stage'] + 1} of 5"),
             ("next", f"{STAGES[s['stage'] + 1][0]} at {nxt} sparks, {nxt - s['sparks']} to go" if nxt else "final phase reached")]
    for k, (a, b) in enumerate(facts):
        out.append(f'<text x="440" y="{88 + k*22}" font-size="13" fill="{T["dim"]}" xml:space="preserve">{a:<8}<tspan fill="{T["fg"]}">{b}</tspan></text>')
    return "".join(out)


def _profile(s, T) -> str:
    out = [P.bitmap_text("MISSION PROFILE", T["dim"], 1.5, 32, 166),
           f'<line x1="40" y1="330" x2="960" y2="330" stroke="{T["rule"]}"/>']
    cur = _f(s["sparks"])
    n = 80
    pts = [_pt(i / n) for i in range(n + 1)]
    done = [p for i, p in enumerate(pts) if i / n <= cur] + [_pt(cur)]
    todo = [_pt(cur)] + [p for i, p in enumerate(pts) if i / n > cur]
    fmt = lambda ps: " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)
    out.append(f'<polyline points="{fmt(todo)}" fill="none" stroke="{T["dim"]}" stroke-width="1.5" stroke-dasharray="5 5" shape-rendering="geometricPrecision"/>')
    out.append(f'<polyline points="{fmt(done)}" fill="none" stroke="{T["orange"]}" stroke-width="2.5" shape-rendering="geometricPrecision"/>')
    for k, (name, need) in enumerate(STAGES):
        x, y = _pt(k / 4)
        reached = k <= s["stage"]
        out.append(f'<rect x="{x - 4:.0f}" y="{y - 4:.0f}" width="8" height="8" fill="{T["orange"] if reached else T["bg"]}" stroke="{T["orange"] if reached else T["dim"]}"/>')
        out.append(f'<rect x="{x:.0f}" y="{y + 8:.0f}" width="1" height="{330 - y - 8:.0f}" fill="{T["faint"]}"/>')
        rows = P.PET[P.PET_ORDER[k]]
        w_, h_ = P.size(rows)
        col = T["fg"] if reached else T["faint"]
        out.append(P.sprite(rows, {"#": col, "o": T["dim"] if reached else col, "e": col, "b": col, "c": T["dim"] if reached else col}, 2, x - w_, y - 14 - h_ * 2))
        out.append(P.bitmap_text(name if reached else "???", T["fg"] if reached else T["dim"], 1.5, x, 340, "middle"))
        out.append(f'<text x="{x:.0f}" y="{368}" font-size="11" fill="{T["dim"]}" text-anchor="middle">{need} sparks</text>')
    if cur < 1:
        x, y = _pt(cur)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="{T["orange"]}" shape-rendering="geometricPrecision">'
                   f'<animate attributeName="r" values="6;14" dur="1.6s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="1;0" dur="1.6s" repeatCount="indefinite"/></circle>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{T["orange"]}" shape-rendering="geometricPrecision"/>')
        out.append(P.bitmap_text("YOU ARE HERE", T["orange"], 1.5, x + 12, y + 10))
        out.append(f'<text x="{x + 12:.0f}" y="{y + 36:.0f}" font-size="11" fill="{T["dim"]}">{s["sparks"]} sparks</text>')
    return "".join(out)


def _plate(s, T) -> str:
    x0, y0, dx, dy = 92, 420, 16.4, 15
    out = [P.bitmap_text("CULTURE PLATE  52 X 7", T["dim"], 1.5, 32, 390),
           f'<rect x="{x0 - 30}" y="{y0 - 16}" width="{52 * dx + 44:.0f}" height="{7 * dy + 18}" rx="14" fill="{T["panel"]}" stroke="{T["rule"]}" shape-rendering="geometricPrecision"/>']
    for d, lab in enumerate("SMTWTFS"):
        out.append(P.bitmap_text(lab, T["dim"], 1.5, x0 - 22, y0 + d * dy - 5))
    vals = sorted(v for col in s["weeks"] for v in col if v)
    q = [vals[min(len(vals) - 1, int(len(vals) * f))] for f in (.25, .5, .75)] if vals else [1, 2, 3]
    today = s["today"]
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 51 * 7)
    last_month = None
    wells = []
    for k, col in enumerate(s["weeks"]):
        cx = x0 + k * dx
        month = (start + dt.timedelta(days=k * 7)).strftime("%b")
        if month != last_month and k < 50:
            out.append(P.bitmap_text(month, T["dim"], 1.5, cx - 3, y0 + 7 * dy + 8))
            last_month = month
        for d, v in enumerate(col):
            cy = y0 + d * dy
            if v is None:
                continue
            if not v:
                wells.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="5" fill="{T["bg"]}" stroke="{T["faint"]}"/>')
                continue
            lv = sum(v > t for t in q)
            c = GLOW[lv]
            wells.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="8" fill="{c}" opacity="{.12 + lv*.06:.2f}"/>'
                         f'<circle cx="{cx:.1f}" cy="{cy}" r="5" fill="url(#well{lv})"/>')
            if k == 51 and (d == 6 or col[d + 1] is None):  # today pulses
                wells.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="5" fill="none" stroke="{c}"><animate attributeName="r" values="5;11" dur="1.4s" repeatCount="indefinite"/>'
                             f'<animate attributeName="opacity" values="1;0" dur="1.4s" repeatCount="indefinite"/></circle>')
    out.append(f'<g shape-rendering="geometricPrecision">{"".join(wells)}</g>')
    active = sum(1 for col in s["weeks"] for v in col if v)
    total = sum(1 for col in s["weeks"] for v in col if v is not None)
    out.append(f'<text x="32" y="{y0 + 7*dy + 42}" font-size="12" fill="{T["dim"]}">one well per day. brighter wells, more contributions. '
               f'<tspan fill="{T["fg"]}">{active}</tspan> of {total} wells active, best day {s["best_day"]}.</text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    defs = "".join(f'<radialGradient id="well{k}" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#fff4d6"/>'
                   f'<stop offset=".45" stop-color="{c}"/><stop offset="1" stop-color="{GLOW[min(3, k + 1)]}"/></radialGradient>' for k, c in enumerate(GLOW))
    return sheet(W, H, theme, 3, "flight log", s["sync"], _met(s, T) + _profile(s, T) + _plate(s, T), defs)
