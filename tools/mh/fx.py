"""Effect sprites (sparks, blood, projectiles, pillars) drawn procedurally."""
import numpy as np
from .palette import snap

# 0 clear, 1 ink, 2-5 white->deep gold, 6-8 reds, 9-11 cyan->blue, 12-13 violet, 14-15 green
EFFECT_PALETTE = [snap(c) for c in [
    (255, 0, 255), (20, 10, 20), (255, 255, 255), (255, 255, 146), (255, 182, 36), (219, 73, 0),
    (255, 36, 36), (182, 0, 0), (109, 0, 0), (182, 255, 255), (36, 182, 255), (36, 73, 219),
    (219, 109, 255), (109, 36, 182), (146, 255, 146), (0, 146, 73)]]

RAMPS = {"gold": (2, 3, 4, 5), "blood": (6, 6, 7, 8), "water": (2, 9, 10, 11),
         "violet": (2, 12, 13, 13), "green": (2, 14, 15, 15), "red": (3, 6, 7, 8)}


def _paint(v, ramp):
    out = np.zeros(v.shape, np.uint8)
    for lvl, idx in zip((0.72, 0.52, 0.34, 0.18), ramp):
        out[(v >= lvl) & (out == 0)] = idx
    return out


def _grid(w, h, cx, cy):
    y, x = np.mgrid[0:h, 0:w]
    return x - cx + 0.5, y - cy + 0.5


def _turb(x, y, seed, scale=4.0):
    r = np.random.default_rng(seed)
    v = np.zeros_like(x, float)
    for k in range(3):
        a, b, p = r.uniform(0.6, 1.4), r.uniform(0.6, 1.4), r.uniform(0, 6.28)
        v += np.sin(x * a / scale * (k + 1) + p) * np.cos(y * b / scale * (k + 1) - p) / (k + 1)
    return v / 1.8


def burst(size, t, ramp, seed):
    x, y = _grid(size, size, size / 2, size / 2)
    r = np.hypot(x, y) / (size / 2)
    a = np.arctan2(y, x)
    spikes = 0.62 + 0.38 * np.abs(np.sin(a * 4 + seed))
    ring = 1.0 - np.abs(r - t * 0.7 * spikes) * 3.2
    core = (1 - r / max(0.05, (1 - t))) * (1 - t)
    return _paint(np.maximum(ring * (1.15 - t), core * 1.3), RAMPS[ramp])


def splatter(t, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros((48, 56), np.uint8)
    for i in range(26):
        ang = rng.uniform(-2.9, -0.25)
        sp = rng.uniform(8, 30)
        px = 28 - np.cos(ang) * sp * t
        py = 26 + np.sin(ang) * sp * t + 24 * t * t
        r = int(rng.integers(1, 3))
        x0, y0 = int(px), int(py)
        if 0 <= x0 < 56 - r and 0 <= y0 < 48 - r:
            out[y0:y0 + r, x0:x0 + r] = 6 + int(rng.integers(0, 3))
    return out


def orb(t, ramp, seed, rx=11, ry=9):
    x, y = _grid(46, 30, 32, 15)
    d = np.hypot(x / rx, y / ry)
    v = 1.25 - d + 0.35 * _turb(x + t * 9, y, seed)
    tail = (1 - np.abs(y) / (ry * 0.8)) * np.clip(1 + x / 30, 0, 1) * (x < 0) * (0.55 + 0.4 * _turb(x * 2 + t * 14, y * 2, seed + 1, 3))
    return _paint(np.maximum(v, tail), RAMPS[ramp])


def crest(t, ramp, seed):
    x, y = _grid(40, 36, 20, 36)
    h = 26 * np.exp(-((x - 4) / 11.0) ** 2) + 5 * _turb(x + t * 11, x * 0, seed, 3)
    v = np.where(-y < h, 0.3 + 0.65 * (1 + y / np.maximum(h, 1)) + 0.2 * _turb(x, y + t * 13, seed), 0)
    return _paint(v, RAMPS[ramp])


def pillar(t, ramp, seed, strength):
    x, y = _grid(40, 190, 20, 190)
    w = 13 * strength
    v = 1 - (np.abs(x + 2.5 * _turb(y * 0.3, y + t * 40, seed, 9)) / max(w, 0.5))
    v = v + 0.3 * _turb(x * 2, y + t * 60, seed + 3)
    base = 1 - np.hypot(x / 19, y / 9)
    return _paint(np.maximum(v * min(1, strength * 1.4), base * 1.6), RAMPS[ramp])


def effects(f):
    """Return (sprites, air_actions) for a fighter."""
    spec = f["spec"]
    r, g, b = spec["colors"].get("eye", (255, 219, 73))
    if r > 200 and g > 150 and b < 160:
        ramp = "gold"
    elif b >= r and b >= g:
        ramp = "water" if g > 100 else "violet"
    elif g > r:
        ramp = "green"
    elif r > 150 and b > 150:
        ramp = "violet" if g < 150 else "water"
    else:
        ramp = "red"
    if f["key"] in ("asethara", "minhapi"):
        ramp = "water"
    seed = sum(map(ord, f["key"]))
    S, A = [], []

    def action(n, items):
        A.append("[Begin Action %d]\n" % n + "\n".join(items) + "\n")

    for i, t in enumerate((0.1, 0.4, 0.65, 0.9)):
        S.append((7000, i, burst(40, t, "gold", 1), 20, 20))
        S.append((7010, i, burst(32, t, "water", 2), 16, 16))
        S.append((7003, i, burst(56, t, ramp, 3), 28, 28))
    action(7000, ["7000,%d, 0,0, 3, , A" % i for i in range(4)])
    action(7001, ["7010,%d, 0,0, 3, , A" % i for i in range(4)])
    action(7010, ["7010,%d, 0,0, 3" % i for i in range(4)])
    action(7003, ["7003,%d, 0,0, 4, , A" % i for i in range(4)] * 2)
    for i in range(5):
        S.append((7002, i, splatter((i + 1) / 5, seed), 28, 26))
    action(7002, ["7002,%d, 0,0, 4" % i for i in range(5)])
    for i in range(6):
        S.append((7004, i, pillar(i / 6, "water" if f["sev"] else ramp, seed, min(1.0, 0.35 + i * 0.2)), 20, 186))
    action(7004, ["7004,%d, 0,0, 5, , A" % i for i in (0, 1, 2)] + ["7004,%d, 0,0, 4, , A" % i for i in (3, 4, 5)] * 5)

    for idx, (cmd, kind, name, p) in enumerate(f["specials"]):
        n = 7100 + idx
        if kind == "proj":
            for i in range(4):
                S.append((n, i, orb(i, ramp, seed + idx), 32, 15))
            action(n, ["Clsn1: 1\n Clsn1[0] = -12,-9,12,9\n%d,%d, 0,0, 3" % (n, i) for i in range(4)])
        elif kind == "wave":
            for i in range(4):
                S.append((n, i, crest(i, ramp, seed + idx), 20, 35))
            action(n, ["Clsn1: 1\n Clsn1[0] = -14,-24,14,0\n%d,%d, 0,0, 4" % (n, i) for i in range(4)])
        elif kind == "sky":
            for i, s in enumerate((0.12, 0.2, 1.0, 1.0, 0.7, 0.3)):
                S.append((n, i, pillar(i / 6, ramp, seed + idx, s), 20, 186))
            frames = ["%d,0, 0,0, 10, , A" % n, "%d,1, 0,0, 12, , A" % n]
            frames += ["Clsn1: 1\n Clsn1[0] = -13,-150,13,0\n%d,%d, 0,0, 5, , A" % (n, i) for i in (2, 3)]
            frames += ["%d,%d, 0,0, 8, , A" % (n, i) for i in (4, 5)]
            action(n, frames)
    return S, A
