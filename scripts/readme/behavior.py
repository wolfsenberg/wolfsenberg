"""Compile a character's chosen routine into script-free, reduced-motion-aware SVG."""
from __future__ import annotations

from . import mind, wolf

SAMPLE = .125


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
    for action,duration,start,end in cues:
        if action in wolf.STRIDE:
            left = end < start
        count = max(1, round(duration/SAMPLE))
        stride = wolf.STRIDE.get(action,8)*wolf.F.SIZE[stage]*scale
        cycles = abs(end-start)*wolf.STANCE.get(action,.625)/stride
        for k in range(count):
            f = k/count
            if action in wolf.STRIDE:
                phase = int(f*cycles*wolf.FRAMES) % wolf.FRAMES
            elif action in ("stretch","howl","settle","wake","sniff"):
                phase = min(7,int(f*wolf.FRAMES))
            else:
                period = 1 if action == "shake" else 4
                phase = int(k*SAMPLE/period*wolf.FRAMES) % wolf.FRAMES
            samples.append((elapsed+k*SAMPLE,(action,phase,left),start+(end-start)*f))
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
        defs.append(f'<g id="{name}">{pixel_paths(pixels,sc,cx-70*sc,floor-116*sc)}</g>')
        rest = " rest" if j == 0 else ""
        body.append(f'<g class="fox-pose{rest}" data-action="{key[0]}" data-phase="{key[1]}" opacity="{int(j==0)}" '
                    f'style="animation:{name} {duration:g}s steps(1,end) infinite"><use href="#{name}"/></g>')
    # Only cue endpoints are needed for translation; pauses hold their last position.
    positions,elapsed = [],0.0
    for _,seconds,start,end in mind.routine(memory):
        positions.extend(((elapsed/duration*100,start),((elapsed+seconds)/duration*100,end)))
        elapsed += seconds
    travel = "".join(f"{at:.5f}%{{transform:translateX({x:g}px)}}" for at,x in dict(positions).items())
    styles.append(f"@keyframes kage-{stage}-travel{{{travel}}}")
    styles.append("@media(prefers-reduced-motion:reduce){.kage-actor{animation:none!important;transform:none!important}}")
    top = floor-(116-wolf.bounds(stage)[1])*sc
    return (f'<defs>{"".join(defs)}</defs><style>{"".join(styles)}</style>'
            f'<g class="kage-actor" style="animation:kage-{stage}-travel {duration:g}s linear infinite">{"".join(body)}</g>',top,sc)
