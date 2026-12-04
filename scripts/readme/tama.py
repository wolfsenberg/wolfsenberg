"""Sheet 05: the sanctum. embi, an original pixel kitsune, gains tails with contributions and turns around in its chamber."""
from __future__ import annotations

import datetime as dt
import random
from xml.sax.saxutils import escape

from . import fox as FX
from . import pixel as P
from .data import STAGES
from .frame import THEMES, sheet

FLAME = [".#.", "##.", "###", "###", ".#."]
SLOT, SLOTS = .5, 24  # the turn cycle: 24 half-second beats
# view per beat: face front, look right, turn away, look left, face front again
CYCLE = ["front"] * 6 + ["right"] * 4 + ["back"] * 4 + ["left"] * 4 + ["front"] * 6
BLINKS = {3, 21}


def needs(s: dict) -> dict:
    dormant = s["idle"] >= 7
    hunger = 4 if s["today_count"] > 0 else max(0, 4 - s["idle"])
    happy = round(s["active7"] / 7 * 4)
    if dormant:
        status = "dormant. one contribution wakes it."
    elif s["night"]:
        status = "asleep until 06:00, Philippine time."
    elif s["idle"] >= 5:
        status = "restless. it has not been fed in days."
    elif s["today_count"] == 0:
        status = "waiting. nothing shipped yet today."
    else:
        status = "fed, and watching the code."
    return dict(dormant=dormant, hunger=hunger, happy=happy, status=status)


def stage_for(sparks: int) -> int:
    return max(k for k, (_, need) in enumerate(STAGES) if sparks >= need)


def scale_for(stage: int) -> int:
    w, h = FX.size(stage)
    return max(3, min(int(340 / w), int(230 / h), 6))


def _rects(px, sc, ox, oy):
    return P.rects(px, {c: c for c in set(px.values())}, sc, ox, oy)


def _fox(s, n, cx, floor):
    st = s["stage"]
    sc = scale_for(st)
    w, h = FX.size(st)
    ox, oy = cx - w * sc / 2, floor - h * sc
    if n["dormant"] or s["night"]:
        body = _rects(FX.pixels(st, "front", blink=True), sc, ox, oy)
        return f'<g opacity="{.45 if n["dormant"] else 1}">{body}</g>', oy, sc
    keys = []
    for i, view in enumerate(CYCLE):
        keys.append((view, view == "front" and i in BLINKS, (i // 2) % 2 * 4 if view in ("front", "back") else 0))
    out = []
    for key in dict.fromkeys(keys):
        vals = ";".join("1" if k == key else "0" for k in keys)
        out.append(f'<g opacity="{1 if keys[0] == key else 0}">{_rects(FX.pixels(st, key[0], key[1], key[2]), sc, ox, oy)}'
                   f'<animate attributeName="opacity" values="{vals}" dur="{SLOT * SLOTS}s" calcMode="discrete" repeatCount="indefinite"/></g>')
    return "".join(out), oy, sc


def _chamber(s: dict, n: dict, T: dict) -> str:
    x, y, w, h = 36, 74, 436, 418
    floor = y + h - 58
    cx = x + w / 2
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#050505" stroke="{T["rule"]}"/>',
           f'<rect x="{x + 6}" y="{y + 6}" width="{w - 12}" height="{h - 12}" fill="none" stroke="#1c1c1c"/>']
    # starfield
    rnd = random.Random(9)
    for _ in range(46):
        sx, sy = rnd.uniform(x + 12, x + w - 12), rnd.uniform(y + 40, floor - 10)
        sz = 2 if rnd.random() < .15 else 1
        tw = f'<animate attributeName="opacity" values=".2;.9;.2" dur="{rnd.uniform(2.5, 6):.1f}s" begin="-{rnd.uniform(0, 5):.1f}s" repeatCount="indefinite"/>' if sz == 2 else ""
        out.append(f'<rect x="{sx:.0f}" y="{sy:.0f}" width="{sz}" height="{sz}" fill="#bdbdbd" opacity=".45">{tw}</rect>')
    # moon disc and a slow orbit ring behind the fox
    my = floor - 150
    out.append(f'<g shape-rendering="geometricPrecision"><circle cx="{cx}" cy="{my}" r="128" fill="url(#moon)"/>'
               f'<circle cx="{cx}" cy="{my}" r="128" fill="none" stroke="#2e2e2e"/>'
               f'<g><circle cx="{cx}" cy="{my}" r="160" fill="none" stroke="#2a2a2a" stroke-dasharray="1 7"/>'
               f'<circle cx="{cx + 160}" cy="{my}" r="2.5" fill="#d0d0d0"/>'
               f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {my}" to="360 {cx} {my}" dur="80s" repeatCount="indefinite"/></g></g>')
    # floor
    out.append(f'<rect x="{x + 6}" y="{floor + 1}" width="{w - 12}" height="{y + h - 6 - floor - 1}" fill="#0b0b0b"/>')
    out.append(f'<rect x="{x + 6}" y="{floor}" width="{w - 12}" height="1" fill="#3a3a3a"/>')
    for k in range(1, 12):
        out.append(f'<rect x="{x + 6 + k * (w - 12) / 12:.0f}" y="{floor + 1}" width="1" height="4" fill="#2a2a2a"/>')

    fox, top, sc = _fox(s, n, cx, floor)
    fw = FX.size(s["stage"])[0] * sc
    out.append(f'<ellipse cx="{cx}" cy="{floor + 2}" rx="{fw * .42:.0f}" ry="4" fill="#000" opacity=".8" shape-rendering="geometricPrecision"/>')
    out.append(fox)

    # foxfire: small white flames drifting up around the tails
    if not n["dormant"]:
        rnd = random.Random(5)
        for k in range(4 + s["stage"] * 2):
            fx_ = rnd.uniform(cx - fw * .55, cx + fw * .55)
            fy = rnd.uniform(top + 10, floor - 30)
            dur = rnd.uniform(4, 8)
            beg = rnd.uniform(0, dur)
            out.append(f'<g opacity="0">{P.sprite(FLAME, "#ffffff", 2, -3, -5)}'
                       f'<circle cx="0" cy="0" r="7" fill="#ffffff" opacity=".12" shape-rendering="geometricPrecision"/>'
                       f'<animateMotion path="M{fx_:.0f},{fy:.0f} q{rnd.uniform(-14, 14):.0f},-30 {rnd.uniform(-10, 10):.0f},-{rnd.uniform(50, 90):.0f}" dur="{dur:.1f}s" begin="-{beg:.1f}s" repeatCount="indefinite"/>'
                       f'<animate attributeName="opacity" values="0;.95;.6;.9;0" dur="{dur:.1f}s" begin="-{beg:.1f}s" repeatCount="indefinite"/></g>')
    if s["night"] and not n["dormant"]:
        out.append(f'<rect x="{x + 6}" y="{y + 6}" width="{w - 12}" height="{h - 12}" fill="#000" opacity=".35"/>')
        out += [f'<g opacity="0">{P.bitmap_text("Z", "#d0d0d0", 2 + k % 2, 0, 0)}<animateMotion path="M{cx + fw * .2:.0f},{top + 4:.0f} l18,-34" dur="3s" begin="{k}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;1;1;0" dur="3s" begin="{k}s" repeatCount="indefinite"/></g>' for k in range(3)]

    # readouts: name, tail meter, form and next tail
    tails = FX.TAILS[s["stage"]]
    out.append(P.bitmap_text("SPECIMEN 01", "#7a7a7a", 1.5, x + 20, y + 20))
    out.append(P.bitmap_text("EMBI", "#ffffff", 3, x + 20, y + 36))
    out.append(P.bitmap_text(f"TAILS {tails}/9", "#7a7a7a", 1.5, x + w - 20, y + 20, "end"))
    for k in range(9):
        out.append(f'<rect x="{x + w - 20 - (9 - k) * 9 + 3}" y="{y + 38}" width="5" height="16" fill="{"#ffffff" if k < tails else "#262626"}"/>')
    nxt = s["next_need"]
    out.append(P.bitmap_text(STAGES[s["stage"]][0], "#ffffff", 2, x + 20, floor + 22))
    out.append(P.bitmap_text(f"NEXT TAIL AT {nxt}" if nxt else "ALL NINE TAILS", "#7a7a7a", 1.5, x + w - 20, floor + 25, "end"))
    return "".join(out)


def _bar(x, y, frac, T, cells=24):
    on = round(max(0, min(1, frac)) * cells)
    return "".join(f'<rect x="{x + k * 9}" y="{y}" width="7" height="12" fill="{T["fg"] if k < on else T["faint"]}"/>' for k in range(cells))


def _log(s: dict, n: dict, T: dict) -> str:
    x0, out = 512, []
    out.append(P.bitmap_text("OBSERVATION LOG", T["dim"], 1.5, x0, 76))
    out.append(f'<text x="{x0}" y="110" font-size="14" fill="{T["fg"]}">{escape(n["status"])}</text>')

    nxt = s["next_need"]
    prev = STAGES[s["stage"]][1]
    growth = 1 if nxt is None else (s["sparks"] - prev) / (nxt - prev)
    vitals = [("HUNGER", n["hunger"] / 4, f"{n['hunger']}/4"), ("MOOD", n["happy"] / 4, f"{n['happy']}/4"),
              ("NEXT TAIL", growth, f"{s['sparks']}/{nxt}" if nxt else "max")]
    for k, (lab, frac, val) in enumerate(vitals):
        yy = 132 + k * 24
        out.append(P.bitmap_text(lab, T["dim"], 1.5, x0, yy + 1))
        out.append(_bar(x0 + 100, yy, frac, T, 22))
        out.append(f'<text x="{x0 + 100 + 22*9 + 10}" y="{yy + 11}" font-size="12" fill="{T["fg"]}">{val}</text>')

    # tails at the end of each of the last 52 weeks
    days = s["data"]["days"]
    today = s["today"]
    series = []
    for k in range(52):
        end = today - dt.timedelta(days=(51 - k) * 7)
        sp = sum(days.get((end - dt.timedelta(days=i)).isoformat(), 0) for i in range(365))
        series.append(FX.TAILS[stage_for(sp)])
    gx, gy, gw, gh = x0, 222, 452, 140
    out.append(P.bitmap_text("TAILS, LAST 52 WEEKS", T["dim"], 1.5, gx, gy - 16))
    out.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="{T["panel"]}" stroke="{T["rule"]}"/>')
    yv = lambda t: gy + gh - 10 - (t - 1) / 8 * (gh - 24)
    for t in (1, 3, 5, 7, 9):
        out.append(f'<line x1="{gx}" y1="{yv(t):.0f}" x2="{gx + gw}" y2="{yv(t):.0f}" stroke="{T["faint"]}" stroke-dasharray="2 4"/>')
        out.append(P.bitmap_text(str(t), T["dim"], 1, gx + gw - 8, yv(t) - 9, "end"))
    pts = []
    for k, t in enumerate(series):
        px = gx + 6 + k * (gw - 24) / 51
        if pts:
            pts.append(f"{px:.1f},{pts[-1].split(',')[1]}")
        pts.append(f"{px:.1f},{yv(t):.1f}")
    out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{T["fg"]}" stroke-width="2"/>')
    lx, ly = gx + gw - 18, yv(series[-1])
    out.append(f'<rect x="{lx - 3:.0f}" y="{ly - 3:.0f}" width="7" height="7" fill="{T["fg"]}"/>')
    out.append(f'<text x="{gx}" y="{gy + gh + 16}" font-size="11" fill="{T["dim"]}">52 weeks ago</text>'
               f'<text x="{gx + gw}" y="{gy + gh + 16}" font-size="11" fill="{T["dim"]}" text-anchor="end">now, {series[-1]} tails</text>')

    out.append(P.bitmap_text("NOTES", T["dim"], 1.5, x0, 408))
    for k in range(5):
        d = today - dt.timedelta(days=k)
        v = days.get(d.isoformat(), 0)
        if v:
            note = f"{v} contribution{'s' if v != 1 else ''}" + (" so far" if k == 0 else "") + ("." if v < 10 else ". the foxfire burns brighter.")
        else:
            note = "none yet today." if k == 0 else "no contributions."
        out.append(f'<text x="{x0}" y="{434 + k*20}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">'
                   f'day {s["age_days"] - k:<5}<tspan fill="{T["fg"] if v else T["dim"]}">{escape(note)}</tspan></text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    n = needs(s)
    defs = ('<radialGradient id="moon" cx=".42" cy=".38" r=".7"><stop offset="0" stop-color="#1e1e1e"/>'
            '<stop offset=".75" stop-color="#121212"/><stop offset="1" stop-color="#0a0a0a"/></radialGradient>')
    return sheet(1000, 560, theme, 5, "sanctum", s["sync"], _chamber(s, n, T) + _log(s, n, T), defs)
