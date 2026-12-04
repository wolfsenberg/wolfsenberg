"""Sheet 02: tech stack as a payload manifest, current focus, and every language ranked by code."""
from __future__ import annotations

import textwrap
from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, sheet

MANIFEST = [
    ("WB-100", "languages", "TypeScript, JavaScript, PHP, Rust, Java, Python, C++, HTML, CSS"),
    ("WB-200", "web", "React, Next.js, Vue, Laravel, Node.js, Express, FastAPI, Flask, Tailwind, Vite"),
    ("WB-300", "data", "MySQL, MongoDB, Firebase, Supabase, TensorFlow"),
    ("WB-400", "cloud, tooling", "AWS, Google Cloud, Vercel, Docker, Git, GitHub, GitLab, npm, pnpm"),
    ("WB-500", "iot", "Arduino C++, MQTT over Mosquitto"),
    ("WB-600", "creative", "Photoshop, Premiere Pro, After Effects"),
    ("WB-700", "also", "JWT, Filament, Pandas, NumPy"),
]
OBJECTIVES = [
    ("web systems", "full-stack platforms, APIs, dashboards and database-driven apps"),
    ("iot", "Arduino builds, MQTT workflows, automation and connected devices"),
    ("cloud", "AWS and Google Cloud deployments, documentation, compliance"),
    ("creative tech", "UI assets, video editing, motion graphics, community visuals"),
    ("leadership", "planning, coordination, documentation and delivery"),
]
MOTTO = "Being a generalist isn't a weakness. It's the reason I lead."


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    out = []
    # manifest table
    x0, x1, x2, xr = 32, 120, 250, 610
    y = 76
    out.append(P.bitmap_text("STACK", T["dim"], 1.5, x0, y))
    y += 22
    out.append(f'<rect x="{x0}" y="{y}" width="{xr - x0}" height="24" fill="{T["panel"]}" stroke="{T["rule"]}"/>')
    for x, h in [(x0 + 10, "P/N"), (x1 + 10, "CLASS"), (x2 + 10, "CONTENTS")]:
        out.append(P.bitmap_text(h, T["dim"], 1.5, x, y + 7))
    y += 24
    for pn, cls, items in MANIFEST:
        lines = textwrap.wrap(items, 45)
        h = 14 + 18 * len(lines)
        out.append(f'<rect x="{x0}" y="{y}" width="{xr - x0}" height="{h}" fill="none" stroke="{T["rule"]}"/>')
        out.append(f'<text x="{x0 + 10}" y="{y + 21}" font-size="12.5" fill="{T["dim"]}">{pn}</text>')
        out.append(f'<text x="{x1 + 10}" y="{y + 21}" font-size="12.5" fill="{T["fg"]}">{escape(cls)}</text>')
        for k, ln in enumerate(lines):
            out.append(f'<text x="{x2 + 10}" y="{y + 21 + k*18}" font-size="12.5" fill="{T["dim"] if k else T["fg"]}">{escape(ln)}</text>')
        y += h
    for x in (x1, x2):
        out.append(f'<rect x="{x}" y="98" width="1" height="{y - 98}" fill="{T["rule"]}"/>')
    table_end = y

    # objectives
    ox = 650
    oy = 76
    out.append(P.bitmap_text("CURRENT FOCUS", T["dim"], 1.5, ox, oy))
    oy += 34
    for name, desc in OBJECTIVES:
        out.append(f'<rect x="{ox}" y="{oy - 6}" width="8" height="1" fill="{T["dim"]}"/>')
        out.append(f'<text x="{ox + 18}" y="{oy - 1}" font-size="13" font-weight="700" fill="{T["fg"]}">{escape(name)}</text>')
        for k, ln in enumerate(textwrap.wrap(desc, 40)):
            out.append(f'<text x="{ox + 18}" y="{oy + 18 + k*17}" font-size="12" fill="{T["dim"]}">{escape(ln)}</text>')
        oy += 18 + 17 * len(textwrap.wrap(desc, 40)) + 14

    # every language in my repositories, ranked by bytes of code; redrawn from the API on each build
    ly = max(table_end, oy) + 40
    out.append(f'<rect x="{x0}" y="{ly - 18}" width="{1000 - 2*x0}" height="1" fill="{T["rule"]}"/>')
    out.append(P.bitmap_text("LANGUAGES, RANKED BY CODE IN MY " + ("REPOSITORIES" if s["private"] else "PUBLIC REPOSITORIES"), T["dim"], 1.5, x0, ly))
    out.append(P.bitmap_text(f"{len(s['all_langs'])} IN USE", T["dim"], 1.5, 1000 - x0, ly, "end"))
    langs = s["all_langs"]
    cols = 4
    per = -(-len(langs) // cols) if langs else 0
    colw = (1000 - 2 * x0) / cols
    top_share = langs[0][1] if langs else 1
    ly += 30
    for i, (name, share) in enumerate(langs):
        c, r = divmod(i, per)
        lx, yy = x0 + c * colw, ly + r * 22
        first = i == 0
        out.append(f'<text x="{lx:.0f}" y="{yy}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">{i + 1:02d}  '
                   f'<tspan fill="{T["fg"]}" font-weight="{700 if i < 3 else 400}">{escape(name)}</tspan></text>')
        pct = f"{share * 100:.1f}%" if share >= .001 else "<0.1%"
        out.append(f'<text x="{lx + colw - 22:.0f}" y="{yy}" font-size="11.5" fill="{T["dim"]}" text-anchor="end">{escape(pct)}</text>')
        bw = max(1, round((colw - 60) * share / top_share))
        out.append(f'<rect x="{lx + 34:.0f}" y="{yy + 5}" width="{bw}" height="2" fill="{T["fg"] if i < 3 else T["mute"]}"/>')
    ly += per * 22

    # motto, set like a mission statement under both columns
    my = ly + 30
    out.append(f'<rect x="{x0}" y="{my - 22}" width="{1000 - 2*x0}" height="1" fill="{T["rule"]}"/>')
    out.append(P.bitmap_text("MOTTO", T["dim"], 1.5, x0, my - 4))
    out.append(f'<text x="{x0 + 190}" y="{my + 6}" font-size="14" font-style="italic" fill="{T["fg"]}">{escape(MOTTO)}</text>')
    return sheet(1000, my + 36, theme, 2, "tech stack", s["sync"], "".join(out))
