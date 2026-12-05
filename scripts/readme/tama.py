"""Sheet 05: the sanctum. Kage, an original pixel kitsune, climbs from wisp to eclipse deity and turns around in its chamber."""
from __future__ import annotations

import datetime as dt
import bisect
import math
import random
from xml.sax.saxutils import escape

from . import fox as FX
from . import pixel as P
from .data import STAGES, EVOLUTION_DAYS, stage_for, evolution_progress
from .frame import THEMES, sheet

NAME = "KAGE"  # shadow, in Japanese
FLAME = [".#.", "##.", "###", "###", ".#."]
MOTION = """<style>
@keyframes kage-orbit {to{transform:rotate(360deg)}}
@keyframes kage-drift {0%,100%{transform:translateY(0);opacity:.3}50%{transform:translateY(-12px);opacity:.85}}
@keyframes kage-shimmer {0%,100%{opacity:.2}50%{opacity:.7}}
.orbit {animation:kage-orbit 90s linear infinite;transform-origin:254px 316px}
.drift {animation:kage-drift 6s cubic-bezier(.77,0,.175,1) infinite}
.shimmer {animation:kage-shimmer 7s cubic-bezier(.77,0,.175,1) infinite}
@media(prefers-reduced-motion:reduce){
 .orbit,.drift,.shimmer{animation:none!important}
 .fox-pose{animation:none!important;opacity:0!important}
 .fox-pose.rest{opacity:1!important}
}
</style>"""


def needs(s: dict) -> dict:
    dormant = s["idle"] >= 7
    hunger = 4 if s["today_count"] > 0 else max(0, 4 - s["idle"])
    happy = round(s["active7"] / 7 * 4)
    if dormant:
        status = "dormant. one contribution wakes it."
    elif s["night"]:
        status = "asleep until 06:00, Philippine time."
    elif s["idle"] >= 5:
        status = "restless. it has not been fed in days."
    elif s["today_count"] == 0:
        status = "waiting. nothing shipped yet today."
    else:
        status = "fed, and watching the code."
    return dict(dormant=dormant, hunger=hunger, happy=happy, status=status)


def scale_for(stage: int) -> float:
    w, h = FX.size(stage)
    return round(min(356 / w, 280 / h, 4), 2)


def _rects(px, sc, ox, oy):
    return P.rects(px, {c: c for c in set(px.values())}, sc, ox, oy)


# ── Kage's mind ────────────────────────────────────────────────────────────────────────────────
# Every hourly build writes Kage a fresh routine from its mood: what it does, where it looks, when it
# blinks, licks, kneads or walks. Each tail, each ear and the breath also run on their own clocks,
# so the whole never visibly repeats.
LOOP = 96.0
EASE = "cubic-bezier(.45,0,.55,1)"
TEMPER = {  # behaviour weights per temperament
    "playful": dict(idle=2, glance=2, hop=3, swish=2, pace=2, turn=1, slowblink=1, stretch=1, lick=1, knead=1, tilt=2,
                    groom=1.5, yawn=.5, sniff=2, pounce=3, shake=1.5),
    "content": dict(idle=3, glance=2, hop=1, swish=1, pace=1, turn=1, slowblink=3, stretch=1.5, lick=1, knead=2, tilt=1,
                    groom=3.5, yawn=2, sniff=1, pounce=1, shake=1),
    "curious": dict(idle=2, glance=4, hop=1, swish=1, pace=2, turn=2, slowblink=1, stretch=1, lick=1, knead=1, tilt=4,
                    groom=1, yawn=.5, sniff=4, pounce=2, shake=1),
    "restless": dict(idle=1, glance=3, hop=0, swish=2, pace=4, turn=2, slowblink=0, stretch=1, lick=1, knead=0, tilt=1,
                     groom=.5, yawn=0, sniff=3, pounce=1.5, shake=1.5),
}
TONGUE = {"front": {(-1, 0): "#8c8c8c", (0, 0): "#6b6b6b", (1, 0): "#8c8c8c", (-1, 1): "#7d7d7d",
                    (0, 1): "#3e3e3e", (1, 1): "#7d7d7d", (-1, 2): "#666666", (0, 2): "#7d7d7d", (1, 2): "#666666",
                    (0, 3): "#555555", (-2, 0): "#060606", (2, 0): "#060606", (-2, 1): "#060606", (2, 1): "#060606",
                    (-2, 2): "#060606", (2, 2): "#060606", (-1, 3): "#060606", (1, 3): "#060606", (0, 4): "#060606"},
          "right": {(0, 0): "#8c8c8c", (1, 0): "#7d7d7d", (0, 1): "#7d7d7d", (1, 1): "#666666", (1, 2): "#555555",
                    (2, 0): "#060606", (2, 1): "#060606", (-1, 1): "#060606", (0, 2): "#060606", (2, 2): "#060606",
                    (1, 3): "#060606"}}
TONGUE["left"] = {(-x, y): c for (x, y), c in TONGUE["right"].items()}


def temperament(s: dict, n: dict) -> str:
    if n["dormant"]:
        return "dormant"
    if s["night"]:
        return "asleep"
    if s["idle"] >= 5:
        return "restless"
    if s["today_count"] == 0:
        return "curious"
    return "playful" if n["happy"] >= 3 else "content"


class _Mind:
    """Writes one loop of behaviour as keyframe tracks for every moving part."""

    def __init__(self, rnd: random.Random, roam: float):
        self.r, self.roam = rnd, roam
        self.t, self.x, self.view = 0.0, 0.0, "front"
        self.poses = []                       # (t, view, blink)
        self.walk = [(0.0, 0.0)]              # (t, x)
        self.body = []                        # (t, dy, sy)
        self.tail = []                        # (t, amplitude, half period)
        self.head = [(0.0, (0.0, 0.0))]       # (t, (tilt in degrees, dip in sprite pixels))
        self.sniff = [(0.0, 0.0)]             # (t, nose-down degrees, side views)
        self.twist = [(0.0, 0.0)]             # (t, whole-body twist in degrees)
        self.tongue = [(0.0, 0)]              # (t, out?)
        self.lick = [(0.0, 0.0)]              # (t, dy in sprite pixels)
        self.stride = [(0.0, 0.0)]            # (t, near-leg swing in degrees)
        self.knead = {-1: [(0.0, (0.0, 0.0))], 1: [(0.0, (0.0, 0.0))]}  # front paws: (swing degrees, lift)

    # primitives
    def pose(self, view, blink=False):
        self.view = view
        self.poses.append((self.t, view, blink))

    def wag(self, amp, half):
        self.tail.append((self.t, amp, half))

    def tilt(self, deg, d=.35, dip=0.0):
        self.head += [(self.t, self.head[-1][1]), (self.t + d, (deg, dip))]

    def hold(self, d, blinks=True):
        """Stay put, blinking now and then like something awake."""
        end = self.t + d
        view = self.view
        self.pose(view)
        while blinks and view != "back":
            nxt = self.t + self.r.uniform(1.8, 5.5)
            if nxt + .4 > end:
                break
            self.t = nxt
            for _ in range(2 if self.r.random() < .2 else 1):
                self.pose(view, True)
                self.t += self.r.uniform(.11, .16)
                self.pose(view)
                self.t += .14
        self.t = max(self.t, end)

    def face(self, view):
        if view == self.view:
            return
        self.tilt(0, .2)
        if {view, self.view} == {"left", "right"}:  # turning through the front reads as a head turn
            self.pose("front")
            self.t += .14
        self.pose(view)
        self.t += .12

    def go(self, x, speed=None):
        dx = x - self.x
        if abs(dx) < 4:
            return
        self.face("right" if dx > 0 else "left")
        d = abs(dx) / (speed or self.r.uniform(26, 40))
        self.wag(5, .45)
        self.walk += [(self.t, self.x), (self.t + d, x)]
        steps = max(2, int(d / .28))
        self.stride.append((self.t, 0))
        for k in range(steps):  # legs swing and the body bobs on every step
            t0 = self.t + k * d / steps
            self.body += [(t0, 0, 1), (t0 + d / steps / 2, -2, 1.01)]
            self.stride.append((t0 + d / steps / 2, 20 if k % 2 == 0 else -20))
        self.body.append((self.t + d, 0, 1))
        self.stride.append((self.t + d, 0))
        self.t += d
        self.x = x

    def hop(self):
        t = self.t
        self.body += [(t, 0, 1), (t + .14, 1, .9), (t + .34, -11, 1.06), (t + .56, 0, .93), (t + .74, 0, 1)]
        self.tilt(-6, .3)
        self.t += .8
        self.tilt(0, .3)

    def stretch(self):
        t = self.t
        self.body += [(t, 0, 1), (t + .6, 2, .9), (t + 1.1, 2, .9), (t + 1.6, -1, 1.05), (t + 2.2, 0, 1)]
        self.tilt(-8, .6)
        self.t += 1.6
        self.tilt(0, .6)
        self.t += .7

    def tongue_out(self, d, licks=0, pant=False):
        t = self.t
        self.tongue += [(t, 1), (t + d, 0)]
        if licks:
            for k in range(licks):  # flicks up over the nose
                t0 = t + .15 + k * .42
                self.lick += [(t0, 0), (t0 + .12, -2.2), (t0 + .3, 0)]
        if pant:
            k = 0
            while t + .2 + k * .2 < t + d - .2:
                self.lick.append((t + .2 + k * .2, .8 if k % 2 == 0 else 0))
                k += 1
            self.lick.append((t + d - .1, 0))

    # behaviours
    def act(self, what):
        r = self.r
        if what == "idle":
            self.face("front")
            self.wag(r.uniform(2, 3.5), r.uniform(1.4, 2))
            self.pose("front")
            end = self.t + r.uniform(3, 6.5)
            while self.t < end - 1:  # small, unprompted head movements
                self.hold(r.uniform(.8, 2))
                if r.random() < .5:
                    self.tilt(r.uniform(-5, 5), r.uniform(.4, .8))
            self.hold(max(.2, end - self.t))
            self.tilt(0, .5)
        elif what == "glance":
            first = r.choice(["left", "right"])
            self.face(first)
            self.wag(2.5, 1.2)
            self.tilt(r.uniform(-4, 4), .3)
            self.hold(r.uniform(1, 2.6))
            if r.random() < .5:
                self.face("left" if first == "right" else "right")
                self.hold(r.uniform(.8, 2))
            self.face("front")
            self.hold(r.uniform(1, 2.5))
        elif what == "tilt":  # the head tilt of something trying to understand you
            self.face("front")
            side = r.choice([-1, 1])
            self.tilt(side * r.uniform(9, 13), .35)
            self.hold(r.uniform(1, 1.8))
            if r.random() < .6:
                self.tilt(-side * r.uniform(8, 12), .45)
                self.hold(r.uniform(.8, 1.5))
            self.tilt(0, .4)
            self.hold(r.uniform(.8, 1.6))
        elif what == "hop":
            self.face("front")
            self.wag(6, .3)
            for _ in range(r.choice([1, 1, 2])):
                self.hop()
            self.tongue_out(r.uniform(1.4, 2.4), pant=True)
            self.hold(r.uniform(1.6, 2.6))
        elif what == "swish":
            self.face("front")
            self.wag(r.uniform(6, 8), r.uniform(.3, .45))
            self.hold(r.uniform(2, 3.5))
        elif what == "pace":
            if self.roam < 8:
                return self.act("glance")
            side = -1 if self.x > 0 else 1 if self.x < 0 else r.choice([-1, 1])
            self.go(side * r.uniform(.55, 1) * self.roam)  # crosses the shrine, not a shuffle on the spot
            self.wag(3, .9)
            self.hold(r.uniform(.8, 2))
            if r.random() < .5:
                self.go(-side * r.uniform(.3, .8) * self.roam)
                self.hold(r.uniform(.6, 1.5))
            self.face("front")
            self.hold(r.uniform(1, 2))
        elif what == "turn":  # turns its back to watch the eclipse, then comes round again
            self.face("right")
            self.pose("back")
            self.wag(2, 1.6)
            self.tilt(-5, .8)
            self.hold(r.uniform(2, 4), blinks=False)
            self.tilt(0, .4)
            self.pose("left")
            self.t += .14
            self.face("front")
            self.hold(r.uniform(1, 2))
        elif what == "slowblink":  # a cat's way of saying it trusts you
            self.face("front")
            self.wag(1.5, 2.2)
            for _ in range(2):
                self.tilt(3, .4)
                self.pose("front", True)
                self.t += r.uniform(.45, .7)
                self.pose("front")
                self.tilt(0, .4)
                self.t += r.uniform(.6, 1)
            self.hold(r.uniform(1.5, 3))
        elif what == "stretch":
            self.face("front")
            self.wag(4, .7)
            self.stretch()
            self.tongue_out(.9, licks=1)
            self.hold(r.uniform(1, 2))
        elif what == "lick":
            if self.view == "back":
                self.face("front")
            self.wag(2, 1.3)
            self.tilt(r.uniform(-3, 3), .3)
            n = r.choice([2, 2, 3])
            self.tongue_out(.3 + n * .42, licks=n)
            self.hold(.3 + n * .42 + r.uniform(.8, 1.6))
            self.tilt(0, .3)
        elif what == "groom":
            self.groom()
        elif what == "yawn":
            self.yawn()
        elif what == "shake":
            self.shake()
        elif what == "sniff":
            self.sniff_walk()
        elif what == "pounce":
            self.pounce()
        elif what == "knead":  # paws pressing the floor in turn, as contented cats do
            self.face("front")
            self.wag(1.8, 1.8)
            t = self.t
            for k in range(r.randint(4, 7)):
                side = -1 if k % 2 == 0 else 1
                t0 = t + k * .42
                self.knead[side] += [(t0, (0, 0)), (t0 + .16, (0, -3)), (t0 + .38, (0, 0))]
            self.pose("front")
            self.hold(k * .42 + .6)

    def groom(self):
        """Lifts a forepaw to its mouth and licks it clean, head bowed to meet it."""
        r = self.r
        self.face("front")
        self.wag(1.5, 2)
        self.pose("front")
        side = r.choice([-1, 1])
        paw = self.knead[side]
        ang = 158 * -side  # the paw swings up to the muzzle
        t = self.t
        paw += [(t, (0, 0)), (t + .5, (ang, -4.5))]
        self.tilt(5 * side, .45, dip=1.5)
        self.t += .55
        n = r.randint(3, 5)
        self.tongue_out(.25 + n * .42, licks=n)
        for k in range(n):  # the paw rises to meet every lick
            t0 = self.t + .15 + k * .42
            paw += [(t0, (ang, -4.5)), (t0 + .12, (ang - 6 * side, -5.5)), (t0 + .3, (ang, -4.5))]
        if r.random() < .6:  # eyes half shut in the middle of it
            self.pose("front", True)
            self.t += .25 + n * .21
            self.pose("front")
            self.t += .25 + n * .21
        else:
            self.t += .5 + n * .42
        paw += [(self.t, (ang, -4.5)), (self.t + .45, (0, 0))]
        self.tilt(0, .4)
        self.t += .5
        self.hold(r.uniform(.8, 1.8))

    def yawn(self):
        """Head back, eyes shut, mouth wide; then a little shake to wake up."""
        self.face("front")
        self.wag(1.2, 2.4)
        self.tilt(-9, .6, dip=-1)
        self.t += .3
        self.pose("front", True)
        self.tongue_out(1.3)
        self.t += 1.4
        self.pose("front")
        self.tilt(0, .4)
        self.t += .3
        self.headshake()
        self.hold(self.r.uniform(1, 2))

    def headshake(self):
        t = self.t
        for k in range(5):
            self.head.append((t + k * .08, ((6 if k % 2 == 0 else -6) * (1 - k / 6), 0)))
        self.head.append((t + .45, (0, 0)))
        self.t += .5

    def shake(self):
        """A full-body shake, as if shaking off rain."""
        self.face("front")
        self.wag(6, .12)
        t = self.t
        self.twist.append((t, 0))
        for k in range(9):
            self.twist.append((t + .06 + k * .075, (8 if k % 2 == 0 else -8) * (1 - k / 10)))
        self.twist.append((t + .8, 0))
        self.t += .9
        self.wag(2, 1.6)
        self.hold(self.r.uniform(1, 2))

    def sniff_walk(self):
        """Nose to the ground, slow steps, sniffing in short bursts."""
        if self.roam < 8:
            return self.act("tilt")
        r = self.r
        side = -1 if self.x > 0 else 1 if self.x < 0 else r.choice([-1, 1])
        self.face("right" if side > 0 else "left")
        self.wag(1.5, 1.4)
        t = self.t
        self.sniff += [(t, 0), (t + .4, 16)]
        self.t += .4
        target = side * r.uniform(.5, .95) * self.roam
        start = self.t
        self.go(target, speed=r.uniform(10, 15))
        k, tt = 0, start
        while tt < self.t - .3:  # quick sniffs while it walks
            self.sniff += [(tt, 16), (tt + .09, 11), (tt + .18, 16)]
            tt += r.choice([.3, .3, .55])
        self.sniff += [(self.t, 16), (self.t + .2, 18)]
        self.hold(r.uniform(.6, 1.2), blinks=False)
        self.sniff += [(self.t, 18), (self.t + .4, 0)]
        self.t += .45
        self.hold(r.uniform(.6, 1.4))

    def pounce(self):
        """The mousing jump: crouch, wiggle, a high arc, nose first into the ground."""
        if self.roam < 8:
            return self.act("hop")
        r = self.r
        side = -1 if self.x > 0 else 1 if self.x < 0 else r.choice([-1, 1])
        self.face("right" if side > 0 else "left")
        self.wag(.8, .9)
        t = self.t
        self.sniff += [(t, 0), (t + .3, -6)]                     # ears and nose up: it heard something
        self.body += [(t, 0, 1), (t + .5, 3, .86)]               # sink into a crouch
        x0 = self.x
        self.walk += [(t, x0)] + [(t + .7 + k * .12, x0 - side * (1.5 if k % 2 == 0 else 0)) for k in range(5)]
        self.t += 1.4
        t = self.t
        dist = side * min(55.0, self.roam * 1.1)
        x1 = max(-self.roam, min(self.roam, x0 + dist))
        self.walk += [(t, x0), (t + .6, x1)]
        self.body += [(t, 3, .86), (t + .12, -8, 1.1), (t + .3, -30, 1.05), (t + .6, 0, .86), (t + .82, 0, 1)]
        self.sniff += [(t, -6), (t + .3, -10), (t + .55, 22)]   # nose dives at the landing
        self.wag(4, .25)
        self.x = x1
        self.t += .9
        self.hold(r.uniform(.8, 1.4), blinks=False)
        self.sniff += [(self.t, 22), (self.t + .4, 0)]
        self.t += .45
        self.wag(3, .9)
        self.hold(r.uniform(.6, 1.2))

    def live(self, temper):
        w = TEMPER[temper]
        acts = [a for a in w if w[a]]
        self.pose("front")
        self.wag(2.5, 1.6)
        self.hold(self.r.uniform(2, 3.5))
        last = None
        while self.t < LOOP - 14:
            what = self.r.choices(acts, [w[a] * (.3 if a == last else 1) for a in acts])[0]
            self.act(what)
            last = what
        self.go(0)  # back to the centre, facing you, so the loop closes without a jump
        self.face("front")
        self.tilt(0, .4)
        self.wag(2.5, 1.6)
        self.hold(max(1.0, LOOP - self.t - .3))
        self.t = max(self.t, LOOP)

    def sleep(self, deep):
        """Night: eyes shut, head low, slow breath, the odd half-wake peek."""
        self.pose("front", True)
        self.tilt(6, 1)
        self.wag(.8 if deep else 1.6, 2.6)
        if not deep:
            for _ in range(2):
                self.t += self.r.uniform(14, 30)
                self.tilt(0, .5)
                self.pose("front")
                self.t += self.r.uniform(.6, 1)
                self.pose("front", True)
                self.tilt(6, .9)
        self.t = LOOP


# ── keyframe writers ───────────────────────────────────────────────────────────────────────────

def _pct(t, total):
    return f"{min(100, max(0, t / total * 100)):.3f}%"


def _track(name, keys, total, fmt, ease=EASE):
    """[(t, value)] -> keyframes that ease between events and hold their value in between."""
    keys = sorted(keys, key=lambda k: k[0])
    tf = f";animation-timing-function:{ease}" if ease else ""
    out = [f"0%{{{fmt(keys[0][1])}{tf}}}"]
    prev = None
    for t, v in keys:
        if (t, v) == prev:
            continue
        out.append(f"{_pct(t, total)}{{{fmt(v)}{tf}}}")
        prev = (t, v)
    out.append(f"100%{{{fmt(keys[-1][1])}}}")
    return f"@keyframes {name}{{{''.join(out)}}}"


def _steps(name, flags, total):
    """[(t, on)] -> an opacity switch."""
    kf, prev = [], None
    for t, on in sorted(flags, key=lambda f: f[0]):
        if on != prev:
            kf.append(f"{_pct(t, total)}{{opacity:{int(on)}}}")
            prev = on
    kf.append(f"100%{{opacity:{int(flags[0][1])}}}")
    return f"@keyframes {name}{{{''.join(kf)}}}"


def _tail_keys(tail, total):
    """(t, amplitude, half period) events -> alternating eased peaks: a sine wave without a sine."""
    events = sorted(tail) or [(0.0, 2.0, 1.6)]
    out, t, k = [(0.0, 0.0)], 0.0, 0
    while t < total - .4:
        amp, half = next(((a, h) for (t0, a, h) in reversed(events) if t0 <= t), events[0][1:])
        amp = min(amp, 4.5)
        out.append((t, amp * (1 if k % 2 == 0 else -1)))
        t += half
        k += 1
    out.append((total, 0.0))
    return out


def _fox(s, n, cx, floor):
    st = s["stage"]
    sc = scale_for(st)
    w, h = FX.size(st)
    ox, oy = cx - w * sc / 2, floor - h * sc
    temper = temperament(s, n)
    local = s.get("local")
    rnd = random.Random(f"{s['today']}-{local.hour if local else 0}-{temper}")
    mind = _Mind(rnd, max(0.0, min(60.0, (400 - w * sc) / 2)))
    sleepy = temper in ("dormant", "asleep")
    if sleepy:
        mind.sleep(deep=temper == "dormant")
    else:
        mind.live(temper)
    total = LOOP
    at = lambda v, part: f"transform-box:view-box;transform-origin:{ox + FX.pivot(st, v, part)[0] * sc:.1f}px {oy + FX.pivot(st, v, part)[1] * sc:.1f}px"
    layer = lambda v, part, blink=False: _rects(FX.pixels(st, v, blink, 0, part), sc, ox, oy)
    styles = []
    poses = sorted(mind.poses, key=lambda p: p[0])

    # each tail lives on its own clock: a sway and, inside it, a slower whip
    calm = .4 if sleepy else 1
    angles = FX._wings(FX.TAILS[st], 0)
    for i in range(FX.TAILS[st]):
        period = 1.7 + .37 * ((i * 7) % 5) + .13 * i
        amp = (3 + i % 3) * calm
        # swing outward from the resting angle only, so no tail ever stands upright behind the head
        lo, hi = (0, 2 * amp) if angles[i] < 90 else (-2 * amp, 0)
        styles.append(f"@keyframes kage-t{i}{{from{{transform:rotate({lo:.1f}deg)}}to{{transform:rotate({hi:.1f}deg)}}}}"
                      f"@keyframes kage-w{i}{{from{{transform:skewX({-4 * calm:.1f}deg)}}to{{transform:skewX({4 * calm:.1f}deg)}}}}"
                      f".kage-t{i}{{animation:kage-t{i} {period / (1.6 if sleepy else 1):.2f}s {EASE} -{i * .41:.2f}s infinite alternate}}"
                      f".kage-w{i}{{animation:kage-w{i} {period * .61:.2f}s {EASE} -{i * .23:.2f}s infinite alternate}}")

    views = []
    for v in ("front", "right", "back", "left"):
        flags = [(t, pv == v) for t, pv, _ in poses]
        if not any(f for _, f in flags):
            continue
        styles.append(_steps(f"kage-v-{v}", flags, total))
        tails = "".join(f'<g class="kage-t{i}" style="{at(v, "tail0")}"><g class="kage-w{i}" style="{at(v, "tail0")}">'
                        f'{layer(v, f"tail{i}")}</g></g>' for i in range(FX.TAILS[st]))
        tails = f'<g class="kage-wag" style="{at(v, "tail0")}">{tails}</g>'
        head = [f'<g class="kage-open">{layer(v, "head")}</g>']
        if v != "back":
            head.append(f'<g class="kage-shut" opacity="0">{layer(v, "head", True)}</g>')
        for ear in (("ear-1", "ear1") if v in ("front", "back") else ("ear1",)):
            head.append(f'<g class="kage-{ear}" style="{at(v, ear)}">{layer(v, ear)}</g>')
        if v != "back":
            mx, my = FX.mouth(st, v)
            head.append(f'<g class="kage-tongue" opacity="0"><g class="kage-lick">'
                        f'{P.rects({(round(mx) + x, round(my) + y): c for (x, y), c in TONGUE[v].items()}, {c: c for c in TONGUE[v].values()}, sc, ox, oy)}'
                        f'</g></g>')
        sniff = {"right": "kage-sniff-r", "left": "kage-sniff-l"}.get(v, "kage-still")
        head = (f'<g class="kage-head" style="{at(v, "head")}"><g class="{sniff}" style="{at(v, "head")}">'
                f'<g class="kage-nod" style="{at(v, "head")}">{"".join(head)}</g></g></g>')
        if v in ("front", "back"):
            legs = "".join(f'<g class="kage-knead{side[3:]}" style="{at(v, side)}">{layer(v, side)}</g>' for side in ("leg-1", "leg1"))
            far = ""
        else:
            legs = f'<g class="kage-stride" style="{at(v, "leg1")}">{layer(v, "leg1")}</g>'
            far = f'<g class="kage-stride-far" style="{at(v, "far")}">{layer(v, "far")}</g>'
        first = int(flags[0][1])
        rest = " rest" if first else ""
        inner = (far + layer(v, "body") + legs + head + tails) if v == "back" else (tails + far + layer(v, "body") + legs + head)
        views.append(f'<g class="fox-pose{rest}" opacity="{first}" style="animation:kage-v-{v} {total}s steps(1,end) infinite">{inner}</g>')

    loop = f"{total}s linear infinite"
    blinks = [(t, b) for t, _, b in poses]
    styles += [
        _steps("kage-shut", blinks, total),
        _steps("kage-open", [(t, not b) for t, b in blinks], total),
        _steps("kage-tongue", mind.tongue, total),
        _track("kage-lick", mind.lick, total, lambda v: f"transform:translateY({v * sc:.1f}px)", "ease-in-out"),
        _track("kage-wag", _tail_keys(mind.tail, total), total, lambda v: f"transform:rotate({v:.2f}deg)"),
        _track("kage-head", mind.head, total, lambda v: f"transform:translateY({v[1] * sc:.1f}px) rotate({v[0]:.1f}deg)"),
        _track("kage-sniff-r", mind.sniff, total, lambda v: f"transform:rotate({v:.1f}deg)", "ease-in-out"),
        _track("kage-sniff-l", mind.sniff, total, lambda v: f"transform:rotate({-v:.1f}deg)", "ease-in-out"),
        _track("kage-shake", mind.twist, total, lambda v: f"transform:rotate({v:.1f}deg)", "ease-in-out"),
        _track("kage-stride", mind.stride, total, lambda v: f"transform:rotate({v:.0f}deg)", "ease-in-out"),
        _track("kage-stride-far", [(t, -a) for t, a in mind.stride], total, lambda v: f"transform:rotate({v:.0f}deg)", "ease-in-out"),
        _track("kage-knead-1", mind.knead[-1], total, lambda v: f"transform:translateY({v[1] * sc:.1f}px) rotate({v[0]:.0f}deg)", "ease-in-out"),
        _track("kage-knead1", mind.knead[1], total, lambda v: f"transform:translateY({v[1] * sc:.1f}px) rotate({v[0]:.0f}deg)", "ease-in-out"),
        _track("kage-walk-x", mind.walk, total, lambda v: f"transform:translateX({v:.1f}px)"),
        _track("kage-move", [(0.0, (0, 1))] + [(t, (dy, sy)) for t, dy, sy in sorted(mind.body)], total,
               lambda v: f"transform:translateY({v[0]}px) scale({1 + (1 - v[1]) * .5:.3f},{v[1]:.3f})"),
        # always-on life: a slow nod, and ears that twitch on their own timers
        "@keyframes kage-nod{from{transform:rotate(-1.6deg)}to{transform:rotate(1.6deg)}}",
        "@keyframes kage-twitch{0%,86%{transform:rotate(0)}89%{transform:rotate(-16deg)}92%{transform:rotate(5deg)}95%{transform:rotate(-7deg)}98%,100%{transform:rotate(0)}}",
        "@keyframes kage-twitch-r{0%,86%{transform:rotate(0)}89%{transform:rotate(16deg)}92%{transform:rotate(-5deg)}95%{transform:rotate(7deg)}98%,100%{transform:rotate(0)}}",
    ]
    breath = {"asleep": 5.6, "dormant": 7.0, "restless": 2.9, "playful": 3.2}.get(temper, 4.1)
    deep = 1.035 if sleepy else 1.02
    styles.append(f"@keyframes kage-breath{{0%,100%{{transform:scale(1,1)}}45%{{transform:scale({2 - deep:.3f},{deep})}}}}")
    pivot = f"transform-box:view-box;transform-origin:{cx}px {floor}px"
    ears = "" if temper == "dormant" else (
        f".kage-ear-1{{animation:kage-twitch {rnd.uniform(5.5, 8.5):.2f}s linear -{rnd.uniform(0, 5):.2f}s infinite}}"
        f".kage-ear1{{animation:kage-twitch-r {rnd.uniform(4.5, 7.5):.2f}s linear -{rnd.uniform(0, 5):.2f}s infinite}}")
    styles.append(
        f".kage-walk{{animation:kage-walk-x {loop}}}.kage-move{{animation:kage-move {loop};{pivot}}}"
        f".kage-breath{{animation:kage-breath {breath}s {EASE} infinite;{pivot}}}"
        f".kage-wag{{animation:kage-wag {loop}}}.kage-head{{animation:kage-head {loop}}}"
        f".kage-nod{{animation:kage-nod {breath * 1.37:.2f}s {EASE} infinite alternate}}"
        f".kage-open{{animation:kage-open {total}s steps(1,end) infinite}}.kage-shut{{animation:kage-shut {total}s steps(1,end) infinite}}"
        f".kage-tongue{{animation:kage-tongue {total}s steps(1,end) infinite}}.kage-lick{{animation:kage-lick {loop}}}"
        f".kage-stride{{animation:kage-stride {loop}}}.kage-stride-far{{animation:kage-stride-far {loop}}}"
        f".kage-knead-1{{animation:kage-knead-1 {loop}}}.kage-knead1{{animation:kage-knead1 {loop}}}"
        f".kage-sniff-r{{animation:kage-sniff-r {loop}}}.kage-sniff-l{{animation:kage-sniff-l {loop}}}"
        f".kage-shake{{animation:kage-shake {loop};transform-box:view-box;transform-origin:{cx}px {floor - h * sc * .35:.0f}px}}" + ears +
        "@media(prefers-reduced-motion:reduce){.kage-walk,.kage-move,.kage-breath,.kage-wag,.kage-head,.kage-nod,"
        ".kage-lick,.kage-stride,.kage-stride-far,.kage-knead-1,.kage-knead1,.kage-ear-1,.kage-ear1,.kage-sniff-r,.kage-sniff-l,.kage-shake,"
        + ",".join(f".kage-t{i},.kage-w{i}" for i in range(9)) + "{animation:none!important}"
        ".kage-shut,.kage-tongue{animation:none!important;opacity:0!important}.kage-open{animation:none!important;opacity:1!important}}")
    opacity = '.55' if n["dormant"] else '1'
    fox = f'<g class="kage-move"><g class="kage-shake"><g class="kage-breath" opacity="{opacity}">{"".join(views)}</g></g></g>'
    return f'<style>{"".join(styles)}</style>', fox, oy, sc, temper


def _backdrop(stage: int, floor: int) -> str:
    """A quiet shrine becomes a broken celestial seal around a dark eclipse."""
    cx, cy = 254, 316
    out = []
    rnd = random.Random(41)
    for k in range(65):
        x, y = rnd.randrange(50, 458), rnd.randrange(142, floor - 12)
        out.append(f'<rect class="shimmer" style="animation-delay:-{k % 7}s" x="{x}" y="{y}" width="{1 + (k % 13 == 0)}" height="1" fill="#929292" opacity=".4"/>')
    # Stone gate: a shrine outline, never a competing focal point.
    out += [f'<path d="M103,{floor} V210 L92,197 H416 L405,210 V{floor} M84,181 Q254,206 424,181 M94,209 H414" '
            f'fill="none" stroke="#242424" stroke-width="8" shape-rendering="geometricPrecision"/>',
            '<path d="M118,211 V261 M390,211 V261" stroke="#454545" stroke-width="1"/>']
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{112 + stage * 4}" fill="url(#sanctum-moon)" stroke="#454545" shape-rendering="geometricPrecision"/>')
    if stage >= 2:
        out.append(f'<circle cx="{cx + 8}" cy="{cy - 5}" r="{90 + stage * 6}" fill="#050505" shape-rendering="geometricPrecision"/>')
    out.append('<g class="orbit" fill="none" shape-rendering="geometricPrecision">')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="155" stroke="#4b4b4b" stroke-dasharray="2 12"/>')
    if stage >= 2:
        out.append(f'<circle cx="{cx}" cy="{cy}" r="163" stroke="#707070" stroke-width="1" stroke-dasharray="52 16 3 16"/>')
    for k in range(4 + stage):
        a = math.tau * k / (4 + stage) - math.pi / 2
        x, y = cx + 155 * math.cos(a), cy + 155 * math.sin(a)
        out.append(f'<path d="M{x-3:.1f},{y:.1f} l3,-5 3,5 -3,5 Z" stroke="#b8b8b8" stroke-width="1"/>')
    out.append('</g>')
    if stage >= 3:
        # Floating fragments / interrupted rays replace the soft early moonlight.
        for k, (x, y) in enumerate([(90,290),(414,267),(400,420)]):
            out.append(f'<g class="drift" style="animation-delay:-{k}s"><path d="M{x},{y-14} l7,20 -8,13 -5,-18 Z" fill="#151515" stroke="#818181"/></g>')
        out.append('<g class="shimmer" fill="none" stroke="#bcbcbc" stroke-width="1" shape-rendering="geometricPrecision">'
                   '<path d="M254,145 v24 M244,157 h20 M65,316 h22 M421,316 h22"/>'
                   '<path d="M145,208 l-12,-15 M363,208 l12,-15"/></g>')
    if stage == 4:
        out.append('<circle class="shimmer" cx="254" cy="316" r="132" fill="none" stroke="#ffffff" stroke-width="2" shape-rendering="geometricPrecision"/>')
    return "".join(out)


def _chamber(s: dict, n: dict, T: dict) -> str:
    x, y, w, h = 36, 74, 436, 516
    floor, cx = 516, 254
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#050505" stroke="{T["rule"]}"/>',
           f'<rect x="{x+6}" y="{y+6}" width="{w-12}" height="{h-12}" fill="none" stroke="#242424"/>',
           '<g clip-path="url(#sanctum-clip)">', _backdrop(s["stage"], floor)]
    # An engraved floor circle and a low horizon ground the creature.
    out.append(f'<path d="M42,{floor} H466" stroke="#3a3a3a"/>')
    out.append(f'<ellipse cx="{cx}" cy="{floor+1}" rx="156" ry="18" fill="#0b0b0b" stroke="#414141" shape-rendering="geometricPrecision"/>')
    out.append(f'<ellipse cx="{cx}" cy="{floor+1}" rx="132" ry="12" fill="none" stroke="#242424" shape-rendering="geometricPrecision"/>')
    style, fox, top, sc, temper = _fox(s, n, cx, floor - 4)
    n["temper"] = temper
    fw = FX.size(s["stage"])[0] * sc
    out.append(style)
    out.append(f'<g class="kage-walk"><ellipse cx="{cx}" cy="{floor+2}" rx="{fw*.32:.0f}" ry="6" fill="#000" shape-rendering="geometricPrecision"/>{fox}</g>')
    if not n["dormant"]:
        rnd = random.Random(5)
        for k in range(3 + s["stage"] * 2):
            fx = rnd.uniform(cx-fw*.52, cx+fw*.52)
            fy = rnd.uniform(max(178, top+8), floor-35)
            out.append(f'<g class="drift" style="animation-delay:-{k*.6:.1f}s">'
                       f'<circle cx="{fx:.0f}" cy="{fy:.0f}" r="8" fill="#fff" opacity=".08" shape-rendering="geometricPrecision"/>'
                       f'{P.sprite(FLAME,"#e8e8e8",1.5,fx-2,fy-4)}</g>')
    out.append('</g>')
    tails = FX.TAILS[s["stage"]]
    out.append(P.bitmap_text("SPECIMEN 01", "#8a8a8a", 1.5, x+20, y+20))
    out.append(P.bitmap_text(NAME, "#fff", 3, x+20, y+36))
    out.append(P.bitmap_text(f"TAILS {tails}/9", "#aaa", 1.5, x+w-20, y+20, "end"))
    for k in range(9):
        out.append(f'<rect x="{x+w-20-(9-k)*9+3}" y="{y+38}" width="5" height="16" fill="{"#fff" if k<tails else "#262626"}"/>')
    out.append(P.bitmap_text(STAGES[s["stage"]][0], "#fff", 2, x+20, floor+28))
    out.append(f'<text x="{x+20}" y="{floor+55}" font-size="11" fill="#a3a3a3">FORM {s["stage"]+1:02d} / {len(STAGES):02d}  |  {"CELESTIAL" if s["stage"]==4 else "ASCENDING"}</text>')
    return "".join(out)


def _bar(x, y, frac, T, cells=24):
    on = round(max(0, min(1, frac)) * cells)
    return "".join(f'<rect x="{x + k * 9}" y="{y}" width="7" height="12" fill="{T["fg"] if k < on else T["faint"]}"/>' for k in range(cells))


def _log(s: dict, n: dict, T: dict) -> str:
    x0, out = 512, []
    out.append(P.bitmap_text("OBSERVATION LOG", T["dim"], 1.5, x0, 76))
    out.append(f'<text x="{x0}" y="110" font-size="14" fill="{T["fg"]}">{escape(n["status"])}</text>')

    nxt = s["next_need"]
    nd = s["next_days"]
    out.append(f'<text x="{x0}" y="138" font-size="14" fill="{T["fg"]}">{s["stage_name"].title()} / form {s["stage"]+1} of {len(STAGES)}</text>')
    gate = lambda have, need: (f"{have:,}" if not need else f"{need:,} of {need:,}, done" if have >= need else f"{have:,} of {need:,}")
    vitals = [("CONTRIBS", s["sparks"] / nxt if nxt else 1, gate(s["sparks"], nxt)),
              ("ACTIVE DAYS", s["active_days"] / nd if nd else 1, gate(s["active_days"], nd))]
    for k, (lab, frac, val) in enumerate(vitals):
        yy = 158 + k * 28
        out.append(P.bitmap_text(lab,T["dim"],1.5,x0,yy+1))
        out.append(_bar(x0+106,yy,frac,T,20))
        out.append(f'<text x="{x0+298}" y="{yy+11}" font-size="12" fill="{T["fg"]}">{val}</text>')
    out.append(f'<text x="{x0}" y="232" font-size="12" fill="{T["dim"]}">Fed {n["hunger"]}/4  ·  Mood {n["happy"]}/4  ·  {n.get("temper", "")} this hour</text>')

    # ledger: every form, with the day it was earned or what it still needs
    ly = 278
    out.append(P.bitmap_text("LEDGER", T["dim"], 1.5, x0, ly - 16))
    out.append(f'<rect x="{x0}" y="{ly - 4}" width="452" height="1" fill="{T["rule"]}"/>')
    roman = ["I", "III", "V", "VII", "IX"]
    for k, (name, need) in enumerate(STAGES):
        yy = ly + 20 + k * 28
        got = s["form_dates"][k]
        ink = T["fg"] if got else T["dim"]
        weight = 700 if k == s["stage"] else 400
        out.append(f'<text x="{x0}" y="{yy}" font-size="12.5" fill="{ink}" font-weight="{weight}" xml:space="preserve">{roman[k]:<5}{name.title() if got else "???"}</text>')
        if got:
            right = got.strftime("%d %b %Y").upper()
        elif k == s["stage"] + 1:
            left = [f"{need - s['sparks']:,} contributions" if s["sparks"] < need else "",
                    f"{EVOLUTION_DAYS[k] - s['active_days']} active days" if s["active_days"] < EVOLUTION_DAYS[k] else ""]
            right = " and ".join(x for x in left if x) + " to go"
        else:
            right = f"needs {need:,} contributions, {EVOLUTION_DAYS[k]} active days"
        out.append(f'<text x="{x0 + 452}" y="{yy}" font-size="12" fill="{ink}" text-anchor="end">{right}</text>')
        out.append(f'<rect x="{x0}" y="{yy + 8}" width="452" height="1" fill="{T["faint"]}"/>')
    days = s["data"]["days"]
    today = s["today"]

    out.append(P.bitmap_text("NOTES", T["dim"], 1.5, x0, 460))
    for k in range(5):
        d = today - dt.timedelta(days=k)
        v = days.get(d.isoformat(), 0)
        if v:
            note = f"{v} contribution{'s' if v != 1 else ''}" + (" so far" if k == 0 else "") + ("." if v < 10 else ". the foxfire burns brighter.")
        else:
            note = "none yet today." if k == 0 else "no contributions."
        out.append(f'<text x="{x0}" y="{486 + k*21}" font-size="12.5" fill="{T["dim"]}" xml:space="preserve">'
                   f'day {s["age_days"] - k:<5}<tspan fill="{T["fg"] if v else T["dim"]}">{escape(note)}</tspan></text>')
    return "".join(out)


def _defs() -> str:
    return (MOTION + '<radialGradient id="sanctum-moon"><stop stop-color="#333"/>'
            '<stop offset=".8" stop-color="#171717"/><stop offset="1" stop-color="#0e0e0e"/></radialGradient>'
            '<clipPath id="sanctum-clip"><rect x="43" y="138" width="422" height="400"/></clipPath>')


def render(s: dict, theme: str) -> str:
    T = THEMES[theme]
    n = needs(s)
    return sheet(1000, 612, theme, 5, "sanctum", s["sync"], _chamber(s,n,T)+_log(s,n,T),_defs())
