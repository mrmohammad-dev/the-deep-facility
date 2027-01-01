"""Inventory icons, the seven crayon drawings and the touch-control pictograms.

Run: python3 tools/art/items.py
"""
from __future__ import annotations

import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import Canvas, font, periodic_noise  # noqa: E402

KEY = (-0.4, -0.75, 0.52)
BOLD = "DejaVuSansCondensed-Bold.ttf"
MONO = "DejaVuSansMono.ttf"


def box(c, x, y, w, h, color, r=3, bevel=4.0, noise=0.12, ns=3.0, seed=0, alpha=1.0, gradient=None):
    c.paint(c.rect(x, y, w, h, r), color, bevel=bevel, light=KEY, noise=noise, noise_scale=ns, seed=seed, alpha=alpha,
            gradient=gradient)


def poly(c, pts, color, bevel=4.0, noise=0.12, smooth=False, seed=0):
    m = c.smooth(pts, 6) if smooth else c.poly(pts)
    c.paint(m, color, bevel=bevel, light=KEY, noise=noise, noise_scale=3, seed=seed)


def text(c, x, y, s, size, color, fnt=BOLD, alpha=1.0):
    c.paint(c.text(x, y, s, fnt, size), color, alpha=alpha)


# --------------------------------------------------------------------- icons
def flashlight(c):
    poly(c, [(20, 88), (70, 42), (86, 58), (36, 104)], "#2e3238", bevel=10)
    poly(c, [(66, 38), (84, 20), (110, 46), (90, 62)], "#3d434b", bevel=9)
    c.paint(c.stroke([(85, 21), (109, 45)], 7), "#ffe9a8")
    c.glow(100, 30, 26, "#ffe9a8", 0.55, 1.4)
    box(c, 40, 66, 16, 9, "#c2463a", r=3, bevel=3)
    for i in range(4):
        c.paint(c.stroke([(28 + i * 6, 90 - i * 6), (36 + i * 6, 98 - i * 6)], 2.4), "#15171a")


def card_jonah(c):
    box(c, 14, 30, 100, 70, "#d9d4c2", r=8, bevel=5)
    box(c, 14, 30, 100, 18, "#2b3d52", r=6, bevel=3)
    text(c, 64, 39, "ORRIN DEEP", 11, "#e8e1cf")
    box(c, 22, 56, 30, 36, "#a99a7e", r=2, bevel=2)
    c.paint(c.ellipse(37, 68, 7, 8), "#cbbba0")
    poly(c, [(26, 92), (30, 80), (44, 80), (48, 92)], "#8c7c66", bevel=2)
    text(c, 82, 60, "DR. J. MARSH", 8.5, "#2a2a2e")
    text(c, 82, 74, "LEVEL 4", 9, "#8a2418")
    for i, x in enumerate(range(58, 108, 3)):
        c.paint(c.rect(x, 82, 1 + (i % 3 == 0), 10), "#26262a")


def photo(c):
    poly(c, [(16, 22), (106, 12), (114, 104), (24, 116)], "#e6e0cc", bevel=2)
    poly(c, [(24, 30), (99, 22), (105, 94), (30, 103)], "#3b4350", bevel=0)
    poly(c, [(42, 96), (40, 50), (88, 46), (92, 92)], "#232830", bevel=2)
    poly(c, [(50, 94), (49, 58), (80, 56), (82, 91)], "#4d5661", bevel=4)
    c.paint(c.stroke([(65, 57), (66, 93)], 2), "#1a1e24")
    c.glow(76, 46, 9, "#64e08a", 0.7, 1.4)
    text(c, 72, 108, "11·10·26", 9, "#a8452f", MONO)


def keycard_l2(c):
    box(c, 14, 30, 100, 70, "#2f7a6a", r=8, bevel=5)
    box(c, 14, 44, 100, 14, "#151718", r=0, bevel=1)
    box(c, 24, 66, 22, 18, "#d9b85a", r=3, bevel=3)
    for y in (71, 75, 79):
        c.paint(c.rect(26, y, 18, 1.2), "#8a6a24")
    text(c, 78, 70, "A. OKAFOR", 10, "#eef5ef")
    text(c, 78, 83, "NEUROLOGY", 8, "#cfe6dc")
    text(c, 100, 38, "L2", 11, "#eef5ef")


def medical_key(c):
    c.paint(c.ellipse(38, 46, 22, 22), "#c9a35a", bevel=8, light=KEY, shade=1.2)
    c.paint(c.ellipse(38, 46, 9, 9), "#26211a")
    c.paint(c.capsule((52, 60), (100, 104), 6, 6), "#c9a35a", bevel=6, light=KEY, shade=1.2)
    for a, b in (((84, 90), (96, 78)), ((94, 99), (108, 85))):
        c.paint(c.stroke([a, b], 8), "#c9a35a")
    c.paint(c.stroke([(28, 28), (64, 12), (84, 24)], 2), "#b9b09a")
    poly(c, [(74, 16), (112, 20), (108, 46), (72, 42)], "#e8e0c8", bevel=2)
    text(c, 91, 31, "PAED.", 9, "#3a3428")


def splicing_kit(c):
    box(c, 14, 50, 100, 54, "#4a5a68", r=6, bevel=8)
    box(c, 22, 60, 84, 16, "#20262c", r=2, bevel=2)
    c.paint(c.stroke([(26, 68), (102, 68)], 3), "#8a5a3a")
    c.paint(c.stroke([(60, 60), (68, 76)], 1.6), "#e8eef2")
    poly(c, [(26, 40), (58, 18), (66, 26), (34, 48)], "#c9ced4", bevel=3)
    poly(c, [(56, 18), (74, 12), (78, 20), (64, 26)], "#8a2a22", bevel=4)
    c.paint(c.ellipse(92, 36, 14, 14), "#c9b98a", bevel=6, light=KEY)
    c.paint(c.ellipse(92, 36, 5, 5), "#20262c")
    text(c, 64, 90, "SPLICE", 10, "#d5dade")


def cassette(c, broken):
    box(c, 12, 30, 104, 68, "#3f4048", r=7, bevel=6)
    box(c, 20, 37, 88, 26, "#e2d9bf", r=2, bevel=1, noise=0.08)
    text(c, 64, 46, "7th MORNING", 11, "#2b3d6b", "TeXGyreChorus-MediumItalic.otf")
    c.paint(c.rect(24, 55, 80, 2), "#a8452f")
    box(c, 32, 66, 64, 20, "#20212a", r=8, bevel=2)
    for x in (46, 82):
        c.paint(c.ellipse(x, 76, 8, 8), "#c9c2ae", bevel=2, light=KEY)
        for a in range(0, 360, 60):
            t = math.radians(a)
            c.paint(c.ellipse(x + math.cos(t) * 4.6, 76 + math.sin(t) * 4.6, 1.4, 1.4), "#20212a")
    poly(c, [(36, 98), (44, 88), (84, 88), (92, 98)], "#2e2f36", bevel=2)
    if broken:
        for pts in ([(58, 96), (50, 106), (40, 104), (28, 118)], [(70, 96), (82, 108), (76, 114), (94, 120)]):
            c.paint(c.stroke(pts, 2.4), "#8a5a3a")
    else:
        box(c, 58, 90, 12, 7, "#cfe6f2", r=1, bevel=1)


def tape_damaged(c):
    cassette(c, True)


def tape_lullaby(c):
    cassette(c, False)


def fuse(c):
    c.paint(c.capsule((34, 94), (94, 34), 17, 17), "#e6e0cd", bevel=17, light=KEY, noise=0.08)
    for a, b in (((31, 97), (39, 89)), ((89, 39), (97, 31))):
        c.paint(c.capsule(a, b, 18.5, 18.5), "#b9a35a", bevel=14, light=KEY, shade=1.1)
    c.paint(c.text(64, 64, "63A", MONO, 12), "#7a2418")


def victor_badge(c):
    poly(c, [(64, 10), (108, 24), (104, 76), (64, 118), (24, 76), (20, 24)], "#8a7a4a", bevel=10)
    poly(c, [(64, 18), (100, 30), (96, 73), (64, 108), (32, 73), (28, 30)], "#2b3038", bevel=6)
    box(c, 46, 36, 36, 42, "#b9ad92", r=2, bevel=2)
    c.paint(c.ellipse(64, 52, 9, 11), "#cfa58c", bevel=5, light=KEY, shade=0.5)
    poly(c, [(55, 46), (58, 38), (70, 38), (74, 47), (66, 43)], "#4a3a2c", bevel=2)
    poly(c, [(48, 78), (54, 66), (74, 66), (80, 78)], "#2b3d52", bevel=3)
    text(c, 64, 88, "SECURITY", 10, "#e8d8a0")
    text(c, 64, 99, "CHIEF", 8, "#e8d8a0")


def drawing_icon(c):
    poly(c, [(22, 16), (102, 20), (98, 112), (18, 106)], "#e8e0c4", bevel=2, noise=0.18)
    c.paint(c.ellipse(78, 40, 12, 12), "#e8b42a")
    for a in range(0, 360, 45):
        t = math.radians(a)
        c.paint(c.stroke([(78 + math.cos(t) * 16, 40 + math.sin(t) * 16),
                          (78 + math.cos(t) * 23, 40 + math.sin(t) * 23)], 3), "#e8b42a")
    for x, h in ((44, 40), (70, 26)):
        top = 98 - h
        c.paint(c.stroke([(x, top), (x, 86)], 3.4), "#2a4a9a")
        c.paint(c.stroke([(x - 9, 98), (x, 84), (x + 9, 98)], 3.4), "#2a4a9a")
        c.paint(c.stroke([(x - 11, top + 16), (x, top + 8), (x + 11, top + 16)], 3.4), "#2a4a9a")
        c.paint(c.ellipse(x, top - 8, 8, 8), "#8a3a2a")


ICONS = {"flashlight": flashlight, "card_jonah": card_jonah, "photo": photo, "keycard_l2": keycard_l2,
         "medical_key": medical_key, "splicing_kit": splicing_kit, "tape_damaged": tape_damaged,
         "tape_lullaby": tape_lullaby, "fuse": fuse, "victor_badge": victor_badge, "drawing": drawing_icon}


# ------------------------------------------------------------------ drawings
class Crayon:
    """Draws wobbly, grainy strokes onto a layer that is later pressed onto paper."""

    def __init__(self, w, h, seed):
        self.c = Canvas(w, h, ss=2)
        self.rnd = random.Random(seed)
        self.seed = seed

    def line(self, pts, color, width=6.0):
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 7))
            for i in range(n):
                t = i / n
                out.append((x0 + (x1 - x0) * t + self.rnd.uniform(-1.6, 1.6),
                            y0 + (y1 - y0) * t + self.rnd.uniform(-1.6, 1.6)))
        out.append(pts[-1])
        self.c.paint(self.c.stroke(out, width), color, alpha=0.92)
        self.c.paint(self.c.stroke([(x + 1.8, y - 1.4) for x, y in out], width * 0.45), color, alpha=0.6)

    def circle(self, cx, cy, r, color, width=6.0, fill=None):
        if fill:
            for y in range(int(cy - r) + 4, int(cy + r) - 2, 6):
                half = math.sqrt(max(0.0, r * r - (y - cy) ** 2))
                self.line([(cx - half + 2, y + 2), (cx + half - 2, y - 3)], fill, 5.0)
        pts = [(cx + math.cos(i / 20 * math.tau) * r, cy + math.sin(i / 20 * math.tau) * r) for i in range(22)]
        self.line(pts, color, width)

    def scribble(self, x0, y0, x1, y1, color, step=9, width=6.0):
        y = y0
        while y < y1:
            self.line([(x0 + self.rnd.uniform(-3, 3), y + 4), (x1 + self.rnd.uniform(-3, 3), y - 3)], color, width)
            y += step

    def write(self, x, y, s, color, size=26):
        cx = x
        for ch in s:
            if ch == " ":
                cx += size * 0.42
                continue
            k = size * self.rnd.uniform(0.92, 1.1)
            self.c.paint(self.c.text(cx, y + self.rnd.uniform(-3, 3), ch, BOLD, k, "ls"), color, alpha=0.93)
            cx += font(BOLD, int(k)).getlength(ch) + size * 0.09

    def person(self, x, foot, height, color, arm=None):
        head = height * 0.17
        neck = foot - height + head * 2
        hip = foot - height * 0.36
        self.circle(x, neck - head, head, color, 5)
        self.line([(x, neck), (x, hip)], color)
        self.line([(x - height * 0.14, foot), (x, hip), (x + height * 0.14, foot)], color)
        sh = neck + height * 0.1
        if arm is None:
            self.line([(x - height * 0.18, hip), (x, sh), (x + height * 0.18, hip)], color)
        else:
            self.line([(x - arm[0] * 0.5, sh + 24), (x, sh), arm and (x + arm[0], sh + arm[1])], color)
        for dx in (-head * 0.35, head * 0.35):
            self.c.paint(self.c.ellipse(x + dx, neck - head * 1.15, 2.4, 2.4), color)
        self.line([(x - head * 0.4, neck - head * 0.55), (x, neck - head * 0.35), (x + head * 0.4, neck - head * 0.55)],
                  color, 2.6)

    def press(self, rel):
        w, h = self.c.w, self.c.h
        paper = Canvas(w, h, ss=2)
        paper.paint(paper.rect(4, 4, w - 8, h - 8, 3), "#ece4ca", bevel=2, light=KEY, noise=0.05, noise_scale=3)
        paper.paint(paper.rect(4, h * 0.5, w - 8, 1.4), "#c9bfa2", alpha=0.6)
        grain = periodic_noise(self.c.H, self.c.W, 2.2, self.seed + 5, 2)
        big = periodic_noise(self.c.H, self.c.W, 14, self.seed + 6, 2)
        self.c.a = self.c.a * np.clip(0.86 + grain * 0.75 + big * 0.2, 0.18, 1.0).astype(np.float32)
        paper.over((slice(0, paper.H), slice(0, paper.W)), self.c.rgb, self.c.a * (paper.a > 0.5))
        paper.save(rel)


def drawing_1():
    k = Crayon(400, 300, 101)
    k.c.paint(k.c.rect(10, 10, 380, 240), "#20284a", alpha=0.8)
    k.scribble(14, 16, 386, 250, "#2a3466", 10)
    for x, y, tx, ty in ((168, 118, 330, 60), (250, 190, 56, 214)):
        k.c.paint(k.c.poly([(x, y), (tx, ty - 34), (tx + 8, ty + 34)]), "#f2d25a", alpha=0.75)
    k.person(128, 242, 190, "#f2efe2", arm=(40, 18))
    k.person(280, 242, 112, "#f2efe2", arm=(-32, 22))
    k.write(66, 284, "WE PLAY IN THE DARK", "#1a1a22", 21)
    k.press("ui/drawings/drawing_1.png")


def drawing_2():
    k = Crayon(400, 300, 102)
    cols = ["#b0342a", "#2a6a3a", "#2a4a9a", "#8a5a1a", "#6a2a7a"]
    for row, y in enumerate((70, 130, 190)):
        x = 150
        i = row
        while x < 372:
            wdt = 16 + (i * 7) % 12
            k.scribble(x, y, x + wdt - 6, y + 52, cols[i % 5], 8, 5)
            x += wdt
            i += 1
        k.line([(142, y + 56), (380, y + 56)], "#5a3a1a", 7)
    k.line([(142, 60), (142, 252)], "#5a3a1a", 7)
    k.line([(22, 232), (128, 232)], "#2a2a32", 6)
    k.circle(34, 212, 17, "#2a2a32")
    k.line([(52, 218), (112, 226), (130, 216)], "#2a4a9a", 9)
    for dx in (28, 42):
        k.line([(dx - 4, 210), (dx + 4, 210)], "#2a2a32", 3)
    k.write(34, 160, "SHH", "#b0342a", 34)
    k.press("ui/drawings/drawing_2.png")


def drawing_3():
    k = Crayon(400, 300, 103)
    k.line([(50, 92), (50, 250)], "#4a4a54", 9)
    k.line([(350, 140), (350, 250)], "#4a4a54", 9)
    k.line([(50, 200), (350, 200)], "#4a4a54", 9)
    k.line([(62, 176), (340, 176), (340, 198), (62, 198), (62, 176)], "#2a4a9a", 6)
    for x in (150, 244):
        k.scribble(x, 166, x + 22, 208, "#6a3a1a", 7, 6)
    for x, y, r in ((50, 66, 20), (146, 58, 15), (252, 88, 24), (340, 64, 17), (206, 138, 13), (96, 130, 12),
                    (310, 232, 14)):
        k.circle(x, y, r, "#e0a01a", 5, "#f2c83a")
        for a in range(0, 360, 45):
            t = math.radians(a)
            k.line([(x + math.cos(t) * (r + 6), y + math.sin(t) * (r + 6)),
                    (x + math.cos(t) * (r + 17), y + math.sin(t) * (r + 17))], "#e0a01a", 4)
    k.press("ui/drawings/drawing_3.png")


def drawing_4():
    k = Crayon(400, 300, 104)
    k.scribble(134, 56, 268, 258, "#6a4a2a", 11, 8)
    k.line([(128, 50), (272, 50), (272, 264), (128, 264), (128, 50)], "#3a2814", 8)
    k.line([(200, 52), (200, 262)], "#3a2814", 6)
    for x in (174, 226):
        k.circle(x, 112, 13, "#f2efe2", 5, "#f2efe2")
        k.c.paint(k.c.ellipse(x, 113, 4.5, 4.5), "#111118")
    for x in (186, 214):
        k.c.paint(k.c.ellipse(x, 166, 5, 5), "#e0a01a")
    k.line([(40, 264), (370, 264)], "#2a2a32", 5)
    k.write(286, 112, "GOOD", "#2a4a9a", 24)
    k.write(280, 142, "HIDING", "#2a4a9a", 24)
    k.press("ui/drawings/drawing_4.png")


def drawing_5():
    k = Crayon(400, 300, 105)
    k.line([(78, 112), (200, 26), (322, 112)], "#b0342a", 8)
    k.line([(92, 106), (92, 270), (308, 270), (308, 106)], "#2a2a32", 7)
    k.line([(92, 162), (308, 162)], "#2a2a32", 7)
    k.person(164, 158, 76, "#2a4a9a")
    k.person(236, 266, 76, "#2a4a9a")
    k.scribble(96, 236, 150, 266, "#20202a", 8, 6)
    k.scribble(96, 176, 130, 266, "#20202a", 9, 6)
    k.circle(262, 70, 11, "#e0a01a", 4, "#f2c83a")
    k.write(60, 296, "HE GOT UP FIRST", "#1a1a22", 24)
    k.press("ui/drawings/drawing_5.png")


def drawing_6():
    k = Crayon(400, 300, 106)
    k.line([(30, 208), (372, 208)], "#5a3a1a", 7)
    k.circle(92, 168, 34, "#3a2a1a", 6)
    for x in (80, 108):
        k.circle(x, 166, 11, "#1a1a22", 4)
    k.line([(91, 166), (97, 166)], "#1a1a22", 3)
    k.line([(82, 188), (102, 188)], "#1a1a22", 3)
    k.line([(126, 182), (264, 186)], "#8a8a92", 16)
    k.line([(262, 182), (356, 176)], "#2a4a9a", 9)
    k.line([(262, 194), (356, 204)], "#2a4a9a", 9)
    k.line([(160, 186), (206, 204)], "#8a8a92", 8)
    for i, ch in enumerate("1 2 3"):
        if ch != " ":
            k.write(150 + i * 30, 112 - i * 12, ch, "#b0342a", 34)
    k.write(20, 262, "DAD IS COUNTING", "#1a1a22", 25)
    k.write(96, 290, "VERY SLOW", "#1a1a22", 25)
    k.press("ui/drawings/drawing_6.png")


def drawing_7():
    k = Crayon(400, 300, 107)
    hole = [(128, 222), (112, 150), (142, 76), (202, 50), (262, 78), (290, 152), (272, 222)]
    for y in range(20, 236, 12):
        k.line([(16, y + 6), (108 - max(0, 40 - abs(y - 130)) * 0.2, y)], "#4b3f7a", 8)
        k.line([(296, y + 6), (384, y)], "#4b3f7a", 8)
    k.line([(16, 30), (130, 36), (200, 22), (280, 34), (384, 24)], "#4b3f7a", 14)
    k.scribble(134, 112, 268, 220, "#15131f", 9, 9)
    k.line(hole, "#2a2040", 9)
    k.circle(200, 148, 33, "#e0a01a", 6, "#f2c83a")
    for a in range(0, 360, 36):
        t = math.radians(a)
        k.line([(200 + math.cos(t) * 41, 148 + math.sin(t) * 41), (200 + math.cos(t) * 60, 148 + math.sin(t) * 60)],
               "#f2c83a", 5)
    for x in (189, 211):
        k.c.paint(k.c.ellipse(x, 142, 3.4, 3.4), "#3a2a10")
    k.line([(186, 158), (200, 166), (214, 158)], "#3a2a10", 3.4)
    k.write(26, 270, "MORNING IS", "#1a1a22", 25)
    k.write(150, 294, "WHERE I AM", "#1a1a22", 25)
    k.press("ui/drawings/drawing_7.png")


# ------------------------------------------------------------ touch controls
def touch_icon(name):
    c = Canvas(96, 96, ss=3)
    w = "#f2efe6"
    if name == "use":
        c.paint(c.capsule((44, 20), (44, 58), 6.5), w)
        for x, y in ((57, 38), (68, 43)):
            c.paint(c.capsule((x, y), (x, 62), 6), w)
        c.paint(c.capsule((30, 52), (42, 70), 6.5), w)
        c.paint(c.smooth([(36, 52), (74, 52), (72, 74), (58, 86), (44, 82), (34, 66)], 6), w)
    elif name == "torch":
        c.paint(c.poly([(18, 40), (52, 40), (62, 30), (62, 66), (52, 56), (18, 56)]), w)
        for a, b in (((70, 34), (84, 24)), ((72, 48), (88, 48)), ((70, 62), (84, 72))):
            c.paint(c.stroke([a, b], 6), w)
    elif name == "duck":
        c.paint(c.ellipse(52, 26, 11, 11), w)
        c.paint(c.capsule((44, 42), (34, 60), 9), w)
        c.paint(c.stroke([(34, 60), (60, 62), (56, 82)], 11), w)
        c.paint(c.stroke([(44, 46), (64, 52)], 8), w)
        c.paint(c.stroke([(18, 86), (78, 86)], 5), w)
    elif name == "run":
        c.paint(c.ellipse(58, 17, 10, 10), w)
        c.paint(c.capsule((52, 34), (42, 56), 8), w)
        c.paint(c.stroke([(42, 56), (62, 64), (60, 84)], 9), w)
        c.paint(c.stroke([(42, 56), (30, 72), (14, 70)], 9), w)
        c.paint(c.stroke([(50, 36), (68, 46), (80, 38)], 7), w)
        c.paint(c.stroke([(50, 34), (34, 36), (28, 48)], 7), w)
    elif name == "bag":
        c.paint(c.stroke([(36, 34), (38, 20), (58, 20), (60, 34)], 6), w)
        c.paint(c.rect(22, 30, 52, 54, 12), w)
        c.paint(c.rect(32, 54, 32, 20, 5), "#2a2d33")
        c.paint(c.rect(44, 52, 8, 10, 2), w)
    elif name == "pause":
        c.paint(c.rect(28, 22, 14, 52, 4), w)
        c.paint(c.rect(54, 22, 14, 52, 4), w)
    c.save(f"ui/icons/touch_{name}.png")


def build():
    for name, fn in ICONS.items():
        c = Canvas(128, 128, ss=2)
        fn(c)
        c.outline("#07080b", 1.4, 0.8)
        c.save(f"ui/icons/{name}.png")
    for fn in (drawing_1, drawing_2, drawing_3, drawing_4, drawing_5, drawing_6, drawing_7):
        fn()
    for name in ("use", "torch", "duck", "run", "bag", "pause"):
        touch_icon(name)
    print("items done")


if __name__ == "__main__":
    build()
