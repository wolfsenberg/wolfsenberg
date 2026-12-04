"""Sheet 05: the sanctum. embi, an original pixel kitsune, gains tails with contributions and turns around in its chamber."""
from __future__ import annotations

import datetime as dt
import bisect
import math
import random
from xml.sax.saxutils import escape

from . import fox as FX
from . import pixel as P
from .data import STAGES, EVOLUTION_DAYS, stage_for, evolution_progress
from .frame import THEMES, sheet

FLAME = [".#.", "##.", "###", "###", ".#."]
SLOT = .5
CYCLE = ["front"] * 12 + ["right"] * 5 + ["back"] * 4 + ["left"] * 5 + ["front"] * 6
BLINKS = {5, 28}

MOTION = """<style>
@keyframes embi-breathe {0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}
@keyframes embi-orbit {to{transform:rotate(360deg)}}
@keyframes embi-drift {0%,100%{transform:translateY(0);opacity:.3}50%{transform:translateY(-12px);opacity:.85}}
@keyframes embi-shimmer {0%,100%{opacity:.2}50%{opacity:.7}}
.breathe {animation:embi-breathe 4s cubic-bezier(.77,0,.175,1) infinite}
.orbit {animation:embi-orbit 90s linear infinite;transform-origin:254px 316px}
.drift {animation:embi-drift 6s cubic-bezier(.77,0,.175,1) infinite}
.shimmer {animation:embi-shimmer 7s cubic-bezier(.77,0,.175,1) infinite}
@media(prefers-reduced-motion:reduce){
 .breathe,.orbit,.drift,.shimmer{animation:none!important}
 .fox-pose{animation:none!important;opacity:0!important}
 .fox-pose.rest{opacity:1!important}
}
</style>"""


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


def scale_for(stage: int) -> float:
    w, h = FX.size(stage)
    return round(min(356 / w, 280 / h, 4), 2)


def _rects(px, sc, ox, oy):
    return P.rects(px, {c: c for c in set(px.values())}, sc, ox, oy)


def _fox(s, n, cx, floor):
    st = s["stage"]
    sc = scale_for(st)
    w, h = FX.size(st)
    ox, oy = cx - w * sc / 2, floor - h * sc
    if n["dormant"]:
        keys = [("front", True, 0)]
    elif s["night"]:
        keys = [("front", True, sw) for sw in (0, 3, 0, -3)]
    else:
        keys = [(view, view == "front" and i in BLINKS, (0, 3, 0, -3)[i % 4]) for i, view in enumerate(CYCLE)]
    out, styles = [], []
    for j, key in enumerate(dict.fromkeys(keys)):
        name = f"embi-{st}-pose-{j}"
        stops = [(i * 100 / len(keys), k == key) for i, k in enumerate(keys)] + [(100, keys[0] == key)]
        styles.append("@keyframes " + name + "{" + "".join(f"{pct:.4f}%{{opacity:{int(on)}}}" for pct, on in stops) + "}")
        rest = " rest" if key == keys[0] else ""
        out.append(f'<g class="fox-pose{rest}" opacity="{int(key == keys[0])}" style="animation:{name} {SLOT * len(CYCLE)}s steps(1,end) infinite">'
                   f'{_rects(FX.pixels(st, key[0], key[1], key[2]), sc, ox, oy)}</g>')
    opacity = '.55' if n["dormant"] else '1'
    return f'<style>{"".join(styles)}</style><g class="breathe" opacity="{opacity}">{"".join(out)}</g>', oy, sc


def _backdrop(stage: int, floor: int) -> str:
    """A quiet shrine becomes a broken celestial seal around a dark eclipse."""
    cx, cy = 254, 316
    out = []
    rnd = random.Random(41)
    for k in range(65):
        x, y = rnd.randrange(50, 458), rnd.randrange(142, floor - 12)
        out.append(f'<rect class="shimmer" style="animation-delay:-{k % 7}s" x="{x}" y="{y}" width="{1 + (k % 13 == 0)}" height="1" fill="#929292" opacity=".4"/>')
    # Stone gate: a shrine outline, never a competing focal point.
    out += [f'<path d="M103,{floor} V210 L92,197 H416 L405,210 V{floor} M84,181 Q254,206 424,181 M94,209 H414" '
            f'fill="none" stroke="#242424" stroke-width="8" shape-rendering="geometricPrecision"/>',
            '<path d="M118,211 V261 M390,211 V261" stroke="#454545" stroke-width="1"/>']
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{112 + stage * 4}" fill="url(#sanctum-moon)" stroke="#454545" shape-rendering="geometricPrecision"/>')
    if stage >= 2:
        out.append(f'<circle cx="{cx + 8}" cy="{cy - 5}" r="{90 + stage * 6}" fill="#050505" shape-rendering="geometricPrecision"/>')
    out.append('<g class="orbit" fill="none" shape-rendering="geometricPrecision">')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="155" stroke="#4b4b4b" stroke-dasharray="2 12"/>')
    if stage >= 2:
        out.append(f'<circle cx="{cx}" cy="{cy}" r="163" stroke="#707070" stroke-width="1" stroke-dasharray="52 16 3 16"/>')
    for k in range(8 + stage * 2):
        a = math.tau * k / (8 + stage * 2)
        x, y = cx + 155 * math.cos(a), cy + 155 * math.sin(a)
        out.append(f'<path d="M{x-3:.1f},{y:.1f} l3,-5 3,5 -3,5 Z" stroke="#b8b8b8" stroke-width="1"/>')
    out.append('</g>')
    if stage >= 3:
        # Floating fragments / interrupted rays replace the soft early moonlight.
        for k, (x, y) in enumerate([(90,290),(414,267),(115,406),(400,420),(152,178),(355,173)]):
            out.append(f'<g class="drift" style="animation-delay:-{k}s"><path d="M{x},{y-14} l7,20 -8,13 -5,-18 Z" fill="#151515" stroke="#818181"/></g>')
        out.append('<g class="shimmer" fill="none" stroke="#bcbcbc" stroke-width="1" shape-rendering="geometricPrecision">'
                   '<path d="M254,145 v24 M244,157 h20 M65,316 h22 M421,316 h22"/>'
                   '<path d="M145,208 l-12,-15 M363,208 l12,-15"/></g>')
    if stage == 4:
        out.append('<circle class="shimmer" cx="254" cy="316" r="132" fill="none" stroke="#ffffff" stroke-width="2" shape-rendering="geometricPrecision"/>')
    return "".join(out)


def _chamber(s: dict, n: dict, T: dict) -> str:
    x, y, w, h = 36, 74, 436, 516
    floor, cx = 516, 254
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#050505" stroke="{T["rule"]}"/>',
           f'<rect x="{x+6}" y="{y+6}" width="{w-12}" height="{h-12}" fill="none" stroke="#242424"/>',
           '<g clip-path="url(#sanctum-clip)">', _backdrop(s["stage"], floor)]
    # An engraved floor circle and a low horizon ground the creature.
    out.append(f'<path d="M42,{floor} H466" stroke="#3a3a3a"/>')
    out.append(f'<ellipse cx="{cx}" cy="{floor+1}" rx="156" ry="18" fill="#0b0b0b" stroke="#414141" shape-rendering="geometricPrecision"/>')
    out.append(f'<ellipse cx="{cx}" cy="{floor+1}" rx="132" ry="12" fill="none" stroke="#242424" shape-rendering="geometricPrecision"/>')
    fox, top, sc = _fox(s, n, cx, floor - 4)
    fw = FX.size(s["stage"])[0] * sc
    out.append(f'<ellipse cx="{cx}" cy="{floor+2}" rx="{fw*.32:.0f}" ry="6" fill="#000" shape-rendering="geometricPrecision"/>')
    out.append(fox)
    if not n["dormant"]:
        rnd = random.Random(5)
        for k in range(3 + s["stage"] * 2):
            fx = rnd.uniform(cx-fw*.52, cx+fw*.52)
            fy = rnd.uniform(max(178, top+8), floor-35)
            out.append(f'<g class="drift" style="animation-delay:-{k*.6:.1f}s">'
                       f'<circle cx="{fx:.0f}" cy="{fy:.0f}" r="8" fill="#fff" opacity=".08" shape-rendering="geometricPrecision"/>'
                       f'{P.sprite(FLAME,"#e8e8e8",1.5,fx-2,fy-4)}</g>')
    out.append('</g>')
    tails = FX.TAILS[s["stage"]]
    out.append(P.bitmap_text("SPECIMEN 01", "#8a8a8a", 1.5, x+20, y+20))
    out.append(P.bitmap_text("EMBI", "#fff", 3, x+20, y+36))
    out.append(P.bitmap_text(f"TAILS {tails}/9", "#aaa", 1.5, x+w-20, y+20, "end"))
    for k in range(9):
        out.append(f'<rect x="{x+w-20-(9-k)*9+3}" y="{y+38}" width="5" height="16" fill="{"#fff" if k<tails else "#262626"}"/>')
    out.append(P.bitmap_text(STAGES[s["stage"]][0], "#fff", 2, x+20, floor+28))
    out.append(f'<text x="{x+20}" y="{floor+55}" font-size="11" fill="#a3a3a3">FORM {s["stage"]+1:02d} / {len(STAGES):02d}  |  {"CELESTIAL" if s["stage"]==4 else "ASCENDING"}</text>')
    return "".join(out)


def _bar(x, y, frac, T, cells=24):
    on = round(max(0, min(1, frac)) * cells)
    return "".join(f'<rect x="{x + k * 9}" y="{y}" width="7" height="12" fill="{T["fg"] if k < on else T["faint"]}"/>' for k in range(cells))


def _log(s: dict, n: dict, T: dict) -> str:
    x0, out = 512, []
    out.append(P.bitmap_text("OBSERVATION LOG", T["dim"], 1.5, x0, 76))
    out.append(f'<text x="{x0}" y="110" font-size="14" fill="{T["fg"]}">{escape(n["status"])}</text>')

    nxt = s["next_need"]
    nd = s["next_days"]
    out.append(f'<text x="{x0}" y="138" font-size="14" fill="{T["fg"]}">{s["stage_name"].title()} / form {s["stage"]+1} of {len(STAGES)}</text>')
    vitals = [("LIFETIME", s["sparks"] / nxt if nxt else 1, f"{s['sparks']:,}/{nxt:,}" if nxt else f"{s['sparks']:,}"),
              ("ACTIVE DAYS", s["active_days"] / nd if nd else 1, f"{s['active_days']:,}/{nd:,}" if nd else f"{s['active_days']:,}")]
    for k, (lab, frac, val) in enumerate(vitals):
        yy = 158 + k * 28
        out.append(P.bitmap_text(lab,T["dim"],1.5,x0,yy+1))
        out.append(_bar(x0+106,yy,frac,T,20))
        out.append(f'<text x="{x0+298}" y="{yy+11}" font-size="12" fill="{T["fg"]}">{val}</text>')
    out.append(f'<text x="{x0}" y="232" font-size="12" fill="{T["dim"]}">Hunger {n["hunger"]}/4   Mood {n["happy"]}/4   Growth {evolution_progress(s["sparks"],s["active_days"]):.0%}</text>')
    out.append(f'<text x="{x0}" y="253" font-size="12" fill="{T["fg"]}">Both growth gates are required. Forms never expire.</text>')

    # tails at the end of each of the last 52 weeks
    days = s["data"]["days"]
    today = s["today"]
    ordered = sorted(days)
    contributions, activity = [0], [0]
    for d in ordered:
        contributions.append(contributions[-1]+days[d])
        activity.append(activity[-1]+int(days[d]>0))
    series = []
    for k in range(52):
        end = today - dt.timedelta(days=(51-k)*7)
        i = bisect.bisect_right(ordered,end.isoformat())
        series.append(FX.TAILS[stage_for(contributions[i],activity[i])])
    gx, gy, gw, gh = x0, 294, 452, 140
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

    out.append(P.bitmap_text("NOTES", T["dim"], 1.5, x0, 480))
    for k in range(5):
        d = today - dt.timedelta(days=k)
        v = days.get(d.isoformat(), 0)
        if v:
            note = f"{v} contribution{'s' if v != 1 else ''}" + (" so far" if k == 0 else "") + ("." if v < 10 else ". the foxfire burns brighter.")
        else:
            note = "none yet today." if k == 0 else "no contributions."
        out.append(f'<text x="{x0}" y="{506 + k*20}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">'
                   f'day {s["age_days"] - k:<5}<tspan fill="{T["fg"] if v else T["dim"]}">{escape(note)}</tspan></text>')
    return "".join(out)


def _defs() -> str:
    return (MOTION + '<radialGradient id="sanctum-moon"><stop stop-color="#333"/>'
            '<stop offset=".8" stop-color="#171717"/><stop offset="1" stop-color="#0e0e0e"/></radialGradient>'
            '<clipPath id="sanctum-clip"><rect x="43" y="138" width="422" height="400"/></clipPath>')


def render_final() -> str:
    """Appearance only. No fictional earned stats or changes to the live specimen."""
    s, n = {"stage": len(STAGES)-1, "night": False}, {"dormant": False}
    heading = P.bitmap_text("FINAL FORM / PREVIEW", "#ffffff", 2, 36, 28)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="508" height="642" viewBox="0 0 508 642" '
            'font-family="Consolas,monospace"><title>Embi: Eclipse Deity appearance preview</title>'
            f'<defs>{_defs()}</defs><rect width="508" height="642" fill="#000000"/>'
            f'<g shape-rendering="crispEdges">{heading}{_chamber(s,n,THEMES["dark"])}</g>'
            f'<text x="36" y="618" font-size="11" fill="#a3a3a3">Unlock: {STAGES[-1][1]:,} contributions + {EVOLUTION_DAYS[-1]:,} active days.</text></svg>')


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    n = needs(s)
    footer = (f'Next: {STAGES[s["stage"]+1][0]} at {s["next_need"]:,} lifetime contributions + {s["next_days"]:,} active days.'
              if s["next_need"] else 'Eclipse deity awakened. All nine tails. The seal is complete.')
    return sheet(1000, 652, theme, 5, "sanctum", s["sync"], _chamber(s,n,T)+_log(s,n,T)+
                 f'<text x="36" y="629" font-size="12" fill="{T["dim"]}">{escape(footer)}</text>',_defs())
