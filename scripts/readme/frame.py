"""Shared tokens and the tmux-style pane every panel sits in, so the README reads as one session."""
from __future__ import annotations

from xml.sax.saxutils import escape

FONT = "'JetBrains Mono','Cascadia Code','SF Mono',Consolas,'DejaVu Sans Mono',Menlo,monospace"

THEMES = {
    "dark": dict(bg="#141726", bar="#1c2036", tab="#262b47", fg="#d8dbe8", dim="#7c84a6", faint="#353b5c",
                 red="#e23b3b", pink="#ff8fb1", blue="#6f9bff", amber="#ffd66b", green="#7ee0a8", border="#262b47"),
    "light": dict(bg="#f4f5fa", bar="#e6e8f2", tab="#d5d9ea", fg="#1b1f2e", dim="#5c6380", faint="#c3c8dc",
                  red="#c62828", pink="#d6457a", blue="#2f5bd3", amber="#9a6200", green="#1f8a52", border="#d5d9ea"),
}


def pane(w: int, h: int, theme: str, tabs: list[tuple[str, str, bool]], content: str, defs: str = "") -> str:
    T = THEMES[theme]
    x, out = 12, []
    for num, name, active in tabs:
        label = f"{num}:{name}{'*' if active else ''}"
        tw = len(label) * 7.6 + 20
        if active:
            out.append(f'<rect x="{x}" y="7" width="{tw:.0f}" height="22" rx="4" fill="{T["tab"]}"/>')
        out.append(f'<text x="{x + 10}" y="22" font-size="12.5" fill="{T["fg"] if active else T["dim"]}">{escape(label)}</text>')
        x += tw + 6
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
<defs><clipPath id="clip"><rect width="{w}" height="{h}" rx="10"/></clipPath>{defs}</defs>
<g clip-path="url(#clip)">
<rect width="{w}" height="{h}" fill="{T['bg']}"/>
<rect width="{w}" height="36" fill="{T['bar']}"/>
{''.join(out)}
<text x="{w - 14}" y="22" font-size="12.5" fill="{T['dim']}" text-anchor="end">wolfsenberg</text>
<g shape-rendering="crispEdges">{content}</g>
</g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="none" stroke="{T['border']}"/>
</svg>
"""
