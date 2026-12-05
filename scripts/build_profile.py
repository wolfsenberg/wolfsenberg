#!/usr/bin/env python3
"""
Builds the generated parts of the profile README into ./assets.

  GH_TOKEN=... python scripts/build_profile.py            live data from the GitHub API
  python scripts/build_profile.py --data snap.json        render from a saved snapshot
  python scripts/build_profile.py --dump snap.json        also save the fetched snapshot

Preview overrides: --idle N (days since last contribution), --stage 0..4, --hour H (PHT clock).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re  # noqa: E402

from readme import buttons, card, data, flightlog, manifest, mind, tama, work  # noqa: E402
from readme.frame import gray  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def mono(svg: str) -> str:
    """Last line of defence for the black-and-white rule: any colour left in a sprite or palette becomes its grey."""
    def sub(m):
        h = m.group(1)
        return gray("#" + (h if len(h) == 6 else "".join(c * 2 for c in h)))
    return re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?=[\"'; )])", sub, svg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data")
    ap.add_argument("--dump")
    ap.add_argument("--avatar", help="local avatar file instead of downloading it")
    ap.add_argument("--out", default=os.path.join(ROOT, "assets"))
    ap.add_argument("--idle", type=int)
    ap.add_argument("--stage", type=int, choices=range(len(data.STAGES)))
    ap.add_argument("--hour", type=int)
    ap.add_argument("--memory", help="character memory file; defaults to OUT/kage-memory.json")
    ap.add_argument("--no-memory-write", action="store_true", help="preview without saving character decisions")
    a = ap.parse_args()

    if a.data:
        with open(a.data, encoding="utf-8") as f:
            snap = json.load(f)
    else:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("set GH_TOKEN, or pass --data snapshot.json")
        user, featured = os.environ.get("GH_USER", "wolfsenberg"), [p[1] for p in work.PROJECTS]
        try:
            snap = data.fetch(token, user, featured)
        except urllib.error.HTTPError as ex:
            # an expired or revoked PROFILE_TOKEN should not stop the sheets: fall back to public data
            fallback = os.environ.get("GH_FALLBACK_TOKEN")
            if ex.code not in (401, 403) or not fallback or fallback == token:
                raise
            print(f"::warning::PROFILE_TOKEN was refused ({ex.code}); built from public data. Renew the token.")
            snap = data.fetch(fallback, user, featured)
        if a.dump:
            with open(a.dump, "w", encoding="utf-8") as f:
                json.dump(snap, f)

    now = None
    if a.hour is not None:
        local = dt.datetime.now(data.PHT).replace(hour=a.hour, minute=0)
        now = local.astimezone(dt.timezone.utc)
    s = data.derive(snap, now)
    if a.idle is not None:
        s.update(idle=a.idle, today_count=0 if a.idle else max(1, s["today_count"]), streak=0 if a.idle > 1 else s["streak"],
                 last_fed="today" if not a.idle else f"{a.idle} days ago")
    if a.stage is not None:
        s.update(stage=a.stage, stage_name=data.STAGES[a.stage][0],
                 sparks=data.STAGES[a.stage][1], active_days=data.EVOLUTION_DAYS[a.stage],
                 next_need=data.STAGES[a.stage + 1][1] if a.stage + 1 < len(data.STAGES) else None,
                 next_days=data.EVOLUTION_DAYS[a.stage + 1] if a.stage + 1 < len(data.STAGES) else None)

    memory_path = Path(a.memory) if a.memory else Path(a.out) / "kage-memory.json"
    preview = any(value is not None for value in (a.hour, a.stage, a.idle))
    previous = None if preview else mind.load(memory_path)
    s["mind"] = mind.advance(previous,s)

    if a.avatar:
        with open(a.avatar, "rb") as f:
            avatar = f.read()
    else:
        avatar = data.fetch_avatar(snap.get("avatar_url") or f"https://github.com/{snap['login']}.png?size=400")

    out = {}
    for theme in ("dark", "light"):
        out[f"01-crew-file-{theme}.svg"] = card.render(s, avatar, theme)
        out[f"02-tech-stack-{theme}.svg"] = manifest.render(s, theme)
        out[f"03-selected-work-{theme}.svg"] = work.render(s, theme)
        out[f"04-ascension-{theme}.svg"] = flightlog.render(s, theme)
        out[f"05-specimen-{theme}.svg"] = tama.render(s, theme)
    for key, label in buttons.BUTTONS.items():
        out[f"btn-{key}.svg"] = buttons.render(label)
    out = {k: mono(v) for k, v in out.items()}
    os.makedirs(a.out, exist_ok=True)
    for old in os.listdir(a.out):  # drop assets from earlier layouts
        if old.endswith(".svg") and old not in out:
            os.remove(os.path.join(a.out, old))
    for name, svg in out.items():
        with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    if not a.no_memory_write and not preview:
        mind.save(memory_path,s["mind"])
    print(f"kage: {s['stage_name']}, idle {s['idle']}d, sparks {s['sparks']}, lv {s['level']}, {len(s['feed'])} feed lines")


if __name__ == "__main__":
    main()
