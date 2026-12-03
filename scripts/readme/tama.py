"""Sheet 2: the specimen chamber. embi lives in a lab chamber, grows with every spark, and is measured as it does."""
from __future__ import annotations

import datetime as dt
import random
from xml.sax.saxutils import escape

from . import pixel as P
from .data import STAGES
from .frame import THEMES, sheet

# embi's colours: warm against the chamber's cold glass
BODY, SHADE, OUTLINE, ACCENT, EYE = "#ffe7c2", "#ffc98a", "#2a1830", "#ff7a3d", "#2a1830"
BLUSH, BEAK, GLINT = "#ff9db5", "#ff9a2a", "#ffffff"
AMBER = ["#ffcf7a", "#ffb547", "#ff8a2a"]
CM = 10  # chamber pixels per centimetre on the ruler


def needs(s: dict) -> dict:
    ashes = s["idle"] >= 7
    hunger = 4 if s["today_count"] > 0 else max(0, 4 - s["idle"])
    happy = round(s["active7"] / 7 * 4)
    poop = 0 if ashes or s["idle"] < 2 else min(3, s["idle"] - 1)
    sick = 5 <= s["idle"] < 7
    if ashes:
        status = "burned down to an egg. one contribution hatches it."
    elif s["night"]:
        status = "lights out. asleep until 06:00."
    elif sick:
        status = "sick from neglect. it needs a commit."
    elif s["today_count"] == 0:
        status = "hungry. nothing shipped yet today."
    else:
        status = "fed and content."
    return dict(ashes=ashes, hunger=hunger, happy=happy, poop=poop, sick=sick, status=status)


def scale_for(sparks: int) -> float:
    """Pixel size grows with the year's sparks: 4 for a fresh egg, 10 for a phoenix."""
    return round(4 + 6 * min(1, sparks / STAGES[-1][1]), 2)


def stage_for(sparks: int) -> int:
    return max(k for k, (_, need) in enumerate(STAGES) if sparks >= need)


def height_px(sparks: int) -> float:
    return P.size(P.PET[P.PET_ORDER[stage_for(sparks)]])[1] * scale_for(sparks)


def colourise(rows: list[str]) -> dict:
    """Outline sprite -> filled colour sprite: flood-fill the outside, everything enclosed becomes body."""
    w, h = P.size(rows)
    cell = lambda x, y: rows[y][x] if x < len(rows[y]) else "."
    outside, stack = set(), [(x, y) for x in range(-1, w + 1) for y in (-1, h)] + [(x, y) for y in range(h) for x in (-1, w)]
    while stack:
        x, y = stack.pop()
        if (x, y) in outside or not (-1 <= x <= w and -1 <= y <= h):
            continue
        if 0 <= x < w and 0 <= y < h and cell(x, y) != ".":
            continue
        outside.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    px = {}
    for y in range(h):
        for x in range(w):
            c = cell(x, y)
            if c == "e":  # kawaii eyes: a glint in the top-left pixel
                glint = cell(x - 1, y) != "e" and (y == 0 or cell(x, y - 1) != "e")
                px[(x, y)] = GLINT if glint else EYE
            elif c == "#":
                px[(x, y)] = OUTLINE
            elif c == "c":
                px[(x, y)] = BLUSH
            elif c == "b":
                px[(x, y)] = BEAK
            elif c == "o":
                px[(x, y)] = ACCENT
            elif (x, y) not in outside:
                px[(x, y)] = SHADE if y > h * .62 else BODY
    return px


def _rects(px, sc, ox, oy):
    return P.rects(px, {c: c for c in set(px.values())}, sc, ox, oy)


def _chamber(s: dict, n: dict, T: dict) -> str:
    x, y, w, h = 36, 74, 436, 418
    floor = y + h - 34
    out = []
    # body of the chamber: cold glass over graph paper
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#glass)" stroke="{T["rule"]}" stroke-width="2" shape-rendering="geometricPrecision"/>')
    out.append(f'<rect x="{x + 8}" y="{y + 8}" width="{w - 16}" height="{h - 16}" rx="12" fill="url(#graph)" shape-rendering="geometricPrecision"/>')
    for bx, by in [(x + 14, y + 14), (x + w - 20, y + 14), (x + 14, y + h - 20), (x + w - 20, y + h - 20)]:
        out.append(f'<rect x="{bx}" y="{by}" width="6" height="6" fill="#3a4466"/>')
    # ruler, measured up from the floor
    rx = x + 30
    out.append(f'<rect x="{rx}" y="{y + 30}" width="1" height="{floor - y - 30}" fill="#55608a"/>')
    for k in range(0, int((floor - y - 34) / CM) + 1):
        ty = floor - k * CM
        big = k % 5 == 0
        out.append(f'<rect x="{rx}" y="{ty}" width="{10 if big else 5}" height="1" fill="#55608a"/>')
        if big and k:
            out.append(P.bitmap_text(str(k), "#6d78a3", 1, rx - 4, ty - 3, "end"))
    out.append(P.bitmap_text("CM", "#6d78a3", 1, rx - 4, y + 22, "end"))
    out.append(f'<rect x="{x + 8}" y="{floor}" width="{w - 16}" height="2" fill="#3a4466"/>')
    out.append(f'<rect x="{x + 8}" y="{floor + 2}" width="{w - 16}" height="{y + h - 10 - floor}" fill="#151a2e"/>')

    # drifting particles, the same amber as the culture plate
    rnd = random.Random(3)
    for _ in range(16):
        px, py = rnd.uniform(x + 50, x + w - 20), rnd.uniform(floor - 40, floor - 6)
        dur = rnd.uniform(5, 11)
        out.append(f'<rect width="3" height="3" fill="{rnd.choice(AMBER)}" opacity="0">'
                   f'<animateMotion path="M{px:.0f},{py:.0f} q{rnd.uniform(-20, 20):.0f},-120 {rnd.uniform(-30, 30):.0f},-{rnd.uniform(220, 320):.0f}" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0;.9;.6;0" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></rect>')

    cx = x + w / 2 + 14
    if n["ashes"]:
        rnd2 = random.Random(11)
        ash = {(gx, gy): rnd2.choice(["#3d3d48", "#4b4b57", "#5c5c6a", "#2d2d36"]) for gy in range(-3, 1) for gx in range(-12, 13) if (gx / 12) ** 2 + ((gy - 1) / 4) ** 2 <= 1}
        out.append(_rects(ash, 5, cx, floor - 3))
        egg = colourise(P.PET["egg"])
        out.append(f'<g>{_rects(egg, 4, cx - 32, floor - 66)}<animate attributeName="opacity" values=".55;1;.55" dur="2.6s" repeatCount="indefinite"/></g>')
        out.append(f'<circle cx="{cx}" cy="{floor - 30}" r="60" fill="url(#ember)"/>')
        height = height_px(0)
    else:
        sc = scale_for(s["sparks"])
        rows = P.PET[P.PET_ORDER[s["stage"]]]
        pw, ph = P.size(rows)
        top = floor - ph * sc
        height = ph * sc
        out.append(f'<ellipse cx="{cx}" cy="{floor + 1}" rx="{pw * sc * .45:.0f}" ry="5" fill="#000" opacity=".35" shape-rendering="geometricPrecision"/>')
        normal = _rects(colourise(rows), sc, -pw * sc / 2, 0)
        if s["night"]:
            out.append(f'<g transform="translate({cx:.0f} {top:.0f})">{_rects(colourise(P.sleeping(rows)), sc, -pw * sc / 2, 0)}</g>')
            out += [f'<g opacity="0">{P.bitmap_text("Z", "#c9cde0", 2 + k % 2, 0, 0)}<animateMotion path="M{cx + pw*sc/2:.0f},{top + 10:.0f} l18,-34" dur="3s" begin="{k}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="0;1;1;0" dur="3s" begin="{k}s" repeatCount="indefinite"/></g>' for k in range(3)]
        else:
            closed = _rects(colourise(P.blink(rows)), sc, -pw * sc / 2, 0)
            steps = [0, 10, 20, 30, 40, 30, 20, 10, 0, -10, -20, -30, -40, -30, -20, -10]
            flips = [1 if steps[(k + 1) % len(steps)] >= steps[k] else -1 for k in range(len(steps))]
            dur = len(steps) * .55
            walk = ";".join(f"{v} {(-6 if k % 2 else 0)}" for k, v in enumerate(steps))
            flip = ";".join(f"{f} 1" for f in flips)
            out.append(f'<g transform="translate({cx:.0f} {top:.0f})"><g>'
                       f'<animateTransform attributeName="transform" type="translate" values="{walk}" dur="{dur:.1f}s" calcMode="discrete" repeatCount="indefinite"/>'
                       f'<g><animateTransform attributeName="transform" type="scale" values="{flip}" dur="{dur:.1f}s" calcMode="discrete" repeatCount="indefinite"/>'
                       f'<g>{normal}<animate attributeName="opacity" values="1;0;1" keyTimes="0;.92;.97" dur="3.4s" calcMode="discrete" repeatCount="indefinite"/></g>'
                       f'<g opacity="0">{closed}<animate attributeName="opacity" values="0;1;0" keyTimes="0;.92;.97" dur="3.4s" calcMode="discrete" repeatCount="indefinite"/></g>'
                       f'</g></g></g>')
            if s["today_count"] > 0:
                out.append(f'<g opacity="0">{P.sprite(P.HEART, "#ff6b8a", 3, 0, 0)}<animateMotion path="M{cx + pw*sc/2:.0f},{top:.0f} l6,-30" dur="4s" repeatCount="indefinite"/>'
                           f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.1;.4;.5;1" dur="4s" repeatCount="indefinite"/></g>')
        for k in range(n["poop"]):
            out.append(P.sprite(P.POOP, "#8a6a4a", 3, x + w - 60 - k * 26, floor - 21))

    # height measurement: dashed line across the glass at the top of the specimen
    mt = floor - height
    out.append(f'<line x1="{rx + 12}" y1="{mt:.0f}" x2="{x + w - 22}" y2="{mt:.0f}" stroke="{T["orange"]}" stroke-dasharray="4 4" opacity=".8"/>')
    out.append(f'<rect x="{x + w - 118}" y="{mt - 20:.0f}" width="96" height="16" fill="#10131f" opacity=".8"/>')
    out.append(P.bitmap_text(f"H {height / CM:.1f} CM", T["orange"], 1.5, x + w - 26, mt - 17, "end"))
    if s["night"] and not n["ashes"]:
        out.append(f'<rect x="{x + 8}" y="{y + 8}" width="{w - 16}" height="{h - 16}" rx="12" fill="#05060c" opacity=".45" shape-rendering="geometricPrecision"/>')
    # glass glare
    out.append(f'<polygon points="{x + w - 150},{y + 8} {x + w - 110},{y + 8} {x + w - 230},{y + h - 8} {x + w - 270},{y + h - 8}" fill="#fff" opacity=".035"/>')
    # name plate
    out.append(f'<rect x="{x + w/2 - 120}" y="{y + h - 26}" width="240" height="18" fill="#1d2238" stroke="#3a4466"/>')
    out.append(P.bitmap_text(f"SPECIMEN 01  EMBI  {STAGES[s['stage']][0] if not n['ashes'] else 'egg'}".upper(), "#c9cde0", 1.5, x + w / 2, y + h - 22, "middle"))
    return "".join(out)


def _bar(x, y, frac, T, cells=24):
    on = round(max(0, min(1, frac)) * cells)
    return "".join(f'<rect x="{x + k * 9}" y="{y}" width="7" height="12" fill="{T["orange"] if k < on else T["faint"]}"/>' for k in range(cells))


def _log(s: dict, n: dict, T: dict) -> str:
    x0, out = 512, []
    out.append(P.bitmap_text("OBSERVATION LOG", T["dim"], 1.5, x0, 76))
    out.append(f'<text x="{x0}" y="{110}" font-size="14" fill="{T["fg"]}">{escape(n["status"])}</text>')

    nxt = s["next_need"]
    prev = STAGES[s["stage"]][1]
    growth = 1 if nxt is None else (s["sparks"] - prev) / (nxt - prev)
    vitals = [("HUNGER", n["hunger"] / 4, f"{n['hunger']}/4"), ("HAPPY", n["happy"] / 4, f"{n['happy']}/4"),
              ("GROWTH", growth, f"{s['sparks']}/{nxt}" if nxt else "max")]
    for k, (lab, frac, val) in enumerate(vitals):
        y = 132 + k * 24
        out.append(P.bitmap_text(lab, T["dim"], 1.5, x0, y + 1))
        out.append(_bar(x0 + 86, y, frac, T))
        out.append(f'<text x="{x0 + 86 + 24*9 + 10}" y="{y + 11}" font-size="12" fill="{T["fg"]}">{val}</text>')

    # growth chart: height at the end of each of the last 52 weeks
    days = s["data"]["days"]
    today = s["today"]
    series = []
    for k in range(52):
        end = today - dt.timedelta(days=(51 - k) * 7)
        sp = sum(days.get((end - dt.timedelta(days=i)).isoformat(), 0) for i in range(365))
        series.append(height_px(sp))
    gx, gy, gw, gh = x0, 222, 452, 140
    top_h = height_px(STAGES[-1][1])
    out.append(P.bitmap_text("HEIGHT, LAST 52 WEEKS", T["dim"], 1.5, gx, gy - 16))
    out.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="{T["panel"]}" stroke="{T["rule"]}"/>')
    for k in range(1, 10):
        out.append(f'<rect x="{gx + k * gw / 10:.0f}" y="{gy}" width="1" height="{gh}" fill="{T["faint"]}" opacity=".5"/>')
    yv = lambda hpx: gy + gh - 8 - (hpx / top_h) * (gh - 22)
    for k, (name, need) in enumerate(STAGES[1:], 1):
        ty = yv(height_px(need))
        out.append(f'<line x1="{gx}" y1="{ty:.0f}" x2="{gx + gw}" y2="{ty:.0f}" stroke="{T["dim"]}" stroke-dasharray="2 4" opacity=".6"/>')
        out.append(P.bitmap_text(name, T["dim"], 1, gx + gw - 6, ty - 8, "end"))
    pts = []
    for k, hpx in enumerate(series):
        px = gx + 6 + k * (gw - 12) / 51
        if pts:
            pts.append(f"{px:.1f},{pts[-1].split(',')[1]}")
        pts.append(f"{px:.1f},{yv(hpx):.1f}")
    out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{T["orange"]}" stroke-width="2"/>')
    lx, ly = gx + gw - 6, yv(series[-1])
    out.append(f'<circle cx="{lx}" cy="{ly:.1f}" r="4" fill="{T["orange"]}" shape-rendering="geometricPrecision"/>'
               f'<circle cx="{lx}" cy="{ly:.1f}" r="4" fill="none" stroke="{T["orange"]}" shape-rendering="geometricPrecision"><animate attributeName="r" values="4;11" dur="1.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;0" dur="1.6s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="{gx}" y="{gy + gh + 16}" font-size="11" fill="{T["dim"]}">52 weeks ago</text>'
               f'<text x="{gx + gw}" y="{gy + gh + 16}" font-size="11" fill="{T["dim"]}" text-anchor="end">now, {series[-1] / CM:.1f} cm</text>')

    # recent days, written like lab notes
    out.append(P.bitmap_text("NOTES", T["dim"], 1.5, x0, 408))
    for k in range(5):
        d = today - dt.timedelta(days=k)
        v = days.get(d.isoformat(), 0)
        if v:
            note = f"fed {v} spark{'s' if v != 1 else ''}" + (" so far" if k == 0 else "") + ("." if v < 10 else ". visibly grew.")
        else:
            note = "nothing yet today." if k == 0 else "no food. went hungry."
        out.append(f'<text x="{x0}" y="{434 + k*20}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">'
                   f'day {s["age_days"] - k:<5}<tspan fill="{T["fg"] if v else T["dim"]}">{escape(note)}</tspan></text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    n = needs(s)
    defs = ('<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a2140"/><stop offset="1" stop-color="#121729"/></linearGradient>'
            '<pattern id="graph" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#141a31"/>'
            '<rect width="10" height="1" fill="#1d2542"/><rect width="1" height="10" fill="#1d2542"/></pattern>'
            '<radialGradient id="ember"><stop offset="0" stop-color="#ff8a2a" stop-opacity=".35"/><stop offset="1" stop-color="#ff8a2a" stop-opacity="0"/></radialGradient>')
    return sheet(1000, 560, theme, 2, "specimen chamber", s["sync"], _chamber(s, n, T) + _log(s, n, T), defs)
