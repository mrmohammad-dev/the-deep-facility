"""The one below: a tall, pale lattice body around the shape a child imagines.

Frames are 400x384, feet rest on y=372, facing right.
Run: python3 tools/art/creature.py
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from characters import sprite_frames_tres  # noqa: E402
from paint import ASSETS, Canvas, mix  # noqa: E402

FW, FH = 400, 384
GROUND = 372.0
KEY = (0.55, -0.7, 0.45)
BONE = "#cfcbc6"
BONE_FAR = "#8d8a93"
CRYSTAL = "#7b6fd0"
GLOW = "#a8ecff"
RIM = "#8f7fe6"


def fk(base, length, ang):
    return (base[0] + length * math.sin(ang), base[1] + length * math.cos(ang))


def pose(**kw):
    p = dict(lean=0.16, head=0.0, tilt=0.35, bob=0.0, arm_f=(0.08, 0.1), arm_b=(-0.05, 0.14),
             leg_f=(0.1, 0.12), leg_b=(-0.12, 0.12), fingers=0.3, jaw=0.0, eyes=1.0, pulse=0.0, alpha=1.0,
             seed=5)
    p.update(kw)
    return p


def crystal(c, base, ang, length, width, far=False, rnd=None):
    d = (math.sin(ang), -math.cos(ang))
    n = (-d[1], d[0])
    tip = (base[0] + d[0] * length, base[1] + d[1] * length)
    mid = (base[0] + d[0] * length * 0.35, base[1] + d[1] * length * 0.35)
    a = (mid[0] + n[0] * width, mid[1] + n[1] * width)
    b = (mid[0] - n[0] * width, mid[1] - n[1] * width)
    base_col = mix(CRYSTAL, "#2d2660", 0.45 if far else 0.0)
    c.paint(c.poly([base, a, tip, mid]), base_col, bevel=2.5, light=KEY, shade=1.3)
    c.paint(c.poly([base, mid, tip, b]), mix(CRYSTAL, "#cfe8ff", 0.12 if far else 0.45), bevel=2.5, light=KEY,
            alpha=0.93)
    c.paint(c.stroke([mid, tip], 1.0), "#e6fbff", alpha=0.5 if far else 0.85)


def limb(c, pts, radii, color, seed, rim=None):
    for i in range(len(pts) - 1):
        c.paint(c.capsule(pts[i], pts[i + 1], radii[i], radii[i + 1]), color, bevel=max(3.0, radii[i]),
                light=KEY, shade=0.95, noise=0.14, noise_scale=2.2, seed=seed + i, rim=rim, rim_width=1.4)
        c.paint(c.ellipse(pts[i + 1][0], pts[i + 1][1], radii[i + 1] * 1.15, radii[i + 1] * 1.15), color,
                bevel=radii[i + 1], light=KEY, noise=0.14, seed=seed + 30 + i)


def hand(c, wrist, ang, color, spread, far=False):
    for k, off in enumerate((-0.55, -0.18, 0.2, 0.62)):
        a = ang + off * spread
        k1 = fk(wrist, 17, a)
        k2 = fk(k1, 19 + (k % 2) * 4, a + 0.28)
        c.paint(c.capsule(wrist, k1, 3.0, 2.2), color, bevel=2, light=KEY)
        c.paint(c.capsule(k1, k2, 2.2, 0.6), color, bevel=1.5, light=KEY)


def render(p):
    c = Canvas(FW, FH, ss=3)
    rnd = random.Random(p["seed"])
    thigh, shin = 86.0, 92.0

    def leg_points(hip, angles):
        h, k = angles
        knee = fk(hip, thigh, h)
        ankle = fk(knee, shin, h - k)
        return knee, ankle

    _, a1 = leg_points((0, 0), p["leg_f"])
    _, a2 = leg_points((0, 0), p["leg_b"])
    hip = (168.0, GROUND - 8 - max(a1[1], a2[1]) + p["bob"])
    lean = p["lean"]
    up = (math.sin(lean), -math.cos(lean))
    chest = (hip[0] + up[0] * 74, hip[1] + up[1] * 74)
    mid = (hip[0] + up[0] * 34, hip[1] + up[1] * 34)
    shoulder = (chest[0] + up[0] * 2, chest[1] + up[1] * 2)
    neck = (chest[0] + up[0] * 16 + 5, chest[1] + up[1] * 16)
    head_ang = lean + p["head"]
    head = (neck[0] + math.sin(head_ang) * 19 + 5, neck[1] - math.cos(head_ang) * 19)

    # soft aura behind the whole body
    c.glow(chest[0], chest[1] + 20, 105, "#5a4bb4", 0.20 + 0.08 * p["pulse"], 1.8)

    def arm_points(sh, angles):
        a, e = angles
        elbow = fk(sh, 74, a)
        wrist = fk(elbow, 78, a + e)
        return elbow, wrist

    # far arm and leg
    eb, wb = arm_points((shoulder[0] - 4, shoulder[1]), p["arm_b"])
    limb(c, [(shoulder[0] - 4, shoulder[1]), eb, wb], [8.5, 5.5, 4.0], BONE_FAR, 40)
    hand(c, wb, p["arm_b"][0] + p["arm_b"][1], BONE_FAR, p["fingers"], True)
    kb, ab = leg_points(hip, p["leg_b"])
    limb(c, [hip, kb, ab], [11, 6.5, 4.5], BONE_FAR, 50)
    c.paint(c.smooth([(ab[0] - 7, ab[1] - 2), (ab[0] + 8, ab[1] - 3), (ab[0] + 26, ab[1] + 7),
                      (ab[0] - 6, ab[1] + 8)], 5), BONE_FAR, bevel=5, light=KEY)

    # back crystals (behind torso)
    spikes = [(0.95, -1.05, 74, 10), (0.82, -0.72, 98, 13), (0.66, -1.25, 58, 8), (0.55, -0.55, 66, 9),
              (0.38, -1.5, 40, 7)]
    for i, (t, ang, ln, w) in enumerate(spikes):
        base = (hip[0] + up[0] * 74 * t - 13, hip[1] + up[1] * 74 * t + 2)
        jitter = rnd.uniform(-0.06, 0.06)
        crystal(c, base, ang + lean + jitter, ln * (1 + 0.06 * p["pulse"]), w, far=(i % 2 == 0))

    # torso: ribbed ribcage tapering to a very narrow waist
    fwd = (-up[1], up[0])

    def T(f, u):
        return (hip[0] + fwd[0] * f + up[0] * u, hip[1] + fwd[1] * f + up[1] * u)

    torso = [T(-9, -6), T(-7, 16), T(-10, 30), T(-20, 52), T(-23, 72), T(-10, 90), T(6, 88), T(19, 74),
             T(22, 56), T(12, 40), T(6, 26), T(8, 8), T(9, -6), T(0, -11)]
    c.paint(c.smooth(torso, 6), BONE, bevel=16, light=KEY, shade=1.0, noise=0.16, noise_scale=2.6, seed=61,
            rim=RIM, rim_width=2.2)
    for i in range(5):
        u = 44 + i * 9
        c.paint(c.stroke([T(-10, u + 5), T(5, u), T(18, u + 6)], 2.0), "#6a647c", alpha=0.62, clip_to_alpha=True)
    for i in range(7):
        c.paint(c.ellipse(*T(-13 + i * 0.5, 8 + i * 11), 3.4, 3.0), "#e6e2dc", bevel=2.4, light=KEY, alpha=0.7)
    c.glow(*T(2, 60), 26, GLOW, 0.34 + 0.22 * p["pulse"], 1.4)
    c.paint(c.smooth([T(3, 52), T(8, 61), T(3, 72), T(-2, 62)], 6), "#e9fdff", alpha=0.55 + 0.3 * p["pulse"])

    # near leg
    kf, af = leg_points(hip, p["leg_f"])
    limb(c, [hip, kf, af], [12, 7.0, 5.0], BONE, 70, rim=RIM)
    c.paint(c.smooth([(af[0] - 8, af[1] - 2), (af[0] + 9, af[1] - 4), (af[0] + 30, af[1] + 8),
                      (af[0] - 7, af[1] + 9)], 5), BONE, bevel=6, light=KEY, noise=0.14, seed=75)
    for k in (18, 24, 30):
        c.paint(c.capsule((af[0] + k - 6, af[1] + 6), (af[0] + k + 4, af[1] + 9), 1.8, 0.5), "#b9b5ae")
    crystal(c, (kf[0] - 3, kf[1]), -1.9 + p["leg_f"][0], 24, 4)

    # neck and head
    limb(c, [(chest[0] + up[0] * 10 + 2, chest[1] + up[1] * 10), neck, (head[0] - 4, head[1] + 8)],
         [8, 5.5, 6], BONE, 80, rim=RIM)
    r = head_ang + p["tilt"]
    ca, sa = math.cos(r), math.sin(r)

    def H(x, y):
        return (head[0] + x * ca - y * sa, head[1] + x * sa + y * ca)

    skull = [H(-18, -4), H(-12, -22), H(4, -26), H(18, -16), H(21, 0), H(17, 12), H(9, 23 + 9 * p["jaw"]),
             H(0, 20 + 7 * p["jaw"]), H(-12, 8)]
    c.paint(c.smooth(skull, 7), BONE, bevel=19, light=KEY, shade=0.95, noise=0.12, noise_scale=2.0, seed=91,
            rim=RIM, rim_width=2.0)
    # hollow, slanted sockets with a cold pin of light deep inside
    for ex, ey, rx, ry, slant in ((4.5, -2.0, 4.6, 7.4, -0.28), (16.0, -1.0, 3.1, 6.0, -0.2)):
        c.soft(c.ellipse(*H(ex, ey), rx * 1.5, ry * 1.3, r + slant), "#4c4266", 2.4, alpha=0.75, clip_to_alpha=True)
        c.paint(c.ellipse(*H(ex, ey), rx, ry, r + slant), "#0b0910")
        c.glow(*H(ex + 0.6, ey + 0.8), rx * 1.5, GLOW, 0.5 * p["eyes"], 2.2)
        c.paint(c.ellipse(*H(ex + 0.6, ey + 0.8), 1.15 * p["eyes"], 1.15 * p["eyes"]), "#f2ffff")
    c.paint(c.stroke([H(5, 12.5), H(10, 13.5), H(15, 11.5)], 0.9), "#54485f", alpha=0.7)
    c.paint(c.stroke([H(-2, -22), H(3, -15), H(0, -9), H(4, -6)], 0.8), "#6c5fb8", alpha=0.75)
    if p["jaw"] > 0.05:
        c.paint(c.smooth([H(4, 12), H(17, 11), H(10, 14 + 9 * p["jaw"]), H(3, 14 + 5 * p["jaw"])], 5), "#1b1524")
    crystal(c, H(-8, -20), -0.55 + lean, 30, 5)
    crystal(c, H(-15, -10), -1.1 + lean, 22, 4)
    crystal(c, H(2, -24), -0.1 + lean, 18, 3.5)

    # near arm
    ef, wf = arm_points((shoulder[0] + 3, shoulder[1] + 3), p["arm_f"])
    limb(c, [(shoulder[0] + 3, shoulder[1] + 3), ef, wf], [10, 6.0, 4.4], BONE, 100, rim=RIM)
    crystal(c, (ef[0] - 2, ef[1]), -2.0 + p["arm_f"][0], 34, 5)
    hand(c, wf, p["arm_f"][0] + p["arm_f"][1], BONE, p["fingers"])

    veins = random.Random(11)
    for x0, y0, x1, y1 in ((chest[0], chest[1], mid[0], mid[1]), (mid[0], mid[1], hip[0], hip[1]),
                           (hip[0], hip[1], kf[0], kf[1]), (kf[0], kf[1], af[0], af[1]),
                           (shoulder[0], shoulder[1], ef[0], ef[1]), (ef[0], ef[1], wf[0], wf[1])):
        pts = []
        for i in range(6):
            t = i / 5
            pts.append((x0 + (x1 - x0) * t + veins.uniform(-3.5, 3.5), y0 + (y1 - y0) * t + veins.uniform(-3, 3)))
        c.paint(c.stroke(pts, 0.8), "#6a5bc0", alpha=0.55, clip_to_alpha=True)
    c.outline("#0a0712", width=1.0, alpha=0.7)
    img = c.image()
    if p["alpha"] < 1.0:
        a = img.getchannel("A").point(lambda v: int(v * p["alpha"]))
        img.putalpha(a)
    return img


def animations():
    a = {}
    idle = []
    for i in range(6):
        t = i / 6 * math.tau
        idle.append(pose(bob=1.6 * math.sin(t), pulse=0.5 + 0.5 * math.sin(t), tilt=0.35 + 0.05 * math.sin(t),
                         arm_f=(0.08 + 0.03 * math.sin(t), 0.1), fingers=0.3 + 0.1 * math.sin(2 * t)))
    a["idle"] = (idle, 4, True)

    def gait(n, stride, knee_amp, lean, arm, speed_tilt, reach=0.0):
        frames = []
        for i in range(n):
            q = i / n * math.tau

            def leg(u):
                return (stride * math.sin(u), 0.1 + knee_amp * max(0.0, math.cos(u)) ** 1.5)

            frames.append(pose(lean=lean, leg_f=leg(q), leg_b=leg(q + math.pi), bob=-4 * abs(math.cos(q)),
                               arm_f=(-arm * math.sin(q) + reach, 0.2), arm_b=(arm * math.sin(q) + reach * 0.8, 0.25),
                               tilt=speed_tilt, pulse=0.5 + 0.5 * math.sin(q), head=-lean * 0.7))
        return frames

    a["walk"] = (gait(8, 0.32, 0.7, 0.3, 0.2, 0.3), 6, True)
    a["chase"] = (gait(8, 0.66, 1.3, 0.78, 0.55, -0.1, 0.55), 13, True)
    search = []
    for i, (lean, head, tilt, arm) in enumerate(((0.2, 0.0, 0.3, 0.1), (0.45, 0.1, 0.6, 0.3), (0.72, -0.2, 0.9, 0.5),
                                                  (0.74, -0.35, -0.4, 0.55), (0.55, -0.2, -0.6, 0.4),
                                                  (0.25, 0.0, 0.1, 0.15))):
        search.append(pose(lean=lean, head=head, tilt=tilt, arm_f=(arm, 0.25), arm_b=(arm * 0.6, 0.3),
                           leg_f=(0.3 + lean * 0.6, lean * 1.3), leg_b=(-0.1 + lean * 0.3, lean * 0.9),
                           pulse=i / 5))
    a["search"] = (search, 3, False)
    reach = []
    for i in range(6):
        t = i / 5
        reach.append(pose(lean=0.2 + 0.4 * t, head=-0.25 * t, tilt=0.35 - 0.5 * t, jaw=t,
                          arm_f=(0.2 + 1.35 * t, 0.1 - 0.05 * t), arm_b=(0.1 + 1.2 * t, 0.2),
                          fingers=0.3 + 1.0 * t, pulse=t, eyes=1.0 + 0.4 * t,
                          leg_f=(0.2 + 0.2 * t, 0.3 * t)))
    a["reach"] = (reach, 9, False)
    still = []
    for i in range(4):
        t = i / 4 * math.tau
        still.append(pose(lean=0.06, head=0.22, tilt=0.55, arm_f=(0.0, 0.05), arm_b=(-0.03, 0.05),
                          eyes=0.55 + 0.15 * math.sin(t), pulse=0.2 + 0.2 * math.sin(t), bob=0.6 * math.sin(t),
                          leg_f=(0.04, 0.04), leg_b=(-0.04, 0.04)))
    a["still"] = (still, 2, True)
    return a


def build():
    out = os.path.join(ASSETS, "characters")
    os.makedirs(out, exist_ok=True)
    anims = animations()
    columns = max(len(v[0]) for v in anims.values())
    sheet = Image.new("RGBA", (columns * FW, len(anims) * FH), (0, 0, 0, 0))
    for row, (name, (frames, _f, _l)) in enumerate(anims.items()):
        for col, p in enumerate(frames):
            sheet.paste(render(p), (col * FW, row * FH))
    sheet.save(os.path.join(out, "creature.png"), optimize=True)
    sprite_frames_tres("creature", anims, columns, FW, FH, os.path.join(out, "creature_frames.tres"))
    meta_path = os.path.join(out, "sheets.json")
    meta = {}
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    meta["creature"] = {"frame": [FW, FH], "feet": [168, int(GROUND)],
                        "animations": {k: {"row": i, "frames": len(v[0]), "fps": v[1], "loop": v[2]}
                                       for i, (k, v) in enumerate(anims.items())}}
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print("creature", sheet.size)


if __name__ == "__main__":
    build()
