"""The layered look of the rooms.

Every area gets, from back to front:

* a deep backdrop seen through openings in the wall (assets/environments/deep/far_*.png),
* its own wall, plus "bays" with an arch, a window or a broken hole in them,
* dark silhouettes that pass in front of the camera (top and bottom strips),
* small pictures for light: shafts, beams, glints, motes, mist and shadows.

Run:  python3 tools/art/atmosphere.py
"""
from __future__ import annotations

import math
import os
import random
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import ASSETS, FONT_DIR  # noqa: E402

SS = 2                      # supersampling of shapes
TW, WH = 512, 616           # wall tile
EDGE = 100                  # solid wall beside each opening, inside a bay
PILLAR = 52
SILL = 524
SIZES = {"s": 70, "m": 130, "l": 180}   # half widths of openings
FAR_W, FAR_H = 1536, 720    # painted size of a backdrop (saved at half size)
TOP_H, BOTTOM_H = 440, 116  # foreground strips


# ============================================================== primitives
def rgb(*c):
    return np.array(c, np.float32)


def noise(w, h, cell, seed, octaves=4):
    """Fractal value noise, seamless from left to right."""
    rng = np.random.default_rng(seed)
    total = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cell / 2 ** o))
        gw, gh = max(1, w // c), h // c + 3
        grid = rng.random((gh, gw)).astype(np.float32)
        ys = np.arange(h, dtype=np.float32) / c
        xs = np.arange(w, dtype=np.float32) * gw / w
        x0, y0 = xs.astype(int), ys.astype(int)
        fx, fy = xs - x0, ys - y0
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)
        a = grid[y0][:, x0 % gw]
        b = grid[y0][:, (x0 + 1) % gw]
        cc = grid[y0 + 1][:, x0 % gw]
        d = grid[y0 + 1][:, (x0 + 1) % gw]
        top = a * (1 - fx) + b * fx
        bottom = cc * (1 - fx) + d * fx
        total += amp * (top * (1 - fy[:, None]) + bottom * fy[:, None])
        norm += amp
        amp *= 0.55
    return total / norm


class Mask:
    """Anti-aliased shape drawing: draw large, shrink once."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("L", (w * SS, h * SS), 0)
        self.d = ImageDraw.Draw(self.im)

    def rect(self, x0, y0, x1, y1, v=255, r=0):
        if x1 <= x0 or y1 <= y0:
            return
        box = [x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1]
        if r:
            self.d.rounded_rectangle(box, radius=r * SS, fill=v)
        else:
            self.d.rectangle(box, fill=v)

    def ellipse(self, x0, y0, x1, y1, v=255):
        self.d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=v)

    def circle(self, x, y, r, v=255):
        self.ellipse(x - r, y - r, x + r, y + r, v)

    def poly(self, pts, v=255):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=v)

    def line(self, pts, width, v=255, round_ends=True):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=v, width=max(1, int(width * SS)), joint="curve")
        if round_ends:
            for x, y in (pts[0], pts[-1]):
                self.circle(x, y, width / 2, v)

    def done(self, blur=0.0):
        out = self.im.resize((self.w, self.h), Image.BOX)
        if blur:
            out = out.filter(ImageFilter.GaussianBlur(blur))
        return np.asarray(out, np.float32) / 255.0


class Canvas:
    """A premultiplied RGBA float picture."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = np.zeros((h, w, 3), np.float32)
        self.a = np.zeros((h, w), np.float32)

    def paint(self, mask, colour, alpha=1.0):
        a = np.clip(mask * alpha, 0, 1)
        colour = np.asarray(colour, np.float32)
        if colour.ndim == 1:
            colour = colour[None, None, :]
        self.c = np.clip(colour, 0, 255) / 255.0 * a[..., None] + self.c * (1 - a[..., None])
        self.a = a + self.a * (1 - a)

    def add(self, mask, colour, strength=1.0):
        self.c += mask[..., None] * (np.asarray(colour, np.float32) / 255.0) * strength * self.a[..., None]
        self.c = np.minimum(self.c, self.a[..., None])

    def shade(self, field):
        self.c *= field[..., None]

    def erase(self, mask):
        keep = 1 - np.clip(mask, 0, 1)
        self.c *= keep[..., None]
        self.a *= keep

    def image(self):
        a = np.clip(self.a, 0, 1)
        colour = np.where(a[..., None] > 1e-4, self.c / np.maximum(a[..., None], 1e-4), 0)
        out = np.dstack([np.clip(colour, 0, 1), a])
        return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def vgrad(w, h, stops):
    """Vertical colour gradient from (y, colour) stops."""
    ys = [s[0] for s in stops]
    out = np.zeros((h, 3), np.float32)
    for i in range(3):
        out[:, i] = np.interp(np.arange(h), ys, [s[1][i] for s in stops])
    return np.repeat(out[:, None, :], w, axis=1)


def blob(w, h, cx, cy, rx, ry, power=2.0):
    """A soft oval, 1 in the middle and 0 at the edge."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return np.clip(1 - d, 0, 1) ** power


def wrap_blob(w, h, cx, cy, rx, ry, power=2.0):
    return sum(blob(w, h, cx + o, cy, rx, ry, power) for o in (-w, 0, w))


def cable(x0, y0, x1, y1, sag, steps=40):
    return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t))
            for t in (i / steps for i in range(steps + 1))]


def rolled(a, dx, dy):
    return np.roll(np.roll(a, dy, axis=0), dx, axis=1)


def lit(c, mask, colour, dx, dy, strength):
    """Light catching the edge of a shape that faces (-dx, -dy)."""
    c.add(np.clip(mask - rolled(mask, dx, dy), 0, 1), colour, strength)


def grow(mask, px):
    im = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(px * 2 + 1))
    return np.asarray(im, np.float32) / 255.0


def block(c, x0, y0, x1, y1, colour, hi=0.22, lo=0.45, r=0, alpha=1.0, blur=0.0):
    """A slightly raised slab: light on top and left, shadow below and right."""
    m = Mask(c.w, c.h)
    m.rect(x0, y0, x1, y1, r=r)
    k = m.done(blur)
    c.paint(k, colour, alpha)
    top = np.clip(k - rolled(k, 0, 2), 0, 1) + np.clip(k - rolled(k, 2, 0), 0, 1)
    bottom = np.clip(k - rolled(k, 0, -3), 0, 1) + np.clip(k - rolled(k, -2, 0), 0, 1)
    c.paint(np.clip(top, 0, 1), rgb(235, 240, 250), hi * alpha)
    c.paint(np.clip(bottom, 0, 1), rgb(0, 0, 4), lo * alpha)
    return k


def textured(w, h, stops, seed, blotch=0.4, grain=0.12, cell=150):
    base = vgrad(w, h, stops)
    n = noise(w, h, cell, seed)
    fine = noise(w, h, 10, seed + 1, 2)
    return base * (1 - blotch / 2 + n * blotch)[..., None] * (1 - grain / 2 + fine * grain)[..., None]


def stains(c, seed, colour=(10, 22, 30), alpha=0.55, count=7, top=40, reach=300):
    """Water that has run down the wall, each run with its own start and length."""
    rng = random.Random(seed)
    total = np.zeros((c.h, c.w), np.float32)
    for _ in range(count):
        x, y = rng.uniform(0, c.w), rng.uniform(top, top + reach * 0.6)
        long, wide = rng.uniform(70, reach), rng.uniform(4, 18)
        m = Mask(c.w, c.h)
        for o in (-c.w, 0, c.w):
            m.poly([(x + o - wide / 2, y), (x + o + wide / 2, y), (x + o + wide * 0.22, y + long * 0.6),
                    (x + o, y + long), (x + o - wide * 0.22, y + long * 0.6)])
        down = np.arange(c.h) - y
        fade = np.clip(1 - down / long, 0, 1) ** 0.6 * np.clip(down / 38.0, 0, 1)
        total = np.maximum(total, m.done(3.2) * fade[:, None].astype(np.float32) * rng.uniform(0.55, 1.0))
    c.paint(total * (c.a > 0.5), rgb(*colour), alpha)


def cracks(c, seed, count=4, ymin=110, ymax=470):
    rng = random.Random(seed)
    m = Mask(c.w, c.h)
    for _ in range(count):
        x, y = rng.uniform(30, c.w - 80), rng.uniform(ymin, ymax)
        pts = [(x, y)]
        for _ in range(rng.randint(4, 8)):
            x += rng.uniform(-8, 16)
            y += rng.uniform(4, 18)
            pts.append((x, y))
        m.line(pts, 1.5)
    k = m.done(0.4)
    c.paint(k, rgb(6, 10, 18), 0.55)
    c.add(np.clip(rolled(k, 2, 0) - k, 0, 1), (130, 170, 190), 0.14)


def top_dark(c, depth=185, strength=0.94, colour=(3, 6, 12)):
    fade = np.clip(1 - np.arange(c.h) / depth, 0, 1) ** 1.3
    field = np.repeat(fade[:, None], c.w, axis=1).astype(np.float32) * (c.a > 0.01)
    c.paint(field, rgb(*colour), strength)


def bottom_dark(c, start=570, strength=0.45):
    fade = np.clip((np.arange(c.h) - start) / float(c.h - start), 0, 1)
    field = np.repeat(fade[:, None], c.w, axis=1).astype(np.float32) * (c.a > 0.5)
    c.paint(field, rgb(0, 0, 4), strength)


def pipe(c, y, thick, colours=((110, 150, 160), (60, 92, 108), (14, 24, 36)), clamps=(90, 330), clamp_w=20):
    m = Mask(c.w, c.h)
    m.rect(0, y, c.w, y + thick)
    c.paint(m.done(0.4), vgrad(c.w, c.h, [(y, colours[0]), (y + thick * 0.3, colours[1]), (y + thick, colours[2])]))
    m = Mask(c.w, c.h)
    for x in clamps:
        for o in (0, TW, -TW):
            m.rect(x + o, y - 4, x + o + clamp_w, y + thick + 5, r=4)
    k = m.done(0.4)
    c.paint(k, rgb(28, 38, 54))
    lit(c, k, (150, 190, 205), 0, 2, 0.35)


def rivets(c, points, size=3.6, colour=(24, 32, 46), shine=(165, 195, 210)):
    m = Mask(c.w, c.h)
    for x, y in points:
        for o in (0, c.w, -c.w):
            m.circle(x + o, y, size)
    k = m.done(0.3)
    c.paint(k, rgb(*colour))
    lit(c, k, shine, 1, 2, 0.55)


# ==================================================================== walls
def _open_canvas(w, colours, seed, **kw):
    c = Canvas(w, WH)
    c.paint(np.ones((WH, w), np.float32), textured(w, WH, colours, seed, **kw))
    return c


def wall_labs():
    """Worn blue stone."""
    c = _open_canvas(TW, [(0, (24, 34, 50)), (150, (62, 84, 108)), (400, (90, 116, 140)), (615, (54, 72, 94))], 11)
    m = Mask(TW, WH)
    y, row = 96, 0
    while y < 540:
        m.rect(0, y, TW, y + 2)
        for x in range((row % 2) * 64, TW, 128):
            m.rect(x, y, x + 2, y + 62)
        y += 62
        row += 1
    seams = m.done(0.6)
    c.paint(seams, rgb(16, 24, 40), 0.6)
    c.add(rolled(seams, 0, 2), (130, 170, 200), 0.10)
    stains(c, 13)
    block(c, -10, 540, TW + 10, 620, textured(TW, WH, [(540, (40, 54, 76)), (615, (20, 27, 44))], 17))
    pipe(c, 560, 24)
    cracks(c, 19)
    return c


def wall_security():
    """Poured concrete slabs with a hazard band."""
    c = _open_canvas(TW, [(0, (30, 36, 48)), (170, (74, 86, 104)), (420, (92, 104, 122)), (615, (50, 58, 74))], 23,
                     blotch=0.34, grain=0.2)
    m = Mask(TW, WH)
    for x in (0, 256):
        m.rect(x, 0, x + 3, 516)
    for y in (206, 372):
        m.rect(0, y, TW, y + 3)
    k = m.done(0.5)
    c.paint(k, rgb(14, 18, 28), 0.7)
    c.add(rolled(k, 2, 2), (160, 185, 215), 0.12)
    rivets(c, [(x + dx, y + dy) for x in (0, 256) for y in (206, 372) for dx in (16, 240) for dy in (-14, 17)], 3.2)
    stains(c, 29, (20, 24, 34), 0.45)
    pipe(c, 112, 9, ((90, 110, 130), (50, 64, 84), (12, 18, 28)), (60, 188, 316, 444), 10)
    pipe(c, 128, 6, ((120, 98, 76), (74, 58, 48), (20, 16, 18)), (60, 316), 10)
    # hazard band
    band = Mask(TW, WH)
    band.rect(0, 518, TW, 542)
    k = band.done()
    c.paint(k, rgb(30, 28, 30))
    stripes = Mask(TW, WH)
    for x in range(-64, TW + 64, 32):
        stripes.poly([(x, 542), (x + 16, 542), (x + 40, 518), (x + 24, 518)])
    c.paint(stripes.done() * k, rgb(186, 146, 52), 0.85)
    c.paint(k * noise(TW, WH, 24, 31), rgb(20, 20, 26), 0.6)
    block(c, -10, 542, TW + 10, 620, textured(TW, WH, [(542, (40, 46, 60)), (615, (18, 22, 34))], 33, grain=0.25))
    cracks(c, 37, 5)
    return c


def _wainscot(c, top, seed, wood=((104, 72, 48), (58, 38, 28)), panel=128):
    w = c.w
    block(c, -10, top, w + 10, WH + 10, textured(w, WH, [(top, wood[0]), (WH - 1, wood[1])], seed, grain=0.25))
    for x in range(0, w, panel):
        block(c, x + 12, top + 26, x + panel - 12, WH - 26,
              textured(w, WH, [(top, (116, 80, 52)), (WH - 1, (50, 32, 24))], seed + 1, grain=0.3), hi=0.16, lo=0.55)
    block(c, -10, top - 6, w + 10, top + 10, rgb(146, 108, 66), hi=0.35)
    block(c, -10, WH - 14, w + 10, WH + 10, rgb(40, 28, 22))


def wall_reception(plain=False):
    """Tall teal plaster with brass lines over dark wood."""
    c = _open_canvas(TW, [(0, (18, 30, 40)), (170, (54, 90, 98)), (400, (68, 106, 112)), (615, (40, 62, 70))], 41,
                     blotch=0.3)
    for x in range(0, TW if not plain else 0, 128):
        block(c, x + 52, 104, x + 76, 452, textured(TW, WH, [(104, (50, 80, 90)), (452, (72, 108, 116))], 43),
              hi=0.18, lo=0.4)
        block(c, x + 44, 96, x + 84, 114, rgb(150, 116, 70), hi=0.3)
        block(c, x + 44, 440, x + 84, 458, rgb(150, 116, 70), hi=0.3)
    m = Mask(TW, WH)
    for x in range(0, TW, 128):
        for row, y in enumerate(range(188, 440, 46)):
            for dx in ((0, 24, 104) if row % 2 else (12, 116)):
                m.poly([(x + dx, y - 9), (x + dx + 6, y), (x + dx, y + 9), (x + dx - 6, y)])
    c.paint(m.done(0.4), rgb(176, 208, 190), 0.13)
    block(c, -10, 148, TW + 10, 156, rgb(168, 130, 74), hi=0.45)
    stains(c, 47, (16, 30, 36), 0.35)
    _wainscot(c, 462, 49)
    cracks(c, 51, 3)
    return c


def wall_offices(plain=False):
    """Green striped paper, peeling, over wood panels."""
    c = _open_canvas(TW, [(0, (18, 28, 28)), (170, (56, 84, 68)), (400, (70, 100, 80)), (615, (42, 60, 52))], 53,
                     blotch=0.28)
    m = Mask(TW, WH)
    for x in range(0, TW, 32):
        m.rect(x, 0, x + 13, 462)
    c.paint(m.done(0.6), rgb(16, 34, 28), 0.28)
    m = Mask(TW, WH)
    for x in range(16, TW, 64):
        for y in range(196 + (x % 128) // 4, 440, 66):
            m.poly([(x + 6, y - 7), (x + 11, y), (x + 6, y + 7), (x + 1, y)])
    c.paint(m.done(0.3), rgb(150, 172, 120), 0.20)
    rng = random.Random(55)
    for x0, y0, size in (() if plain else ((86, 226, 1.0), (372, 330, 0.7))):
        pts = []
        for i in range(34):
            a = i / 34 * math.tau
            r = (1.0 + rng.uniform(-0.34, 0.34)) * size
            pts.append((x0 + math.cos(a) * 24 * r, y0 + math.sin(a) * 44 * r))
        m = Mask(TW, WH)
        m.poly(pts)
        k = m.done(0.4)
        c.paint(k, textured(TW, WH, [(0, (88, 86, 76)), (615, (74, 70, 62))], 57, grain=0.45, blotch=0.5))
        c.paint(np.clip(k - rolled(k, 0, 3), 0, 1), rgb(0, 0, 0), 0.45)
        flap = Mask(TW, WH)
        flap.poly([(x0 - 22 * size, y0 + 26 * size), (x0 + 14 * size, y0 + 34 * size), (x0 + 2 * size, y0 + 74 * size),
                   (x0 - 9 * size, y0 + 66 * size)])
        f = flap.done(0.4)
        c.paint(rolled(f, 4, 5), rgb(4, 10, 10), 0.45)
        c.paint(f, textured(TW, WH, [(0, (150, 160, 132)), (615, (122, 132, 108))], 58, grain=0.3))
    block(c, -10, 140, TW + 10, 150, rgb(112, 80, 50), hi=0.3)
    stains(c, 59, (12, 24, 20), 0.45)
    _wainscot(c, 462, 61, ((92, 62, 42), (48, 30, 24)), 128)
    return c


def wall_study():
    """Warm boards with a bookcase built in: the one room someone cared for."""
    w = TW * 2
    c = _open_canvas(w, [(0, (26, 18, 18)), (170, (88, 60, 44)), (420, (112, 76, 52)), (615, (56, 38, 30))], 63,
                     blotch=0.3, grain=0.3)
    m = Mask(w, WH)
    for x in range(0, w, 64):
        m.rect(x, 0, x + 2, WH)
    k = m.done(0.4)
    c.paint(k, rgb(20, 10, 8), 0.65)
    c.add(rolled(k, 2, 0), (210, 160, 110), 0.14)
    rng = random.Random(65)
    for left, right in ((110, 420), (640, 900)):
        block(c, left - 14, 150, right + 14, 500, rgb(70, 46, 32), hi=0.3, lo=0.6)
        m = Mask(w, WH)
        m.rect(left, 164, right, 488)
        c.paint(m.done(), textured(w, WH, [(164, (26, 17, 16)), (488, (44, 29, 24))], 66))
        for shelf in (244, 326, 408, 488):
            x = left + 6
            while x < right - 10:
                if rng.random() < 0.13:
                    x += rng.randint(14, 36)
                    continue
                wide, tall = rng.randint(9, 19), rng.randint(42, 66)
                colour = rng.choice(((128, 56, 46), (60, 84, 96), (150, 112, 62), (74, 92, 62), (100, 70, 90),
                                     (160, 144, 116)))
                block(c, x, shelf - tall, min(x + wide, right - 4), shelf, rgb(*colour), hi=0.25, lo=0.55)
                x += wide + 1
            block(c, left - 2, shelf, right + 2, shelf + 10, rgb(92, 60, 40), hi=0.35, lo=0.55)
    c.add(wrap_blob(w, WH, 265, 300, 200, 190, 1.6), (255, 180, 90), 0.10)
    for x, y, a in ((486, 214, -6), (532, 236, 5), (952, 330, -4), (30, 260, 7)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in ((-19, -24), (19, -24), (19, 24), (-19, 24))]
        m = Mask(w, WH)
        m.poly(pts)
        k = m.done(0.4)
        c.paint(rolled(k, 3, 4), rgb(0, 0, 0), 0.4)
        c.paint(k, rgb(186, 172, 142))
        lines = Mask(w, WH)
        for i in range(-3, 4):
            lines.line([(x - 12, y + i * 5), (x + 12 - (i % 3) * 3, y + i * 5 + a * 0.1)], 1.2)
        c.paint(lines.done(), rgb(70, 60, 50), 0.6)
        rivets(c, [(x, y - 20)], 2.6, (110, 40, 34), (255, 190, 170))
    _wainscot(c, 520, 67, ((86, 56, 36), (40, 26, 20)), 128)
    return c


def wall_archive():
    """Shelving to the ceiling, boxes, soot."""
    c = _open_canvas(TW, [(0, (18, 14, 14)), (170, (58, 44, 36)), (420, (70, 52, 40)), (615, (34, 26, 24))], 71,
                     blotch=0.3)
    rng = random.Random(73)
    shelves = (150, 242, 334, 426, 518)
    for shelf in shelves:
        x = 14
        while x < TW - 40:
            if rng.random() < 0.18:
                x += rng.randint(20, 60)
                continue
            wide, tall = rng.randint(24, 50), rng.randint(44, 70)
            colour = rng.choice(((142, 112, 74), (120, 92, 66), (92, 104, 116), (130, 66, 54), (160, 138, 100)))
            x1 = min(x + wide, TW - 14)
            if x < 266 and x1 > 246:
                x1 = 246
                if x1 - x < 18:
                    x = 266
                    continue
            block(c, x, shelf - tall, x1, shelf, textured(TW, WH, [(shelf - tall, colour),
                  (shelf, tuple(v * 0.62 for v in colour))], 75, grain=0.25), hi=0.2, lo=0.5)
            label = Mask(TW, WH)
            label.rect(x + 5, shelf - tall + 14, x1 - 5, shelf - tall + 27)
            c.paint(label.done(), rgb(196, 180, 146), 0.75)
            x = x1 + rng.randint(2, 7)
    for shelf in shelves:
        block(c, -10, shelf, TW + 10, shelf + 11, rgb(78, 58, 42), hi=0.35, lo=0.6)
    for x in (0, 256):
        for o in (0, TW):
            block(c, x + o - 9, -10, x + o + 9, 560, rgb(56, 42, 34), hi=0.25, lo=0.55)
    soot = np.clip((noise(TW, WH, 110, 77) - 0.52) * 3.4, 0, 1)
    c.paint(soot, rgb(8, 6, 8), 0.72)
    block(c, -10, 556, TW + 10, 620, textured(TW, WH, [(556, (50, 36, 30)), (615, (22, 16, 16))], 79))
    return c


def wall_medical():
    """Pale green tile, a red line, grime near the floor."""
    c = _open_canvas(TW, [(0, (30, 46, 48)), (170, (112, 150, 136)), (400, (134, 172, 156)), (615, (78, 100, 94))], 83,
                     blotch=0.26, grain=0.08)
    rng = random.Random(85)
    m = Mask(TW, WH)
    for x in range(0, TW, 64):
        m.rect(x, 0, x + 3, 556)
    for y in range(44, 556, 64):
        m.rect(0, y, TW, y + 3)
    k = m.done(0.4)
    c.paint(k, rgb(30, 52, 50), 0.6)
    c.add(rolled(k, 2, 2), (220, 255, 240), 0.14)
    for _ in range(5):
        x, y = rng.randrange(0, TW, 64), 44 + rng.randrange(0, 8) * 64
        hole = Mask(TW, WH)
        hole.rect(x + 3, y + 3, x + 64, y + 64)
        k = hole.done()
        c.paint(k, textured(TW, WH, [(0, (40, 46, 44)), (615, (54, 56, 50))], 87, grain=0.35), 0.92)
        c.paint(np.clip(k - rolled(k, 0, 4), 0, 1), rgb(0, 0, 0), 0.5)
    block(c, -10, 352, TW + 10, 366, rgb(160, 70, 62), hi=0.3, lo=0.4)
    block(c, -10, 370, TW + 10, 374, rgb(188, 196, 190), hi=0.2, lo=0.2)
    stains(c, 89, (40, 58, 36), 0.5, 6, 220, 260)
    block(c, -10, 556, TW + 10, 620, textured(TW, WH, [(556, (70, 88, 90)), (615, (30, 40, 46))], 91), hi=0.35)
    cracks(c, 93, 5)
    return c


def wall_storage():
    """Corrugated iron, rails and rust."""
    c = _open_canvas(TW, [(0, (26, 24, 28)), (170, (90, 82, 80)), (420, (106, 96, 90)), (615, (58, 50, 50))], 95,
                     blotch=0.3, grain=0.18)
    xs = np.arange(TW, dtype=np.float32)
    wave = 0.78 + 0.34 * np.cos((xs - 8) / 32.0 * math.tau)
    c.shade(np.repeat(wave[None, :], WH, axis=0).astype(np.float32))
    rust = np.clip((noise(TW, WH, 90, 97) - 0.52) * 3.2, 0, 1)
    c.paint(rust * (0.6 + noise(TW, WH, 8, 98, 2) * 0.6), rgb(132, 70, 38), 0.6)
    stains(c, 99, (60, 30, 20), 0.5)
    for y in (188, 424):
        block(c, -10, y, TW + 10, y + 18, rgb(62, 56, 58), hi=0.3, lo=0.6)
        rivets(c, [(x, y + 9) for x in range(16, TW, 64)])
    block(c, -10, 528, TW + 10, 540, rgb(176, 134, 50), hi=0.2)
    c.paint((noise(TW, WH, 20, 101) > 0.58).astype(np.float32) * (np.arange(WH)[:, None] > 526)
            * (np.arange(WH)[:, None] < 542), rgb(60, 48, 40), 0.7)
    block(c, -10, 552, TW + 10, 620, textured(TW, WH, [(552, (56, 48, 50)), (615, (24, 20, 24))], 103, grain=0.3))
    return c


def wall_tunnel():
    """Old brick, damp, with two service pipes."""
    c = _open_canvas(TW, [(0, (18, 14, 18)), (170, (88, 54, 46)), (420, (102, 64, 52)), (615, (48, 32, 30))], 105,
                     blotch=0.46, grain=0.3)
    m = Mask(TW, WH)
    for row, y in enumerate(range(0, WH, 26)):
        m.rect(0, y, TW, y + 4)
        for x in range((row % 2) * 32, TW, 64):
            m.rect(x, y, x + 4, y + 26)
    k = m.done(0.8)
    c.paint(k, rgb(20, 16, 18), 0.8)
    c.add(np.clip(rolled(k, 0, 3) - k, 0, 1), (190, 140, 120), 0.14)
    damp = np.clip((noise(TW, WH, 120, 107) - 0.48) * 3, 0, 1)
    c.paint(damp, rgb(12, 22, 26), 0.66)
    stains(c, 109, (8, 14, 18), 0.65)
    pipe(c, 120, 26, ((120, 140, 150), (58, 74, 88), (12, 18, 28)), (100, 356))
    pipe(c, 158, 8, ((168, 116, 76), (110, 66, 44), (30, 18, 16)), (100, 356), 10)
    pipe(c, 548, 30, ((108, 140, 138), (52, 80, 84), (12, 22, 28)), (100, 356))
    return c


def wall_power():
    """Riveted plate, a yellow line, cable trays."""
    c = _open_canvas(TW, [(0, (20, 22, 30)), (170, (72, 80, 94)), (420, (86, 94, 108)), (615, (44, 50, 64))], 111,
                     blotch=0.3, grain=0.18)
    for x in (0, 256):
        for y0, y1 in ((92, 276), (282, 500)):
            block(c, x + 4, y0, x + 252, y1, textured(TW, WH, [(y0, (84, 94, 110)), (y1, (64, 72, 88))], 113,
                                                        grain=0.2), hi=0.2, lo=0.55)
            rivets(c, [(x + dx, y) for dx in (16, 128, 240) for y in (y0 + 12, y1 - 12)])
    stains(c, 115, (24, 18, 20), 0.55)
    band = Mask(TW, WH)
    band.rect(0, 440, TW, 466)
    k = band.done()
    c.paint(k, rgb(178, 136, 44), 0.9)
    stripes = Mask(TW, WH)
    for x in range(-64, TW + 64, 64):
        stripes.poly([(x, 466), (x + 22, 466), (x + 48, 440), (x + 26, 440)])
    c.paint(stripes.done() * k, rgb(24, 22, 24), 0.9)
    c.paint(k * np.clip((noise(TW, WH, 40, 117) - 0.45) * 3, 0, 1), rgb(40, 36, 40), 0.75)
    m = Mask(TW, WH)
    for y in (108, 120, 132):
        m.line([(0, y), (128, y + 7), (256, y), (384, y + 7), (512, y)], 6, round_ends=False)
    k = m.done(0.4)
    c.paint(k, rgb(14, 14, 20))
    lit(c, k, (130, 140, 170), 0, 2, 0.4)
    block(c, -10, 540, TW + 10, 620, textured(TW, WH, [(540, (46, 52, 66)), (615, (18, 20, 30))], 119), hi=0.3)
    pipe(c, 562, 22, ((150, 110, 90), (94, 62, 54), (26, 18, 20)))
    return c


def wall_restricted(plain=False):
    """Bare charcoal concrete, the red line, the warning."""
    c = _open_canvas(TW, [(0, (18, 14, 22)), (170, (68, 58, 74)), (420, (82, 70, 86)), (615, (40, 32, 44))], 121,
                     blotch=0.36, grain=0.22)
    m = Mask(TW, WH)
    for x in (0, 256):
        m.rect(x, 0, x + 3, WH)
    for y in (168, 500):
        m.rect(0, y, TW, y + 3)
    k = m.done(0.5)
    c.paint(k, rgb(10, 6, 14), 0.7)
    c.add(rolled(k, 2, 2), (170, 150, 200), 0.1)
    stains(c, 123, (26, 6, 12), 0.6)
    block(c, -10, 396, TW + 10, 416, rgb(146, 40, 40), hi=0.25, lo=0.4)
    block(c, -10, 424, TW + 10, 430, rgb(146, 40, 40), hi=0.2, lo=0.3)
    label = Image.new("L", (TW, WH), 0)
    font = ImageFont.truetype(os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf"), 17)
    ImageDraw.Draw(label).text((34, 456), "RESTRICTED  •  LEVEL 4", font=font, fill=255, anchor="lm")
    worn = np.asarray(label, np.float32) / 255.0 * np.clip(noise(TW, WH, 14, 125) * 1.9 - 0.25, 0, 1)
    if not plain:
        c.paint(worn, rgb(196, 184, 176), 0.8)
    block(c, -10, 556, TW + 10, 620, textured(TW, WH, [(556, (42, 34, 48)), (615, (16, 12, 22))], 127, grain=0.3))
    cracks(c, 129, 6)
    return c


def wall_observation():
    """Dark steel, rivets and one cold strip of light."""
    c = _open_canvas(TW, [(0, (8, 14, 28)), (170, (40, 58, 86)), (420, (52, 74, 104)), (615, (26, 38, 60))], 131,
                     blotch=0.28)
    for x in range(0, TW, 128):
        block(c, x + 3, 96, x + 125, 520, textured(TW, WH, [(96, (40, 58, 88)), (520, (52, 74, 102))], 133),
              hi=0.16, lo=0.5)
        rivets(c, [(x + dx, y) for dx in (16, 112) for y in (112, 300, 504)], 3.2)
    stains(c, 135, (6, 12, 24), 0.55)
    block(c, -10, 66, TW + 10, 80, rgb(30, 44, 66), hi=0.2)
    glow = Mask(TW, WH)
    glow.rect(0, 72, TW, 76)
    c.paint(glow.done(), rgb(150, 226, 255))
    c.add(glow.done(9.0), (90, 200, 255), 1.0)
    block(c, -10, 528, TW + 10, 620, textured(TW, WH, [(528, (34, 48, 74)), (615, (10, 16, 30))], 137), hi=0.3)
    pipe(c, 556, 18, ((110, 160, 190), (50, 86, 116), (10, 20, 36)))
    return c


WALLS = {
    "labs": wall_labs, "security": wall_security, "reception": wall_reception, "offices": wall_offices,
    "study": wall_study, "archive": wall_archive, "medical": wall_medical, "storage": wall_storage,
    "tunnel": wall_tunnel, "power": wall_power, "restricted": wall_restricted, "observation": wall_observation,
}


@lru_cache(maxsize=None)
def wall(theme, plain=False):
    """`plain` leaves out the one-off details that an opening would cut in half."""
    c = WALLS[theme](plain=True) if plain and theme in ("reception", "offices", "restricted") else WALLS[theme]()
    top_dark(c)
    bottom_dark(c)
    return c


# ===================================================================== bays
# How the openings of each area look: shape, frame and the light inside them.
BAYS = {
    "labs": dict(shape="arch", frame="stone", rim=(128, 210, 204), post=(74, 96, 120)),
    "security": dict(shape="window", frame="steel", rim=(150, 196, 232), post=(70, 80, 98)),
    "reception": dict(shape="arch", frame="wood", rim=(255, 204, 140), post=(96, 66, 46)),
    "offices": dict(shape="window", frame="blinds", rim=(240, 200, 140), post=(92, 62, 42)),
    "archive": dict(shape="window", frame="shelf", rim=(240, 184, 112), post=(62, 44, 34)),
    "medical": dict(shape="window", frame="glass", rim=(168, 255, 220), post=(128, 160, 150)),
    "storage": dict(shape="window", frame="mesh", rim=(255, 170, 100), post=(112, 74, 52)),
    "tunnel": dict(shape="hole", frame="rubble", rim=(120, 196, 220), post=(98, 70, 48)),
    "power": dict(shape="window", frame="bars", rim=(255, 156, 90), post=(78, 86, 100)),
    "restricted": dict(shape="slits", frame="slits", rim=(190, 140, 255), post=(70, 58, 76)),
    "observation": dict(shape="arch", frame="curtainwall", rim=(150, 226, 255), post=(44, 66, 98)),
}


def _opening(w, half, shape, seed):
    """The see-through part, as a mask, and the y of its highest point."""
    cx = w / 2
    m = Mask(w, WH)
    if shape == "arch":
        spring = {70: 214, 130: 262, 180: 298}[half]
        m.ellipse(cx - half, spring - half, cx + half, spring + half)
        o = m.done()
        o[spring:, :] = 0
        lower = Mask(w, WH)
        lower.rect(cx - half, spring - 1, cx + half, SILL)
        return np.maximum(o, lower.done()), spring - half
    if shape == "window":
        top = {70: 176, 130: 146, 180: 126}[half]
        m.rect(cx - half, top, cx + half, SILL, r=10)
        return m.done(), top
    if shape == "slits":
        for dx in (-46, 0, 46):
            m.rect(cx + dx - 11, 150, cx + dx + 11, 388, r=11)
        return m.done(), 150
    # A hole knocked through brickwork.
    rng = random.Random(seed)
    top = {70: 190, 130: 150, 180: 118}[half]
    spring = top + half
    pts = [(cx - half, SILL + 6)]
    steps = 22
    for i in range(steps + 1):
        a = math.pi + i / steps * math.pi
        jag = rng.uniform(-18, 10)
        pts.append((cx + math.cos(a) * (half + jag), spring + math.sin(a) * (spring - top + jag)))
    pts.append((cx + half + rng.uniform(-8, 6), 400))
    pts.append((cx + half, SILL + 6))
    for i in range(1, 8):
        pts.append((cx + half - i * half / 4, SILL + rng.uniform(-22, 6)))
    m.poly(pts)
    return m.done(0.6), top


def _post(c, left, theme, colour, seed):
    """The pillar at the edge of a bay; it also hides the join with the wall."""
    w = c.w
    right = left + PILLAR
    body = Mask(w, WH)
    body.rect(left, -10, right, WH + 10)
    k = body.done(0.4)
    xs = np.arange(w, dtype=np.float32)
    u = np.clip((xs - left) / PILLAR, 0, 1)
    shade = np.interp(u, [0, 0.16, 0.44, 1.0], [0.55, 1.2, 0.96, 0.4])
    col = textured(w, WH, [(0, tuple(v * 0.3 for v in colour)), (200, colour), (615, tuple(v * 0.6 for v in colour))],
                   seed, blotch=0.3, grain=0.2)
    c.paint(k, col * shade[None, :, None])
    if theme in ("labs", "tunnel"):
        lines = Mask(w, WH)
        for y in range(120, 540, 62 if theme == "labs" else 148):
            lines.rect(left, y, right, y + 3)
        c.paint(lines.done(0.4) * k, rgb(12, 16, 26), 0.7)
    if theme == "tunnel":
        grain = Mask(w, WH)
        for dx in (14, 27, 39):
            grain.line([(left + dx, 0), (left + dx + 3, 210), (left + dx - 2, 420), (left + dx + 1, 616)], 1.6)
        c.paint(grain.done() * k, rgb(30, 18, 10), 0.6)
        block(c, left - 8, 150, right + 8, 176, rgb(62, 66, 74), hi=0.25, lo=0.55)
        rivets(c, [(left + 2, 163), (right - 2, 163)], 3.4)
    elif theme in ("reception", "offices", "archive"):
        brass = rgb(166, 128, 74) if theme == "reception" else rgb(104, 74, 48)
        block(c, left - 8, 134, right + 8, 156, brass, hi=0.35, lo=0.5)
        block(c, left - 6, 450, right + 6, 466, brass, hi=0.35, lo=0.5)
        block(c, left + 12, 176, right - 12, 434, col * shade[None, :, None], hi=0.14, lo=0.45)
    else:
        for y in (250, 540):
            block(c, left - 7, y, right + 7, y + 26, rgb(*(v * 0.72 for v in colour)), hi=0.25, lo=0.55)
            rivets(c, [(left + 4, y + 13), (right - 4, y + 13)], 3.2)
        if theme == "power":
            stripes = Mask(w, WH)
            for y in range(430, 500, 24):
                stripes.poly([(left, y + 12), (right, y - 8), (right, y + 4), (left, y + 24)])
            c.paint(stripes.done() * k, rgb(182, 140, 46), 0.85)
        if theme == "restricted":
            block(c, left, 396, right, 416, rgb(146, 40, 40), hi=0.2)
        if theme in ("observation", "security"):
            strip = Mask(w, WH)
            strip.rect(left + 23, 290, left + 28, 500)
            tone = (150, 226, 255) if theme == "observation" else (190, 210, 235)
            c.paint(strip.done() * k, rgb(*tone), 0.85)
            c.add(strip.done(7.0), tone, 0.55)
    edge = Mask(w, WH)
    edge.rect(left - 2, 0, left, WH)
    edge.rect(right, 0, right + 5, WH)
    c.paint(edge.done(1.2) * (c.a > 0.5), rgb(0, 0, 6), 0.55)


def bay(theme, size):
    """One piece of wall with an opening in it, to lay over the gap."""
    half = SIZES[size]
    style = BAYS[theme]
    w = half * 2 + EDGE * 2
    cx = w / 2
    seed = 200 + half + sum(ord(ch) for ch in theme)
    base = wall(theme, True)
    c = Canvas(w, WH)
    reps = w // base.w + 2
    c.c = np.tile(base.c, (1, reps, 1))[:, :w].copy()
    c.a = np.tile(base.a, (1, reps))[:, :w].copy()
    opening, top = _opening(w, half, style["shape"], seed)
    frame, rim = style["frame"], style["rim"]

    if frame in ("stone", "wood", "curtainwall", "steel", "blinds", "glass", "mesh", "bars", "slits"):
        thick = {"stone": 38, "wood": 22, "curtainwall": 26, "steel": 20, "blinds": 18, "glass": 14,
                 "mesh": 22, "bars": 26, "slits": 14}[frame]
        outer = grow(opening, thick)
        outer[SILL + 14:, :] = 0
        ring = np.clip(outer - grow(opening, 1), 0, 1)
        tone = {"stone": (92, 118, 144), "wood": (112, 78, 52), "curtainwall": (46, 70, 104),
                "steel": (84, 98, 118), "blinds": (116, 82, 54), "glass": (170, 196, 188), "mesh": (104, 76, 58),
                "bars": (84, 90, 102), "slits": (96, 84, 104)}[frame]
        c.paint(ring, textured(w, WH, [(0, tuple(v * 0.45 for v in tone)), (260, tone),
                                       (615, tuple(v * 0.55 for v in tone))], seed + 1, grain=0.2))
        c.paint(np.clip(ring - rolled(ring, 0, 3), 0, 1), rgb(220, 232, 245), 0.22)
        c.paint(np.clip(rolled(outer, 4, 5) - outer, 0, 1), rgb(0, 0, 6), 0.45)
        if frame == "stone":
            joints = Mask(w, WH)
            spring = top + half
            for i in range(13):
                a = math.pi + i * math.pi / 12
                joints.line([(cx + math.cos(a) * half, spring + math.sin(a) * half),
                             (cx + math.cos(a) * (half + thick), spring + math.sin(a) * (half + thick))], 3)
            for y in (spring + 74, spring + 150):
                joints.rect(cx - half - thick, y, cx - half, y + 3)
                joints.rect(cx + half, y, cx + half + thick, y + 3)
            c.paint(joints.done(0.4), rgb(14, 22, 36), 0.85)
        elif frame in ("steel", "curtainwall", "bars", "mesh"):
            pts = [(cx + s * (half + thick / 2), y) for s in (-1, 1) for y in range(int(top) + 30, SILL, 72)]
            rivets(c, pts, 3.0)

    grown = grow(opening, 6)
    c.paint(np.clip(grown - opening, 0, 1), rgb(10, 20, 30), 0.9)
    c.paint(np.clip(grow(opening, 2) - opening, 0, 1), rgb(*rim), 0.85)
    c.erase(opening)

    inside = np.zeros((WH, w), np.float32)
    if frame == "stone":
        m = Mask(w, WH)
        m.rect(cx - half, SILL - 92, cx + half, SILL - 82, r=4)
        for x in np.arange(cx - half + 22, cx + half - 8, 42):
            m.rect(x, SILL - 86, x + 7, SILL)
            m.circle(x + 3.5, SILL - 91, 6.5)
        inside = m.done(0.4)
    elif frame == "wood":
        m = Mask(w, WH)
        m.rect(cx - 4, top, cx + 4, SILL)
        for y in (top + half + 4, SILL - 110):
            m.rect(cx - half, y, cx + half, y + 7)
        if half > 100:
            for x in (cx - half / 2, cx + half / 2):
                m.rect(x - 3, top + half + 4, x + 3, SILL)
            for a in (225, 270, 315):
                m.line([(cx, top + half + 6), (cx + math.cos(math.radians(a)) * half,
                                              top + half + 6 + math.sin(math.radians(a)) * half)], 6, round_ends=False)
        inside = m.done(0.3) * grow(opening, 1)
    elif frame == "curtainwall":
        m = Mask(w, WH)
        for x in np.linspace(cx - half, cx + half, 4)[1:-1]:
            m.rect(x - 3, top, x + 3, SILL)
        m.rect(cx - half, top + half, cx + half, top + half + 6)
        m.rect(cx - half, SILL - 60, cx + half, SILL - 52)
        inside = m.done(0.3) * grow(opening, 1)
    elif frame == "steel":
        m = Mask(w, WH)
        for x in np.linspace(cx - half, cx + half, 3 if half > 100 else 2)[1:-1]:
            m.rect(x - 4, top, x + 4, SILL)
        m.rect(cx - half, top + 96, cx + half, top + 103)
        inside = m.done(0.3) * grow(opening, 1)
    elif frame == "blinds":
        m = Mask(w, WH)
        rng = random.Random(seed + 3)
        y = top + 4
        while y < top + 150:
            tilt = rng.uniform(-2.5, 2.5) + (9 if rng.random() < 0.12 else 0)
            m.line([(cx - half, y), (cx + half, y + tilt)], 7, round_ends=False)
            y += 13
        m.rect(cx - 3, top, cx + 3, SILL)
        inside = m.done(0.4) * grow(opening, 1)
    elif frame == "glass":
        m = Mask(w, WH)
        for x in np.linspace(cx - half, cx + half, 3 if half > 100 else 2)[1:-1]:
            m.rect(x - 3, top, x + 3, SILL)
        m.rect(cx - half, SILL - 118, cx + half, SILL - 112)
        inside = m.done(0.3) * grow(opening, 1)
    elif frame == "mesh":
        m = Mask(w, WH)
        for x in range(int(cx - half - 420), int(cx + half), 30):
            m.line([(x, top), (x + 400, top + 400)], 2.2, round_ends=False)
            m.line([(x + 400, top), (x, top + 400)], 2.2, round_ends=False)
        m.rect(cx - 5, top, cx + 5, SILL)
        inside = m.done(0.25) * grow(opening, 1)
    elif frame == "bars":
        m = Mask(w, WH)
        for x in np.arange(cx - half + 30, cx + half - 10, 40):
            m.rect(x, top, x + 9, SILL)
        for y in (top + 70, SILL - 90):
            m.rect(cx - half, y, cx + half, y + 11)
        inside = m.done(0.3) * grow(opening, 1)

    if inside.any():
        dark = {"wood": (44, 28, 22), "blinds": (38, 30, 26), "glass": (130, 156, 150), "mesh": (50, 34, 28)}
        c.paint(inside, rgb(*dark.get(frame, (11, 18, 30))), 0.96 if frame != "blinds" else 0.92)
        lit(c, inside, rim, 2, 1, 0.45)

    if frame == "glass":
        streaks = Mask(w, WH)
        for x, wide in ((cx - half * 0.7, 34), (cx - half * 0.25, 9), (cx + half * 0.55, 22)):
            streaks.poly([(x, SILL), (x + wide, SILL), (x + wide + 96, top), (x + 96, top)])
        c.paint(streaks.done(3.0) * opening, rgb(214, 255, 240), 0.10)
        c.paint(opening * np.clip((noise(w, WH, 60, seed + 4) - 0.4) * 2, 0, 1), rgb(120, 170, 150), 0.22)
        if half > 100:
            _curtain(c, cx - half - 4, cx - half + 74, top - 6, SILL - 6, seed + 5)
    if frame == "shelf":
        _shelf_frame(c, cx, half, top, rim, seed)
    if frame == "rubble":
        _rubble_frame(c, cx, half, top, opening, seed)
    if style["shape"] != "slits" and frame not in ("rubble", "shelf"):
        block(c, cx - half - 34, SILL, cx + half + 34, SILL + 20, rgb(*(v * 0.95 for v in style["post"])),
              hi=0.35, lo=0.55, r=4)
    for left in (0, w - PILLAR):
        _post(c, left, theme, style["post"], seed + 7)
    top_dark(c, 160, 0.9)
    return c.image()


def _curtain(c, x0, x1, y0, y1, seed):
    rng = random.Random(seed)
    m = Mask(c.w, WH)
    pts = [(x0, y0), (x1, y0), (x1 - 12, y0 + 90), (x1 - 34, y0 + 220), (x1 - 8, y1 - 40), (x1 - 18, y1)]
    for i in range(6):
        pts.append((x1 - 18 - (x1 - x0 - 18) * (i + 1) / 6, y1 + rng.uniform(-22, 8)))
    m.poly(pts)
    k = m.done(0.6)
    xs = np.arange(c.w, dtype=np.float32)
    fold = 0.72 + 0.36 * np.sin((xs - x0) / 7.4)
    col = vgrad(c.w, WH, [(y0, (100, 140, 126)), (y1, (68, 98, 92))]) * fold[None, :, None]
    c.paint(k, col, 0.96)
    block(c, x0 - 4, y0 - 6, x1 + 30, y0 + 3, rgb(60, 70, 74))


def _shelf_frame(c, cx, half, top, rim, seed):
    w = c.w
    rng = random.Random(seed)
    for x in (cx - half - 14, cx + half - 4):
        block(c, x, top - 26, x + 18, 556, rgb(72, 52, 38), hi=0.28, lo=0.6)
    block(c, cx - half - 24, top - 30, cx + half + 24, top - 4, rgb(80, 58, 42), hi=0.35, lo=0.6)
    for shelf in (334, 426):
        x = cx - half + 6
        end = cx - half + rng.uniform(40, 70)
        while x < end:
            tall, wide = rng.randint(22, 56), rng.randint(9, 16)
            block(c, x, shelf - tall, x + wide, shelf, rgb(*rng.choice(((112, 86, 60), (96, 60, 48), (76, 84, 92)))),
                  hi=0.2, lo=0.5)
            x += wide + 2
        block(c, cx - half, shelf, cx + half, shelf + 9, rgb(70, 50, 36), hi=0.35, lo=0.55)
    x = cx - half + 4
    while x < cx + half - 30:
        wide, tall = rng.randint(30, 58), rng.randint(20, 62)
        if rng.random() < 0.72:
            block(c, x, SILL - tall, x + wide, SILL, rgb(*rng.choice(((128, 100, 68), (106, 84, 62), (86, 94, 104)))),
                  hi=0.24, lo=0.55)
        x += wide + rng.randint(3, 22)
    block(c, cx - half - 24, SILL, cx + half + 24, SILL + 16, rgb(84, 62, 44), hi=0.35, lo=0.6)
    soot = np.clip((noise(w, WH, 90, seed + 9) - 0.55) * 3.5, 0, 1)
    c.paint(soot * (c.a > 0.5), rgb(8, 6, 8), 0.6)


def _rubble_frame(c, cx, half, top, opening, seed):
    w = c.w
    rng = random.Random(seed)
    edge = np.clip(grow(opening, 7) - opening, 0, 1)
    ys, xs = np.nonzero(edge > 0.5)
    if len(xs):
        order = np.argsort(np.arctan2(ys - (top + half), xs - cx))
        i = 0
        while i < len(order):
            x, y = float(xs[order[i]]) + rng.uniform(-7, 7), float(ys[order[i]]) + rng.uniform(-6, 6)
            i += rng.randint(60, 250)
            if y > SILL - 20:
                continue
            ang = rng.uniform(-0.8, 0.8)
            ca, sa, size = math.cos(ang), math.sin(ang), rng.uniform(0.55, 1.35)
            pts = [(x + (px * ca - py * sa) * size, y + (px * sa + py * ca) * size)
                   for px, py in ((-15, -8), (rng.uniform(6, 15), -9), (16, 7), (-12, rng.uniform(5, 10)))]
            m = Mask(w, WH)
            m.poly(pts)
            k = m.done(0.4)
            tone = rng.choice(((112, 70, 56), (90, 58, 50), (72, 50, 46)))
            c.paint(rolled(k, 3, 4), rgb(0, 0, 0), 0.45)
            c.paint(k, rgb(*tone))
            lit(c, k, (190, 150, 130), 2, 2, 0.4)
    for _ in range(46):
        x = cx + rng.uniform(-half - 10, half + 10)
        r = rng.uniform(7, 22)
        y = SILL + rng.uniform(-8, 12)
        m = Mask(w, WH)
        m.poly([(x - r, y + r * 0.6), (x - r * 0.4, y - r * rng.uniform(0.4, 0.9)),
                (x + r * 0.5, y - r * rng.uniform(0.2, 0.7)), (x + r, y + r * 0.6)])
        k = m.done(0.4)
        c.paint(k, rgb(*rng.choice(((70, 46, 40), (54, 40, 38), (86, 58, 48)))))
        lit(c, k, (150, 190, 205), 1, 2, 0.35)


# ================================================================ backdrops
def _sky(stops, seed, haze, strength=0.9):
    c = Canvas(FAR_W, FAR_H)
    c.paint(np.ones((FAR_H, FAR_W), np.float32), vgrad(FAR_W, FAR_H, stops))
    n = noise(FAR_W, FAR_H, 260, seed)
    c.add(np.clip(n - 0.45, 0, 1), haze, strength)
    return c


def _mist(c, seed, colour, alpha=0.55, start=330, span=230.0, cell=190):
    mist = np.clip((noise(FAR_W, FAR_H, cell, seed) - 0.38) * 2.2, 0, 1)
    mist *= np.clip((np.arange(FAR_H)[:, None] - start) / span, 0, 1)
    c.paint(mist, rgb(*colour), alpha)


def _lamp(c, x, y, colour, r=90, strength=0.8, core=5):
    c.add(wrap_blob(FAR_W, FAR_H, x, y, r, r, 2.0), colour, strength)
    m = Mask(FAR_W, FAR_H)
    for o in (-FAR_W, 0, FAR_W):
        m.circle(x + o, y, core)
    c.paint(m.done(1.2), rgb(*(min(255, v + 60) for v in colour)))


def _layer(c, draw, colour, blur=2.0, alpha=1.0):
    """Shapes that repeat sideways, painted in one flat tone."""
    m = Mask(FAR_W, FAR_H)
    for o in (-FAR_W, 0, FAR_W):
        draw(m, o)
    k = m.done(blur)
    c.paint(k, rgb(*colour), alpha)
    return k


def _crystal(body, tone, x, base, tall, wide, lean, down=False):
    """One six-sided crystal: a lit face, a shaded face and a pointed cap.

    `tone` holds how bright each part is, so a later crystal hides an earlier one."""
    d = 1.0 if down else -1.0

    def p(u, v):
        return (x + lean * u + v * wide, base + d * tall * u)

    apex, ridge = p(1.0, 0.0), p(0.78, -0.1)
    outline = [p(0, -0.42), p(0.74, -0.5), apex, p(0.7, 0.5), p(0, 0.42)]
    body.poly(outline)
    tone.poly(outline, 40)                                             # shaded face
    tone.poly([p(0, -0.42), p(0.74, -0.5), apex, ridge, p(0, -0.1)], 105)   # lit face
    tone.poly([p(0.74, -0.5), apex, ridge], 165)                       # cap
    tone.line([p(0, -0.1), ridge, apex], 1.6, 225, False)
    tone.line([p(0, -0.42), p(0.74, -0.5), apex], 1.4, 190, False)


def _crystals_far(c, seed, count, base, tall, colour, edge, blur, spread=60, down=False, alpha=1.0, ground=None):
    """Clusters that fan out from one root, growing from a rocky floor or ceiling."""
    rng = random.Random(seed)
    clusters = []
    for i in range(count):
        cx = (i + rng.uniform(-0.15, 1.15)) * FAR_W / count
        size = rng.uniform(0.5, 1.15)
        drop = rng.uniform(-24, 30)
        spires = []
        for k in range(rng.randint(3, 6)):
            t = rng.uniform(-1, 1) if k else rng.uniform(-0.2, 0.2)
            h = tall * size * (rng.uniform(0.82, 1.0) if not k else rng.uniform(0.3, 0.72) * (1.0 - 0.25 * abs(t)))
            spires.append((cx + t * spread * 0.55 * size, h, max(9.0, h * rng.uniform(0.17, 0.25)),
                           t * h * 0.36 + rng.uniform(-0.05, 0.05) * h, drop + rng.uniform(-6, 12)))
        spires.sort(key=lambda sp: -sp[1])                              # the tallest stands at the back
        clusters.append(spires)

    d = 1 if down else -1
    steps = 18
    ridge = [base - d * rng.uniform(6, 44) for _ in range(steps)]       # the rock they grow from
    body, tone = Mask(FAR_W, FAR_H), Mask(FAR_W, FAR_H)
    root = base + (-6 if down else 10)
    for o in (-FAR_W, 0, FAR_W):
        for spires in clusters:
            for x, h, w, lean, shift in spires:
                _crystal(body, tone, x + o, root + (-shift if down else shift), h, w, lean, down)
    k, t = body.done(blur), tone.done(blur * 0.6)
    base_colour, edge_colour = rgb(*colour), rgb(*edge)
    mixed = base_colour * 0.82 + (edge_colour - base_colour * 0.82) * np.clip(t - 0.1, 0, 1)[..., None] * 0.78
    c.paint(k, mixed, alpha)
    lit(c, k, edge, 3, 1, 0.22)
    rock = Mask(FAR_W, FAR_H)
    far_side = -10 if down else FAR_H + 10
    for o in (-FAR_W, 0, FAR_W):
        rock.poly([(o + FAR_W * j / steps, ridge[j % steps]) for j in range(steps + 1)]
                  + [(o + FAR_W, far_side), (o, far_side)])
    r = rock.done(blur)
    c.paint(r, rgb(*(ground or [int(v * 0.66) for v in colour])), alpha)
    lit(c, r, edge, 0, -3 if down else 3, 0.14)
    return k


def far_tanks():
    """The hall of specimen tanks behind the labs."""
    w, h = FAR_W, FAR_H
    rng = random.Random(3)
    c = _sky([(0, (4, 11, 18)), (230, (20, 56, 68)), (420, (30, 78, 86)), (719, (8, 22, 30))], 3, (40, 110, 118))

    def ribs(m, o):
        for x in range(40, w, 192):
            m.rect(x + o, 60, x + o + 34, h)
            m.poly([(x + o - 40, 60), (x + o + 74, 60), (x + o + 34, 130), (x + o, 130)])
        m.rect(o, 40, o + w, 66)

    _layer(c, ribs, (15, 42, 53), 3.5, 0.9)

    def pipes(m, o):
        for y, t in ((118, 12), (150, 7), (505, 16)):
            m.rect(o, y, o + w, y + t)
            for x in range(90, w, 256):
                m.rect(x + o, y - 4, x + o + 14, y + t + 4)

    _layer(c, pipes, (11, 31, 40), 1.6)
    for index, (cx, top, tall, wide) in enumerate(((230, 215, 285, 104), (640, 255, 240, 86),
                                                   (880, 180, 325, 122), (1330, 235, 262, 96))):
        c.add(blob(w, h, cx, top + tall / 2, wide * 2.1, tall * 0.92, 1.8), (60, 200, 170), 0.42)
        glass = Mask(w, h)
        glass.rect(cx - wide / 2, top, cx + wide / 2, top + tall, r=wide / 2.2)
        g = glass.done(0.8)
        c.paint(g, vgrad(w, h, [(0, (40, 120, 112)), (top, (52, 150, 134)), (top + tall, (132, 244, 204)),
                                (719, (132, 244, 204))]), 0.82)
        mid = top + tall * 0.5 + (-1) ** index * 14
        core, facet = Mask(w, h), Mask(w, h)
        for dx, dy, long, thick, turn in ((0, 8, 132, 34, -4), (-12, 24, 84, 24, -32), (13, 20, 92, 23, 29),
                                          (-4, 30, 58, 18, -62), (8, 28, 52, 17, 60), (1, 32, 56, 22, 178)):
            a = math.radians(turn + index * 11 - 90)
            ux, uy = math.cos(a), math.sin(a)
            bx, by = cx + dx, mid + dy + 22
            tip = (bx + ux * long * 0.78, by + uy * long * 0.78)
            tail = (bx - ux * long * 0.22, by - uy * long * 0.22)
            left = (bx - uy * thick / 2 + ux * long * 0.42, by + ux * thick / 2 + uy * long * 0.42)
            right = (bx + uy * thick / 2 + ux * long * 0.42, by - ux * thick / 2 + uy * long * 0.42)
            core.poly([tail, left, tip, right])
            facet.poly([tail, tip, right])
        k1, k2 = core.done(0.9), facet.done(0.9)
        c.paint(k1 * g, rgb(52, 48, 112), 0.88)
        c.paint(k2 * k1 * g, rgb(123, 111, 208), 0.6)
        c.add(np.clip(k1 - rolled(k1, 3, 0), 0, 1) * g, (190, 225, 255), 0.55)
        c.add(blob(w, h, cx, mid + 6, 34, 40, 1.6) * g, (159, 231, 255), 0.62)
        roots = Mask(w, h)
        for _ in range(5):
            x0 = cx + rng.uniform(-wide * 0.3, wide * 0.3)
            roots.line(cable(x0, top + tall - 6, cx + rng.uniform(-14, 14), mid + 44, rng.uniform(-26, 26)),
                       rng.uniform(1.2, 2.8))
        c.paint(roots.done(1.1) * g, rgb(34, 40, 92), 0.8)
        shine = Mask(w, h)
        shine.line([(cx - wide * 0.3, top + 40), (cx - wide * 0.3, top + tall - 44)], 7)
        shine.line([(cx + wide * 0.34, top + 70), (cx + wide * 0.34, top + 130)], 4)
        c.paint(shine.done(1.4), rgb(196, 255, 236), 0.34)
        for _ in range(16):
            bubble = Mask(w, h)
            bubble.circle(cx + rng.uniform(-wide * 0.36, wide * 0.36), rng.uniform(top + 30, top + tall - 20),
                          rng.uniform(1.2, 3.2))
            c.paint(bubble.done(0.5), rgb(205, 255, 240), 0.55)
        caps = Mask(w, h)
        caps.rect(cx - wide / 2 - 9, top - 22, cx + wide / 2 + 9, top + 12, r=7)
        caps.rect(cx - wide / 2 - 12, top + tall - 16, cx + wide / 2 + 12, top + tall + 26, r=7)
        caps.rect(cx - 9, 0, cx + 9, top - 20)
        caps.rect(cx - wide / 3, top + tall + 24, cx + wide / 3, h)
        k = caps.done(0.8)
        c.paint(k, rgb(9, 28, 36))
        c.add(k * rolled(1 - k, 0, 3), (90, 210, 185), 0.45)

    def walk(m, o):
        m.rect(o, 452, o + w, 462)
        m.rect(o, 416, o + w, 420)
        for x in range(10, w, 64):
            m.rect(x + o, 416, x + o + 5, 456)

    _layer(c, walk, (7, 24, 31), 1.0)
    cables = [(x, rng.uniform(-90, 90), rng.uniform(70, 230), rng.uniform(10, 70), rng.uniform(2, 4.5))
              for x in (rng.uniform(0, w) for _ in range(14))]

    def hang(m, o):
        for x, dx, y1, sag, t in cables:
            m.line(cable(x + o, -20, x + o + dx, y1, sag), t)

    _layer(c, hang, (7, 22, 29), 1.2)
    _mist(c, 8, (46, 108, 116))
    return c.image()


def far_atrium():
    """A tall hall under the mountain: galleries, banners, a few lamps left on."""
    w = FAR_W
    rng = random.Random(21)
    c = _sky([(0, (8, 10, 20)), (230, (38, 46, 68)), (430, (66, 58, 72)), (719, (18, 16, 28))], 21, (90, 70, 80), 0.7)
    for depth, (colour, blur, step, rail) in enumerate((((34, 40, 60), 3.4, 128, 0), ((22, 27, 44), 1.8, 256, 1))):

        def arches(m, o, step=step, depth=depth):
            for x in range(depth * 70, w, step):
                m.rect(x + o, 0, x + o + 26 + depth * 12, FAR_H)
                for base in (232, 396, 560):
                    m.rect(x + o, base - 14 - depth * 6, x + o + step, base + depth * 6)
                    m.poly([(x + o + 26, base - 150), (x + o + 26 + 26, base - 150), (x + o + 26, base - 112)])
                    m.poly([(x + o + step, base - 150), (x + o + step - 26, base - 150), (x + o + step, base - 112)])

        _layer(c, arches, colour, blur, 0.95)
        for base in (232, 396, 560):
            def bars(m, o, base=base, depth=depth):
                m.rect(o, base - 46, o + w, base - 42 + depth)
                for x in range(8, w, 26 + depth * 10):
                    m.rect(x + o, base - 44, x + o + 3 + depth, base - 12)

            _layer(c, bars, colour, blur * 0.6)
    for x in range(96, w, 256):
        for base in (232, 396):
            if rng.random() < 0.7:
                m = Mask(w, FAR_H)
                m.rect(x - 16, base - 84, x + 16, base - 14, r=14)
                c.paint(m.done(2.4), rgb(214, 148, 86), rng.uniform(0.45, 0.8))
                c.add(wrap_blob(w, FAR_H, x, base - 50, 80, 74, 2.0), (255, 180, 100), 0.34)
    for x in (384, 1152):
        m = Mask(w, FAR_H)
        m.rect(x - 34, 70, x + 34, 372)
        m.poly([(x - 34, 372), (x + 34, 372), (x + 34, 408), (x, 388), (x - 34, 408)])
        k = m.done(1.2)
        c.paint(k, vgrad(w, FAR_H, [(70, (30, 64, 76)), (408, (44, 90, 98))]) *
                (0.82 + 0.26 * np.sin(np.arange(w) / 9.0))[None, :, None])
        emblem = Mask(w, FAR_H)
        emblem.circle(x, 190, 22)
        emblem.circle(x, 190, 16, 0)
        emblem.poly([(x, 172), (x + 10, 190), (x, 214), (x - 10, 190)])
        c.paint(emblem.done(0.8), rgb(198, 170, 116), 0.85)
    for x, y in ((128, 300), (640, 156), (896, 318), (1408, 150)):
        m = Mask(w, FAR_H)
        m.line([(x, -10), (x, y - 12)], 3)
        m.poly([(x - 22, y), (x - 12, y - 16), (x + 12, y - 16), (x + 22, y)])
        c.paint(m.done(1.0), rgb(12, 14, 24))
        _lamp(c, x, y + 4, (255, 188, 110), 110, 0.55, 6)
    shafts = Mask(w, FAR_H)
    for x in (200, 760, 1240):
        shafts.poly([(x, -20), (x + 60, -20), (x + 250, FAR_H), (x + 110, FAR_H)])
    c.add(shafts.done(16.0), (140, 150, 200), 0.12)
    _mist(c, 27, (92, 74, 86), 0.5, 420)
    return c.image()


def far_stacks():
    """Archive shelving going back further than the torch could."""
    w = FAR_W
    rng = random.Random(31)
    c = _sky([(0, (10, 7, 8)), (250, (66, 45, 30)), (460, (48, 33, 27)), (719, (12, 8, 9))], 31, (120, 84, 44), 0.7)
    for depth, (colour, books, blur, step, gap) in enumerate((
            ((48, 34, 27), (84, 62, 42), 2.8, 128, 50), ((28, 20, 19), (58, 42, 32), 1.4, 384, 62))):
        files = []
        for x in range(30 + depth * 96, w, step):
            wide = 56 if depth == 0 else 92
            for y in range(70, 640, gap):
                bx = x + 6
                while bx < x + wide - 8:
                    bw = rng.randint(6, 16)
                    files.append((bx, y + gap - 6, bw, rng.randint(int(gap * 0.4), int(gap * 0.74)),
                                  rng.random()))
                    bx += bw + rng.randint(1, 8)

        def shelves(m, o, step=step, gap=gap, depth=depth):
            wide = 56 if depth == 0 else 92
            for x in range(30 + depth * 96, w, step):
                m.rect(x + o - 4, 56, x + o + 3, FAR_H)
                m.rect(x + o + wide - 3, 56, x + o + wide + 4, FAR_H)
                for y in range(70, 660, gap):
                    m.rect(x + o - 4, y - 6 + gap, x + o + wide + 4, y + gap)

        def boxes(m, o, files=files):
            for bx, by, bw, bh, pick in files:
                if pick < 0.8:
                    m.rect(bx + o, by - bh, bx + o + bw, by)

        _layer(c, boxes, books, blur, 0.9)
        _layer(c, shelves, colour, blur)
    for x, y in ((220, 190), (590, 300), (1010, 170), (1360, 330)):
        m = Mask(w, FAR_H)
        m.line([(x, -10), (x, y - 8)], 2.4)
        c.paint(m.done(0.8), rgb(10, 7, 8))
        _lamp(c, x, y, (255, 190, 104), 150, 0.55, 7)

    def ladder(m, o):
        for x, lean in ((460, 46), (1200, -40)):
            m.line([(x + o, 660), (x + o + lean, 150)], 6)
            m.line([(x + o + 34, 660), (x + o + lean + 34, 150)], 6)
            for i in range(1, 17):
                y = 660 - i * 30
                m.line([(x + o + lean * i / 17, y), (x + o + 34 + lean * i / 17, y)], 4)

    _layer(c, ladder, (20, 13, 12), 1.0)
    papers = Mask(w, FAR_H)
    for _ in range(46):
        x, y, a = rng.uniform(0, w), rng.uniform(90, 620), rng.uniform(0, math.tau)
        ux, uy = math.cos(a) * 8, math.sin(a) * 8
        papers.poly([(x + ux, y + uy), (x - uy * 0.7, y + ux * 0.7), (x - ux, y - uy), (x + uy * 0.7, y - ux * 0.7)])
    c.paint(papers.done(0.9), rgb(214, 190, 148), 0.45)
    _mist(c, 37, (86, 62, 44), 0.55, 400)
    return c.image()


def far_ward():
    """A dark ward behind the glass: curtains, empty beds, one lamp."""
    w = FAR_W
    rng = random.Random(41)
    c = _sky([(0, (4, 12, 14)), (250, (30, 68, 62)), (470, (44, 88, 76)), (719, (8, 22, 22))], 41, (60, 130, 110), 0.7)
    for x in range(64, w, 256):
        m = Mask(w, FAR_H)
        m.rect(x, 96, x + 120, 246, r=6)
        c.paint(m.done(2.0), vgrad(w, FAR_H, [(96, (150, 214, 196)), (246, (84, 150, 136))]), 0.6)
        bars = Mask(w, FAR_H)
        bars.rect(x + 58, 96, x + 63, 246)
        bars.rect(x, 168, x + 120, 173)
        c.paint(bars.done(1.4), rgb(16, 42, 40))
        c.add(wrap_blob(w, FAR_H, x + 60, 190, 170, 150, 1.8), (110, 220, 190), 0.22)
        shaft = Mask(w, FAR_H)
        shaft.poly([(x + 8, 240), (x + 112, 240), (x + 210, 600), (x + 60, 600)])
        c.add(shaft.done(14.0), (110, 220, 190), 0.13)

    def rails(m, o):
        m.rect(o, 286, o + w, 291)

    _layer(c, rails, (14, 38, 36), 1.0)
    for x, wide in ((10, 92), (330, 130), (700, 70), (905, 144), (1280, 108)):
        folds = [rng.uniform(-9, 9) for _ in range(9)]

        def curtain(m, o, x=x, wide=wide, folds=folds):
            pts = [(x + o, 290)]
            pts += [(x + o + wide, 290), (x + o + wide - 8, 470)]
            for i, f in enumerate(folds):
                pts.append((x + o + wide - wide * i / 8, 556 + f))
            m.poly(pts)

        k = _layer(c, curtain, (30, 66, 60), 1.6, 0.93)
        c.paint(k * np.clip(np.sin(np.arange(w) / 6.5)[None, :], 0, 1), rgb(10, 30, 30), 0.6)

    def beds(m, o):
        for x in (130, 470, 775, 1090, 1400):
            m.rect(x + o, 512, x + o + 150, 540, r=8)
            m.rect(x + o - 8, 456, x + o + 4, 580)
            m.rect(x + o + 150, 494, x + o + 160, 580)
            m.rect(x + o + 6, 496, x + o + 52, 514, r=8)
            m.rect(x + o + 20, 540, x + o + 26, 580)
            m.rect(x + o + 124, 540, x + o + 130, 580)
            m.line([(x + o + 180, 578), (x + o + 180, 396)], 3)
            m.line([(x + o + 166, 400), (x + o + 194, 400)], 3)
            m.rect(x + o + 172, 402, x + o + 188, 432, r=5)

    k = _layer(c, beds, (8, 24, 26), 0.9)
    lit(c, k, (110, 220, 190), 0, 3, 0.5)
    m = Mask(w, FAR_H)
    m.line([(560, -10), (560, 120), (620, 170)], 9)
    m.ellipse(586, 158, 690, 196)
    c.paint(m.done(1.0), rgb(12, 34, 34))
    _lamp(c, 638, 192, (190, 255, 232), 130, 0.45, 7)
    c.paint(blob(w, FAR_H, 638, 192, 46, 9, 0.6), rgb(226, 255, 244), 0.8)
    _mist(c, 47, (60, 130, 112), 0.5, 440)
    return c.image()


def far_warehouse():
    """Racks of crates in rust-coloured gloom."""
    w = FAR_W
    rng = random.Random(51)
    c = _sky([(0, (10, 7, 9)), (250, (58, 36, 28)), (480, (46, 29, 26)), (719, (11, 8, 10))], 51, (130, 76, 40), 0.7)
    for depth, (frame, load, blur, step) in enumerate((((42, 29, 27), (76, 48, 34), 2.8, 256),
                                                       ((23, 16, 18), (52, 33, 27), 1.3, 512))):
        crates, barrels = [], []
        width = 190 if depth == 0 else 250
        for x in range(depth * 170, w, step):
            for floor in (250, 404, 560):
                cx = x + 8
                while cx < x + width - 30:
                    if rng.random() < 0.34:
                        bw = rng.randint(30, 40)
                        barrels.append((cx, floor, bw, rng.randint(50, 66)))
                    else:
                        bw = rng.randint(40, 84)
                        crates.append((cx, floor, bw, rng.randint(36, 92)))
                    cx += bw + rng.randint(4, 30)

        def cargo(m, o, crates=crates, barrels=barrels):
            for cx, floor, bw, bh in crates:
                m.rect(cx + o, floor - bh, cx + o + bw, floor)
            for cx, floor, bw, bh in barrels:
                m.rect(cx + o, floor - bh, cx + o + bw, floor, r=9)

        k = _layer(c, cargo, load, blur)
        lit(c, k, (210, 130, 80), 2, 2, 0.35)

        def braces(m, o, crates=crates, barrels=barrels):
            for cx, floor, bw, bh in crates:
                m.line([(cx + o + 4, floor - bh + 4), (cx + o + bw - 4, floor - 4)], 3)
                m.line([(cx + o + bw - 4, floor - bh + 4), (cx + o + 4, floor - 4)], 3)
            for cx, floor, bw, bh in barrels:
                for f in (0.28, 0.72):
                    m.rect(cx + o, floor - bh * f - 2, cx + o + bw, floor - bh * f + 2)

        _layer(c, braces, frame, blur, 0.7)

        def racks(m, o, step=step, width=width, depth=depth):
            for x in range(depth * 170, w, step):
                m.rect(x + o - 8, 60, x + o + 2, FAR_H)
                m.rect(x + o + width, 60, x + o + width + 10, FAR_H)
                for floor in (250, 404, 560):
                    m.rect(x + o - 8, floor, x + o + width + 10, floor + 12)

        _layer(c, racks, frame, blur)
    for x, y in ((150, 130), (720, 112), (1260, 140)):
        m = Mask(w, FAR_H)
        m.line([(x, -10), (x, y - 14)], 3)
        m.poly([(x - 20, y), (x - 8, y - 18), (x + 8, y - 18), (x + 20, y)])
        c.paint(m.done(0.9), rgb(14, 10, 12))
        _lamp(c, x, y + 5, (255, 158, 80), 170, 0.55, 7)

    def chains(m, o):
        for x, length in ((420, 250), (452, 190), (980, 300), (1420, 220)):
            for y in range(0, length, 15):
                m.ellipse(x + o - 4, y, x + o + 4, y + 18)
                m.ellipse(x + o - 1.5, y + 4, x + o + 1.5, y + 14, 0)
            m.line([(x + o, length), (x + o, length + 20), (x + o + 14, length + 30), (x + o + 18, length + 16)], 5)

    _layer(c, chains, (15, 11, 13), 0.8)
    _mist(c, 57, (96, 60, 44), 0.55, 420)
    return c.image()


def far_turbines():
    """The generator hall: great drums, red warning lamps, heat from below."""
    w = FAR_W
    c = _sky([(0, (8, 7, 13)), (260, (40, 28, 38)), (460, (78, 42, 30)), (719, (20, 11, 12))], 61, (130, 60, 36), 0.8)

    def ducts(m, o):
        for y, t in ((86, 30), (132, 12)):
            m.rect(o, y, o + w, y + t)
        for x in (190, 570, 950, 1330):
            m.rect(x + o, 0, x + o + 46, 340)
            m.rect(x + o - 6, 150, x + o + 52, 166)

    _layer(c, ducts, (32, 22, 30), 2.6)
    for index, cx in enumerate((384, 1152)):
        r = 172 - index * 16
        cy = 392 + index * 10
        c.add(wrap_blob(w, FAR_H, cx, cy + 90, r * 2.0, r * 1.3, 1.7), (255, 120, 50), 0.34)
        body = Mask(w, FAR_H)
        body.circle(cx, cy, r)
        body.rect(cx - r * 0.86, cy + r * 0.5, cx + r * 0.86, FAR_H)
        k = body.done(1.0)
        c.paint(k, vgrad(w, FAR_H, [(cy - r, (64, 46, 52)), (cy, (38, 27, 34)), (FAR_H - 1, (20, 12, 16))]))
        lit(c, k, (255, 140, 80), 0, -6, 0.6)
        lit(c, k, (160, 140, 190), 5, 4, 0.4)
        rings = Mask(w, FAR_H)
        for rr, t in ((r * 0.8, 7), (r * 0.5, 5)):
            rings.circle(cx, cy, rr)
            rings.circle(cx, cy, rr - t, 0)
        for i in range(12):
            a = i / 12 * math.tau
            rings.circle(cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9, 6)
            rings.line([(cx, cy), (cx + math.cos(a) * r * 0.48, cy + math.sin(a) * r * 0.48)], 7)
        rings.circle(cx, cy, r * 0.17)
        k = rings.done(0.9)
        c.paint(k, rgb(17, 11, 17))
        lit(c, k, (230, 130, 80), 0, -3, 0.55)
        c.add(blob(w, FAR_H, cx, cy, r * 0.13, r * 0.13, 1.0), (255, 180, 90), 0.8)

    def walk(m, o):
        m.rect(o, 476, o + w, 488)
        m.rect(o, 430, o + w, 436)
        for x in range(6, w, 48):
            m.rect(x + o, 430, x + o + 5, 480)

    k = _layer(c, walk, (16, 10, 14), 0.9)
    lit(c, k, (255, 130, 70), 0, -2, 0.45)
    for x, y in ((90, 210), (768, 180), (768, 240), (1480, 300)):
        _lamp(c, x, y, (255, 64, 48), 84, 0.7, 6)
    steam = np.clip((noise(w, FAR_H, 90, 63) - 0.55) * 2.6, 0, 1)
    steam *= blob(w, FAR_H, 768, 520, 300, 260, 1.0) + blob(w, FAR_H, 60, 560, 260, 220, 1.0)
    c.paint(np.clip(steam, 0, 1), rgb(186, 130, 116), 0.42)
    _mist(c, 67, (130, 70, 48), 0.45, 480, 180.0)
    return c.image()


def _rock(m, o, x, y, rx, ry, rng_values):
    pts = [(x + o + math.cos(i / len(rng_values) * math.tau) * rx * v,
            y + math.sin(i / len(rng_values) * math.tau) * ry * v) for i, v in enumerate(rng_values)]
    m.poly(pts)


def _cave_walls(c, seed, colour, blur, ceiling, floor, count, rim):
    rng = random.Random(seed)
    rocks = []
    for i in range(count):
        x = i * FAR_W / count + rng.uniform(-40, 40)
        rocks.append((x, rng.uniform(-40, ceiling), rng.uniform(70, 150), rng.uniform(50, 120),
                      [rng.uniform(0.7, 1.15) for _ in range(9)]))
        rocks.append((x + rng.uniform(-60, 60), rng.uniform(floor, FAR_H + 40), rng.uniform(80, 170),
                      rng.uniform(50, 120), [rng.uniform(0.7, 1.15) for _ in range(9)]))
    spikes = [(rng.uniform(0, FAR_W), rng.uniform(16, 42), rng.uniform(50, ceiling + 130)) for _ in range(count * 2)]

    def draw(m, o):
        for x, y, rx, ry, v in rocks:
            _rock(m, o, x, y, rx, ry, v)
        for x, wide, long in spikes:
            m.poly([(x + o - wide / 2, -10), (x + o + wide / 2, -10), (x + o + wide * 0.08, long)])

    k = _layer(c, draw, colour, blur)
    lit(c, k, rim, 0, -4, 0.4)
    return k


def far_cave():
    """Natural rock behind the broken brickwork, with the first crystals."""
    w = FAR_W
    rng = random.Random(71)
    c = _sky([(0, (5, 8, 14)), (300, (28, 46, 62)), (500, (24, 36, 50)), (719, (6, 9, 14))], 71, (44, 90, 108), 0.8)
    _cave_walls(c, 72, (20, 30, 44), 3.0, 190, 500, 12, (70, 140, 160))
    for x, y in ((180, 470), (700, 430), (1100, 500), (1420, 440)):
        c.add(wrap_blob(w, FAR_H, x, y, 150, 140, 1.8), (90, 200, 235), 0.32)
    _crystals_far(c, 73, 6, 548, 130, (60, 110, 160), (186, 236, 255), 1.6, 40, ground=(14, 24, 38))
    _cave_walls(c, 74, (10, 15, 24), 1.4, 110, 600, 9, (80, 150, 170))

    def roots(m, o):
        r = random.Random(75)
        for _ in range(16):
            x = r.uniform(0, w)
            pts = [(x, -10)]
            y = 0.0
            for _ in range(r.randint(5, 11)):
                y += r.uniform(14, 34)
                x += r.uniform(-18, 18)
                pts.append((x, y))
            m.line([(px + o, py) for px, py in pts], r.uniform(2, 6))

    _layer(c, roots, (13, 14, 20), 0.9)
    water = Mask(w, FAR_H)
    for _ in range(90):
        x, y = rng.uniform(0, w), rng.uniform(590, 700)
        water.rect(x, y, x + rng.uniform(20, 110), y + 2)
    c.add(water.done(1.2), (90, 190, 220), 0.3)
    _mist(c, 77, (60, 110, 130), 0.55, 400)
    return c.image()


def far_violet():
    """What is under the restricted wing: the lattice, seen through slits."""
    w = FAR_W
    c = _sky([(0, (10, 5, 20)), (300, (62, 36, 98)), (500, (86, 40, 92)), (719, (16, 7, 24))], 81, (130, 70, 200), 0.8)
    for x in (260, 760, 1260):
        c.add(wrap_blob(w, FAR_H, x, 330, 260, 300, 1.6), (170, 120, 255), 0.36)
    _crystals_far(c, 82, 9, 520, 280, (52, 32, 92), (180, 140, 255), 3.0, 50)
    _crystals_far(c, 83, 5, 120, 190, (44, 26, 76), (180, 140, 255), 2.4, 50, True)
    _crystals_far(c, 84, 6, 620, 330, (30, 17, 56), (214, 190, 255), 1.2, 44)

    def walk(m, o):
        m.rect(o, 420, o + w, 428)
        for x in range(0, w, 96):
            m.rect(x + o, 386, x + o + 5, 424)
        m.rect(o, 386, o + w, 390)

    _layer(c, walk, (18, 8, 30), 1.0)
    for x in (90, 1010):
        _lamp(c, x, 250, (255, 60, 80), 160, 0.5, 6)
    _mist(c, 87, (120, 70, 160), 0.5, 380)
    motes = Mask(w, FAR_H)
    rng = random.Random(88)
    for _ in range(130):
        motes.circle(rng.uniform(0, w), rng.uniform(60, 660), rng.uniform(0.8, 2.6))
    c.add(motes.done(0.8), (220, 200, 255), 0.8)
    return c.image()


def _heart(c, cx, cy, size):
    """The great cluster the facility was built around."""
    w = FAR_W
    c.add(wrap_blob(w, FAR_H, cx, cy, size * 2.3, size * 1.8, 1.7), (90, 160, 255), 0.55)
    body, facet = Mask(w, FAR_H), Mask(w, FAR_H)
    rng = random.Random(int(cx) + size)
    for i in range(17):
        a = math.tau * i / 17 + rng.uniform(-0.12, 0.12)
        long = size * rng.uniform(0.66, 1.18) * (1.0 if math.sin(a) < 0.3 else 0.72)
        thick = size * rng.uniform(0.16, 0.26)
        ux, uy = math.cos(a), math.sin(a)
        tip = (cx + ux * long, cy + uy * long)
        left = (cx - uy * thick / 2 + ux * long * 0.55, cy + ux * thick / 2 + uy * long * 0.55)
        right = (cx + uy * thick / 2 + ux * long * 0.55, cy - ux * thick / 2 + uy * long * 0.55)
        body.poly([(cx, cy), left, tip, right])
        facet.poly([(cx, cy), tip, right])
    k, f = body.done(0.9), facet.done(0.9)
    c.paint(k, vgrad(w, FAR_H, [(cy - size, (196, 236, 255)), (cy, (138, 150, 240)), (cy + size, (60, 46, 130))]), 0.9)
    c.paint(f * k, rgb(70, 58, 158), 0.55)
    lit(c, k, (226, 246, 255), 3, 2, 0.6)
    c.add(blob(w, FAR_H, cx, cy, size * 0.62, size * 0.62, 1.4), (200, 244, 255), 0.9)


def far_cavern():
    """The view from the observation deck."""
    w = FAR_W
    c = _sky([(0, (4, 8, 22)), (300, (26, 56, 100)), (520, (30, 74, 116)), (719, (6, 14, 32))], 91, (60, 120, 210), 0.8)
    _crystals_far(c, 92, 11, 500, 200, (28, 52, 102), (130, 200, 255), 3.4, 60)
    _crystals_far(c, 93, 6, 100, 170, (22, 40, 82), (130, 200, 255), 3.0, 50, True)
    _heart(c, 320, 330, 150)
    _heart(c, 1088, 350, 118)
    _crystals_far(c, 94, 7, 640, 250, (13, 24, 56), (160, 225, 255), 1.3, 50)
    _mist(c, 97, (70, 140, 200), 0.55, 390)
    motes = Mask(w, FAR_H)
    rng = random.Random(98)
    for _ in range(170):
        motes.circle(rng.uniform(0, w), rng.uniform(60, 660), rng.uniform(0.7, 2.4))
    c.add(motes.done(0.8), (200, 236, 255), 0.85)
    return c.image()


def far_heart():
    """Deep containment: the whole background of the last room."""
    w = FAR_W
    c = _sky([(0, (6, 4, 18)), (250, (34, 26, 74)), (460, (48, 40, 104)), (719, (12, 8, 30))], 101, (90, 80, 200), 0.9)
    _cave_walls(c, 102, (30, 22, 64), 3.6, 170, 520, 10, (130, 120, 230))
    _crystals_far(c, 103, 10, 520, 210, (50, 40, 106), (160, 180, 255), 3.0, 60)
    for x in (400, 1180):
        c.add(wrap_blob(w, FAR_H, x, 300, 300, 260, 1.7), (110, 130, 255), 0.3)
    _heart(c, 768, 318, 128)
    _crystals_far(c, 104, 6, 640, 240, (26, 18, 62), (196, 214, 255), 1.4, 50)
    _cave_walls(c, 105, (11, 8, 28), 1.6, 70, 660, 8, (130, 140, 230))
    _crystals_far(c, 106, 7, 30, 180, (20, 14, 50), (180, 200, 255), 1.2, 40, True)
    _mist(c, 107, (96, 88, 190), 0.5, 410)
    motes = Mask(w, FAR_H)
    rng = random.Random(108)
    for _ in range(220):
        motes.circle(rng.uniform(0, w), rng.uniform(40, 680), rng.uniform(0.7, 2.4))
    c.add(motes.done(0.8), (212, 214, 255), 0.85)
    return c.image()


def far_vault():
    """A shaft with catwalks and the round door nobody opened."""
    w = FAR_W
    c = _sky([(0, (7, 9, 17)), (280, (38, 52, 72)), (460, (46, 62, 82)), (719, (10, 13, 22))], 111, (80, 120, 160), 0.7)

    def beams(m, o):
        for x in range(0, w, 256):
            m.rect(x + o, 0, x + o + 22, FAR_H)
            m.line([(x + o + 22, 60), (x + o + 256, 220)], 9)
            m.line([(x + o + 256, 60), (x + o + 22, 220)], 9)
        for y in (60, 220):
            m.rect(o, y, o + w, y + 14)

    _layer(c, beams, (24, 33, 49), 3.0)
    for cx, r in ((512, 170), (1290, 118)):
        m = Mask(w, FAR_H)
        m.circle(cx, 370, r + 30)
        k = m.done(1.0)
        c.paint(k, rgb(30, 42, 60))
        lit(c, k, (150, 200, 240), 4, 5, 0.5)
        m = Mask(w, FAR_H)
        m.circle(cx, 370, r)
        k = m.done(1.0)
        c.paint(k, vgrad(w, FAR_H, [(370 - r, (66, 84, 108)), (370 + r, (28, 38, 56))]))
        m = Mask(w, FAR_H)
        for rr in (r * 0.82, r * 0.46):
            m.circle(cx, 370, rr)
            m.circle(cx, 370, rr - 6, 0)
        for i in range(8):
            a = i / 8 * math.tau + 0.2
            m.line([(cx, 370), (cx + math.cos(a) * r * 0.62, 370 + math.sin(a) * r * 0.62)], 10)
            m.circle(cx + math.cos(a) * r * 0.66, 370 + math.sin(a) * r * 0.66, 10)
        for i in range(20):
            a = i / 20 * math.tau
            m.circle(cx + math.cos(a) * (r + 15), 370 + math.sin(a) * (r + 15), 5)
        m.circle(cx, 370, r * 0.14)
        k = m.done(0.8)
        c.paint(k, rgb(15, 22, 36))
        lit(c, k, (160, 205, 240), 2, 3, 0.5)

    def walk(m, o):
        for y in (318, 532):
            m.rect(o, y, o + w, y + 10)
            m.rect(o, y - 40, o + w, y - 36)
            for x in range(14, w, 52):
                m.rect(x + o, y - 40, x + o + 4, y)

    k = _layer(c, walk, (9, 13, 24), 0.9)
    lit(c, k, (130, 180, 220), 0, 2, 0.4)
    for x in (130, 900, 1500):
        cone = Mask(w, FAR_H)
        cone.poly([(x - 8, 82), (x + 8, 82), (x + 130, 520), (x - 130, 520)])
        c.add(cone.done(14.0), (170, 215, 255), 0.17)
        _lamp(c, x, 82, (214, 236, 255), 80, 0.7, 6)
    _mist(c, 117, (70, 100, 130), 0.5, 420)
    return c.image()


FARS = {
    "tanks": far_tanks, "atrium": far_atrium, "stacks": far_stacks, "ward": far_ward,
    "warehouse": far_warehouse, "turbines": far_turbines, "cave": far_cave, "violet": far_violet,
    "cavern": far_cavern, "vault": far_vault,
}


# =============================================================== foreground
def _silhouette(shape, edge_colour, w, h, blur=1.7, strength=0.55):
    c = Canvas(w, h)
    c.paint(shape, rgb(2, 5, 10))
    c.add(np.clip(shape - rolled(shape, 3, 2), 0, 1), edge_colour, strength)
    return c.image().filter(ImageFilter.GaussianBlur(blur))


def _wrapped_mask(w, h, draw):
    m = Mask(w, h)
    for o in (-w, 0, w):
        draw(m, o)
    return m.done()


def fg_top(kind):
    """Things hanging in front. The picture's top edge is at world y = -240."""
    w, h = 1536, TOP_H
    rng = random.Random(len(kind) * 31 + ord(kind[0]))
    base = 240   # world y = 0
    tint = {"tech": (40, 108, 116), "hall": (130, 96, 76), "dusty": (130, 90, 52), "clinic": (60, 140, 120),
            "heavy": (140, 82, 50), "cave": (84, 96, 176), "snow": (90, 120, 170)}[kind]
    swags, drops = [], []
    spikes = [(rng.uniform(-20, 20), rng.uniform(20, 150), rng.uniform(12, 34)) for _ in range(26)]
    if kind in ("tech", "heavy", "hall", "dusty", "clinic"):
        for x0, span, sag, thick in ((40, 330, 130, 8), (300, 210, 74, 4), (760, 380, 116, 9), (1190, 240, 150, 5)):
            swags.append((x0, span, sag * (0.7 if kind == "hall" else 1.0), thick))
    for _ in range(5 if kind != "snow" else 0):
        drops.append((rng.uniform(0, w), rng.uniform(30, 130), rng.random()))

    def draw(m, o):
        for x0, span, sag, thick in swags:
            m.line(cable(x0 + o, base - 34, x0 + o + span, base - 26, sag), thick)
        if kind == "tech":
            for x, length, pick in drops[:3]:
                y = base + length * 0.8
                m.line([(x + o, base - 60), (x + o + 2, y)], 3.4)
                m.rect(x + o - 8, y, x + o + 9, y + 17, r=3)
            m.poly([(o + 1180, 0), (o + 1420, 0), (o + 1394, base - 8), (o + 1310, base + 22), (o + 1286, base + 2)])
            m.line([(o + 1200, base - 40), (o + 1250, base + 70), (o + 1240, base + 96)], 7)
        if kind == "dusty":
            for x, length, pick in drops[:3]:
                y = base + length * 0.8
                m.line([(x + o, base - 60), (x + o + 2, y)], 3.4)
                m.poly([(x + o - 19, y + 16), (x + o - 8, y), (x + o + 10, y), (x + o + 21, y + 16)])
                m.circle(x + o + 1, y + 20, 7)
        if kind == "hall":
            for x, length, pick in drops[:2]:                             # old chandeliers
                y = base + length * 0.55
                m.line([(x + o, base - 60), (x + o, y)], 3.2)
                m.circle(x + o, y + 4, 7)
                for side in (-1, 1):
                    m.line(cable(x + o, y + 6, x + o + side * 52, y + 24, 16), 3.6)
                    m.line([(x + o + side * 52, y + 24), (x + o + side * 52, y + 12)], 5)
                    for k in (14, 34, 52):
                        dy = 30 + (52 - k) * 0.12 + (k % 3) * 3
                        m.line([(x + o + side * k, y + 20), (x + o + side * k, y + dy)], 1.4)
                        m.poly([(x + o + side * k - 3, y + dy + 6), (x + o + side * k, y + dy - 2),
                                (x + o + side * k + 3, y + dy + 6), (x + o + side * k, y + dy + 11)])
        if kind == "heavy":
            m.rect(o, base - 12, o + w, base + 16)
            for x in range(40, w, 256):
                m.rect(x + o, base - 19, x + o + 20, base + 23, r=3)
            wheel_x, wheel_y = 640 + o, base + 52
            m.line([(wheel_x, base + 8), (wheel_x, wheel_y)], 9)
            m.circle(wheel_x, wheel_y, 30)
            m.circle(wheel_x, wheel_y, 21, 0)
            for a in range(0, 360, 60):
                m.line([(wheel_x, wheel_y), (wheel_x + 24 * math.cos(math.radians(a)),
                                             wheel_y + 24 * math.sin(math.radians(a)))], 5)
            for x, length, pick in drops[:4]:
                y = base
                while y < base + length + 30:
                    m.ellipse(x + o - 6, y, x + o + 6, y + 22)
                    m.ellipse(x + o - 2, y + 5, x + o + 2, y + 17, 0)
                    y += 17
                if pick > 0.4:
                    m.line([(x + o, y), (x + o, y + 12), (x + o + 14, y + 26), (x + o + 20, y + 8)], 6)
        if kind == "clinic":
            for x, wide, deep in ((150, 70, 92), (1020, 46, 60)):          # torn curtains
                r = random.Random(x)
                pts = [(x + o, 0), (x + o + wide, 0), (x + o + wide * 0.92, base - 10)]
                for i in range(1, 9):
                    px = x + o + wide * (0.95 - 0.9 * i / 8)
                    pts.append((px + r.uniform(-5, 5), base + r.uniform(0.25, 1.0) * deep * (1.0 if i % 2 else 0.45)))
                pts.append((x + o + wide * 0.02, base - 20))
                m.poly(pts)
                for i in range(3):
                    cx, cy = x + o + r.uniform(0.2, 0.8) * wide, base + r.uniform(-12, 24)
                    m.ellipse(cx - 3, cy - 7, cx + 3, cy + 7, 0)
                for k in range(0, wide, 16):
                    m.circle(x + o + k + 6, base - 24, 5)
            m.line(cable(610 + o, base - 20, 700 + o, base + 110, 60), 4)
            m.rect(o + 692, base + 104, o + 712, base + 134, r=5)
        if kind == "cave":
            top = [(o, 0)]
            for i, (jitter, long, wide) in enumerate(spikes):
                top.append((o + (i + 0.5) * w / len(spikes) + jitter, base - 4 + (long % 29) - 14))
            top += [(o + w, base - 4), (o + w, 0)]
            m.poly(top)
            for i, (jitter, long, wide) in enumerate(spikes):
                if i % 3 == 2:
                    continue
                x = i * w / len(spikes) + jitter * 2.2
                tip = base + long * (0.72 if i % 3 == 0 else 0.34)
                m.poly([(x + o - wide, base - 40), (x + o + wide, base - 40), (x + o + wide * 0.3, tip - 26),
                        (x + o + jitter * 0.15, tip), (x + o - wide * 0.34, tip - 30)])
            for x, length, pick in drops:                                  # roots
                pts = [(x + o, base - 70)]
                for k in range(1, 13):
                    pts.append((x + o + math.sin(k * 0.8 + pick * 6) * k * 1.1, base - 70 + k * (length + 62) / 12))
                m.line(pts, 3.4)
                m.line([pts[7], (pts[7][0] + 14, pts[7][1] + 22), (pts[7][0] + 17, pts[7][1] + 40)], 2.0)
        if kind == "snow":
            for bx, by, direction, size in ((-10, base + 26, 1, 1.0), (30, base - 70, 1, 0.8),
                                            (1546, base + 14, -1, 1.1), (1500, base - 90, -1, 0.7),
                                            (770, base - 60, 1, 0.55)):
                r = random.Random(int(bx + by))
                # a bough from the top edge, so that tall screens never show a branch hanging in the open sky
                bough = [(bx + o - 70 * size * direction * (1 - t) ** 2, (by - 30) * t)
                         for t in (i / 12 for i in range(13))]
                m.line(bough, 7 * size)
                for i in range(2, 24):
                    px, py = bough[i // 2]
                    nx, ny = bough[i // 2 + 1] if i // 2 < 12 else bough[i // 2]
                    px, py = px + (nx - px) * (i % 2) / 2, py + (ny - py) * (i % 2) / 2
                    needle = (18 + 22 * i / 24) * size * r.uniform(0.7, 1.2)
                    side = direction if i % 3 else -direction
                    turn = r.uniform(0.75, 1.25)
                    m.line([(px, py), (px + math.cos(turn) * needle * side, py + math.sin(turn) * needle * 0.8)],
                           3.0 * size, 255, False)
                stem = [(bx + o + 230 * size * direction * t, by - 30 + 70 * size * t + 24 * size * t * t)
                        for t in (i / 10 for i in range(11))]
                m.line(stem, 8 * size)
                for i in range(46):
                    t = i / 46
                    j = min(9, int(t * 10))
                    f = t * 10 - j
                    px = stem[j][0] + (stem[j + 1][0] - stem[j][0]) * f
                    py = stem[j][1] + (stem[j + 1][1] - stem[j][1]) * f
                    needle = (56 - 36 * t) * size * r.uniform(0.7, 1.15)
                    for turn in (r.uniform(0.7, 1.15), r.uniform(1.6, 2.1)):
                        m.line([(px, py), (px + math.cos(turn) * needle * direction,
                                           py + math.sin(turn) * needle * 0.8)], 3.4 * size, 255, False)

    shape = _wrapped_mask(w, h, draw)
    image = _silhouette(shape, tint, w, h)
    if kind == "snow":
        frost = np.clip(shape - rolled(shape, 0, 7), 0, 1) * np.clip(noise(w, h, 18, 5) * 2 - 0.5, 0, 1)
        c = Canvas(w, h)
        c.paint(frost, rgb(196, 214, 244), 0.85)
        image = Image.alpha_composite(image, c.image().filter(ImageFilter.GaussianBlur(1.2)))
    return image


def _spire(m, x, base, tall, wide, lean):
    """A pointed crystal as a plain outline, for silhouettes."""
    m.poly([(x - wide / 2, base), (x - wide / 2 + lean * 0.6, base - tall * 0.74), (x + lean, base - tall),
            (x + wide / 2 + lean * 0.62, base - tall * 0.7), (x + wide / 2, base)])


def fg_bottom(kind):
    """Low rubble and tufts along the bottom edge. Top of picture: world y = 604."""
    w, h = 1536, BOTTOM_H
    rng = random.Random(len(kind) * 57 + ord(kind[-1]))
    floor = h + 4
    heaps = [(rng.uniform(0, w), rng.uniform(40, 130), rng.randint(8, 18), rng.uniform(26, 52))
             for _ in range(5)]
    stones = []
    for x, spread, count, tall in heaps:
        for _ in range(count):
            px = x + rng.uniform(-spread, spread)
            peak = tall * max(0.2, 1 - abs(px - x) / (spread * 1.2))
            r = rng.uniform(10, 34)
            stones.append((px, r, peak * rng.uniform(0.5, 1.0), peak * rng.uniform(0.35, 0.95)))
    spikes = [(rng.uniform(0, w), rng.uniform(18, 46), rng.uniform(-14, 14), rng.uniform(7, 15)) for _ in range(22)]

    def draw(m, o):
        if kind != "snow":
            for px, r, p1, p2 in stones:
                m.poly([(px + o - r, floor), (px + o - r * 0.5, h - p1), (px + o + r * 0.3, h - p2),
                        (px + o + r, floor)])
        if kind == "cave":
            for x, tall, lean, wide in spikes:
                _spire(m, x + o, floor, tall + 24, wide, lean)
        elif kind == "snow":                                              # tufts of dry grass
            for x, tall, lean, wide in spikes[:12]:
                for i in (-1, 0, 1):
                    top = h - 24 - tall * (0.5 if i == 0 else 0.34)
                    m.line([(x + o + i * 4, floor), (x + o + i * 7 + lean * 0.4, (top + h) / 2),
                            (x + o + i * 13 + lean, top)], 2.2)
        elif kind in ("tech", "heavy"):
            for x, tall, lean, wide in spikes[:6]:
                m.line([(x + o, floor), (x + o + lean * 1.2, h - tall), (x + o + lean * 3.0, h - tall - 14)], 4)
            for x, tall, lean, wide in spikes[6:10]:                    # loose cable
                m.line(cable(x + o - 60, floor, x + o + 70, floor - 2, -tall * 1.3), 4.5)
        else:
            for x, tall, lean, wide in spikes[:12]:
                m.poly([(x + o - 22, h - tall * 0.3), (x + o + 8, h - tall * 0.55), (x + o + 20, h - tall * 0.2),
                        (x + o - 8, floor)])

    shape = _wrapped_mask(w, h, draw)
    tint = {"tech": (40, 108, 116), "hall": (130, 96, 76), "dusty": (130, 90, 52), "clinic": (60, 140, 120),
            "heavy": (140, 82, 50), "cave": (84, 96, 176), "snow": (90, 120, 170)}[kind]
    image = _silhouette(shape, tint, w, h, 1.4)
    if kind == "snow":
        # soft drifts: one uneven snow line, brighter along its crest
        xs = np.arange(0, w + 1, 4, dtype=np.float32)
        line = np.full_like(xs, h - 13.0)
        for x, spread, count, tall in heaps:
            away = np.minimum(np.abs(xs - x), w - np.abs(xs - x))
            line = np.minimum(line, h - 13 - tall * 0.72 * np.exp(-(away / (spread * 0.8)) ** 2))
        line += (noise(w, 8, 70, 911, 4)[1][xs.astype(int) % w] - 0.5) * 9
        line[-1] = line[0]
        m = Mask(w, h)
        m.poly([(0, h + 4)] + [(float(x), float(y)) for x, y in zip(xs, line)] + [(w, h + 4)])
        drifts = m.done(0.8)
        c = Canvas(w, h)
        c.paint(drifts, vgrad(w, h, [(h - 52, (74, 98, 148)), (h - 22, (40, 56, 96)), (h - 1, (18, 26, 52))]))
        crest = np.clip(drifts - rolled(drifts, 0, 9), 0, 1)
        c.paint(crest, rgb(150, 176, 222), 0.5)
        image = Image.alpha_composite(image, c.image().filter(ImageFilter.GaussianBlur(1.4)))
    return image


FOREGROUNDS = ("tech", "hall", "dusty", "clinic", "heavy", "cave", "snow")


# ================================================================== effects
def _white(alpha):
    a = (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)
    full = np.full_like(a, 255)
    return Image.fromarray(np.dstack([full, full, full, a]), "RGBA")


def fx_shaft():
    """Light falling from a lamp through dust."""
    w, h = 360, 600
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    down = yy / h
    half = 50 + down * 125
    beam = np.clip(1 - np.abs(xx - w / 2) / half, 0, 1) ** 1.4 * np.clip(1 - down, 0, 1) ** 0.8
    beam *= np.clip(yy / 14.0, 0, 1)
    return _white(beam * (0.65 + noise(w, h, 46, 5, 3) * 0.7))


def fx_beam():
    """The torch beam hanging in the air. Starts at the left, half way down."""
    w, h = 640, 320
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ahead = np.clip(xx / (w - 20.0), 0, 1)
    half = 8 + ahead * 148
    beam = np.clip(1 - np.abs(yy - h / 2) / half, 0, 1) ** 1.3 * np.clip(1 - ahead, 0, 1) ** 1.1
    beam *= 0.6 + noise(w, h, 30, 77, 3) * 0.8
    beam += blob(w, h, 6, h / 2, 26, 20, 1.3)
    return _white(beam)


def fx_glow():
    w = 256
    return _white(blob(w, w, w / 2, w / 2, w / 2, w / 2, 2.0))


def fx_core():
    """The hot middle of a lamp."""
    return _white(blob(176, 72, 88, 36, 86, 34, 1.5))


def fx_glint():
    s = 64
    m = s / 2
    spark = blob(s, s, m, m, 30, 2.6, 1.0) + blob(s, s, m, m, 2.6, 30, 1.0) + blob(s, s, m, m, 9, 9, 1.4)
    return _white(spark + blob(s, s, m, m, 30, 30, 2.4) * 0.35)


def fx_mote():
    s = 24
    return _white(blob(s, s, 12, 12, 3.4, 3.4, 0.7) + blob(s, s, 12, 12, 12, 12, 2.0) * 0.5)


def fx_mist():
    """A low band of haze that drifts along the floor. Seamless sideways."""
    w, h = 1024, 224
    n = np.clip((noise(w, h, 128, 41) - 0.34) * 2.2, 0, 1)
    y = np.arange(h, dtype=np.float32)[:, None]
    band = np.clip(y / 120.0, 0, 1) * np.clip((h - 8 - y) / 70.0, 0, 1)
    return _white(n * band)


def fx_shadow():
    w, h = 256, 40
    a = (blob(w, h, w / 2, h / 2, w / 2, h / 2, 1.2) * 255).astype(np.uint8)
    zero = np.zeros_like(a)
    return Image.fromarray(np.dstack([zero, zero, zero, a]), "RGBA")


def crystals(seed, flip=False):
    """A cluster that has pushed up through the floor."""
    rng = random.Random(seed)
    w, h = 190, 160
    c = Canvas(w, h)
    for x, tall, wide, lean in ((40, 46, 15, -26), (62, 74, 19, -20), (86, 128, 27, -5), (116, 96, 22, 16),
                                (138, 58, 17, 28), (76, 56, 14, -12), (104, 62, 15, 4), (56, 30, 11, -16),
                                (128, 30, 10, 12)):
        lean += rng.uniform(-3, 3)
        tall *= rng.uniform(0.85, 1.12)
        base = h - 8
        tip = (x + lean, base - tall)
        low_l, low_r = (x - wide / 2, base), (x + wide / 2, base)
        high_l = (x - wide / 2 + lean * 0.6, base - tall * 0.74)
        high_r = (x + wide / 2 + lean * 0.62, base - tall * 0.72)
        body, side = Mask(w, h), Mask(w, h)
        body.poly([low_l, high_l, tip, high_r, low_r])
        side.poly([(x + wide * 0.08, base), (x + wide * 0.1 + lean * 0.66, base - tall * 0.78), tip, high_r, low_r])
        b, f = body.done(), side.done()
        c.paint(b, vgrad(w, h, [(0, (205, 242, 255)), (base - tall, (196, 232, 255)),
                                (base - tall * 0.55, (123, 111, 208)), (base, (34, 28, 76)),
                                (h - 1, (34, 28, 76))]))
        c.paint(f * b, rgb(58, 48, 134), 0.55)
        c.add(np.clip(b - rolled(b, 2, 0), 0, 1), (214, 240, 255), 0.6)
        c.add(np.clip(f - rolled(f, 1, 0), 0, 1) * b, (188, 210, 255), 0.45)
    im = c.image()
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


FX = {"shaft": fx_shaft, "beam": fx_beam, "glow": fx_glow, "core": fx_core, "glint": fx_glint,
      "mote": fx_mote, "mist": fx_mist, "shadow": fx_shadow}


# ============================================================ outside, night
def night_sky():
    w, h = 1280, 720
    rng = random.Random(7)
    c = Canvas(w, h)
    c.paint(np.ones((h, w), np.float32), vgrad(w, h, [(0, (5, 8, 24)), (230, (16, 30, 60)), (380, (30, 62, 90)),
                                                      (520, (44, 80, 104)), (719, (30, 46, 72))]))
    for y0, amp, phase, strength, tone in ((150, 46, 0.4, 0.34, (70, 220, 170)), (214, 30, 2.3, 0.22, (90, 160, 230)),
                                           (112, 24, 4.0, 0.16, (150, 120, 230))):
        xs = np.arange(w, dtype=np.float32)
        centre = y0 + amp * np.sin(xs / w * math.tau * 2 + phase) + 14 * np.sin(xs / w * math.tau * 5 + phase * 2)
        yy = np.arange(h, dtype=np.float32)[:, None]
        above = np.clip(1 - (centre[None, :] - yy) / 120.0, 0, 1) * (yy <= centre[None, :])
        below = np.clip(1 - (yy - centre[None, :]) / 24.0, 0, 1) * (yy > centre[None, :])
        rays = 0.55 + 0.9 * noise(w, 8, 14, int(phase * 10) + 3, 3)[2]
        c.add((above ** 2 + below) * rays[None, :], tone, strength)
    stars = Mask(w, h)
    for _ in range(420):
        x, y = rng.uniform(0, w), rng.uniform(0, 430) ** 1.0
        stars.circle(x, y, rng.choice((0.5, 0.6, 0.8, 1.0, 1.4)), rng.randint(90, 255))
    c.add(stars.done(), (226, 236, 255), 0.85)
    mx, my = 990, 132
    c.add(blob(w, h, mx, my, 250, 230, 2.4), (120, 170, 230), 0.5)
    c.add(blob(w, h, mx, my, 76, 76, 1.6), (200, 224, 255), 0.55)
    moon = Mask(w, h)
    moon.circle(mx, my, 36)
    k = moon.done(0.5)
    c.paint(k, vgrad(w, h, [(my - 36, (246, 250, 255)), (my + 36, (196, 212, 236))]))
    craters = Mask(w, h)
    for dx, dy, r in ((-13, -8, 8), (9, 7, 11), (-4, 17, 5), (16, -15, 5), (-21, 9, 4)):
        craters.circle(mx + dx, my + dy, r)
    c.paint(craters.done(2.0) * k, rgb(160, 180, 212), 0.5)
    cloud = np.clip((noise(w, h, 210, 17) - 0.5) * 2.6, 0, 1)
    yy = np.arange(h, dtype=np.float32)[:, None]
    cloud *= np.clip(1 - np.abs(yy - 250) / 190.0, 0, 1)
    c.paint(cloud, rgb(56, 76, 110), 0.5)
    return c.image()


def _ridge(w, seed, base, height, rough):
    n = noise(w, 8, 300, seed, 5)[1]
    fine = noise(w, 8, 40, seed + 1, 3)[1]
    n = (n - n.min()) / max(1e-6, n.max() - n.min())
    return base - n * height - (fine - 0.5) * rough


def night_mountains():
    w, h = 1536, 520
    c = Canvas(w, h)
    yy = np.arange(h, dtype=np.float32)[:, None]
    column = np.arange(w)[None, :]
    for index, (base, height, seed, rock, snow, haze) in enumerate((
            (330, 250, 201, (38, 58, 96), (158, 186, 232), 0.42), (420, 220, 207, (20, 32, 60), (122, 148, 202), 0.2))):
        ridge = _ridge(w, seed, base, height, 30)
        m = Mask(w, h)
        m.poly([(0, h)] + [(x, float(ridge[x])) for x in range(0, w, 3)] + [(w, float(ridge[0])), (w, h)])
        k = m.done(0.6)
        c.paint(k, vgrad(w, h, [(0, rock), (h - 1, tuple(v * 0.7 for v in rock))]))
        depth = yy - ridge[None, :]
        # faces turned to the moon (rising to the right) are lit, the others are in shadow
        wrapped = np.concatenate([ridge[-20:], ridge, ridge[:20]])
        slope = np.gradient(np.convolve(wrapped, np.ones(21) / 21, "same")[20:-20])
        light = np.clip(0.82 - slope * 0.55, 0.56, 1.12)
        # snow and gullies run down the faces at a slant
        slant = ((column + depth * 0.62).astype(int)) % w
        fingers = noise(w, 8, 46, seed + 3, 4)[1][slant]
        gully = noise(w, 8, 22, seed + 6, 3)[1][((column - depth * 0.45).astype(int)) % w]
        high = np.clip((ridge.max() - ridge) / max(1.0, ridge.max() - ridge.min()) * 1.7 - 0.3, 0, 1)
        line = np.clip(fingers * 190 - 34, 6, 120) * high[None, :]
        cap = np.clip((line - depth) / 2.5, 0, 1) * (depth >= -1)
        faces = np.clip((gully - 0.56) * 5, 0, 1) * np.clip(1 - depth / 190.0, 0, 1) * (depth >= 0)
        c.paint(faces * k, rgb(8, 14, 34), 0.3)
        c.paint(cap * k, rgb(*snow)[None, None, :] * light[None, :, None], 0.94)
        c.paint(cap * k * np.clip((gully - 0.6) * 5, 0, 1), rgb(70, 92, 140), 0.45)
        mist = np.clip((yy - (base - 60)) / 150.0, 0, 1) * (0.6 + noise(w, h, 150, seed + 5) * 0.8)
        c.paint(k * np.clip(mist, 0, 1), rgb(58, 92, 126), haze)
    return c.image()


def night_pines():
    w, h = 1536, 420
    c = Canvas(w, h)
    for layer, (count, low, high, tone, snow, base, blur) in enumerate((
            (44, 90, 170, (22, 42, 66), (104, 132, 180), 372, 1.6), (22, 170, 300, (7, 14, 28), (132, 160, 208), 424, 0.7))):
        rng = random.Random(300 + layer)
        trees = [(i * w / count + rng.uniform(-22, 22), rng.uniform(low, high), base + rng.uniform(-8, 12))
                 for i in range(count)]
        body, frost = Mask(w, h), Mask(w, h)
        for x, tall, foot in trees:
            for o in (-w, 0, w):
                body.rect(x + o - 3, foot - 30, x + o + 3, foot + 30)
                tiers = 8
                for i in range(tiers):
                    t = i / tiers
                    y = foot - 14 - tall * t * 0.94
                    half = tall * 0.21 * (1 - t) + 5
                    peak = y - tall * 0.2 * (1 - t * 0.4)
                    body.poly([(x + o - half, y + 6), (x + o - half * 0.45, y - 1), (x + o, peak),
                               (x + o + half * 0.45, y - 1), (x + o + half, y + 6), (x + o, y - 5)])
                    frost.line([(x + o - half * 0.86, y + 3), (x + o - half * 0.3, y - 5), (x + o, peak + 3)],
                               2.6 if layer else 1.6)
                    frost.line([(x + o + half * 0.25, y - 6), (x + o + half * 0.8, y + 2)], 2.0 if layer else 1.2)
        k = body.done(blur)
        c.paint(k, rgb(*tone))
        c.paint(frost.done(blur) * k, rgb(*snow), 0.62 if layer else 0.45)
        if layer == 0:
            yy = np.arange(h, dtype=np.float32)[:, None]
            mist = np.clip((yy - 250) / 110.0, 0, 1) * np.clip((h - yy) / 40.0, 0, 1)
            c.paint(np.clip(mist * (0.4 + noise(w, h, 140, 311) * 1.2), 0, 1), rgb(86, 124, 164), 0.5)
    ground = Mask(w, h)
    ground.rect(0, 404, w, h)
    c.paint(ground.done(3.0), rgb(26, 40, 66))
    return c.image()


# ==================================================================== build
def save(image, rel):
    path = os.path.join(ASSETS, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path, optimize=True)


def build(used_bays=None):
    for theme in WALLS:
        save(wall(theme).image().convert("RGB"), f"environments/deep/wall_{theme}.png")
    for theme, sizes in (used_bays or bays_in_use()).items():
        for size in sizes:
            save(bay(theme, size), f"environments/deep/bay_{theme}_{size}.png")
    for name, paint_far in FARS.items():
        image = paint_far().convert("RGB")
        save(image.resize((FAR_W // 2, FAR_H // 2), Image.LANCZOS), f"environments/deep/far_{name}.png")
    for kind in FOREGROUNDS:
        save(fg_top(kind), f"environments/deep/top_{kind}.png")
        save(fg_bottom(kind), f"environments/deep/bottom_{kind}.png")
    for name, paint_fx in FX.items():
        save(paint_fx(), f"fx/{name}.png")
    for index, (seed, flip) in enumerate(((8, False), (12, True), (21, True)), 1):
        save(crystals(seed, flip), f"environments/deep/crystals_{index}.png")
    save(far_heart().convert("RGB"), "environments/cavern_far.png")
    save(night_sky().convert("RGB"), "environments/sky.png")
    save(night_mountains(), "environments/mountains.png")
    save(night_pines(), "environments/pines.png")
    print("atmosphere done")


def bays_in_use():
    """Which opening sizes each area needs, read from the level layout."""
    sys.path.insert(0, os.path.join(os.path.dirname(ASSETS), "tools"))
    import build_levels
    assert build_levels.BAY_HALF == SIZES and build_levels.BAY_EDGE == EDGE, "opening sizes differ"
    wanted: dict[str, set] = {}
    for theme, openings in build_levels.OPENINGS.values():
        wanted.setdefault(theme, set()).update(size for _, size in openings)
    return {theme: sorted(sizes) for theme, sizes in wanted.items()}


if __name__ == "__main__":
    build()
