"""Sheet 04: flight log. Mission elapsed time, a light-year scale from Sol to Tau Ceti with Kage's form gates, and the culture plate."""
from __future__ import annotations

import datetime as dt

from . import fox as FX
from . import pixel as P
from .data import STAGES, EVOLUTION_DAYS, evolution_progress, stage_for
from .frame import THEMES, sheet

W, H = 1000, 712
GLOW = {"dark": ["#4d4d4d", "#858585", "#c2c2c2", "#ffffff"], "light": ["#bdbdbd", "#858585", "#4a4a4a", "#000000"]}


def _f(sparks: int, active_days: int) -> float:
    stage = stage_for(sparks, active_days)
    return min(1.0, (stage + evolution_progress(sparks, active_days)) / (len(STAGES)-1))


def _met(s, T) -> str:
    d = s["met"]
    days, rem = d.days, d.seconds
    clock = f"{days:03d}:{rem // 3600:02d}:{rem % 3600 // 60:02d}"
    nxt = s["next_need"]
    out = [P.bitmap_text("MISSION ELAPSED TIME", T["dim"], 1.5, 32, 74),
           P.bitmap_text(clock, T["orange"], 5, 32, 92),
           P.bitmap_text("DAYS        HRS     MIN", T["dim"], 1.5, 34, 134)]
    facts = [("launch", f"{s['launch'].strftime('%d %b %Y')}, account created"),
             ("form", f"{s['stage_name']}, {s['stage']+1} of {len(STAGES)}"),
             ("growth", f"{s['sparks']:,} lifetime contributions / {s['active_days']:,} active days"),
             ("next", f"{nxt:,} contributions + {s['next_days']:,} active days" if nxt else "eclipse deity awakened")]
    for k, (a, b) in enumerate(facts):
        out.append(f'<text x="440" y="{84 + k*20}" font-size="13" fill="{T["dim"]}" xml:space="preserve">{a:<8}<tspan fill="{T["fg"]}">{b}</tspan></text>')
    return "".join(out)


PROBE = ["..##.....", ".####....", "#########", ".####....", "..##....."]  # side view, nose right
LY = 11.9


def _ink(px: dict, T: dict) -> dict:
    """Sprites are drawn for a dark scene; on white paper their greys are inverted so the outline stays dark."""
    if T["bg"] != "#ffffff":
        return {c: c for c in set(px.values())}
    inv = lambda c: "#" + "".join(f"{255 - int(c[i:i + 2], 16):02x}" for i in (1, 3, 5))
    return {c: inv(c) for c in set(px.values())}


def _profile(s, T) -> str:
    """Every form stands over its gate on a light-year scale. Locked forms are silhouettes with a question mark."""
    x0, x1, ry = 80, 920, 400
    px = lambda ly: x0 + (x1 - x0) * ly / LY
    cur = _f(s["sparks"], s["active_days"]) * LY
    out = [P.bitmap_text("TRAJECTORY", T["dim"], 1.5, 32, 182),
           P.bitmap_text(f"{cur:.1f} OF {LY} LY", T["fg"], 1.5, 968, 182, "end")]
    last = len(STAGES) - 1
    base = 300  # sprite feet
    for k, (name, need) in enumerate(STAGES):
        gx = px(LY * k / last)
        w, h = FX.size(k)
        cx = min(max(gx, 32 + w / 2), 968 - w / 2)
        reached = k <= s["stage"]
        sprite = FX.pixels(k, "front")
        if reached:
            out.append(P.rects(sprite, _ink(sprite, T), 1, cx - w / 2, base - h))
        else:
            out.append(P.rects(sprite, T["faint"], 1, cx - w / 2, base - h))
            out.append(P.bitmap_text("?", T["dim"], 3, cx, base - h / 2 - 10, "middle"))
        label = name if reached else "???"
        out.append(P.bitmap_text(label, T["fg"] if reached else T["dim"], 1.5, cx, base + 16, "middle"))
        gate = "launch" if k == 0 else f"{need:,} + {EVOLUTION_DAYS[k]} days"
        out.append(f'<text x="{cx:.0f}" y="{base + 46}" font-size="11" fill="{T["dim"]}" text-anchor="middle">{gate}</text>')
        out.append(f'<rect x="{gx:.0f}" y="{base + 56}" width="1" height="{ry - base - 56}" fill="{T["dim"] if reached else T["rule"]}"/>')
    out.append(f'<rect x="{x0}" y="{ry}" width="{x1 - x0}" height="1" fill="{T["rule"]}"/>')
    out.append(f'<rect x="{x0}" y="{ry - 1}" width="{px(cur) - x0:.1f}" height="3" fill="{T["fg"]}"/>')
    for q in range(int(LY * 4) + 1):
        ly = q / 4
        major = q % 4 == 0
        out.append(f'<rect x="{px(ly):.1f}" y="{ry + 3}" width="1" height="{9 if major else 4}" fill="{T["dim"] if major else T["rule"]}"/>')
        if major:
            out.append(f'<text x="{px(ly):.1f}" y="{ry + 28}" font-size="11" fill="{T["dim"]}" text-anchor="middle">{int(ly)}</text>')
    out.append(P.bitmap_text("SOL", T["dim"], 1.5, x0, ry + 40))
    out.append(P.bitmap_text("TAU CETI, 11.9", T["dim"], 1.5, x1, ry + 40, "end"))
    out.append(P.bitmap_text("LIGHT YEARS", T["mute"], 1, (x0 + x1) / 2, ry + 42, "middle"))
    sx = px(cur)
    out.append(P.sprite(PROBE, T["fg"], 2, sx - 16, ry - 22))
    for j in range(4):
        out.append(f'<rect x="{sx - 22 - j * 7:.0f}" y="{ry - 18}" width="3" height="2" fill="{T["fg"]}" opacity="{.6 - j * .14:.2f}"/>')
    return "".join(out)


def _plate(s, T, glow) -> str:
    x0, y0, dx, dy = 92, 532, 16.4, 15
    out = [P.bitmap_text("CULTURE PLATE  52 X 7", T["dim"], 1.5, 32, 492),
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
            c = glow[lv]
            wells.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="8" fill="{c}" opacity="{.08 + lv*.05:.2f}"/>'
                         f'<circle cx="{cx:.1f}" cy="{cy}" r="5" fill="{c}"/>')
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
    return sheet(W, H, theme, 4, "flight log", s["sync"], _met(s, T) + _profile(s, T) + _plate(s, T, GLOW[theme]))
