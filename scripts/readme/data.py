"""Fetches GitHub data and derives every number the panels show."""
from __future__ import annotations

import datetime as dt
import http.client
import json
import math
import time
import urllib.error
import urllib.request

PHT = dt.timezone(dt.timedelta(hours=8), "PHT")

STAGES = [("wisp", 0), ("spirit", 250), ("guardian", 600), ("omen", 1100), ("eclipse deity", 1800)]
# Both gates must be met. A large burst of commits cannot skip sustained activity.
EVOLUTION_DAYS = [0, 30, 75, 130, 225]  # sized so wisp to deity is about one year of steady work
RANKS = [(1, "novice"), (5, "apprentice"), (10, "adept"), (15, "artificer"), (20, "technomancer"),
         (30, "archmage"), (40, "mythic"), (50, "ascendant")]


def stage_for(sparks: int, active_days: int) -> int:
    """Highest form earned by lifetime calendar contributions AND active days."""
    return max(k for k, (_, need) in enumerate(STAGES)
               if sparks >= need and active_days >= EVOLUTION_DAYS[k])


def form_dates(days: dict, created: str) -> list:
    """The day each form's two gates were first both met, or None while it is still ahead."""
    out = [dt.date.fromisoformat(created)] + [None] * (len(STAGES) - 1)
    total = active = 0
    for d in sorted(days):
        total += days[d]
        active += days[d] > 0
        for k in range(1, len(STAGES)):
            if out[k] is None and total >= STAGES[k][1] and active >= EVOLUTION_DAYS[k]:
                out[k] = dt.date.fromisoformat(d)
    return out


def evolution_progress(sparks: int, active_days: int) -> float:
    """0..1 within the current form; the slower of the two gates controls growth."""
    stage = stage_for(sparks, active_days)
    if stage == len(STAGES) - 1:
        return 1.0
    contributions = (sparks - STAGES[stage][1]) / (STAGES[stage + 1][1] - STAGES[stage][1])
    days = (active_days - EVOLUTION_DAYS[stage]) / (EVOLUTION_DAYS[stage + 1] - EVOLUTION_DAYS[stage])
    return max(0.0, min(1.0, contributions, days))


def _req(url: str, token: str, body: dict | None = None):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme-builder",
                 "Accept": "application/vnd.github+json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, http.client.IncompleteRead):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def gql(token: str, query: str, variables: dict) -> dict:
    out = json.loads(_req("https://api.github.com/graphql", token, {"query": query, "variables": variables}))
    if out.get("errors"):
        raise RuntimeError(json.dumps(out["errors"], indent=2))
    return out["data"]


Q_USER = """query($login:String!){user(login:$login){
  createdAt avatarUrl(size:400) followers{totalCount} allRepos:repositories(ownerAffiliations:OWNER){totalCount}
  repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
}}"""
Q_REPOS = """query($login:String!,$cursor:String){user(login:$login){
  repositories(ownerAffiliations:OWNER,isFork:false,first:100,after:$cursor){
    pageInfo{hasNextPage endCursor}
    nodes{isPrivate stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}
  }}}"""
Q_PUSHED = """query($login:String!){user(login:$login){
  repositories(ownerAffiliations:OWNER,first:12,orderBy:{field:PUSHED_AT,direction:DESC}){
    nodes{nameWithOwner isPrivate pushedAt}
  }}}"""
Q_YEAR = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
  contributionsCollection(from:$from,to:$to){
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    totalPullRequestReviewContributions restrictedContributionsCount
    contributionCalendar{weeks{contributionDays{date contributionCount}}}
  }}}"""


def fetch(token: str, login: str, featured: list[str] | None = None) -> dict:
    u = gql(token, Q_USER, {"login": login})["user"]
    repos, cursor = [], None
    while True:
        page = gql(token, Q_REPOS, {"login": login, "cursor": cursor})["user"]["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    now = dt.datetime.now(dt.timezone.utc)
    start = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    totals = dict(commits=0, prs=0, issues=0, reviews=0, private=0)
    days: dict[str, int] = {}
    while start < now:  # a contributionsCollection spans at most one year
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

    pushes = []
    try:  # last push per repository, live; private ones are listed without their names
        for r in gql(token, Q_PUSHED, {"login": login})["user"]["repositories"]["nodes"]:
            if r["pushedAt"] and r["nameWithOwner"].lower() != f"{login}/{login}".lower():
                pushes.append(dict(repo=None if r["isPrivate"] else r["nameWithOwner"], at=r["pushedAt"]))
    except Exception as ex:
        print("pushes unavailable:", ex)

    langs: dict[str, dict] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            L = langs.setdefault(e["node"]["name"], {"size": 0, "color": e["node"]["color"] or "#8b949e"})
            L["size"] += e["size"]

    events = []
    try:
        raw = json.loads(_req(f"https://api.github.com/users/{login}/events/public?per_page=60", token))
        for e in raw:
            p = e.get("payload") or {}
            pr = p.get("pull_request") or {}
            events.append(dict(type=e["type"], repo=e["repo"]["name"], at=e["created_at"], action=p.get("action"),
                               ref=p.get("ref"), ref_type=p.get("ref_type"), number=p.get("number") or pr.get("number"),
                               merged=bool(pr.get("merged")), tag=(p.get("release") or {}).get("tag_name")))
    except Exception as ex:  # the feed is garnish; never fail the build over it
        print("events unavailable:", ex)

    meta = {}
    for name in featured or []:  # the pinned projects: live stars, forks, language and last push
        try:
            r = json.loads(_req(f"https://api.github.com/repos/{login}/{name}", token))
            meta[name] = dict(stars=r["stargazers_count"], forks=r["forks_count"], language=r.get("language"),
                              pushed_at=r["pushed_at"], visibility=r.get("visibility", "public"), url=r["html_url"])
        except Exception as ex:
            print("repo unavailable:", name, ex)

    return {
        "featured": meta,
        "login": login, "fetched_at": now.isoformat(), "created_at": u["createdAt"], "avatar_url": u["avatarUrl"],
        "followers": u["followers"]["totalCount"], "contributed_to": u["repositoriesContributedTo"]["totalCount"],
        "repos": len(repos), "repos_all": u["allRepos"]["totalCount"], "private_repos": sum(1 for r in repos if r.get("isPrivate")), "stars": sum(r["stargazerCount"] for r in repos),
        "languages": langs, "totals": totals, "days": dict(sorted(days.items())), "events": events, "pushes": pushes,
    }


def fetch_avatar(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"}), timeout=30) as r:
            return r.read()
    except Exception as ex:
        print("avatar unavailable:", ex)
        return None

# ── derived numbers ────────────────────────────────────────────────────────────────────────────


def ago(then: dt.datetime, now: dt.datetime) -> str:
    s = max(0, (now - then).total_seconds())
    if s < 3600:
        return f"{int(s // 60)}m"
    if s < 86400:
        return f"{int(s // 3600)}h"
    return f"{int(s // 86400)}d"


def _plural(n, w):
    return f"{n} {w}{'' if n == 1 else 's'}"


def uptime(start: dt.date, end: dt.date) -> str:
    y, m, d = end.year - start.year, end.month - start.month, end.day - start.day
    if d < 0:
        m -= 1
        d += (end.replace(day=1) - dt.timedelta(days=1)).day
    if m < 0:
        y -= 1
        m += 12
    return f"{_plural(y, 'year')}, {_plural(m, 'month')}, {_plural(d, 'day')}"


def describe(e: dict, n: int) -> str:
    repo, t, a = e["repo"], e["type"], e["action"]
    times = f" ({n}x)" if n > 1 else ""
    if t == "PushEvent":
        branch = (e["ref"] or "").replace("refs/heads/", "")
        return f"pushed to {branch} in {repo}{times}" if n == 1 else f"pushed {n} times to {repo}"
    if t == "PullRequestEvent":
        verb = "merged" if a == "closed" and e["merged"] else a
        return f"{verb} pull request #{e['number']} in {repo}" if n == 1 else f"{verb} {n} pull requests in {repo}"
    if t == "IssuesEvent":
        return f"{a} {_plural(n, 'issue')} in {repo}"
    if t == "CreateEvent":
        return f"created repository {repo}" if e["ref_type"] == "repository" else f"created {e['ref_type']} {e['ref']} in {repo}"
    if t == "DeleteEvent":
        return f"deleted {e['ref_type']} {e['ref']} in {repo}"
    if t == "IssueCommentEvent":
        return f"commented on {repo}{times}"
    if t == "PullRequestReviewEvent":
        return f"reviewed a pull request in {repo}{times}"
    if t == "WatchEvent":
        return f"starred {repo}"
    if t == "ForkEvent":
        return f"forked {repo}"
    if t == "ReleaseEvent":
        return f"released {e['tag']} in {repo}"
    if t == "PublicEvent":
        return f"open-sourced {repo}"
    return f"{t.replace('Event', '').lower()} in {repo}"


def activity(events: list[dict], now: dt.datetime, limit: int = 5, pushes: list[dict] | None = None) -> list[tuple[str, str]]:
    """Public events, plus each owned repository's last push so private work and API lag don't leave the feed stale."""
    when = lambda at: dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    events = [e for e in events if e["repo"].split("/")[0].lower() != e["repo"].split("/")[-1].lower()]  # not the profile repo itself
    items = [(when(at), text) for at, text in _events(events, now)]
    seen = {e["repo"] for e in events}
    for p in pushes or []:
        if p["repo"] in seen and p["repo"] is not None:
            # the event feed may lag; refresh its newest line for this repo instead of duplicating it
            newest = max((when(e["at"]) for e in events if e["repo"] == p["repo"]), default=None)
            if newest and when(p["at"]) <= newest + dt.timedelta(minutes=5):
                continue
        items.append((when(p["at"]), f"pushed to {p['repo']}" if p["repo"] else "pushed to a private repository"))
    items.sort(key=lambda x: x[0], reverse=True)
    out = []  # [time, text, how many in a row]
    for t, text in items:
        if out and out[-1][1] == text:
            out[-1][2] += 1
            continue
        out.append([t, text, 1])
    private = lambda n: "pushed to a private repository" if n == 1 else f"pushed to {n} private repositories"
    return [(ago(t, now), private(n) if text == private(1) else text) for t, text, n in out[:limit]]


def _events(events: list[dict], now: dt.datetime) -> list[tuple[str, str]]:
    ev = sorted(events, key=lambda e: e["at"], reverse=True)
    out: list[list] = []
    for e in ev:
        key = (e["type"], e["repo"], e["action"])
        if out and out[-1][0] == key:
            out[-1][2] += 1
            continue
        out.append([key, e, 1])
    return [(e["at"], describe(e, n)) for _, e, n in out]


def derive(data: dict, now: dt.datetime | None = None) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    local = now.astimezone(PHT)
    days = data["days"]
    dates = sorted(days)
    today = dt.date.fromisoformat(dates[-1])
    vals = [days[d] for d in dates]
    year = vals[-365:]
    sparks = sum(vals)
    active_days = sum(v > 0 for v in vals)

    i = len(vals) - 1
    if vals[i] == 0:  # today still counts as "not yet", so mornings don't reset the streak
        i -= 1
    streak = 0
    while i >= 0 and vals[i] > 0:
        streak += 1
        i -= 1
    best = run = 0
    for v in vals:
        run = run + 1 if v > 0 else 0
        best = max(best, run)
    last = next((dates[k] for k in range(len(vals) - 1, -1, -1) if vals[k] > 0), None)
    idle = (today - dt.date.fromisoformat(last)).days if last else 999
    active7 = sum(1 for v in vals[-7:] if v > 0)

    stage = stage_for(sparks, active_days)
    t = data["totals"]
    xp = (t["commits"] * 10 + t["prs"] * 40 + t["issues"] * 20 + t["reviews"] * 30
          + data["stars"] * 25 + data["followers"] * 15 + data["repos"] * 50 + best * 20)
    level = int((math.sqrt(1 + 4 * xp / 50) - 1) / 2)  # level L needs 50·L·(L+1) xp
    rank = [r for lv, r in RANKS if level >= lv][-1] if level else "novice"

    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1]["size"])
    total = sum(v["size"] for _, v in langs) or 1

    # weeks for the skyline: 52 columns ending today, Sunday-first like GitHub's graph
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 51 * 7)
    weeks = []
    for w in range(52):
        col = []
        for d in range(7):
            day = start + dt.timedelta(days=w * 7 + d)
            col.append(None if day > today else days.get(day.isoformat(), 0))
        weeks.append(col)

    recent_pr = any(e["type"] == "PullRequestEvent" and
                    (now - dt.datetime.fromisoformat(e["at"].replace("Z", "+00:00"))).days < 7 for e in data.get("events", []))

    return dict(
        data=data, now=now, local=local, sync=local.strftime("SYNC %H:%M PHT %d %b"),
        met=(now - dt.datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))),
        launch=dt.date.fromisoformat(data["created_at"][:10]), night=local.hour >= 22 or local.hour < 6, today=today,
        today_count=vals[-1], sparks=sparks, year_sparks=sum(year), active_days=active_days,
        form_dates=form_dates(days, data["created_at"][:10]),
        streak=streak, best_streak=best, idle=idle, active7=active7,
        stage=stage, stage_name=STAGES[stage][0],
        next_need=STAGES[stage + 1][1] if stage + 1 < len(STAGES) else None,
        next_days=EVOLUTION_DAYS[stage + 1] if stage + 1 < len(STAGES) else None,
        xp=xp, level=level, rank=rank, floor_xp=50 * level * (level + 1), ceil_xp=50 * (level + 1) * (level + 2),
        uptime=uptime(dt.date.fromisoformat(data["created_at"][:10]), today),
        age_days=(today - dt.date.fromisoformat(data["created_at"][:10])).days,
        langs=[(n, v["color"], v["size"] / total) for n, v in langs[:5]], n_langs=len(langs),
        all_langs=[(n, v["size"] / total) for n, v in langs], featured=data.get("featured", {}),
        weekend=sum(days[d] for d in dates[-365:] if dt.date.fromisoformat(d).weekday() >= 5),
        best_day=max(year) if year else 0, weeks=weeks, recent_pr=recent_pr,
        last_fed="today" if vals[-1] > 0 else (f"{idle} days ago" if idle < 999 else "never"),
        feed=activity(data.get("events", []), now, pushes=data.get("pushes")),
        private=bool(data.get("private_repos") or data["totals"].get("private")),
        latest_repo=(sorted(data.get("events", []), key=lambda e: e["at"])[-1]["repo"] if data.get("events") else None),
    )
