"""Genesis-style palettes: 9-bit colour, 15 colours + transparent per fighter."""
import numpy as np

LEVELS = (0, 36, 73, 109, 146, 182, 219, 255)  # 3 bits per channel


def snap(rgb):
    return tuple(min(LEVELS, key=lambda l: abs(l - c)) for c in rgb)


def ramp(base, n):
    """Shadow-to-light ramp with cool shadows and warm highlights."""
    base = np.array(base, float)
    if n == 1:
        return [snap(base)]
    out = []
    for i in range(n):
        t = i / (n - 1)
        k = 0.30 + t * 0.95
        tint = np.array([-14, -8, 18]) * (1 - t) + np.array([22, 14, -6]) * t
        out.append(snap(np.clip(base * k + tint, 0, 255)))
    # 3-bit snapping can merge steps; force them apart so shading survives
    for i in range(1, n):
        if out[i] == out[i - 1]:
            out[i] = tuple(LEVELS[min(7, LEVELS.index(v) + 1)] for v in out[i])
    return out


BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


class Palette:
    """materials: dict name -> (base_rgb, steps). Index 0 is transparent."""

    def __init__(self, materials, order=None):
        self.colors = [(255, 0, 255)]
        self.ramps = {}
        for name in order or list(materials):
            base, n = materials[name]
            start = len(self.colors)
            self.colors += ramp(base, n)
            self.ramps[name] = (start, n)
        if len(self.colors) > 16:
            raise ValueError("palette needs %d colours, limit 16" % len(self.colors))
        self.colors += [(0, 0, 0)] * (16 - len(self.colors))
