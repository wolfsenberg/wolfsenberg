"""Sheet 01: personnel file. Monochrome ASCII portrait of the avatar beside positions, contact and live GitHub numbers."""
from __future__ import annotations

import io
import math
from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, sheet

NAME = "GEINEL DUNGAO"
ROLE = "Robotics Software Engineer / Full Stack Developer"
SUB = "IT Student, Polytechnic University of the Philippines"
CERT = "2x Claude Certified"
POSITIONS = [
    ("CTO", "Seekers Guild"),
    ("Robotics Software Engineer", "Cornersteel Systems Corporation"),
    ("Full Stack Developer", "iSkolar"),
    ("Creatives", "AWSUG e:Novators PH"),
    ("Technical Project Manager", "AWS SBG PUP"),
    ("Compliance Analyst", "GDGPUP, cloud solutions"),
]
CONTACT = [("email", "geineldungao012@gmail.com"), ("based", "Philippines, UTC+8")]

COLS, ROWS = 80, 62
RAMP = " .:-=+*xX#%@"
CAM = "#000000"  # the feed is a monitor: black in both themes


def portrait(avatar: bytes | None) -> list[list[tuple[str, str | None]]]:
    """Avatar -> rows of (text, grey) runs. Density follows the brightest channel so the mask still reads in grey."""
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
    sm = ImageEnhance.Contrast(im.resize((COLS, ROWS), Image.LANCZOS)).enhance(1.35)
    out = []
    for r in range(ROWS):
        runs: list[list] = []
        for c in range(COLS):
            R, G, B = sm.getpixel((c, r))
            vig = max(0, 1 - max(0, math.hypot((c / COLS - .5) / .5, (r / ROWS - .42) / .6) - .55) * 1.6)
            sat = (max(R, G, B) - min(R, G, B)) / 255
            lum = max(R, G, B) / 255 * vig
            if sat < .2 and lum < .62:  # grey background (the fence) recedes
                lum *= .42
            if lum < .07:
                ch, col = " ", None
            else:
                ch = RAMP[min(len(RAMP) - 1, int(lum * len(RAMP) * 1.15))]
                v = min(15, int((.3 + .7 * min(1, lum * 1.1)) * 15))
                col = "#%x%x%x" % (v, v, v)
            if runs and runs[-1][1] == col:
                runs[-1][0] += ch
            else:
                runs.append([ch, col])
        out.append([tuple(x) for x in runs])
    return out


def render(s: dict, avatar: bytes | None, theme: str) -> str:
    T = THEMES[theme]
    d, t = s["data"], s["data"]["totals"]
    W, H = 1000, 744
    cam_w = 460

    # ── left: camera feed ──
    art = portrait(avatar)
    cam = [f'<rect x="14" y="64" width="{cam_w - 14}" height="{H - 64 - 58}" fill="{CAM}" stroke="{T["rule"]}"/>']
    for i, runs in enumerate(art):
        spans = "".join(f'<tspan fill="{c}">{escape(tx)}</tspan>' if c else escape(tx) for tx, c in runs)
        cam.append(f'<text x="24" y="{90 + i*10}" font-size="9" xml:space="preserve">{spans}</text>')

    # ── right: dossier ──
    x0, xr = cam_w + 26, W - 30
    out = [P.bitmap_text("PERSONNEL FILE", T["dim"], 1.5, x0, 80)]
    out.append(P.bitmap_text(NAME, T["fg"], 5, x0, 102))
    out.append(f'<text x="{x0}" y="166" font-size="15" font-weight="700" fill="{T["fg"]}">{escape(ROLE)}</text>')
    out.append(f'<text x="{x0}" y="188" font-size="12.5" fill="{T["dim"]}">{escape(SUB)}</text>')
    cw_ = round(len(CERT) * 7.4 + 18)
    out.append(f'<rect x="{x0}" y="198" width="{cw_}" height="19" fill="none" stroke="{T["fg"]}"/>')
    out.append(f'<text x="{x0 + 9}" y="212" font-size="12" font-weight="700" fill="{T["fg"]}">{escape(CERT)}</text>')

    y = 232
    out.append(f'<rect x="{x0}" y="{y}" width="{xr - x0}" height="1" fill="{T["rule"]}"/>')
    y += 22
    out.append(P.bitmap_text("POSITIONS", T["dim"], 1.5, x0, y - 9))
    y += 18
    for role, org in POSITIONS:
        out.append(f'<text x="{x0}" y="{y}" font-size="13" fill="{T["fg"]}">{escape(role)}</text>'
                   f'<text x="{x0 + 222}" y="{y}" font-size="13" fill="{T["dim"]}">{escape(org)}</text>')
        y += 21
    y += 6
    for key, val in CONTACT:
        out.append(f'<text x="{x0}" y="{y}" font-size="13" fill="{T["dim"]}" xml:space="preserve">{key:<8}<tspan fill="{T["fg"]}">{escape(val)}</tspan></text>')
        y += 21

    # telemetry
    y += 18
    out.append(f'<rect x="{x0}" y="{y - 16}" width="{xr - x0}" height="1" fill="{T["rule"]}"/>')
    out.append(P.bitmap_text("GITHUB", T["dim"], 1.5, x0, y))
    y += 34
    met = s["met"]
    stats = [(f"{d.get('repos_all', d['repos'])}", "repositories"), (f"{t['commits'] + t['private']:,}", "commits"), (f"{t['prs']:,}", "pull requests"),
             (f"{s['sparks']:,}", "contributions"), (f"{s['n_langs']}", "languages")]
    cw = (xr - x0) / len(stats)
    for k, (v, lab) in enumerate(stats):
        cx = x0 + k * cw
        if k:
            out.append(f'<rect x="{cx - 8:.0f}" y="{y - 20}" width="1" height="36" fill="{T["faint"]}"/>')
        out.append(f'<text x="{cx:.0f}" y="{y}" font-size="20" font-weight="700" fill="{T["fg"]}">{v}</text>')
        out.append(f'<text x="{cx:.0f}" y="{y + 16}" font-size="11" fill="{T["dim"]}">{lab}</text>')

    # recent public activity, newest first
    y += 56
    out.append(f'<rect x="{x0}" y="{y - 16}" width="{xr - x0}" height="1" fill="{T["rule"]}"/>')
    out.append(P.bitmap_text("RECENT", T["dim"], 1.5, x0, y))
    y += 30
    for when, what in (s["feed"][:4] or [("", "quiet for now")]):
        what = what if len(what) <= 54 else what[:53] + "…"
        out.append(f'<text x="{x0}" y="{y}" font-size="12.5" fill="{T["fg"]}">{escape(what)}</text>'
                   f'<text x="{xr}" y="{y}" font-size="12" fill="{T["dim"]}" text-anchor="end">{escape(when)} ago</text>')
        y += 21

    # ── footer: where the numbers come from ──
    by = H - 44
    bar = [f'<rect x="14" y="{by}" width="{W - 28}" height="30" fill="{T["panel"]}" stroke="{T["rule"]}"/>',
           f'<text x="30" y="{by + 20}" font-size="12.5" fill="{T["dim"]}">github.com/<tspan fill="{T["fg"]}">{escape(d["login"])}</tspan></text>',
           f'<text x="{W - 30}" y="{by + 20}" font-size="12.5" fill="{T["dim"]}" text-anchor="end">{"public and private repos" if s["private"] else "public repos only"}, refreshed hourly from the GitHub API</text>']

    return sheet(W, H, theme, 1, "personnel file", s["sync"], "".join(cam) + "".join(out) + "".join(bar))
