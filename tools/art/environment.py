"""Seamless wall and floor tiles, parallax backdrops, light textures and effects.

Walls are 512x616 and tile horizontally; floors are 512x104.
Run: python3 tools/art/environment.py
"""
from __future__ import annotations

import math
import os
import random
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import ASSETS, Canvas, hex_rgb, mix, periodic_noise  # noqa: E402

TW, WH, FH = 512, 616, 104
KEY = (-0.4, -0.75, 0.52)


def wrapped(fn, x):
    for off in (-TW, 0, TW):
        fn(x + off)


def base_wall(color, seed, blotch=0.14, grain=0.07, h=WH):
    c = Canvas(TW, h, ss=2)
    c.rgb[:] = hex_rgb(color)
    c.a[:] = 1.0
    big = periodic_noise(c.H, c.W, 70 * 2, seed, 4)
    fine = periodic_noise(c.H, c.W, 2.5, seed + 1, 2)
    c.shade_field(1.0 + big * blotch + fine * grain)
    return c


def vignette_vertical(c, top=0.42, bottom=0.68, top_end=0.34, bottom_start=0.8):
    t = np.linspace(0, 1, c.H, dtype=np.float32)
    f = np.ones_like(t)
    f = np.where(t < top_end, top + (1 - top) * np.clip(t / top_end, 0, 1) ** 0.8, f)
    f = np.where(t > bottom_start, 1 - (1 - bottom) * (t - bottom_start) / (1 - bottom_start), f)
    c.shade_field(np.repeat(f[:, None], c.W, axis=1).astype(np.float32))


def seam_v(c, x, y0, y1, depth=1.0):
    def f(px):
        c.paint(c.rect(px, y0, 2.4, y1 - y0), "#050506", alpha=0.55 * depth)
        c.paint(c.rect(px + 2.4, y0, 1.6, y1 - y0), "#ffffff", alpha=0.08 * depth)
    wrapped(f, x)


def seam_h(c, y, depth=1.0):
    c.paint(c.rect(-4, y, TW + 8, 2.4), "#050506", alpha=0.55 * depth)
    c.paint(c.rect(-4, y + 2.4, TW + 8, 1.6), "#ffffff", alpha=0.08 * depth)


def rivet(c, x, y, color="#6d6f72"):
    def f(px):
        c.paint(c.ellipse(px, y + 1.4, 3.6, 3.6), "#000000", alpha=0.45)
        c.paint(c.ellipse(px, y, 3.2, 3.2), color, bevel=3, light=KEY, shade=1.2)
    wrapped(f, x)


def drips(c, rnd, n, color, y0=0, y1=WH, alpha=0.28, maxlen=220):
    for _ in range(n):
        x = rnd.uniform(0, TW)
        y = rnd.uniform(y0, y1 * 0.55)
        ln = rnd.uniform(60, maxlen * 1.25)
        w = rnd.uniform(1.2, 5.0)
        lean = rnd.uniform(-4, 4)

        def f(px, y=y, ln=ln, w=w, lean=lean):
            c.soft(c.smooth([(px - w, y), (px + w, y), (px + w * 0.45 + lean, y + ln * 0.55), (px + lean, y + ln),
                             (px - w * 0.45 + lean, y + ln * 0.55)], 6), color, 3.4, alpha=alpha * 0.55)
            c.soft(c.stroke([(px, y), (px + lean * 0.4, y + ln * 0.45), (px + lean, y + ln * 0.8)],
                            max(0.8, w * 0.35)), color, 1.2, alpha=alpha * 0.55)
        wrapped(f, x)


def cracks(c, rnd, n, y0=40, y1=WH - 60, alpha=0.6):
    for _ in range(n):
        x = rnd.uniform(0, TW)
        y = rnd.uniform(y0, y1)
        pts = [(0.0, 0.0)]
        ang = rnd.uniform(0.3, 2.8)
        for _i in range(rnd.randint(4, 9)):
            ang += rnd.uniform(-0.7, 0.7)
            last = pts[-1]
            step = rnd.uniform(8, 22)
            pts.append((last[0] + math.cos(ang) * step, last[1] + math.sin(ang) * step))

        def f(px, pts=pts, y=y):
            c.paint(c.stroke([(px + a, y + b) for a, b in pts], 1.3), "#08080a", alpha=alpha)
            c.paint(c.stroke([(px + a + 1.2, y + b + 1.0) for a, b in pts], 0.7), "#ffffff", alpha=0.07)
        wrapped(f, x)


# --------------------------------------------------------------------- walls
def wall_bunker():
    rnd = random.Random(1)
    c = base_wall("#4a4d52", 10, 0.2, 0.1)
    for y in (96, 250, 404, 540):
        seam_h(c, y)
    for x in (30, 286):
        seam_v(c, x, 0, WH)
        for y in (116, 232, 270, 386, 424, 520):
            rivet(c, x + 22, y)
    drips(c, rnd, 16, "#1c2024", alpha=0.4)
    cracks(c, rnd, 5)
    c.paint(c.rect(-4, 556, TW + 8, 60), "#c9d4e4", alpha=0.06)
    vignette_vertical(c, 0.5, 0.75)
    return c


def wall_security():
    rnd = random.Random(2)
    c = base_wall("#54565a", 20)
    for x in (0, 256):
        seam_v(c, x + 8, 0, 430)
    seam_h(c, 150)
    c.paint(c.rect(-4, 432, TW + 8, 40), "#b88a1e", alpha=0.9, noise=0.3, noise_scale=3, seed=4)
    for i in range(-2, 18):
        x = i * 32
        c.paint(c.poly([(x, 432), (x + 16, 432), (x + 40, 472), (x + 24, 472)]), "#151310", alpha=0.95)
    c.paint(c.rect(-4, 472, TW + 8, 150), "#34363a", noise=0.18, noise_scale=8, seed=5)
    seam_h(c, 472)
    drips(c, rnd, 12, "#201c18")
    cracks(c, rnd, 4)
    vignette_vertical(c)
    return c


def wall_reception():
    rnd = random.Random(3)
    c = base_wall("#3f5558", 30, 0.1, 0.05)
    for x in range(0, TW, 128):
        seam_v(c, x + 4, 40, 420, 0.7)
    c.paint(c.rect(-4, 26, TW + 8, 14), "#8a6a44", bevel=4, light=KEY)
    c.paint(c.rect(-4, 420, TW + 8, 196), "#4a3525", noise=0.2, noise_scale=1.5, seed=6)
    for x in range(0, TW, 64):
        def plank(px):
            c.paint(c.rect(px + 2, 440, 58, 156, 3), "#573e2b", bevel=6, light=KEY, noise=0.22, noise_scale=1.3,
                    seed=7)
        wrapped(plank, x)
    c.paint(c.rect(-4, 414, TW + 8, 16), "#8a6a44", bevel=5, light=KEY)
    drips(c, rnd, 9, "#1d2a22", alpha=0.3)
    cracks(c, rnd, 3, 60, 380, 0.4)
    vignette_vertical(c)
    return c


def wall_office():
    rnd = random.Random(4)
    c = base_wall("#35443a", 40, 0.12, 0.06)
    for x in range(0, TW, 32):
        def stripe(px):
            c.paint(c.rect(px, 0, 12, 410), "#2c3930", alpha=0.75)
            c.paint(c.rect(px + 18, 0, 1.6, 410), "#8d8a62", alpha=0.18)
        wrapped(stripe, x)
    c.paint(c.rect(-4, 408, TW + 8, 208), "#3d2a1d", noise=0.25, noise_scale=1.4, seed=8)
    for x in range(0, TW, 128):
        def panel(px):
            c.paint(c.rect(px + 12, 434, 104, 148, 4), "#4a3323", bevel=10, light=KEY, noise=0.25,
                    noise_scale=1.2, seed=9)
        wrapped(panel, x)
    c.paint(c.rect(-4, 398, TW + 8, 20), "#5d4230", bevel=7, light=KEY)
    drips(c, rnd, 8, "#141c14", alpha=0.35)
    # torn wallpaper showing damp plaster
    for x, y, sd, flip in ((96, 64, 10, 1.0), (380, 182, 15, -0.72)):
        k = abs(flip)
        def at(dx, dy, x=x, y=y, flip=flip, k=k):
            return (x + dx * flip, y + dy * k)
        hole = [at(*p) for p in ((0, 0), (20, -7), (38, 4), (58, 2), (52, 30), (61, 52), (40, 66), (34, 96), (20, 70),
                                  (4, 62), (10, 34), (-4, 18))]
        c.paint(c.poly(hole), "#8a7f66", bevel=3, light=(0.4, 0.75, 0.52), shade=0.7, noise=0.35, noise_scale=4,
                seed=sd)
        c.paint(c.stroke(hole + [hole[0]], 1.4), "#0e130f", alpha=0.6)
        flap = [at(*p) for p in ((4, 62), (20, 70), (34, 96), (22, 122), (8, 100))]
        c.soft(c.poly([(px + 5, py + 6) for px, py in flap]), "#000000", 4, alpha=0.45)
        c.paint(c.smooth(flap, 6), "#5a6a52", bevel=8, light=KEY, noise=0.2, seed=sd + 1)
    vignette_vertical(c)
    return c


def wall_study():
    rnd = random.Random(5)
    c = base_wall("#4c3b2e", 50, 0.18, 0.1)
    for y in range(70, WH, 86):
        seam_h(c, y, 0.6)
    cracks(c, rnd, 7)
    drips(c, rnd, 8, "#1f140d", alpha=0.35)
    vignette_vertical(c, 0.34, 0.6)
    return c


def tiled(color, grout, size, seed, grime, rnd_seed, missing=0.015):
    rnd = random.Random(rnd_seed)
    c = base_wall(grout, seed, 0.1, 0.1)
    step = size
    for j, y in enumerate(range(8, WH, step)):
        for i in range(TW // step):
            if rnd.random() < missing:
                continue
            x = i * step
            tint = mix(color, "#6d745c", rnd.random() * 0.18)
            c.paint(c.rect(x + 1.6, y + 1.6, step - 3.2, step - 3.2, 2), tint, bevel=3.2, light=KEY, shade=0.55,
                    ambient=0.85, noise=0.06, noise_scale=6, seed=seed + (i * 7 + j) % 23)
    big = periodic_noise(c.H, c.W, 100, seed + 9, 3)
    stain = np.clip((big - 0.08) * 2.4, 0, 1)[..., None]
    c.rgb[:] = c.rgb * (1 - stain * 0.45) + hex_rgb(grime) * stain * 0.45
    drips(c, rnd, 14, grime, alpha=0.4)
    cracks(c, rnd, 5)
    return c


def wall_lab():
    c = tiled("#a7b4b4", "#4a5152", 64, 60, "#3c3a22", 6)
    c.paint(c.rect(-4, 392, TW + 8, 12), "#2f6b6a", bevel=4, light=KEY)
    vignette_vertical(c, 0.3, 0.55, 0.5, 0.72)
    return c


def wall_medical():
    c = tiled("#8fae9b", "#3d4a42", 64, 70, "#4b4224", 7)
    c.paint(c.rect(-4, 340, TW + 8, 10), "#e4ded0", bevel=3, light=KEY)
    c.paint(c.rect(-4, 350, TW + 8, 8), "#b25d4c", bevel=3, light=KEY)
    vignette_vertical(c, 0.3, 0.55, 0.5, 0.72)
    return c


def wall_archive():
    rnd = random.Random(8)
    c = base_wall("#2a241f", 80, 0.15, 0.08)
    for x in (0, 170, 340):
        def upright(px):
            c.paint(c.rect(px, 40, 14, 576), "#3b3f42", bevel=5, light=KEY, noise=0.2, seed=11)
        wrapped(upright, x)
    for y in (140, 260, 380, 500):
        x = 18.0
        while x < TW - 4:
            bw = rnd.uniform(22, 52)
            bh = rnd.uniform(58, 100)
            if rnd.random() < 0.82 and not any(u - 8 < x < u + 16 or u - 8 < x + bw < u + 16 for u in (170, 340)):
                col = rnd.choice(["#6b5439", "#5a4530", "#7a6a4a", "#46505a", "#59382c"])
                c.paint(c.rect(x, y - bh, bw - 2, bh, 2), col, bevel=5, light=KEY, noise=0.2, noise_scale=2,
                        seed=rnd.randint(0, 99))
                c.paint(c.rect(x + 4, y - bh * 0.7, bw - 10, 14), "#cfc3a3", alpha=0.75)
            x += bw
        c.paint(c.rect(-4, y, TW + 8, 10), "#43484b", bevel=4, light=KEY, noise=0.2, seed=12)
    # scorch
    big = periodic_noise(c.H, c.W, 160, 81, 3)
    soot = np.clip((big - 0.05) * 2.2, 0, 1)[..., None]
    c.rgb[:] = c.rgb * (1 - soot * 0.75)
    vignette_vertical(c, 0.35, 0.6)
    return c


def wall_storage():
    rnd = random.Random(9)
    c = base_wall("#4b4f4c", 90, 0.18, 0.08)
    x = np.arange(c.W, dtype=np.float32) / 2.0
    wave = 1.0 + 0.2 * np.sin(x * math.tau / 32.0) + 0.08 * np.sin(x * math.tau / 16.0 + 1)
    c.shade_field(np.repeat(wave[None, :], c.H, axis=0).astype(np.float32))
    big = periodic_noise(c.H, c.W, 90, 91, 4)
    rust = np.clip((big - 0.02) * 2.0, 0, 1)[..., None]
    c.rgb[:] = c.rgb * (1 - rust * 0.6) + hex_rgb("#6a3c1f") * rust * 0.6
    for y in (90, 330, 560):
        c.paint(c.rect(-4, y, TW + 8, 18), "#3a3d3b", bevel=6, light=KEY, noise=0.2, seed=13)
        for xx in range(16, TW, 64):
            rivet(c, xx, y + 9)
    drips(c, rnd, 14, "#2c1a0d", alpha=0.45)
    vignette_vertical(c, 0.35, 0.6)
    return c


def wall_tunnel():
    rnd = random.Random(10)
    c = base_wall("#1d1a18", 100, 0.1, 0.1)
    bh, bw = 28, 64
    for j, y in enumerate(range(0, WH, bh)):
        for i in range(TW // bw + 1):
            x = i * bw - (bw / 2 if j % 2 else 0)

            def brick(px, y=y):
                col = mix("#5a3428", "#35261f", rnd_t)
                c.paint(c.rect(px + 1.8, y + 1.8, bw - 3.6, bh - 3.6, 2), col, bevel=4, light=KEY, noise=0.3,
                        noise_scale=2.2, seed=(j * 13 + i) % 41)
            rnd_t = rnd.random()
            if i < TW // bw:
                wrapped(brick, x)
    big = periodic_noise(c.H, c.W, 130, 101, 3)
    damp = np.clip(big * 2.0, 0, 1)[..., None]
    c.rgb[:] = c.rgb * (1 - damp * 0.5)
    for y, r, col in ((74, 17, "#4d5356"), (118, 9, "#6d4a2f"), (470, 22, "#3f4a45")):
        c.paint(c.rect(-4, y + r * 0.6, TW + 8, r * 1.8), "#000000", alpha=0.35)
        c.paint(c.rect(-4, y - r, TW + 8, r * 2), col, bevel=r, light=KEY, shade=1.1, noise=0.25, noise_scale=3,
                seed=int(y))
        for xx in (64, 320):
            c.paint(c.rect(xx, y - r - 3, 16, r * 2 + 6, 2), "#2a2d2f", bevel=5, light=KEY)
    drips(c, rnd, 12, "#0e1410", alpha=0.5)
    vignette_vertical(c, 0.3, 0.55)
    return c


def wall_power():
    rnd = random.Random(11)
    c = base_wall("#3c4449", 110, 0.18, 0.1)
    for y in (6, 208, 412):
        for x in (0, 256):
            def plate(px, y=y):
                c.paint(c.rect(px + 3, y, 250, 198, 4), "#465056", bevel=6, light=KEY, shade=0.6, ambient=0.85,
                        noise=0.2, noise_scale=5, seed=int(y + x))
            wrapped(plate, x)
            for dx in (16, 238):
                for dy in (14, 184):
                    rivet(c, x + dx, y + dy)
    c.paint(c.rect(-4, 190, TW + 8, 22), "#a8861f", alpha=0.6)
    drips(c, rnd, 14, "#17120c", alpha=0.45)
    vignette_vertical(c, 0.35, 0.6)
    return c


def wall_restricted():
    rnd = random.Random(12)
    c = base_wall("#383437", 120, 0.2, 0.1)
    for x in (0, 256):
        seam_v(c, x + 20, 0, WH)
    seam_h(c, 130)
    seam_h(c, 470)
    c.paint(c.rect(-4, 296, TW + 8, 26), "#7c1f1f", noise=0.35, noise_scale=3, seed=14)
    c.paint(c.rect(-4, 330, TW + 8, 8), "#7c1f1f", alpha=0.8)
    f = c.text(128, 366, "RESTRICTED  ▲  LEVEL 4", "DejaVuSansCondensed-Bold.ttf", 17)
    c.paint(f, "#b9aca0", alpha=0.55)
    drips(c, rnd, 16, "#170b0b", alpha=0.45)
    cracks(c, rnd, 7)
    vignette_vertical(c, 0.3, 0.55)
    return c


def wall_observation():
    rnd = random.Random(13)
    c = base_wall("#272d35", 130, 0.15, 0.07)
    for x in (0, 128, 256, 384):
        seam_v(c, x + 2, 0, WH)
        for y in (30, 130, 470, 580):
            rivet(c, x + 16, y, "#525a66")
    seam_h(c, 150)
    seam_h(c, 450)
    drips(c, rnd, 8, "#0b0f14", alpha=0.4)
    vignette_vertical(c, 0.3, 0.55)
    return c


def crystal(c, x, y, ang, ln, w, alpha=1.0, far=0.0):
    d = (math.sin(ang), -math.cos(ang))
    n = (-d[1], d[0])
    tip = (x + d[0] * ln, y + d[1] * ln)
    a = (x + n[0] * w, y + n[1] * w)
    b = (x - n[0] * w, y - n[1] * w)
    c.paint(c.poly([a, tip, (x, y)]), mix("#4b3f9a", "#0d0b1d", far), bevel=4, light=KEY, shade=1.3, alpha=alpha)
    c.paint(c.poly([(x, y), tip, b]), mix("#9d92ee", "#151233", far), bevel=4, light=KEY, shade=1.2, alpha=alpha)
    c.paint(c.stroke([(x, y), tip], 1.1), "#dff6ff", alpha=0.5 * alpha * (1 - far))


def wall_containment():
    rnd = random.Random(14)
    c = base_wall("#1c1826", 140, 0.45, 0.14)
    for _ in range(46):
        x, y = rnd.uniform(0, TW), rnd.uniform(0, WH)
        r = rnd.uniform(24, 78)
        pts = [(math.cos(i / 8 * math.tau) * r * rnd.uniform(0.6, 1.2),
                math.sin(i / 8 * math.tau) * r * rnd.uniform(0.5, 1.0)) for i in range(8)]
        col = mix("#2a2436", "#131019", rnd.random())

        def rock(px, pts=pts, y=y, col=col):
            c.paint(c.poly([(px + a, y + b) for a, b in pts]), col, bevel=r * 0.45, light=KEY, shade=0.9,
                    noise=0.3, noise_scale=3, seed=int(r))
        wrapped(rock, x)
    for _ in range(9):
        x, y = rnd.uniform(0, TW), rnd.uniform(70, 540)
        base_ang = rnd.uniform(-1.2, 1.2)
        shards = [(base_ang + rnd.uniform(-0.8, 0.8), rnd.uniform(14, 54), rnd.uniform(3, 9)) for _i in range(5)]

        def cluster(px, y=y, shards=shards):
            c.glow(px, y, 60, "#5d4fd0", 0.22, 1.5)
            for ang, ln, w in shards:
                crystal(c, px, y, ang, ln, w, 0.9, 0.2)
        wrapped(cluster, x)
    vignette_vertical(c, 0.3, 0.55)
    return c


# -------------------------------------------------------------------- floors
def base_floor(color, seed, blotch=0.16, grain=0.12):
    c = base_wall(color, seed, blotch, grain, FH)
    return c


def floor_edge(c, lip="#ffffff", lip_alpha=0.16):
    c.paint(c.rect(-4, 0, TW + 8, 3), lip, alpha=lip_alpha)
    c.paint(c.rect(-4, 3, TW + 8, 3), "#000000", alpha=0.45)
    t = np.linspace(1.0, 0.32, c.H, dtype=np.float32)
    c.shade_field(np.repeat(t[:, None], c.W, axis=1))


def floor_concrete():
    rnd = random.Random(21)
    c = base_floor("#46474a", 200)
    for x in (0, 256):
        def seam(px):
            c.paint(c.stroke([(px + 30, 0), (px - 6, FH)], 1.6), "#0a0a0c", alpha=0.6)
        wrapped(seam, x)
    cracks(c, rnd, 4, 12, 80, 0.5)
    floor_edge(c)
    return c


def floor_wood():
    rnd = random.Random(22)
    c = base_floor("#4b3221", 210)
    y = 6
    for row, h in enumerate((16, 22, 30, 40)):
        x = -rnd.uniform(0, 80)
        widths = []
        while sum(widths) < TW:
            widths.append(rnd.choice([96, 128, 160]))
        widths[-1] -= sum(widths) - TW
        px = rnd.uniform(0, TW)
        for i, w in enumerate(widths):
            def plank(qx, y=y, h=h, w=w, i=i):
                c.paint(c.rect(qx + 1, y + 1, w - 2, h - 2, 2), mix("#5b3d28", "#3c2719", (i * 37 % 10) / 10),
                        bevel=2.5, light=KEY, noise=0.25, noise_scale=1.4, seed=row * 7 + i)
            wrapped(plank, px)
            px = (px + w) % TW
        y += h
    floor_edge(c, "#e0b080", 0.2)
    return c


def floor_checker():
    c = base_floor("#2e3a3c", 220)
    y = 6
    for row, h in enumerate((18, 26, 32, 40)):
        for i in range(8):
            if (i + row) % 2 == 0:
                c.paint(c.rect(i * 64, y, 64, h), "#7d8c86", alpha=0.55, noise=0.2, noise_scale=3, seed=i + row)
        c.paint(c.rect(-4, y, TW + 8, 1.2), "#0a0c0c", alpha=0.5)
        y += h
    floor_edge(c)
    return c


def floor_tile():
    c = base_floor("#6c7473", 230, 0.2, 0.08)
    y = 6
    for h in (18, 26, 32, 40):
        c.paint(c.rect(-4, y, TW + 8, 1.6), "#1c2020", alpha=0.75)
        y += h
    for i in range(8):
        def seam(px):
            c.paint(c.stroke([(px + 14, 6), (px - 8, FH)], 1.4), "#1c2020", alpha=0.6)
        wrapped(seam, i * 64)
    floor_edge(c)
    return c


def floor_grate():
    c = base_floor("#17191b", 240)
    for i in range(32):
        def bar(px):
            c.paint(c.stroke([(px + 10, 7), (px - 8, FH)], 4.0), "#54595c", bevel=2, light=KEY, noise=0.2,
                    noise_scale=2, seed=5)
        wrapped(bar, i * 16)
    for y in (6, 36, 74):
        c.paint(c.rect(-4, y, TW + 8, 6), "#6a7074", bevel=3, light=KEY, noise=0.2, seed=6)
    floor_edge(c)
    return c


def floor_snow():
    c = base_floor("#aab7c8", 250, 0.14, 0.07)
    rnd = random.Random(25)
    for _ in range(46):
        x, y = rnd.uniform(0, TW), rnd.uniform(14, FH)

        def lump(px, y=y):
            c.soft(c.ellipse(px, y, rnd_r * 2.2, rnd_r), "#e6eef8", 2.0, alpha=0.45)
        rnd_r = rnd.uniform(4, 12)
        wrapped(lump, x)
    floor_edge(c, "#ffffff", 0.7)
    return c


def floor_rock():
    rnd = random.Random(26)
    c = base_floor("#1b1724", 260, 0.4, 0.15)
    for _ in range(60):
        x, y, r = rnd.uniform(0, TW), rnd.uniform(10, FH), rnd.uniform(6, 22)

        def stone(px, y=y, r=r):
            c.paint(c.ellipse(px, y, r * 1.4, r * 0.55), "#2c2638", bevel=6, light=KEY, noise=0.3, seed=int(r))
        wrapped(stone, x)
    for _ in range(12):
        x, y = rnd.uniform(0, TW), rnd.uniform(20, FH - 10)
        ang = rnd.uniform(-0.6, 0.6)

        def shard(px, y=y, ang=ang):
            crystal(c, px, y, ang, 14, 3.4, 0.9, 0.1)
        wrapped(shard, x)
    floor_edge(c, "#9d92ee", 0.3)
    return c


# ------------------------------------------------------------------ backdrops
def sky():
    c = Canvas(1280, 720, ss=1)
    c.paint(c.rect(0, 0, 1280, 720), "#070b18", gradient="#2a3450")
    rnd = random.Random(31)
    for _ in range(260):
        x, y = rnd.uniform(0, 1280), rnd.uniform(0, 330)
        c.glow(x, y, rnd.uniform(1.2, 2.6), "#dfe8ff", rnd.uniform(0.3, 0.9), 1.2)
    c.glow(930, 140, 190, "#7d93c4", 0.35, 1.7)
    c.paint(c.ellipse(930, 140, 34, 34), "#e8eefc", bevel=30, light=(0.6, -0.3, 0.7), shade=0.35, noise=0.08,
            noise_scale=5)
    n = periodic_noise(c.H, c.W, 60, 32, 4)
    y = np.linspace(0, 1, c.H)[:, None]
    cloud = np.clip(n * 1.6, 0, 1) * np.clip(1 - np.abs(y - 0.32) * 3.2, 0, 1)
    c.over((slice(0, c.H), slice(0, c.W)), hex_rgb("#47536f")[None, None, :] * np.ones((c.H, c.W, 3), np.float32),
           (cloud * 0.55).astype(np.float32))
    return c


def mountains():
    c = Canvas(TW * 3, 520, ss=1)
    rnd = random.Random(33)
    for layer, (base, amp, col, snow) in enumerate(((250, 130, "#1e2740", "#8d9cc0"),
                                                      (340, 90, "#151c2f", "#63719a"))):
        pts = [(0, base)]
        x = 0.0
        while x < TW * 3:
            x += rnd.uniform(70, 150)
            pts.append((min(x, TW * 3), base - rnd.uniform(-0.2, 1.0) * amp))
        pts.append((TW * 3, base))
        c.paint(c.poly(pts + [(TW * 3, 520), (0, 520)]), col, noise=0.18, noise_scale=14, seed=34 + layer)
        for i in range(1, len(pts) - 1):
            px, py = pts[i]
            if py < base - amp * 0.35:
                c.paint(c.poly([(px, py), (px + 34, py + 30), (px + 14, py + 24), (px + 2, py + 42),
                                (px - 10, py + 26), (px - 30, py + 34)]), snow, alpha=0.75, noise=0.2,
                        noise_scale=4, seed=35)
    return c


def pine(c, x, base, h, col, snow):
    c.paint(c.rect(x - h * 0.025, base - h * 0.2, h * 0.05, h * 0.2), "#0d0c10")
    for i in range(6):
        t = i / 6
        y = base - h * 0.15 - h * 0.85 * t
        w = h * 0.25 * (1 - t) + 6
        c.paint(c.poly([(x, y - h * 0.24), (x + w, y + 6), (x + w * 0.3, y - 2), (x, y + 8), (x - w * 0.35, y - 1),
                        (x - w, y + 6)]), col, noise=0.3, noise_scale=3, seed=i)
        c.paint(c.stroke([(x - w * 0.75, y + 2), (x - w * 0.15, y - h * 0.11), (x + w * 0.2, y - h * 0.1)], 2.4), snow,
                alpha=0.55)


def pines():
    c = Canvas(TW * 3, 420, ss=1)
    rnd = random.Random(36)
    x = 20.0
    while x < TW * 3 - 30:
        pine(c, x, 420, rnd.uniform(150, 360), "#0f1626", "#8fa2c8")
        x += rnd.uniform(46, 120)
    return c


def tunnel_far():
    c = Canvas(TW * 2, 640, ss=1)
    c.paint(c.rect(0, 0, TW * 2, 640), "#08090b")
    rnd = random.Random(37)
    for x in range(0, TW * 2, 128):
        c.paint(c.rect(x + 30, 0, 26, 640), "#14171a", bevel=10, light=KEY)
    for y in (110, 190, 420, 520):
        c.paint(c.rect(0, y, TW * 2, rnd.uniform(14, 30)), "#1a1d20", bevel=10, light=KEY, noise=0.2, seed=y)
    for _ in range(5):
        x = rnd.uniform(60, TW * 2 - 60)
        c.glow(x, rnd.uniform(200, 420), 90, "#7a3b20", 0.35, 1.6)
    return c


def cavern_far():
    c = Canvas(TW * 3, 720, ss=1)
    c.paint(c.rect(0, 0, TW * 3, 720), "#0a0716", gradient="#171035")
    rnd = random.Random(38)
    for _ in range(26):
        x, y = rnd.uniform(0, TW * 3), rnd.uniform(80, 640)
        c.glow(x, y, rnd.uniform(60, 180), rnd.choice(["#3b2d86", "#22406e", "#56318a"]), rnd.uniform(0.2, 0.55), 1.5)
    for _ in range(90):
        x = rnd.uniform(0, TW * 3)
        down = rnd.random() < 0.45
        y = -6 if down else 726
        ang = (math.pi if down else 0) + rnd.uniform(-0.45, 0.45)
        crystal(c, x, y, ang, rnd.uniform(60, 260), rnd.uniform(8, 34), 0.85, rnd.uniform(0.55, 0.85))
    return c


def ceiling():
    c = Canvas(TW, 260, ss=2)
    c.rgb[:] = hex_rgb("#0a0a0d")
    c.a[:] = 1.0
    c.shade_field(1.0 + periodic_noise(c.H, c.W, 30, 39, 3) * 0.3)
    for y, r, col in ((150, 12, "#1d2023"), (196, 7, "#2a221c")):
        c.paint(c.rect(-4, y - r, TW + 8, r * 2), col, bevel=r, light=(0.0, 0.8, 0.5), shade=1.0, noise=0.2, seed=y)
    for x in (60, 316):
        c.paint(c.rect(x, 0, 30, 260), "#17181b", bevel=8, light=KEY, noise=0.2, seed=40)
    c.paint(c.rect(-4, 232, TW + 8, 28), "#1c1d21", bevel=8, light=(0.0, 0.8, 0.5), noise=0.25, seed=41)
    c.paint(c.rect(-4, 256, TW + 8, 4), "#000000")
    return c


# ------------------------------------------------------------- lights and fx
def radial_light(size=512, power=1.7):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    v = np.clip(1 - d, 0, 1) ** power
    a = (v * 255).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 255)] * 3 + [a])
    return Image.fromarray(rgba, "RGBA")


def cone_light(w=640, h=400):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = xx - 6.0
    dy = yy - h / 2
    dist = np.hypot(dx, dy)
    ang = np.abs(np.arctan2(dy, np.maximum(dx, 1e-3)))
    half = 0.36
    edge = np.clip((half - ang) / 0.16, 0, 1)
    edge = edge * edge * (3 - 2 * edge)
    fall = np.clip(1 - dist / (w - 10), 0, 1) ** 0.85
    core = 0.75 + 0.25 * np.clip(1 - ang / half, 0, 1)
    ring = 1.0 + 0.07 * np.sin(dist * 0.09)
    v = edge * fall * core * ring
    v += np.clip(1 - dist / 46.0, 0, 1) ** 2 * 0.8
    v = ndimage.gaussian_filter(np.clip(v, 0, 1), 2.0)
    v[dx < 0] *= np.clip(1 + dx[dx < 0] / 6.0, 0, 1)
    a = (v * 255).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 255)] * 3 + [a])
    return Image.fromarray(rgba, "RGBA")


def fog():
    n = periodic_noise(256, 512, 40, 50, 5)
    y = np.linspace(0, 1, 256)[:, None]
    band = np.clip(1 - np.abs(y - 0.6) * 2.2, 0, 1)
    a = (np.clip(n * 0.9 + 0.35, 0, 1) * band * 150).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 210), np.full_like(a, 220), np.full_like(a, 235), a])
    return Image.fromarray(rgba, "RGBA")


def save_img(img, rel):
    path = os.path.join(ASSETS, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)


WALLS = [wall_bunker, wall_security, wall_reception, wall_office, wall_study, wall_lab, wall_medical,
         wall_archive, wall_storage, wall_tunnel, wall_power, wall_restricted, wall_observation, wall_containment]
FLOORS = [floor_concrete, floor_wood, floor_checker, floor_tile, floor_grate, floor_snow, floor_rock]
OTHER = {"sky": sky, "mountains": mountains, "pines": pines, "tunnel_far": tunnel_far, "cavern_far": cavern_far,
         "ceiling": ceiling}


def tileset():
    """A 128px tile atlas cut from the floors and walls, plus a Godot TileSet resource."""
    names = [f.__name__ for f in WALLS[1:9]] + [f.__name__ for f in FLOORS]
    atlas = Image.new("RGBA", (128 * 8, 128 * 2), (0, 0, 0, 0))
    coords = []
    for i, n in enumerate(names):
        img = Image.open(os.path.join(ASSETS, "environments", n + ".png")).convert("RGBA")
        box = (0, 200, 256, 456) if n.startswith("wall") else (0, 0, 104, 104)
        tile = img.crop(box).resize((128, 128), Image.LANCZOS)
        atlas.paste(tile, ((i % 8) * 128, (i // 8) * 128))
        coords.append((i % 8, i // 8))
    save_img(atlas, "tilesets/facility_tiles.png")
    lines = ['[gd_resource type="TileSet" load_steps=3 format=3]', "",
             '[ext_resource type="Texture2D" path="res://assets/tilesets/facility_tiles.png" id="1"]', "",
             '[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_1"]', 'texture = ExtResource("1")',
             "texture_region_size = Vector2i(128, 128)"]
    lines += [f"{x}:{y}/0 = 0" for x, y in coords]
    lines += ["", "[resource]", "tile_size = Vector2i(128, 128)", 'sources/0 = SubResource("TileSetAtlasSource_1")', ""]
    with open(os.path.join(ASSETS, "tilesets", "facility_tileset.tres"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def build():
    for fn in WALLS + FLOORS:
        fn().save(f"environments/{fn.__name__}.png")
    for name, fn in OTHER.items():
        fn().save(f"environments/{name}.png")
    save_img(radial_light(), "fx/light_radial.png")
    save_img(cone_light(), "fx/light_cone.png")
    save_img(radial_light(16, 1.0), "fx/dust.png")
    save_img(fog(), "fx/fog.png")
    tileset()
    print("environment done")


if __name__ == "__main__":
    build()
