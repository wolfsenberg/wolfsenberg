"""Hero panel: an agent session. Left pane is a live ASCII feed of the GitHub avatar, right pane a transcript."""
from __future__ import annotations

import colorsys
import io
import math
from xml.sax.saxutils import escape

from . import pixel as P
from .frame import FONT, THEMES, pane

PROFILE = {
    "about": [
        "Geinel, IT student and generalist.",
        "Full-stack web, IoT, cloud and creative work.",
        "Technical project manager at AWS SBG PUP.",
        "Creatives at AWSUG e:Novators PH.",
        "Compliance analyst, cloud solutions at GDGPUP.",
    ],
}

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


def _spinner(x: float, y: float, color: str, dim: str) -> str:
    """8-dot pixel spinner, one lit dot walking round the ring."""
    pts = [(1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1), (0, 0)]
    out = []
    for i, (px, py) in enumerate(pts):
        vals = ";".join(color if (k - i) % 8 in (0, 1) else dim for k in range(8))
        out.append(f'<rect x="{x + px*4}" y="{y + py*4}" width="3" height="3" fill="{dim}">'
                   f'<animate attributeName="fill" values="{vals}" dur=".8s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    return "".join(out)


def render(s: dict, avatar: bytes | None, theme: str) -> str:
    T = THEMES[theme]
    d, t = s["data"], s["data"]["totals"]
    W, H = 1000, 720
    cam_w = 460

    # ── left: camera pane (always dark, it's a feed) ──
    art = portrait(avatar)
    cam = [f'<rect x="12" y="44" width="{cam_w - 12}" height="{H - 44 - 40}" rx="6" fill="#0f1220"/>']
    for i, runs in enumerate(art):
        spans = "".join(f'<tspan fill="{c}">{escape(tx)}</tspan>' if c else escape(tx) for tx, c in runs)
        cam.append(f'<text x="22" y="{70 + i*10}" font-size="9" xml:space="preserve">{spans}</text>')
    cam.append(f'<rect x="24" y="{H - 74}" width="7" height="7" fill="#e23b3b"><animate attributeName="opacity" values="1;0" dur="1.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    cam.append(f'<text x="38" y="{H - 67}" font-size="11" fill="#7c84a6">cam0  github.com/{escape(d["login"])}.png</text>')

    # ── right: transcript ──
    x0, lh = cam_w + 22, 19
    L: list[list[tuple[str, str]]] = []
    tool = lambda name, arg: [("▸ ", "red"), (name, "fg"), ("  " + arg, "dim")]
    res = lambda first, txt, key="fg": [("  └ " if first else "    ", "faint"), (txt, key)]

    L.append([("❯ ", "pink"), ("who is ", "fg"), (d["login"], "fg"), ("?", "fg")])
    L.append([])
    L.append(tool("read", "about.md"))
    for k, line in enumerate(PROFILE["about"]):
        L.append(res(k == 0, line))
    L.append([])
    L.append(tool("query", f"api.github.com/users/{d['login']}"))
    L.append(res(True, f"{d['repos']} repos, {t['commits'] + t['private']:,} commits, {t['prs']:,} pull requests"))
    L.append(res(False, f"{t['issues']:,} issues, {d['followers']} followers, {d['stars']} stars"))
    L.append(res(False, f"online for {s['uptime']}", "dim"))
    langs = [("    ", "faint")]
    for name, color, frac in s["langs"][:4]:
        langs += [("■ ", "c:" + color), (f"{name.lower()} {frac*100:.0f}%   ", "dim")]
    L.append(langs)
    L.append([])
    L.append(tool("tail", "activity.log"))
    for k, (when, what) in enumerate(s["feed"][:5] or [("", "quiet for now")]):
        what = what if len(what) <= 52 else what[:51] + "…"
        L.append([("  └ " if k == 0 else "    ", "faint"), (f"{when:>3}  ", "amber"), (what, "fg")])
    L.append([])
    L.append(tool("plan", ""))
    nxt = s["next_need"]
    todos = [
        (s["today_count"] > 0, "feed embi today (any contribution)"),
        (s["streak"] >= 7, f"keep a 7 day streak ({s['streak']} so far)"),
        (s["recent_pr"], "land a pull request this week"),
        (nxt is None, f"evolve embi: {s['sparks']}/{nxt} sparks" if nxt else "embi is a phoenix"),
    ]
    for done, txt in todos:
        L.append([("    ", "faint"), ("[x] " if done else "[ ] ", "green" if done else "dim"), (txt, "dim" if done else "fg")])

    col = dict(fg=T["fg"], dim=T["dim"], faint=T["faint"], red=T["red"], pink=T["pink"], amber=T["amber"], green=T["green"])

    def span(tx, k):
        c = k[2:] if k.startswith("c:") else col[k]
        return f'<tspan fill="{c}">{escape(tx)}</tspan>'

    body = [f'<text x="{x0}" y="{72 + i*lh}" font-size="13.5" xml:space="preserve">{"".join(span(a, b) for a, b in ln)}</text>'
            for i, ln in enumerate(L) if ln]
    wy = 72 + len(L) * lh + 8
    working = s["latest_repo"] or d["login"]
    body.append(_spinner(x0, wy - 10, T["pink"], T["faint"]))
    body.append(f'<text x="{x0 + 20}" y="{wy}" font-size="13.5" fill="{T["dim"]}" xml:space="preserve">working in <tspan fill="{T["fg"]}">{escape(working)}</tspan></text>')

    # ── status bar ──
    span_xp = s["ceil_xp"] - s["floor_xp"]
    frac = (s["xp"] - s["floor_xp"]) / span_xp
    by = H - 30
    bar = [f'<rect x="0" y="{by}" width="{W}" height="30" fill="{T["bar"]}"/>',
           f'<rect x="0" y="{by}" width="74" height="30" fill="{T["pink"]}"/>',
           f'<text x="37" y="{by + 20}" font-size="13" font-weight="700" fill="{T["bg"]}" text-anchor="middle">embi</text>',
           f'<text x="88" y="{by + 20}" font-size="12.5" fill="{T["fg"]}">lv {s["level"]} {s["rank"]}</text>']
    bx = 88 + len(f"lv {s['level']} {s['rank']}") * 7.6 + 14
    for k in range(20):
        on = k < round(frac * 20)
        bar.append(f'<rect x="{bx + k*7:.0f}" y="{by + 10}" width="5" height="10" fill="{T["amber"] if on else T["faint"]}"/>')
    bar.append(f'<text x="{bx + 148:.0f}" y="{by + 20}" font-size="12.5" fill="{T["dim"]}">{s["xp"] - s["floor_xp"]:,}/{span_xp:,} xp</text>')
    stamp = s["local"].strftime("%H:%M PHT, %b %d").replace(" 0", " ")
    bar.append(f'<text x="{W - 14}" y="{by + 20}" font-size="12.5" fill="{T["dim"]}" text-anchor="end">{s["streak"]}d streak   synced {stamp}</text>')

    content = "".join(cam) + "".join(body) + "".join(bar)
    return pane(W, H, theme, [("1", "agent", True), ("2", "embi", False), ("3", "nightshift", False)], content)
