"""Sheet 2: the specimen. The tamagotchi drawn like a technical diagram, live stats as callouts."""
from __future__ import annotations

from xml.sax.saxutils import escape

from . import pixel as P
from .data import STAGES
from .frame import THEMES, sheet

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


def _device(s: dict, n: dict, cx: float, top: float) -> tuple[str, dict]:
    bot, hw = top + 430, 168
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
    for k, name in enumerate(P.TAMA_ICONS):
        row, col = divmod(k, 4)
        ix = bx + 30 + col * 48
        iy = by + 12 if row == 0 else by + bh - 30
        on = active[name]
        blinky = '<animate attributeName="opacity" values="1;.25" dur="1s" calcMode="discrete" repeatCount="indefinite"/>' if on and name == "call" else ""
        out.append(f'<g>{P.sprite(P.TAMA_ICONS[name], SHELL_INK if on else "#f2b8c9", 2.25, ix, iy)}{blinky}</g>')
    lx, ly, lw, lh = bx + 20, by + 42, bw - 40, bh - 84
    out.append(_lcd(s, n, lx, ly, lw, lh))
    for dx, dy, r in [(-58, 328, 15), (0, 348, 17), (58, 328, 15)]:
        yy = top + dy
        out.append(f'<g shape-rendering="geometricPrecision"><circle cx="{cx + dx}" cy="{yy + 4}" r="{r}" fill="#a8243a"/><circle cx="{cx + dx}" cy="{yy}" r="{r}" fill="#e23b3b"/></g>'
                   f'<rect x="{cx + dx - r*.45:.0f}" y="{yy - r*.55:.0f}" width="{r*.4:.0f}" height="{r*.3:.0f}" fill="#ff8d8d"/>')
    anchors = dict(
        ring=(cx, top - 17), icons=(bx + 183, by + 21), clock=(lx + 2, ly + 14), hearts=(lx + lw - 2, ly + 14),
        pet=(lx + lw / 2 - 8, ly + lh - 44), waste=(lx + lw - 20, ly + lh - 22),
        shell_hi=(cx - hw + 10, top + 170), shell_lo=(cx - hw + 4, top + 290),
        btn_l=(cx - 58, top + 328), btn_r=(cx + 58, top + 328), bot=bot, hw=hw,
    )
    return "".join(out), anchors


def _callout(T, letter, label, value, note, anchor, x, y, side):
    """Drawing callout: lettered balloon, leader line to the part, label, value and note."""
    ax, ay = anchor
    out = [f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{ax:.0f}" y2="{ay:.0f}" stroke="{T["dim"]}" stroke-opacity=".75" stroke-width="1" shape-rendering="geometricPrecision"/>',
           f'<circle cx="{ax:.0f}" cy="{ay:.0f}" r="3" fill="{T["orange"]}" shape-rendering="geometricPrecision"/>',
           f'<circle cx="{x:.0f}" cy="{y:.0f}" r="11" fill="{T["panel"]}" stroke="{T["rule"]}" shape-rendering="geometricPrecision"/>',
           P.bitmap_text(letter, T["orange"], 1.5, x + .5, y - 5, "middle")]
    tx = x + 20 if side == "right" else x - 20
    anc = "start" if side == "right" else "end"
    out.append(P.bitmap_text(label, T["orange"], 1.5, tx, y - 6, anc))
    out.append(f'<text x="{tx:.0f}" y="{y + 22:.0f}" font-size="13" fill="{T["fg"]}" text-anchor="{anc}">{escape(value)}</text>')
    if note:
        out.append(f'<text x="{tx:.0f}" y="{y + 39:.0f}" font-size="11" fill="{T["dim"]}" text-anchor="{anc}">{escape(note)}</text>')
    return "".join(out)


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    n = needs(s)
    W, H, cx, top = 1000, 600, 500, 112
    dev, A = _device(s, n, cx, top)
    stage = s["stage_name"] if not n["ashes"] else "egg, reborn from ash"
    nxt = s["next_need"]
    head, _, tail = n["status"].partition(". ")
    left = [
        ("H", "AGE", f"{s['age_days']:,} days", f"hatched {s['launch'].strftime('%d %b %Y')}", A["ring"]),
        ("J", "CLOCK", s["local"].strftime("%H:%M PHT"), "sleeps 22:00 to 06:00", A["clock"]),
        ("K", "HAPPY", f"{n['happy']} of 4", f"active {s['active7']} of the last 7 days", A["shell_hi"]),
        ("L", "MASS", f"{s['data']['repos']} g", "one gram per repository", A["shell_lo"]),
        ("M", "STREAK", f"{s['streak']} day{'s' if s['streak'] != 1 else ''}", f"best run {s['best_streak']} days", A["btn_l"]),
    ]
    right = [
        ("A", "STATUS", head + ("." if tail else ""), tail, A["icons"]),
        ("B", "HUNGER", f"{n['hunger']} of 4", "one heart lost per quiet day", A["hearts"]),
        ("C", "SPECIMEN", f"embi, {stage}", f"stage {s['stage'] + 1} of 5, {s['sparks']}{f'/{nxt}' if nxt else ''} sparks", A["pet"]),
        ("D", "WASTE", f"{n['poop']} unit{'s' if n['poop'] != 1 else ''}", "piles up after 2 quiet days", A["waste"]),
        ("E", "FEED", "any contribution", "commit, pull request, issue, review", A["btn_r"]),
    ]
    ys = [112 + k * 92 for k in range(5)]
    call = [_callout(T, *c[:4], c[4], 300, y, "left") for c, y in zip(left, ys)]
    call += [_callout(T, *c[:4], c[4], 700, y, "right") for c, y in zip(right, ys)]

    bot, hw = A["bot"], A["hw"]
    marks = [f'<line x1="{cx}" y1="{top - 40}" x2="{cx}" y2="{bot + 14}" stroke="{T["rule"]}" stroke-dasharray="14 4 2 4"/>',
             f'<line x1="{cx - hw}" y1="{bot + 22}" x2="{cx + hw}" y2="{bot + 22}" stroke="{T["rule"]}"/>',
             f'<rect x="{cx - hw}" y="{bot + 16}" width="1" height="12" fill="{T["rule"]}"/><rect x="{cx + hw}" y="{bot + 16}" width="1" height="12" fill="{T["rule"]}"/>',
             f'<rect x="{cx - 40}" y="{bot + 15}" width="80" height="14" fill="{T["bg"]}"/>',
             P.bitmap_text("SCALE 1:1", T["dim"], 1.5, cx, bot + 17, "middle")]
    defs = (f'<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r="3" fill="#fff" opacity=".55"/>'
            f'<circle cx="19" cy="19" r="3" fill="#fff" opacity=".55"/></pattern>'
            f'<pattern id="lcdgrid" width="{PS}" height="{PS}" patternUnits="userSpaceOnUse"><rect width="{PS}" height="1" fill="#000" opacity=".05"/>'
            f'<rect width="1" height="{PS}" fill="#000" opacity=".05"/></pattern>')
    return sheet(W, H, theme, 2, "specimen: embi", s["sync"], "".join(marks) + dev + "".join(call), defs)
