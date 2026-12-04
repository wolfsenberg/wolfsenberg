"""Sheet 06: sanctum seals. Cosmetic records of real GitHub activity, not credentials."""
from __future__ import annotations

import math
from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, gray, sheet


def patches(s: dict):
    t = s["data"]["totals"]
    return [
        ("commits", "forge", "commits", t["commits"], [250, 1500, 6000]),
        ("prs", "pact", "pull requests", t["prs"], [25, 150, 600]),
        ("oracle", "oracle", "reviews", t["reviews"], [10, 75, 300]),
        ("issues", "ward", "issues opened", t["issues"], [25, 100, 400]),
        ("streak", "vigil", "active days", s["active_days"], [90, 365, 1000]),
        ("ascension", "ascension", "forms reached", s["stage"] + 1, [2, 3, 5]),
    ]


def _ink(c: str, T: dict) -> str:
    v = int(gray(c)[1:3],16)
    if T["bg"] == "#ffffff":
        v = 255-v
    return f"#{v:02x}{v:02x}{v:02x}"


def _glyph(icon, cx, cy, T, earned):
    ink = T["fg"] if earned else T["mute"]
    if icon == "oracle":
        return (f'<path d="M{cx-24},{cy} Q{cx},{cy-29} {cx+24},{cy} Q{cx},{cy+29} {cx-24},{cy} Z" fill="none" stroke="{ink}" stroke-width="2"/>'
                f'<path d="M{cx},{cy-12} l7,12 -7,12 -7,-12 Z" fill="{ink}"/>')
    if icon == "ascension":
        return (f'<path d="M{cx-18},{cy-22} l14,9 h8 l14,-9 -3,31 -15,13 -15,-13 Z" fill="none" stroke="{ink}" stroke-width="2"/>'
                f'<path d="M{cx-11},{cy} l7,3 M{cx+11},{cy} l-7,3 M{cx},{cy+8} v6" stroke="{ink}" stroke-width="2"/>')
    palette = {k:_ink(v,T) for k,v in P.ICON_PAL.items()} if earned else T["mute"]
    return P.sprite(P.ICONS[icon],palette,3,cx-18,cy-18)


def _patch(i, x, y, icon, name, unit, value, thresholds, T):
    w, h = 296, 230
    cx, cy, r = x+w/2, y+99, 48
    tier = sum(value >= q for q in thresholds)
    nxt = thresholds[tier] if tier < len(thresholds) else None
    previous = thresholds[tier-1] if tier else 0
    progress = 1 if nxt is None else min(1,(value-previous)/(nxt-previous))
    ink = T["fg"] if tier else T["mute"]
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{T["panel"]}" stroke="{T["rule"]}"/>',
           P.bitmap_text(name,T["fg"],1.5,x+16,y+16),
           f'<text x="{x+w-16}" y="{y+27}" font-size="11" fill="{T["dim"]}" text-anchor="end">{"I"*tier or "LOCKED"}</text>',
           f'<g shape-rendering="geometricPrecision"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{T["bg"]}" stroke="{ink}"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{r-6}" fill="none" stroke="{T["faint"]}"/>']
    # Twenty-four etched segments show progress toward the next tier.
    for k in range(24):
        a = math.tau*k/24-math.pi/2
        x1,y1 = cx+55*math.cos(a),cy+55*math.sin(a)
        x2,y2 = cx+60*math.cos(a),cy+60*math.sin(a)
        out.append(f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" stroke="{T["fg"] if k<round(progress*24) else T["faint"]}" stroke-width="2"/>')
    out.append('</g>')
    out.append(_glyph(icon,cx,cy,T,tier>0))
    for k in range(3):
        xx = cx+(k-1)*16
        out.append(f'<path d="M{xx},{cy+69} l4,4 -4,4 -4,-4 Z" fill="{T["fg"] if k<tier else T["faint"]}"/>')
    out.append(f'<text x="{x+16}" y="{y+201}" font-size="18" font-weight="700" fill="{T["fg"]}">{value:,} <tspan font-size="12" font-weight="400" fill="{T["dim"]}">{escape(unit)}</tspan></text>')
    hint = f'Next tier: {nxt:,}' if nxt is not None else 'All three tiers earned'
    out.append(f'<text x="{x+16}" y="{y+220}" font-size="11" fill="{T["dim"]}">{hint}</text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    ps = patches(s)
    earned = sum(value >= th[0] for *_,value,th in ps)
    out = [f'<text x="32" y="84" font-size="13" fill="{T["fg"]}">{earned} of {len(ps)} seals awakened. Three diamonds mark the tier.</text>',
           f'<text x="32" y="108" font-size="12" fill="{T["dim"]}">Personal GitHub milestones, not certifications. Seals do not accelerate fox growth.</text>']
    for i,(icon,name,unit,value,th) in enumerate(ps):
        row,col = divmod(i,3)
        out.append(_patch(i,32+col*320,132+row*246,icon,name,unit,value,th,T))
    out.append(f'<text x="32" y="638" font-size="12" fill="{T["dim"]}">Forge / commits   Pact / PRs   Oracle / reviews   Ward / issues   Vigil / active days   Ascension / forms</text>')
    return sheet(1000,660,theme,6,"sanctum seals",s["sync"],"".join(out))
