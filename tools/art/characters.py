"""Human characters as a posed 2D puppet, rendered into sprite sheets.

Every human shares one skeleton, so proportions stay consistent across assets.
Frames are 192x256, the feet rest on y=246 and the hips are centred on x=96.
Run: python3 tools/art/characters.py
"""
from __future__ import annotations

import json
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import ASSETS, Canvas, hex_rgb, mix  # noqa: E402

FW, FH = 192, 256
GROUND = 246.0
KEY = (0.62, -0.62, 0.48)
RIM = "#6f93c8"

LOOKS = {
    "elias": dict(skin="#c69478", hair="#2c211e", coat="#2c3d61", pants="#262a36", boots="#1c1715",
                  scarf="#c99a2f", coat_len=18, width=1.12, scale=1.0, hood=True),
    "victor": dict(skin="#b88a72", hair="#97928a", coat="#42444c", pants="#25252b", boots="#171310",
                   hat="#62605a", beard="#aaa69c", coat_len=58, width=1.18, scale=1.0, cane=True),
    "jonah": dict(skin="#c9987d", hair="#3b312c", coat="#d8d1bf", shirt="#8c4a32", pants="#3c3b3a",
                  boots="#231c18", glasses=True, coat_len=56, width=0.9, scale=1.02),
    "okafor": dict(skin="#70473a", hair="#19130f", coat="#e2ddd0", shirt="#5e2c4b", pants="#2b2532",
                   boots="#1d1719", coat_len=50, width=0.92, scale=0.96, bun=True),
    "petra": dict(skin="#c99c82", hair="#7b4b2b", coat="#7b9b93", pants="#5d7a73", boots="#d5d0c6",
                  coat_len=20, width=0.95, scale=0.93, bun=True),
    "child": dict(skin="#d0a187", hair="#35271f", coat="#9db2c9", pants="#8a9fb8", boots="#c9c1b2",
                  coat_len=12, width=0.86, scale=0.62, big_head=True, stripes="#d9dee6"),
}


def fk(base, length, ang):
    return (base[0] + length * math.sin(ang), base[1] + length * math.cos(ang))


def darker(c, f=0.68):
    return hex_rgb(c) * f


def base_pose(**kw):
    p = dict(lean=0.04, head=0.0, bob=0.0, arm_f=(0.05, 0.18), arm_b=(-0.06, 0.16),
             leg_f=(0.05, 0.03), leg_b=(-0.05, 0.03), scarf=0.0, face="neutral", mouth=0.0,
             look_back=False, paper=False, lift=0.0, shards=0.0, alpha=1.0)
    p.update(kw)
    return p


def skeleton(look, pose):
    s = look["scale"]
    thigh, shin, torso = 50 * s, 50 * s, 61 * s
    ankle_h = 7 * s

    def leg(hip, angles):
        hip_a, knee = angles
        k = fk(hip, thigh, hip_a)
        a = fk(k, shin, hip_a - knee)
        return k, a

    probe = (96.0, 0.0)
    _, af = leg(probe, pose["leg_f"])
    _, ab = leg(probe, pose["leg_b"])
    hip_y = GROUND - ankle_h - max(af[1], ab[1]) + pose["bob"] - pose["lift"]
    hip = (96.0, hip_y)
    kf, af = leg(hip, pose["leg_f"])
    kb, ab = leg(hip, pose["leg_b"])
    lean = pose["lean"]
    up = (math.sin(lean), -math.cos(lean))
    chest = (hip[0] + torso * up[0], hip[1] + torso * up[1])
    shoulder = (chest[0] - 1.5 * s, chest[1] + 6 * s)
    head_r = 1.6 if look.get("big_head") else 1.0
    neck = (chest[0] + up[0] * 6 * s, chest[1] + up[1] * 6 * s)
    ha = lean * 0.6 + pose["head"]
    head = (neck[0] + math.sin(ha) * 16 * s * head_r + 1.5 * s, neck[1] - math.cos(ha) * 16 * s * head_r)
    arms = {}
    for key in ("arm_f", "arm_b"):
        sh, el = pose[key]
        elbow = fk(shoulder, 33 * s, sh)
        hand = fk(elbow, 29 * s, sh + el)
        arms[key] = (elbow, hand)
    return dict(hip=hip, chest=chest, shoulder=shoulder, neck=neck, head=head, head_angle=ha,
                leg_f=(kf, af), leg_b=(kb, ab), arms=arms, up=up, s=s, head_r=head_r)


def draw_leg(c, look, sk, key, far):
    s = sk["s"]
    knee, ankle = sk[key]
    hip = sk["hip"]
    col = darker(look["pants"]) if far else hex_rgb(look["pants"])
    c.paint(c.capsule(hip, knee, 10.5 * s * look["width"], 7.6 * s), col, bevel=8 * s, light=KEY, noise=0.08,
            seed=3, rim=None if far else RIM, rim_width=1.2)
    c.paint(c.capsule(knee, ankle, 7.6 * s, 5.6 * s), col, bevel=6 * s, light=KEY, noise=0.08, seed=4,
            rim=None if far else RIM, rim_width=1.2)
    shin_ang = math.atan2(ankle[0] - knee[0], ankle[1] - knee[1])
    tilt = -shin_ang * 0.35
    ca, sa = math.cos(tilt), math.sin(tilt)

    def T(x, y):
        return (ankle[0] + (x * ca - y * sa) * s, ankle[1] + (x * sa + y * ca) * s)

    boot = [T(-6.5, -7), T(4.5, -8), T(8, -1), T(15, 1.5), T(17, 7), T(-7, 7), T(-8, 1)]
    bcol = darker(look["boots"], 0.75) if far else hex_rgb(look["boots"])
    c.paint(c.smooth(boot, 5), bcol, bevel=4 * s, light=KEY, shade=1.0)
    c.paint(c.stroke([T(-6.5, 6.6), T(16, 6.6)], 2.2 * s), "#0b0908")


def draw_arm(c, look, sk, key, far):
    s = sk["s"]
    sh = sk["shoulder"]
    elbow, hand = sk["arms"][key]
    col = darker(look["coat"], 0.66) if far else hex_rgb(look["coat"]) * 1.06
    w = look["width"]
    c.paint(c.capsule(sh, elbow, 8.4 * s * w, 6.3 * s * w), col, bevel=7 * s, light=KEY, noise=0.07, seed=7,
            rim=None if far else RIM, rim_width=1.2)
    wrist = (elbow[0] + (hand[0] - elbow[0]) * 0.8, elbow[1] + (hand[1] - elbow[1]) * 0.8)
    c.paint(c.capsule(elbow, wrist, 6.3 * s * w, 5.0 * s * w), col, bevel=5 * s, light=KEY, noise=0.07, seed=8,
            rim=None if far else RIM, rim_width=1.2)
    skin = darker(look["skin"], 0.7) if far else hex_rgb(look["skin"])
    c.paint(c.capsule(wrist, hand, 3.7 * s, 4.6 * s), skin, bevel=3.5 * s, light=KEY)
    c.paint(c.stroke([(wrist[0] - 3 * s, wrist[1] - 1), (wrist[0] + 3 * s, wrist[1] - 1)], 2.0 * s),
            darker(look["coat"], 0.45))


def draw_torso(c, look, sk):
    s, up, hip, w = sk["s"], sk["up"], sk["hip"], look["width"]
    fwd = (-up[1], up[0])

    def T(f, u):
        return (hip[0] + fwd[0] * f * s * w + up[0] * u * s, hip[1] + fwd[1] * f * s * w + up[1] * u * s)

    low = -look["coat_len"] if look["coat_len"] <= 24 else -6
    body = [T(-13, low), T(-14, 12), T(-16.5, 40), T(-15, 58), T(-7, 68), T(5, 67), T(13.5, 57),
            T(16.5, 40), T(13.5, 16), T(14, low), T(0, low - 2)]
    c.paint(c.smooth(body, 6), look["coat"], bevel=15 * s, light=KEY, shade=0.85, noise=0.09, noise_scale=3.0,
            seed=11, rim=RIM, rim_width=1.6)
    shirt = look.get("shirt")
    if shirt:
        c.paint(c.poly([T(6, 66), T(14, 55), T(11, 24), T(7, 45)]), shirt, bevel=3 * s, light=KEY)
    c.paint(c.stroke([T(9, 60), T(12, 30), T(10.5, low + 3)], 1.3 * s), darker(look["coat"], 0.45))
    c.paint(c.stroke([T(-9, 14), T(3, 12)], 1.4 * s), darker(look["coat"], 0.5))
    stripes = look.get("stripes")
    if stripes:
        for u in (6, 18, 30, 42, 54):
            c.paint(c.stroke([T(-13, u), T(14, u)], 2.4 * s), stripes, alpha=0.6, clip_to_alpha=True)


def draw_skirt(c, look, sk, front):
    """Long coat tails that follow the thighs."""
    if look["coat_len"] <= 24:
        return
    s, hip, w = sk["s"], sk["hip"], look["width"]
    kf, _ = sk["leg_f"]
    kb, _ = sk["leg_b"]
    length = look["coat_len"] * s
    front_x = max(kf[0], kb[0]) + 7 * s
    back_x = min(kf[0], kb[0]) - 8 * s
    bottom = min(hip[1] + length, max(kf[1], kb[1]) + 6 * s)
    pts = [(hip[0] - 13 * s * w, hip[1] - 9 * s), (hip[0] + 13 * s * w, hip[1] - 9 * s),
           (max(hip[0] + 14 * s * w, front_x), bottom - 3), (hip[0] + 2 * s, bottom + 2),
           (min(hip[0] - 16 * s * w, back_x), bottom)]
    if front:
        pts = [(hip[0] - 4 * s, hip[1] - 9 * s), (hip[0] + 13.5 * s * w, hip[1] - 9 * s),
               (max(hip[0] + 14 * s * w, front_x), bottom - 3), (hip[0] + 4 * s, bottom - 1)]
    c.paint(c.poly(pts), look["coat"] if front else darker(look["coat"], 0.8), bevel=9 * s, light=KEY,
            noise=0.09, noise_scale=3.0, seed=13, rim=RIM, rim_width=1.4)


def draw_head(c, look, sk, pose):
    s = sk["s"] * sk["head_r"]
    cx, cy = sk["head"]
    r = sk["head_angle"]
    flip = -1.0 if pose["look_back"] else 1.0
    ca, sa = math.cos(r), math.sin(r)

    def T(x, y):
        x *= flip
        return (cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s)

    skin = look["skin"]
    c.paint(c.capsule((sk["neck"][0], sk["neck"][1] + 3), T(-1, 6), 6.2 * sk["s"], 6.6 * sk["s"]),
            darker(skin, 0.82), bevel=5 * s, light=KEY)
    face = [T(-13, -9), T(-4, -17), T(7, -16), T(13, -9), T(13.6, -2), T(16.6, 4.4), T(13.2, 6.6), T(14.2, 9.6),
            T(12, 12), T(11.6, 16.2), T(3, 18), T(-7, 12), T(-13, 4)]
    c.paint(c.smooth(face, 4), skin, bevel=13 * s, light=KEY, shade=0.7, rim=RIM, rim_width=1.0)
    # ear
    c.paint(c.ellipse(*T(-3.5, 1.5), 3.0 * s, 4.3 * s, r), darker(skin, 0.86), bevel=2.4 * s, light=KEY)
    c.paint(c.ellipse(*T(-3.2, 1.8), 1.2 * s, 2.1 * s, r), darker(skin, 0.62))
    # eye and brow
    face_kind = pose["face"]
    lid = {"neutral": 1.6, "afraid": 2.5, "sad": 1.2, "closed": 0.35}.get(face_kind, 1.6)
    c.paint(c.ellipse(*T(8.8, -2.6), 2.5 * s, lid * s, r), "#d9d2c8")
    c.paint(c.ellipse(*T(9.7, -2.5), 1.25 * s, min(lid, 1.5) * s, r), "#191416")
    brow = {"neutral": (-6.6, -6.8), "afraid": (-8.6, -7.6), "sad": (-7.8, -6.0), "closed": (-6.4, -6.4)}
    y0, y1 = brow.get(face_kind, (-6.6, -6.8))
    c.paint(c.stroke([T(5.5, y1), T(12.3, y0)], 1.5 * s), darker(look["hair"], 0.8))
    # mouth
    m = pose["mouth"]
    if m > 0.05:
        c.paint(c.ellipse(*T(11.6, 10.6), 2.2 * s, (0.5 + 1.8 * m) * s, r), "#3a1d1c")
    else:
        dy = 0.8 if face_kind == "sad" else 0.0
        c.paint(c.stroke([T(8.6, 10.8 + dy), T(13.0, 10.3)], 1.1 * s), "#5d3430")
    if look.get("beard"):
        beard = [T(-6, 4), T(1, 7), T(8, 8), T(13.8, 8.6), T(15, 14), T(12, 21), T(4, 23), T(-3, 18), T(-7, 10)]
        c.paint(c.smooth(beard, 5), look["beard"], bevel=6 * s, light=KEY, noise=0.28, noise_scale=1.0, seed=21)
        c.paint(c.stroke([T(9, 10.4), T(13.6, 10)], 1.2 * s), "#4a3b37")
    # hair
    hair = look["hair"]
    hp = [T(-14, 8), T(-17, -3), T(-14.5, -14), T(-5, -20.5), T(6, -20), T(14.5, -13.5), T(13.5, -8.5),
          T(7, -11.8), T(1.5, -10), T(-2, -5), T(-6.5, -2), T(-7.5, 5), T(-10, 10)]
    if look.get("beard"):
        hp = [T(-13, 7), T(-15.5, -3), T(-12, -11), T(-6, -9), T(-7.5, 5), T(-9, 9)]
    c.paint(c.smooth(hp, 6), hair, bevel=7 * s, light=KEY, shade=1.1, noise=0.22, noise_scale=1.2, seed=17,
            rim=RIM, rim_width=1.0)
    if look.get("bun"):
        c.paint(c.ellipse(*T(-15, -8), 6.5 * s, 6.5 * s), hair, bevel=5 * s, light=KEY, noise=0.2, seed=18,
                rim=RIM)
    if look.get("hat"):
        hat = [T(-16, -7), T(-14, -18), T(-2, -23), T(10, -21), T(15, -13), T(23, -10), T(22, -8.4),
               T(10, -9.6), T(-3, -10)]
        c.paint(c.smooth(hat, 4), look["hat"], bevel=7 * s, light=KEY, noise=0.16, noise_scale=1.0, seed=19,
                rim=RIM)
    if look.get("glasses"):
        for ex, rr in ((8.8, 4.4), (14.8, 2.2)):
            pts = [T(ex + math.cos(i / 20 * math.tau) * rr, -2.6 + math.sin(i / 20 * math.tau) * 4.0)
                   for i in range(21)]
            c.paint(c.stroke(pts, 0.9 * s), "#c9b98f")
        c.paint(c.stroke([T(4.5, -3), T(-3, -1)], 0.9 * s), "#8a7d60")


def draw_scarf(c, look, sk, pose):
    col = look.get("scarf")
    if not col:
        return
    s = sk["s"]
    nx, ny = sk["neck"]
    sway = pose["scarf"]
    tail = [(nx - 7 * s, ny + 1), (nx - 15 * s - sway * 0.5, ny + 16 * s), (nx - 18 * s - sway, ny + 34 * s),
            (nx - 17 * s - sway * 1.6, ny + 48 * s)]
    c.paint(c.stroke(tail, 8.5 * s), darker(col, 0.78), bevel=4 * s, light=KEY, noise=0.12, seed=23, rim=RIM)
    for k in (-3, 0, 3):
        end = tail[-1]
        c.paint(c.stroke([(end[0] + k * s, end[1]), (end[0] + k * s - sway * 0.3, end[1] + 6 * s)], 1.3 * s),
                darker(col, 0.62))
    wrap = [(nx - 10 * s, ny - 2 * s), (nx - 2 * s, ny - 6 * s), (nx + 9 * s, ny - 2 * s), (nx + 11 * s, ny + 5 * s),
            (nx + 1 * s, ny + 8 * s), (nx - 9 * s, ny + 6 * s)]
    c.paint(c.smooth(wrap, 6), col, bevel=6 * s, light=KEY, shade=1.0, noise=0.12, noise_scale=1.4, seed=24)
    c.paint(c.stroke([(nx - 8 * s, ny + 2 * s), (nx + 8 * s, ny + 2.5 * s)], 1.2 * s), darker(col, 0.66))


def draw_hood(c, look, sk):
    if not look.get("hood"):
        return
    s = sk["s"]
    nx, ny = sk["neck"]
    hood = [(nx - 3 * s, ny - 1), (nx - 15 * s, ny + 2), (nx - 20 * s, ny + 15 * s), (nx - 13 * s, ny + 20 * s),
            (nx - 4 * s, ny + 8 * s)]
    c.paint(c.smooth(hood, 6), darker(look["coat"], 0.86), bevel=8 * s, light=KEY, noise=0.09, seed=25,
            rim=RIM, rim_width=1.4)


def render_human(name, pose):
    look = LOOKS[name]
    c = Canvas(FW, FH, ss=3)
    sk = skeleton(look, pose)
    draw_arm(c, look, sk, "arm_b", True)
    draw_leg(c, look, sk, "leg_b", True)
    draw_skirt(c, look, sk, False)
    draw_hood(c, look, sk)
    draw_torso(c, look, sk)
    draw_leg(c, look, sk, "leg_f", False)
    draw_skirt(c, look, sk, True)
    draw_head(c, look, sk, pose)
    draw_scarf(c, look, sk, pose)
    if pose["paper"]:
        hx, hy = sk["arms"]["arm_f"][1]
        sheet = [(hx - 6, hy - 22), (hx + 14, hy - 18), (hx + 9, hy + 6), (hx - 11, hy + 2)]
        c.paint(c.poly(sheet), "#d8cfb6", bevel=2, light=KEY, noise=0.08, seed=31)
        for i in range(5):
            y = hy - 15 + i * 4.2
            c.paint(c.stroke([(hx - 5 + i * -0.6, y), (hx + 9 - i * 0.6, y + 2.6)], 0.9), "#6a6052")
    if look.get("cane"):
        hx, hy = sk["arms"]["arm_f"][1]
        tip = (hx + 8, GROUND - 1)
        c.paint(c.stroke([(hx - 1, hy - 3), tip], 3.2), "#3b2a1d", bevel=1.6, light=KEY)
        c.paint(c.stroke([(hx - 7, hy - 4), (hx + 2, hy - 3)], 4.0), "#4d3826", bevel=2, light=KEY)
    draw_arm(c, look, sk, "arm_f", False)
    if pose["shards"] > 0:
        import random
        rnd = random.Random(int(pose["shards"] * 100))
        for _ in range(int(6 + pose["shards"] * 34)):
            x = sk["hip"][0] + rnd.uniform(-40, 40)
            y = sk["hip"][1] + rnd.uniform(-80, 70)
            sz = rnd.uniform(2, 4 + 9 * pose["shards"])
            ang = rnd.uniform(-0.5, 0.5)
            pts = [(x, y - sz), (x + sz * 0.35 + ang * sz, y), (x, y + sz * 0.8), (x - sz * 0.35, y)]
            c.paint(c.poly(pts), mix("#7b6fd0", "#bfefff", rnd.random()), bevel=2, light=KEY, alpha=0.92)
    c.outline(width=0.9)
    img = c.image()
    if pose["alpha"] < 1.0:
        a = img.getchannel("A").point(lambda v: int(v * pose["alpha"]))
        img.putalpha(a)
    return img


# ---------------------------------------------------------------- animations
def anim_idle(n=6, amp=1.0, **kw):
    frames = []
    for i in range(n):
        p = i / n * math.tau
        b = math.sin(p)
        frames.append(base_pose(bob=b * 0.9 * amp, lean=0.04 + 0.012 * b, arm_f=(0.05 + 0.02 * b, 0.18),
                                arm_b=(-0.06 - 0.015 * b, 0.16), scarf=1.2 * math.sin(p + 0.8), **kw))
    return frames


def anim_walk(n=8, stride=0.43, lean=0.08, arm=0.36, **kw):
    frames = []
    for i in range(n):
        p = i / n * math.tau

        def leg(q):
            return (stride * math.sin(q), 0.06 + 0.95 * max(0.0, math.cos(q)) ** 1.6)

        frames.append(base_pose(lean=lean, leg_f=leg(p), leg_b=leg(p + math.pi),
                                bob=-1.6 * abs(math.cos(p)),
                                arm_f=(-arm * math.sin(p), 0.28 + 0.2 * max(0, -math.sin(p))),
                                arm_b=(arm * math.sin(p), 0.28 + 0.2 * max(0, math.sin(p))),
                                scarf=3.0 + 2.0 * math.sin(2 * p), **kw))
    return frames


def anim_run(n=8, **kw):
    frames = []
    for i in range(n):
        p = i / n * math.tau

        def leg(q):
            return (0.12 + 0.78 * math.sin(q), 0.35 + 1.55 * max(0.0, math.cos(q)) ** 1.3)

        frames.append(base_pose(lean=0.3, head=-0.12, leg_f=leg(p), leg_b=leg(p + math.pi),
                                bob=-7.0 * max(0.0, -math.cos(2 * p)),
                                arm_f=(-0.95 * math.sin(p), 1.5), arm_b=(0.95 * math.sin(p), 1.5),
                                scarf=12.0 + 4.0 * math.sin(2 * p), face="afraid", mouth=0.35, **kw))
    return frames


def crouch_pose(p=0.0, moving=False):
    swing = 0.34 if moving else 0.0

    def leg(q, base_hip, base_knee):
        return (base_hip + swing * math.sin(q), base_knee + (0.35 * max(0, math.cos(q)) if moving else 0))

    b = math.sin(p)
    return base_pose(lean=0.62 + 0.012 * b, head=-0.38, bob=0.8 * b,
                     leg_f=leg(p, 1.18, 2.14), leg_b=leg(p + math.pi, 0.62, 1.98),
                     arm_f=(0.55 + (0.2 * math.sin(p + math.pi) if moving else 0.02 * b), 0.95),
                     arm_b=(0.3 + (0.2 * math.sin(p) if moving else 0.0), 0.8),
                     scarf=2.0 + (2.0 * math.sin(2 * p) if moving else 0), face="afraid")


def elias_animations():
    a = {}
    a["idle"] = (anim_idle(6), 6, True)
    a["walk"] = (anim_walk(8), 10, True)
    a["run"] = (anim_run(8), 14, True)
    a["crouch_idle"] = ([crouch_pose(i / 4 * math.tau) for i in range(4)], 4, True)
    a["crouch_walk"] = ([crouch_pose(i / 6 * math.tau, True) for i in range(6)], 8, True)
    a["look"] = ([base_pose(head=0.0), base_pose(head=-0.28), base_pose(head=-0.12),
                  base_pose(head=-0.05, look_back=True, lean=0.0), base_pose(head=0.05, look_back=True, lean=0.0),
                  base_pose(head=0.24, face="sad")], 3, False)
    a["interact"] = ([base_pose(arm_f=(0.35, 0.5), lean=0.07), base_pose(arm_f=(0.9, 0.55), lean=0.12),
                      base_pose(arm_f=(1.35, 0.2), lean=0.18), base_pose(arm_f=(1.3, 0.32), lean=0.18),
                      base_pose(arm_f=(0.6, 0.45), lean=0.09)], 10, False)
    a["open_door"] = ([base_pose(arm_f=(0.7, 0.8), arm_b=(0.3, 0.6), lean=0.08),
                       base_pose(arm_f=(1.25, 0.45), arm_b=(0.9, 0.7), lean=0.16, leg_f=(0.25, 0.3)),
                       base_pose(arm_f=(1.45, 0.15), arm_b=(1.2, 0.4), lean=0.24, leg_f=(0.42, 0.35),
                                 leg_b=(-0.22, 0.1)),
                       base_pose(arm_f=(1.5, 0.1), arm_b=(1.3, 0.3), lean=0.3, leg_f=(0.5, 0.4),
                                 leg_b=(-0.3, 0.12)),
                       base_pose(arm_f=(1.0, 0.4), arm_b=(0.6, 0.5), lean=0.2, leg_f=(0.3, 0.2),
                                 leg_b=(-0.12, 0.08)),
                       base_pose(lean=0.08)], 9, False)
    a["read"] = ([base_pose(head=0.34 + 0.02 * i, arm_f=(0.42, 1.55 + 0.03 * (i % 2)), arm_b=(0.5, 1.4),
                            paper=True, face="neutral") for i in range(4)], 3, True)
    a["hurt"] = ([base_pose(lean=-0.18, head=-0.2, arm_f=(1.0, 1.3), arm_b=(0.5, 1.5), face="closed", mouth=0.8,
                            leg_b=(-0.35, 0.2)),
                  base_pose(lean=-0.3, head=-0.34, arm_f=(1.5, 1.4), arm_b=(0.9, 1.6), face="closed", mouth=0.6,
                            leg_b=(-0.45, 0.35), leg_f=(0.3, 0.45)),
                  base_pose(lean=-0.1, head=0.2, arm_f=(0.5, 0.8), arm_b=(0.3, 0.9), face="sad")], 8, False)
    taken = []
    for i in range(6):
        t = i / 5
        taken.append(base_pose(lean=-0.1 - 0.35 * t, head=-0.2 - 0.4 * t, lift=26 * t,
                               arm_f=(0.5 + 1.4 * t, 0.5), arm_b=(-0.2 - 1.3 * t, 0.3),
                               leg_f=(0.12 * t, 0.3 * t), leg_b=(-0.2 * t, 0.5 * t), scarf=-10 * t,
                               face="closed" if t > 0.5 else "afraid", mouth=0.5 * (1 - t),
                               shards=0.1 + t * 0.9, alpha=1.0 - 0.55 * max(0.0, t - 0.55) / 0.45))
    a["taken"] = (taken, 5, False)
    return a


def victor_animations():
    return {
        "idle": (anim_idle(4, 0.7, face="sad"), 3, True),
        "walk": (anim_walk(8, stride=0.26, lean=0.18, arm=0.14, face="sad"), 6, True),
        "talk": ([base_pose(mouth=m, arm_b=(a, 0.9), face="sad", head=h)
                  for m, a, h in ((0.0, 0.1, 0.0), (0.6, 0.35, 0.05), (0.25, 0.5, 0.02), (0.8, 0.25, -0.03))],
                 5, True),
    }


ANIMS = {
    "elias": elias_animations,
    "victor": victor_animations,
    "jonah": lambda: {"idle": (anim_idle(4, 0.6, face="sad"), 3, True),
                      "walk": (anim_walk(8, stride=0.34, lean=0.1, arm=0.25), 8, True)},
    "okafor": lambda: {"idle": (anim_idle(4, 0.6), 3, True)},
    "petra": lambda: {"idle": (anim_idle(4, 0.6), 3, True)},
    "child": lambda: {"idle": (anim_idle(4, 0.8), 4, True),
                      "run": (anim_walk(6, stride=0.6, lean=0.2, arm=0.7), 11, True)},
}


def sprite_frames_tres(name, anims, columns, fw, fh, path):
    """Write a Godot 4 SpriteFrames resource that slices the sheet."""
    subs = []
    blocks = []
    for row, (anim, (frames, fps, loop)) in enumerate(anims.items()):
        entries = []
        for col in range(len(frames)):
            sid = f"a_{anim}_{col}"
            subs.append(f'[sub_resource type="AtlasTexture" id="{sid}"]\natlas = ExtResource("1")\n'
                        f"region = Rect2({col * fw}, {row * fh}, {fw}, {fh})\n")
            entries.append('{\n"duration": 1.0,\n"texture": SubResource("%s")\n}' % sid)
        blocks.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n"speed": %.1f\n}'
                      % (", ".join(entries), "true" if loop else "false", anim, fps))
    text = (f'[gd_resource type="SpriteFrames" load_steps={len(subs) + 2} format=3]\n\n'
            f'[ext_resource type="Texture2D" path="res://assets/characters/{name}.png" id="1"]\n\n'
            + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(blocks) + "]\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def build(names):
    out = os.path.join(ASSETS, "characters")
    os.makedirs(out, exist_ok=True)
    meta = {}
    for name in names:
        anims = ANIMS[name]()
        columns = max(len(v[0]) for v in anims.values())
        sheet = Image.new("RGBA", (columns * FW, len(anims) * FH), (0, 0, 0, 0))
        for row, (anim, (frames, _fps, _loop)) in enumerate(anims.items()):
            for col, pose in enumerate(frames):
                sheet.paste(render_human(name, pose), (col * FW, row * FH))
        sheet.save(os.path.join(out, f"{name}.png"), optimize=True)
        sprite_frames_tres(name, anims, columns, FW, FH, os.path.join(out, f"{name}_frames.tres"))
        meta[name] = {"frame": [FW, FH], "feet": [96, int(GROUND)],
                      "animations": {k: {"row": i, "frames": len(v[0]), "fps": v[1], "loop": v[2]}
                                     for i, (k, v) in enumerate(anims.items())}}
        print(name, sheet.size)
    path = os.path.join(out, "sheets.json")
    old = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
    old.update(meta)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(old, f, indent=1)


if __name__ == "__main__":
    build(sys.argv[1:] or list(ANIMS))
