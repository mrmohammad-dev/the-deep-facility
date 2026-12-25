"""Title screen, logo, ending illustrations and application icons.

Run after characters, creature, environment and props:  python3 tools/art/ui_art.py
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import environment as env  # noqa: E402
from paint import ASSETS, Canvas, periodic_noise  # noqa: E402

KEY = (-0.4, -0.75, 0.52)
W, H = 1280, 720


def asset(rel):
    return Image.open(os.path.join(ASSETS, rel)).convert("RGBA")


def sprite(name, anim, frame, flip=False, scale=1.0):
    with open(os.path.join(ASSETS, "characters", "sheets.json"), encoding="utf-8") as f:
        meta = json.load(f)[name]
    fw, fh = meta["frame"]
    row = meta["animations"][anim]["row"]
    img = asset(f"characters/{name}.png").crop((frame * fw, row * fh, (frame + 1) * fw, (row + 1) * fh))
    fx, fy = meta["feet"]
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
        fx = fw - fx
    if scale != 1.0:
        img = img.resize((int(fw * scale), int(fh * scale)), Image.LANCZOS)
        fx, fy = fx * scale, fy * scale
    return img, (int(fx), int(fy))


def place(base, img, x, y, anchor=(0, 0)):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(img, (int(x - anchor[0]), int(y - anchor[1])))
    return Image.alpha_composite(base, layer)


def bottom(base, rel, cx, floor, scale=1.0, flip=False):
    img = asset(rel)
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if scale != 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    return place(base, img, cx - img.width / 2, floor - img.height)


def glow(base, cx, cy, radius, color, strength):
    """Additive-looking soft light."""
    yy, xx = np.mgrid[0:base.height, 0:base.width].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    arr = np.asarray(base, np.float32) / 255.0
    col = np.array(color, np.float32) / 255.0
    arr[..., :3] = arr[..., :3] + (1 - arr[..., :3]) * col * a[..., None]
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def vignette(base, strength=0.65, left=0.0):
    yy, xx = np.mgrid[0:base.height, 0:base.width].astype(np.float32)
    dx = (xx - base.width / 2) / (base.width / 2)
    dy = (yy - base.height / 2) / (base.height / 2)
    f = 1 - np.clip(np.hypot(dx, dy) - 0.55, 0, 1) * strength
    if left > 0:
        f *= 1 - np.clip(1 - xx / (base.width * 0.55), 0, 1) * left
    n = periodic_noise(base.height, base.width, 1.4, 5, 2) * 0.035
    arr = np.asarray(base, np.float32)
    arr[..., :3] = np.clip(arr[..., :3] * (f + n)[..., None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def snow(base, seed, n=420, alpha=200):
    c = Canvas(base.width, base.height, ss=1)
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, base.width), rnd.uniform(0, base.height)
        r = rnd.uniform(0.6, 2.4)
        c.paint(c.ellipse(x, y, r, r), "#eef4ff", alpha=rnd.uniform(0.25, 1.0) * alpha / 255)
    return Image.alpha_composite(base, c.image())


def ground(base, y=616):
    tile = asset("environments/floor_snow.png")
    for x in range(0, base.width, tile.width):
        base = place(base, tile, x, y)
    return base


def exterior(sky_top=None, sky_bottom=None):
    if sky_top:
        c = Canvas(W, H, ss=1)
        c.paint(c.rect(0, 0, W, H), sky_top, gradient=sky_bottom)
        base = c.image()
    else:
        base = env.sky().image()
    base = place(base, env.mountains().image(), -120, 190)
    base = place(base, env.pines().image(), -60, 260)
    return ground(base)


def title():
    base = exterior()
    base = bottom(base, "props/portal.png", 930, 640)
    base = bottom(base, "props/blast_door.png", 930, 640)
    base = bottom(base, "props/lamp_post.png", 500, 640)
    base = glow(base, 540, 330, 250, (255, 214, 140), 0.55)
    base = glow(base, 560, 640, 180, (255, 214, 140), 0.25)
    base = bottom(base, "props/fence.png", 140, 640)
    base = bottom(base, "props/snow_drift.png", 300, 668)
    img, feet = sprite("elias", "idle", 0, scale=1.0)
    base = place(base, img, 610, 648, feet)
    base = snow(base, 3)
    base = vignette(base, 0.7, left=0.5)
    base.convert("RGB").save(os.path.join(ASSETS, "ui", "title_bg.png"), optimize=True)


def logo():
    c = Canvas(640, 290, ss=3)
    c.glow(320, 150, 250, "#3a2f8a", 0.3, 1.5)
    c.paint(c.text(320, 34, "T H E", "DejaVuSansCondensed-Bold.ttf", 34), "#b9b4c9")
    for text, y, size in (("DEEP", 116, 122), ("FACILITY", 224, 92)):
        shadow = c.text(322, y + 5, text, "DejaVuSerif-Bold.ttf", size)
        c.soft(shadow, "#05040a", 5, alpha=0.9)
        c.paint(c.text(320, y, text, "DejaVuSerif-Bold.ttf", size), "#f1ecdd", gradient="#8f88a8")
    img = c.image()
    crack = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(crack)
    rnd = random.Random(8)

    def jag(x, y, dx, dy, n, width):
        pts = [(x, y)]
        for i in range(n):
            x += dx + rnd.randint(-4, 4)
            y += dy + rnd.randint(-8, 8)
            pts.append((x, y))
            if i in (3, 7) and width > 1:
                jag(x, y, rnd.choice((-4, 4)), rnd.choice((-11, 11)), 4, 1)
        d.line(pts, fill=255, width=width)

    jag(474, 62, -10, 9, 16, 3)
    jag(322, 206, -8, 9, 6, 2)
    r, g, b, a = img.split()
    inside = ImageChops.multiply(a, crack)
    a = ImageChops.subtract(a, crack)
    img = Image.merge("RGBA", (r, g, b, a))
    light = Image.new("RGBA", img.size, (159, 231, 255, 0))
    light.putalpha(inside.point(lambda v: int(v * 0.8)))
    img = Image.alpha_composite(light, img)
    img.save(os.path.join(ASSETS, "ui", "logo.png"), optimize=True)


def silhouette(img, color=(8, 8, 16), alpha=0.6):
    a = img.split()[3].point(lambda v: int(v * alpha))
    solid = Image.new("RGBA", img.size, color + (0,))
    solid.putalpha(a)
    return solid


def ending_found():
    base = exterior("#3f5f8f", "#ffc27a")
    base = glow(base, 1010, 420, 520, (255, 196, 120), 0.75)
    base = glow(base, 1010, 455, 90, (255, 244, 210), 0.95)
    base = bottom(base, "props/portal.png", 170, 640, 0.86)
    base = bottom(base, "props/blast_door_open.png", 170, 640, 0.86)
    child, feet = sprite("child", "run", 1, scale=1.7)
    shadow = silhouette(child, (34, 20, 44), 0.72)
    # the shadow he casts on the wall of the facility is a child's
    base = place(base, shadow.filter(ImageFilter.GaussianBlur(1.6)), 372, 650, feet)
    elias, ef = sprite("elias", "walk", 1, scale=1.18)
    base = place(base, elias, 640, 652, ef)
    base = snow(base, 11, 90, 120)
    base = vignette(base, 0.45)
    base.convert("RGB").save(os.path.join(ASSETS, "ui", "ending_found.png"), optimize=True)


def ending_sealed():
    base = exterior()
    base = bottom(base, "props/portal.png", 980, 640)
    base = bottom(base, "props/blast_door_open.png", 980, 640)
    base = glow(base, 980, 440, 330, (255, 110, 40), 0.85)
    base = glow(base, 980, 520, 150, (255, 190, 90), 0.8)
    c = Canvas(W, H, ss=1)
    rnd = random.Random(13)
    for i in range(70):
        x = 980 + rnd.uniform(-120, 90) - i * 2.2
        y = 330 - i * 5.0 + rnd.uniform(-30, 30)
        c.soft(c.ellipse(x, y, 16 + i * 0.7, 12 + i * 0.5), "#20181c", 10, alpha=0.3)
    for r in (46, 78, 112):
        c.paint(c.stroke([(980 + math.cos(t / 40 * math.tau) * r, 470 + math.sin(t / 40 * math.tau) * r)
                          for t in range(41)], 1.6), "#ffd9b0", alpha=0.22)
    base = Image.alpha_composite(base, c.image())
    elias, ef = sprite("elias", "walk", 5, flip=True, scale=1.1)
    base = place(base, elias, 420, 652, ef)
    base = snow(base, 14, 380)
    base = vignette(base, 0.8)
    base.convert("RGB").save(os.path.join(ASSETS, "ui", "ending_sealed.png"), optimize=True)


def ending_stay():
    c = Canvas(W, H, ss=1)
    c.paint(c.rect(0, 0, W, H), "#0a0716")
    base = c.image()
    base = place(base, env.cavern_far().image(), -100, 0)
    floor = asset("environments/floor_rock.png")
    for x in range(0, W, floor.width):
        base = place(base, floor, x, 616)
    base = bottom(base, "props/crystal_large.png", 180, 660, 1.3)
    base = bottom(base, "props/crystal_large.png", 1130, 664, 1.1, flip=True)
    base = bottom(base, "props/crystal_medium.png", 940, 650)
    base = glow(base, 640, 540, 330, (255, 190, 110), 0.42)
    base = bottom(base, "props/sit_stone.png", 590, 660, 1.3)
    beast, bf = sprite("creature", "still", 0, flip=True, scale=0.92)
    base = place(base, beast, 760, 660, bf)
    elias, ef = sprite("elias", "crouch_idle", 0, scale=1.08)
    base = place(base, elias, 560, 652, ef)
    base = bottom(base, "props/glasses.png", 470, 662, 1.2)
    base = glow(base, 520, 600, 120, (255, 214, 150), 0.35)
    base = vignette(base, 0.75)
    base.convert("RGB").save(os.path.join(ASSETS, "ui", "ending_stay.png"), optimize=True)


def icon_motif(c, cx, cy, s):
    """A doorway full of violet light, two cold eyes above a small man with a torch."""
    def p(x, y):
        return (cx + x * s, cy + y * s)

    c.glow(*p(0, -20), 200 * s, "#6a57e0", 0.55, 1.5)
    c.paint(c.poly([p(-106, 176), p(-106, -94), p(-64, -162), p(64, -162), p(106, -94), p(106, 176)]), "#3c434d",
            bevel=22 * s, light=KEY)
    c.paint(c.poly([p(-78, 176), p(-78, -82), p(-48, -134), p(48, -134), p(78, -82), p(78, 176)]), "#150f30",
            gradient="#05040c")
    c.glow(*p(0, 130), 110 * s, "#8a6af0", 0.5, 1.6)
    for x in (-22, 22):
        c.glow(*p(x, -72), 24 * s, "#9fe7ff", 0.75, 1.5)
        c.paint(c.ellipse(*p(x, -72), 8.5 * s, 5 * s, 0.3 if x < 0 else -0.3), "#eafcff")
    c.paint(c.poly([p(4, 62), p(78, -4), p(78, 84)]), "#ffe2a0", alpha=0.55)
    man = "#e0a93a"
    c.paint(c.ellipse(*p(-28, 40), 18 * s, 19 * s), "#10131c")
    c.paint(c.poly([p(-56, 176), p(-52, 74), p(-30, 58), p(-8, 72), p(-4, 176)]), "#10131c")
    c.paint(c.capsule(p(-22, 78), p(6, 62), 8 * s, 6 * s), "#10131c")
    c.paint(c.capsule(p(-46, 66), p(-12, 68), 9 * s), man)
    c.paint(c.capsule(p(-42, 70), p(-54, 118), 7 * s, 4 * s), man)
    for x, y, a, ln in ((-108, 176, 0.35, 74), (-90, 176, -0.1, 44), (104, 176, -0.4, 86), (84, 176, 0.15, 46)):
        d = (math.sin(a), -math.cos(a))
        n = (-d[1], d[0])
        tip = p(x + d[0] * ln, y + d[1] * ln)
        c.paint(c.poly([p(x + n[0] * 13, y + n[1] * 13), tip, p(x, y)]), "#5a4cb0", bevel=5 * s, light=KEY)
        c.paint(c.poly([p(x, y), tip, p(x - n[0] * 13, y - n[1] * 13)]), "#b3a8ff", bevel=5 * s, light=KEY)


def icons():
    c = Canvas(512, 512, ss=2)
    c.paint(c.rect(0, 0, 512, 512, 92), "#141a2c", gradient="#07080f")
    icon_motif(c, 256, 270, 1.18)
    img = c.image()
    img.save(os.path.join(ASSETS, "ui", "icon.png"), optimize=True)
    img.resize((192, 192), Image.LANCZOS).save(os.path.join(ASSETS, "ui", "icon_192.png"), optimize=True)
    fg = Canvas(432, 432, ss=2)
    icon_motif(fg, 216, 214, 0.72)
    fg.save("ui/icon_adaptive_fg.png")
    bg = Canvas(432, 432, ss=2)
    bg.paint(bg.rect(0, 0, 432, 432), "#141a2c", gradient="#07080f")
    bg.save("ui/icon_adaptive_bg.png")


def build():
    title()
    logo()
    ending_found()
    ending_sealed()
    ending_stay()
    icons()
    print("ui art done")


if __name__ == "__main__":
    build()
