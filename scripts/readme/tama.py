"""The tamagotchi: embi, a kawaii firebird that lives on contributions."""
from __future__ import annotations

from xml.sax.saxutils import escape

from . import pixel as P
from .data import STAGES
from .frame import THEMES, pane

SHELL, SHELL_EDGE, SHELL_INK, BEZEL = "#ffb3c7", "#e7869f", "#b8486c", "#ffe4ec"
LCD, LCD_NIGHT, INK, HALF = "#b9c79a", "#8e9b72", "#26301f", "#6d7a55"
PS = 4  # lcd pixel size


def needs(s: dict) -> dict:
    ashes = s["idle"] >= 7
    hunger = 4 if s["today_count"] > 0 else max(0, 4 - s["idle"])
    happy = round(s["active7"] / 7 * 4)
    poop = 0 if ashes or s["idle"] < 2 else min(3, s["idle"] - 1)
    sick = 5 <= s["idle"] < 7
    if ashes:
        status = "burned down to an egg. feed it to hatch."
    elif s["night"]:
        status = "asleep. it wakes at six."
    elif sick:
        status = "sick from neglect. it needs a commit."
    elif s["today_count"] == 0:
        status = "hungry. nothing shipped yet today."
    else:
        status = "full and happy. it ate today."
    return dict(ashes=ashes, hunger=hunger, happy=happy, poop=poop, sick=sick, status=status)


def _lcd(s: dict, n: dict, x: float, y: float, w: float, h: float) -> str:
    night = s["night"] and not n["ashes"]
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{LCD_NIGHT if night else LCD}"/>']
    # faint LCD cell grid
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="url(#lcdgrid)"/>')
    ink = {"#": INK, "o": HALF, "e": INK}
    clock = s["local"].strftime("%H:%M")
    out.append(P.bitmap_text(clock, INK, 2, x + 8, y + 7))
    for k in range(4):
        out.append(P.sprite(P.HEART if k < n["hunger"] else P.HEART_EMPTY, INK, 2, x + w - 74 + k * 17, y + 8))

    floor = y + h - 10
    if n["ashes"]:
        rows = P.PET["egg"]
        pw, ph = P.size(rows)
        ex, ey = x + w / 2 - pw * PS / 2, floor - ph * PS
        out.append(f'<g><g>{P.sprite(rows, ink, PS, ex, ey)}'
                   f'<animateTransform attributeName="transform" type="translate" values="0 0;-4 0;4 0;0 0;0 0;0 0" dur="2s" calcMode="discrete" repeatCount="indefinite"/></g></g>')
        out.append(P.bitmap_text("!", INK, 2, ex + pw * PS + 8, ey))
        return "".join(out)

    name = P.PET_ORDER[s["stage"]]
    rows = P.PET[name]
    pw, ph = P.size(rows)
    left = -pw * PS / 2
    top = floor - ph * PS
    cx = x + w / 2 - (14 if n["poop"] else 0)

    if night:
        z = "".join(
            f'<g opacity="0">{P.bitmap_text("Z", INK, 2 + (k % 2), 0, 0)}'
            f'<animateMotion path="M{cx + pw*PS/2 - 4:.0f},{top + 6:.0f} l14,-26" dur="3s" begin="{k}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" dur="3s" begin="{k}s" repeatCount="indefinite"/></g>' for k in range(3))
        out.append(f'<g transform="translate({cx:.0f} {top:.0f})">{P.sprite(P.sleeping(rows), ink, PS, left, 0)}</g>{z}')
    else:
        steps = [0, 8, 16, 24, 32, 24, 16, 8, 0, -8, -16, -24, -32, -24, -16, -8]
        flips = [1 if steps[(k + 1) % len(steps)] >= steps[k] else -1 for k in range(len(steps))]
        dur = len(steps) * .5
        walk = ";".join(f"{v} {(-4 if k % 2 else 0)}" for k, v in enumerate(steps))
        flip = ";".join(f"{f} 1" for f in flips)
        normal = P.sprite(rows, ink, PS, left, 0)
        closed = P.sprite(P.blink(rows), ink, PS, left, 0)
        out.append(
            f'<g transform="translate({cx:.0f} {top:.0f})"><g>'
            f'<animateTransform attributeName="transform" type="translate" values="{walk}" dur="{dur}s" calcMode="discrete" repeatCount="indefinite"/>'
            f'<g><animateTransform attributeName="transform" type="scale" values="{flip}" dur="{dur}s" calcMode="discrete" repeatCount="indefinite"/>'
            f'<g>{normal}<animate attributeName="opacity" values="1;0;1" keyTimes="0;.92;.97" dur="3.4s" calcMode="discrete" repeatCount="indefinite"/></g>'
            f'<g opacity="0">{closed}<animate attributeName="opacity" values="0;1;0" keyTimes="0;.92;.97" dur="3.4s" calcMode="discrete" repeatCount="indefinite"/></g>'
            f'</g></g></g>')
        if s["today_count"] > 0:  # fed today: a heart floats up now and then
            out.append(f'<g opacity="0">{P.sprite(P.HEART, INK, 2, 0, 0)}'
                       f'<animateMotion path="M{cx + 18:.0f},{top - 4:.0f} l4,-22" dur="4s" repeatCount="indefinite"/>'
                       f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.1;.4;.5;1" dur="4s" repeatCount="indefinite"/></g>')
        if n["sick"]:
            out.append(P.sprite(P.SKULL, INK, 3, x + 10, y + 30))

    for k in range(n["poop"]):
        px, py = x + w - 30 - k * 4, floor - 14 - k * 22
        out.append(f'<g>{P.sprite(P.POOP, INK, 2, px, py)}</g>')
    return "".join(out)


def _device(s: dict, n: dict, cx: float) -> str:
    top, bot, hw = 52, 482, 168
    egg = (f"M{cx},{top} C{cx + hw*.72},{top} {cx + hw},{top + 150} {cx + hw*.99},{top + 255} "
           f"C{cx + hw*.97},{bot - 60} {cx + hw*.55},{bot} {cx},{bot} C{cx - hw*.55},{bot} {cx - hw*.97},{bot - 60} {cx - hw*.99},{top + 255} "
           f"C{cx - hw},{top + 150} {cx - hw*.72},{top} {cx},{top} Z")
    out = [
        '<g shape-rendering="geometricPrecision">',
        f'<circle cx="{cx}" cy="{top - 2}" r="15" fill="none" stroke="#c9cde0" stroke-width="5"/>',
        f'<path d="{egg}" fill="{SHELL}" stroke="{SHELL_EDGE}" stroke-width="5"/>',
        f'<path d="{egg}" fill="url(#dots)"/>',
        f'<ellipse cx="{cx - 92}" cy="{top + 110}" rx="20" ry="46" transform="rotate(25 {cx - 92} {top + 110})" fill="#fff" opacity=".45"/>',
        '</g>',
        P.bitmap_text("EMBI", SHELL_INK, 3, cx, top + 44, "middle"),
    ]
    bx, by, bw, bh = cx - 116, top + 82, 232, 238
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="30" fill="{BEZEL}" stroke="{SHELL_EDGE}" stroke-width="3" shape-rendering="geometricPrecision"/>')
    active = {
        "food": s["today_count"] == 0 and not n["ashes"], "light": s["night"], "play": n["happy"] >= 3,
        "medicine": n["sick"], "bath": n["poop"] > 0, "meter": True, "scold": False,
        "call": n["ashes"] or n["sick"] or n["hunger"] <= 1,
    }
    icons = list(P.TAMA_ICONS)
    for k, name in enumerate(icons):
        row, col = divmod(k, 4)
        ix = bx + 30 + col * 48
        iy = by + 12 if row == 0 else by + bh - 30
        on = active[name]
        blinky = '<animate attributeName="opacity" values="1;.25" dur="1s" calcMode="discrete" repeatCount="indefinite"/>' if on and name == "call" else ""
        out.append(f'<g>{P.sprite(P.TAMA_ICONS[name], SHELL_INK if on else "#f2b8c9", 2.25, ix, iy)}{blinky}</g>')
    out.append(_lcd(s, n, bx + 20, by + 42, bw - 40, bh - 84))
    for k, (dx, dy, r) in enumerate([(-58, 380, 15), (0, 400, 17), (58, 380, 15)]):
        out.append(f'<g shape-rendering="geometricPrecision"><circle cx="{cx + dx}" cy="{dy + 4}" r="{r}" fill="#a8243a"/><circle cx="{cx + dx}" cy="{dy}" r="{r}" fill="#e23b3b"/></g>'
                   f'<rect x="{cx + dx - r*.45:.0f}" y="{dy - r*.55:.0f}" width="{r*.4:.0f}" height="{r*.3:.0f}" fill="#ff8d8d"/>')
    return "".join(out)


def _ladder(s: dict, T: dict, x: float) -> str:
    out = [f'<text x="{x}" y="66" font-size="12.5" fill="{T["dim"]}">evolutions</text>']
    for k, (name, need) in enumerate(STAGES):
        y = 84 + k * 82
        rows = P.PET[P.PET_ORDER[k]]
        reached = k <= s["stage"]
        sc = 2.5
        w, h = P.size(rows)
        color = T["fg"] if reached else T["faint"]
        sil = {"#": color, "o": color if not reached else T["dim"], "e": color}
        out.append(P.sprite(rows, sil, sc, x + 30 - w * sc / 2, y + 26 - h * sc / 2))
        label = name if reached else "???"
        out.append(f'<text x="{x + 76}" y="{y + 24}" font-size="13" fill="{T["fg"] if reached else T["dim"]}">{label}</text>')
        out.append(f'<text x="{x + 76}" y="{y + 42}" font-size="11.5" fill="{T["dim"]}">{need} sparks</text>')
        if k == s["stage"]:
            out.append(f'<rect x="{x - 10}" y="{y + 8}" width="4" height="40" fill="{T["pink"]}"/>')
    return "".join(out)


def _log(s: dict, n: dict, T: dict, x: float) -> str:
    out = []
    y = 74
    out.append(f'<text x="{x}" y="{y}" font-size="22" font-weight="700" fill="{T["pink"]}">embi</text>')
    stage_txt = f"a {s['stage_name']}, stage {s['stage'] + 1} of 5" if not n["ashes"] else "an egg again, reborn from ash"
    out.append(f'<text x="{x + 70}" y="{y}" font-size="13" fill="{T["dim"]}">{stage_txt}</text>')

    def row(yy, label, value_svg="", value_txt=None):
        out.append(f'<text x="{x}" y="{yy}" font-size="13" fill="{T["dim"]}">{label}</text>')
        if value_txt is not None:
            out.append(f'<text x="{x + 92}" y="{yy}" font-size="13" fill="{T["fg"]}">{escape(value_txt)}</text>')
        out.append(value_svg)

    def hearts(yy, k):
        return "".join(P.sprite(P.HEART if i < k else P.HEART_EMPTY, T["red"] if i < k else T["faint"], 2.5, x + 92 + i * 22, yy - 13) for i in range(4))

    y += 40
    row(y, "hunger", hearts(y, n["hunger"]))
    y += 28
    row(y, "happy", hearts(y, n["happy"]))
    y += 28
    nxt = s["next_need"]
    prev = STAGES[s["stage"]][1]
    frac = 1 if nxt is None else (s["sparks"] - prev) / (nxt - prev)
    seg = "".join(f'<rect x="{x + 92 + i*9}" y="{y - 11}" width="7" height="12" fill="{T["amber"] if i < round(frac*18) else T["faint"]}"/>' for i in range(18))
    row(y, "sparks", seg + f'<text x="{x + 92 + 18*9 + 8}" y="{y}" font-size="13" fill="{T["fg"]}">{s["sparks"]}{f" / {nxt}" if nxt else ""}</text>')
    y += 28
    row(y, "age", value_txt=f"{s['age_days']:,} days")
    out.append(f'<text x="{x + 200}" y="{y}" font-size="13" fill="{T["dim"]}">weight <tspan fill="{T["fg"]}">{s["data"]["repos"]} g</tspan></text>')
    y += 28
    row(y, "streak", value_txt=f"{s['streak']} day{'s' if s['streak'] != 1 else ''}, best {s['best_streak']}")
    y += 28
    row(y, "last fed", value_txt=s["last_fed"])
    y += 40
    out.append(f'<text x="{x}" y="{y}" font-size="13" fill="{T["pink"]}">❯ <tspan fill="{T["fg"]}">{escape(n["status"])}</tspan></text>')
    y += 40
    for line in ["it eats contributions: commits, pull requests,", "issues, reviews. quiet days make it hungry",
                 "and messy. seven of them and it burns down", "to an egg and starts over."]:
        out.append(f'<text x="{x}" y="{y}" font-size="12" fill="{T["dim"]}">{line}</text>')
        y += 18
    out.append(f'<text x="{x}" y="{y + 10}" font-size="12" fill="{T["dim"]}">weight is one gram per repository.</text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    n = needs(s)
    defs = (f'<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r="3" fill="#fff" opacity=".55"/>'
            f'<circle cx="19" cy="19" r="3" fill="#fff" opacity=".55"/></pattern>'
            f'<pattern id="lcdgrid" width="{PS}" height="{PS}" patternUnits="userSpaceOnUse"><rect width="{PS}" height="1" fill="#000" opacity=".05"/>'
            f'<rect width="1" height="{PS}" fill="#000" opacity=".05"/></pattern>')
    content = _ladder(s, T, 40) + _device(s, n, 410) + _log(s, n, T, 620)
    return pane(1000, 500, theme, [("1", "agent", False), ("2", "embi", True), ("3", "nightshift", False)], content, defs)
