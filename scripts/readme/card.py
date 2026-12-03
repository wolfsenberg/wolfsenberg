"""Flight computer: a compact introduction, with the live ASCII portrait intact."""
from __future__ import annotations

import colorsys
import io
import math
from xml.sax.saxutils import escape

from .frame import THEMES, sheet

COLS, ROWS = 80, 62
RAMP = " .:-=+*xX#%@"


def portrait(avatar: bytes | None) -> list[list[tuple[str, str | None]]]:
    """Avatar -> rows of (text, colour) runs. Density follows the brightest channel so the red mask reads."""
    if not avatar:
        return []
    try:
        from PIL import Image, ImageEnhance
    except ImportError:
        print("pillow missing; portrait skipped")
        return []
    im = Image.open(io.BytesIO(avatar)).convert("RGB")
    w, h = im.size
    im = im.crop((int(w * .05), 0, int(w * .95), h))
    sm = ImageEnhance.Contrast(im.resize((COLS, ROWS), Image.LANCZOS)).enhance(1.3)
    out = []
    for r in range(ROWS):
        runs: list[list] = []
        for c in range(COLS):
            R, G, B = sm.getpixel((c, r))
            vig = max(0, 1 - max(0, math.hypot((c / COLS - .5) / .5, (r / ROWS - .42) / .6) - .55) * 1.6)
            hh, ll, ss = colorsys.rgb_to_hls(R / 255, G / 255, B / 255)
            lum = max(R, G, B) / 255 * vig
            if ss < .25 and lum < .62:  # grey background (the fence) recedes
                lum *= .42
            if lum < .07:
                ch, col = " ", None
            else:
                ch = RAMP[min(len(RAMP) - 1, int(lum * len(RAMP) * 1.15))]
                R2, G2, B2 = colorsys.hls_to_rgb(hh, min(.92, .25 + ll * .9) * (.45 + .55 * vig), 0 if ss < .22 else min(1, ss * 1.25))
                col = "#%x%x%x" % (int(R2 * 15), int(G2 * 15), int(B2 * 15))
            if runs and runs[-1][1] == col:
                runs[-1][0] += ch
            else:
                runs.append([ch, col])
        out.append([tuple(x) for x in runs])
    return out


def render(s: dict, avatar: bytes | None, theme: str) -> str:
    T = THEMES[theme]
    W, H = 1000, 520
    cam_w = 320

    # The portrait keeps the original character while giving the offer more room.
    cam = [f'<rect x="14" y="64" width="{cam_w - 14}" height="398" fill="#0f1220"/>']
    for i, runs in enumerate(portrait(avatar)):
        spans = "".join(f'<tspan fill="{c}">{escape(tx)}</tspan>' if c else escape(tx) for tx, c in runs)
        cam.append(f'<text x="24" y="{82 + i*5.8:.1f}" font-size="5.7" xml:space="preserve">{spans}</text>')
    cam.append('<rect x="24" y="438" width="7" height="7" fill="#e23b3b"/>')
    cam.append('<text x="38" y="445" font-size="11" fill="#7c84a6">cam0 / wolfsenberg</text>')

    x = cam_w + 24
    body = []

    def line(y: int, text: str, size: int = 15, color: str = "fg", bold: bool = False):
        weight = ' font-weight="700"' if bold else ''
        body.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{T[color]}"{weight}>{escape(text)}</text>')

    line(100, "Geinel Dungao", 30, bold=True)
    line(130, "Full-stack developer / connected hardware", 18, "orange")
    line(158, "IT student at PUP, Philippines.", 14, "dim")

    line(202, "$ build --with geinel", 15, "orange")
    line(232, "Websites, dashboards and APIs.", 17)
    line(258, "Device integrations and live sensor interfaces.", 17)
    line(284, "From frontend and backend to deployment.", 15, "dim")

    line(330, "read experience.md", 14, "orange")
    line(355, "Web & IoT development internships at Cornersteel.", 15)
    line(379, "Technical project management at AWS Cloud Club PUP.", 15)

    line(425, "Explore the work below. Let's talk about yours.", 15)
    line(449, "geineldungao012@gmail.com", 14, "dim")

    by = H - 44
    bar = [f'<rect x="14" y="{by}" width="{W - 28}" height="30" fill="{T["panel"]}" stroke="{T["rule"]}"/>',
           f'<rect x="14" y="{by}" width="74" height="30" fill="{T["orange"]}"/>',
           f'<text x="51" y="{by + 20}" font-size="13" font-weight="700" fill="{T["bg"]}" text-anchor="middle">build</text>',
           f'<text x="102" y="{by + 20}" font-size="12.5" fill="{T["fg"]}">web / hardware / creative technology</text>',
           f'<text x="972" y="{by + 20}" font-size="12.5" fill="{T["dim"]}" text-anchor="end">github.com/wolfsenberg</text>']
    return sheet(W, H, theme, 1, "flight computer", s["sync"], "".join(cam + body + bar))
