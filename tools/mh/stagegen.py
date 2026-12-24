"""Sixteen arenas painted procedurally as dithered 16-colour parallax layers."""
import os
import numpy as np
from PIL import Image, ImageDraw
from . import synth
from .palette import BAYER4, snap
from .sff import SffWriter

W = 560          # layer width: 320 screen + camera travel
FLOOR = 188      # y of the fighters' feet on screen


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def dither(v, ramp):
    """v in 0..1 -> palette indices from `ramp` with ordered dithering."""
    h, w = v.shape
    bay = np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]
    n = len(ramp)
    lv = np.clip(v, 0, 1) * (n - 1)
    fr = np.clip((lv - np.floor(lv) - 0.2) / 0.6, 0, 1)
    idx = np.minimum(n - 1, (np.floor(lv) + (fr > bay)).astype(int))
    return np.asarray(ramp, np.uint8)[idx]


def noise2(w, h, rng, scale):
    small = rng.random((h // scale + 2, w // scale + 2))
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((w + 2 * scale, h + 2 * scale), Image.BILINEAR)
    return np.asarray(img, float)[:h, :w] / 255.0


def palette(sky0, sky1, stone, floor, glow):
    cols = [(255, 0, 255)]
    cols += [snap(mix(sky0, sky1, i / 4)) for i in range(5)]                    # 1-5 sky
    cols += [snap(mix((0, 0, 0), stone, k)) for k in (0.3, 0.55, 0.8, 1.0)]    # 6-9 stone
    cols += [snap(mix((0, 0, 0), floor, k)) for k in (0.35, 0.65, 1.0)]        # 10-12 floor
    cols += [snap(mix(glow, (0, 0, 0), 0.35)), snap(glow), snap(mix(glow, (255, 255, 255), 0.6))]  # 13-15
    return cols


SKY, STONE, FLR, GLOW = (1, 2, 3, 4, 5), (6, 7, 8, 9), (10, 11, 12), (13, 14, 15)


class Layer:
    def __init__(self, w=W, h=224):
        self.img = Image.new("P", (w, h), 0)
        self.d = ImageDraw.Draw(self.img)
        self.w, self.h = w, h

    def shade(self, poly, ramp, v0=1.0, v1=0.3, seed=0, grain=0.35, horizontal=True):
        """Fill a polygon with a lit, grainy, dithered gradient."""
        mask = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(mask).polygon(poly, fill=1)
        m = np.array(mask)
        if not m.any():
            return
        ys, xs = np.nonzero(m)
        X, Y = np.meshgrid(np.arange(self.w), np.arange(self.h))
        if horizontal:
            t = (X - xs.min()) / max(1, xs.max() - xs.min())
        else:
            t = (Y - ys.min()) / max(1, ys.max() - ys.min())
        v = v0 + (v1 - v0) * t + (noise2(self.w, self.h, np.random.default_rng(seed), 3) - 0.5) * grain
        out = np.array(self.img)
        out[m] = dither(v, ramp)[m]
        self.img = Image.fromarray(out, "P")
        self.d = ImageDraw.Draw(self.img)

    def array(self):
        return np.array(self.img)


# -- sky ---------------------------------------------------------------------
def sky(rng, orb=None, stars=0):
    X, Y = np.meshgrid(np.arange(400), np.arange(224))
    v = Y / 170.0 + (noise2(400, 224, rng, 24) - 0.5) * 0.45 + (noise2(400, 224, rng, 6) - 0.5) * 0.12
    a = dither(v, SKY)
    for _ in range(stars):
        x, y = int(rng.integers(0, 400)), int(rng.integers(0, 130))
        a[y, x] = 15 if rng.random() < 0.3 else 5
    if orb:
        cx, cy, r, kind = orb
        d = np.hypot(X - cx, Y - cy)
        if kind == "sun":
            halo = (d < r * 1.7) & (d >= r)
            a[halo] = np.where(dither((r * 1.7 - d) / r, (0, 13, 14))[halo] > 0,
                               dither((r * 1.7 - d) / r, (0, 13, 14))[halo], a[halo])
            a[d < r] = dither(1.3 - d / r * 0.6, GLOW)[d < r]
        elif kind == "moon":
            v = 0.9 - (X - cx + r * 0.4) / r * 0.45 + (noise2(400, 224, rng, 4) - 0.5) * 0.6
            a[d < r] = dither(v, STONE)[d < r]
        else:  # eclipse
            ring = (d >= r) & (d < r + 4)
            a[ring] = 14
            a[d < r] = 1
    return Image.fromarray(a, "P")


# -- distant scenery ---------------------------------------------------------
def far(kind, rng):
    L = Layer()
    base = 172

    def pyramid(x, s):
        L.shade([(x - s, base), (x, base - s), (x, base)], STONE, 0.75, 0.55, seed=x)
        L.shade([(x, base - s), (x + s, base), (x, base)], STONE, 0.3, 0.15, seed=x + 1)

    if kind == "pyramids":
        for x, s in ((80, 70), (230, 105), (420, 82), (520, 45)):
            pyramid(x, s)
    elif kind == "peaks":
        pts = [(0, base)]
        for x in range(0, W + 40, 34):
            pts.append((x, base - int(rng.integers(30, 105))))
        pts.append((W, base))
        L.shade(pts, STONE, 0.6, 0.25, seed=3, grain=0.8, horizontal=False)
    elif kind == "spires":
        for i in range(15):
            x, h, w = int(rng.integers(0, W)), int(rng.integers(45, 140)), int(rng.integers(7, 16))
            L.shade([(x - w, base), (x - w // 3, base - h + 18), (x, base - h), (x + w // 3, base - h + 18), (x + w, base)],
                    STONE, 0.9, 0.2, seed=i)
            for y in range(base - h + 30, base - 8, 11):
                if rng.random() < 0.45:
                    L.d.rectangle([x - 1, y, x, y + 3], fill=14)
    elif kind == "cube":
        cx, cy, s = 280, 78, 62
        L.shade([(cx, cy - s), (cx + s, cy - s // 2), (cx, cy), (cx - s, cy - s // 2)], STONE, 0.55, 0.3, seed=1)
        L.shade([(cx - s, cy - s // 2), (cx, cy), (cx, cy + s), (cx - s, cy + s // 2)], STONE, 0.28, 0.12, seed=2)
        L.shade([(cx, cy), (cx + s, cy - s // 2), (cx + s, cy + s // 2), (cx, cy + s)], STONE, 0.12, 0.04, seed=3)
        L.d.line([(cx, cy), (cx, cy + s)], fill=14)
        L.d.line([(cx - s, cy - s // 2), (cx, cy), (cx + s, cy - s // 2)], fill=13)
        for x in (40, 110, 450, 520):
            L.shade([(x - 14, base), (x - 9, 96), (x + 9, 96), (x + 14, base)], STONE, 0.45, 0.15, seed=x)
    elif kind == "waves":
        for k, (y, a) in enumerate(((140, 9), (150, 7), (162, 5))):
            pts = [(x, y + int(a * np.sin(x / (23.0 + k * 9) + k))) for x in range(0, W + 8, 8)]
            L.shade(pts + [(W, 200), (0, 200)], STONE, 0.8 - k * 0.2, 0.15, seed=k, horizontal=False)
        for x in (70, 300, 470):
            L.shade([(x, 148), (x + 6, 92), (x + 12, 148)], STONE, 0.6, 0.3, seed=x)
    elif kind == "city":
        for i, x in enumerate(range(0, W, 26)):
            h = int(rng.integers(30, 90))
            L.shade([(x, base), (x, base - h), (x + 12, base - h - 8), (x + 22, base - h), (x + 22, base)],
                    STONE, 0.55, 0.2, seed=i)
            for y in range(base - h + 6, base - 6, 8):
                for dx in (5, 14):
                    if rng.random() < 0.3:
                        L.d.rectangle([x + dx, y, x + dx + 1, y + 2], fill=14)
    elif kind == "glitch":
        for i in range(70):
            x, y = int(rng.integers(0, W)), int(rng.integers(10, 160))
            w, h = int(rng.integers(6, 46)), int(rng.integers(3, 20))
            L.shade([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], STONE if i % 4 else GLOW,
                    float(rng.random()), float(rng.random()), seed=i)
    elif kind == "wheel":
        cx, cy = 280, 96
        for r, c in ((92, 8), (88, 7), (60, 8), (56, 6), (18, 9)):
            L.d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=3)
        for k in range(12):
            a = k * np.pi / 6
            x, y = cx + np.cos(a) * 90, cy + np.sin(a) * 90
            L.d.line([(cx, cy), (x, y)], fill=7, width=3)
            L.d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=6, outline=13)
    return L.img


# -- midground architecture -----------------------------------------------------
def column(L, x, top, w, seed, capital=True):
    L.shade([(x - w, FLOOR - 14), (x - w + 2, top + 18), (x + w - 2, top + 18), (x + w, FLOOR - 14)], STONE, 1.0, 0.1, seed=seed)
    for y in range(top + 30, FLOOR - 24, 24):
        L.d.line([(x - w + 2, y), (x + w - 2, y)], fill=6)
        L.d.line([(x - w + 2, y + 2), (x + w - 2, y + 2)], fill=13)
    if capital:
        L.shade([(x - w - 9, top), (x + w + 9, top), (x + w - 2, top + 18), (x - w + 2, top + 18)], STONE, 1.0, 0.25, seed=seed + 1)
    L.shade([(x - w - 4, FLOOR - 14), (x + w + 4, FLOOR - 14), (x + w + 4, FLOOR - 6), (x - w - 4, FLOOR - 6)], STONE, 0.8, 0.2, seed=seed + 2)


def goddess_statue(L, x, seed):
    L.shade([(x - 46, FLOOR - 8), (x - 38, FLOOR - 30), (x + 38, FLOOR - 30), (x + 46, FLOOR - 8)], STONE, 0.9, 0.3, seed=seed)
    L.shade([(x - 26, FLOOR - 30), (x - 12, 100), (x + 12, 100), (x + 26, FLOOR - 30)], STONE, 0.95, 0.25, seed=seed + 1)
    for dx, dy in ((46, -16), (52, 8), (38, 34)):
        for s in (-1, 1):
            L.d.line([(x + s * 8, 106), (x + s * dx * 0.6, 110 + dy * 0.6), (x + s * dx, 92 + dy)], fill=8 if s < 0 else 7, width=6)
            L.d.ellipse([x + s * dx - 3, 89 + dy, x + s * dx + 3, 95 + dy], fill=14)
    L.d.line([(x, 96), (x, 52)], fill=8, width=5)
    L.d.ellipse([x - 11, 74, x + 11, 100], fill=8, outline=6)
    L.shade([(x - 7, 76), (x - 3, 52), (x + 3, 52), (x + 7, 76)], STONE, 1.0, 0.5, seed=seed + 2)
    L.d.ellipse([x - 4, 42, x + 4, 50], fill=15)
    L.d.line([(x - 6, 85), (x - 2, 85)], fill=15)
    L.d.line([(x + 2, 85), (x + 6, 85)], fill=15)


def brazier(L, x):
    L.shade([(x - 7, FLOOR - 8), (x - 2, FLOOR - 40), (x + 2, FLOOR - 40), (x + 7, FLOOR - 8)], STONE, 0.8, 0.3, seed=x)
    L.shade([(x - 11, FLOOR - 46), (x + 11, FLOOR - 46), (x + 5, FLOOR - 39), (x - 5, FLOOR - 39)], STONE, 1.0, 0.4, seed=x)


def mid(kind, rng):
    L = Layer()
    if kind == "temple":
        for x in (40, 130, 430, 520):
            column(L, x, 30, 13, x)
        goddess_statue(L, 280, 9)
    elif kind == "columns":
        for x in (56, 168, 392, 504):
            column(L, x, int(rng.integers(36, 70)), 11, x)
    elif kind == "ruins":
        for x in (30, 110, 210, 360, 470, 530):
            top = int(rng.integers(70, 150))
            column(L, x, top, 10, x, capital=False)
            L.shade([(x - 9, top + 18), (x - 4, top + 8), (x + 2, top + 20), (x + 8, top + 12), (x + 10, top + 22), (x - 10, top + 22)],
                    STONE, 0.8, 0.3, seed=x)
    elif kind == "arches":
        for x in range(40, W, 120):
            for s in (-1, 1):
                column(L, x + s * 44, 78, 7, x + s, capital=False)
            L.d.arc([x - 52, 34, x + 52, 140], 180, 360, fill=8, width=12)
            L.d.arc([x - 40, 46, x + 40, 128], 180, 360, fill=13, width=2)
    elif kind == "pods":
        for i, x in enumerate(range(44, W, 68)):
            y = 88 + (i % 2) * 14
            L.d.line([(x, 0), (x, y)], fill=7, width=4)
            L.d.ellipse([x - 19, y, x + 19, y + 74], fill=7, outline=9, width=2)
            L.shade([(x - 11, y + 10), (x + 11, y + 10), (x + 13, y + 52), (x, y + 64), (x - 13, y + 52)], (6, 13, 14), 0.9, 0.1, seed=i)
            L.d.ellipse([x - 4, y + 20, x + 4, y + 30], fill=6)
            L.d.line([(x, y + 30), (x, y + 48)], fill=6, width=6)
    elif kind == "monoliths":
        for i, x in enumerate((50, 150, 420, 520)):
            h = int(rng.integers(90, 150))
            L.shade([(x - 16, FLOOR - 8), (x - 10, FLOOR - h), (x, FLOOR - h - 16), (x + 10, FLOOR - h), (x + 16, FLOOR - 8)],
                    STONE, 0.9, 0.15, seed=i)
            for y in range(FLOOR - h + 10, FLOOR - 20, 12):
                L.d.line([(x - 4, y), (x + int(rng.integers(-3, 6)), y + 4)], fill=14, width=2)
    elif kind == "tribunal":
        for i, x in enumerate(range(40, W, 80)):
            h = 62 + (3 - abs(i - 3)) * 13
            L.shade([(x - 26, FLOOR - 8), (x - 20, FLOOR - h), (x + 20, FLOOR - h), (x + 26, FLOOR - 8)], STONE, 0.7, 0.2, seed=i)
            L.d.ellipse([x - 9, FLOOR - h - 22, x + 9, FLOOR - h - 2], fill=6, outline=8)
            for s in (-3, 3):
                L.d.rectangle([x + s - 1, FLOOR - h - 14, x + s, FLOOR - h - 12], fill=14)
    elif kind == "trees":
        for i, x in enumerate((46, 150, 400, 516)):
            L.shade([(x - 9, FLOOR - 8), (x - 3, 80), (x + 3, 80), (x + 9, FLOOR - 8)], STONE, 0.9, 0.2, seed=i)
            for k in range(14):
                a = rng.uniform(np.pi * 0.95, np.pi * 2.05)
                r = rng.uniform(16, 44)
                px, py = x + np.cos(a) * r, 84 + np.sin(a) * r
                L.d.line([(x, 84), (px, py)], fill=7, width=2)
                L.d.ellipse([px - 6, py - 5, px + 6, py + 5], fill=13 if k % 3 else 14)
    elif kind == "furnace":
        for i, x in enumerate(range(50, W, 115)):
            L.shade([(x - 30, FLOOR - 8), (x - 30, 66), (x + 30, 66), (x + 30, FLOOR - 8)], STONE, 0.75, 0.1, seed=i)
            L.d.arc([x - 20, 112, x + 20, 156], 180, 360, fill=9, width=3)
            L.shade([(x - 17, 134), (x - 12, 118), (x, 114), (x + 12, 118), (x + 17, 134), (x + 17, 168), (x - 17, 168)],
                    GLOW, 0.95, 0.0, seed=i, grain=0.9, horizontal=False)
            for k in (-9, 0, 9):
                L.d.line([(x + k, 114), (x + k, 168)], fill=6, width=3)
            L.shade([(x - 10, 0), (x + 10, 0), (x + 10, 66), (x - 10, 66)], STONE, 0.6, 0.15, seed=i + 9)
    elif kind == "throne":
        L.shade([(190, FLOOR - 8), (214, 150), (346, 150), (370, FLOOR - 8)], STONE, 0.8, 0.2, seed=1)
        L.shade([(232, 150), (240, 34), (280, 6), (320, 34), (328, 150)], STONE, 0.6, 0.08, seed=2)
        L.d.ellipse([258, 40, 302, 84], outline=14, width=3)
        L.d.ellipse([274, 56, 286, 68], fill=15)
        for x in (60, 130, 430, 500):
            column(L, x, 22, 9, x, capital=False)
    elif kind == "shore":
        for x, h in ((70, 24), (480, 34), (520, 18)):
            L.shade([(x - 40, FLOOR - 8), (x - 14, FLOOR - 8 - h), (x + 12, FLOOR - h), (x + 36, FLOOR - 8)], STONE, 0.9, 0.3, seed=x)
    elif kind == "crystals":
        for i in range(22):
            x = int(rng.integers(0, W))
            if 190 < x < 370:
                continue
            h, w = int(rng.integers(26, 96)), int(rng.integers(5, 12))
            lean = int(rng.integers(-14, 15))
            L.shade([(x - w, FLOOR - 8), (x + lean - w // 2, FLOOR - h), (x + lean, FLOOR - h - 12), (x + w, FLOOR - 8)],
                    (7, 13, 14, 15), 0.85, 0.05, seed=i)
    return L.img


def floor(style, rng):
    h = 224 - (FLOOR - 16)
    X, Y = np.meshgrid(np.arange(W), np.arange(h))
    persp = 34.0 / (Y + 22.0)
    u, v = (X - W / 2) * persp, 260 * persp
    n = noise2(W, h, rng, 3) - 0.5
    shade = 0.25 + Y / h * 0.65 + n * 0.45
    if style == "tiles":
        shade += ((np.floor(u / 24) + np.floor(v / 30)) % 2) * 0.28 - 0.1
    elif style == "slabs":
        shade += n * 0.3
        shade[((u % 34) < 1.2) | ((v % 36) < 2.0)] -= 0.5
    elif style == "sand":
        shade += 0.22 * np.sin(u / 7 + np.sin(v / 9) * 2)
    elif style == "water":
        shade = 0.2 + Y / h * 0.3 + 0.55 * (np.sin(v / 2.6 + np.sin(u / 11) * 2.2) > 0.86) + n * 0.25
    elif style == "grid":
        shade = 0.12 + n * 0.1 + 0.8 * (((u % 30) < 1.4) | ((v % 30) < 1.8))
    a = dither(shade, FLR)
    a[0:2] = 9
    a[2] = 6
    return Image.fromarray(a, "P")


def particles(kind, t, seed):
    """One 8-frame looping overlay (embers, motes, rain of light...)."""
    r = np.random.default_rng(seed)
    a = np.zeros((176, 400), np.uint8)
    for i in range(70):
        x, y, ph = r.uniform(0, 400), r.uniform(0, 176), r.uniform(0, 1)
        k = t / 8.0
        if kind == "embers":
            y = (y - 176 * k) % 176
            x += 4 * np.sin((k + ph) * 6.283)
        elif kind == "rain":
            y = (y + 176 * k) % 176
        elif kind == "motes":
            x += 5 * np.cos((k + ph) * 6.283)
            y += 5 * np.sin((k + ph) * 6.283)
        elif kind == "sand":
            x = (x + 400 * k) % 400
            y = 120 + y % 56
        elif kind == "static":
            x, y = (x + 97 * t) % 400, (y + 53 * t) % 176
        xi, yi = int(x) % 398, int(y) % 172
        col = 15 if i % 7 == 0 else 14 if i % 2 else 13
        if kind == "rain":
            a[yi:yi + 4, xi] = col
        elif kind in ("sand", "static"):
            a[yi, xi:xi + (2 if kind == "sand" else 6)] = col
        else:
            a[yi, xi] = col
            if i % 7 == 0:
                a[yi + 1, xi] = a[yi, xi + 1] = 13
    return a


def flame(t, seed):
    X, Y = np.meshgrid(np.arange(22) - 11, np.arange(30) - 28)
    r = np.random.default_rng(seed + t)
    v = 1.2 - np.hypot(X / (7 + Y / 6.0).clip(1.5), (Y + 6) / 16.0) + (noise2(22, 30, r, 3) - 0.5) * 0.9
    out = np.zeros((30, 22), np.uint8)
    out[v > 0.2] = 13
    out[v > 0.45] = 14
    out[v > 0.75] = 15
    return out


def S(key, name, lore, sky0, sky1, stone, floor_c, glow, far_k, mid_k, floor_k, part, orb=None, stars=0,
      braz=(), bpm=108, root=50, scale="hijaz", style="ritual"):
    return dict(locals())


STAGES = [
    S("temple", "Temple of the Seven-Armed Goddess", "The one building in the Enclosure with no lock on any door.",
      (8, 16, 46), (40, 110, 100), (190, 170, 120), (150, 120, 70), (255, 200, 40), "pyramids", "temple", "tiles", "motes",
      stars=60, braz=(196, 364), bpm=96, root=50, scale="hijaz"),
    S("waters", "Sanctuary of the Living Waters", "A spring whose water does not erase memory.",
      (10, 30, 70), (90, 190, 200), (130, 170, 160), (40, 120, 150), (120, 240, 255), "waves", "arches", "water", "motes",
      orb=(300, 50, 24, "moon"), bpm=88, root=52, scale="phrygian", style="ambient"),
    S("citadel", "Hyperborean Citadel", "Rebuilt identically eleven thousand times.",
      (16, 20, 60), (130, 170, 220), (170, 190, 215), (110, 130, 170), (160, 220, 255), "spires", "columns", "slabs", "rain",
      stars=90, bpm=104, root=48, scale="lydian", style="march"),
    S("mars", "Crimson Martian Wasteland", "Here were oceans. The Kharzathi prefer not to say when.",
      (40, 6, 10), (200, 100, 50), (170, 80, 50), (150, 70, 40), (255, 160, 60), "peaks", "ruins", "sand", "sand",
      orb=(90, 56, 18, "moon"), bpm=124, root=45, scale="double", style="march"),
    S("mantid", "Mantid Construction Chamber", "Where vessels are grown to order.",
      (6, 26, 22), (60, 110, 80), (150, 160, 110), (70, 90, 70), (100, 255, 170), "city", "pods", "grid", "motes",
      bpm=116, root=47, scale="hyper", style="industrial"),
    S("reincarnation", "Hall of Reincarnation", "The queue is orderly. Nobody remembers joining it.",
      (20, 10, 40), (100, 80, 140), (150, 140, 180), (90, 80, 120), (200, 180, 255), "wheel", "arches", "tiles", "motes",
      braz=(120, 440), bpm=80, root=49, scale="aeolian", style="ambient"),
    S("cube", "Black Cube Cathedral", "Six faces: Authority, Hierarchy, Conquest, Assimilation, Sacrifice, Perpetuity.",
      (10, 0, 4), (110, 10, 20), (90, 70, 90), (60, 30, 40), (255, 40, 50), "cube", "monoliths", "grid", "embers",
      braz=(150, 410), bpm=100, root=41, scale="double", style="industrial"),
    S("sea", "Sea of Forgotten Memories", "Everything Morveth erased is still in solution.",
      (2, 6, 30), (30, 60, 120), (80, 100, 150), (20, 50, 100), (140, 170, 255), "waves", "monoliths", "water", "motes",
      orb=(200, 60, 30, "eclipse"), stars=50, bpm=76, root=46, scale="aeolian", style="ambient"),
    S("necropolis", "Emerald Necropolis", "Nekhar keeps the ones who fell through the wheel.",
      (2, 20, 16), (40, 130, 70), (90, 150, 100), (50, 90, 60), (90, 255, 120), "pyramids", "ruins", "slabs", "embers",
      orb=(320, 48, 20, "moon"), braz=(100, 280, 460), bpm=92, root=43, scale="phrygian"),
    S("desert", "Desert of the False Sun", "The sun does not move; the shadows do, on schedule.",
      (90, 40, 90), (255, 190, 80), (210, 150, 90), (200, 150, 80), (255, 230, 120), "pyramids", "monoliths", "sand", "sand",
      orb=(200, 52, 30, "sun"), bpm=118, root=50, scale="hijaz", style="march"),
    S("tribunal", "Archonic Tribunal", "Seven seats. The verdict is filed before the hearing.",
      (14, 8, 20), (90, 60, 80), (140, 110, 100), (100, 70, 60), (255, 120, 60), "city", "tribunal", "tiles", "embers",
      braz=(80, 280, 480), bpm=108, root=44, scale="double", style="march"),
    S("garden", "Garden Beyond Time", "Nothing here is permanent. It is simply unhurried.",
      (60, 90, 160), (250, 200, 220), (150, 110, 90), (90, 140, 80), (255, 160, 220), "peaks", "trees", "sand", "rain",
      orb=(100, 60, 22, "sun"), bpm=90, root=55, scale="lydian", style="ambient"),
    S("furnace", "Furnace of Pneumatic Resonance", "Fear, hatred and craving, rendered into current.",
      (20, 4, 0), (140, 50, 10), (130, 100, 90), (90, 50, 40), (255, 140, 20), "city", "furnace", "grid", "embers",
      bpm=136, root=40, scale="phrygian", style="industrial"),
    S("simulation", "Fractured Simulation", "A room that has stopped pretending to be anywhere.",
      (0, 0, 14), (20, 30, 60), (90, 90, 140), (40, 40, 80), (60, 255, 220), "glitch", "crystals", "grid", "static",
      bpm=142, root=51, scale="hyper", style="industrial"),
    S("throne", "Throne of AION-NULL", "I am the beginning, says a chair with a serial number.",
      (0, 0, 0), (60, 20, 70), (120, 100, 150), (50, 30, 70), (255, 60, 110), "glitch", "throne", "tiles", "motes",
      stars=140, bpm=128, root=38, scale="double", style="march"),
    S("shore", "The Unbound Shore", "Not a place above the others. Only one with nothing to hold.",
      (90, 120, 200), (255, 230, 200), (190, 180, 170), (220, 200, 160), (255, 250, 200), "waves", "shore", "sand", "motes",
      orb=(200, 92, 26, "sun"), stars=12, bpm=72, root=53, scale="lydian", style="ambient"),
]


def build(s, root, index):
    key = s["key"]
    rng = np.random.default_rng(1000 + index)
    pal = palette(s["sky0"], s["sky1"], s["stone"], s["floor_c"], s["glow"])
    # far scenery is hazed toward the horizon colour
    haze = [pal[0]] + [snap(mix(c, s["sky1"], 0.45)) if 6 <= i <= 9 else c for i, c in enumerate(pal) if i]
    w = SffWriter()
    pi = w.add_palette(pal, 1, 1)
    hz = w.add_palette(haze, 1, 2)
    layers = {
        0: (np.array(sky(rng, s["orb"], s["stars"])), 200, 0, pi),
        1: (np.array(far(s["far_k"], rng)), W // 2, 0, hz),
        2: (np.array(mid(s["mid_k"], rng)), W // 2, 0, pi),
        3: (np.array(floor(s["floor_k"], rng)), W // 2, 0, pi),
    }
    for n, (img, ax, ay, p) in layers.items():
        w.add(n, 0, img, ax, ay, p)
    for t in range(8):
        w.add(10, t, particles(s["part"], t, index), 200, 0, pi)
    for t in range(5):
        w.add(11, t, flame(t, index * 7), 11, 28, pi)
    w.add(9000, 0, np.array(Image.fromarray(np.array(compose(layers))).resize((40, 28), Image.NEAREST)), 0, 0, pi)
    w.add(9000, 1, np.array(Image.fromarray(np.array(compose(layers))).resize((160, 112), Image.NEAREST)), 0, 0, pi)
    os.makedirs(os.path.join(root, "stages"), exist_ok=True)
    os.makedirs(os.path.join(root, "sound"), exist_ok=True)
    w.save(os.path.join(root, "stages", key + ".sff"))
    synth.song(os.path.join(root, "sound", key + ".ogg"), 500 + index, s["bpm"], s["root"], s["scale"], 16, s["style"])

    bg = []
    for n, delta, y in ((0, 0.0, 0), (1, 0.3, 0), (2, 0.65, 0), (3, 1.0, FLOOR - 16)):
        bg.append(f"[BG layer{n}]\ntype = normal\nspriteno = {n}, 0\nstart = 0, {y}\ndelta = {delta}, {0 if n == 0 else delta}\nmask = {0 if n == 0 else 1}\n")
    for i, x in enumerate(s["braz"]):
        bg.append(f"[BG flame{i}]\ntype = anim\nactionno = 11\nstart = {x - W // 2}, {FLOOR - 44}\ndelta = 0.65, 0.65\nmask = 1\ntrans = add\n")
    bg.append("[BG particles]\ntype = anim\nactionno = 10\nstart = 0, 8\ndelta = 0, 0\nmask = 1\ntrans = add\n")
    air = "[Begin Action 10]\n" + "".join("10,%d, 0,0, 7\n" % t for t in range(8))
    air += "\n[Begin Action 11]\n" + "".join("11,%d, 0,0, 5\n" % t for t in range(5))
    # braziers are part of the midground art
    if s["braz"]:
        L = Layer()
        L.img = Image.fromarray(layers[2][0], "P")
        L.d = ImageDraw.Draw(L.img)
        for x in s["braz"]:
            brazier(L, x)
        w.sprites = [sp for sp in w.sprites if not (sp[0] == 2 and sp[1] == 0)]
        w.add(2, 0, L.array(), W // 2, 0, pi)
        w.save(os.path.join(root, "stages", key + ".sff"))

    open(os.path.join(root, "stages", key + ".def"), "w").write(f"""; generated by tools/mh/stagegen.py
[Info]
name = "{s['name']}"
displayname = "{s['name']}"
author = "Min-Hapi project"
mugenversion = 1.0

[Camera]
startx = 0
starty = 0
boundleft = -105
boundright = 105
boundhigh = -40
boundlow = 0
tension = 60
floortension = 30
verticalfollow = .25

[PlayerInfo]
p1startx = -65
p1starty = 0
p2startx = 65
p2starty = 0
p1facing = 1
p2facing = -1
leftbound = -1000
rightbound = 1000

[Bound]
screenleft = 16
screenright = 16

[StageInfo]
localcoord = 320, 224
zoffset = {FLOOR}
autoturn = 1
resetBG = 0

[Shadow]
intensity = 96
color = 0,0,0
yscale = .18
reflect = {1 if s['floor_k'] == 'water' else 0}

[Music]
bgmusic = sound/{key}.ogg
bgmvolume = 80

[BGdef]
spr = stages/{key}.sff

""" + "\n".join(bg) + "\n" + air)
    return compose(layers), pal


def compose(layers):
    """Flat preview of a stage as seen at the camera's start position."""
    out = layers[0][0][:, 40:360].copy()
    for n in (1, 2):
        part = layers[n][0][:, 120:440]
        out[part > 0] = part[part > 0]
    f = layers[3][0][:, 120:440]
    out[FLOOR - 16:] = f[:224 - (FLOOR - 16)]
    return out
