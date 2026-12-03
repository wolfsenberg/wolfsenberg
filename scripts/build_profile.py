#!/usr/bin/env python3
"""
build_profile.py — renders the animated / auto-updating parts of the wolfsenberg profile README.

Outputs (in ./assets):
  card-dark.svg / card-light.svg       neofetch-style terminal card with live GitHub stats + player level
  phoenix.svg                          git-koi-style pet: a bird that evolves into a phoenix from your activity
  trophies-dark.svg / trophies-light.svg   achievement shelf (bronze / silver / gold tiers)

Usage:
  GH_TOKEN=... python scripts/build_profile.py            # fetch live data from the GitHub GraphQL API
  python scripts/build_profile.py --data stats.json        # render from a saved snapshot (offline)
  python scripts/build_profile.py --dump stats.json        # also save the fetched snapshot

Standard library only. Edit PROFILE below to change the static text on the card.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "wolfsenberg")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FONT = "'JetBrains Mono','Cascadia Code','Fira Code',Consolas,'DejaVu Sans Mono',Menlo,monospace"

# ── static profile text (edit freely) ───────────────────────────────────────────────────────────
PROFILE = {
    "handle": "geinel@wolfsenberg",
    "lines": [
        ("OS", "IT Student · Generalist"),
        ("Host", "AWS SBG PUP · Technical Project Manager"),
        ("Kernel", "Full-Stack Web & IoT Developer"),
        ("Uptime", "{uptime}"),
        ("Shell", "\"a generalist is the reason I lead\""),
        None,
        ("Guild.Creative", "Creatives @ AWSUG e:Novators PH"),
        ("Guild.Cloud", "Compliance Analyst, Cloud @ GDGPUP"),
        None,
        ("Lang.Code", "TypeScript, JavaScript, PHP, Rust, Java"),
        ("Stack.Web", "React, Next.js, Laravel, Node, Vue"),
        ("Stack.IoT", "Arduino C++, MQTT / Mosquitto"),
        ("Stack.Cloud", "AWS, GCP, Vercel, Docker, Supabase"),
    ],
    "contact": [
        ("LinkedIn", "in/geineldungao"),
        ("Portfolio", "wolfsenberg-portfolio.vercel.app"),
    ],
}

# ── GitHub data ─────────────────────────────────────────────────────────────────────────────────

def gql(token: str, query: str, variables: dict | None = None) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme-builder"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(json.dumps(out["errors"], indent=2))
    return out["data"]


Q_USER = """query($login:String!){user(login:$login){
  createdAt followers{totalCount}
  repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
}}"""

Q_REPOS = """query($login:String!,$cursor:String){user(login:$login){
  repositories(ownerAffiliations:OWNER,isFork:false,first:100,after:$cursor){
    totalCount pageInfo{hasNextPage endCursor}
    nodes{stargazerCount forkCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}
  }}}"""

Q_YEAR = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
  contributionsCollection(from:$from,to:$to){
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    totalPullRequestReviewContributions restrictedContributionsCount
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
  }}}"""


def fetch(token: str, login: str) -> dict:
    u = gql(token, Q_USER, {"login": login})["user"]
    repos, cursor = [], None
    while True:
        page = gql(token, Q_REPOS, {"login": login, "cursor": cursor})["user"]["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    now = dt.datetime.now(dt.timezone.utc)
    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    totals = dict(commits=0, prs=0, issues=0, reviews=0, private=0)
    days: dict[str, int] = {}
    start = created
    while start < now:  # contributionsCollection spans at most one year
        end = min(start + dt.timedelta(days=365), now)
        c = gql(token, Q_YEAR, {"login": login, "from": start.isoformat(), "to": end.isoformat()})["user"]["contributionsCollection"]
        totals["commits"] += c["totalCommitContributions"]
        totals["prs"] += c["totalPullRequestContributions"]
        totals["issues"] += c["totalIssueContributions"]
        totals["reviews"] += c["totalPullRequestReviewContributions"]
        totals["private"] += c["restrictedContributionsCount"]
        for w in c["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = max(days.get(d["date"], 0), d["contributionCount"])
        start = end

    langs: dict[str, dict] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            L = langs.setdefault(n, {"size": 0, "color": e["node"]["color"] or "#8b949e"})
            L["size"] += e["size"]

    return {
        "login": login,
        "fetched_at": now.isoformat(),
        "created_at": u["createdAt"],
        "followers": u["followers"]["totalCount"],
        "contributed_to": u["repositoriesContributedTo"]["totalCount"],
        "repos": len(repos),
        "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos),
        "languages": langs,
        "totals": totals,
        "days": dict(sorted(days.items())),
    }

# ── derived stats / game logic ──────────────────────────────────────────────────────────────────

STAGES = [  # (name, sparks needed in the last 365 days)
    ("EGG", 0), ("HATCHLING", 50), ("FLEDGLING", 200), ("FIREBIRD", 450), ("PHOENIX", 900),
]
RANKS = [(1, "Novice"), (5, "Apprentice"), (10, "Adept"), (15, "Artificer"), (20, "Technomancer"),
         (30, "Archmage"), (40, "Mythic"), (50, "Ascendant")]


def relative(start: dt.date, end: dt.date) -> str:
    y, m, d = end.year - start.year, end.month - start.month, end.day - start.day
    if d < 0:
        m -= 1
        prev_month = (end.replace(day=1) - dt.timedelta(days=1))
        d += prev_month.day
    if m < 0:
        y -= 1
        m += 12
    p = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{p(y, 'year')}, {p(m, 'month')}, {p(d, 'day')}"


def derive(data: dict) -> dict:
    days = data["days"]
    dates = sorted(days)
    today = dt.date.fromisoformat(dates[-1])
    vals = [days[d] for d in dates]
    year_vals = vals[-365:]
    sparks = sum(year_vals)

    # current streak: today counts if active; otherwise start from yesterday so mornings don't reset it
    i = len(vals) - 1
    if vals[i] == 0:
        i -= 1
    cur = 0
    while i >= 0 and vals[i] > 0:
        cur += 1
        i -= 1
    best = run = 0
    for v in vals:
        run = run + 1 if v > 0 else 0
        best = max(best, run)
    last_active = next((dates[k] for k in range(len(dates) - 1, -1, -1) if vals[k] > 0), None)
    idle = (today - dt.date.fromisoformat(last_active)).days if last_active else 999

    stage = max(k for k, (_, need) in enumerate(STAGES) if sparks >= need)
    nxt = STAGES[stage + 1][1] if stage + 1 < len(STAGES) else None

    if idle >= 7:
        mood = "ASHES"
    elif vals[-1] > 0:
        mood = "SOARING" if stage >= 2 else "GLOWING"
    elif idle <= 1:
        mood = "PERCHED" if stage >= 2 else "WARM"
    else:
        mood = "DROWSY"

    t = data["totals"]
    created = dt.date.fromisoformat(data["created_at"][:10])
    years = (today - created).days / 365.25
    xp = (t["commits"] * 10 + t["prs"] * 40 + t["issues"] * 20 + t["reviews"] * 30
          + data["stars"] * 25 + data["followers"] * 15 + data["repos"] * 50 + best * 20)
    level = int((math.sqrt(1 + 4 * xp / 50) - 1) / 2)  # level L needs 50·L·(L+1) xp
    floor_xp, ceil_xp = 50 * level * (level + 1), 50 * (level + 1) * (level + 2)
    rank = [r for lv, r in RANKS if level >= lv][-1] if level >= 1 else "Novice"

    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1]["size"])
    lang_total = sum(v["size"] for _, v in langs) or 1
    top_langs = [(n, v["color"], v["size"] / lang_total) for n, v in langs[:6]]

    weekend = sum(days[d] for d in dates[-365:] if dt.date.fromisoformat(d).weekday() >= 5)
    best_day = max(year_vals) if year_vals else 0

    return dict(
        data=data, today=today, today_count=vals[-1], yesterday_count=vals[-2] if len(vals) > 1 else 0,
        sparks=sparks, streak=cur, best_streak=best, idle=idle, stage=stage, next_need=nxt, mood=mood,
        xp=xp, level=level, floor_xp=floor_xp, ceil_xp=ceil_xp, rank=rank, years=years,
        uptime=relative(created, today), top_langs=top_langs, n_langs=len(langs),
        weekend=weekend, best_day=best_day, recent=vals[-30:],
    )

# ── shared svg helpers ──────────────────────────────────────────────────────────────────────────

def window(width: int, height: int, title: str, body: str, theme: dict, extra_defs: str = "") -> str:
    """Terminal-window chrome shared by every asset so the README reads as one system."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT}">
<defs>
  <clipPath id="win"><rect width="{width}" height="{height}" rx="14"/></clipPath>
  <linearGradient id="fire" x1="0" y1="1" x2="0.35" y2="0">
    <stop offset="0" stop-color="{theme['fire'][0]}"/><stop offset=".45" stop-color="{theme['fire'][1]}"/><stop offset="1" stop-color="{theme['fire'][2]}"/>
  </linearGradient>
  {extra_defs}
</defs>
<g clip-path="url(#win)">
  <rect width="{width}" height="{height}" fill="{theme['bg']}"/>
  {body}
  <rect width="{width}" height="34" fill="{theme['bar']}"/>
  <circle cx="20" cy="17" r="6" fill="#ff5f57"/><circle cx="40" cy="17" r="6" fill="#febc2e"/><circle cx="60" cy="17" r="6" fill="#28c840"/>
  <text x="{width/2}" y="22" text-anchor="middle" font-size="13" fill="{theme['muted']}">{escape(title)}</text>
  <line x1="0" y1="34" x2="{width}" y2="34" stroke="{theme['border']}"/>
</g>
<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="14" fill="none" stroke="{theme['border']}"/>
</svg>
"""


THEMES = {
    "dark": dict(bg="#0d1117", bar="#161b22", border="#30363d", text="#c9d1d9", muted="#8b949e",
                 key="#ff9e64", value="#a5d6ff", dots="#3d444d", good="#3fb950", bad="#f85149",
                 fire=["#ff3d2e", "#ff8a1f", "#ffd23f"], moon="#e6edf3", head="#ffd23f",
                 card="#161b22", locked="#21262d"),
    "light": dict(bg="#ffffff", bar="#f6f8fa", border="#d0d7de", text="#24292f", muted="#57606a",
                  key="#bc4c00", value="#0a3069", dots="#afb8c1", good="#1a7f37", bad="#cf222e",
                  fire=["#c81e1e", "#e8590c", "#f59f00"], moon="#57606a", head="#bc4c00",
                  card="#f6f8fa", locked="#eaeef2"),
}

# ── ascii wolf (procedural: howling wolf over a full moon) ──────────────────────────────────────

WOLF = [(28, 64), (80, 84), (140, 116), (170, 120), (190, 112), (214, 24), (244, 104), (262, 52), (280, 130),
        (296, 160), (310, 200), (318, 260), (328, 330), (360, 420), (400, 500), (416, 600), (40, 600), (60, 520),
        (110, 470), (128, 440), (112, 420), (134, 400), (118, 378), (138, 358), (140, 320), (132, 280), (120, 240),
        (92, 190), (60, 140), (34, 104), (112, 140), (30, 82)]
EAR = [(200, 110), (214, 50), (236, 106)]


def _inside(poly, x, y):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)), t


def _edge(poly, x, y):
    return min(_seg_dist(x, y, *poly[i - 1], *poly[i])[0] for i in range(len(poly)))


def ascii_wolf(cols=44, rows=30):
    """Howling wolf bust over a full moon. Returns rows of (char, cls); cls in wolf/eye/moon/star."""
    cw, ch = 420 / cols, 600 / rows
    rnd = random.Random(7)
    mx, my, mr = 270, 210, 150
    out = []
    for r in range(rows):
        line = []
        for c in range(cols):
            x, y = (c + .5) * cw, (r + .5) * ch
            if _inside(WOLF, x, y):
                if math.hypot((x - 178) / 1.8, y - 146) < 8:
                    line.append(("<", "eye"))
                elif _inside(EAR, x, y):
                    line.append(("*", "wolf"))
                else:
                    e = _edge(WOLF, x, y)
                    line.append(("%" if e < 9 else "#" if e < 22 else "@", "wolf"))
            elif math.hypot(x - mx, y - my) < mr:
                d = math.hypot(x - mx, y - my) / mr
                crater = math.hypot(x - 330, y - 150) < 24 or math.hypot(x - 360, y - 260) < 18
                line.append(("." if d > .92 else "o" if crater else ":", "moon"))
            else:
                line.append(("*" if rnd.random() < .02 else "." if rnd.random() < .03 else " ", "star"))
        out.append(line)
    return out

# ── neofetch card ───────────────────────────────────────────────────────────────────────────────

W = 58  # characters per right-hand line


def kv(key, value):
    n = W - len(key) - len(value) - 2
    dots = " " + "." * (n - 2) + " " if n > 2 else " " * max(n, 1)
    return [(key, "key"), (":", None), (dots, "dots"), (value, "value")]


def section(name):
    return [("- " + name + " ", None), ("─" * (W - len(name) - 3), "dots")]


def bar(frac, n):
    k = round(max(0, min(1, frac)) * n)
    return "█" * k, "░" * (n - k)


def render_card(s: dict, theme_name: str) -> str:
    T = THEMES[theme_name]
    d = s["data"]
    t = d["totals"]
    lines = [[(PROFILE["handle"], "head"), (" " + "─" * (W - len(PROFILE["handle"]) - 1), "dots")]]
    for item in PROFILE["lines"]:
        lines.append([] if item is None else kv(item[0], item[1].format(uptime=s["uptime"])))

    lines += [[], section("Player")]
    lines.append(kv("Class", f"Lv.{s['level']} {s['rank']} · Generalist"))
    span = s["ceil_xp"] - s["floor_xp"]
    full, empty = bar((s["xp"] - s["floor_xp"]) / span, 26)
    xp_txt = f" {s['xp'] - s['floor_xp']:,}/{span:,} XP"
    lines.append([("XP", "key"), (":", None), (" " * (W - 3 - 26 - len(xp_txt)), None),
                  (full, "xpfull"), (empty, "dots"), (xp_txt, "value")])
    lines.append(kv("Phoenix", f"{STAGES[s['stage']][0].title()} · {s['mood'].lower()} · {s['sparks']:,} sparks"))

    lines += [[], section("GitHub Stats")]
    pair = lambda k1, v1, k2, v2: _kv_w(k1, v1, 27) + [("  │  ", "dots")] + _kv_w(k2, v2, W - 32)
    lines.append(pair("Repos", f"{d['repos']}", "Contributed", f"{d['contributed_to']}"))
    lines.append(pair("Commits", f"{t['commits'] + t['private']:,}", "Stars", f"{d['stars']:,}"))
    lines.append(pair("Pull Reqs", f"{t['prs']:,}", "Issues", f"{t['issues']:,}"))
    lines.append(pair("Followers", f"{d['followers']:,}", "Streak", f"{s['streak']}d (best {s['best_streak']})"))

    # language bar
    blocks, legend, used = [], [], 0
    for i, (name, color, frac) in enumerate(s["top_langs"]):
        n = W if i == len(s["top_langs"]) - 1 else round(frac * W)
        n = min(n, W - used)
        if i == len(s["top_langs"]) - 1:
            n = W - used
        blocks.append(("█" * n, "c:" + color))
        used += n
    lines.append(blocks)
    for name, color, frac in s["top_langs"][:4]:
        legend += [("● ", "c:" + color), (f"{name} {frac*100:.1f}%  ", "muted")]
    lines.append(legend)

    lines += [[], section("Contact")]
    for k, v in PROFILE["contact"]:
        lines.append(kv(k, v))

    # neofetch colour row
    lines.append([])
    lines.append([("███", "c:" + c) for c in ["#ff3d2e", "#ff8a1f", "#ffd23f", "#3fb950", "#58a6ff", "#bc8cff", "#ff7eb6", T["text"]]])

    lh, top = 20, 64
    height = top + len(lines) * lh + 18
    rx = 440
    cls_fill = dict(key=T["key"], value=T["value"], dots=T["dots"], head=T["head"], muted=T["muted"], xpfull="url(#xp)")

    def tspan(text, cls):
        t_ = escape(text)
        if cls is None:
            return f"<tspan>{t_}</tspan>"
        if cls.startswith("c:"):
            return f'<tspan fill="{cls[2:]}">{t_}</tspan>'
        if cls == "head":
            return f'<tspan fill="{T["head"]}" font-weight="700">{t_}</tspan>'
        return f'<tspan fill="{cls_fill[cls]}">{t_}</tspan>'

    right = "\n".join(
        f'<text x="{rx}" y="{top + i*lh}" xml:space="preserve">{"".join(tspan(a, b) for a, b in ln)}</text>'
        for i, ln in enumerate(lines) if ln)

    art = ascii_wolf()
    art_top = top + max(0, (len(lines) * lh - len(art) * lh) // 2)
    afill = dict(wolf="url(#fire)", eye=T["value"], moon=T["moon"], star=T["muted"])
    left = []
    for i, row in enumerate(art):
        runs, cur, buf = [], None, ""
        for ch_, cls in row:
            if cls != cur and buf:
                runs.append((buf, cur)); buf = ""
            cur = cls; buf += ch_
        runs.append((buf, cur))
        dim = lambda c: ' opacity=".55"' if c in ("moon", "star") else ""
        spans = "".join(f'<tspan fill="{afill[c]}"{dim(c)}>{escape(b)}</tspan>' for b, c in runs)
        left.append(f'<text x="24" y="{art_top + i*lh}" xml:space="preserve">{spans}</text>')

    defs = f"""<linearGradient id="xp" x1="0" x2="1"><stop offset="0" stop-color="{T['fire'][0]}"/><stop offset="1" stop-color="{T['fire'][2]}"/></linearGradient>"""
    body = f"""<g font-size="15" fill="{T['text']}">
<g>{''.join(left)}</g>
{right}
</g>
<text x="{rx}" y="{height-12}" font-size="10" fill="{T['muted']}" opacity=".7">updated {s['today'].isoformat()} · auto-built by github actions</text>"""
    return window(1000, height, "wolfsenberg — neofetch — zsh", body, T, defs)


def _kv_w(key, value, width):
    n = width - len(key) - len(value) - 2
    dots = " " + "." * (n - 2) + " " if n > 2 else " " * max(n, 1)
    return [(key, "key"), (":", None), (dots, "dots"), (value, "value")]

# ── phoenix pet ────────────────────────────────────────────────────────────────────────────────

BIRD_PAL = {
    2: dict(main="#e8743b", light="#f9a65a", belly="#ffd59a", wing="#b84a22", wingL="#e8743b", tip="#f9a65a",
            beak="#ffcf3f", tail=["#e8743b", "#f9a65a"], crest=["#f9a65a"], out="#3b1406"),
    3: dict(main="#e8361f", light="#ff7b29", belly="#ffc15e", wing="#a91d1d", wingL="#ff5a1f", tip="#ffd23f",
            beak="#ffd23f", tail=["#ff5a1f", "#ff9a1f", "#ffd23f"], crest=["#ff9a1f", "#ffd23f"], out="#3a0707"),
    4: dict(main="#ff3d2e", light="#ff9d2e", belly="#ffe27a", wing="#c2183a", wingL="#ff6b2e", tip="#fff1a8",
            beak="#ffe27a", tail=["#ff3d2e", "#ff7a1a", "#ffc21a", "#fff1a8"], crest=["#ffc21a", "#fff1a8"], out="#33041a"),
}


def _poly_dist(pts, x, y):
    best, bu, acc = 1e9, 0, 0
    lens = [math.hypot(pts[i][0] - pts[i-1][0], pts[i][1] - pts[i-1][1]) for i in range(1, len(pts))]
    total = sum(lens) or 1
    for i in range(1, len(pts)):
        dd, t = _seg_dist(x, y, *pts[i-1], *pts[i])
        if dd < best:
            best, bu = dd, (acc + t * lens[i-1]) / total
        acc += lens[i-1]
    return best, bu


def _bezier(p0, p1, p2, n=14):
    return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0], (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1])
            for t in (i/(n-1) for i in range(n))]


def bird_pixels(stage: int, wing: str):
    """Rasterises the bird on a pixel grid. stage 2..4 (fledgling/firebird/phoenix), wing in up/down/fold."""
    P = BIRD_PAL[stage]
    s = {2: 1.0, 3: 1.25, 4: 1.5}[stage]
    tail_len = {2: 6, 3: 11, 4: 15}[stage]
    nf = {2: 3, 3: 4, 4: 5}[stage]
    feathers = []
    for i in range(nf):
        f = i / (nf - 1)
        a = math.radians(-28 + 56 * f)
        L = tail_len * (0.8 + 0.2 * math.sin(math.pi * f)) * (1.15 if stage == 4 and i in (1, 3) else 1)
        b = (-3.6, 0.6)
        tip = (b[0] - L * math.cos(a), b[1] + L * math.sin(a))
        curl = (0, -L * (0.25 if stage == 4 else 0.12) * (1 if f < .5 else -0.6))
        mid = (b[0] - L * .55 * math.cos(a) + curl[0], b[1] + L * .55 * math.sin(a) + curl[1])
        feathers.append(_bezier(b, mid, tip))
    crests = []
    if stage >= 3:
        crests = [_bezier((3.0, -5.2), (1.8, -7.2), (0.2, -8.4)), _bezier((3.6, -5.4), (3.0, -7.6), (2.0, -9.2))]
        if stage == 4:
            crests.append(_bezier((4.0, -5.4), (4.4, -7.6), (3.6, -9.8)))
    wings = {
        "up": [(-2.2, -0.4), (2.2, -1.0), (1.4, -5.2), (-0.8, -9.6), (-4.8, -10.4), (-3.8, -4.6)],
        "down": [(-2.2, -0.8), (2.2, -0.8), (1.0, 2.6), (-1.6, 7.0), (-4.8, 6.4), (-3.8, 1.8)],
        "fold": [(-3.6, -1.6), (2.4, -1.2), (1.2, 1.6), (-3.0, 2.4), (-6.6, 2.2)],
    }[wing]
    px: dict[tuple, str] = {}
    x0, x1 = int(-(tail_len + 5) * s) - 2, int(10 * s) + 2
    y0, y1 = int(-12 * s) - 2, int(9 * s) + 2
    for gy in range(y0, y1):
        for gx in range(x0, x1):
            x, y = (gx + .5) / s, (gy + .5) / s
            c = None
            for fp in feathers:
                dd, u = _poly_dist(fp, x, y)
                if dd < 1.25 - 0.75 * u:
                    c = P["tail"][min(int(u * len(P["tail"])), len(P["tail"]) - 1)]
            if wing == "fold":
                for lx in (0.4, 1.8):
                    if abs(x - lx) < .4 and 3.0 < y < 5.6:
                        c = "#5a2a10"
            if (x / 4.6) ** 2 + (y / 3.6) ** 2 <= 1:
                c = P["belly"] if (y > 0.9 and x > -1.8) else P["light"] if y < -2.2 else P["main"]
            if (x - 3.6) ** 2 + (y + 3.2) ** 2 <= 2.75 ** 2:
                c = P["light"] if y < -4.6 else P["main"]
            for cp in crests:
                dd, u = _poly_dist(cp, x, y)
                if dd < .75 - .35 * u:
                    c = P["crest"][min(int(u * len(P["crest"])), len(P["crest"]) - 1)]
            if _inside([(5.9, -4.0), (8.4, -3.0), (5.9, -2.2)], x, y):
                c = P["beak"]
            if _inside(wings, x, y):
                e = _edge(wings, x, y)
                tipzone = (y < -7.2) if wing == "up" else (y > 4.6) if wing == "down" else (x < -4.6)
                c = P["tip"] if tipzone else P["wingL"] if e < .9 else P["wing"]
            if c:
                px[(gx, gy)] = c
    ex, ey = math.floor(4.4 * s), math.floor(-3.9 * s)
    px[(ex, ey)] = "#16060a"
    if stage >= 3:
        px[(ex + 1, ey)] = "#16060a"
        px[(ex + 1, ey - 1)] = "#ffffff"
    return outline(px, P["out"])


def outline(px: dict, color: str) -> dict:
    out = dict(px)
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in px:
                out[(x + dx, y + dy)] = color
    return out


def egg_pixels(hatching: bool):
    px = {}
    rnd = random.Random(3)
    for gy in range(-9, 9):
        for gx in range(-7, 8):
            x, y = gx + .5, gy + .5
            if (x / 5.2) ** 2 + ((y - .6) / 7.0) ** 2 > 1:
                continue
            if hatching and y < 1.2 + 1.3 * abs(((x + 8) % 2.6) - 1.3):
                continue
            shade = "#fff6e5" if (x < -1.5 and y < -2) else "#e2b98a" if (x + y > 5) else "#fbe3c0"
            px[(gx, gy)] = shade
    for sx, sy in [(-2, -3), (2, 0), (-1, 3), (3, 4), (1, -5), (-3, 2)]:
        if (sx, sy) in px and rnd.random() < .9:
            px[(sx, sy)] = "#ff7b29"
    if hatching:  # chick poking out
        chick = {}
        for gy in range(-10, 3):
            for gx in range(-5, 7):
                x, y = gx + .5, gy + .5
                if (x / 3.8) ** 2 + ((y + 3.0) / 3.6) ** 2 <= 1:
                    chick[(gx, gy)] = "#ffe066" if y < -4.5 else "#ffc93c"
        for p in [(4, -4), (5, -4), (4, -3)]:
            chick[p] = "#ff8a1f"
        chick[(2, -5)] = "#1b0b05"
        chick[(0, -7)] = chick[(-1, -8)] = chick[(0, -9)] = "#ffe066"
        chick.update(px)
        px = chick
    return outline(px, "#3b1406")


def ash_pixels():
    px = {}
    rnd = random.Random(11)
    for gy in range(-4, 2):
        for gx in range(-11, 12):
            x, y = gx + .5, gy + .5
            if (x / 11) ** 2 + ((y - 1.5) / 5) ** 2 <= 1 and y <= 1.5:
                px[(gx, gy)] = rnd.choice(["#3d3d45", "#4a4a52", "#5b5b66", "#2c2c33", "#6e6e7a"])
    return px


def rects(px: dict, size: int, ox: float, oy: float) -> str:
    """Merges horizontal runs of equal colour into rects."""
    rows: dict[int, list] = {}
    for (x, y), c in px.items():
        rows.setdefault(y, []).append((x, c))
    out = []
    for y, cells in rows.items():
        cells.sort()
        start, prev, col = cells[0][0], cells[0][0], cells[0][1]
        for x, c in cells[1:] + [(None, None)]:
            if x is not None and x == prev + 1 and c == col:
                prev = x
                continue
            out.append(f'<rect x="{ox + start*size:g}" y="{oy + y*size:g}" width="{(prev-start+1)*size}" height="{size}" fill="{col}"/>')
            if x is not None:
                start, prev, col = x, x, c
    return "".join(out)


def ridge(seed, width, base, amp, step):
    rnd = random.Random(seed)
    h = [base - rnd.random() * amp for _ in range(width // step)]
    h[-1] = h[0]  # seamless tile
    pts = [f"0,340"]
    for i, v in enumerate(h):
        pts += [f"{i*step},{v:.0f}", f"{(i+1)*step},{v:.0f}"]
    pts.append(f"{width},340")
    return " ".join(pts)


def render_phoenix(s: dict) -> str:
    Wd, Hd = 1000, 380
    stage, mood = s["stage"], s["mood"]
    rnd = random.Random(42)
    T = THEMES["dark"]
    soaring = mood == "SOARING" and stage >= 2
    bx, by = 300, 205  # bird anchor

    parts = []
    # sky
    parts.append(f'<rect y="34" width="{Wd}" height="{Hd}" fill="url(#sky)"/>')
    for i in range(70):
        x, y = rnd.uniform(0, Wd), rnd.uniform(40, 230)
        r = rnd.choice([1, 1, 1.5, 2])
        dur = rnd.uniform(2, 6)
        parts.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{r}" height="{r}" fill="#fff"><animate attributeName="opacity" values=".2;1;.2" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></rect>')
    # moon (pixel)
    moon = {(x, y): ("#fff4d6" if x + y < 3 else "#f2dfb4") for x in range(-6, 7) for y in range(-6, 7) if x*x + y*y <= 36}
    for c in [(-2, -1), (2, 2), (-1, 3)]:
        moon[c] = "#d9c08d"
    parts.append(f'<g opacity=".9">{rects(moon, 5, 90, 96)}</g>')

    def layer(seed, base, amp, step, color, dur):
        pts = ridge(seed, Wd, base, amp, step)
        tile = f'<polygon points="{pts}" fill="{color}"/>'
        anim = (f'<animateTransform attributeName="transform" type="translate" from="0 0" to="-{Wd} 0" dur="{dur}s" repeatCount="indefinite"/>'
                if soaring else "")
        return f'<g>{tile}<g transform="translate({Wd} 0)">{tile}</g>{anim}</g>'

    parts.append(layer(1, 260, 70, 20, "#3a1652", 60))
    parts.append(layer(2, 300, 45, 15, "#251038", 30))
    parts.append(layer(3, 335, 20, 10, "#150a24", 14))

    # clouds drifting
    for i in range(4):
        cx, cy, w = rnd.uniform(0, Wd), rnd.uniform(70, 170), rnd.choice([60, 90, 120])
        dur = (25 if soaring else 120) + rnd.uniform(0, 20)
        parts.append(f'<g opacity=".18"><rect x="{cx:.0f}" y="{cy:.0f}" width="{w}" height="8" fill="#ffb27a"/><rect x="{cx+15:.0f}" y="{cy-8:.0f}" width="{w-35}" height="8" fill="#ffb27a"/>'
                     f'<animateTransform attributeName="transform" type="translate" values="0 0;-{Wd+150} 0" dur="{dur:.0f}s" begin="-{rnd.uniform(0, dur):.0f}s" repeatCount="indefinite"/></g>')

    # perch / nest
    if not soaring:
        crag = "".join(f'<rect x="{bx - 70 + i*10}" y="{280 - (i%3)*4}" width="10" height="{110}" fill="{["#241033", "#2d1540", "#1d0c2e"][i%3]}"/>' for i in range(14))
        nest = "".join(f'<rect x="{bx - 58 + i*8}" y="{262 + (abs(i-7)//3)*3}" width="8" height="{14 - (abs(i-7)//3)*3}" fill="{["#7a4a22", "#5e3415", "#8d5a2b"][i%3]}"/>' for i in range(15))
        parts.append(crag + nest)

    # glow
    parts.append(f'<circle cx="{bx}" cy="{by}" r="{90 + stage*15}" fill="url(#glow)"><animate attributeName="r" values="{80+stage*15};{100+stage*15};{80+stage*15}" dur="3s" repeatCount="indefinite"/></circle>')

    # embers
    n_emb = 8 if mood == "ASHES" else 10 + min(s["streak"], 20) * 2
    fire = ["#ff3d2e", "#ff7a1a", "#ffc21a", "#fff1a8"]
    for i in range(n_emb):
        sz = rnd.choice([3, 4, 4, 5])
        dur = rnd.uniform(2.5, 6)
        if soaring:
            sx, sy = bx - 40 - rnd.uniform(0, 80), by + rnd.uniform(-20, 30)
            path = f"M{sx:.0f},{sy:.0f} l{-rnd.uniform(200, 420):.0f},{rnd.uniform(-90, 40):.0f}"
        else:
            sx, sy = bx + rnd.uniform(-50, 50), 265
            path = f"M{sx:.0f},{sy:.0f} q{rnd.uniform(-40, 40):.0f},-80 {rnd.uniform(-60, 60):.0f},-{rnd.uniform(120, 220):.0f}"
        parts.append(f'<rect width="{sz}" height="{sz}" fill="{rnd.choice(fire)}" opacity="0"><animateMotion path="{path}" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values="0;1;.8;0" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></rect>')

    # the creature
    if mood == "ASHES":
        ash = ash_pixels()
        sprite = f'<g>{rects(ash, 6, bx, 268)}</g>'
        embers = {(x, y): "#ff7a1a" for x, y in [(-6, -1), (-2, 0), (3, -1), (6, 0), (0, -2), (-8, 0), (8, -1)]}
        sprite += f'<g>{rects(embers, 6, bx, 268)}<animate attributeName="opacity" values=".2;1;.4;1;.2" dur="2.4s" repeatCount="indefinite"/></g>'
        egg = egg_pixels(False)
        sprite += (f'<g opacity=".85"><g transform="translate({bx} 226) scale(.6)">{rects(egg, 6, 0, 0)}</g>'
                   f'<animate attributeName="opacity" values=".35;.95;.35" dur="3s" repeatCount="indefinite"/></g>')
    elif stage <= 1:
        egg = egg_pixels(stage == 1)
        sprite = (f'<g transform="translate({bx} 232)"><g>{rects(egg, 6, 0, 0)}'
                  f'<animateTransform attributeName="transform" type="rotate" values="0;-6;0;6;0;0;0" dur="{2.2 if mood in ("GLOWING", "WARM") else 4}s" repeatCount="indefinite"/></g></g>')
    else:
        size = {2: 6, 3: 6, 4: 5}[stage]
        if soaring:
            up = rects(bird_pixels(stage, "up"), size, 0, 0)
            dn = rects(bird_pixels(stage, "down"), size, 0, 0)
            flap = .55
            sprite = (f'<g transform="translate({bx} {by})"><g>'
                      f'<g>{up}<animate attributeName="opacity" values="1;0" dur="{flap}s" calcMode="discrete" repeatCount="indefinite"/></g>'
                      f'<g opacity="0">{dn}<animate attributeName="opacity" values="0;1" dur="{flap}s" calcMode="discrete" repeatCount="indefinite"/></g>'
                      f'<animateTransform attributeName="transform" type="translate" values="0 6;0 -10;0 6" dur="{flap*2}s" repeatCount="indefinite"/>'
                      f'</g><animateTransform attributeName="transform" type="translate" additive="sum" values="0 0;40 -14;10 10;-30 -6;0 0" dur="9s" repeatCount="indefinite"/></g>')
        else:
            fold = rects(bird_pixels(stage, "fold"), size, 0, 0)
            up = rects(bird_pixels(stage, "up"), size, 0, 0)
            feet = {2: 5.4, 3: 5.4, 4: 5.4}[stage] * {2: 1.0, 3: 1.25, 4: 1.5}[stage] * size
            oy = 262 - feet
            # mostly resting, occasionally stretches its wings
            sprite = (f'<g transform="translate({bx} {oy:.0f})">'
                      f'<g>{fold}<animate attributeName="opacity" values="1;0;1;0;1" keyTimes="0;.86;.89;.92;1" calcMode="discrete" dur="7s" repeatCount="indefinite"/></g>'
                      f'<g opacity="0">{up}<animate attributeName="opacity" values="0;1;0;1;0" keyTimes="0;.86;.89;.92;1" calcMode="discrete" dur="7s" repeatCount="indefinite"/></g>'
                      f'</g>')
            if mood == "DROWSY":
                sprite += "".join(
                    f'<text x="{bx + 40}" y="{oy - 30}" font-size="{14 + i*4}" font-weight="700" fill="#c9b8ff" opacity="0">z<animateMotion path="M0,0 q20,-20 40,-60" dur="3s" begin="{i}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0" dur="3s" begin="{i}s" repeatCount="indefinite"/></text>'
                    for i in range(3))
    parts.append(sprite)

    # HUD panel
    name = STAGES[stage][0]
    if s["next_need"]:
        prev = STAGES[stage][1]
        frac = (s["sparks"] - prev) / (s["next_need"] - prev)
        evo = f"{s['sparks']:,} / {s['next_need']:,} sparks"
    else:
        frac, evo = 1, f"{s['sparks']:,} sparks · MAX"
    hx, hy, hw = 640, 58, 336
    segs = 16
    segbar = "".join(f'<rect x="{hx + 18 + i*19}" y="{hy+96}" width="15" height="12" rx="2" fill="{"url(#evo)" if i < round(frac*segs) else "#2a2140"}"/>' for i in range(segs))
    mood_col = {"SOARING": "#ffc21a", "PERCHED": "#ff9e64", "GLOWING": "#ffc21a", "WARM": "#ff9e64", "DROWSY": "#c9b8ff", "ASHES": "#8b949e"}[mood]
    hint = {
        "SOARING": "fed today. it rides the thermals.",
        "GLOWING": "fed today. something stirs inside.",
        "PERCHED": "resting. feed it a commit today.",
        "WARM": "warm and waiting for sparks.",
        "DROWSY": f"{s['idle']} quiet days... it's dozing off.",
        "ASHES": "burned to ash. one commit = rebirth.",
    }[mood]
    parts.append(f'''<g font-size="13">
  <rect x="{hx}" y="{hy}" width="{hw}" height="200" rx="10" fill="#0b0716" fill-opacity=".78" stroke="#ff7b29" stroke-opacity=".45"/>
  <text x="{hx+18}" y="{hy+28}" fill="#ffd23f" font-weight="700" font-size="15">PHOENIX.EXE <tspan fill="#8b949e" font-weight="400" font-size="12">// pet of @{escape(s['data']['login'])}</tspan></text>
  <text x="{hx+18}" y="{hy+56}" fill="#8b949e">STAGE <tspan fill="#ffffff" font-weight="700">{stage+1}/5</tspan>  <tspan fill="url(#evo)" font-weight="700" font-size="16">{name}</tspan></text>
  <text x="{hx+18}" y="{hy+84}" fill="#8b949e">EVOLVE <tspan fill="#c9d1d9">{evo}</tspan></text>
  {segbar}
  <text x="{hx+18}" y="{hy+134}" fill="#8b949e">MOOD   <tspan fill="{mood_col}" font-weight="700">{mood}</tspan>   TODAY <tspan fill="#3fb950">+{s['today_count']}</tspan></text>
  <text x="{hx+18}" y="{hy+158}" fill="#8b949e">STREAK <tspan fill="#c9d1d9">{s['streak']}d</tspan>   BEST <tspan fill="#c9d1d9">{s['best_streak']}d</tspan></text>
  <text x="{hx+18}" y="{hy+184}" fill="#ff9e64" font-style="italic">&gt; {escape(hint)}</text>
</g>''')

    # evolution track
    ty = Hd - 26
    track = [f'<rect x="0" y="{ty-22}" width="{Wd}" height="48" fill="#07040d" fill-opacity=".75"/>']
    xs = [60 + i * 200 for i in range(5)]
    track.append(f'<line x1="{xs[0]}" y1="{ty}" x2="{xs[-1]}" y2="{ty}" stroke="#3a2a55" stroke-width="2" stroke-dasharray="4 4"/>')
    track.append(f'<line x1="{xs[0]}" y1="{ty}" x2="{xs[stage]}" y2="{ty}" stroke="url(#evo)" stroke-width="3"/>')
    for i, (nm, need) in enumerate(STAGES):
        on = i <= stage
        cur = i == stage
        track.append(f'<rect x="{xs[i]-6}" y="{ty-6}" width="12" height="12" transform="rotate(45 {xs[i]} {ty})" fill="{"#ffc21a" if on else "#2a2140"}" stroke="{"#fff1a8" if cur else "#3a2a55"}">'
                     + (f'<animate attributeName="fill" values="#ffc21a;#ff3d2e;#ffc21a" dur="1.6s" repeatCount="indefinite"/>' if cur else "") + '</rect>')
        track.append(f'<text x="{xs[i]+12}" y="{ty+4}" font-size="11" fill="{"#ffd23f" if cur else "#c9d1d9" if on else "#5b4f73"}" font-weight="{700 if cur else 400}">{nm}<tspan fill="#5b4f73"> {need}</tspan></text>')
    parts += track
    parts.append(f'<text x="18" y="58" font-size="11" fill="#8b949e">1 contribution = 1 spark · 7 idle days = ashes · ashes = rebirth</text>')

    defs = """<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#0b0618"/><stop offset=".55" stop-color="#2b0f3d"/><stop offset=".85" stop-color="#6b1f3a"/><stop offset="1" stop-color="#b8432a"/></linearGradient>
  <radialGradient id="glow"><stop offset="0" stop-color="#ff8a1f" stop-opacity=".45"/><stop offset=".5" stop-color="#ff3d2e" stop-opacity=".12"/><stop offset="1" stop-color="#ff3d2e" stop-opacity="0"/></radialGradient>
  <linearGradient id="evo" x1="0" x2="1"><stop offset="0" stop-color="#ff3d2e"/><stop offset=".6" stop-color="#ff8a1f"/><stop offset="1" stop-color="#ffd23f"/></linearGradient>"""
    body = f'<g shape-rendering="crispEdges">{"".join(parts)}</g>'
    return window(Wd, Hd, f"~/phoenix — stage {stage+1}: {name.lower()}", body, T, defs)

# ── trophy room ────────────────────────────────────────────────────────────────────────────────

def trophies(s: dict):
    d, t = s["data"], s["data"]["totals"]
    return [  # (icon, name, flavour, value, [bronze, silver, gold])
        ("🔥", "Kindling", "commits", t["commits"] + t["private"], [100, 500, 2000]),
        ("⚔️", "PR Paladin", "pull requests", t["prs"], [10, 75, 250]),
        ("🐛", "Bug Hunter", "issues opened", t["issues"], [10, 50, 200]),
        ("🗺️", "Polyglot", "languages", s["n_langs"], [4, 8, 14]),
        ("🏰", "Architect", "repositories", d["repos"], [10, 30, 75]),
        ("⭐", "Starcatcher", "stars earned", d["stars"], [5, 50, 250]),
        ("🐺", "Pack Leader", "followers", d["followers"], [10, 50, 200]),
        ("⛓️", "Unbroken", "best streak", s["best_streak"], [7, 30, 100]),
        ("⚡", "Overdrive", "best day", s["best_day"], [10, 25, 50]),
        ("🌙", "Weekend Warrior", "weekend / year", s["weekend"], [25, 100, 300]),
    ]


def render_trophies(s: dict, theme_name: str) -> str:
    T = THEMES[theme_name]
    metal = ("#d9824b", "#b8c4d6", "#ffd23f") if theme_name == "dark" else ("#b3541e", "#6e7781", "#bf8700")
    tiers = [("LOCKED", T["muted"]), ("BRONZE", metal[0]), ("SILVER", metal[1]), ("GOLD", metal[2])]
    items = trophies(s)
    cols, cw, chh, gap = 5, 182, 132, 12
    ox, oy = 24, 92
    unlocked = sum(1 for *_, v, th in items if v >= th[0])
    golds = sum(1 for *_, v, th in items if v >= th[2])
    cells = []
    for i, (icon, name, flav, v, th) in enumerate(items):
        x, y = ox + (i % cols) * (cw + gap), oy + (i // cols) * (chh + gap)
        tier = sum(1 for k in th if v >= k)
        label, col = tiers[tier]
        nxt = th[tier] if tier < 3 else None
        lo = th[tier - 1] if tier > 0 else 0
        frac = 1 if nxt is None else (v - lo) / (nxt - lo)
        prog = f"{v:,} / {nxt:,}" if nxt else f"{v:,} · MAXED"
        glow = (f'<rect x="{x}" y="{y}" width="{cw}" height="{chh}" rx="12" fill="none" stroke="{col}" stroke-width="2">'
                f'<animate attributeName="stroke-opacity" values=".35;1;.35" dur="2.4s" repeatCount="indefinite"/></rect>') if tier == 3 else ""
        pips = "".join(f'<circle cx="{x + cw - 18 - k*12}" cy="{y + 18}" r="4" fill="{tiers[3-k][1] if 3-k <= tier else T["locked"]}" stroke="{T["border"]}"/>' for k in range(3))
        cells.append(f'''<g>
  <rect x="{x}" y="{y}" width="{cw}" height="{chh}" rx="12" fill="{T['card'] if tier else T['bg']}" stroke="{T['border']}"/>{glow}
  {pips}
  <text x="{x+16}" y="{y+44}" font-size="28" opacity="{1 if tier else .35}">{icon}</text>
  <text x="{x+16}" y="{y+72}" font-size="14" font-weight="700" fill="{T['text'] if tier else T['muted']}">{escape(name)}</text>
  <text x="{x+16}" y="{y+90}" font-size="11" fill="{T['muted']}">{escape(flav)}</text>
  <text x="{x + cw - 16}" y="{y+90}" font-size="11" font-weight="700" fill="{col}" text-anchor="end">{label}</text>
  <rect x="{x+16}" y="{y+102}" width="{cw-32}" height="6" rx="3" fill="{T['locked']}"/>
  <rect x="{x+16}" y="{y+102}" width="{max(0, min(1, frac))*(cw-32):.1f}" height="6" rx="3" fill="url(#fire)"/>
  <text x="{x+16}" y="{y+124}" font-size="10.5" fill="{T['muted']}">{prog}</text>
</g>''')
    width = ox * 2 + cols * cw + (cols - 1) * gap
    height = oy + 2 * chh + gap + 24
    quest_done = s["today_count"] > 0
    header = f'''<text x="{ox}" y="66" font-size="17" font-weight="700" fill="{T['head']}">TROPHY ROOM</text>
<text x="{ox + 150}" y="66" font-size="13" fill="{T['muted']}">{unlocked}/{len(items)} unlocked · {golds} gold · Lv.{s['level']} {escape(s['rank'])}</text>
<text x="{width - ox}" y="66" font-size="13" text-anchor="end" fill="{T['good'] if quest_done else T['muted']}">daily quest: feed the phoenix {"[✔]" if quest_done else "[ ]"}</text>'''
    return window(width, height, "~/achievements — cat trophies.log", header + "".join(cells), T)

# ── main ───────────────────────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="render from a saved JSON snapshot instead of the API")
    ap.add_argument("--dump", help="save the fetched snapshot to this path")
    ap.add_argument("--out", default=ASSETS)
    ap.add_argument("--force-mood", help="preview: override mood (SOARING/PERCHED/DROWSY/ASHES/...)")
    ap.add_argument("--force-stage", type=int, help="preview: override stage 0..4")
    a = ap.parse_args()

    if a.data:
        with open(a.data, encoding="utf-8") as f:
            data = json.load(f)
    else:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("set GH_TOKEN (or pass --data snapshot.json)")
        data = fetch(token, USER)
        if a.dump:
            with open(a.dump, "w", encoding="utf-8") as f:
                json.dump(data, f)

    s = derive(data)
    if a.force_stage is not None:
        s["stage"] = a.force_stage
        s["next_need"] = STAGES[a.force_stage + 1][1] if a.force_stage < 4 else None
    if a.force_mood:
        s["mood"] = a.force_mood

    os.makedirs(a.out, exist_ok=True)
    outputs = {
        "card-dark.svg": render_card(s, "dark"),
        "card-light.svg": render_card(s, "light"),
        "phoenix.svg": render_phoenix(s),
        "trophies-dark.svg": render_trophies(s, "dark"),
        "trophies-light.svg": render_trophies(s, "light"),
    }
    for name, svg in outputs.items():
        with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    print(f"stage={STAGES[s['stage']][0]} mood={s['mood']} sparks={s['sparks']} lv={s['level']} xp={s['xp']} streak={s['streak']}")


if __name__ == "__main__":
    main()
