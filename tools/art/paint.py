"""Small painterly rendering library used to generate every image in the game.

Shapes are drawn as supersampled masks, then lit with a bevel normal map, textured
with periodic noise and alpha-composited. Everything is deterministic.
"""
from __future__ import annotations

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, "assets")
FONT_DIR = os.path.join(ASSETS, "fonts")


def hex_rgb(value):
    if isinstance(value, str):
        value = value.lstrip("#")
        return np.array([int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)
    return np.array(value, np.float32)


def mix(a, b, t):
    return hex_rgb(a) * (1.0 - t) + hex_rgb(b) * t


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def periodic_noise(h, w, scale, seed=0, octaves=3):
    """Seamless value noise in [-1, 1], periodic in both axes (FFT filtered)."""
    rng = np.random.default_rng(seed)
    total = np.zeros((h, w), np.float32)
    amp = 1.0
    norm = 0.0
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    r2 = fx * fx + fy * fy
    for o in range(octaves):
        s = max(1.0, scale / (2 ** o))
        white = rng.standard_normal((h, w))
        spec = np.fft.rfft2(white) * np.exp(-r2 * (s * s) * 2.0)
        spec[0, 0] = 0
        layer = np.fft.irfft2(spec, s=(h, w))
        std = layer.std()
        if std > 1e-9:
            layer /= std * 2.5
        total += layer.astype(np.float32) * amp
        norm += amp
        amp *= 0.55
    return np.clip(total / norm, -1.0, 1.0)


class Mask:
    __slots__ = ("m", "x", "y")

    def __init__(self, m, x, y):
        self.m = m
        self.x = x
        self.y = y


class Canvas:
    def __init__(self, w, h, ss=3):
        self.w = w
        self.h = h
        self.ss = ss
        self.W = w * ss
        self.H = h * ss
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)

    # ------------------------------------------------------------------ masks
    def _draw(self, pts_bbox, drawer, pad=4):
        s = self.ss
        x0, y0, x1, y1 = pts_bbox
        X0 = int(math.floor(x0 * s)) - pad
        Y0 = int(math.floor(y0 * s)) - pad
        X1 = int(math.ceil(x1 * s)) + pad
        Y1 = int(math.ceil(y1 * s)) + pad
        bw = max(1, X1 - X0)
        bh = max(1, Y1 - Y0)
        img = Image.new("L", (bw, bh), 0)
        d = ImageDraw.Draw(img)
        drawer(d, lambda x, y: (x * s - X0, y * s - Y0))
        return Mask(np.asarray(img, np.float32) / 255.0, X0, Y0)

    def poly(self, pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return self._draw((min(xs), min(ys), max(xs), max(ys)),
                          lambda d, T: d.polygon([T(*p) for p in pts], fill=255))

    def smooth(self, pts, steps=8):
        """Closed Catmull-Rom curve through the control points."""
        out = []
        n = len(pts)
        for i in range(n):
            p0, p1, p2, p3 = (np.array(pts[(i + k - 1) % n], float) for k in range(4))
            for j in range(steps):
                t = j / steps
                v = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                           + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)
                out.append((float(v[0]), float(v[1])))
        return self.poly(out)

    def ellipse(self, cx, cy, rx, ry, angle=0.0):
        ca, sa = math.cos(angle), math.sin(angle)
        pts = []
        for i in range(48):
            t = i / 48 * math.tau
            x = math.cos(t) * rx
            y = math.sin(t) * ry
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        return self.poly(pts)

    def capsule(self, p0, p1, r0, r1=None):
        r1 = r0 if r1 is None else r1
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ang = math.atan2(dy, dx)
        pts = []
        for i in range(17):
            a = ang + math.pi / 2 + math.pi * i / 16
            pts.append((p0[0] + math.cos(a) * r0, p0[1] + math.sin(a) * r0))
        for i in range(17):
            a = ang - math.pi / 2 + math.pi * i / 16
            pts.append((p1[0] + math.cos(a) * r1, p1[1] + math.sin(a) * r1))
        return self.poly(pts)

    def rect(self, x, y, w, h, r=0):
        s = self.ss
        return self._draw((x, y, x + w, y + h),
                          lambda d, T: d.rounded_rectangle([T(x, y), (T(x + w, y + h)[0] - 1, T(x + w, y + h)[1] - 1)],
                                                           radius=r * s, fill=255))

    def stroke(self, pts, width):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        hw = width / 2 + 1
        s = self.ss

        def drawer(d, T):
            d.line([T(*p) for p in pts], fill=255, width=max(1, int(round(width * s))), joint="curve")
            r = width * s / 2
            for p in (pts[0], pts[-1]):
                x, y = T(*p)
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)

        return self._draw((min(xs) - hw, min(ys) - hw, max(xs) + hw, max(ys) + hw), drawer)

    def text(self, x, y, text, fnt_name, size, anchor="mm"):
        s = self.ss
        f = font(fnt_name, int(size * s))
        probe = ImageDraw.Draw(Image.new("L", (1, 1)))
        l, t, r, b = probe.textbbox((x * s, y * s), text, font=f, anchor=anchor)
        img = Image.new("L", (max(1, int(r - l) + 8), max(1, int(b - t) + 8)), 0)
        ImageDraw.Draw(img).text((x * s - l + 4, y * s - t + 4), text, font=f, fill=255, anchor=anchor)
        return Mask(np.asarray(img, np.float32) / 255.0, int(l) - 4, int(t) - 4)

    # --------------------------------------------------------------- painting
    def _clip(self, mask):
        h, w = mask.m.shape
        x0, y0 = mask.x, mask.y
        cx0, cy0 = max(0, x0), max(0, y0)
        cx1, cy1 = min(self.W, x0 + w), min(self.H, y0 + h)
        if cx1 <= cx0 or cy1 <= cy0:
            return None
        sub = (slice(cy0 - y0, cy1 - y0), slice(cx0 - x0, cx1 - x0))
        dst = (slice(cy0, cy1), slice(cx0, cx1))
        return sub, dst

    def over(self, dst, color, alpha):
        """Alpha-composite a colour array (or colour) with coverage `alpha` onto dst slices."""
        da = self.a[dst]
        oa = alpha + da * (1.0 - alpha)
        safe = np.where(oa > 1e-6, oa, 1.0)
        self.rgb[dst] = (color * alpha[..., None] + self.rgb[dst] * (da * (1.0 - alpha))[..., None]) / safe[..., None]
        self.a[dst] = oa

    def paint(self, mask, color, bevel=0.0, light=(0.55, -0.65, 0.52), shade=0.75, ambient=0.55,
              noise=0.0, noise_scale=6.0, seed=0, rim=None, rim_width=2.0, rim_dir=(-1.0, -0.35),
              alpha=1.0, gradient=None, edge=0.0, clip_to_alpha=False):
        clip = self._clip(mask)
        if clip is None:
            return
        sub, dst = clip
        m = mask.m
        h, w = m.shape
        col = np.empty((h, w, 3), np.float32)
        if gradient is not None:
            t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
            col[:] = hex_rgb(color) * (1 - t) + hex_rgb(gradient) * t
        else:
            col[:] = hex_rgb(color)

        if bevel > 0:
            r = max(1.0, bevel * self.ss)
            d = ndimage.distance_transform_edt(np.pad(m > 0.5, 1))[1:-1, 1:-1]
            t = np.clip(d / r, 0, 1)
            height = np.sqrt(np.clip(1.0 - (1.0 - t) ** 2, 0, 1)) * r
            height = ndimage.gaussian_filter(height, self.ss * 0.8)
            gy, gx = np.gradient(height)
            nx, ny, nz = -gx, -gy, np.ones_like(gx)
            ln = np.sqrt(nx * nx + ny * ny + nz * nz)
            lx, ly, lz = light
            ll = math.sqrt(lx * lx + ly * ly + lz * lz)
            lam = np.clip((nx * lx + ny * ly + nz * lz) / (ln * ll), 0, 1)
            flat = lz / ll
            factor = 1.0 + (lam - flat) * shade * 1.6
            factor *= ambient + (1.0 - ambient) * np.clip(0.35 + t * 0.9, 0, 1)
            col *= factor[..., None]

        if noise > 0:
            n = periodic_noise(h + 8, w + 8, noise_scale * self.ss, seed)[:h, :w]
            col *= (1.0 + n * noise)[..., None]

        if edge > 0:
            r = max(1.0, edge * self.ss)
            d = ndimage.distance_transform_edt(np.pad(m > 0.5, 1))[1:-1, 1:-1]
            col *= (0.55 + 0.45 * np.clip(d / r, 0, 1))[..., None]

        if rim is not None:
            k = rim_width * self.ss
            dx, dy = rim_dir
            ln = math.hypot(dx, dy)
            shifted = ndimage.shift(m, (-dy / ln * k, -dx / ln * k), order=1, mode="constant")
            band = np.clip(m - shifted, 0, 1)
            band = ndimage.gaussian_filter(band, self.ss * 0.5)
            col = col * (1 - band[..., None] * 0.85) + hex_rgb(rim) * (band[..., None] * 0.85)

        col = np.clip(col, 0, 1)
        a = m * alpha
        if clip_to_alpha:
            full = np.zeros_like(a)
            full[sub] = self.a[dst]
            a = a * full
        self.over(dst, col[sub], a[sub])

    def glow(self, cx, cy, radius, color, strength=0.6, falloff=2.0):
        """Soft radial light blob composited over the canvas."""
        s = self.ss
        X0, Y0 = int((cx - radius) * s), int((cy - radius) * s)
        n = int(radius * 2 * s) + 1
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        d = np.hypot(xx - radius * s, yy - radius * s) / (radius * s)
        m = np.clip(1.0 - d, 0, 1) ** falloff * strength
        self.paint(Mask(m, X0, Y0), color)

    def soft(self, mask, color, blur, alpha=1.0, clip_to_alpha=False):
        """Blurred mask: shadows, stains, haze."""
        pad = int(blur * self.ss * 3) + 1
        m = np.pad(mask.m, pad)
        m = ndimage.gaussian_filter(m, blur * self.ss)
        self.paint(Mask(m, mask.x - pad, mask.y - pad), color, alpha=alpha, clip_to_alpha=clip_to_alpha)

    def outline(self, color="#07080b", width=1.0, alpha=0.85):
        k = max(1, int(round(width * self.ss)))
        grown = ndimage.maximum_filter(self.a, size=2 * k + 1)
        ring = np.clip(grown - self.a, 0, 1) * alpha
        oa = self.a + ring * (1 - self.a)
        safe = np.where(oa > 1e-6, oa, 1.0)
        self.rgb = (self.rgb * self.a[..., None] + hex_rgb(color) * (ring * (1 - self.a))[..., None]) / safe[..., None]
        self.a = oa

    def grain(self, amount=0.05, scale=1.2, seed=1):
        n = periodic_noise(self.H, self.W, scale * self.ss, seed, 2)
        self.rgb = np.clip(self.rgb * (1.0 + n * amount)[..., None], 0, 1)

    def shade_field(self, field):
        """Multiply colour by an (H, W) or (H, W, 1) field."""
        if field.ndim == 2:
            field = field[..., None]
        self.rgb = np.clip(self.rgb * field, 0, 1)

    # ----------------------------------------------------------------- output
    def image(self):
        pm = np.dstack([self.rgb * self.a[..., None], self.a]).astype(np.float32)
        s = self.ss
        if s > 1:
            pm = pm.reshape(self.h, s, self.w, s, 4).mean(axis=(1, 3))
        a = pm[..., 3]
        safe = np.where(a > 1e-5, a, 1.0)
        rgb = np.clip(pm[..., :3] / safe[..., None], 0, 1)
        out = np.dstack([rgb, a])
        return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")

    def save(self, rel_path):
        path = os.path.join(ASSETS, rel_path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.image().save(path, optimize=True)
        return path
