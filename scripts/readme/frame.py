"""Shared tokens and the drawing sheet every panel sits on. Black and white only: emphasis is inversion, not colour."""
from __future__ import annotations

from xml.sax.saxutils import escape

from . import pixel as P

FONT = "'JetBrains Mono','IBM Plex Mono','SF Mono',Consolas,'DejaVu Sans Mono',Menlo,monospace"
PROJECT = "PROJECT WOLFSENBERG"
SHEETS = 5

_DARK = dict(bg="#000000", panel="#0e0e0e", fg="#ffffff", dim="#a3a3a3", mute="#5c5c5c", faint="#2b2b2b", rule="#3a3a3a")
_LIGHT = dict(bg="#ffffff", panel="#f2f2f2", fg="#000000", dim="#555555", mute="#8f8f8f", faint="#dcdcdc", rule="#b5b5b5")
THEMES = {}
for name, t in (("dark", _DARK), ("light", _LIGHT)):
    # legacy keys from the colour era all resolve to ink or grey, so nothing on the page can turn colourful
    THEMES[name] = dict(t, bar=t["panel"], tab=t["faint"], border=t["rule"], orange=t["fg"], red=t["fg"], pink=t["fg"],
                        amber=t["fg"], blue=t["dim"], green=t["dim"])


def gray(hex_color: str) -> str:
    """Any colour -> the grey of the same lightness. Used for sprites drawn in the colour era."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    v = round(0.299 * r + 0.587 * g + 0.114 * b)
    return f"#{v:02x}{v:02x}{v:02x}"


def sheet(w: int, h: int, theme: str, num: int, title: str, sync: str, content: str, defs: str = "") -> str:
    """Engineering-drawing sheet: border, zone ticks, and a title block across the top."""
    T = THEMES[theme]
    ins = 8
    zones = []
    step = (w - 2 * ins) / 10
    for k in range(1, 10):
        x = ins + k * step
        zones.append(f'<rect x="{x:.0f}" y="{ins}" width="1" height="5" fill="{T["rule"]}"/><rect x="{x:.0f}" y="{h - ins - 5}" width="1" height="5" fill="{T["rule"]}"/>')
    rows = max(2, round((h - 2 * ins) / 120))
    for k in range(1, rows):
        y = ins + k * (h - 2 * ins) / rows
        zones.append(f'<rect x="{ins}" y="{y:.0f}" width="5" height="1" fill="{T["rule"]}"/><rect x="{w - ins - 5}" y="{y:.0f}" width="5" height="1" fill="{T["rule"]}"/>')

    hb = 40
    fit = lambda t: round(P.text_width(t, 1.5) + 28)
    sheet_no = f"SHEET {num:02d} OF {SHEETS:02d}"
    cells = [(f"WB-{num:02d}", 74, True), (title, None, False), (PROJECT, fit(PROJECT), False), (sheet_no, fit(sheet_no), False), (sync, fit(sync), False)]
    free = w - 28 - sum(c[1] for c in cells if c[1])
    x = 14
    tb = [f'<rect x="14" y="14" width="{w - 28}" height="{hb}" fill="{T["panel"]}" stroke="{T["rule"]}"/>']
    for label, cw, accent in cells:
        cw = cw or free
        if x > 14:
            tb.append(f'<rect x="{x:.0f}" y="14" width="1" height="{hb}" fill="{T["rule"]}"/>')
        if accent:
            tb.append(f'<rect x="{x:.0f}" y="14" width="{cw}" height="{hb}" fill="{T["fg"]}"/>')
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
