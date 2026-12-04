"""Sheet 04: ascension. Player level and stats, the evolution-select cards for Kage, and a 52-week activity grid."""
from __future__ import annotations

import datetime as dt

from . import fox as FX
from . import pixel as P
from .data import STAGES, EVOLUTION_DAYS, evolution_progress, stage_for
from .frame import THEMES, sheet

W, H = 1000, 752
GLOW = {"dark": ["#4d4d4d", "#858585", "#c2c2c2", "#ffffff"], "light": ["#bdbdbd", "#858585", "#4a4a4a", "#000000"]}


def _f(sparks: int, active_days: int) -> float:
    stage = stage_for(sparks, active_days)
    return min(1.0, (stage + evolution_progress(sparks, active_days)) / (len(STAGES)-1))


def _hud(s, T) -> str:
    """Player level and EXP on the left, four stat tiles on the right."""
    span = s["ceil_xp"] - s["floor_xp"]
    into = s["xp"] - s["floor_xp"]
    out = [P.bitmap_text("PLAYER", T["dim"], 1.5, 32, 74),
           P.bitmap_text(s["data"]["login"], T["fg"], 2, 32, 92),
           P.bitmap_text("LV", T["dim"], 2, 32, 124),
           P.bitmap_text(str(s["level"]), T["fg"], 5, 62, 112)]
    lx = 62 + P.text_width(str(s["level"]), 5) + 22
    out.append(P.bitmap_text("EXP", T["dim"], 1.5, lx, 114))
    out.append(_meter(lx, 130, into / span, 30, T))
    out.append(f'<text x="{lx}" y="160" font-size="12" fill="{T["dim"]}"><tspan fill="{T["fg"]}">{into:,}</tspan> of {span:,} XP to level {s["level"] + 1}</text>')
    tiles = [("STREAK", f"{s['streak']}", "DAYS IN A ROW"), ("BEST STREAK", f"{s['best_streak']}", "DAYS IN A ROW"),
             ("ACTIVE DAYS", f"{s['active_days']:,}", "ALL TIME"), ("BEST DAY", f"{s['best_day']}", "CONTRIBUTIONS")]
    tw, gap = 104, 12
    tx = 968 - 4 * tw - 3 * gap
    for k, (lab, val, unit) in enumerate(tiles):
        x = tx + k * (tw + gap)
        out.append(_frame(x, 72, tw, 92, T))
        out.append(P.bitmap_text(lab, T["dim"], 1, x + tw / 2, 88, "middle"))
        out.append(P.bitmap_text(val, T["fg"], 3, x + tw / 2, 106, "middle"))
        out.append(P.bitmap_text(unit, T["mute"], 1, x + tw / 2, 140, "middle"))
    return "".join(out)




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
    top, cw, ch, gap = 236, 168, 176, 24
    x0 = (1000 - (5 * cw + 4 * gap)) / 2
    out = [P.bitmap_text("EVOLUTION", T["fg"], 2, 32, 196),
           P.bitmap_text(f"FORM {s['stage'] + 1} OF {len(STAGES)}", T["dim"], 1.5, 968, 199, "end")]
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
            status = f"{need:,} CONTRIBUTIONS"
            out.append(P.bitmap_text(f"{EVOLUTION_DAYS[k]} ACTIVE DAYS", T["dim"], 1, cx, top + ch + 26, "middle"))
        out.append(P.bitmap_text(status, T["fg"] if current else T["dim"], 1, cx, top + ch + 12, "middle"))
        if current:  # blinking selection cursor
            out.append(f'<g>{P.sprite(CURSOR, T["fg"], 3, cx - 7.5, top - 16)}'
                       f'<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></g>')
        if k < len(STAGES) - 1:
            ax = x + cw + gap / 2 - 4
            out.append(P.sprite(CHEVRON, T["fg"] if k < s["stage"] else T["rule"], 2, ax - 2, top + ch / 2 - 7))

    # the next form needs both gates; a finished gate says so instead of overshooting
    ey = top + ch + 56
    nxt, nd = s["next_need"], s["next_days"]
    if not nxt:
        out.append(P.bitmap_text("FINAL FORM REACHED", T["fg"], 1.5, 32, ey))
        return "".join(out)
    out.append(P.bitmap_text("NEXT FORM", T["dim"], 1.5, 32, ey))
    out.append(P.bitmap_text(f"FORM 0{s['stage'] + 2}", T["fg"], 2, 32, ey + 18))
    out.append(f'<text x="32" y="{ey + 52}" font-size="11" fill="{T["dim"]}">needs both bars full</text>')
    gates = [("CONTRIBUTIONS", s["sparks"], nxt), ("ACTIVE DAYS", s["active_days"], nd)]
    for j, (lab, have, need) in enumerate(gates):
        gy = ey + j * 30
        done = have >= need
        out.append(P.bitmap_text(lab, T["fg"] if not done else T["dim"], 1.5, 230, gy))
        out.append(_meter(380, gy - 1, have / need, 40, T))
        out.append(f'<text x="{380 + 40 * 8 + 10}" y="{gy + 9}" font-size="12" fill="{T["fg"]}">{min(have, need):,} / {need:,}</text>')
        note = "DONE" if done else f"{need - have:,} TO GO"
        out.append(P.bitmap_text(note, T["fg"] if done else T["dim"], 1.5, 968, gy, "end"))
    return "".join(out)


def _plate(s, T, glow) -> str:
    x0, y0, dx, dy = 70, 578, 17, 15
    out = [P.bitmap_text("ACTIVITY", T["fg"], 2, 32, 540),
           P.bitmap_text("LAST 52 WEEKS", T["dim"], 1.5, 968, 543, "end")]
    for d, lab in enumerate("SMTWTFS"):
        out.append(P.bitmap_text(lab, T["dim"], 1, x0 - 18, y0 + d * dy + 2))
    vals = sorted(v for col in s["weeks"] for v in col if v)
    q = [vals[min(len(vals) - 1, int(len(vals) * f))] for f in (.25, .5, .75)] if vals else [1, 2, 3]
    today = s["today"]
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 51 * 7)
    last_month = None
    for k, col in enumerate(s["weeks"]):
        x = x0 + k * dx
        month = (start + dt.timedelta(days=k * 7)).strftime("%b")
        if month != last_month and k < 50:
            out.append(P.bitmap_text(month, T["dim"], 1, x, y0 + 7 * dy + 8))
            last_month = month
        for d, v in enumerate(col):
            y = y0 + d * dy
            if v is None:
                continue
            if not v:
                out.append(f'<rect x="{x}" y="{y}" width="12" height="12" fill="none" stroke="{T["faint"]}"/>')
                continue
            c = glow[sum(v > t for t in q)]
            out.append(f'<rect x="{x}" y="{y}" width="12" height="12" fill="{c}"/>')
            if k == 51 and (d == 6 or col[d + 1] is None):  # today blinks
                out.append(f'<rect x="{x - 2}" y="{y - 2}" width="16" height="16" fill="none" stroke="{T["fg"]}">'
                           f'<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # legend
    lx = 968 - 5 * 16 - 60
    ly = y0 + 7 * dy + 37
    out.append(P.bitmap_text("LESS", T["dim"], 1, lx - 8, ly, "end"))
    out.append(f'<rect x="{lx}" y="{ly - 1}" width="10" height="10" fill="none" stroke="{T["faint"]}"/>')
    for j, c in enumerate(glow):
        out.append(f'<rect x="{lx + (j + 1) * 16}" y="{ly - 1}" width="10" height="10" fill="{c}"/>')
    out.append(P.bitmap_text("MORE", T["dim"], 1, lx + 5 * 16 + 4, ly))
    active = sum(1 for col in s["weeks"] for v in col if v)
    total = sum(1 for col in s["weeks"] for v in col if v is not None)
    out.append(f'<text x="32" y="{y0 + 7 * dy + 46}" font-size="12" fill="{T["dim"]}"><tspan fill="{T["fg"]}">{active}</tspan> of {total} days active, '
               f'<tspan fill="{T["fg"]}">{s["year_sparks"]:,}</tspan> contributions, best day {s["best_day"]}.</text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    return sheet(W, H, theme, 4, "ascension", s["sync"], _hud(s, T) + _profile(s, T) + _plate(s, T, GLOW[theme]))
