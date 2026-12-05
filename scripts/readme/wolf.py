"""Articulated quadruped poses, on the portrait's shared x=70 / floor=116 anchor."""
from __future__ import annotations

import math
from functools import lru_cache

from . import fox as F

ACTIONS = ("alert", "look", "walk", "trot", "sniff", "stretch", "shake", "howl", "settle", "curl", "wake")
FRAMES = 8
STRIDE = {"walk": 8, "trot": 12}
STANCE = {"walk": .625, "trot": .5}


def foot(phase: float, stride: float, stance: float) -> tuple[float, float]:
    """During stance the planted foot moves backward relative to the moving torso."""
    p = phase % 1
    if p < stance:
        return stride * (.5-p/stance), 0
    swing = (p-stance)/(1-stance)
    return stride * (swing-.5), math.sin(math.pi*swing)*5


@lru_cache(maxsize=None)
def frame(stage: int, action: str, phase: int = 0, left: bool = False) -> dict:
    if action not in ACTIONS:
        raise ValueError(f"Unknown Kage action: {action}")
    if not 0 <= phase < FRAMES:
        raise ValueError("Gait phase must be between 0 and 7")
    u, fur = F.SIZE[stage], F.COATS[stage]
    p = phase/(FRAMES-1)
    wave = math.sin(math.tau*phase/FRAMES)
    curl = 1 if action == "curl" else p if action == "settle" else 1-p if action == "wake" else 0
    bow = math.sin(math.pi*p) if action == "stretch" else 0
    gait = action in STRIDE
    bob = (.65*math.cos(math.tau*phase/4) if gait else .25*wave)*u
    bx, floor = 70, 116
    spine = floor-(22-14*curl)*u+bob
    chest_y = spine+9*bow*u
    hip_y = spine-2*bow*u
    hx = bx+(24-10*curl+3*bow)*u
    hy = chest_y-(8-5*curl)*u
    angle = 0
    if action == "sniff":
        lower = math.sin(math.pi*p)**.5
        hy += (floor-(10+.8*wave)*u-hy)*lower
        hx += 2*u*lower
        angle = .35*lower
    elif action == "howl":
        lift = math.sin(math.pi*p)
        hx -= 5*u*lift
        hy -= 9*lift*u
        angle = -1.05*lift
    elif action == "look":
        hy -= 2*u
        angle = -.15
    elif action == "shake":
        hx += wave*1.7*u
        hy += math.cos(math.tau*phase/4)*u
    cv = F._Canvas()

    # Fur follows the spine; the tail base lags the gait rather than rotating the entire animal.
    tails = F.TAILS[stage]
    tail_wave = wave*(9 if action == "shake" else 4)
    for i in range(tails):
        a = (165+50*i/max(1,tails-1) if tails > 1 else 193)+tail_wave
        if action in ("howl", "alert", "look") and tails > 1:
            a = 112+96*i/max(1,tails-1)+tail_wave
        length = (19 if stage == 0 else 22+stage*3)*u*(1 if i%2 == 0 else .85)
        if curl:
            # Fan folds down around the sleeping body.
            a += curl*20
            length *= 1-.28*curl
        F._tail(cv,f"tail{i}",bx-15*u,spine+2*u,a,length,2.6*u+.4,1,F.TAIL_COATS[stage],stage>=3)

    def leg(front: bool, far: bool):
        anchor = bx+(15 if front else -13)*u
        if gait:
            offsets = (0, .5, .75, .25) if action == "walk" else (0,.5,.5,0)
            index = (0 if front else 2)+int(far)
            dx,lift = foot(phase/FRAMES+offsets[index],STRIDE[action]*u,STANCE[action])
        else:
            dx,lift = ((8*bow*u if front else -2*bow*u),0)
        ground = floor-lift
        root_y = chest_y if front else hip_y
        paw_x = anchor+dx
        root_x = anchor
        palette = F.FAR if far else fur
        group = "farleg" if far else "nearleg"
        if curl > 0:
            ground -= 3*curl*u
            paw_x -= (5 if front else -5)*curl*u
        knee_x = anchor+(2 if front else 5)*u+dx*.3
        knee_y = root_y+(8 if front else 6)*u
        hock_x = paw_x+(-1 if front else -5)*u
        hock_y = ground-4*u
        radius = (1.35 if far else 1.7)*u
        cv.capsule(group,root_x,root_y,knee_x,knee_y,radius,palette)
        cv.capsule(group,knee_x,knee_y,hock_x,hock_y,radius*.8,palette)
        cv.capsule(group,hock_x,hock_y,paw_x,ground-1,radius*.7,palette)
        cv.ellipse(group,paw_x+1*u,ground-.6,2.6*u,1.1*u,F.DARK)
    leg(False,True)
    leg(True,True)
    cv.capsule("torso",bx-11*u,hip_y,bx+12*u,chest_y,7.5*u,fur)
    cv.ellipse("torso",bx-12*u,hip_y,8*u,8*u,fur)
    cv.ellipse("torso",bx+13*u,chest_y,8*u,9*u,fur)
    leg(False,False)
    leg(True,False)
    if curl:
        cv.ellipse("torso",bx,spine,17*u,7*u,fur)
    cv.capsule("neck",bx+16*u,chest_y-3*u,hx-3*u,hy+1*u,5*u,fur)
    cv.poly("ruff",[(hx-3*u,hy+2*u),(hx-11*u,hy+5*u),(hx-3*u,hy+8*u)],F.WHITE["mid"])
    if stage == 4:
        F._halo(cv,hx-2*u,hy-5*u,13*u)

    def pt(x, y):
        return hx+u*(x*math.cos(angle)-y*math.sin(angle)), hy+u*(x*math.sin(angle)+y*math.cos(angle))

    cv.ellipse("head",hx,hy,(7 if stage == 0 else 6.2)*u,5.2*u,fur)
    mx,my = pt(6,1.3)
    nx,ny = pt(11,.7)
    cv.capsule("muzzle",mx,my,nx,ny,2.2*u,F.WHITE if stage < 3 else fur)
    # Ears swivel separately; one folds back briefly while listening or shaking.
    ear_flick = 3 if phase in (2,3) and action in ("alert","look","shake") else 0
    for far in (True,False):
        dx = -3 if far else 0
        ear = [pt(-3+dx,-3),pt(2+dx,-4),pt(-1+dx-ear_flick,-12+curl*5)]
        cv.poly("ear",ear,F.FAR["hi"] if far else fur["hi"])
        cv.poly("ear",[pt(-2+dx,-4),pt(.6+dx,-4.5),pt(-1+dx-ear_flick,-9+curl*4)],F.DARK["mid"])
    ex,ey = pt(3,-1)
    ex,ey = round(ex),round(ey)
    closed = curl > .65 or (action in ("alert","look") and phase == 5)
    if stage >= 2:
        cv.poly("face",[pt(0,-2),pt(6,-3),pt(4,1)],F.DARK["dk"])
    eye = F.GLINT if stage >= 2 and not closed else F.EYE
    cv.dots("face",[(ex,ey),(ex+1,ey),(ex+2,ey-1 if not closed else ey)],eye)
    if stage < 2 and not closed:
        cv.dots("face",[(ex,ey-1)],F.GLINT)
    cv.dots("face",[(round(nx+u),round(ny))],F.EYE)
    if action == "howl":
        cv.poly("face",[pt(6,2),pt(11,1),pt(9,4)],F.EYE)
    if stage >= 3:
        cv.poly("crown",[pt(-3,-4),pt(-7,-13),pt(0,-5)],F.WHITE["mid"])
        for j in range(3):
            x,y=pt(-3,-2+j*2)
            cv.dots("face",[(round(x),round(y))],F.GLINT)
    pixels = {p:c for p,c in cv.draw(floor,"#939393" if stage>=3 else F.OUT).items() if p[1] <= floor}
    return {(140-x,y):c for (x,y),c in pixels.items()} if left else pixels


@lru_cache(maxsize=None)
def bounds(stage: int) -> tuple[int, int, int, int]:
    all_pixels = [p for action in ACTIONS for phase in range(FRAMES) for p in frame(stage,action,phase)]
    extent = max(abs(x-70) for x,y in all_pixels)
    return 70-extent, min(y for x,y in all_pixels), 70+extent, 116
