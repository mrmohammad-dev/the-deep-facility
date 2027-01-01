"""Painted dialogue portraits with facial expressions (256x256).

Run: python3 tools/art/portraits.py
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import Canvas, hex_rgb, mix  # noqa: E402

KEY = (-0.62, -0.55, 0.55)

PEOPLE = {
    "elias": dict(skin="#c69478", hair="#2c211e", eyes="#4d5a63", coat="#2c3d61", bg="#1c2638", rim="#7f9fd2",
                  style="messy", scarf="#c99a2f", jaw=1.0),
    "victor": dict(skin="#b4866f", hair="#9a958d", eyes="#5d6e72", coat="#3b3d45", bg="#22242a", rim="#8b9bb4",
                   style="cap", beard="#b0aca3", hat="#5d5b55", jaw=1.12, age=True),
    "jonah": dict(skin="#c9987d", hair="#3f332c", eyes="#5b4c3a", coat="#d8d1bf", bg="#2e261f", rim="#d0a070",
                  style="swept", glasses=True, shirt="#8c4a32", jaw=0.96, stubble=True, age=True),
    "okafor": dict(skin="#73483a", hair="#1a1310", eyes="#2d1b12", coat="#e2ddd0", bg="#2b1c2a", rim="#b987b4",
                   style="up", shirt="#5e2c4b", jaw=0.92),
    "petra": dict(skin="#cb9d83", hair="#7b4b2b", eyes="#4c6a52", coat="#7b9b93", bg="#1c2a28", rim="#8fc9b8",
                  style="bun", jaw=0.9),
    "sayle": dict(skin="#c8a08c", hair="#b9b2a6", eyes="#77838c", coat="#1f2127", bg="#17181d", rim="#c7c9d6",
                  style="slick", shirt="#e8e6e0", jaw=1.04, tie="#6c1f24", age=True),
    "ortiz": dict(skin="#a96f50", hair="#171210", eyes="#2b1a10", coat="#2f3a33", bg="#1d241f", rim="#86b394",
                  style="guard", hat="#29332e", moustache="#1d1512", jaw=1.08),
    "clara": dict(skin="#d3a58c", hair="#4a2d1f", eyes="#56707a", coat="#8d6b4f", bg="#33261c", rim="#f0bd7a",
                  style="long", jaw=0.9),
    "child": dict(skin="#d2a389", hair="#35271f", eyes="#4d5a63", coat="#9db2c9", bg="#1f2a36", rim="#a9c6ec",
                  style="messy", jaw=0.82, child=True),
}

EXPRESSIONS = {
    "elias": ["neutral", "afraid", "sad", "determined"],
    "victor": ["neutral", "angry", "sad", "tired"],
    "jonah": ["neutral", "warm", "desperate"],
    "okafor": ["neutral", "angry"],
    "petra": ["neutral"],
    "sayle": ["neutral"],
    "ortiz": ["neutral"],
    "clara": ["warm"],
    "child": ["neutral"],
}

# (brow inner dy, brow outer dy, eye openness, mouth curve, mouth open, pupil size)
FACE = {
    "neutral": (0.0, 0.0, 1.0, 0.0, 0.0, 1.0),
    "afraid": (-8.0, -1.0, 1.55, -2.5, 6.0, 0.72),
    "sad": (-6.5, 3.0, 0.82, -4.5, 0.0, 1.0),
    "determined": (5.0, -2.0, 0.82, -0.8, 0.0, 1.0),
    "angry": (7.0, -4.0, 0.9, -3.0, 3.0, 0.9),
    "tired": (-1.0, 2.0, 0.55, -1.8, 0.0, 1.0),
    "warm": (-2.0, -1.0, 0.78, 5.0, 0.0, 1.1),
    "desperate": (-9.0, 2.0, 1.25, -5.0, 8.0, 0.85),
}


def portrait(name, expr):
    look = PEOPLE[name]
    c = Canvas(256, 256, ss=3)
    brow_in, brow_out, openness, curve, gape, pupil = FACE[expr]
    cx = 128.0
    jaw = look["jaw"]
    child = look.get("child", False)
    skin = look["skin"]
    hair = look["hair"]

    c.paint(c.rect(0, 0, 256, 256), mix(look["bg"], "#000000", 0.1), gradient=mix(look["bg"], "#000000", 0.62))
    c.glow(60, 70, 190, look["bg"], 0.9, 1.3)
    c.glow(40, 60, 150, look["rim"], 0.14, 1.5)

    style = look["style"]
    if style == "long":
        c.paint(c.smooth([(62, 118), (70, 52), (128, 28), (188, 54), (196, 120), (208, 214), (168, 232),
                          (88, 232), (48, 212)], 8), hair, bevel=34, light=KEY, noise=0.2, noise_scale=1.6, seed=2)

    # shoulders
    coat = look["coat"]
    c.paint(c.smooth([(14, 262), (34, 214), (78, 192), (128, 204), (178, 192), (222, 214), (242, 262)], 8), coat,
            bevel=34, light=KEY, shade=0.9, noise=0.1, noise_scale=3.0, seed=3, rim=look["rim"], rim_width=3.0,
            rim_dir=(1.0, -0.4))
    if look.get("shirt"):
        c.paint(c.poly([(104, 196), (128, 244), (152, 196), (146, 262), (110, 262)]), look["shirt"], bevel=6,
                light=KEY)
    if look.get("tie"):
        c.paint(c.poly([(122, 204), (134, 204), (138, 262), (118, 262)]), look["tie"], bevel=5, light=KEY)
    c.paint(c.stroke([(92, 198), (118, 250)], 3.0), mix(coat, "#000000", 0.45))
    c.paint(c.stroke([(164, 198), (138, 250)], 3.0), mix(coat, "#000000", 0.45))

    # neck
    c.paint(c.capsule((128, 150), (128, 200), 24 * jaw, 27 * jaw), mix(skin, "#000000", 0.12), bevel=22,
            light=KEY, noise=0.05)
    c.soft(c.ellipse(132, 178, 30, 14), "#1a0f10", 7.0, alpha=0.55, clip_to_alpha=True)

    # head
    hw = 47.0 * (1.04 if child else 1.0)
    top = 52.0 if not child else 60.0
    chin = 186.0 if not child else 180.0
    head = [(cx, top), (cx + hw * 0.82, top + 16), (cx + hw, 104), (cx + hw * 0.95, 132),
            (cx + hw * 0.74 * jaw, 162), (cx + hw * 0.34 * jaw, chin - 3), (cx, chin),
            (cx - hw * 0.34 * jaw, chin - 3), (cx - hw * 0.74 * jaw, 162), (cx - hw * 0.95, 132), (cx - hw, 104),
            (cx - hw * 0.82, top + 16)]
    for side in (-1, 1):
        c.paint(c.ellipse(cx + side * (hw + 1), 122, 8, 15, side * 0.12), skin, bevel=7, light=KEY)
        c.paint(c.ellipse(cx + side * (hw + 1.5), 123, 3.5, 8, side * 0.12), mix(skin, "#4a1f1c", 0.35))
    c.paint(c.smooth(head, 8), skin, bevel=44, light=KEY, shade=0.82, ambient=0.66, noise=0.055, noise_scale=2.0,
            seed=5, rim=look["rim"], rim_width=2.6, rim_dir=(1.0, -0.25))
    # shadow half, cheeks, eye sockets
    c.soft(c.poly([(150, top), (196, 80), (190, 170), (146, 196), (162, 130)]), "#120b12", 12.0, alpha=0.46,
           clip_to_alpha=True)
    for side in (-1, 1):
        c.soft(c.ellipse(cx + side * 29, 139, 12, 8), "#8d3f3a", 6.0, alpha=0.2, clip_to_alpha=True)
        c.soft(c.ellipse(cx + side * 21, 114, 17, 10), "#3a1d1f", 5.0, alpha=0.34, clip_to_alpha=True)
    if look.get("age"):
        line = mix(skin, "#3c1c18", 0.45)
        for side in (-1, 1):
            c.paint(c.stroke([(cx + side * 14, 142), (cx + side * 24, 154), (cx + side * 25, 165)], 1.3), line,
                    alpha=0.6)
            c.paint(c.stroke([(cx + side * 13, 122), (cx + side * 25, 126), (cx + side * 33, 122)], 1.0), line,
                    alpha=0.55)
        c.paint(c.stroke([(108, 82), (128, 79), (150, 83)], 1.1), line, alpha=0.45)
    if look.get("stubble") and expr != "warm":
        c.soft(c.smooth([(cx - 34, 150), (cx, 160), (cx + 34, 150), (cx + 20, 184), (cx, 188), (cx - 20, 184)], 6),
               "#4a3630", 4.0, alpha=0.3, clip_to_alpha=True)

    # eyes
    ey = 116.0 if not child else 120.0
    er = 1.22 if child else 1.0
    for side in (-1, 1):
        ex = cx + side * 21.5
        ry = 5.0 * openness * er
        c.paint(c.ellipse(ex, ey, 10.5 * er, ry), "#d8d0c6" if side < 0 else "#b4aca8")
        ir = min(5.2 * er, ry * 1.3)
        iris = c.ellipse(ex - 1.0, ey, ir, min(ir, ry))
        c.paint(iris, look["eyes"], bevel=3, light=KEY)
        c.paint(c.ellipse(ex - 1.0, ey, 2.6 * er * pupil, min(2.6 * er * pupil, ry * 0.85)), "#0c0809")
        c.paint(c.ellipse(ex - 3.0, ey - 1.8, 1.25, 1.25), "#ffffff", alpha=0.9)
        c.paint(c.stroke([(ex - 11.5 * er, ey + 0.5), (ex - 5, ey - ry - 0.6), (ex + 5, ey - ry - 0.6),
                          (ex + 11.5 * er, ey + 0.2)], 2.3), mix(hair, "#000000", 0.3), alpha=0.95)
        c.paint(c.stroke([(ex - 9, ey + ry - 0.2), (ex, ey + ry + 1.2), (ex + 9, ey + ry - 0.4)], 1.0),
                mix(skin, "#3b1a17", 0.4), alpha=0.8)
        inner = ex - side * 11.0
        outer = ex + side * 13.0
        base = ey - 15.5 - (openness - 1.0) * 4.0
        c.paint(c.stroke([(inner, base + brow_in), ((inner + outer) / 2, base - 3.0 + (brow_in + brow_out) * 0.3),
                          (outer, base + brow_out)], 4.2 if not child else 3.0), mix(hair, "#000000", 0.08),
                alpha=0.95)

    # nose
    tip = 143.0 if not child else 141.0
    c.soft(c.stroke([(133, 115), (136, 130), (139, tip - 2)], 5.0), "#3d1c18", 2.6, alpha=0.4, clip_to_alpha=True)
    c.soft(c.stroke([(123, 112), (122, 132)], 3.0), "#ffe6cf", 2.4, alpha=0.28, clip_to_alpha=True)
    c.paint(c.ellipse(127, tip - 2.5, 7.0, 5.6), mix(skin, "#ffe0c8", 0.08), bevel=6, light=KEY, alpha=0.85)
    for side in (-1, 1):
        c.paint(c.ellipse(cx + side * 6.6, tip + 1.6, 2.5, 1.4, side * -0.4), "#4a221f", alpha=0.85)

    # mouth
    my = 162.0 if not child else 159.0
    w = 17.0 if not child else 13.0
    lip = mix(skin, "#7a2f34", 0.55)
    left, right = (cx - w, my - curve * 0.8), (cx + w, my - curve * 0.8)
    mid_top = (cx, my + curve * 0.25)
    if gape > 0.5:
        c.paint(c.smooth([left, (cx - 7, my - 2), mid_top, (cx + 7, my - 2), right, (cx + 8, my + gape * 0.8),
                          (cx, my + gape), (cx - 8, my + gape * 0.8)], 6), "#2a1013")
        c.paint(c.stroke([(cx - 9, my - 0.6), (cx, my + 0.6), (cx + 9, my - 0.6)], 2.0), "#cdc3b8", alpha=0.8)
    c.paint(c.stroke([left, (cx - 6, my - 1.6 + curve * 0.15), mid_top, (cx + 6, my - 1.6 + curve * 0.15),
                      right], 2.6), mix(lip, "#200a0c", 0.35))
    c.paint(c.smooth([(cx - w * 0.62, my + 3.4 + gape), (cx, my + 2.2 + gape + curve * 0.2),
                      (cx + w * 0.62, my + 3.4 + gape), (cx, my + 8.2 + gape)], 6), lip, bevel=5, light=KEY,
            alpha=0.82)
    c.soft(c.ellipse(cx, my + 14 + gape, 13, 4), "#341713", 2.5, alpha=0.3, clip_to_alpha=True)

    if look.get("moustache"):
        c.paint(c.smooth([(cx - 24, my + 3), (cx - 9, my - 9), (cx, my - 6), (cx + 9, my - 9), (cx + 24, my + 3),
                          (cx + 8, my - 1), (cx - 8, my - 1)], 6), look["moustache"], bevel=5, light=KEY,
                noise=0.25, noise_scale=1.0)
    if look.get("beard"):
        c.paint(c.smooth([(cx - 44, 134), (cx - 30, 156), (cx - 18, my - 7), (cx, my - 4), (cx + 18, my - 7),
                          (cx + 30, 156), (cx + 44, 134), (cx + 40, 176), (cx + 22, 202), (cx, 208),
                          (cx - 22, 202), (cx - 40, 176)], 8), look["beard"], bevel=20, light=KEY, noise=0.3,
                noise_scale=1.1, seed=8)
        c.paint(c.stroke([(cx - 13, my + 1.5 - curve * 0.4), (cx, my + 0.5), (cx + 13, my + 1.5 - curve * 0.4)],
                         3.2), "#4e3632")

    # hair
    def locks(pts, bevel=20, seed=9):
        c.paint(c.smooth(pts, 8), hair, bevel=bevel * 0.6, light=KEY, shade=0.7, ambient=0.85, noise=0.24, noise_scale=1.5,
                seed=seed, rim=look["rim"], rim_width=2.0, rim_dir=(1.0, -0.3))

    if style == "messy":
        d = 8 if child else 0
        locks([(78, 112 + d), (74, 70 + d), (92, 46 + d), (122, 36 + d), (158, 42 + d), (180, 64 + d),
               (180, 110 + d), (170, 84 + d), (150, 74 + d), (140, 84 + d), (122, 70 + d), (108, 84 + d),
               (100, 76 + d), (86, 90 + d)])
    elif style == "swept":
        locks([(80, 108), (76, 66), (96, 40), (132, 32), (170, 46), (184, 76), (178, 108), (170, 78), (142, 62),
               (112, 66), (90, 80)])
    elif style == "up":
        locks([(80, 112), (76, 68), (96, 46), (128, 38), (160, 46), (180, 70), (176, 112), (166, 80), (128, 64),
               (90, 80)], seed=12)
        c.paint(c.ellipse(130, 36, 30, 20), hair, bevel=18, light=KEY, noise=0.3, noise_scale=1.0, seed=13)
    elif style == "bun":
        locks([(80, 116), (78, 66), (100, 46), (134, 40), (166, 52), (180, 78), (176, 118), (164, 80), (124, 68),
               (94, 84)])
        c.paint(c.ellipse(178, 58, 20, 20), hair, bevel=18, light=KEY, noise=0.25, noise_scale=1.2, seed=14)
    elif style == "slick":
        locks([(80, 100), (82, 62), (104, 46), (136, 44), (166, 54), (178, 100), (166, 70), (130, 58), (96, 68)],
              bevel=12)
    elif style == "long":
        locks([(76, 140), (74, 74), (96, 44), (130, 34), (168, 46), (184, 78), (182, 142), (170, 92), (146, 66),
               (116, 80), (90, 100)])
    elif style in ("cap", "guard"):
        locks([(79, 122), (80, 88), (92, 84), (90, 108)], bevel=6)
        locks([(177, 122), (176, 88), (164, 84), (166, 108)], bevel=6, seed=10)
        hat = look["hat"]
        c.paint(c.smooth([(76, 84), (80, 52), (108, 36), (148, 36), (178, 54), (182, 84), (128, 74)], 8), hat,
                bevel=22, light=KEY, noise=0.18, noise_scale=1.2, seed=15, rim=look["rim"])
        c.paint(c.smooth([(72, 88), (128, 76), (188, 90), (184, 96), (128, 86), (74, 96)], 8),
                mix(hat, "#000000", 0.25), bevel=5, light=KEY)
        if style == "guard":
            c.paint(c.ellipse(128, 58, 9, 10), "#c2a35a", bevel=6, light=KEY)
        c.soft(c.poly([(82, 92), (176, 92), (168, 106), (90, 106)]), "#160d10", 5.0, alpha=0.38,
               clip_to_alpha=True)

    if look.get("glasses"):
        for side in (-1, 1):
            ex = cx + side * 21.5
            pts = [(ex + math.cos(i / 32 * math.tau) * 17, ey + 1 + math.sin(i / 32 * math.tau) * 15)
                   for i in range(33)]
            c.paint(c.ellipse(ex, ey + 1, 17, 15), "#cfe4ee", alpha=0.09)
            c.paint(c.stroke(pts, 2.4), "#4a3c28")
            c.paint(c.stroke([(ex - 9, ey - 7), (ex - 3, ey - 11)], 1.8), "#ffffff", alpha=0.55)
        c.paint(c.stroke([(cx - 5, ey - 1), (cx, ey - 4), (cx + 5, ey - 1)], 2.2), "#4a3c28")
    if look.get("scarf"):
        col = look["scarf"]
        c.paint(c.smooth([(80, 196), (104, 184), (128, 196), (154, 184), (178, 196), (168, 222), (128, 230),
                          (88, 222)], 8), col, bevel=18, light=KEY, noise=0.14, noise_scale=1.6, seed=16)
        for y in (202, 213):
            c.paint(c.stroke([(90, y), (128, y + 9), (168, y - 1)], 2.2), mix(col, "#000000", 0.35))
    _frame(c, look["rim"])
    c.grain(0.05, 0.9, 20)
    return c


def _frame(c, rim):
    for x, y, w, h in ((0, 0, 256, 3), (0, 253, 256, 3), (0, 0, 3, 256), (253, 0, 3, 256)):
        c.paint(c.rect(x, y, w, h), mix(rim, "#000000", 0.4))


def other_portrait(expr):
    """The one below: a bone face, crystal crown, two cold pins of light."""
    c = Canvas(256, 256, ss=3)
    c.paint(c.rect(0, 0, 256, 256), "#140f24", gradient="#05040a")
    c.glow(128, 120, 150, "#4a3b9b", 0.55, 1.4)
    for i, (x, y, ang, ln, w) in enumerate(((86, 70, -0.7, 74, 12), (170, 72, 0.75, 70, 12), (108, 58, -0.25, 52, 9),
                                             (148, 56, 0.2, 62, 10), (74, 120, -1.3, 46, 8),
                                             (184, 118, 1.3, 50, 8), (128, 52, -0.02, 40, 7))):
        d = (math.sin(ang), -math.cos(ang))
        n = (-d[1], d[0])
        tip = (x + d[0] * ln, y + d[1] * ln)
        c.paint(c.poly([(x + n[0] * w, y + n[1] * w), tip, (x - n[0] * w, y - n[1] * w)]),
                mix("#7b6fd0", "#cfe8ff", (i % 3) * 0.2), bevel=6, light=KEY, shade=1.3)
    c.paint(c.capsule((128, 160), (124, 262), 20, 30), "#aaa6a4", bevel=18, light=KEY, noise=0.12)
    tilt = 0.16 if expr == "still" else -0.1
    ca, sa = math.cos(tilt), math.sin(tilt)

    def H(x, y):
        return (128 + x * ca - y * sa, 118 + x * sa + y * ca)

    jaw = 0 if expr == "still" else 22
    skull = [H(-58, -26), H(-38, -62), H(4, -74), H(46, -58), H(60, -18), H(48, 30), H(28, 62 + jaw),
             H(0, 74 + jaw), H(-28, 62 + jaw), H(-50, 30)]
    c.paint(c.smooth(skull, 8), "#d5d1cc", bevel=56, light=KEY, shade=1.0, noise=0.11, noise_scale=2.4, seed=7,
            rim="#9a88f0", rim_width=4.0, rim_dir=(1.0, -0.3))
    for side in (-1, 1):
        ex, ey = side * 24, -6
        c.soft(c.ellipse(*H(ex, ey), 25, 27, tilt), "#4a3f66", 7.0, alpha=0.6, clip_to_alpha=True)
        c.paint(c.ellipse(*H(ex, ey), 15, 21, tilt - side * 0.3), "#07060b")
        c.glow(*H(ex + 2, ey + 3), 15, "#a8ecff", 0.7, 2.0)
        c.paint(c.ellipse(*H(ex + 2, ey + 3), 2.6, 2.6), "#f4ffff")
    for pts in (((-6, -70), (4, -46), (-4, -34), (6, -22)), ((-48, 6), (-36, 18), (-40, 34)),
                ((30, 36), (24, 48), (32, 56))):
        c.paint(c.stroke([H(*p) for p in pts], 1.7), "#6a5bc0", alpha=0.75)
    if expr == "still":
        c.paint(c.stroke([H(-18, 40), H(-4, 43), H(10, 40), H(20, 36)], 2.2), "#55495f", alpha=0.8)
    else:
        c.paint(c.smooth([H(-20, 34), H(20, 32), H(14, 56), H(0, 66), H(-14, 56)], 8), "#0a0710")
        c.glow(*H(0, 50), 18, "#7b6fd0", 0.55, 1.6)
    _frame(c, "#8f7fe6")
    c.grain(0.06, 0.9, 22)
    return c


def build():
    for name, exprs in EXPRESSIONS.items():
        for expr in exprs:
            portrait(name, expr).save(f"characters/portraits/{name}_{expr}.png")
    for expr in ("still", "reaching"):
        other_portrait(expr).save(f"characters/portraits/eli_{expr}.png")
    print("portraits done")


if __name__ == "__main__":
    build()
