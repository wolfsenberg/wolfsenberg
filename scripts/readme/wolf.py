"""Fox-spirit poses, with a shared floor and continuous front-to-profile turns."""
from __future__ import annotations

import math
from functools import lru_cache

from . import fox as F

ACTIONS = ("front", "turn_out", "turn_in", "pivot", "alert", "look", "walk", "trot",
           "sniff", "stretch", "shake", "howl", "settle", "curl", "wake")
FRAMES = 24
STRIDE = {"walk": 5, "trot": 8}
STANCE = {"walk": .625, "trot": .5}


def foot(phase: float, stride: float, stance: float) -> tuple[float, float]:
    """A planted stance followed by a low, softly arcing swing."""
    p = phase % 1
    if p < stance:
        return stride * (.5-p/stance), 0
    swing = (p-stance)/(1-stance)
    return stride * (swing-.5), math.sin(math.pi*swing)*3


def _ease(p: float) -> float:
    return .5-.5*math.cos(math.pi*p)


@lru_cache(maxsize=512)
def frame(stage: int, action: str, phase: int = 0, left: bool = False) -> dict:
    if action not in ACTIONS:
        raise ValueError(f"Unknown Kage action: {action}")
    if not 0 <= phase < FRAMES:
        raise ValueError(f"Gait phase must be between 0 and {FRAMES-1}")
    u, fur = F.SIZE[stage], F.COATS[stage]
    p = phase/(FRAMES-1)
    wave = math.sin(math.tau*phase/FRAMES)
    yaw = (0 if action == "front" else _ease(p) if action == "turn_out"
           else 1-_ease(p) if action == "turn_in" else abs(math.cos(math.pi*p)) if action == "pivot" else 1)
    if action == "pivot" and phase in (FRAMES//2-1,FRAMES//2):
        yaw = 0  # Both middle frames face forward, so changing direction never flips the head.
    curl = 1 if action == "curl" else _ease(p) if action == "settle" else 1-_ease(p) if action == "wake" else 0
    bow = math.sin(math.pi*p)**2 if action == "stretch" else 0
    gait = action in STRIDE
    bob = (-.45*math.cos(math.tau*phase/FRAMES*2) if gait else .22*wave)*u
    bx, floor = 70, 116
    spine = floor-(20-11*curl)*u+bob
    chest_y, hip_y = spine+(7*bow-1)*u, spine-2*bow*u
    hx = bx+(21-16*curl+2*bow)*yaw*u
    hy = chest_y-(10-7*curl)*u
    angle = .4*curl
    if action == "sniff":
        lower = math.sin(math.pi*p)**2
        hy += (floor-9*u-hy)*lower
        hx += 3*u*lower
        angle = .4*lower
    elif action == "howl":
        lift = math.sin(math.pi*p)**2
        hx -= 4*u*lift
        hy -= 7*u*lift
        angle = -1.05*lift
    elif action == "look":
        angle = -.1*math.sin(math.pi*p)
    elif action == "shake":
        hx += wave*1.2*u
        hy += math.cos(math.tau*phase/FRAMES*2)*.6*u
    cv = F._Canvas()

    # Broad, individually curved plumes: a fan in front, a trailing bouquet in profile.
    n = F.TAILS[stage]
    front_angles = F._wings(n, 0)
    for i in sorted(range(n), key=lambda j: -abs(front_angles[j]-90)):
        side_angle = (102+92*i/max(1,n-1)) if n > 1 else 155
        angle_tail = front_angles[i]*(1-yaw)+side_angle*yaw
        lag = math.sin(math.tau*phase/FRAMES-i*.55)*(2 if action != "shake" else 5)
        length = (23+stage*4)*u*(1 if i%2 == 0 else .87)*(1-.2*curl)
        angle_tail += lag+curl*30
        bend = (1 if front_angles[i] > 90 else -1)*(1-yaw)+yaw
        F._tail(cv,f"tail{i}",bx-12*yaw*u,spine+4*u,angle_tail,length,
                (4.4+.1*stage)*u,bend,F.TAIL_COATS[stage],stage>=3)

    def leg(front: bool, far: bool):
        spread = (-1 if far else 1)*(3.7 if front else 6.5)*(1-yaw)
        anchor = bx+((12 if front else -11)*yaw+spread-(2 if far else 0)*yaw)*u
        if gait:
            offsets = (0,.5,.75,.25) if action == "walk" else (0,.5,.5,0)
            index = (0 if front else 2)+int(far)
            dx,lift = foot(phase/FRAMES+offsets[index],STRIDE[action]*u,STANCE[action])
        else:
            dx,lift = ((6*bow*u if front else -2*bow*u),0)
        ground = floor-lift-(.8*u if far else 0)
        root_y = chest_y if front else hip_y
        paw_x = anchor+dx
        palette = F.FAR if far else fur
        group = "farleg" if far else "nearleg"
        if curl:
            ground -= 1.5*curl*u
            paw_x -= (4 if front else -4)*curl*u*yaw
        knee_x = anchor+(1.5 if front else 4)*u*yaw+dx*.25
        knee_y = root_y+(8 if front else 6)*u
        hock_x,hock_y = paw_x+(-.5 if front else -3)*u*yaw,ground-4*u
        sock = lambda x,y,t: F.DARK[t] if y > floor-5*u else None
        cv.capsule(group,anchor,root_y,knee_x,knee_y,(2.4 if front else 3.3)*u,palette)
        cv.capsule(group,knee_x,knee_y,hock_x,hock_y,1.65*u,palette,sock)
        cv.capsule(group,hock_x,hock_y,paw_x,ground-1,1.35*u,palette,sock)
        cv.ellipse(group,paw_x+.7*yaw*u,ground-.7,2.6*u,1.2*u,F.DARK)
    leg(False,True)
    leg(True,True)
    leg(False,False)
    leg(True,False)
    # Full haunches, tucked waist and a deep white chest replace the narrow wolf torso.
    cv.capsule("torso",bx-10*yaw*u,hip_y,bx+10*yaw*u,chest_y,8*u,fur)
    cv.ellipse("torso",bx-10*yaw*u,hip_y+3*(1-yaw)*u,(8+3*(1-yaw))*u,(9+2*(1-yaw))*u,fur)
    cv.ellipse("torso",bx+10*yaw*u,chest_y,7.8*u,10*u,fur)
    if curl:
        cv.ellipse("torso",bx,spine,16*u,7*u,fur)
    cv.capsule("neck",bx+12*yaw*u,chest_y-3*u,hx-2*yaw*u,hy+3*u,5.8*u,fur)
    bib = F.WHITE if stage < 4 else F.TAIL_COATS[4]
    cv.poly("ruff",[(hx-6*u,hy+2*u),(hx-9*u,hy+6*u),(hx-5*u,hy+6*u),
                     (hx-2*u,hy+11*u),(hx+2*u,hy+8*u),(hx+5*u,hy+4*u)],bib["mid"])
    if curl>.05:
        # One plume folds over the paws as the muzzle tucks into the sleeping body.
        F._tail(cv,"blanket",bx+13*u, floor-3*u,174,24*u*curl,4*u,1,F.TAIL_COATS[stage],stage>=3)
    if stage == 4:
        F._halo(cv,hx-2*yaw*u,hy-3*u,16*u)

    # Project the same head and cheeks into front, three-quarter and profile views.
    def pt(x,y):
        return hx+u*(x*math.cos(angle)-y*math.sin(angle)),hy+u*(x*math.sin(angle)+y*math.cos(angle))

    head_width = (8.2 if stage == 0 else 7.5)-yaw
    cv.ellipse("head",hx,hy,head_width*u,6*u,fur)
    for sx in (-1,1):
        cheek = sx*(1-yaw)-yaw
        cv.poly("head",[pt(cheek*4,0),pt(cheek*10,4),pt(cheek*5,5),pt(cheek*7,7),pt(0,5)],bib["mid"])
    ear_flick = math.sin(math.pi*p)**6*1.4 if action in ("front","look","alert") else 0
    for far in (True,False):
        side = -1 if far else 1
        ex = side*5.5*(1-yaw)+(-4 if far else -.5)*yaw
        tip = ex+side*2*(1-yaw)-2*yaw-ear_flick*side
        cv.poly("ear",[pt(ex-3,-2),pt(ex+3,-3),pt(tip,-15+curl*5)],fur["hi"] if not far else F.FAR["hi"])
        cv.poly("ear",[pt(ex-1.8,-4),pt(ex+1.7,-4.5),pt(tip,-12+curl*4)],F.DARK["mid"])
    muzzle_x = 9.8*yaw
    cv.poly("muzzle",[pt(-3+5*yaw,1),pt(3+8*yaw,1+1.5*yaw),
                     pt(2+7.8*yaw,4+.5*yaw),pt(3*yaw,5.5),pt(-2+5*yaw,4+1.5*yaw)],bib["hi"])
    closed = curl>.65 or action in ("front","alert","look") and phase in (18,19)
    for far in (True,False):
        if far and yaw>.85:
            continue
        sx = -1 if far else 1
        ex = sx*3.1*(1-yaw)+3*yaw
        if stage>=2:
            cv.poly("face",[pt(ex-2*sx,-2),pt(ex+2.6*sx,-2.7),pt(ex+sx,1)],F.DARK["dk"])
        colour = F.EYE if closed or stage<2 else F.GLINT
        x,y=pt(ex,-.8)
        cv.dots("face",[(round(x),round(y)),(round(x)+sx,round(y)),
                        (round(x)+2*sx,round(y)-(0 if closed else 1))],colour)
        if not closed and stage<2:
            cv.dots("face",[(round(x),round(y)-1)],F.GLINT)
    nx,ny=pt(muzzle_x+(.8 if yaw else 0),3)
    cv.dots("face",[(round(nx),round(ny)),(round(nx)+1,round(ny))],F.EYE)
    if action=="howl":
        cv.poly("face",[pt(6,3),pt(11,2),pt(8,5)],F.EYE)
    if stage>=2:
        # The same brow seal and swept horns remain recognizable from every angle.
        cv.poly("face",[pt(-1,-4),pt(0,-6),pt(1,-4),pt(0,-2)],F.GLINT)
    if stage>=3:
        for sx in (-1,1):
            x=sx*4*(1-yaw)-2*yaw
            cv.poly("crown",[pt(x,-5),pt(x+sx*5*(1-yaw)-5*yaw,-15),pt(x+sx*2,-4)],F.WHITE["mid"])
    pixels = {pos:c for pos,c in cv.draw(floor,"#939393" if stage>=3 else F.OUT).items() if pos[1]<=floor}
    return {(140-x,y):c for (x,y),c in pixels.items()} if left else pixels


@lru_cache(maxsize=None)
def bounds(stage: int) -> tuple[int,int,int,int]:
    # Keep only extrema; a list of every pixel wastes memory on all-form checks.
    extent,top=0,116
    for action in ACTIONS:
        for phase in range(FRAMES):
            pixels=frame(stage,action,phase)
            extent=max(extent,max(abs(x-70) for x,y in pixels))
            top=min(top,min(y for x,y in pixels))
    return 70-extent,top,70+extent,116
