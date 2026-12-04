"""embi, an original pixel dragon. Built from shapes and shaded from the top left, then outlined like hand-made pixel art.

Stages: 0 egg, 1 hatchling, 2 whelp, 3 drake, 4 elder. render(stage) -> {(x, y): "#rrggbb"}, origin top-left, feet on the last row.
"""
from __future__ import annotations

import math
from functools import lru_cache

OUT, EDGE = "#060606", "#262626"
BODY = {"hi": "#f2f2f2", "mid": "#c9c9c9", "dk": "#8c8c8c"}
FAR = {"hi": "#8a8a8a", "mid": "#6f6f6f", "dk": "#555555"}
BELLY, PLATE = "#fbfbfb", "#d9d9d9"
MEMBRANE, MEMBRANE_LO, BONE = "#6a6a6a", "#4f4f4f", "#b4b4b4"
HORN, HORN_DK, SPINE = "#ffffff", "#b9b9b9", "#a0a0a0"
EYE, GLINT, MOUTH = "#050505", "#ffffff", "#3c3c3c"

# per stage: head radius, body rx, body ry, neck, leg, tail, wing span, horn, snout
PARAMS = {
    1: dict(head=6.6, brx=7.0, bry=6.0, neck=0.0, leg=3.0, tail=9, wing=6, horn=2.6, snout=3.6),
    2: dict(head=7.0, brx=9.0, bry=7.4, neck=3.5, leg=4.5, tail=14, wing=11, horn=4.2, snout=4.6),
    3: dict(head=7.4, brx=11.0, bry=8.8, neck=7.0, leg=6.0, tail=19, wing=17, horn=6.0, snout=5.6),
    4: dict(head=7.8, brx=13.0, bry=10.2, neck=10.0, leg=7.5, tail=25, wing=24, horn=8.0, snout=6.6),
}


def _in_poly(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _seg(px, py, x1, y1, x2, y2):
    """Distance from a point to a segment, and the unit normal pointing at the point."""
    dx, dy = x2 - x1, y2 - y1
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy or 1)))
    qx, qy = x1 + t * dx, y1 + t * dy
    d = math.hypot(px - qx, py - qy)
    return d, ((px - qx) / (d or 1), (py - qy) / (d or 1))


def _tone(nx, ny, r):
    """Light from the top left: rim facing it is bright, rim facing away is dark."""
    ld = -(nx * .6 + ny * .8)
    if r > .45 and ld > .35:
        return "hi"
    if r > .5 and ld < -.3:
        return "dk"
    return "mid"


class _Canvas:
    def __init__(self):
        self.layers = []  # (group, fn(x, y) -> colour | None)

    def ellipse(self, group, cx, cy, rx, ry, pal=BODY, tone=True):
        def f(x, y):
            nx, ny = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            r2 = nx * nx + ny * ny
            if r2 > 1:
                return None
            return pal[_tone(nx, ny, math.sqrt(r2))] if tone else pal
        self.layers.append((group, f))

    def capsule(self, group, x1, y1, x2, y2, r, pal=BODY):
        def f(x, y):
            d, (nx, ny) = _seg(x + .5, y + .5, x1, y1, x2, y2)
            return pal[_tone(nx, ny, d / r)] if d <= r else None
        self.layers.append((group, f))

    def poly(self, group, pts, colour):
        self.layers.append((group, lambda x, y: colour if _in_poly(x + .5, y + .5, pts) else None))

    def raw(self, group, fn):
        self.layers.append((group, fn))

    def draw(self, w, h, floor):
        grid = {}
        for li, (group, fn) in enumerate(self.layers):
            for y in range(h):
                for x in range(w):
                    c = fn(x, y)
                    if c:
                        grid[(x, y)] = (li, group, c)
        px = {k: v[2] for k, v in grid.items()}
        # inner contour: where a front part overlaps a back part of another group, the back part gets a dark edge
        for (x, y), (li, g, _) in grid.items():
            for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                o = grid.get(nb)
                if o and o[0] > li and o[1] != g and o[1] not in ("eye",):
                    px[(x, y)] = EDGE
                    break
        # outer contour, one pixel outside the silhouette
        for (x, y) in list(grid):
            for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if nb not in grid and nb[1] <= floor:
                    px[nb] = OUT
        # crop to content
        xs, ys = [p[0] for p in px], [p[1] for p in px]
        x0, y0 = min(xs), min(ys)
        self.offset = (x0, y0)
        return {(x - x0, y - y0): c for (x, y), c in px.items()}


def _egg() -> dict:
    cv = _Canvas()
    cx, cy, rx, ry = 10, 12, 7.5, 9.5

    def shell(x, y):
        fx, fy = x + .5 - cx, y + .5 - cy
        k = 1 + .16 * (fy / ry)  # narrower at the top
        nx, ny = fx / (rx * k), fy / ry
        r2 = nx * nx + ny * ny
        if r2 > 1:
            return None
        if (x + 2 * ((y // 3) % 2)) % 4 == 0 and y % 3 == 1 and r2 < .8:
            return PLATE if fx < 0 else BODY["dk"]
        return BODY[_tone(nx, ny, math.sqrt(r2))]
    cv.raw("shell", shell)
    return cv.draw(22, 23, 22)


def _dragon(k: int) -> dict:
    p = PARAMS[k]
    W, H = 120, 100
    floor = H - 4
    cv = _Canvas()
    bx = 62
    by = floor - p["leg"] - p["bry"] * .55
    brx, bry, hr = p["brx"], p["bry"], p["head"]
    if p["neck"]:
        hx, hy = bx + brx * .62 + p["neck"] * .45, by - bry * .7 - p["neck"] * .9 - hr * .35
    else:
        hx, hy = bx + brx * .4, by - bry - hr * .45

    # wings, behind everything that is torso
    sx, sy, span = bx + brx * .05, by - bry * .55, p["wing"]

    def wing(ox, oy, scale, membrane, bone):
        s = span * scale
        sh = (sx + ox, sy + oy)
        el = (sh[0] - s * .18, sh[1] - s * .95)
        tip = (sh[0] - s * .95, sh[1] - s * .72)
        f1 = (sh[0] - s * .78, sh[1] - s * .22)
        f2 = (sh[0] - s * .42, sh[1] - s * .05)
        n1 = (sh[0] - s * .72, sh[1] - s * .5)
        n2 = (sh[0] - s * .46, sh[1] - s * .32)
        base = (sh[0] + 1, sh[1] + 2)
        cv.poly("wing", [sh, el, tip, n1, f1, n2, f2, base], membrane)
        for a, b in ((sh, el), (el, tip), (el, f1), (el, f2)):
            cv.capsule("wing", *a, *b, .55 if (a, b) != (sh, el) else .9, {"hi": bone, "mid": bone, "dk": bone})

    if k >= 2:
        wing(-3, -1.5, .82, MEMBRANE_LO, FAR["hi"])
    wing(0, 0, 1, MEMBRANE, BONE)

    # far legs, far horn
    far_leg_r = 1.5 + .3 * k
    cv.capsule("farleg", bx + brx * .32, by + bry * .3, bx + brx * .36, floor - .5, far_leg_r, FAR)
    cv.capsule("farleg", bx - brx * .52, by + bry * .25, bx - brx * .55, floor - .5, far_leg_r + .3, FAR)
    hb = (hx - hr * .15, hy - hr * .62)
    hdir = (-.9, -.44)
    cv.capsule("farhorn", hb[0] + 2.2, hb[1] + .4, hb[0] + 2.2 + hdir[0] * p["horn"] * .85, hb[1] + .4 + hdir[1] * p["horn"] * .85, .9, {"hi": HORN_DK, "mid": HORN_DK, "dk": HORN_DK})

    # spines along the back
    for t in [i / 5 for i in range(1, 5)][: k + 1]:
        ang = math.pi * (1.05 + .45 * t)
        ex, ey = bx + brx * math.cos(ang) * .95, by + bry * math.sin(ang) * .95
        size = 1.4 + .45 * k
        cv.poly("spine", [(ex - size, ey + .5), (ex + size * .2, ey - size * 1.5), (ex + size, ey + .5)], SPINE)

    # tail: a tapered curve that dips to the floor and flicks up into a spade
    tx0, ty0 = bx - brx * .78, by + bry * .35
    L = p["tail"]
    pts = []
    for i in range(41):
        t = i / 40
        x = tx0 - L * t
        y = ty0 + (floor - 2.5 - ty0) * math.sin(min(1, t * 1.6) * math.pi / 2) - L * .55 * t ** 3
        pts.append((x, y, bry * .42 * (1 - t) + .9))
    for (x1, y1, r1), (x2, y2, _) in zip(pts, pts[1:]):
        cv.capsule("torso", x1, y1, x2, y2, r1)
    ex, ey, _ = pts[-1]
    dx, dy = ex - pts[-4][0], ey - pts[-4][1]
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    sp = 1.4 + .42 * k
    cv.poly("spade", [(ex - uy * sp, ey + ux * sp), (ex + ux * sp * 1.8, ey + uy * sp * 1.8), (ex + uy * sp, ey - ux * sp), (ex - ux * .5, ey - uy * .5)], SPINE)

    # torso: body, haunch, neck, head, snout
    cv.ellipse("torso", bx, by, brx, bry)
    cv.ellipse("torso", bx - brx * .5, by + bry * .25, bry * .55, bry * .6)
    if p["neck"]:
        cv.capsule("torso", bx + brx * .5, by - bry * .3, hx - hr * .2, hy + hr * .2, hr * .52)

    bcx, bcy, brx2, bry2 = bx + brx * .38, by + bry * .22, brx * .5, bry * .68

    def belly(x, y):
        fx, fy = (x + .5 - bcx) / brx2, (y + .5 - bcy) / bry2
        inb = fx * fx + fy * fy <= 1
        if not inb and p["neck"]:
            d, (nx, ny) = _seg(x + .5, y + .5, bx + brx * .5, by - bry * .3, hx - hr * .2, hy + hr * .2)
            inb = d <= hr * .52 and nx * .7 + ny * .7 > .35 and y + .5 > hy + hr * .3
        if not inb:
            return None
        return PLATE if y % 2 == 0 else BELLY
    cv.raw("torso", lambda x, y: belly(x, y) if cv_body(x, y) else None)

    def cv_body(x, y):
        fx, fy = (x + .5 - bx) / brx, (y + .5 - by) / bry
        if fx * fx + fy * fy <= .92:
            return True
        if p["neck"]:
            d, _ = _seg(x + .5, y + .5, bx + brx * .5, by - bry * .3, hx - hr * .2, hy + hr * .2)
            return d <= hr * .45
        return False

    # near legs, in front of the body: a thigh that tapers into a short shin and a clawed foot
    leg_r = 1.3 + .3 * k
    fl = (bx + brx * .58, by + bry * .3)
    cv.ellipse("leg", fl[0] - .5, fl[1] + 1, leg_r + 1.2, bry * .34)
    cv.capsule("leg", fl[0], fl[1] + 1, fl[0] + .8, floor - 1.2, leg_r)
    cv.ellipse("leg", fl[0] + 1.6, floor - .7, leg_r + 1.4, 1.3)
    hl = (bx - brx * .42, by + bry * .2)
    cv.ellipse("haunch", hl[0], hl[1], bry * .48, bry * .56)
    cv.capsule("haunch", hl[0] + bry * .12, hl[1] + bry * .3, hl[0] + bry * .2, floor - 1.2, leg_r + .2)
    cv.ellipse("haunch", hl[0] + bry * .2 + 1.6, floor - .7, leg_r + 1.6, 1.3)
    for fx0 in (fl[0] + 1.6 + leg_r + 1.4, hl[0] + bry * .2 + 1.6 + leg_r + 1.6):  # claws
        cv.raw("claw", lambda x, y, fx0=fx0: HORN_DK if abs(x + .5 - fx0) < .9 and floor - 1 <= y <= floor - 1 else None)

    # head and snout
    cv.ellipse("head", hx, hy, hr, hr * .86)
    snx, sny = hx + hr * .78 + p["snout"] * .3, hy + hr * .3
    cv.ellipse("head", snx, sny, p["snout"] * .8, hr * .5)
    mid = (hb[0] + hdir[0] * p["horn"] * .55, hb[1] + hdir[1] * p["horn"] * .55)
    end = (mid[0] + hdir[0] * p["horn"] * .45, mid[1] + (hdir[1] - .35) * p["horn"] * .45)  # sweeps back, then lifts
    cv.capsule("horn", *hb, *mid, 1.3, {"hi": HORN, "mid": HORN, "dk": HORN_DK})
    cv.capsule("horn", *mid, *end, .75, {"hi": HORN, "mid": HORN, "dk": HORN_DK})

    px = cv.draw(W, H, floor)
    ox, oy = cv.offset
    return px, (hx - ox, hy - oy, hr, snx - ox, sny - oy)


@lru_cache(maxsize=None)
def _built(stage: int):
    if stage == 0:
        return _egg(), None
    return _dragon(stage)


def _face(px: dict, stage: int, closed: bool) -> dict:
    """Eye, nostril and mouth are placed on the cropped sprite so they stay crisp at every stage."""
    px = dict(px)
    if stage == 0:
        return px
    hx, hy, hr, snx, sny = _built(stage)[1]
    ex, ey = round(hx + hr * .3), round(hy - hr * .22)
    eh = 3
    for dy in range(eh):
        for dx in range(2):
            if closed:
                px[(ex + dx, ey + dy)] = EYE if dy == eh - 1 else BODY["mid"]
            else:
                px[(ex + dx, ey + dy)] = GLINT if (dx, dy) == (0, 0) else EYE
    px[(round(snx + 1.5), round(sny - hr * .22))] = MOUTH  # nostril
    my = round(sny + hr * .22)
    for dx in range(round(hr * .55)):
        px[(round(snx + 2 - dx), my)] = MOUTH
    return px


def sprite(stage: int, closed: bool = False) -> dict:
    return _face(_built(stage)[0], stage, closed)


def size(stage: int) -> tuple[int, int]:
    px = _built(stage)[0]
    return max(x for x, _ in px) + 1, max(y for _, y in px) + 1
