"""Kage's persistent character simulation. No model calls or private repository data."""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import random
from pathlib import Path

PLACES = ("shrine gate", "cedar trail", "moonpool")
KEEPSAKES = ("a smooth river stone", "a silver leaf", "a white feather", "a cedar cone", "a tiny bell")
GOALS = {
    "curious": "Follow a new scent",
    "playful": "Practise a quick patrol",
    "watchful": "Keep watch at the gate",
    "restless": "Check the familiar trail",
    "sleepy": "Rest beside the moonpool",
}


def load(path: Path) -> dict | None:
    if not path.exists():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    # Reject unreadable memory instead of silently replacing a character's history.
    if (not isinstance(value, dict) or value.get("version") != 1
            or not isinstance(value.get("journal"), list)
            or not isinstance(value.get("visits"), dict)
            or not isinstance(value.get("keepsakes"), list)):
        raise ValueError("Kage's memory has an unsupported format; original file was preserved.")
    for key in ("energy", "trust", "ticks", "last_sparks", "last_stage"):
        if not isinstance(value.get(key), int):
            raise ValueError(f"Invalid Kage memory field: {key}")
    dt.datetime.fromisoformat(value["updated_at"])
    return value


def save(path: Path, memory: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(memory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def _seed(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def advance(previous: dict | None, s: dict) -> dict:
    """One decision per elapsed hour. Repeated builds in that hour are idempotent."""
    now = s["now"].astimezone(dt.timezone.utc)
    hour = now.replace(minute=0, second=0, microsecond=0)
    if previous and hour <= dt.datetime.fromisoformat(previous["updated_at"]):
        return copy.deepcopy(previous)
    memory = copy.deepcopy(previous) if previous else dict(
        version=1, name="Kage", born_at=hour.isoformat(), updated_at=hour.isoformat(),
        ticks=0, energy=72, trust=20, curiosity=65, last_sparks=s["sparks"], last_stage=s["stage"],
        visits={place: 0 for place in PLACES}, keepsakes=[], journal=[],
    )
    elapsed = max(1, int((hour-dt.datetime.fromisoformat(memory["updated_at"])).total_seconds()/3600))
    rng = random.Random(_seed(f"{s['data']['login']}:{hour.isoformat()}:{memory['ticks']}"))
    new_activity = max(0, s["sparks"]-memory["last_sparks"])
    if s["night"]:
        memory["energy"] += 9 * min(elapsed, 8)
        mood = "sleepy"
    else:
        delta = 14 if new_activity else 7 if memory.get("mood") == "sleepy" else -3
        memory["energy"] += delta * min(elapsed, 4)
        mood = ("sleepy" if memory["energy"] < 25 or s["idle"] >= 7 else "restless" if s["idle"] >= 5
                else rng.choices(("curious", "playful", "watchful"),
                                 weights=(1+memory["curiosity"]/35,1+memory["trust"]/100,2))[0]
                if s["today_count"] else "watchful")
    memory["energy"] = max(10, min(100, memory["energy"]))
    memory["trust"] = min(100, memory["trust"] + int(new_activity > 0))
    memory["curiosity"] = max(20, min(95, memory["curiosity"] + rng.choice((-2, -1, 1, 3))))
    places = list(PLACES)
    weights = [1 + memory["visits"].get(place, 0)**.5 for place in places]
    location = "moonpool" if mood == "sleepy" else rng.choices(places, weights=weights)[0]
    memory["visits"][location] += 1
    note = f"Listened quietly at the {location}."
    if previous is None:
        note = "Made a home in the moonlit shrine."
    elif s["stage"] > memory["last_stage"]:
        note = f"Awakened as {s['stage_name']}."
    elif mood == "sleepy":
        note = "Curled up beside the moonpool."
    elif new_activity:
        note = "Heard new work arrive. Took a lively patrol."
    elif mood == "curious" and rng.random() < .55:
        undiscovered = [item for item in KEEPSAKES if item not in memory["keepsakes"]]
        if undiscovered:
            item = rng.choice(undiscovered)
            memory["keepsakes"].append(item)
            note = f"Found {item} on the trail."
    elif mood == "restless":
        note = "Checked the old trail, then settled down."
    memory.update(updated_at=hour.isoformat(), ticks=memory["ticks"]+1, mood=mood,
                  goal=GOALS[mood], location=location,
                  last_sparks=max(memory["last_sparks"],s["sparks"]),
                  last_stage=max(memory["last_stage"],s["stage"]), routine_seed=rng.randrange(2**31))
    memory["journal"] = (memory["journal"] + [{"at": hour.isoformat(), "text": note}])[-12:]
    return memory


def routine(memory: dict) -> list[tuple[str, float, float, float]]:
    """Action, duration, starting x and ending x; always close the loop at home."""
    rng = random.Random(memory["routine_seed"])
    direction = rng.choice((-1, 1))
    near, far = direction*rng.randint(22, 35), -direction*rng.randint(27, 42)
    if memory["mood"] == "sleepy":
        return [("front", 4, 0, 0), ("turn_out", 1.25, 0, 0), ("settle", 2, 0, 0),
                ("curl", 24, 0, 0), ("wake", 2, 0, 0), ("stretch", 3, 0, 0),
                ("sniff", 3, 0, 0), ("turn_in", 1.25, 0, 0), ("front", 4, 0, 0)]
    pace = "trot" if memory["mood"] == "playful" else "walk"
    pause = "howl" if memory["mood"] == "watchful" and rng.random() < .35 else "alert"
    return [("front", rng.randint(4, 6), 0, 0), ("turn_out", 1.25, 0, 0),
            ("walk", 2.75, 0, near), ("sniff", rng.randint(4, 6), near, near),
            ("look", 2, near, near), ("pivot", 1.5, near, near),
            (pace, 4.5 if pace == "walk" else 2.75, near, far), ("stretch", 4, far, far),
            (pause, 5, far, far), ("shake", 1.5, far, far), ("pivot", 1.5, far, far),
            ("walk", 2.75, far, 0), ("turn_in", 1.25, 0, 0), ("front", 4, 0, 0),
            ("turn_out", 1.25, 0, 0), ("settle", 2, 0, 0),
            ("curl", rng.randint(6, 10), 0, 0), ("wake", 2, 0, 0), ("turn_in", 1.25, 0, 0)]
