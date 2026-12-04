"""Sheet 03: selected work. Three mission files; the README puts the real links under the sheet."""
from __future__ import annotations

import textwrap
from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, sheet

PROJECTS = [
    ("WB-310", "LINGAP", "donation transparency", "SHIPPED, DEMO LIVE",
     "Milestone-based aid campaigns with donation records and verification workflows. Full-stack developer on the team.",
     "Next.js, FastAPI, PostgreSQL, Stellar/Soroban", "github.com/wolfsenberg/LINGAP"),
    ("WB-320", "SURROUNDSENSE", "sensor readings to a live map", "PROTOTYPE, IOT INTERNSHIP",
     "Arduino and Python LiDAR prototype: real-time mapping, object detection and visualisation from raw sensor readings.",
     "Arduino C++, Python, LiDAR", "github.com/wolfsenberg/SURROUNDSENSE"),
    ("WB-330", "SALOMED", "healthcare savings, remittance", "HACKATHON MVP, TESTNET",
     "Patient, provider and admin flows with health-dedicated savings and transaction history.",
     "Next.js, FastAPI, PostgreSQL, Stellar/Soroban", "github.com/wolfsenberg/SaloMed"),
]
W = 1000


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    out = []
    gap, x = 18, 32
    cw = (W - 2 * x - 2 * gap) / 3
    top, h = 74, 300
    for k, (pn, name, tag, state, desc, stack, url) in enumerate(PROJECTS):
        cx = x + k * (cw + gap)
        out.append(f'<rect x="{cx:.0f}" y="{top}" width="{cw:.0f}" height="{h}" fill="none" stroke="{T["rule"]}"/>')
        out.append(f'<rect x="{cx:.0f}" y="{top}" width="{cw:.0f}" height="26" fill="{T["fg"]}"/>')
        out.append(P.bitmap_text(pn, T["bg"], 1.5, cx + 12, top + 8))
        out.append(P.bitmap_text(f"0{k + 1}", T["bg"], 1.5, cx + cw - 12, top + 8, "end"))
        y = top + 50
        out.append(P.bitmap_text(name, T["fg"], 3, cx + 16, y))
        y += 42
        out.append(f'<text x="{cx + 16:.0f}" y="{y}" font-size="13.5" font-weight="700" fill="{T["fg"]}">{escape(tag)}</text>')
        y += 24
        for ln in textwrap.wrap(desc, 40):
            out.append(f'<text x="{cx + 16:.0f}" y="{y}" font-size="12" fill="{T["dim"]}">{escape(ln)}</text>')
            y += 17
        y = top + 216
        out.append(f'<rect x="{cx + 16:.0f}" y="{y - 14}" width="{cw - 32:.0f}" height="1" fill="{T["faint"]}"/>')
        out.append(P.bitmap_text("STACK", T["mute"], 1.5, cx + 16, y))
        for j, ln in enumerate(textwrap.wrap(stack, 36)):
            out.append(f'<text x="{cx + 16:.0f}" y="{y + 26 + j*16}" font-size="12" fill="{T["fg"]}">{escape(ln)}</text>')
        out.append(f'<text x="{cx + 16:.0f}" y="{top + h - 14}" font-size="11.5" fill="{T["dim"]}" xml:space="preserve">[ <tspan fill="{T["fg"]}">{escape(state)}</tspan> ]</text>')
    out.append(f'<text x="32" y="{top + h + 30}" font-size="12" fill="{T["dim"]}">'
               f'Source, live demos and walkthroughs are linked below this sheet.</text>')
    return sheet(W, top + h + 50, theme, 3, "selected work", s["sync"], "".join(out))
