"""Sheet 03: selected work. Three public repositories with live stars, forks and last push; the README links them under the sheet."""
from __future__ import annotations

import datetime as dt
import textwrap
from xml.sax.saxutils import escape

from . import pixel as P
from .data import ago
from .frame import THEMES, sheet

PROJECTS = [  # (part number, repo name, tagline, status, description, stack, display name)
    ("WB-310", "LINGAP", "donation transparency", "SHIPPED, DEMO LIVE",
     "Milestone-based aid campaigns with donation records and verification workflows. Full-stack developer on the team.",
     "Next.js, FastAPI, PostgreSQL, Stellar/Soroban", "LINGAP"),
    ("WB-320", "SURROUNDSENSE", "sensor readings to a live map", "PROTOTYPE, IOT INTERNSHIP",
     "Arduino and Python LiDAR prototype: real-time mapping, object detection and visualisation from raw sensor readings.",
     "Arduino C++, Python, LiDAR", "SURROUNDSENSE"),
    ("WB-330", "SaloMed", "healthcare savings, remittance", "HACKATHON MVP, TESTNET",
     "Patient, provider and admin flows with health-dedicated savings and transaction history.",
     "Next.js, FastAPI, PostgreSQL, Stellar/Soroban", "SALOMED"),
]
W = 1000


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    out = []
    gap, x = 18, 32
    cw = (W - 2 * x - 2 * gap) / 3
    top, h = 74, 330
    meta = s.get("featured") or {}
    login = s["data"]["login"]
    for k, (pn, repo, tag, state, desc, stack, name) in enumerate(PROJECTS):
        m = meta.get(repo)
        cx = x + k * (cw + gap)
        out.append(f'<rect x="{cx:.0f}" y="{top}" width="{cw:.0f}" height="{h}" fill="none" stroke="{T["rule"]}"/>')
        out.append(f'<rect x="{cx:.0f}" y="{top}" width="{cw:.0f}" height="26" fill="{T["fg"]}"/>')
        out.append(P.bitmap_text("PUBLIC REPOSITORY", T["bg"], 1.5, cx + 12, top + 8))
        out.append(P.bitmap_text(f"0{k + 1}", T["bg"], 1.5, cx + cw - 12, top + 8, "end"))
        y = top + 50
        out.append(P.bitmap_text(name, T["fg"], 3, cx + 16, y))
        y += 42
        out.append(f'<text x="{cx + 16:.0f}" y="{y}" font-size="13.5" font-weight="700" fill="{T["fg"]}">{escape(tag)}</text>')
        y += 24
        for ln in textwrap.wrap(desc, 40):
            out.append(f'<text x="{cx + 16:.0f}" y="{y}" font-size="12" fill="{T["dim"]}">{escape(ln)}</text>')
            y += 17
        y = top + 206
        out.append(f'<rect x="{cx + 16:.0f}" y="{y - 14}" width="{cw - 32:.0f}" height="1" fill="{T["faint"]}"/>')
        out.append(P.bitmap_text("STACK", T["mute"], 1.5, cx + 16, y))
        for j, ln in enumerate(textwrap.wrap(stack, 36)):
            out.append(f'<text x="{cx + 16:.0f}" y="{y + 26 + j*16}" font-size="12" fill="{T["fg"]}">{escape(ln)}</text>')
        out.append(f'<text x="{cx + 16:.0f}" y="{top + h - 44}" font-size="11.5" fill="{T["dim"]}">{escape(login)}/<tspan fill="{T["fg"]}">{escape(repo)}</tspan></text>')
        if m:
            pushed = dt.datetime.fromisoformat(m["pushed_at"].replace("Z", "+00:00"))
            live = f"{m['stars']} stars   {m['forks']} forks   pushed {ago(pushed, s['now'])} ago"
        else:
            live = "public on GitHub"
        out.append(f'<text x="{cx + 16:.0f}" y="{top + h - 16}" font-size="11.5" fill="{T["dim"]}" xml:space="preserve">{escape(live)}</text>')
        out.append(f'<rect x="{cx + 16:.0f}" y="{top + h - 34}" width="{cw - 32:.0f}" height="1" fill="{T["faint"]}"/>')
        out.append(P.bitmap_text(state, T["dim"], 1, cx + cw - 16, top + 36, "end"))
    out.append(f'<text x="32" y="{top + h + 30}" font-size="12" fill="{T["dim"]}">'
               f'All three are public repositories. Source, live demos and walkthroughs are linked below this sheet.</text>')
    return sheet(W, top + h + 50, theme, 3, "selected work", s["sync"], "".join(out))
