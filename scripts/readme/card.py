"""Sheet 01: crew file. Monochrome ASCII feed of the avatar beside the dossier: who, where, contact, live telemetry."""
from __future__ import annotations

import io
import math
from xml.sax.saxutils import escape

from . import pixel as P
from .frame import THEMES, sheet

NAME = "GEINEL DUNGAO"
ROLE = "Full-stack developer / connected hardware"
DOSSIER = [
    ("study", "IT, Polytechnic University of the Philippines"),
    ("internship", "web and IoT, Cornersteel Systems Corp."),
    ("lead", "technical project manager, AWS SBG PUP"),
    ("creative", "creatives, AWSUG e:Novators PH"),
    ("cloud", "compliance analyst, cloud solutions, GDGPUP"),
    ("base", "Philippines, UTC+8"),
    ("contact", "geineldungao012@gmail.com"),
]
BRIEF = "Websites, dashboards, APIs, and software for connected devices."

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


def _bar(frac: float, n: int = 22) -> str:
    k = round(frac * n)
    return "█" * k + "░" * (n - k)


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
    # corner brackets, like a viewfinder
    for bx, by, sx, sy in [(24, 74, 1, 1), (cam_w - 10, 74, -1, 1), (24, H - 68, 1, -1), (cam_w - 10, H - 68, -1, -1)]:
        cam.append(f'<rect x="{bx if sx > 0 else bx - 16}" y="{by if sy > 0 else by - 2}" width="16" height="2" fill="#ffffff"/>'
                   f'<rect x="{bx if sx > 0 else bx - 2}" y="{by if sy > 0 else by - 16}" width="2" height="16" fill="#ffffff"/>')
    cam.append(f'<rect x="34" y="{H - 88}" width="7" height="7" fill="#ffffff"><animate attributeName="opacity" values="1;0" dur="1.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    cam.append(f'<text x="48" y="{H - 81}" font-size="11" fill="#8a8a8a">CREW CAM 01   github.com/{escape(d["login"])}</text>')

    # ── right: dossier ──
    x0, xr = cam_w + 26, W - 30
    out = [P.bitmap_text("CREW FILE  01 OF 01", T["dim"], 1.5, x0, 80)]
    out.append(P.bitmap_text(NAME, T["fg"], 5, x0, 102))
    out.append(f'<text x="{x0}" y="{166}" font-size="15" font-weight="700" fill="{T["fg"]}">{escape(ROLE)}</text>')
    out.append(f'<text x="{x0}" y="{188}" font-size="12.5" fill="{T["dim"]}">{escape(BRIEF)}</text>')

    y = 214
    out.append(f'<rect x="{x0}" y="{y}" width="{xr - x0}" height="1" fill="{T["rule"]}"/>')
    y += 26
    out.append(f'<text x="{x0}" y="{y}" font-size="13" fill="{T["dim"]}" xml:space="preserve">{"status":<12}</text>')
    out.append(f'<rect x="{x0 + 101}" y="{y - 11}" width="64" height="15" fill="{T["fg"]}"/>')
    out.append(f'<text x="{x0 + 133}" y="{y}" font-size="11.5" font-weight="700" fill="{T["bg"]}" text-anchor="middle">AWAKE</text>')
    out.append(f'<text x="{x0 + 176}" y="{y}" font-size="13" fill="{T["fg"]}">crew of one, all systems nominal</text>')
    for key, val in DOSSIER:
        y += 21
        out.append(f'<text x="{x0}" y="{y}" font-size="13" fill="{T["dim"]}" xml:space="preserve">{key:<12}<tspan fill="{T["fg"]}">{escape(val)}</tspan></text>')

    # telemetry
    y += 30
    out.append(f'<rect x="{x0}" y="{y - 16}" width="{xr - x0}" height="1" fill="{T["rule"]}"/>')
    out.append(P.bitmap_text("TELEMETRY", T["dim"], 1.5, x0, y))
    out.append(P.bitmap_text("LIVE, EVERY 2 HOURS", T["mute"], 1.5, xr, y, "end"))
    y += 32
    met = s["met"]
    stats = [(f"{d['repos']}", "repos"), (f"{t['commits'] + t['private']:,}", "commits"), (f"{t['prs']:,}", "pull req."),
             (f"{s['sparks']:,}", "this year"), (f"{met.days:,}", "days aloft")]
    cw = (xr - x0) / len(stats)
    for k, (v, lab) in enumerate(stats):
        cx = x0 + k * cw
        if k:
            out.append(f'<rect x="{cx - 8:.0f}" y="{y - 20}" width="1" height="36" fill="{T["faint"]}"/>')
        out.append(f'<text x="{cx:.0f}" y="{y}" font-size="20" font-weight="700" fill="{T["fg"]}">{v}</text>')
        out.append(f'<text x="{cx:.0f}" y="{y + 16}" font-size="11" fill="{T["dim"]}">{lab}</text>')
    y += 46
    for name, _color, frac in s["langs"][:4]:
        out.append(f'<text x="{x0}" y="{y}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">{name.lower():<12}'
                   f'<tspan fill="{T["fg"]}">{_bar(frac / max(f for *_, f in s["langs"][:1]))}</tspan>  {frac*100:4.1f}%</text>')
        y += 19

    # ── status bar ──
    span_xp = s["ceil_xp"] - s["floor_xp"]
    frac = (s["xp"] - s["floor_xp"]) / span_xp
    by = H - 44
    bar = [f'<rect x="14" y="{by}" width="{W - 28}" height="30" fill="{T["panel"]}" stroke="{T["rule"]}"/>',
           f'<rect x="14" y="{by}" width="90" height="30" fill="{T["fg"]}"/>',
           P.bitmap_text("ON DUTY", T["bg"], 1.5, 59, by + 10, "middle"),
           f'<text x="118" y="{by + 20}" font-size="12.5" fill="{T["fg"]}">level {s["level"]}</text>']
    bx = 118 + len(f"level {s['level']}") * 7.6 + 14
    for k in range(20):
        on = k < round(frac * 20)
        bar.append(f'<rect x="{bx + k*7:.0f}" y="{by + 10}" width="5" height="10" fill="{T["fg"] if on else T["faint"]}"/>')
    bar.append(f'<text x="{bx + 148:.0f}" y="{by + 20}" font-size="12.5" fill="{T["dim"]}">{s["xp"] - s["floor_xp"]:,}/{span_xp:,} xp</text>')
    last = s["feed"][0] if s["feed"] else None
    if last:
        what = last[1] if len(last[1]) <= 30 else last[1][:29] + "…"
        bar.append(f'<text x="{W/2 + 20:.0f}" y="{by + 20}" font-size="12.5" fill="{T["dim"]}">last: <tspan fill="{T["fg"]}">{escape(what)}</tspan></text>')
    bar.append(f'<text x="{W - 28}" y="{by + 20}" font-size="12.5" fill="{T["dim"]}" text-anchor="end">streak {s["streak"]}d</text>')

    return sheet(W, H, theme, 1, "crew file", s["sync"], "".join(cam) + "".join(out) + "".join(bar))
