"""Every prop, door, fixture and destructible dressing piece in the game.

Run: python3 tools/art/props.py
Writes assets/props/<name>.png and assets/props/props.json (sizes).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

import numpy as np
from scipy.spatial import Delaunay

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import ASSETS, Canvas, hex_rgb, mix  # noqa: E402

KEY = (-0.4, -0.75, 0.52)
BOLD = "DejaVuSansCondensed-Bold.ttf"
SERIF = "DejaVuSerif-Bold.ttf"
MONO = "DejaVuSansMono.ttf"
HAND = "TeXGyreChorus-MediumItalic.otf"

PROPS = {}


def prop(name, w, h, outline=True):
    def deco(fn):
        PROPS[name] = (w, h, fn, outline)
        return fn
    return deco


# ------------------------------------------------------------------- helpers
def box(c, x, y, w, h, color, r=3, bevel=4.0, noise=0.14, ns=3.0, seed=0, shade=0.75, alpha=1.0, gradient=None):
    c.paint(c.rect(x, y, w, h, r), color, bevel=bevel, light=KEY, noise=noise, noise_scale=ns, seed=seed,
            shade=shade, alpha=alpha, gradient=gradient)


def shape(c, pts, color, bevel=4.0, noise=0.14, ns=3.0, seed=0, smooth=False, alpha=1.0, shade=0.75):
    m = c.smooth(pts, 6) if smooth else c.poly(pts)
    c.paint(m, color, bevel=bevel, light=KEY, noise=noise, noise_scale=ns, seed=seed, alpha=alpha, shade=shade)


def flat(c, x, y, w, h, color, alpha=1.0, r=0):
    c.paint(c.rect(x, y, w, h, r), color, alpha=alpha)


def shadow(c, cx, y, rx, ry=7, alpha=0.55):
    c.soft(c.ellipse(cx, y, rx, ry), "#000000", 3.5, alpha=alpha)


def label(c, x, y, text, size, color="#d8d2c4", fnt=BOLD, alpha=0.95):
    c.paint(c.text(x, y, text, fnt, size), color, alpha=alpha)


def screw(c, x, y, color="#8b9096"):
    c.paint(c.ellipse(x, y, 2.4, 2.4), color, bevel=2, light=KEY, shade=1.2)


def led(c, x, y, color, r=3.0, glow=14):
    c.glow(x, y, glow, color, 0.45, 1.6)
    c.paint(c.ellipse(x, y, r, r), color)


def stain(c, rnd, x0, y0, x1, y1, n=6, color="#1a120a", alpha=0.35):
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = rnd.uniform(3, 14)
        c.soft(c.ellipse(x, y, r, r * rnd.uniform(0.4, 1.4)), color, 3, alpha=alpha * rnd.random(), clip_to_alpha=True)


def crystal(c, x, y, ang, ln, w, hue=0.0, alpha=1.0):
    d = (math.sin(ang), -math.cos(ang))
    n = (-d[1], d[0])
    tip = (x + d[0] * ln, y + d[1] * ln)
    mid = (x + d[0] * ln * 0.72, y + d[1] * ln * 0.72)
    a = (x + n[0] * w, y + n[1] * w)
    b = (x - n[0] * w, y - n[1] * w)
    a2 = (mid[0] + n[0] * w * 0.85, mid[1] + n[1] * w * 0.85)
    b2 = (mid[0] - n[0] * w * 0.85, mid[1] - n[1] * w * 0.85)
    c.paint(c.poly([a, a2, tip, (x, y)]), mix("#4b3f9a", "#2a4a8a", hue), bevel=5, light=KEY, shade=1.3, alpha=alpha)
    c.paint(c.poly([(x, y), tip, b2, b]), mix("#a99cf6", "#7fb4f2", hue), bevel=5, light=KEY, shade=1.2, alpha=alpha)
    c.paint(c.stroke([(x, y), tip], 1.2), "#eaf9ff", alpha=0.55 * alpha)
    c.paint(c.stroke([a, a2, tip], 0.8), "#cfc8ff", alpha=0.35 * alpha)


def cluster(c, rnd, x, y, n, ln_range, w_range, spread=1.2, glow=90, lean=0.0):
    c.glow(x, y - ln_range[1] * 0.3, glow, "#6a5ae0", 0.33, 1.6)
    shards = []
    for i in range(n):
        ang = lean + (i / max(1, n - 1) - 0.5) * 2 * spread + rnd.uniform(-0.2, 0.2)
        ln = rnd.uniform(*ln_range) * (1.0 - 0.35 * abs(i / max(1, n - 1) - 0.5) * 2)
        shards.append((ang, ln, rnd.uniform(*w_range), x + rnd.uniform(-10, 10)))
    for ang, ln, w, sx in sorted(shards, key=lambda s: -s[1]):
        crystal(c, sx, y, ang, ln, w, rnd.random() * 0.6)


def facets(c, pts, dark, light, rnd, edge="#cfc8ff", edge_alpha=0.28):
    """Paint a Delaunay facet mosaic over whatever is already on the canvas."""
    arr = np.array(pts, float)
    cx, cy = arr[:, 0].mean(), arr[:, 1].mean()
    span = max(np.ptp(arr[:, 0]), np.ptp(arr[:, 1]), 1.0)
    for tri in Delaunay(arr).simplices:
        p = [(float(arr[i, 0]), float(arr[i, 1])) for i in tri]
        mx = sum(q[0] for q in p) / 3 - cx
        my = sum(q[1] for q in p) / 3 - cy
        t = min(1.0, max(0.0, 0.45 - (mx * 0.5 + my * 0.9) / span + rnd.uniform(-0.28, 0.28)))
        c.paint(c.poly(p), mix(dark, light, t), clip_to_alpha=True)
        c.paint(c.stroke(p + [p[0]], 0.7), edge, alpha=edge_alpha, clip_to_alpha=True)


def overlay(c, layer):
    c.over((slice(0, c.H), slice(0, c.W)), layer.rgb, layer.a)


# ------------------------------------------------------------------ exterior
@prop("car", 360, 156)
def car(c):
    shadow(c, 180, 146, 172, 9, 0.6)
    body = [(14, 118), (16, 92), (40, 80), (92, 74), (130, 40), (176, 30), (236, 34), (272, 68), (322, 76), (346, 92),
            (348, 122), (330, 128), (30, 128)]
    shape(c, body, "#26333f", bevel=20, noise=0.06, smooth=False, shade=1.0)
    shape(c, [(108, 74), (137, 46), (176, 38), (184, 74)], "#0d1620", bevel=4, noise=0.02)
    shape(c, [(192, 38), (230, 42), (260, 72), (192, 74)], "#0d1620", bevel=4, noise=0.02)
    c.paint(c.stroke([(122, 66), (146, 46), (168, 42)], 3), "#8fa3bf", alpha=0.25)
    c.paint(c.stroke([(188, 76), (188, 122)], 1.6), "#0a0e12", alpha=0.8)
    flat(c, 196, 88, 16, 4, "#8b9096")
    flat(c, 130, 88, 16, 4, "#8b9096")
    box(c, 336, 92, 12, 14, "#d9d2b4", r=4, bevel=3)
    box(c, 12, 92, 10, 16, "#7a1d1d", r=3, bevel=3)
    for x in (76, 282):
        c.paint(c.ellipse(x, 126, 36, 34), "#0b0b0d", alpha=1.0)
        c.paint(c.ellipse(x, 126, 28, 27), "#18181b", bevel=12, light=KEY, noise=0.2, noise_scale=2)
        c.paint(c.ellipse(x, 126, 14, 14), "#7d848c", bevel=8, light=KEY, shade=1.0)
        c.paint(c.ellipse(x, 126, 4, 4), "#2a2d31")
    shape(c, [(128, 44), (150, 30), (206, 24), (240, 32), (232, 38), (200, 34), (150, 38), (132, 46)], "#dfe8f6",
          bevel=6, smooth=True, noise=0.05)
    shape(c, [(40, 80), (72, 70), (96, 72), (90, 80), (60, 82)], "#d5dfef", bevel=4, smooth=True, noise=0.05)


@prop("sign_condemned", 200, 170)
def sign_condemned(c):
    for x in (36, 156):
        box(c, x, 100, 8, 70, "#4a4f55", r=1, bevel=3)
    box(c, 8, 8, 184, 112, "#c9c2ae", r=4, bevel=5, noise=0.2, ns=4)
    box(c, 8, 8, 184, 24, "#2b3d52", r=4, bevel=3)
    label(c, 100, 20, "CASTELLAN HOLDINGS", 13)
    label(c, 100, 46, "ORRIN DEEP", 19, "#23262b")
    label(c, 100, 64, "RESEARCH FACILITY", 11, "#3a3e45")
    box(c, 30, 76, 140, 26, "#8c2a22", r=2, bevel=2)
    label(c, 100, 89, "CONDEMNED", 17, "#efe6d6")
    for seg in ([(64, 106), (66, 118)], [(64, 112), (74, 106)], [(68, 111), (75, 118)],
                [(80, 118), (80, 106), (90, 118), (90, 106)], [(97, 108), (95, 115), (101, 119), (106, 112), (103, 106),
                                                             (97, 108)],
                [(122, 107), (113, 108), (112, 117), (122, 116)], [(128, 106), (128, 118)], [(137, 106), (129, 112),
                                                                                            (138, 119)]):
        c.paint(c.stroke(seg, 1.6), "#3b3426", alpha=0.85)
    rnd = random.Random(1)
    stain(c, rnd, 14, 30, 186, 118, 12, "#3b2a16", 0.45)
    flat(c, 8, 118, 184, 2, "#000000", 0.3)


@prop("portal", 760, 560, outline=False)
def portal(c):
    shape(c, [(10, 560), (46, 120), (150, 40), (610, 40), (714, 120), (750, 560)], "#4b4f55", bevel=16, noise=0.22,
          ns=14)
    shape(c, [(150, 40), (176, 10), (584, 10), (610, 40)], "#d5dfef", bevel=10, noise=0.08, smooth=False)
    box(c, 170, 108, 420, 452, "#2c2f34", r=4, bevel=10, noise=0.2, ns=8)
    box(c, 196, 132, 368, 428, "#08090b", r=2, bevel=0)
    for y in (100, 220, 360, 470):
        flat(c, 20, y, 148, 2, "#1d1f23", 0.7)
        flat(c, 594, y, 148, 2, "#1d1f23", 0.7)
    box(c, 230, 54, 300, 40, "#3a3e44", r=3, bevel=5)
    label(c, 380, 74, "O R R I N   D E E P", 22, "#b8bcc2")
    for x in (184, 576):
        for y in (140, 280, 420):
            screw(c, x, y)
    rnd = random.Random(2)
    for _ in range(26):
        x = rnd.uniform(40, 720)
        y = rnd.uniform(60, 400)
        c.soft(c.stroke([(x, y), (x + rnd.uniform(-6, 6), y + rnd.uniform(40, 160))], rnd.uniform(2, 7)), "#141518", 4,
               alpha=0.4, clip_to_alpha=True)


@prop("blast_door", 340, 420)
def blast_door(c):
    box(c, 0, 0, 340, 420, "#55595f", r=6, bevel=14, noise=0.18, ns=8)
    box(c, 18, 18, 304, 402, "#1a1c20", r=4, bevel=6)
    for x0 in (22, 171):
        box(c, x0, 22, 147, 398, "#4c5660", r=3, bevel=10, noise=0.2, ns=10, seed=x0)
        for y in (60, 190, 300):
            box(c, x0 + 14, y, 119, 70 if y != 300 else 60, "#404a54", r=4, bevel=6, noise=0.2, seed=y)
        for y in (40, 160, 280, 400):
            screw(c, x0 + 10, y)
            screw(c, x0 + 137, y)
    flat(c, 169, 22, 3, 398, "#0b0c0e")
    for i in range(12):
        x = 24 + i * 26
        c.paint(c.poly([(x, 390), (x + 13, 390), (x + 1, 418), (x - 12, 418)]), "#b88a1e", clip_to_alpha=False)
    c.paint(c.ellipse(170, 210, 46, 46), "#2b2f34", bevel=10, light=KEY)
    c.paint(c.ellipse(170, 210, 30, 30), "#6c747c", bevel=10, light=KEY, shade=1.0)
    for a in range(0, 360, 60):
        t = math.radians(a)
        c.paint(c.capsule((170, 210), (170 + math.cos(t) * 42, 210 + math.sin(t) * 42), 5, 4), "#80878e", bevel=4,
                light=KEY)
    label(c, 96, 100, "01", 30, "#d9d2b4", alpha=0.6)
    rnd = random.Random(3)
    stain(c, rnd, 30, 200, 310, 418, 30, "#5a2e12", 0.6)


@prop("blast_door_open", 340, 420)
def blast_door_open(c):
    box(c, 0, 0, 340, 420, "#55595f", r=6, bevel=14, noise=0.18, ns=8)
    box(c, 18, 18, 304, 402, "#050607", r=4, bevel=0)
    c.glow(170, 330, 140, "#8a5a2a", 0.35, 1.6)
    for x0, w in ((22, 46), (272, 46)):
        box(c, x0, 22, w, 398, "#48515b", r=3, bevel=10, noise=0.2, ns=10, seed=x0)
        for y in (60, 190, 300):
            box(c, x0 + 6, y, w - 12, 70, "#3c454f", r=4, bevel=5)
    for i in range(4):
        x = 24 + i * 14
        c.paint(c.poly([(x, 390), (x + 7, 390), (x - 3, 418), (x - 10, 418)]), "#b88a1e")


@prop("card_reader", 36, 54)
def card_reader(c):
    box(c, 2, 2, 32, 50, "#3d434a", r=5, bevel=5)
    flat(c, 8, 26, 20, 4, "#0b0c0e")
    box(c, 9, 34, 18, 12, "#23272c", r=2, bevel=2)
    led(c, 18, 13, "#64e08a", 3.5, 16)


@prop("lamp_post", 110, 340)
def lamp_post(c):
    shadow(c, 40, 334, 30, 6)
    box(c, 34, 20, 12, 316, "#2b3036", r=2, bevel=5)
    box(c, 28, 318, 24, 20, "#373d44", r=3, bevel=5)
    c.paint(c.stroke([(40, 24), (46, 12), (76, 14)], 8), "#2b3036")
    shape(c, [(64, 10), (98, 12), (104, 30), (58, 28)], "#3b424a", bevel=6)
    flat(c, 62, 28, 40, 6, "#f4e3b0", 0.95)
    c.glow(82, 34, 26, "#ffe8ae", 0.6, 1.4)


@prop("fence", 256, 190, outline=False)
def fence(c):
    for i in range(-10, 26):
        x = i * 14
        c.paint(c.stroke([(x, 36), (x + 154, 190)], 1.1), "#7a828c", alpha=0.55, clip_to_alpha=False)
        c.paint(c.stroke([(x + 154, 36), (x, 190)], 1.1), "#636b75", alpha=0.55)
    for x in (4, 128, 248):
        box(c, x - 3, 24, 8, 166, "#4a5058", r=2, bevel=3)
    flat(c, 0, 34, 256, 4, "#5c636b")
    for x in range(0, 256, 10):
        c.paint(c.stroke([(x, 24), (x + 6, 14), (x + 2, 22), (x + 10, 24)], 1.3), "#8a919a")
    flat(c, 0, 20, 256, 1.6, "#8a919a")


@prop("snow_drift", 340, 76, outline=False)
def snow_drift(c):
    shape(c, [(0, 76), (30, 54), (90, 34), (150, 40), (200, 22), (270, 40), (320, 58), (340, 76)], "#cdd8ea", bevel=26,
          noise=0.06, smooth=False, shade=0.8)
    for x, y in ((80, 50), (190, 40), (260, 56)):
        c.soft(c.ellipse(x, y, 30, 7), "#ffffff", 4, alpha=0.35, clip_to_alpha=True)


# --------------------------------------------------------------------- doors
def door_frame(c, w, h, frame="#2d3136"):
    box(c, 0, 0, w, h, frame, r=3, bevel=6, noise=0.12)
    box(c, 9, 9, w - 18, h - 9, "#0c0d0f", r=1, bevel=0)


@prop("door_metal", 150, 286)
def door_metal(c):
    door_frame(c, 150, 286)
    box(c, 12, 12, 126, 274, "#56636b", r=2, bevel=7, noise=0.18, ns=6)
    box(c, 30, 34, 90, 60, "#1a2228", r=3, bevel=4, noise=0.04)
    c.paint(c.stroke([(36, 82), (64, 42)], 6), "#93a8b8", alpha=0.18)
    flat(c, 44, 34, 3, 60, "#4a555c", 0.9)
    box(c, 24, 232, 102, 42, "#484f55", r=2, bevel=4)
    box(c, 110, 150, 20, 8, "#b9bdc2", r=3, bevel=3)
    screw(c, 30, 240)
    screw(c, 120, 240)
    screw(c, 30, 266)
    screw(c, 120, 266)
    stain(c, random.Random(4), 14, 140, 136, 280, 14, "#3d220f", 0.55)


@prop("door_security", 150, 286)
def door_security(c):
    door_frame(c, 150, 286, "#3a3d42")
    box(c, 12, 12, 126, 274, "#4a4f57", r=2, bevel=7, noise=0.18, ns=6)
    for y in (30, 116, 202):
        box(c, 24, y, 102, 70, "#40454d", r=3, bevel=5)
    for i in range(7):
        x = 14 + i * 22
        c.paint(c.poly([(x, 270), (x + 10, 270), (x + 1, 286), (x - 9, 286)]), "#b88a1e")
    box(c, 108, 140, 20, 10, "#b9bdc2", r=3, bevel=3)


@prop("door_wood", 150, 286)
def door_wood(c):
    door_frame(c, 150, 286, "#41291a")
    box(c, 12, 12, 126, 274, "#5a3b25", r=2, bevel=7, noise=0.3, ns=1.6, seed=5)
    box(c, 28, 30, 94, 96, "#7f8f8c", r=3, bevel=4, noise=0.25, ns=1.2)
    c.paint(c.stroke([(36, 116), (84, 40)], 8), "#e8f2ee", alpha=0.16)
    for y in (142, 214):
        box(c, 28, y, 94, 58, "#4b311f", r=3, bevel=7, noise=0.3, ns=1.6, seed=y)
    c.paint(c.ellipse(116, 136, 7, 7), "#c9a35a", bevel=6, light=KEY, shade=1.3)


@prop("door_lab", 172, 286)
def door_lab(c):
    door_frame(c, 172, 286, "#39474a")
    for x0 in (12, 87):
        box(c, x0, 12, 73, 274, "#8a9a9c", r=2, bevel=6, noise=0.12, ns=8, seed=x0)
        c.paint(c.ellipse(x0 + 36, 70, 22, 22), "#2e3a3e", bevel=5, light=KEY)
        c.paint(c.ellipse(x0 + 36, 70, 17, 17), "#101a1e")
        c.paint(c.stroke([(x0 + 28, 78), (x0 + 42, 60)], 4), "#a9c4cc", alpha=0.25)
        box(c, x0 + 8, 226, 57, 48, "#6b7a7d", r=2, bevel=3)
    flat(c, 85, 12, 3, 274, "#1a2022")
    box(c, 66, 142, 16, 8, "#d5d9dc", r=3, bevel=3)
    box(c, 92, 142, 16, 8, "#d5d9dc", r=3, bevel=3)
    stain(c, random.Random(6), 14, 150, 160, 280, 14, "#3f3a1d", 0.5)


@prop("door_medical", 150, 286)
def door_medical(c):
    door_frame(c, 150, 286, "#5d6b60")
    box(c, 12, 12, 126, 274, "#b8c6b6", r=2, bevel=7, noise=0.14, ns=5)
    box(c, 44, 34, 62, 66, "#1c2a26", r=3, bevel=4)
    c.paint(c.stroke([(50, 92), (78, 42)], 6), "#cfe8de", alpha=0.18)
    box(c, 28, 116, 94, 22, "#e6e1d2", r=2, bevel=3)
    label(c, 75, 127, "PAEDIATRIC", 11, "#2c3d34")
    box(c, 110, 156, 18, 9, "#8b9096", r=3, bevel=3)
    c.paint(c.ellipse(119, 180, 5, 6), "#2a2d2f")
    stain(c, random.Random(7), 14, 160, 136, 280, 18, "#4a3c14", 0.6)


@prop("door_grate", 150, 276)
def door_grate(c):
    box(c, 0, 0, 150, 276, "#3a302a", r=3, bevel=6, noise=0.3)
    box(c, 10, 10, 130, 266, "#070708", r=1, bevel=0)
    c.glow(75, 180, 90, "#7a3b20", 0.3, 1.5)
    for x in range(22, 136, 22):
        box(c, x - 4, 10, 8, 266, "#5b4a3e", r=2, bevel=4, noise=0.35, ns=2, seed=x)
    for y in (46, 140, 232):
        box(c, 10, y, 130, 10, "#54443a", r=2, bevel=4, noise=0.35, ns=2, seed=y)


@prop("door_stairs", 150, 286)
def door_stairs(c):
    door_frame(c, 150, 286, "#343a3f")
    box(c, 12, 12, 126, 274, "#6a6f74", r=2, bevel=7, noise=0.22, ns=6)
    box(c, 36, 40, 78, 30, "#1e2a24", r=2, bevel=2)
    label(c, 75, 55, "STAIRS", 16, "#9fe0b4")
    box(c, 22, 134, 106, 14, "#454a4f", r=3, bevel=5)
    box(c, 52, 128, 16, 26, "#8b9096", r=3, bevel=4)
    for y in (100, 180, 250):
        screw(c, 24, y)
        screw(c, 126, y)


@prop("elevator", 204, 306)
def elevator(c):
    box(c, 0, 0, 204, 306, "#4a4540", r=3, bevel=8, noise=0.16)
    box(c, 64, 6, 76, 26, "#0f1012", r=3, bevel=3)
    label(c, 102, 19, "▼  L4", 14, "#3a3d42")
    for x0 in (16, 102):
        box(c, x0, 40, 86, 266, "#8b8577", r=2, bevel=6, noise=0.16, ns=1.2, seed=x0)
        for x in range(x0 + 14, x0 + 80, 18):
            flat(c, x, 52, 2, 244, "#5f5a50", 0.7)
    flat(c, 100, 40, 4, 266, "#17181a")
    box(c, 190, 146, 12, 34, "#2a2c30", r=2, bevel=3)
    c.paint(c.ellipse(196, 156, 3.4, 3.4), "#2a1414")
    stain(c, random.Random(8), 20, 150, 186, 300, 16, "#2c1c0d", 0.5)


@prop("elevator_lit", 204, 306)
def elevator_lit(c):
    elevator(c)
    label(c, 102, 19, "▼  L4", 14, "#ffcf6a")
    c.glow(102, 19, 34, "#ffb23c", 0.4, 1.5)
    led(c, 196, 156, "#64e08a", 3.4, 14)


@prop("gate", 236, 326)
def gate(c):
    box(c, 0, 0, 20, 326, "#43474d", r=2, bevel=5)
    box(c, 216, 0, 20, 326, "#43474d", r=2, bevel=5)
    box(c, 0, 0, 236, 24, "#3a3e44", r=2, bevel=5)
    for x in range(30, 214, 18):
        box(c, x, 24, 7, 302, "#737b83", r=3, bevel=3.5, noise=0.2, seed=x)
    for y in (70, 190, 292):
        box(c, 18, y, 200, 14, "#565d65", r=3, bevel=5)
    box(c, 58, 116, 120, 52, "#b88a1e", r=3, bevel=4)
    label(c, 118, 132, "AUTHORISED", 14, "#17130a")
    label(c, 118, 152, "PERSONNEL ONLY", 11, "#17130a")
    led(c, 118, 12, "#e0463c", 4, 18)
    stain(c, random.Random(9), 20, 200, 216, 326, 16, "#3d220f", 0.6)


@prop("gate_open", 236, 326)
def gate_open(c):
    box(c, 0, 0, 20, 326, "#43474d", r=2, bevel=5)
    box(c, 216, 0, 20, 326, "#43474d", r=2, bevel=5)
    box(c, 0, 0, 236, 24, "#3a3e44", r=2, bevel=5)
    for x in range(22, 58, 8):
        box(c, x, 24, 5, 302, "#6b737b", r=2, bevel=2.5, noise=0.2, seed=x)
    for y in (70, 190, 292):
        box(c, 18, y, 42, 14, "#565d65", r=3, bevel=5)
    led(c, 118, 12, "#64e08a", 4, 18)


@prop("keypad", 44, 64)
def keypad(c):
    box(c, 2, 2, 40, 60, "#373d44", r=5, bevel=5)
    box(c, 7, 7, 30, 12, "#0c1a12", r=2, bevel=1)
    label(c, 22, 13, "- - - -", 7, "#6fe09a", MONO)
    for j in range(4):
        for i in range(3):
            box(c, 8 + i * 10, 23 + j * 9, 8, 7, "#9aa0a8", r=1.5, bevel=2, noise=0.05)
    led(c, 36, 58, "#e0463c", 1.8, 7)


@prop("hatch_round", 160, 214)
def hatch_round(c):
    box(c, 0, 20, 160, 194, "#2c3033", r=4, bevel=8, noise=0.25)
    c.paint(c.ellipse(80, 108, 70, 92), "#4f585e", bevel=18, light=KEY, noise=0.2, noise_scale=5)
    c.paint(c.ellipse(80, 108, 54, 74), "#434b51", bevel=8, light=KEY, noise=0.2, noise_scale=5, seed=2)
    c.paint(c.ellipse(80, 108, 28, 28), "#20252a", bevel=6, light=KEY)
    for a in range(0, 360, 45):
        t = math.radians(a)
        c.paint(c.capsule((80, 108), (80 + math.cos(t) * 27, 108 + math.sin(t) * 27), 3.4), "#99a1a7", bevel=3,
                light=KEY)
        screw(c, 80 + math.cos(t) * 62, 108 + math.sin(t) * 82)
    c.paint(c.ellipse(80, 108, 8, 8), "#c2c7cc", bevel=6, light=KEY)
    box(c, 36, 2, 88, 16, "#1e2a24", r=2, bevel=2)
    label(c, 80, 10, "POWER  ▶", 10, "#9fe0b4")
    stain(c, random.Random(10), 6, 40, 154, 210, 22, "#4a2a12", 0.6)


@prop("stair_hatch", 196, 100)
def stair_hatch(c):
    shadow(c, 98, 95, 92, 5)
    box(c, 14, 68, 168, 24, "#3a3d43", r=8, bevel=6, noise=0.25)
    c.paint(c.ellipse(98, 68, 86, 17), "#5b626b", bevel=7, light=KEY, noise=0.2, noise_scale=4)
    c.paint(c.ellipse(98, 65, 66, 12), "#484f58", bevel=6, light=KEY, noise=0.25, noise_scale=3)
    c.paint(c.stroke([(98 + math.cos(t / 24 * math.tau) * 26, 56 + math.sin(t / 24 * math.tau) * 7)
                      for t in range(25)], 4.5), "#9aa1a9")
    for a in (0, 60, 120, 180, 240, 300):
        t = math.radians(a)
        c.paint(c.stroke([(98, 56), (98 + math.cos(t) * 25, 56 + math.sin(t) * 7)], 2.6), "#868d95")
    box(c, 93, 52, 10, 13, "#b9bec4", r=3, bevel=3)
    for x in (30, 164):
        screw(c, x, 66)
    box(c, 52, 73, 92, 14, "#20252b", r=2, bevel=2)
    label(c, 98, 80, "CAVERN ACCESS", 10, "#b8bcc2")
    led(c, 166, 80, "#e0463c", 3, 14)


@prop("stair_hatch_open", 196, 160)
def stair_hatch_open(c):
    shadow(c, 98, 155, 92, 5)
    c.paint(c.ellipse(108, 66, 56, 58), "#4c535c", bevel=14, light=KEY, noise=0.25, noise_scale=4)
    c.paint(c.ellipse(108, 66, 40, 42), "#3a4149", bevel=8, light=KEY, noise=0.25, noise_scale=4)
    for a in range(0, 360, 60):
        t = math.radians(a + 15)
        c.paint(c.stroke([(108, 66), (108 + math.cos(t) * 30, 66 + math.sin(t) * 31)], 4), "#7d858e")
    c.paint(c.ellipse(108, 66, 9, 9), "#b9bec4", bevel=6, light=KEY)
    box(c, 14, 128, 168, 24, "#3a3d43", r=8, bevel=6, noise=0.25)
    c.paint(c.ellipse(98, 128, 86, 17), "#5b626b", bevel=7, light=KEY, noise=0.2, noise_scale=4)
    c.paint(c.ellipse(98, 128, 66, 12), "#030208")
    c.glow(98, 130, 56, "#7b6fd0", 0.55, 1.4)
    for x in (74, 118):
        c.paint(c.stroke([(x, 134), (x, 112), (x + 4, 100), (x + 12, 98), (x + 14, 126)], 4.5), "#9aa1a9")
    for y in (112, 124):
        c.paint(c.stroke([(75, y), (117, y)], 3), "#7d858e")
    led(c, 166, 141, "#64e08a", 3, 14)


# -------------------------------------------------------------- furniture
@prop("locker", 76, 240)
def locker(c):
    box(c, 2, 4, 72, 236, "#56646b", r=3, bevel=6, noise=0.2, ns=4)
    box(c, 9, 12, 58, 220, "#4d5b62", r=2, bevel=4, noise=0.2, ns=4, seed=2)
    for y in (24, 32, 40, 48):
        flat(c, 18, y, 40, 3, "#1c2226", 0.9, 1)
    box(c, 20, 64, 36, 14, "#d5d0c0", r=1, bevel=2)
    box(c, 52, 126, 8, 24, "#b9bdc2", r=2, bevel=3)
    stain(c, random.Random(11), 6, 100, 70, 236, 8, "#3d220f", 0.55)


@prop("locker_open", 124, 240)
def locker_open(c):
    box(c, 2, 4, 72, 236, "#56646b", r=3, bevel=6, noise=0.2, ns=4)
    box(c, 9, 12, 58, 220, "#0d1012", r=1, bevel=0)
    flat(c, 10, 64, 56, 6, "#3a454b")
    shape(c, [(20, 72), (50, 72), (58, 150), (16, 160)], "#3b3f4a", bevel=8, smooth=True)
    shape(c, [(67, 12), (118, 4), (118, 238), (67, 232)], "#647278", bevel=5, noise=0.2)
    for y in (30, 40, 50):
        c.paint(c.stroke([(78, y + 2), (106, y - 2)], 3), "#1c2226")


@prop("locker_row", 232, 240)
def locker_row(c):
    for i in range(3):
        x = i * 77
        box(c, x + 2, 4, 74, 236, "#4f6068", r=3, bevel=6, noise=0.2, ns=4, seed=i)
        for y in (24, 32, 40):
            flat(c, x + 18, y, 40, 3, "#1c2226", 0.9, 1)
        if i != 1:
            box(c, x + 20, 60, 36, 13, "#d5d0c0", r=1, bevel=2)
        else:
            screw(c, x + 24, 66, "#3a4146")
            screw(c, x + 52, 66, "#3a4146")
        box(c, x + 56, 126, 8, 24, "#b9bdc2", r=2, bevel=3)
        flat(c, x + 2, 232, 74, 8, "#22292d")
    stain(c, random.Random(12), 6, 100, 224, 236, 16, "#3d220f", 0.5)


@prop("cupboard", 104, 252)
def cupboard(c):
    box(c, 2, 2, 100, 250, "#4a3a2c", r=4, bevel=8, noise=0.3, ns=1.6)
    for x0 in (10, 54):
        box(c, x0, 12, 40, 222, "#564433", r=2, bevel=4, noise=0.3, ns=1.6, seed=x0)
        for y in range(28, 110, 10):
            flat(c, x0 + 7, y, 26, 4, "#170f09", 0.95, 1)
    c.paint(c.ellipse(47, 140, 3.5, 3.5), "#c9a35a", bevel=3, light=KEY)
    c.paint(c.ellipse(57, 140, 3.5, 3.5), "#c9a35a", bevel=3, light=KEY)
    flat(c, 8, 242, 88, 8, "#1d150e")


@prop("desk", 236, 116)
def desk(c):
    shadow(c, 118, 112, 112, 6)
    for x in (12, 210):
        box(c, x, 30, 14, 84, "#3d2a1d", r=2, bevel=4, noise=0.3, ns=1.6)
    box(c, 26, 30, 78, 70, "#4a3323", r=2, bevel=5, noise=0.3, ns=1.6)
    for y in (38, 68):
        box(c, 34, y, 62, 22, "#553b29", r=2, bevel=4, noise=0.3, ns=1.6)
        box(c, 58, y + 9, 14, 4, "#c9a35a", r=2, bevel=2)
    box(c, 2, 14, 232, 18, "#5d4230", r=3, bevel=5, noise=0.3, ns=1.6)
    box(c, 140, 4, 44, 11, "#d9d2c0", r=1, bevel=2)
    box(c, 190, 0, 14, 15, "#8a3a2a", r=2, bevel=3)


@prop("desk_reception", 380, 150)
def desk_reception(c):
    shadow(c, 190, 144, 184, 7)
    box(c, 8, 30, 364, 116, "#4a3525", r=6, bevel=8, noise=0.3, ns=1.6)
    for x in range(26, 340, 70):
        box(c, x, 46, 56, 88, "#573e2b", r=4, bevel=8, noise=0.3, ns=1.6, seed=x)
    box(c, 0, 14, 380, 22, "#2f3a3c", r=5, bevel=8, noise=0.1)
    box(c, 40, 2, 66, 14, "#d9d2c0", r=1, bevel=2)
    c.paint(c.ellipse(300, 12, 13, 9), "#c9a35a", bevel=8, light=KEY, shade=1.4)
    flat(c, 288, 14, 24, 4, "#6b5327")
    c.paint(c.ellipse(300, 3, 3, 3), "#e8cf8a", bevel=2, light=KEY)


@prop("desk_security", 290, 140)
def desk_security(c):
    shadow(c, 145, 134, 140, 7)
    box(c, 6, 44, 278, 92, "#3c4249", r=4, bevel=7, noise=0.2)
    box(c, 0, 32, 290, 16, "#59616a", r=3, bevel=5)
    for i, x in enumerate((24, 108, 192)):
        box(c, x, 2, 72, 30, "#2a2f35", r=4, bevel=5)
        box(c, x + 6, 6, 60, 20, "#0e1614", r=2, bevel=1)
        c.paint(c.stroke([(x + 12, 22), (x + 30, 10)], 4), "#9fd6c4", alpha=0.14)
    for x in range(26, 260, 24):
        led(c, x, 66, "#3a1a14" if x % 48 else "#274a30", 3, 4)
    box(c, 30, 84, 90, 40, "#32373d", r=3, bevel=4)
    box(c, 170, 84, 90, 40, "#32373d", r=3, bevel=4)


@prop("chair", 68, 108)
def chair(c):
    shadow(c, 34, 104, 30, 4)
    box(c, 12, 4, 44, 46, "#3b3f45", r=10, bevel=10, noise=0.2)
    box(c, 30, 46, 8, 14, "#22252a", r=1, bevel=2)
    box(c, 6, 58, 56, 14, "#42474e", r=6, bevel=7, noise=0.2)
    box(c, 30, 70, 8, 24, "#8b9096", r=2, bevel=4)
    for x in (10, 34, 58):
        c.paint(c.stroke([(34, 92), (x, 100)], 5), "#2a2d31")
        c.paint(c.ellipse(x, 102, 4, 4), "#111214")


@prop("chair_child", 52, 66)
def chair_child(c):
    shadow(c, 26, 63, 22, 3)
    box(c, 8, 4, 34, 28, "#c2573a", r=8, bevel=7)
    box(c, 4, 30, 44, 9, "#cc6444", r=4, bevel=4)
    for x in (8, 38):
        c.paint(c.stroke([(x, 38), (x - 3 if x < 20 else x + 3, 62)], 5), "#a94a32")
    flat(c, 18, 12, 14, 8, "#7a2f1f", 0.8, 3)


@prop("chair_procedure", 170, 232)
def chair_procedure(c):
    shadow(c, 85, 226, 70, 7)
    box(c, 60, 168, 36, 52, "#565c63", r=3, bevel=8)
    box(c, 34, 214, 92, 14, "#44494f", r=4, bevel=6)
    shape(c, [(40, 150), (52, 64), (88, 60), (92, 150)], "#4a3a34", bevel=12, noise=0.25, smooth=False)
    box(c, 40, 142, 96, 22, "#55423b", r=8, bevel=9, noise=0.25)
    shape(c, [(130, 150), (150, 158), (158, 200), (142, 202)], "#55423b", bevel=6)
    for y in (90, 122, 150):
        box(c, 46, y, 46, 7, "#20160f", r=2, bevel=2)
        box(c, 62, y - 1, 9, 9, "#b9bdc2", r=1, bevel=2)
    c.paint(c.stroke([(120, 8), (138, 30), (136, 110), (118, 142)], 7), "#6c737a")
    c.paint(c.stroke([(120, 8), (82, 14), (70, 30)], 7), "#6c737a")
    c.paint(c.ellipse(70, 40, 30, 11), "#9aa1a9", bevel=5, light=KEY, shade=1.1)
    c.paint(c.ellipse(70, 42, 22, 7), "#1d2024")
    rnd = random.Random(13)
    for i in range(14):
        x = 46 + i * 3.7
        c.paint(c.stroke([(x, 42), (x + rnd.uniform(-9, 9), 58 + rnd.uniform(-4, 8)),
                          (x + rnd.uniform(-7, 7), 70 + rnd.uniform(-4, 10))], 0.9),
                "#c9cfd6", alpha=0.75)
    for x in range(48, 100, 10):
        c.paint(c.ellipse(x, 44, 2.2, 2.2), "#c9a35a")


@prop("bookshelf", 196, 296)
def bookshelf(c):
    box(c, 0, 0, 196, 296, "#3b2819", r=3, bevel=8, noise=0.3, ns=1.6)
    box(c, 10, 10, 176, 276, "#1c120b", r=1, bevel=0)
    rnd = random.Random(14)
    colours = ["#6b3a2e", "#2f4a42", "#4a4a6b", "#8a7a52", "#5a3b25", "#7a6a5a", "#3a3f46"]
    for row in range(4):
        y = 78 + row * 68
        x = 14.0
        while x < 178:
            w = rnd.uniform(8, 18)
            h = rnd.uniform(38, 58)
            if x + w > 182:
                break
            if rnd.random() < 0.9:
                col = rnd.choice(colours)
                box(c, x, y - h, w - 1.5, h, col, r=1.5, bevel=3, noise=0.2, ns=2, seed=int(x + row))
                flat(c, x + 1, y - h + 9, w - 4, 2.2, "#d9c9a0", 0.7)
            x += w
        box(c, 8, y, 180, 9, "#4a3323", r=1, bevel=3, noise=0.3, ns=1.6)


@prop("bookshelf_open", 196, 296)
def bookshelf_open(c):
    box(c, 0, 0, 196, 296, "#2a1c11", r=3, bevel=8, noise=0.3, ns=1.6)
    box(c, 12, 12, 172, 284, "#030202", r=1, bevel=0)
    c.glow(130, 210, 100, "#c98a3a", 0.4, 1.4)
    shape(c, [(12, 12), (62, 28), (62, 282), (12, 296)], "#3b2819", bevel=6, noise=0.3, ns=1.6)
    for y in (80, 148, 216):
        c.paint(c.stroke([(14, y), (60, y + 4)], 7), "#4a3323")
        for i in range(5):
            box(c, 18 + i * 8, y - 36 + i, 6, 34, "#5a3b25" if i % 2 else "#2f4a42", r=1, bevel=2)


@prop("cabinet", 100, 186)
def cabinet(c):
    box(c, 2, 2, 96, 184, "#6b7268", r=3, bevel=7, noise=0.2, ns=4)
    for y in (10, 52, 94, 136):
        box(c, 9, y, 82, 40, "#747b71", r=2, bevel=5, noise=0.2, ns=4, seed=y)
        box(c, 36, y + 8, 28, 9, "#d5d0c0", r=1, bevel=2)
        box(c, 38, y + 24, 24, 6, "#b9bdc2", r=3, bevel=3)
    stain(c, random.Random(15), 8, 60, 92, 184, 8, "#3d220f", 0.55)


@prop("safe", 132, 176)
def safe(c):
    shadow(c, 66, 172, 62, 5)
    box(c, 4, 26, 124, 144, "#2d3b35", r=8, bevel=10, noise=0.18)
    box(c, 16, 62, 100, 96, "#354640", r=5, bevel=7)
    c.paint(c.ellipse(66, 108, 21, 21), "#a7adb3", bevel=8, light=KEY, shade=1.1)
    for a in range(0, 360, 30):
        t = math.radians(a)
        c.paint(c.stroke([(66 + math.cos(t) * 14, 108 + math.sin(t) * 14),
                          (66 + math.cos(t) * 19, 108 + math.sin(t) * 19)], 1.4), "#2a2d31")
    box(c, 60, 100, 12, 16, "#585f66", r=3, bevel=3)
    box(c, 6, 4, 120, 30, "#6c737a", r=3, bevel=5)
    for i in range(5):
        x = 12 + i * 23
        box(c, x, 9, 19, 19, "#22262a", r=2, bevel=2)
        label(c, x + 9.5, 19, str(i + 1), 12, "#e5dcc4")
    label(c, 66, 46, "FIRE SAFE", 11, "#c9c2ae")


@prop("shelves_burned", 228, 296)
def shelves_burned(c):
    for x in (4, 108, 212):
        box(c, x, 6, 12, 290, "#3a3d40", r=2, bevel=4, noise=0.35, ns=3)
    rnd = random.Random(16)
    for y in (80, 160, 240):
        shape(c, [(4, y), (224, y + rnd.uniform(-5, 9)), (224, y + 12), (4, y + 9)], "#2c2e30", bevel=4, noise=0.3)
        x = 18.0
        while x < 200:
            w = rnd.uniform(18, 36)
            h = rnd.uniform(24, 60)
            if not (96 < x + w / 2 < 130):
                top = y - h
                shape(c, [(x, y), (x + 2, top + rnd.uniform(0, 16)), (x + w * 0.4, top + rnd.uniform(-4, 12)),
                          (x + w * 0.7, top + rnd.uniform(0, 20)), (x + w, top + rnd.uniform(4, 18)), (x + w, y)],
                      rnd.choice(["#2a1f18", "#1b1511", "#3a2a1c", "#16120f"]), bevel=3, noise=0.4, ns=2,
                      seed=int(x))
                c.paint(c.stroke([(x + 2, top + 14), (x + w * 0.4, top + 9)], 1.4), "#a8763f", alpha=0.5)
            x += w + rnd.uniform(1, 8)
    for _ in range(40):
        x, yy = rnd.uniform(6, 222), rnd.uniform(270, 294)
        shape(c, [(x, yy), (x + 9, yy - 4), (x + 16, yy + 1), (x + 6, yy + 4)],
              rnd.choice(["#141010", "#7a6a52", "#2a2019"]), bevel=1, noise=0.3)


@prop("crate", 100, 90)
def crate(c):
    shadow(c, 50, 86, 48, 4)
    box(c, 2, 4, 96, 84, "#6b5030", r=3, bevel=5, noise=0.3, ns=1.6)
    for x, y, w, h in ((2, 4, 96, 12), (2, 76, 96, 12), (2, 4, 12, 84), (86, 4, 12, 84)):
        box(c, x, y, w, h, "#7d5e38", r=2, bevel=3, noise=0.3, ns=1.6)
    c.paint(c.stroke([(16, 74), (84, 18)], 9), "#76582f")
    for x, y in ((8, 10), (92, 10), (8, 82), (92, 82)):
        screw(c, x, y, "#3c3630")


@prop("crate_big", 138, 118)
def crate_big(c):
    shadow(c, 69, 114, 66, 5)
    box(c, 2, 4, 134, 112, "#4f5a48", r=4, bevel=6, noise=0.25, ns=3)
    for x in (2, 46, 90, 124):
        box(c, x, 4, 12, 112, "#5b6753", r=2, bevel=3, noise=0.25)
    box(c, 30, 40, 78, 30, "#cfc3a3", r=2, bevel=2)
    label(c, 69, 50, "CASTELLAN", 11, "#2b2a24")
    label(c, 69, 62, "OD-7 / FRAGILE", 9, "#7a2418")


@prop("barrel", 78, 108)
def barrel(c):
    shadow(c, 39, 104, 36, 5)
    box(c, 6, 8, 66, 98, "#8a3b22", r=12, bevel=24, noise=0.22, ns=3)
    for y in (16, 52, 92):
        box(c, 4, y, 70, 7, "#5a2718", r=3, bevel=3)
    c.paint(c.ellipse(39, 10, 32, 7), "#6b2e1c", bevel=4, light=KEY)
    box(c, 18, 62, 42, 24, "#e1d9c2", r=1, bevel=1)
    label(c, 39, 70, "DIESEL", 10, "#22201b")
    label(c, 39, 80, "V.M. 10/26", 8, "#33302a", HAND)


@prop("bed_child", 250, 130)
def bed_child(c):
    shadow(c, 125, 126, 118, 6)
    for x in (10, 228):
        box(c, x, 24 if x < 100 else 52, 12, 104 if x < 100 else 76, "#b9bfc4", r=5, bevel=5)
    for x in range(26, 70, 13):
        c.paint(c.stroke([(x, 34), (x, 80)], 3.5), "#a3aab0")
    box(c, 12, 78, 228, 18, "#8f979e", r=4, bevel=5)
    box(c, 20, 62, 212, 22, "#d9d4c4", r=10, bevel=10, noise=0.1)
    shape(c, [(26, 62), (42, 48), (72, 48), (80, 64), (50, 68)], "#e8e4d8", bevel=8, smooth=True)
    shape(c, [(96, 62), (150, 56), (226, 62), (232, 92), (180, 98), (96, 90)], "#6f8a9a", bevel=10, noise=0.2,
          smooth=True)
    for x in (110, 172):
        box(c, x, 54, 14, 46, "#6a5038", r=2, bevel=3, noise=0.25)
        box(c, x + 2, 68, 10, 9, "#b9bdc2", r=1, bevel=2)
    rnd = random.Random(17)
    for x, y in ((18, 44), (30, 92), (62, 88), (16, 66)):
        r = 5
        c.paint(c.ellipse(x, y, r, r), "#e8b93a")
        for a in range(0, 360, 45):
            t = math.radians(a + rnd.uniform(-10, 10))
            c.paint(c.stroke([(x + math.cos(t) * 7, y + math.sin(t) * 7), (x + math.cos(t) * 11,
                                                                            y + math.sin(t) * 11)], 1.4), "#e8b93a")


@prop("cot", 220, 84)
def cot(c):
    shadow(c, 110, 80, 104, 4)
    for x in (16, 196):
        c.paint(c.stroke([(x, 46), (x + 8, 80)], 5), "#53595f")
        c.paint(c.stroke([(x + 8, 46), (x, 80)], 5), "#53595f")
    box(c, 6, 38, 208, 16, "#4e5a45", r=5, bevel=6, noise=0.25)
    shape(c, [(14, 40), (30, 24), (64, 24), (72, 40)], "#cfc8b4", bevel=8, smooth=True)
    shape(c, [(128, 40), (140, 20), (190, 22), (204, 40)], "#8a4a3a", bevel=6, noise=0.3, smooth=False)
    for x in (148, 166, 184):
        flat(c, x, 22, 4, 17, "#d9b36a", 0.6)


@prop("mirror", 90, 132)
def mirror(c):
    box(c, 0, 0, 90, 132, "#8b9096", r=6, bevel=6)
    box(c, 8, 8, 74, 116, "#3a4c54", r=3, bevel=0, gradient="#141c22")
    c.paint(c.stroke([(14, 92), (62, 14)], 12), "#bcd4de", alpha=0.12)
    c.paint(c.stroke([(36, 118), (78, 52)], 5), "#bcd4de", alpha=0.10)
    c.paint(c.stroke([(52, 8), (46, 40), (58, 62), (50, 90)], 0.9), "#d9eef8", alpha=0.6)
    c.paint(c.stroke([(46, 40), (30, 58)], 0.8), "#d9eef8", alpha=0.5)


@prop("table_small", 118, 96)
def table_small(c):
    shadow(c, 59, 92, 54, 4)
    for x in (10, 98):
        box(c, x, 14, 10, 80, "#8b9096", r=3, bevel=4)
    box(c, 14, 62, 90, 7, "#787f86", r=2, bevel=3)
    box(c, 2, 4, 114, 14, "#a7adb3", r=4, bevel=5)


@prop("recorder", 92, 58)
def recorder(c):
    box(c, 2, 12, 88, 44, "#3b3a36", r=6, bevel=7, noise=0.15)
    box(c, 10, 18, 48, 22, "#1b1c1a", r=3, bevel=2)
    for x in (22, 46):
        c.paint(c.ellipse(x, 29, 7.5, 7.5), "#c9c2ae", bevel=3, light=KEY)
        c.paint(c.ellipse(x, 29, 2.6, 2.6), "#22211e")
    for x in range(64, 86, 5):
        flat(c, x, 18, 2.4, 22, "#17181a", 0.9, 1)
    for i, x in enumerate(range(10, 70, 12)):
        box(c, x, 44, 10, 9, "#d8d0b8" if i == 1 else "#8b9096", r=1.5, bevel=2)
    c.paint(c.stroke([(20, 12), (30, 3), (62, 3), (72, 12)], 3.4), "#57554f")


@prop("tape_log", 54, 38)
def tape_log(c):
    box(c, 3, 6, 48, 30, "#3f4048", r=4, bevel=5)
    box(c, 8, 10, 38, 10, "#e2d9bf", r=1, bevel=1)
    for x in (18, 36):
        c.paint(c.ellipse(x, 26, 5, 5), "#c9c2ae", bevel=2, light=KEY)
        c.paint(c.ellipse(x, 26, 1.8, 1.8), "#22211e")
    led(c, 45, 9, "#e0a03c", 2, 9)


@prop("paper_doc", 44, 34)
def paper_doc(c):
    shape(c, [(4, 14), (30, 6), (40, 24), (14, 32)], "#cfc5a8", bevel=2, noise=0.2)
    shape(c, [(8, 10), (36, 8), (38, 28), (10, 30)], "#e6ddc2", bevel=2, noise=0.2, seed=3)
    for y in (14, 18, 22):
        c.paint(c.stroke([(13, y + 0.5), (32, y - 1)], 1.0), "#4a4438", alpha=0.8)


@prop("jars", 260, 272)
def jars(c):
    for x in (4, 244):
        box(c, x, 4, 12, 268, "#8b9096", r=2, bevel=4)
    rnd = random.Random(18)
    for row, y in enumerate((88, 176, 262)):
        box(c, 4, y, 252, 10, "#7a8188", r=2, bevel=4)
        for i in range(5):
            x = 22 + i * 45 + rnd.uniform(-3, 3)
            h = rnd.uniform(52, 72)
            box(c, x, y - h, 34, h, "#7fa9a0", r=7, bevel=12, noise=0.05, alpha=0.38)
            box(c, x + 4, y - h - 7, 26, 9, "#4a5056", r=2, bevel=3)
            cx, cy = x + 17 + rnd.uniform(-3, 3), y - h * 0.45
            shape(c, [(cx - 8, cy + 8), (cx - 3, cy - 13), (cx + 7, cy - 6), (cx + 5, cy + 12)], "#8a8d92", bevel=4,
                  noise=0.3, ns=2)
            c.paint(c.stroke([(cx - 4, cy + 6), (cx + 1, cy - 2), (cx - 1, cy - 9)], 1.4), "#a98cff")
            c.glow(cx, cy, 16, "#8a6af0", 0.25, 1.5)
            c.paint(c.stroke([(x + 7, y - h + 8), (x + 7, y - 10)], 2.6), "#e8fbf6", alpha=0.35)
            box(c, x + 7, y - 17, 20, 9, "#ded6bd", r=1, bevel=1)
            label(c, x + 17, y - 12.5, f"L-{row + 1}{i}", 6, "#33302a", MONO)


@prop("cages", 190, 128)
def cages(c):
    shadow(c, 95, 124, 90, 4)
    box(c, 2, 92, 186, 14, "#8b9096", r=3, bevel=4)
    for x in (10, 172):
        box(c, x, 102, 9, 24, "#6c737a", r=2, bevel=3)
    for x0 in (8, 70):
        box(c, x0, 30, 54, 62, "#1a1c1f", r=3, bevel=0, alpha=0.75)
        for x in range(x0, x0 + 56, 9):
            c.paint(c.stroke([(x, 30), (x, 92)], 1.8), "#9aa1a9")
        box(c, x0 - 2, 24, 58, 9, "#787f86", r=2, bevel=3)
        flat(c, x0 - 2, 88, 58, 6, "#59606a")
    box(c, 22, 72, 28, 14, "#e6ddc2", r=1, bevel=1)
    label(c, 36, 79, "T4", 11, "#7a2418", HAND)
    box(c, 130, 76, 54, 16, "#cfc3a3", r=2, bevel=2)
    for seg in ([(136, 78), (136, 86)], [(144, 82), (144, 92)], [(152, 76), (152, 86), (164, 86)],
                [(170, 80), (170, 92)], [(160, 76), (178, 76)]):
        c.paint(c.stroke(seg, 2.2), "#6a5038")


@prop("whiteboard", 264, 168)
def whiteboard(c):
    box(c, 0, 0, 264, 168, "#8b9096", r=4, bevel=5)
    box(c, 8, 8, 248, 146, "#e3e6e2", r=2, bevel=0, noise=0.06, ns=20)
    rnd = random.Random(19)
    for _ in range(12):
        x, y = rnd.uniform(20, 230), rnd.uniform(16, 140)
        c.soft(c.ellipse(x, y, rnd.uniform(14, 34), rnd.uniform(5, 14)), "#aab2b0", 6, alpha=0.3, clip_to_alpha=True)
    label(c, 58, 46, "READ", 22, "#23406b", HAND)
    label(c, 142, 46, "REPAIR", 22, "#23406b", HAND)
    label(c, 218, 80, "WRITE BACK", 16, "#23406b", HAND)
    for a, b in (((86, 46), (108, 46)), ((176, 52), (206, 68))):
        c.paint(c.stroke([a, b], 2), "#23406b")
        c.paint(c.stroke([(b[0] - 8, b[1] - 6), b, (b[0] - 9, b[1] + 3)], 2), "#23406b")
    label(c, 120, 112, "and what stays?", 24, "#8a2418", HAND)
    c.paint(c.stroke([(46, 128), (196, 124)], 2.4), "#8a2418")
    c.paint(c.stroke([(54, 134), (186, 131)], 2.0), "#8a2418")
    box(c, 60, 154, 140, 10, "#6c737a", r=2, bevel=3)
    box(c, 84, 150, 26, 5, "#23406b", r=2, bevel=2)


@prop("photo_family", 80, 102)
def photo_family(c):
    box(c, 0, 0, 80, 102, "#6b4a2a", r=4, bevel=6, noise=0.25, ns=1.6)
    box(c, 8, 8, 64, 86, "#b79a6e", r=1, bevel=0, gradient="#6a5438")
    shape(c, [(20, 94), (24, 62), (36, 52), (52, 56), (64, 72), (66, 94)], "#4a5a6a", bevel=8, smooth=True)
    shape(c, [(30, 30), (44, 20), (56, 32), (54, 54), (46, 46), (36, 44), (28, 54)], "#3a2618", bevel=6, smooth=True)
    c.paint(c.ellipse(42, 36, 9.5, 11.5), "#d9ab8c", bevel=7, light=KEY, shade=0.5)
    shape(c, [(24, 68), (34, 58), (50, 64), (46, 80), (30, 80)], "#e8ddc4", bevel=7, smooth=True)
    c.paint(c.ellipse(34, 63, 6, 6), "#e0b598", bevel=4, light=KEY, shade=0.5)
    for ex, ey in ((38.5, 35), (46, 35.5)):
        c.paint(c.ellipse(ex, ey, 1.3, 1.0), "#2a1a12")
    c.paint(c.stroke([(39, 41.5), (42.5, 43), (46, 41.5)], 0.9), "#7a3a30")
    for ex in (32, 36.5):
        c.paint(c.stroke([(ex - 1, 62.5), (ex + 1, 62.5)], 0.8), "#4a2a1e")
    box(c, 52, 70, 15, 19, "#8a2a22", r=1, bevel=2)
    c.paint(c.ellipse(59.5, 78, 3.4, 3.4), "#e8b93a")
    c.paint(c.stroke([(12, 56), (30, 12)], 10), "#fff4dc", alpha=0.10)


@prop("scans", 290, 168)
def scans(c):
    rnd = random.Random(20)
    for row in range(2):
        for i in range(4):
            x = 6 + i * 71 + rnd.uniform(-3, 3)
            y = 8 + row * 82 + rnd.uniform(-3, 3)
            box(c, x, y, 62, 72, "#0b1016", r=2, bevel=2, noise=0.05)
            cx, cy = x + 31, y + 33
            c.paint(c.ellipse(cx, cy, 23, 27), "#7f97a6", bevel=10, light=(0, 0, 1), alpha=0.85, noise=0.25,
                    noise_scale=3, seed=row * 4 + i)
            c.paint(c.stroke([(cx, cy - 25), (cx + rnd.uniform(-2, 2), cy + 25)], 1.3), "#0b1016", alpha=0.9)
            holes = max(0, 9 - (row * 4 + i) * 9 // 7)
            for _ in range(holes):
                hx, hy = cx + rnd.uniform(-15, 15), cy + rnd.uniform(-19, 19)
                c.soft(c.ellipse(hx, hy, rnd.uniform(2, 5), rnd.uniform(2, 5)), "#05080c", 0.8)
            label(c, cx, y + 66, ["10/03", "10/08", "10/13", "10/19", "10/24", "10/30", "11/05", "11/11"][row * 4 + i], 7,
                  "#d9e6ee", MONO)
            c.paint(c.ellipse(cx, y + 3, 3, 3), "#c2463a", bevel=2, light=KEY)


@prop("clock", 64, 64)
def clock(c):
    c.paint(c.ellipse(32, 32, 31, 31), "#3b4046", bevel=6, light=KEY)
    c.paint(c.ellipse(32, 32, 25, 25), "#e6e0cd", bevel=2, light=KEY, noise=0.1, noise_scale=3)
    for a in range(0, 360, 30):
        t = math.radians(a)
        c.paint(c.stroke([(32 + math.sin(t) * 19, 32 - math.cos(t) * 19),
                          (32 + math.sin(t) * 23, 32 - math.cos(t) * 23)], 1.6 if a % 90 == 0 else 0.9), "#22252a")
    hour = math.radians((9 + 42 / 60) * 30)
    minute = math.radians(42 * 6)
    c.paint(c.stroke([(32, 32), (32 + math.sin(hour) * 12, 32 - math.cos(hour) * 12)], 3.4), "#14161a")
    c.paint(c.stroke([(32, 32), (32 + math.sin(minute) * 20, 32 - math.cos(minute) * 20)], 2.2), "#14161a")
    c.paint(c.ellipse(32, 32, 2.6, 2.6), "#8a2418")


@prop("mural", 620, 196, outline=False)
def mural(c):
    box(c, 0, 0, 620, 196, "#c6bda4", r=2, bevel=3, noise=0.25, ns=14, alpha=0.94)
    c.paint(c.rect(0, 0, 620, 18), "#2b4a52")
    c.paint(c.rect(0, 178, 620, 18), "#2b4a52")
    nodes = [(58, 98), (84, 58), (112, 100), (84, 140), (40, 66), (38, 132), (126, 60), (128, 138)]
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3), (4, 1), (4, 0), (5, 0), (5, 3), (6, 1), (6, 2), (7, 2),
                 (7, 3)):
        c.paint(c.stroke([nodes[i], nodes[j]], 2.6), "#4b3f9a", alpha=0.85)
    for x, y in nodes:
        c.paint(c.ellipse(x, y, 7, 7), "#2b4a52", bevel=4, light=KEY)
    label(c, 375, 72, "WHAT IS KEPT", 46, "#22323a", SERIF)
    label(c, 375, 132, "IS NOT LOST.", 46, "#22323a", SERIF)
    label(c, 375, 166, "C A S T E L L A N   H O L D I N G S", 12, "#5a5142")
    rnd = random.Random(21)
    for _ in range(36):
        x, y = rnd.uniform(0, 620), rnd.uniform(0, 196)
        c.soft(c.ellipse(x, y, rnd.uniform(4, 26), rnd.uniform(3, 14)), rnd.choice(["#4a4030", "#6a6048"]), 4,
               alpha=0.4, clip_to_alpha=True)
    for x, y in ((230, 34), (540, 150)):
        shape(c, [(x, y), (x + 34, y + 6), (x + 22, y + 26), (x + 4, y + 20)], "#8a8678", bevel=2, noise=0.3)


@prop("board", 180, 122)
def board(c):
    box(c, 0, 0, 180, 122, "#5d4230", r=3, bevel=5, noise=0.25, ns=1.6)
    box(c, 8, 8, 164, 106, "#8a6a45", r=2, bevel=0, noise=0.4, ns=1.4)
    rnd = random.Random(22)
    for x, y, w, h in ((16, 16, 46, 60), (68, 22, 52, 40), (126, 14, 38, 52), (74, 68, 44, 40), (126, 72, 40, 34),
                       (18, 82, 44, 26)):
        box(c, x, y, w, h, rnd.choice(["#e6ddc2", "#d9d0b4", "#c9d4d8"]), r=1, bevel=1, noise=0.1)
        for i in range(int(h // 9) - 1):
            flat(c, x + 5, y + 10 + i * 8, w - rnd.uniform(10, 18), 1.6, "#4a4438", 0.7)
        c.paint(c.ellipse(x + w / 2, y + 4, 3, 3), "#c2463a", bevel=2, light=KEY)


@prop("monitors", 252, 140)
def monitors(c):
    for i in range(3):
        for j in range(2):
            x, y = 2 + i * 83, 2 + j * 68
            box(c, x, y, 80, 66, "#43474d", r=5, bevel=7, noise=0.15)
            box(c, x + 8, y + 7, 64, 47, "#0a1210", r=8, bevel=3, noise=0.04)
            c.paint(c.stroke([(x + 16, y + 44), (x + 40, y + 14)], 6), "#8fc4b4", alpha=0.10)
            led(c, x + 68, y + 60, "#2a3a2c", 1.8, 3)
    c.paint(c.stroke([(96, 82), (112, 98), (108, 112), (126, 122)], 0.9), "#d9eef8", alpha=0.6)
    c.paint(c.stroke([(112, 98), (130, 92)], 0.8), "#d9eef8", alpha=0.5)


@prop("coat_rack", 108, 236)
def coat_rack(c):
    shadow(c, 54, 232, 36, 4)
    box(c, 50, 14, 8, 214, "#3a3f45", r=3, bevel=4)
    box(c, 26, 224, 56, 10, "#3a3f45", r=3, bevel=4)
    box(c, 14, 20, 80, 7, "#484e55", r=3, bevel=3)
    shape(c, [(22, 26), (40, 24), (50, 44), (52, 150), (10, 154), (8, 60)], "#3c4a3a", bevel=10, noise=0.2,
          smooth=True)
    shape(c, [(66, 24), (84, 28), (100, 64), (98, 138), (58, 142), (58, 48)], "#53402c", bevel=10, noise=0.2,
          smooth=True)
    for pts in ([(30, 44), (28, 148)], [(80, 46), (78, 136)]):
        c.paint(c.stroke(pts, 1.4), "#16140f", alpha=0.7)


@prop("bench", 236, 96)
def bench(c):
    shadow(c, 118, 92, 110, 4)
    for x in (20, 204):
        box(c, x, 54, 10, 40, "#6c737a", r=2, bevel=4)
    for x in (30, 90, 150):
        box(c, x, 8, 56, 40, "#2f5a5c", r=12, bevel=12, noise=0.18)
    box(c, 8, 46, 220, 16, "#376668", r=7, bevel=7, noise=0.18)
    c.soft(c.ellipse(120, 28, 14, 9), "#0e2224", 2, alpha=0.8, clip_to_alpha=True)


@prop("plant_dead", 76, 134)
def plant_dead(c):
    shadow(c, 38, 130, 24, 3)
    shape(c, [(20, 100), (56, 100), (50, 130), (26, 130)], "#7a4a32", bevel=6)
    box(c, 17, 96, 42, 9, "#8a5438", r=2, bevel=3)
    rnd = random.Random(23)
    for i in range(9):
        ex = 8 + i * 7.5
        ey = rnd.uniform(14, 62)
        c.paint(c.stroke([(38, 98), ((38 + ex) / 2 + rnd.uniform(-6, 6), (98 + ey) / 2 - 8), (ex, ey)], 1.8),
                "#6b5a38")
        shape(c, [(ex, ey), (ex + 7, ey + 8), (ex + 1, ey + 17), (ex - 3, ey + 7)], "#7a6a3a", bevel=2, noise=0.3)


@prop("generator", 372, 236)
def generator(c):
    shadow(c, 186, 228, 180, 8)
    box(c, 8, 196, 356, 32, "#2b2e32", r=4, bevel=8, noise=0.25)
    box(c, 30, 76, 210, 126, "#51624a", r=12, bevel=18, noise=0.22, ns=5)
    for x in range(52, 160, 26):
        box(c, x, 54, 18, 34, "#3d4a38", r=4, bevel=7)
    box(c, 46, 100, 100, 74, "#394634", r=5, bevel=5)
    for y in range(110, 168, 10):
        flat(c, 56, y, 80, 4, "#141a12", 0.9, 1)
    c.paint(c.ellipse(286, 140, 62, 62), "#3f464d", bevel=16, light=KEY, noise=0.2)
    c.paint(c.ellipse(286, 140, 40, 40), "#22262b", bevel=6, light=KEY)
    for a in range(0, 360, 30):
        t = math.radians(a)
        c.paint(c.stroke([(286, 140), (286 + math.cos(t) * 38, 140 + math.sin(t) * 38)], 4), "#596069")
    c.paint(c.ellipse(286, 140, 10, 10), "#99a1a7", bevel=6, light=KEY)
    c.paint(c.stroke([(80, 58), (80, 20), (250, 20), (250, 6)], 15), "#5a4a3c")
    c.paint(c.stroke([(80, 58), (80, 20), (250, 20), (250, 6)], 5), "#8a7460", alpha=0.6)
    box(c, 162, 104, 62, 44, "#c9c2ae", r=3, bevel=3)
    for x, ang in ((178, -0.9), (206, 0.3)):
        c.paint(c.ellipse(x, 126, 11, 11), "#f0ead8", bevel=2, light=KEY)
        c.paint(c.stroke([(x, 126), (x + math.sin(ang) * 9, 126 - math.cos(ang) * 9)], 1.4), "#8a2418")
    led(c, 170, 160, "#e0a03c", 3.4, 14)
    led(c, 184, 160, "#3a1a14", 3.4, 4)
    stain(c, random.Random(24), 30, 150, 340, 225, 30, "#15100a", 0.7)


@prop("breaker_panel", 170, 222)
def breaker_panel(c):
    box(c, 2, 2, 166, 218, "#59616a", r=5, bevel=9, noise=0.2)
    box(c, 14, 14, 142, 194, "#2b3138", r=3, bevel=4)
    box(c, 22, 20, 126, 24, "#b88a1e", r=2, bevel=2)
    label(c, 85, 32, "BACKUP BOARD", 13, "#17130a")
    for i, name in enumerate(("PMP", "VNT", "CTN", "LFT", "LGT")):
        x = 22 + i * 26
        box(c, x, 70, 22, 74, "#15181c", r=3, bevel=2)
        box(c, x + 5, 108, 12, 30, "#c2463a", r=3, bevel=5)
        label(c, x + 11, 156, name, 9, "#d8d2c4", MONO)
        led(c, x + 11, 58, "#3a1a14", 3, 4)
    for x in (30, 140):
        screw(c, x, 190)


@prop("fusebox", 92, 114)
def fusebox(c):
    box(c, 2, 2, 88, 110, "#6a6f74", r=4, bevel=7, noise=0.25)
    box(c, 12, 14, 68, 70, "#20242a", r=3, bevel=3)
    for y in (24, 66):
        box(c, 34, y, 24, 9, "#b9a35a", r=2, bevel=3)
    for x in (22, 70):
        screw(c, x, 24)
        screw(c, x, 74)
    box(c, 16, 90, 60, 16, "#b88a1e", r=2, bevel=2)
    label(c, 46, 98, "MAIN FUSE", 9, "#17130a")


@prop("fusebox_full", 92, 114)
def fusebox_full(c):
    fusebox(c)
    box(c, 34, 26, 24, 46, "#e6e0cd", r=8, bevel=10)
    box(c, 34, 30, 24, 8, "#b9a35a", r=2, bevel=3)
    box(c, 34, 60, 24, 8, "#b9a35a", r=2, bevel=3)
    label(c, 46, 49, "63A", 8, "#7a2418", MONO)


@prop("pipes_low", 240, 150)
def pipes_low(c):
    for x in (26, 204):
        box(c, x, 0, 10, 120, "#3c4146", r=2, bevel=3)
    for y, r, col in ((86, 17, "#6d4a2f"), (118, 14, "#56616a"), (140, 9, "#7a6a2a")):
        c.paint(c.rect(0, y - r, 240, r * 2, 2), col, bevel=r, light=KEY, shade=1.1, noise=0.3, noise_scale=3,
                seed=y)
        for x in (50, 186):
            box(c, x, y - r - 2, 12, r * 2 + 4, "#2a2d2f", r=2, bevel=4)
    for i in range(12):
        x = i * 21
        c.paint(c.poly([(x, 140), (x + 10, 140), (x + 3, 149), (x - 7, 149)]), "#b88a1e", clip_to_alpha=True)
    stain(c, random.Random(25), 4, 80, 236, 146, 18, "#3a1c08", 0.6)


@prop("pipe_hanger", 22, 600)
def pipe_hanger(c):
    """The rod that hangs a low pipe rack from the ceiling."""
    box(c, 6, 0, 10, 600, "#3c4146", r=2, bevel=3)
    for y in (168, 348, 528):
        box(c, 3, y, 16, 12, "#2a2d2f", r=2, bevel=4)


@prop("window_obs", 480, 232)
def window_obs(c):
    box(c, 0, 0, 480, 232, "#3a4149", r=6, bevel=10, noise=0.18)
    box(c, 16, 16, 448, 200, "#090814", r=3, bevel=0, gradient="#1a1140")
    c.glow(240, 210, 150, "#6a5ae0", 0.45, 1.5)
    c.glow(120, 190, 70, "#3b6ad0", 0.3, 1.5)
    rnd = random.Random(26)
    for _ in range(16):
        x = rnd.uniform(40, 440)
        crystal(c, x, 214, rnd.uniform(-0.5, 0.5), rnd.uniform(18, 80), rnd.uniform(4, 11), rnd.random(), 0.75)
    for x in (165, 315):
        box(c, x - 4, 16, 8, 200, "#3a4149", r=1, bevel=3)
    for x0 in (44, 200, 352):
        c.paint(c.stroke([(x0, 190), (x0 + 64, 34)], 16), "#b9c8ff", alpha=0.07)
    box(c, 0, 214, 480, 18, "#4a525b", r=3, bevel=6)


@prop("intercom", 70, 96)
def intercom(c):
    box(c, 4, 4, 62, 88, "#4a5058", r=6, bevel=7, noise=0.2)
    box(c, 12, 14, 46, 34, "#1b1e22", r=4, bevel=2)
    for y in range(20, 46, 6):
        flat(c, 18, y, 34, 2.4, "#6c737a", 0.9, 1)
    led(c, 22, 62, "#e0a03c", 4, 18)
    box(c, 38, 55, 20, 14, "#c2463a", r=3, bevel=4)
    label(c, 35, 80, "GATEHOUSE", 8, "#d8d2c4")


@prop("sleeping_bag", 200, 50)
def sleeping_bag(c):
    shadow(c, 100, 46, 96, 3)
    shape(c, [(8, 34), (24, 18), (70, 14), (150, 22), (192, 30), (190, 46), (16, 46)], "#3f5548", bevel=12,
          noise=0.2, smooth=True)
    shape(c, [(10, 32), (20, 14), (48, 14), (56, 32), (32, 38)], "#b9b09a", bevel=8, smooth=True)
    for x in (82, 112, 142):
        c.paint(c.stroke([(x, 18), (x + 6, 44)], 1.6), "#1c2a22", alpha=0.7)


@prop("tins", 82, 60)
def tins(c):
    for x, y in ((6, 36), (30, 36), (54, 36), (18, 14), (42, 14)):
        box(c, x, y, 22, 22, "#9aa1a9", r=3, bevel=8, noise=0.2)
        box(c, x + 1, y + 6, 20, 10, "#8a4a32", r=1, bevel=1)


@prop("glasses", 44, 20)
def glasses(c):
    for x in (12, 31):
        c.paint(c.ellipse(x, 11, 9, 7.5), "#c9c2ae", bevel=2, light=KEY)
        c.paint(c.ellipse(x, 11, 6.6, 5.4), "#2a3844")
        c.paint(c.stroke([(x - 3, 13), (x + 2, 8)], 1.6), "#dff2ff", alpha=0.6)
    c.paint(c.stroke([(20, 9), (23, 9)], 1.6), "#c9c2ae")
    c.paint(c.stroke([(2, 8), (4, 10)], 1.8), "#e8e2d0")


@prop("notebook", 48, 36)
def notebook(c):
    shape(c, [(4, 16), (30, 6), (44, 22), (18, 32)], "#2b3d52", bevel=3, noise=0.2)
    shape(c, [(18, 32), (44, 22), (44, 26), (18, 36)], "#d9d0b4", bevel=1)
    c.paint(c.stroke([(14, 17), (28, 12)], 1.6), "#d9d0b4", alpha=0.8)


@prop("kettle", 46, 48)
def kettle(c):
    shape(c, [(8, 46), (10, 20), (20, 12), (32, 12), (38, 22), (40, 46)], "#8b9096", bevel=10, smooth=False)
    c.paint(c.stroke([(12, 14), (18, 3), (34, 3), (38, 16)], 3.6), "#22252a")
    c.paint(c.stroke([(36, 30), (44, 16)], 5), "#8b9096")
    box(c, 20, 8, 12, 6, "#22252a", r=2, bevel=2)


@prop("lamp_standing", 60, 140)
def lamp_standing(c):
    shadow(c, 30, 137, 22, 3)
    box(c, 14, 130, 32, 8, "#3a3f45", r=3, bevel=4)
    box(c, 27, 34, 6, 98, "#8b9096", r=2, bevel=3)
    shape(c, [(14, 8), (46, 8), (56, 40), (4, 40)], "#c9a35a", bevel=8, noise=0.15)
    flat(c, 8, 38, 44, 4, "#fff0c4", 0.95)
    c.glow(30, 40, 24, "#ffdf9a", 0.55, 1.4)


@prop("lamp_ceiling", 110, 36)
def lamp_ceiling(c):
    box(c, 4, 2, 102, 14, "#3a3f45", r=3, bevel=4)
    box(c, 10, 16, 90, 12, "#f1ead2", r=5, bevel=6, noise=0.04)
    c.glow(55, 22, 30, "#fff0c4", 0.45, 1.4)


@prop("lamp_dead", 110, 70)
def lamp_dead(c):
    c.paint(c.stroke([(20, 0), (20, 20)], 2.2), "#17181a")
    c.paint(c.stroke([(90, 0), (84, 34), (92, 52)], 2.2), "#17181a")
    shape(c, [(10, 18), (104, 46), (100, 58), (6, 30)], "#3a3f45", bevel=4)
    shape(c, [(14, 30), (96, 55), (94, 64), (12, 40)], "#6b7068", bevel=4, noise=0.2)
    c.paint(c.stroke([(46, 40), (52, 52), (48, 62)], 1.2), "#c9d4d8", alpha=0.8)


# ----------------------------------------------------------------- damage
@prop("rubble", 196, 76, outline=False)
def rubble(c):
    shadow(c, 98, 72, 92, 5)
    rnd = random.Random(27)
    for _ in range(46):
        x = rnd.gauss(98, 40)
        x = min(178, max(16, x))
        y = 70 - abs(98 - x) * -0.0 - rnd.random() * max(4, 40 - abs(x - 98) * 0.45)
        r = rnd.uniform(5, 17)
        pts = [(x + math.cos(i / 6 * math.tau) * r * rnd.uniform(0.6, 1.2),
                y + math.sin(i / 6 * math.tau) * r * 0.7 * rnd.uniform(0.6, 1.2)) for i in range(6)]
        shape(c, pts, rnd.choice(["#55585e", "#47494e", "#62605a", "#3c3e42"]), bevel=r * 0.4, noise=0.3, ns=2,
              seed=int(x))
    c.paint(c.stroke([(56, 56), (130, 22)], 3), "#6b4a2f")
    c.paint(c.stroke([(110, 60), (164, 40)], 2), "#8b9096")


@prop("papers", 150, 28, outline=False)
def papers(c):
    rnd = random.Random(28)
    for i in range(14):
        x = rnd.uniform(4, 118)
        y = rnd.uniform(6, 20)
        a = rnd.uniform(-0.3, 0.3)
        w, h = 24, 7
        pts = [(x, y), (x + w * math.cos(a), y + w * math.sin(a) * 0.4),
               (x + w * math.cos(a) - 4, y + h + w * math.sin(a) * 0.4), (x - 4, y + h)]
        shape(c, pts, rnd.choice(["#c9c2ae", "#b9b09a", "#d9d0b4"]), bevel=1, noise=0.2, seed=i)
        c.paint(c.stroke([(x + 3, y + 3), (x + 16, y + 3 + w * math.sin(a) * 0.3)], 0.8), "#4a4438", alpha=0.7)


@prop("chair_broken", 100, 66)
def chair_broken(c):
    shadow(c, 50, 62, 44, 4)
    shape(c, [(10, 40), (48, 22), (58, 40), (22, 58)], "#3b3f45", bevel=8, noise=0.2)
    box(c, 44, 46, 48, 11, "#42474e", r=5, bevel=5)
    c.paint(c.stroke([(70, 50), (86, 24)], 6), "#8b9096")
    c.paint(c.stroke([(56, 56), (72, 62)], 5), "#2a2d31")
    c.paint(c.ellipse(88, 22, 4, 4), "#111214")


@prop("cables", 220, 150, outline=False)
def cables(c):
    rnd = random.Random(29)
    for i, col in enumerate(("#141416", "#1e1712", "#23262b", "#15120f")):
        x0, x1 = rnd.uniform(0, 60), rnd.uniform(160, 220)
        sag = rnd.uniform(60, 130)
        pts = [(x0 + (x1 - x0) * t / 16, math.sin(math.pi * t / 16) * sag) for t in range(17)]
        c.paint(c.stroke(pts, 4.0 - i * 0.6), col)
    c.paint(c.stroke([(108, 92), (104, 128), (112, 144)], 3), "#141416")
    led(c, 112, 146, "#9fd0ff", 2, 12)


@prop("batteries", 46, 34)
def batteries(c):
    shadow(c, 23, 31, 20, 3)
    for x, y in ((4, 8), (16, 12), (28, 9)):
        box(c, x + 3, y - 3, 6, 4, "#b9bec4", r=1, bevel=1.5)
        box(c, x, y, 12, 22, "#33474f", r=3, bevel=4, noise=0.1)
        box(c, x, y + 5, 12, 7, "#c99a3a", r=1, bevel=2, noise=0.1)


@prop("vent", 126, 76)
def vent(c):
    box(c, 2, 2, 122, 72, "#6c737a", r=4, bevel=6, noise=0.2)
    box(c, 10, 10, 106, 56, "#0c0d0f", r=2, bevel=0)
    for y in range(14, 64, 9):
        box(c, 10, y, 106, 5, "#59606a", r=1, bevel=2)
    for x, y in ((7, 7), (119, 7), (7, 69), (119, 69)):
        screw(c, x, y)


# ------------------------------------------------------------ lattice / deep
@prop("crystal_small", 108, 96, outline=False)
def crystal_small(c):
    cluster(c, random.Random(30), 54, 94, 5, (30, 76), (5, 11), 1.0, 48)


@prop("crystal_medium", 180, 184, outline=False)
def crystal_medium(c):
    cluster(c, random.Random(31), 90, 182, 8, (60, 156), (8, 18), 0.95, 80)


@prop("crystal_large", 300, 340, outline=False)
def crystal_large(c):
    cluster(c, random.Random(32), 150, 338, 11, (110, 300), (12, 30), 0.85, 140)
    cluster(c, random.Random(33), 90, 338, 5, (40, 110), (7, 14), 1.1, 60)


@prop("crystal_hang", 220, 200, outline=False)
def crystal_hang(c):
    rnd = random.Random(34)
    c.glow(110, 30, 100, "#6a5ae0", 0.3, 1.6)
    for i in range(11):
        x = 16 + i * 18.6 + rnd.uniform(-6, 6)
        crystal(c, x, -2, math.pi + rnd.uniform(-0.25, 0.25), rnd.uniform(50, 180) * (1 - abs(i - 5) / 9),
                rnd.uniform(6, 15), rnd.random() * 0.6)


@prop("remains", 190, 180, outline=False)
def remains(c):
    c.glow(98, 128, 90, "#7b6fd0", 0.34, 1.5)
    body = Canvas(c.w, c.h, ss=c.ss)
    rnd = random.Random(35)
    shapes = [
        body.poly([(70, 60), (98, 52), (114, 66), (112, 90), (100, 122), (72, 126), (62, 104), (62, 78)]),
        body.poly([(66, 108), (98, 110), (110, 150), (108, 174), (86, 174), (80, 150), (64, 130)]),
        body.poly([(100, 160), (102, 174), (44, 174), (34, 164), (56, 158)]),
        body.poly([(80, 104), (128, 112), (146, 126), (136, 142), (90, 132)]),
        body.poly([(128, 122), (146, 128), (140, 162), (156, 172), (124, 174), (124, 140)]),
        body.poly([(98, 58), (116, 66), (140, 104), (158, 160), (178, 172), (148, 174), (144, 164), (128, 116),
                   (100, 90)]),
        body.poly([(74, 62), (62, 70), (48, 102), (50, 134), (61, 134), (64, 104), (80, 80)]),
        body.ellipse(104, 38, 16, 19, 0.45),
        body.poly([(92, 46), (108, 52), (100, 62), (88, 58)]),
    ]
    for m in shapes:
        body.paint(m, "#5d5590")
    pts = [(x + rnd.uniform(-6, 6), y + rnd.uniform(-6, 6)) for x in range(28, 190, 17) for y in range(12, 184, 17)]
    facets(body, pts, "#241f45", "#b6adf0", rnd, "#dcd6ff", 0.3)
    body.outline("#0a0714", 1.0, 0.8)
    overlay(c, body)
    for x, y, a, ln in ((68, 70, -0.9, 30), (74, 60, -0.45, 36), (62, 92, -1.45, 24), (86, 28, -0.35, 22),
                        (52, 162, -0.7, 26), (168, 172, 0.75, 18), (30, 174, -0.2, 20)):
        crystal(c, x, y, a, ln, rnd.uniform(3.5, 6), 0.2, 0.95)
    c.paint(c.stroke([(110, 30), (118, 38)], 1.2), "#eaf9ff", alpha=0.7)


@prop("heart", 470, 450, outline=False)
def heart(c):
    c.glow(235, 225, 232, "#5b48d8", 0.5, 1.3)
    rnd = random.Random(36)
    for i in range(30):
        a = i / 30 * math.tau + rnd.uniform(-0.16, 0.16)
        bx, by = 235 + math.sin(a) * 84, 232 - math.cos(a) * 84
        ln = rnd.uniform(40, 140) * (1.35 if rnd.random() < 0.18 else 1.0)
        crystal(c, bx, by, a + rnd.uniform(-0.25, 0.25), min(ln, 135), rnd.uniform(8, 24), rnd.random() * 0.7, 0.96)
    core = Canvas(c.w, c.h, ss=c.ss)
    rim = [(235 + math.sin(i / 16 * math.tau) * rnd.uniform(96, 132),
            232 - math.cos(i / 16 * math.tau) * rnd.uniform(94, 128)) for i in range(16)]
    core.paint(core.poly(rim), "#2a2250")
    pts = list(rim)
    pts += [(235 + rnd.uniform(-100, 100), 232 + rnd.uniform(-100, 100)) for _ in range(46)]
    facets(core, pts, "#0d0a1f", "#574aa0", rnd, "#8fe0ff", 0.16)
    core.outline("#05030c", 1.5, 0.9)
    overlay(c, core)
    for _ in range(18):
        x, y = 235 + rnd.uniform(-80, 80), 232 + rnd.uniform(-80, 80)
        path = [(x, y)]
        for _k in range(3):
            x += rnd.uniform(-30, 30)
            y += rnd.uniform(-30, 30)
            path.append((x, y))
        c.paint(c.stroke(path, 1.5), "#a8ecff", alpha=0.6, clip_to_alpha=True)
    c.glow(235, 232, 78, "#9fe7ff", 0.45, 1.6)


def alcove(c, symbol):
    c.glow(46, 66, 48, "#7b6fd0", 0.45, 1.5)
    shape(c, [(10, 122), (8, 56), (24, 22), (46, 10), (70, 24), (84, 56), (82, 122)], "#3a3068", bevel=14, noise=0.35,
          ns=4, seed=3)
    shape(c, [(22, 122), (20, 66), (30, 42), (46, 34), (62, 42), (72, 66), (70, 122)], "#07050f", bevel=0, noise=0.0)
    col = "#f4e08a"
    if symbol == "window":
        c.paint(c.stroke([(35, 16), (57, 16), (57, 32), (35, 32), (35, 16)], 2.2), col)
        c.paint(c.stroke([(46, 16), (46, 32)], 1.6), col)
        c.paint(c.stroke([(35, 24), (57, 24)], 1.6), col)
    elif symbol == "door":
        c.paint(c.stroke([(38, 34), (38, 12), (54, 12), (54, 34)], 2.4), col)
        c.paint(c.ellipse(50, 24, 1.8, 1.8), col)
    else:
        c.paint(c.ellipse(46, 23, 7, 7), col)
        for a in range(0, 360, 45):
            t = math.radians(a)
            c.paint(c.stroke([(46 + math.cos(t) * 10, 23 + math.sin(t) * 10),
                              (46 + math.cos(t) * 15, 23 + math.sin(t) * 15)], 2.0), col)
    c.glow(46, 23, 20, "#ffd86a", 0.35, 1.5)


@prop("alcove_window", 92, 124, outline=False)
def alcove_window(c):
    alcove(c, "window")


@prop("alcove_door", 92, 124, outline=False)
def alcove_door(c):
    alcove(c, "door")


@prop("alcove_sun", 92, 124, outline=False)
def alcove_sun(c):
    alcove(c, "sun")


@prop("purge_console", 156, 166)
def purge_console(c):
    shadow(c, 78, 162, 70, 5)
    shape(c, [(24, 160), (34, 72), (122, 72), (132, 160)], "#4a4038", bevel=8, noise=0.3)
    shape(c, [(16, 78), (30, 52), (126, 52), (140, 78)], "#5a5048", bevel=6, noise=0.3)
    for i in range(7):
        x = 36 + i * 13
        c.paint(c.poly([(x, 140), (x + 7, 140), (x - 1, 154), (x - 8, 154)]), "#b88a1e")
    box(c, 40, 90, 76, 34, "#8c2a22", r=3, bevel=3)
    label(c, 78, 101, "FURNACE", 13, "#efe6d6")
    label(c, 78, 116, "PURGE", 13, "#efe6d6")
    box(c, 68, 44, 20, 14, "#2a2d31", r=3, bevel=3)
    c.paint(c.capsule((78, 52), (108, 12), 5, 5), "#9aa1a9", bevel=5, light=KEY)
    c.paint(c.ellipse(110, 11, 10, 10), "#c2463a", bevel=8, light=KEY, shade=1.3)
    led(c, 36, 64, "#e0463c", 3.4, 16)


@prop("sit_stone", 140, 58, outline=False)
def sit_stone(c):
    shadow(c, 70, 54, 62, 4)
    shape(c, [(12, 54), (20, 30), (48, 20), (96, 22), (122, 32), (130, 54)], "#3a3450", bevel=14, noise=0.35, ns=4,
          smooth=True)
    shape(c, [(34, 28), (58, 18), (92, 20), (108, 32), (70, 36)], "#6a5a40", bevel=6, noise=0.3, smooth=True)
    crystal(c, 126, 52, 0.5, 24, 5, 0.3)


# ------------------------------------------------------------------- signs
SIGNS = {"security": "SECURITY", "reception": "RECEPTION", "offices": "OFFICES", "labs": "LABORATORIES  •  L2",
         "archives": "ARCHIVE", "medical": "MEDICAL WING", "storage": "STORAGE", "tunnels": "MAINTENANCE",
         "power": "POWER STATION", "restricted": "LEVEL 4  •  RESTRICTED", "observation": "OBSERVATION",
         "lift": "LIFT", "exit": "WAY OUT", "stairs": "SERVICE STAIRS"}


def make_sign(key, text):
    w = max(96, int(len(text) * 10.5) + 40)

    def fn(c):
        restricted = key == "restricted"
        box(c, 2, 2, w - 4, 34, "#7c1f1f" if restricted else "#23343a", r=4, bevel=4, noise=0.2)
        label(c, w / 2, 19, text, 15, "#e8e1cf")
        screw(c, 10, 19)
        screw(c, w - 10, 19)
    PROPS["sign_" + key] = (w, 38, fn, True)


for _k, _t in SIGNS.items():
    make_sign(_k, _t)


def build():
    sizes = {}
    for name, (w, h, fn, outline) in PROPS.items():
        c = Canvas(w, h, ss=2)
        fn(c)
        if outline:
            c.outline("#07080b", 1.0, 0.75)
        c.save(f"props/{name}.png")
        sizes[name] = [w, h]
    with open(os.path.join(ASSETS, "props", "props.json"), "w", encoding="utf-8") as f:
        json.dump(sizes, f, indent=0, sort_keys=True)
    print(f"{len(sizes)} props done")


if __name__ == "__main__":
    build()
