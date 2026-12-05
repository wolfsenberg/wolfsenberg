"""Compile a character's chosen routine into script-free, reduced-motion-aware SVG."""
from __future__ import annotations

import math

from . import mind, wolf

SAMPLE = 1/24


def progress(f: float) -> float:
    """A cosine acceleration/deceleration ramp, shared by feet and world travel."""
    return .5-.5*math.cos(math.pi*f)


def pixel_paths(pixels: dict, scale: float, ox: float, oy: float) -> str:
    """Pack horizontal pixel runs by ink, keeping the animated SVG DOM small."""
    rows, inks = {}, {}
    for (x,y),colour in pixels.items():
        rows.setdefault(y,[]).append((x,colour))
    for y,cells in sorted(rows.items()):
        cells.sort()
        start,previous,colour = cells[0][0],cells[0][0],cells[0][1]
        for x,next_colour in cells[1:]+[(None,None)]:
            if x is not None and x==previous+1 and next_colour==colour:
                previous=x
                continue
            width=(previous-start+1)*scale
            inks.setdefault(colour,[]).append(f'M{ox+start*scale:g},{oy+y*scale:g}h{width:g}v{scale:g}h{-width:g}z')
            if x is not None:
                start,previous,colour=x,x,next_colour
    return "".join(f'<path fill="{ink}" d="{"".join(paths)}"/>' for ink,paths in inks.items())


def scale_for(stage: int) -> float:
    x0,y0,x1,y1 = wolf.bounds(stage)
    return round(min(300/(x1-x0+1), 270/(y1-y0+1), 4), 2)


def timeline(memory: dict, stage: int) -> tuple[list, float]:
    """Pose changes and world positions on one clock, with gait rate matched to travel."""
    scale = scale_for(stage)
    cues = mind.routine(memory)
    samples, elapsed, left = [], 0.0, False
    for index,(action,duration,start,end) in enumerate(cues):
        if action == "turn_out":
            next_walk = next((cue for cue in cues[index+1:] if cue[0] in wolf.STRIDE),None)
            if next_walk:
                left = next_walk[3] < next_walk[2]
        if action in wolf.STRIDE:
            left = end < start
        count = max(1, math.ceil(duration/SAMPLE))
        stride = wolf.STRIDE.get(action,8)*wolf.F.SIZE[stage]*scale
        cycles = abs(end-start)*wolf.STANCE.get(action,.625)/stride
        for k in range(count):
            f = k/count
            travel = progress(f) if action in wolf.STRIDE else f
            facing = left
            if action in wolf.STRIDE:
                phase = int(travel*cycles*wolf.FRAMES) % wolf.FRAMES
            elif action in ("stretch","howl","settle","wake","sniff","turn_in","turn_out","pivot"):
                phase = min(wolf.FRAMES-1,round(f*(wolf.FRAMES-1)))
                if action == "pivot" and f >= .5:
                    facing = not left
            else:
                period = .75 if action == "shake" else 3
                phase = int(f*duration/period*wolf.FRAMES) % wolf.FRAMES
            samples.append((elapsed+f*duration,(action,phase,facing),start+(end-start)*travel))
        if action == "pivot":
            left = not left
        elapsed += duration
    samples.append((elapsed,samples[0][1],0))
    return samples,elapsed


def render(s: dict, cx: float, floor: float) -> tuple[str,float,float]:
    stage, memory = s["stage"], s["mind"]
    samples,duration = timeline(memory,stage)
    sc = scale_for(stage)
    keys = list(dict.fromkeys(key for _,key,_ in samples))
    states = {key:{0:int(key==samples[0][1]),100:int(key==samples[0][1])} for key in keys}
    previous = samples[0][1]
    for when,key,_ in samples[1:]:
        if key != previous:
            pct = when/duration*100
            states[previous][pct] = 0
            states[key][pct] = 1
            previous = key
    defs,body,styles = [],[],[]
    for j,key in enumerate(keys):
        name = f"kage-{stage}-action-{j}"
        definitions = "".join(f"{at:.5f}%{{opacity:{value}}}" for at,value in sorted(states[key].items()))
        styles.append(f"@keyframes {name}{{{definitions}}}")
        pixels = wolf.frame(stage,*key)
        # Keep sprite coordinates on their native integer grid; scale the shared rig once.
        defs.append(f'<g id="{name}">{pixel_paths(pixels,1,0,0)}</g>')
        rest = " rest" if j == 0 else ""
        body.append(f'<g class="fox-pose{rest}" data-action="{key[0]}" data-phase="{key[1]}" opacity="{int(j==0)}" '
                    f'style="animation:{name} {duration:g}s steps(1,end) infinite"><use href="#{name}"/></g>')
    # Sample the same eased travel used for gait, so acceleration never slides the paws.
    positions = [(when/duration*100,x) for when,_,x in samples]
    positions = [(at,x) for i,(at,x) in enumerate(positions)
                 if i in (0,len(positions)-1) or x!=positions[i-1][1] or x!=positions[i+1][1]]
    travel = "".join(f"{at:.5f}%{{transform:translateX({x:.3f}px)}}" for at,x in positions)
    styles.append(f"@keyframes kage-{stage}-travel{{{travel}}}")
    styles.append("@media(prefers-reduced-motion:reduce){.kage-actor{animation:none!important;transform:none!important}}")
    top = floor-(116-wolf.bounds(stage)[1])*sc
    return (f'<defs>{"".join(defs)}</defs><style>{"".join(styles)}</style>'
            f'<g class="kage-actor" style="animation:kage-{stage}-travel {duration:g}s linear infinite">'
            f'<g transform="translate({cx-70*sc:g} {floor-116*sc:g}) scale({sc:g})">{"".join(body)}</g></g>',top,sc)
