"""Shared tokens and the drawing sheet every panel sits on, so the README reads as one mission dossier."""
from __future__ import annotations

from xml.sax.saxutils import escape

from . import pixel as P

FONT = "'JetBrains Mono','Cascadia Code','SF Mono',Consolas,'DejaVu Sans Mono',Menlo,monospace"
PROJECT = "PROJECT WOLFSENBERG"
SHEETS = 5

THEMES = {
    "dark": dict(bg="#10131f", panel="#161a2b", bar="#1a1f33", tab="#262b47", fg="#d8dbe8", dim="#7c84a6",
                 faint="#2f3654", rule="#2a3150", red="#e23b3b", pink="#ff8fb1", blue="#6f9bff", amber="#ffb547",
                 green="#7ee0a8", orange="#ff6a2a", border="#262b47"),
    "light": dict(bg="#eef1f6", panel="#e3e7f0", bar="#dde2ee", tab="#cdd3e4", fg="#1b1f2e", dim="#5c6380",
                  faint="#c3c8dc", rule="#b3bcd3", red="#c62828", pink="#c93d6e", blue="#2f5bd3", amber="#9a5b00",
                  green="#1f8a52", orange="#d24410", border="#b3bcd3"),
}


def sheet(w: int, h: int, theme: str, num: int, title: str, sync: str, content: str, defs: str = "") -> str:
    """Engineering-drawing sheet: double border, zone ticks, and a title block across the top."""
    T = THEMES[theme]
    ins = 8
    zones = []
    step = (w - 2 * ins) / 10
    for k in range(10):
        x = ins + k * step
        if k:
            zones.append(f'<rect x="{x:.0f}" y="{ins}" width="1" height="5" fill="{T["rule"]}"/><rect x="{x:.0f}" y="{h - ins - 5}" width="1" height="5" fill="{T["rule"]}"/>')
    rows = max(2, round((h - 2 * ins) / 120))
    rstep = (h - 2 * ins) / rows
    for k in range(1, rows):
        y = ins + k * rstep
        zones.append(f'<rect x="{ins}" y="{y:.0f}" width="5" height="1" fill="{T["rule"]}"/><rect x="{w - ins - 5}" y="{y:.0f}" width="5" height="1" fill="{T["rule"]}"/>')

    # title block: doc number | title | project | sheet | sync
    hb = 40
    fit = lambda t: round(P.text_width(t, 1.5) + 28)
    sheet_no = f"SHEET {num} OF {SHEETS}"
    cells = [(f"WB-0{num}", 74, True), (title, None, False), (PROJECT, fit(PROJECT), False), (sheet_no, fit(sheet_no), False), (sync, fit(sync), False)]
    fixed = sum(c[1] for c in cells if c[1])
    free = w - 2 * 14 - fixed
    x = 14
    tb = [f'<rect x="14" y="14" width="{w - 28}" height="{hb}" fill="{T["panel"]}" stroke="{T["rule"]}"/>']
    for label, cw, accent in cells:
        cw = cw or free
        if x > 14:
            tb.append(f'<rect x="{x:.0f}" y="14" width="1" height="{hb}" fill="{T["rule"]}"/>')
        if accent:
            tb.append(f'<rect x="{x:.0f}" y="14" width="{cw}" height="{hb}" fill="{T["orange"]}"/>')
            tb.append(P.bitmap_text(label, T["bg"], 2, x + cw / 2, 14 + hb / 2 - 7, "middle"))
        elif label == title:
            tb.append(f'<text x="{x + 14:.0f}" y="{14 + hb/2 + 5:.0f}" font-size="14" font-weight="700" fill="{T["fg"]}">{escape(title)}</text>')
        else:
            tb.append(P.bitmap_text(label, T["dim"], 1.5, x + cw / 2, 14 + hb / 2 - 5, "middle"))
        x += cw
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
<defs>{defs}</defs>
<rect width="{w}" height="{h}" fill="{T['bg']}"/>
<g shape-rendering="crispEdges">
<rect x="{ins}.5" y="{ins}.5" width="{w - 2*ins - 1}" height="{h - 2*ins - 1}" fill="none" stroke="{T['rule']}"/>
{''.join(zones)}
{''.join(tb)}
{content}
</g>
</svg>
"""
