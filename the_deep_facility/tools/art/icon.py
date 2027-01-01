"""Launcher and window icons: a man with a torch facing two eyes at the end of the shaft.

Everything is laid out in the units of Android's 432 px adaptive icon, where only the
central 288 are sure to be visible and a circle of radius 132 is never cropped.

    python3 tools/art/icon.py
"""
from __future__ import annotations

import os

from PIL import Image, ImageChops, ImageDraw

from paint import ASSETS, Canvas

KEY = (-0.35, -0.75, 0.55)
VISIBLE = 288.0
MARGIN = (432.0 - VISIBLE) / 2


class Pen:
    """Maps the 432 unit layout onto a canvas of any size."""

    def __init__(self, c, scale, offset):
        self.c = c
        self.k = scale
        self.o = offset

    def p(self, x, y):
        return ((x + self.o) * self.k, (y + self.o) * self.k)

    def pts(self, points):
        return [self.p(*q) for q in points]

    def poly(self, points):
        return self.c.poly(self.pts(points))

    def smooth(self, points):
        return self.c.smooth(self.pts(points))

    def ellipse(self, x, y, rx, ry, angle=0.0):
        return self.c.ellipse(*self.p(x, y), rx * self.k, ry * self.k, angle)

    def rect(self, x, y, w, h, r=0):
        return self.c.rect(*self.p(x, y), w * self.k, h * self.k, r * self.k)

    def glow(self, x, y, radius, color, strength, falloff=1.7):
        self.c.glow(*self.p(x, y), radius * self.k, color, strength, falloff)

    def paint(self, mask, color, bevel=0.0, rim_width=2.0, **kw):
        self.c.paint(mask, color, bevel=bevel * self.k, rim_width=rim_width * self.k, **kw)

    def soft(self, mask, color, blur, **kw):
        self.c.soft(mask, color, blur * self.k, **kw)


def octagon(cx, cy, hw, hh, cut):
    return [(cx - hw + cut, cy - hh), (cx + hw - cut, cy - hh), (cx + hw, cy - hh + cut),
            (cx + hw, cy + hh - cut), (cx + hw - cut, cy + hh), (cx - hw + cut, cy + hh),
            (cx - hw, cy + hh - cut), (cx - hw, cy - hh + cut)]


def shaft(pen):
    """Background layer: blast door frames dropping away into the dark."""
    pen.paint(pen.rect(-8, -8, 448, 448), "#232a3a", gradient="#0b0d15")

    frames = (
        # centre y, half width, half height, corner cut, thickness, steel, gap behind it
        (214, 134, 138, 56, 17, "#66728c", "#1a1f30"),
        (207, 103, 106, 43, 13, "#414a66", "#10121f"),
        (201, 78, 81, 33, 9, "#2b3152", "#030309"),
    )
    for cy, hw, hh, cut, thick, steel, gap in frames:
        pen.paint(pen.poly(octagon(216, cy, hw, hh, cut)), steel, bevel=7, light=KEY, noise=0.08, seed=hw)
        pen.paint(pen.poly(octagon(216, cy, hw - thick, hh - thick, cut - thick * 0.45)), gap)
    pen.glow(216, 196, 80, "#4a37b0", 0.42, 1.5)
    pen.glow(216, 184, 50, "#010103", 0.95, 1.1)

    # Bolts on the outer door and the alarm lamp above it.
    for x, y in ((104, 140), (328, 140), (93, 214), (339, 214), (104, 288), (328, 288)):
        pen.paint(pen.ellipse(x, y, 4.2, 4.2), "#aab4cc", bevel=3, light=KEY)
    for side in (-1, 1):
        def at(dx, y, side=side):
            return (216 + side * dx, y)

        pen.glow(*at(104, 292), 40, "#7a5cf0", 0.55)
        for foot, tip, half in (((116, 312), (90, 256), 10), ((104, 318), (72, 288), 8), ((106, 314), (100, 276), 7)):
            dx, dy = tip[0] - foot[0], tip[1] - foot[1]
            length = (dx * dx + dy * dy) ** 0.5
            nx, ny = -dy / length * half, dx / length * half
            left = (foot[0] + nx + dx * 0.25, foot[1] + ny + dy * 0.25)
            right = (foot[0] - nx + dx * 0.25, foot[1] - ny + dy * 0.25)
            for edge, tone in ((left, "#b9aeff"), (right, "#5b4ab8")):
                pen.paint(pen.poly([at(*foot), at(*edge), at(*tip)]), tone, bevel=2.5, light=KEY)

    pen.glow(216, 86, 46, "#ff2a1f", 0.75)
    pen.paint(pen.rect(197, 80, 38, 11, 5), "#ff4a3a", bevel=4, light=KEY)
    pen.paint(pen.rect(203, 82.5, 26, 3, 1.5), "#ffc2b6")


def watcher(pen):
    """The thing at the far end: only its eyes and the ghost of its crystals."""
    for base_x, tip_x, tip_y, half in ((203, 188, 130, 6), (216, 216, 120, 7), (229, 245, 131, 6)):
        pen.paint(pen.poly([(base_x - half, 166), (tip_x, tip_y), (base_x + half, 166)]), "#8f7dff",
                  alpha=0.42, gradient="#160f40")
    for side in (-1, 1):
        def at(dx, dy, side=side):
            return (216 + side * dx, 180 + dy)

        pen.glow(*at(23, 0), 36, "#54d6ff", 0.85, 1.6)
        # Heavy slanted lid on top, round below.
        pen.paint(pen.poly([at(41, -10), at(28, -6), at(17, 0), at(8, 6), at(14, 9), at(23, 10), at(32, 6),
                            at(38, -1)]), "#d9f8ff")
        pen.paint(pen.ellipse(*at(22, 3), 7.5, 4.4, side * -0.35), "#ffffff")


def explorer(pen):
    """Elias from behind, lit by the torch he holds in front of him."""
    pen.glow(216, 286, 108, "#ff9a33", 0.82, 1.45)
    pen.soft(pen.poly([(190, 300), (242, 300), (268, 222), (164, 222)]), "#ffd68a", 9, alpha=0.20)

    jacket = [(128, 446), (138, 368), (153, 328), (186, 307), (216, 314), (246, 307),
              (279, 328), (294, 368), (304, 446)]
    pen.paint(pen.smooth(jacket), "#24466a", bevel=20, light=KEY, gradient="#0c1524",
              rim="#ffc06a", rim_dir=(0.0, -1.0), rim_width=3.6, noise=0.06, seed=3)
    pen.soft(pen.poly([(214, 330), (218, 330), (219, 440), (213, 440)]), "#070c16", 1.2, alpha=0.7)

    # Neck, ears and hair.
    pen.paint(pen.rect(202, 272, 28, 28, 8), "#8a5a3e", bevel=8, light=KEY)
    for x in (188, 244):
        pen.paint(pen.ellipse(x, 266, 6, 9), "#c98a62", bevel=5, light=KEY)
    hair = [(200, 232), (209, 230), (214, 225), (221, 230), (232, 231), (243, 242), (247, 256), (244, 271),
            (237, 282), (228, 284), (222, 290), (216, 285), (209, 289), (204, 284), (195, 282), (188, 271),
            (185, 256), (189, 242)]
    pen.paint(pen.smooth(hair), "#35221a", bevel=17, light=KEY, noise=0.14, noise_scale=2.5, seed=7,
              rim="#ffcf85", rim_dir=(0.0, -1.0), rim_width=3.0)
    for points in (((212, 240), (199, 251), (195, 268)), ((218, 242), (212, 260), (213, 280)),
                   ((224, 241), (236, 253), (236, 270)), ((209, 246), (204, 262), (205, 277)),
                   ((222, 250), (226, 266), (224, 278))):
        pen.paint(pen.c.stroke(pen.pts(points), 1.8 * pen.k), "#6a4530", alpha=0.6)

    # Pack straps over the shoulders.
    for x0, x1, x2 in ((174, 166, 171), (258, 266, 261)):
        pen.paint(pen.poly([(x0 - 7, 312), (x0 + 8, 310), (x2 + 9, 446), (x2 - 8, 446), (x1 - 9, 346)]), "#141a26",
                  bevel=5, light=KEY)
        pen.paint(pen.rect(x1 - 7, 342, 14, 10, 3), "#8b96ad", bevel=3, light=KEY)

    # The yellow scarf, with one end hanging down his back.
    tail = [(190, 308), (212, 313), (207, 344), (203, 374), (196, 369), (190, 376), (185, 366), (179, 368),
            (184, 338)]
    pen.paint(pen.poly(tail), "#e8a521", bevel=7, light=KEY, gradient="#96600f")
    scarf = [(185, 284), (199, 291), (216, 294), (233, 291), (247, 284), (254, 296), (250, 309),
             (235, 317), (216, 321), (197, 318), (182, 310), (178, 296)]
    pen.paint(pen.smooth(scarf), "#fdbf30", bevel=10, light=KEY, noise=0.07, noise_scale=1.5, seed=11)
    for points in (((183, 298), (199, 306), (219, 307), (240, 301), (250, 293)),
                   ((191, 312), (207, 314), (226, 311), (243, 304))):
        pen.paint(pen.c.stroke(pen.pts(points), 2.6 * pen.k), "#a96c0e", alpha=0.75)


def themed_layer():
    """White silhouette for Android 13+ themed icons; the launcher only reads alpha."""
    ss = 4
    mask = Image.new("L", (432 * ss, 432 * ss), 0)
    d = ImageDraw.Draw(mask)

    def poly(points, fill=255):
        d.polygon([(x * ss, y * ss) for x, y in points], fill=fill)

    def oval(x, y, rx, ry, fill=255):
        d.ellipse([(x - rx) * ss, (y - ry) * ss, (x + rx) * ss, (y + ry) * ss], fill=fill)

    poly(octagon(216, 216, 126, 130, 52))
    poly(octagon(216, 216, 111, 115, 45), 0)
    for side in (-1, 1):
        poly([(216 + side * dx, 180 + dy) for dx, dy in
              ((42, -11), (28, -7), (16, 0), (8, 7), (15, 11), (24, 12), (33, 7), (39, -1))])
    oval(216, 252, 29, 30)
    poly([(150, 335), (164, 308), (190, 291), (216, 298), (242, 291), (268, 308), (282, 335)])
    # A gap where the scarf would be keeps head and shoulders apart.
    d.line([(180 * ss, 279 * ss), (216 * ss, 291 * ss), (252 * ss, 279 * ss)], fill=0, width=9 * ss, joint="curve")

    alpha = mask.resize((432, 432), Image.LANCZOS)
    out = Image.new("RGBA", (432, 432), (255, 255, 255, 0))
    out.putalpha(alpha)
    return out


def full_icon(size=512):
    """The square icon: the visible part of the adaptive layers, with rounded corners."""
    c = Canvas(size, size, ss=3)
    pen = Pen(c, size / VISIBLE, -MARGIN)
    shaft(pen)
    watcher(pen)
    explorer(pen)
    img = c.image()
    big = size * 4
    corners = Image.new("L", (big, big), 0)
    ImageDraw.Draw(corners).rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 0.19), fill=255)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), corners.resize((size, size), Image.LANCZOS)))
    return img


def build():
    folder = os.path.join(ASSETS, "ui")

    def save(img, name):
        img.save(os.path.join(folder, name), optimize=True)

    icon = full_icon()
    save(icon, "icon.png")
    save(icon.resize((192, 192), Image.LANCZOS), "icon_192.png")

    bg = Canvas(432, 432, ss=3)
    shaft(Pen(bg, 1.0, 0.0))
    save(bg.image(), "icon_adaptive_bg.png")

    fg = Canvas(432, 432, ss=3)
    pen = Pen(fg, 1.0, 0.0)
    watcher(pen)
    explorer(pen)
    save(fg.image(), "icon_adaptive_fg.png")

    save(themed_layer(), "icon_adaptive_mono.png")
    print("icons done")


if __name__ == "__main__":
    build()
