"""Kage: a soft fox spirit that grows into a nine-tailed eclipse deity.

Built from shapes, shaded from the top left and outlined like hand-made pixel art. Four views (front, right, back, left)
so the chamber can turn it around. frame(stage, view, blink=False, sway=0) -> {(x, y): "#rrggbb"}, feet on the last row.
"""
from __future__ import annotations

import math
from functools import lru_cache

OUT, EDGE = "#060606", "#2a2a2a"
FUR = {"hi": "#f2f2f2", "mid": "#cdcdcd", "dk": "#959595"}
FAR = {"hi": "#9a9a9a", "mid": "#7e7e7e", "dk": "#646464"}
WHITE = {"hi": "#ffffff", "mid": "#f4f4f4", "dk": "#dedede"}
TAIL = {"hi": "#bdbdbd", "mid": "#969696", "dk": "#6e6e6e"}
DARK = {"hi": "#4a4a4a", "mid": "#3a3a3a", "dk": "#2c2c2c"}
EYE, GLINT, MARK = "#050505", "#ffffff", "#3a3a3a"

TAILS = [1, 3, 5, 7, 9]
SIZE = [.70, .82, .94, 1.08, 1.18]
TAIL_LEN = [20, 26, 31, 40, 47]
COATS = [FUR, FUR, {"hi": "#dfdfdf", "mid": "#ababab", "dk": "#777777"},
         {"hi": "#9a9a9a", "mid": "#525252", "dk": "#303030"},
         {"hi": "#6d6d6d", "mid": "#292929", "dk": "#141414"}]
TAIL_COATS = [TAIL, TAIL, {"hi": "#cdcdcd", "mid": "#8d8d8d", "dk": "#626262"},
              {"hi": "#888888", "mid": "#505050", "dk": "#303030"},
              {"hi": "#d5d5d5", "mid": "#6b6b6b", "dk": "#353535"}]


def _in_poly(x, y, pts):
    inside, j = False, len(pts) - 1
    for i in range(len(pts)):
        (xi, yi), (xj, yj) = pts[i], pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy or 1)))
    qx, qy = x1 + t * dx, y1 + t * dy
    d = math.hypot(px - qx, py - qy)
    return d, ((px - qx) / (d or 1), (py - qy) / (d or 1))


def _tone(nx, ny, r):
    ld = -(nx * .6 + ny * .8)
    if r > .45 and ld > .35:
        return "hi"
    if r > .5 and ld < -.3:
        return "dk"
    return "mid"


_PART = "all"  # which layer frame() draws: "all", "body", "head", "ear-1"/"ear1", "leg-1"/"leg1"/"far", "tail<i>"


def part_of(group: str) -> str:
    """The movable layer a drawing group belongs to."""
    if group.startswith("tail"):
        return group
    if group in ("head", "face", "crown"):
        return "head"
    if group == "ear":
        return "ear1"
    if group in ("ear-1", "ear1", "leg-1", "leg1", "leg", "far"):
        return {"leg": "leg1"}.get(group, group)
    return "body"


def _keep(group: str) -> bool:
    return _PART == "all" or part_of(group) == _PART


class _Canvas:
    def __init__(self):
        self.layers = []  # (group, bbox, fn)

    def _add(self, group, bbox, fn):
        if not _keep(group):
            return
        x0, y0, x1, y1 = bbox
        self.layers.append((group, (math.floor(x0) - 1, math.floor(y0) - 1, math.ceil(x1) + 1, math.ceil(y1) + 1), fn))

    def ellipse(self, group, cx, cy, rx, ry, pal=FUR, paint=None):
        def f(x, y):
            nx, ny = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            r2 = nx * nx + ny * ny
            if r2 > 1:
                return None
            tone = _tone(nx, ny, math.sqrt(r2))
            return (paint(x, y, tone) if paint else None) or pal[tone]
        self._add(group, (cx - rx, cy - ry, cx + rx, cy + ry), f)

    def capsule(self, group, x1, y1, x2, y2, r, pal=FUR, paint=None):
        def f(x, y):
            d, (nx, ny) = _seg(x + .5, y + .5, x1, y1, x2, y2)
            if d > r:
                return None
            tone = _tone(nx, ny, d / r)
            return (paint(x, y, tone) if paint else None) or pal[tone]
        self._add(group, (min(x1, x2) - r, min(y1, y2) - r, max(x1, x2) + r, max(y1, y2) + r), f)

    def poly(self, group, pts, colour):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self._add(group, (min(xs), min(ys), max(xs), max(ys)), lambda x, y: colour if _in_poly(x + .5, y + .5, pts) else None)

    def dots(self, group, cells, colour):
        cells = set(cells)
        xs, ys = [c[0] for c in cells], [c[1] for c in cells]
        self._add(group, (min(xs), min(ys), max(xs) + 1, max(ys) + 1), lambda x, y: colour if (x, y) in cells else None)

    def draw(self, floor, outline=OUT):
        grid = {}
        if not self.layers:
            return {}
        for li, (group, (x0, y0, x1, y1), fn) in enumerate(self.layers):
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    c = fn(x, y)
                    if c:
                        grid[(x, y)] = (li, group, c)
        px = {k: v[2] for k, v in grid.items()}
        for (x, y), (li, g, _) in grid.items():  # inner contour where a front part overlaps another part
            if g == "face":
                continue
            for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                o = grid.get(nb)
                if o and o[0] > li and o[1] != g and o[1] != "face":
                    px[(x, y)] = EDGE
                    break
        for (x, y) in list(grid):  # outer contour
            for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if nb not in grid and nb[1] <= floor:
                    px[nb] = outline
        return px


def _tail(cv, name, bx, by, ang, L, rmax, curl, pal=TAIL, glow=False):
    """A bushy plume: rises, swells, then flicks outward at a pale flame tip."""
    a = math.radians(ang)
    dx, dy = math.cos(a), -math.sin(a)
    px_, py_ = -dy * curl, dx * curl
    tip = .74 if glow else .8
    pts = []
    n = 16
    for i in range(n + 1):
        t = i / n
        bend = L * (.08 * math.sin(math.pi * t) + .38 * t ** 3)
        r = rmax * max(0, .55 + 1.6 * t - 2.0 * t * t) * (1 - t ** 4)  # swells, then burns down to a point
        pts.append((bx + dx * L * t + px_ * bend, by + dy * L * t + py_ * bend, r, t))
    for (x1, y1, r1, t1), (x2, y2, _, _) in zip(pts, pts[1:]):
        cv.capsule(name, x1, y1, x2, y2, max(.9, r1), WHITE if t1 >= tip else pal)


def _halo(cv, cx, cy, r):
    """Thin broken ring behind the head of the final form."""
    def f(x, y):
        d = math.hypot(x + .5 - cx, y + .5 - cy)
        ang = math.degrees(math.atan2(y + .5 - cy, x + .5 - cx)) % 360
        return WHITE["hi"] if abs(d - r) < .75 and int(ang // 15) % 4 != 3 else None
    cv._add("halo", (cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), f)


def _regalia(cv, k, cx, hy, u, side=False):
    """A ruff becomes ceremonial armour, then an open celestial crown."""
    if k < 2:
        return
    for sx in (-1, 1):
        for j in range(min(2, k - 1)):
            yy = hy + (7 + j * 4) * u
            cv.poly("ruff", [(cx + sx * 3 * u, yy - 2 * u),
                             (cx + sx * (10 + k + j) * u, yy - 3 * u),
                             (cx + sx * 5 * u, yy + 4 * u)], WHITE["mid"])
    if k >= 3:
        for sx in (-1, 1):  # short horns swept outward from the brow
            cv.poly("crown", [(cx + sx * 2.5 * u, hy - 4.5 * u), (cx + sx * 8.5 * u, hy - (9 + k) * u),
                              (cx + sx * 5 * u, hy - 4 * u)], WHITE["mid"])


def _wings(n, sway):
    """Front fan split into two wings so no tail ever rises straight up behind the head."""
    if n == 1:
        return [150 + sway]
    left = (n + 1) // 2
    right = n - left
    span = lambda m, lo, hi: [lo + (hi - lo) * i / max(1, m - 1) for i in range(m)] if m > 1 else [(lo + hi) / 2]
    angs = span(right, 10, 64) + span(left, 116, 170)
    return [a + (sway if i % 2 else -sway) for i, a in enumerate(angs)]


def _fan(n, lo, hi, sway):
    if n == 1:
        return [(lo + hi) / 2 + sway]
    return [lo + (hi - lo) * i / (n - 1) + (sway if i % 2 else -sway) for i in range(n)]


def _side(k, blink, sway):
    u, n = SIZE[k], TAILS[k]
    fur = COATS[k]
    cv = _Canvas()
    floor, bx = 116, 70
    L, rmax = TAIL_LEN[k] * u * .9, 4.2 * u + .4
    hx, hy = bx + 13 * u, floor - (30 + k * 1.3) * u
    # tails behind everything, the furthest back first
    for i, a in sorted(enumerate(_fan(n, 98, 196, sway)), key=lambda p: -p[1]):
        _tail(cv, f"tail{i}", bx - 6 * u, floor - 8 * u, a, L, rmax, 1, TAIL_COATS[k], k >= 3)
    # far legs and far ear
    sock = lambda x, y, t: DARK[t] if y > floor - 5 * u else None
    cv.capsule("far", bx + 9.5 * u, floor - 12 * u, bx + 10 * u, floor - 1, 1.8 * u, FAR, sock)
    cv.poly("farear", [(hx - 4 * u, hy - 3.5 * u), (hx, hy - 4.5 * u), (hx - 3 * u, hy - 13 * u)], FAR["mid"])
    # body
    cv.ellipse("torso", bx, floor - 9 * u, 11 * u, 9 * u, fur)
    cv.ellipse("torso", bx + 9 * u, floor - 17 * u, 7 * u, 12 * u, fur,
               paint=lambda x, y, t: WHITE[t] if k < 4 and x + .5 > bx + 11 * u and y < floor - 9 * u else None)
    cv.capsule("torso", bx + 10 * u, floor - 24 * u, hx, hy, 4.2 * u, fur,
               paint=lambda x, y, t: WHITE[t] if k < 4 and x + .5 > hx - 1 * u and y > hy + 1 * u else None)
    cv.capsule("leg", bx + 12.5 * u, floor - 12 * u, bx + 13.5 * u, floor - 1, 2 * u, fur, sock)
    cv.ellipse("leg", bx + 15 * u, floor - .7, 3 * u, 1.3, DARK)
    cv.ellipse("hind", bx + 3 * u, floor - .7, 4.2 * u, 1.4, DARK)
    # head, cheek ruff, muzzle, ear
    if k == 4:
        _halo(cv, hx - 1 * u, hy - 3 * u, 15 * u)
    cv.poly("torso", [(hx - 3 * u, hy + 1 * u), (hx - 9 * u, hy + 6 * u), (hx - 1 * u, hy + 5.5 * u)], WHITE["mid"])
    cv.ellipse("head", hx, hy, 6.5 * u, 5.5 * u, fur)
    cv.ellipse("head", hx + 6.2 * u, hy + 1.6 * u, 4.6 * u, 2.6 * u, fur,
               paint=lambda x, y, t: WHITE[t] if k < 3 and y + .5 > hy + 1.6 * u else None)
    ear = [(hx - 4 * u, hy - 3 * u), (hx + 2.8 * u, hy - 4.8 * u), (hx - 1.6 * u, hy - 13.5 * u)]
    cv.poly("ear", ear, fur["hi"])
    cv.poly("ear", [(hx - 2.2 * u, hy - 4.4 * u), (hx + 1 * u, hy - 5.2 * u), (hx - 1.4 * u, hy - 10.5 * u)], DARK["mid"])
    # face
    ex, ey = round(hx + 2.4 * u), round(hy - 1.2 * u)
    if k >= 2:
        cv.poly("face", [(hx - u, hy - 2 * u), (hx + 6 * u, hy - 3 * u), (hx + 3 * u, hy + u)], DARK["dk"])
    if blink:
        cv.dots("face", [(ex, ey + 1), (ex + 1, ey + 1), (ex + 2, ey)], EYE)
    elif k >= 2:
        cv.dots("face", [(ex, ey), (ex + 1, ey), (ex + 2, ey - 1)], GLINT)
    else:
        cv.dots("face", [(ex + 1, ey), (ex + 2, ey), (ex, ey + 1), (ex + 1, ey + 1)], EYE)
        cv.dots("face", [(ex + 1, ey)], GLINT)
    cv.dots("face", [(round(hx + 10.4 * u), round(hy + .4 * u))], EYE)  # nose
    cv.dots("face", [(round(hx - 1 * u), round(hy - 4 * u) + d) for d in range(2)] + [(round(hx), round(hy - 3 * u))], MARK)
    _regalia(cv, k, hx - 2 * u, hy, u, side=True)
    return cv.draw(floor, "#939393" if k >= 3 else OUT)


def _front(k, blink, sway, back=False):
    u, n = SIZE[k], TAILS[k]
    fur = COATS[k]
    cv = _Canvas()
    floor, cx = 116, 70
    L, rmax = TAIL_LEN[k] * u * .95, 4.4 * u + .4
    hy = floor - (28 + k * 1.5) * u
    angles = _wings(n, sway)

    def tails():
        order = sorted(enumerate(angles), key=lambda p: -abs(p[1] - 90))  # outermost first, centre on top
        for i, a in order:
            curl = 1 if a > 90 else -1
            length = L * ((1.0 if i % 2 == 0 else .8) if n > 3 else 1.0)  # alternate long and short plumes
            _tail(cv, f"tail{i}", cx, floor - 11 * u, a, length, rmax, curl, TAIL_COATS[k], k >= 3)

    if not back:
        tails()
    sock = lambda x, y, t: DARK[t] if y > floor - 5 * u else None
    bib = (lambda x, y, t: WHITE[t] if ((x + .5 - cx) / (4.6 * u)) ** 2 + ((y + .5 - (floor - 18 * u)) / (8 * u)) ** 2 <= 1 else None)
    cv.ellipse("torso", cx, floor - 9 * u, 10 * u, 9 * u, fur, paint=None if back or k == 4 else bib)
    cv.ellipse("torso", cx, floor - 17 * u, 7 * u, 10 * u, fur, paint=None if back or k == 4 else bib)
    for sx in (-1, 1):
        cv.ellipse("hind", cx + sx * 7.5 * u, floor - .7, 3.4 * u, 1.4, DARK)
    if not back:
        for sx in (-1, 1):
            cv.capsule(f"leg{sx}", cx + sx * 2.4 * u, floor - 9 * u, cx + sx * 2.5 * u, floor - 1, 1.8 * u, fur, sock)
            cv.ellipse(f"leg{sx}", cx + sx * 2.7 * u, floor - .7, 2.4 * u, 1.3, DARK)
    # cheek ruff and head
    for sx in (-1, 1):
        cv.poly("torso", [(cx + sx * 5.5 * u, hy - 1 * u), (cx + sx * 11 * u, hy + 5 * u), (cx + sx * 3 * u, hy + 5.5 * u)],
                fur["mid"] if back else WHITE["mid"])
    if k == 4:
        _halo(cv, cx, hy - 4 * u, 19 * u)
    # Round and wide as a cub; long and angular at the higher forms.
    cv.ellipse("head", cx, hy, (9.8 if k == 0 else 8.8 - k * .45) * u, (7.2 if k == 0 else 6.8 - k * .35) * u, fur)
    for sx in (-1, 1):
        ear = [(cx + sx * 7.6 * u, hy - 1.5 * u), (cx + sx * 2.4 * u, hy - 5.4 * u), (cx + sx * 7.4 * u, hy - 12.5 * u)]
        cv.poly(f"ear{sx}", ear, fur["hi"] if not back else fur["mid"])
        if not back and k < 4:
            cv.poly(f"ear{sx}", [(cx + sx * 6.4 * u, hy - 3.6 * u), (cx + sx * 4 * u, hy - 5.2 * u), (cx + sx * 6.6 * u, hy - 10 * u)], DARK["mid"])
        else:
            cv.poly(f"ear{sx}", [(cx + sx * 7.5 * u, hy - 9 * u), (cx + sx * 6 * u, hy - 9.4 * u), (cx + sx * 7.4 * u, hy - 12.5 * u)], DARK["mid"])
    if back:
        _regalia(cv, k, cx, hy, u)
        tails()
        return cv.draw(floor, "#939393" if k >= 3 else OUT)
    cv.ellipse("head", cx, hy + 2.8 * u, 3.8 * u, 2.6 * u, DARK if k == 4 else WHITE)
    c = round(cx)
    ey = round(hy - .6 * u)
    for sx in (-1, 1):
        ex = round(cx + sx * 3.4 * u)
        if k >= 2:
            cv.poly("face", [(cx + sx * 1.3 * u, hy - 1.5 * u), (cx + sx * 7 * u, hy - 3.5 * u),
                             (cx + sx * 5 * u, hy + 2 * u), (cx + sx * 2 * u, hy + u)], DARK["dk"])
        if k == 0 and not blink:
            cv.ellipse("face", ex, ey + .5, 1.45, 1.7, {t: EYE for t in ("hi", "mid", "dk")})
            cv.dots("face", [(ex - 1, ey)], GLINT)
        elif blink:
            cv.dots("face", [(ex - 1, ey + 1), (ex, ey + 1), (ex + 1, ey + 1)], EYE)
        elif k >= 2:
            cv.dots("face", [(ex - sx, ey + 1), (ex, ey), (ex + sx, ey)], GLINT)
            if k == 4:
                cv.dots("face", [(ex+2*sx,ey-1),(ex+sx,ey+2),(ex+sx,ey+3)], GLINT)
        else:
            row0 = [ex - 1, ex] if sx < 0 else [ex, ex + 1]
            row1 = [ex, ex + 1] if sx < 0 else [ex - 1, ex]
            cv.dots("face", [(x, ey) for x in row0] + [(x, ey + 1) for x in row1], EYE)
            cv.dots("face", [(row0[0] if sx < 0 else row0[1], ey)], GLINT)
    cv.dots("face", [(c - 1, round(hy + 2 * u)), (c, round(hy + 2 * u))], EYE)  # nose
    if k == 4:
        for sx in (-1,1):
            xx = round(cx+sx*2*u)
            yy = round(hy+4*u)
            cv.dots("face",[(xx,yy),(xx,yy+1),(xx,yy+2)],GLINT)
    mark_y = round(hy - 4.6 * u)
    cv.dots("face", [(c - 1, mark_y + 1), (c, mark_y + 1), (c - 1, mark_y + 2), (c, mark_y + 2), (c, mark_y), (c - 1, mark_y + 3) if u > .8 else (c, mark_y + 2)], GLINT if k >= 3 else MARK)
    _regalia(cv, k, cx, hy, u)
    return cv.draw(floor, "#939393" if k >= 3 else OUT)


def _crop(px):
    if not px:
        return px, (70, 116, 70, 116)
    xs, ys = [p[0] for p in px], [p[1] for p in px]
    return px, (min(xs), min(ys), max(xs), max(ys))


@lru_cache(maxsize=None)
def frame(stage: int, view: str, blink: bool = False, sway: int = 0, part: str = "all") -> tuple:
    """Pixels plus their bounding box, in a shared coordinate space (x 70 is the centre line, y 116 the floor)."""
    global _PART
    _PART = part
    try:
        return _frame(stage, view, blink, sway)
    finally:
        _PART = "all"


def _frame(stage, view, blink, sway):
    if view == "front":
        px = _front(stage, blink, sway)
    elif view == "back":
        px = _front(stage, blink, sway, back=True)
    else:
        px = _side(stage, blink, sway)
        if view == "left":
            px = {(140 - x, y): c for (x, y), c in px.items()}
    return _crop(px)


@lru_cache(maxsize=None)
def bounds(stage: int) -> tuple[int, int, int, int]:
    """Union box over every view, so all frames share one anchor."""
    boxes = [frame(stage, v, sway=s)[1] for v in ("front", "back", "right", "left") for s in (-3, 0, 3)]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def pixels(stage: int, view: str = "front", blink: bool = False, sway: int = 0, part: str = "all") -> dict:
    """Frame shifted so the union box starts at (0, 0). part picks the body or one set of tails."""
    x0, y0, _, _ = bounds(stage)
    px, _ = frame(stage, view, blink, sway, part)
    return {(x - x0, y - y0): c for (x, y), c in px.items()}


def size(stage: int) -> tuple[int, int]:
    x0, y0, x1, y1 = bounds(stage)
    return x1 - x0 + 1, y1 - y0 + 1


def tail_root(stage: int, view: str) -> tuple[float, float]:
    """Where the tails leave the body, in pixels() coordinates: the pivot they sway around."""
    x0, y0, _, _ = bounds(stage)
    u = SIZE[stage]
    if view in ("front", "back"):
        x, y = 70, 116 - 11 * u
    else:
        x, y = 70 - 6 * u, 116 - 8 * u
        if view == "left":
            x = 140 - x
    return x - x0, y - y0


def pivot(stage: int, view: str, part: str) -> tuple[float, float]:
    """The joint a layer turns around (neck, ear base, shoulder, tail root), in pixels() coordinates."""
    if part.startswith("tail"):
        return tail_root(stage, view)
    x0, y0, _, _ = bounds(stage)
    u, floor = SIZE[stage], 116
    if view in ("front", "back"):
        cx, hy = 70, floor - (28 + stage * 1.5) * u
        x, y = {"head": (cx, hy + 5 * u), "ear-1": (cx - 5 * u, hy - 3.5 * u), "ear1": (cx + 5 * u, hy - 3.5 * u),
                "leg-1": (cx - 2.4 * u, floor - 9 * u), "leg1": (cx + 2.4 * u, floor - 9 * u)}.get(part, (cx, floor))
    else:
        bx = 70
        hx, hy = bx + 13 * u, floor - (30 + stage * 1.3) * u
        x, y = {"head": (hx - 2 * u, hy + 4 * u), "ear1": (hx - .6 * u, hy - 4 * u),
                "leg1": (bx + 12.5 * u, floor - 12 * u), "far": (bx + 9.5 * u, floor - 12 * u)}.get(part, (bx, floor))
        if view == "left":
            x = 140 - x
    return x - x0, y - y0


def mouth(stage: int, view: str) -> tuple[float, float]:
    """Where the tongue comes out, in pixels() coordinates."""
    x0, y0, _, _ = bounds(stage)
    u, floor = SIZE[stage], 116
    if view in ("front", "back"):
        x, y = 70, floor - (28 + stage * 1.5) * u + 2.8 * u + 1.6 * u
    else:
        hx, hy = 70 + 13 * u, floor - (30 + stage * 1.3) * u
        x, y = hx + 8.8 * u, hy + 3.4 * u
        if view == "left":
            x = 140 - x
    return x - x0, y - y0
