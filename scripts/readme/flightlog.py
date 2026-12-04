"""Sheet 04: flight log. Mission elapsed time, the mission profile through embi's five forms, and the culture plate."""
from __future__ import annotations

import datetime as dt
import re

from . import fox as FX
from . import pixel as P
from .data import STAGES, EVOLUTION_DAYS, evolution_progress, stage_for
from .frame import THEMES, sheet

W, H = 1000, 710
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


def _profile(s, T) -> str:
    out = [P.bitmap_text("ASCENSION PATH",T["fg"],1.5,32,182),
           f'<text x="32" y="216" font-size="12" fill="{T["dim"]}">Lifetime contributions + active days. Both gates must be met. No yearly reset.</text>']
    cur = _f(s["sparks"],s["active_days"])
    out.append(f'<path d="M100,366 H900" fill="none" stroke="{T["rule"]}" stroke-dasharray="3 6"/>')
    out.append(f'<path d="M100,366 H{100+800*cur:.1f}" fill="none" stroke="{T["fg"]}" stroke-width="2"/>')
    for k,(name,need) in enumerate(STAGES):
        x = 100+800*k/(len(STAGES)-1)
        reached = k <= s["stage"]
        current = k == s["stage"]
        w,h=FX.size(k)
        sc=min(1.7,150/w,112/h)
        pixels = FX.pixels(k,"front")
        icon=P.rects(pixels,{c:c for c in set(pixels.values())},sc,x-w*sc/2,350-h*sc)
        # Invert sprite ink on white paper; the sanctum itself remains a dark scene.
        if T["bg"] == "#ffffff":
            icon=re.sub(r'fill="#([0-9a-fA-F]{6})"',lambda m:'fill="#'+''.join(f'{255-int(m.group(1)[i:i+2],16):02x}' for i in (0,2,4))+'"',icon)
        out.append(f'<g opacity="{1 if reached else .4}">{icon}</g>')
        out.append(f'<rect x="{x-4}" y="362" width="8" height="8" fill="{T["fg"] if reached else T["bg"]}" stroke="{T["fg"]}"/>')
        if current:
            out.append(f'<rect x="{x-9}" y="357" width="18" height="18" fill="none" stroke="{T["fg"]}"/>')
        out.append(P.bitmap_text(name,T["fg"] if reached else T["dim"],1.5,x,388,"middle"))
        out.append(f'<text x="{x}" y="418" font-size="11" fill="{T["dim"]}" text-anchor="middle">{need:,} contributions</text>')
        out.append(f'<text x="{x}" y="438" font-size="11" fill="{T["dim"]}" text-anchor="middle">{EVOLUTION_DAYS[k]:,} active days / {FX.TAILS[k]} {"tail" if k == 0 else "tails"}</text>')
    return "".join(out)


def _plate(s, T, glow) -> str:
    x0, y0, dx, dy = 92, 530, 16.4, 15
    out = [P.bitmap_text("CULTURE PLATE  52 X 7", T["dim"], 1.5, 32, 498),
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
