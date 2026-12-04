"""Sheet 04: flight log. Mission elapsed time, a light-year scale from Sol to Tau Ceti with Kage's form gates, and the culture plate."""
from __future__ import annotations

import datetime as dt

from . import fox as FX
from . import pixel as P
from .data import STAGES, EVOLUTION_DAYS, evolution_progress, stage_for
from .frame import THEMES, sheet

W, H = 1000, 742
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


LOCK = ["..###..", ".#...#.", ".#...#.", "#######", "###.###", "###.###", "#######"]
CURSOR = ["#####", ".###.", "..#.."]
CHEVRON = ["#...", "##..", ".##.", "..##", ".##.", "##..", "#..."]
ROMAN = ["I", "III", "V", "VII", "IX"]


def _frame(x, y, w, h, T, bold=False):
    """8-bit window: notched corners, a hairline inner bevel."""
    ink = T["fg"] if bold else T["rule"]
    t = 2 if bold else 1
    return (f'<rect x="{x + 3}" y="{y}" width="{w - 6}" height="{t}" fill="{ink}"/><rect x="{x + 3}" y="{y + h - t}" width="{w - 6}" height="{t}" fill="{ink}"/>'
            f'<rect x="{x}" y="{y + 3}" width="{t}" height="{h - 6}" fill="{ink}"/><rect x="{x + w - t}" y="{y + 3}" width="{t}" height="{h - 6}" fill="{ink}"/>'
            f'<rect x="{x + 1}" y="{y + 1}" width="2" height="2" fill="{ink}"/><rect x="{x + w - 3}" y="{y + 1}" width="2" height="2" fill="{ink}"/>'
            f'<rect x="{x + 1}" y="{y + h - 3}" width="2" height="2" fill="{ink}"/><rect x="{x + w - 3}" y="{y + h - 3}" width="2" height="2" fill="{ink}"/>'
            f'<rect x="{x + 5}" y="{y + 5}" width="{w - 10}" height="{h - 10}" fill="none" stroke="{T["faint"]}"/>')


def _meter(x, y, frac, cells, T):
    on = round(max(0, min(1, frac)) * cells)
    return "".join(f'<rect x="{x + k * 8}" y="{y}" width="6" height="10" fill="{T["fg"] if k < on else T["faint"]}"/>' for k in range(cells))


def _profile(s, T) -> str:
    """Evolution select: one card per form, the current one under a blinking cursor, locked ones behind a padlock."""
    top, cw, ch, gap = 214, 168, 176, 24
    x0 = (1000 - (5 * cw + 4 * gap)) / 2
    out = [P.bitmap_text("EVOLUTION", T["fg"], 2, 32, 176),
           P.bitmap_text(f"FORM {s['stage'] + 1} OF {len(STAGES)}", T["dim"], 1.5, 968, 179, "end")]
    for k, (name, need) in enumerate(STAGES):
        x = x0 + k * (cw + gap)
        reached = k <= s["stage"]
        current = k == s["stage"]
        out.append(f'<rect x="{x:.0f}" y="{top}" width="{cw}" height="{ch}" fill="{T["panel"] if reached else T["bg"]}"/>')
        out.append(_frame(round(x), top, cw, ch, T, bold=current))
        out.append(P.bitmap_text(ROMAN[k], T["fg"] if reached else T["mute"], 1.5, x + 14, top + 14))
        out.append(P.bitmap_text(f"0{k + 1}", T["mute"], 1.5, x + cw - 14, top + 14, "end"))
        # sprite on a pedestal
        w, h = FX.size(k)
        sc = min((44, 56, 68, 80, 86)[k] / h, 150 / w)  # each form visibly taller than the last
        floor = top + 128
        cx = x + cw / 2
        out.append(f'<rect x="{cx - 40:.0f}" y="{floor + 2}" width="80" height="2" fill="{T["rule"]}"/>'
                   f'<rect x="{cx - 28:.0f}" y="{floor + 6}" width="56" height="2" fill="{T["faint"]}"/>')
        sprite = FX.pixels(k, "front")
        if reached:
            out.append(P.rects(sprite, _ink(sprite, T), sc, cx - w * sc / 2, floor - h * sc))
        else:
            out.append(P.rects(sprite, T["faint"], sc, cx - w * sc / 2, floor - h * sc))
            out.append(P.sprite(LOCK, T["dim"], 3, cx - 10.5, floor - h * sc / 2 - 12))
        # name plate
        py = top + ch - 34
        if current:
            out.append(f'<rect x="{x + 6:.0f}" y="{py}" width="{cw - 12}" height="28" fill="{T["fg"]}"/>')
        out.append(P.bitmap_text(name if reached else "???", T["bg"] if current else T["fg"] if reached else T["dim"], 1.5, cx, py + 9, "middle"))
        # status under the card
        got = s["form_dates"][k]
        if current:
            status = "CURRENT"
        elif got:
            status = "CLEARED " + got.strftime("%d %b %y").upper()
        else:
            status = f"{need:,} + {EVOLUTION_DAYS[k]}D"
        out.append(P.bitmap_text(status, T["fg"] if current else T["dim"], 1, cx, top + ch + 12, "middle"))
        if current:  # blinking selection cursor
            out.append(f'<g>{P.sprite(CURSOR, T["fg"], 3, cx - 7.5, top - 16)}'
                       f'<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></g>')
        if k < len(STAGES) - 1:
            ax = x + cw + gap / 2 - 4
            out.append(P.sprite(CHEVRON, T["fg"] if k < s["stage"] else T["rule"], 2, ax - 2, top + ch / 2 - 7))

    # experience to the next form, then the route map
    ey = top + ch + 46
    nxt, nd = s["next_need"], s["next_days"]
    out.append(P.bitmap_text("EXP TO NEXT FORM" if nxt else "MAX FORM", T["dim"], 1.5, 32, ey))
    bars = [("CONTRIB", s["sparks"] / nxt if nxt else 1, f"{s['sparks']:,}/{nxt:,}" if nxt else f"{s['sparks']:,}"),
            ("ACTIVE", s["active_days"] / nd if nd else 1, f"{s['active_days']}/{nd}" if nd else f"{s['active_days']}")]
    for j, (lab, frac, val) in enumerate(bars):
        bx = 230 + j * 380
        out.append(P.bitmap_text(lab, T["fg"], 1.5, bx, ey))
        out.append(_meter(bx + 76, ey - 1, frac, 24, T))
        out.append(f'<text x="{bx + 76 + 24 * 8 + 8}" y="{ey + 9}" font-size="12" fill="{T["fg"]}">{val}</text>')

    my = ey + 40
    x1, x2 = 230, 968
    cur = _f(s["sparks"], s["active_days"]) * LY
    px = lambda ly: x1 + (x2 - x1) * ly / LY
    out.append(P.bitmap_text("ROUTE", T["dim"], 1.5, 32, my - 4))
    out.append(P.bitmap_text("SOL", T["dim"], 1, x1, my + 10))
    out.append(P.bitmap_text(f"TAU CETI  {cur:.1f}/{LY} LY", T["dim"], 1, x2, my + 10, "end"))
    for q in range(int(LY) + 1):
        out.append(f'<rect x="{px(q):.0f}" y="{my - 3}" width="1" height="6" fill="{T["rule"]}"/>')
    out.append(f'<rect x="{x1}" y="{my}" width="{x2 - x1}" height="1" fill="{T["rule"]}"/>')
    out.append(f'<rect x="{x1}" y="{my - 1}" width="{px(cur) - x1:.1f}" height="3" fill="{T["fg"]}"/>')
    for k in range(len(STAGES)):
        gx = px(LY * k / (len(STAGES) - 1))
        out.append(f'<rect x="{gx - 3:.0f}" y="{my - 3}" width="6" height="6" fill="{T["fg"] if k <= s["stage"] else T["bg"]}" stroke="{T["dim"]}"/>')
    out.append(P.sprite(PROBE, T["fg"], 1.5, px(cur) - 7, my - 14, flip=True))
    return "".join(out)


def _plate(s, T, glow) -> str:
    x0, y0, dx, dy = 92, 562, 16.4, 15
    out = [P.bitmap_text("CULTURE PLATE  52 X 7", T["dim"], 1.5, 32, 522),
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
