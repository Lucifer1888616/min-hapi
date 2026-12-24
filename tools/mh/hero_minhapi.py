"""Min-Hapi's own model: seven arms, Atef crown, linen, Wesekh collar and a
hand-placed face.  Shares the joint skeleton (and so hitboxes) with the roster.

Canon enforced here: exactly seven arms -- the fighting pair, two more mirrored
pairs from the torso, and one central ceremonial arm from the upper back.
"""
import numpy as np
from PIL import Image, ImageDraw
from .render import Canvas
from .rig import skeleton, d, up, Z, YAW

# 0 clear, 1 ink, 2-6 emerald, 7-9 linen, 10-12 gold, 13 lapis, 14 turquoise, 15 hair sheen
COLORS = [(255, 0, 255), (36, 0, 36), (0, 36, 36), (0, 73, 36), (0, 109, 73), (36, 146, 73), (109, 182, 109),
          (109, 109, 146), (182, 182, 182), (255, 255, 219), (146, 73, 0), (219, 146, 0), (255, 219, 73),
          (36, 73, 182), (36, 182, 182), (73, 73, 109)]
# second-player colours: deeper teal skin, carnelian ornaments
ALT = list(COLORS)
ALT[2:7] = [(0, 36, 73), (0, 73, 109), (0, 109, 146), (36, 146, 182), (109, 219, 219)]
ALT[13:15] = [(146, 0, 36), (255, 109, 73)]


class HeroPalette:
    def __init__(self, colors):
        self.colors = list(colors)
        self.ramps = {"ink": [1], "skin": [2, 3, 4, 5, 6], "face": [2, 3, 4, 5, 6], "linen": [7, 8, 9], "gold": [10, 11, 12],
                      "lapis": [13], "turq": [14], "hair": [1, 1, 15], "light": [12]}


def palette(alt=False):
    return HeroPalette(ALT if alt else COLORS)


def _n(p, k):
    q = np.floor(p / k)
    v = np.sin(q[..., 0] * 12.9898 + q[..., 1] * 78.233 + q[..., 2] * 37.719) * 43758.5453
    return (v - np.floor(v)) - 0.5


def _textures(u):
    return {
        "skin": (0.16, lambda p: 0.035 * _n(p, 1.4)),
        "face": (0.20, lambda p: 0.22 + 0.02 * _n(p, 1.4)),
        # fine vertical pleats
        "linen": (0.0, lambda p: 0.16 * np.sin(p[..., 0] * 2.1 / u + np.sin(p[..., 1] * 0.12) * 1.5) + 0.10),
        "gold": (0.8, lambda p: 0.08 * _n(p, 1.3)),
        "hair": (0.5, lambda p: 0.16 * np.sin(p[..., 0] * 2.4) - 0.18),
        "lapis": (0.0, None),
        "turq": (0.0, None),
    }


# ---------------------------------------------------------------------------
# pose handling
def adjust(J, pose, u):
    """Turn the shoulders toward the viewer; hands move with them so that
    hitboxes, which are taken from these joints, still match the art."""
    J = dict(J)
    upv = J["neck"] - J["pelvis"]
    upv = upv / (np.linalg.norm(upv) + 1e-9)
    fwd = np.array([upv[1], -upv[0], 0.0])
    for side, k in (("f", -3.5), ("b", 4.5)):
        for joint in ("sh", "el", "hand"):
            J[side + joint] = J[side + joint] + fwd * k * u
    return J


def _extra_angles(name):
    """Upper-arm and forearm angles for the two extra pairs and the ceremonial arm.

    Returns {key: (upper, fore)}; key is (pair, side) with side -1 behind, +1 ahead.
    """
    a = {("upper", -1): (-102, -156), ("upper", 1): (112, 166),
         ("lower", -1): (-62, -104), ("lower", 1): (62, 104)}
    crown = (-128, 178)
    if name.startswith(("stand", "walk", "run")):
        i = int(name[-1])
        ph = i / (8 if name.startswith("stand") else 6 if name.startswith("walk") else 4) * 6.2832
        for j, key in enumerate(a):
            u_, f_ = a[key]
            sway = 6 * np.sin(ph + (0 if key[0] == "upper" else 2.1))
            a[key] = (u_ + key[1] * sway * 0.6, f_ - key[1] * sway)
        if name.startswith("run"):
            a = {k: (v[0] - 22, v[1] - 30) for k, v in a.items()}
    elif name.endswith("guard"):
        a = {("upper", -1): (-146, 150), ("upper", 1): (138, -168), ("lower", -1): (20, 112), ("lower", 1): (72, 162)}
    elif name in ("cast0", "sev0", "counter", "hp0", "upper0"):  # gathering
        a = {("upper", -1): (-128, -188), ("upper", 1): (128, 188), ("lower", -1): (-84, -34), ("lower", 1): (84, 34)}
    elif name in ("cast1", "sev2", "rush1", "throwdown"):  # everything sent forward
        a = {("upper", -1): (-132, 150), ("upper", 1): (102, 96), ("lower", -1): (38, 92), ("lower", 1): (70, 88)}
        crown = (-140, 146)
    elif name in ("sev1", "win1", "win0", "intro1", "throwlift", "rise1"):  # full radiance
        a = {("upper", -1): (-128, -172), ("upper", 1): (128, 172), ("lower", -1): (-92, -108), ("lower", 1): (92, 108)}
    elif name == "intro0":  # palms together
        a = {("upper", -1): (-70, 176), ("upper", 1): (70, -176), ("lower", -1): (-30, 90), ("lower", 1): (44, -96)}
    elif name in ("hp1", "lp1", "upper1", "jp", "grab", "lp0"):
        a[("lower", 1)] = (80, 94)
        a[("upper", 1)] = (118, 140)
    elif name.startswith(("hit", "air", "fall", "trip", "getup")):
        a = {("upper", -1): (-92, -130), ("upper", 1): (138, 196), ("lower", -1): (-40, -70), ("lower", 1): (96, 140)}
        crown = (-112, -160)
    elif name in ("lie", "bounce"):
        a = {("upper", -1): (-24, -8), ("upper", 1): (24, 8), ("lower", -1): (-14, 0), ("lower", 1): (14, 0)}
        crown = (170, 182)
    elif name == "lose":
        a = {("upper", -1): (-54, -10), ("upper", 1): (54, 10), ("lower", -1): (-28, -4), ("lower", 1): (28, 4)}
    a["crown"] = crown
    return a


# ---------------------------------------------------------------------------
# drawing
class _Ctx:
    def __init__(self, c, u):
        self.c, self.u, self.arms, self.n = c, u, 0, 0

    def part(self):
        self.n += 1
        self.c.part = self.n
        return self.n


def _hand(x, hd, direction, z=0.0, item=None):
    c, u = x.c, x.u
    dv = direction / (np.linalg.norm(direction) + 1e-9)
    side = np.array([-dv[1], dv[0], 0.0])
    x.part()
    c.ellipsoid(hd + dv * 1.2 * u, (2.1 * u, 2.1 * u, 1.8 * u), "skin")
    for k in (-1.3, 0.0, 1.3):
        base = hd + dv * 1.8 * u + side * k * u
        c.capsule(base, base + dv * (3.4 - abs(k) * 0.5) * u + side * k * 0.45 * u, 0.85 * u, 0.55 * u, "skin")
    c.capsule(hd + dv * 0.6 * u + side * 1.8 * u, hd + dv * 2.0 * u + side * 3.2 * u, 0.8 * u, 0.55 * u, "skin")
    tip = hd + dv * 7.0 * u
    if item == "lotus":
        x.part()
        for ang in (-58, -28, 0, 28, 58):
            c.capsule(tip, tip + up(ang) * (5.4 if ang == 0 else 4.6) * u, 1.5 * u, 0.4 * u, "turq" if ang % 56 else "linen")
        c.sphere(tip, 1.6 * u, "gold")
    elif item == "water":
        x.part()
        c.sphere(tip, 3.0 * u, "turq", emit=0.4)
        c.sphere(tip + np.array([-0.9, 1.0, 2.4]) * u, 1.2 * u, "linen", emit=1)
    elif item == "sun":
        x.part()
        c.sphere(tip, 2.9 * u, "light", emit=1)
        for ang in range(0, 360, 60):
            c.capsule(tip + d(ang) * 3.4 * u, tip + d(ang) * 5.4 * u, 0.6 * u, 0.4 * u, "gold")
    elif item == "shen":
        x.part()
        ring = tip + up(0) * 0.6 * u
        for ang in range(0, 360, 24):
            c.sphere(ring + d(ang) * 3.2 * u, 0.95 * u, "gold")
        c.capsule(ring + np.array([-3.4, -3.4, 0]) * u, ring + np.array([3.4, -3.4, 0]) * u, 0.8 * u, 0.8 * u, "gold")
    elif item == "ankh":
        x.part()
        base = hd + up(0) * 1.0 * u
        c.capsule(base, base + up(0) * 8 * u, 1.1 * u, 1.1 * u, "gold")
        c.capsule(base + np.array([-3.6, 8, 0]) * u, base + np.array([3.6, 8, 0]) * u, 1.1 * u, 1.1 * u, "gold")
        loop = base + up(0) * 12.0 * u
        for ang in range(0, 360, 20):
            a = np.radians(ang)
            c.sphere(loop + np.array([np.sin(a) * 2.6, np.cos(a) * 3.6, 0]) * u, 0.95 * u, "gold")


def _arm(x, sh, el, hd, item=None, thick=1.0):
    """One whole arm; every call is counted, so the total is checkable."""
    c, u = x.c, x.u
    x.arms += 1
    x.part()
    c.sphere(sh, 3.7 * u * thick, "skin")
    mid = sh + (el - sh) * 0.45
    c.capsule(sh, mid, 3.5 * u * thick, 3.2 * u * thick, "skin")
    c.capsule(mid, el, 3.2 * u * thick, 2.3 * u * thick, "skin")
    band = sh + (el - sh) * 0.52
    c.capsule(band, sh + (el - sh) * 0.64, 3.55 * u * thick, 3.35 * u * thick, "gold")
    x.part()
    belly = el + (hd - el) * 0.3
    c.capsule(el, belly, 2.3 * u * thick, 2.7 * u * thick, "skin")
    c.capsule(belly, hd, 2.7 * u * thick, 1.5 * u * thick, "skin")
    c.capsule(el + (hd - el) * 0.72, el + (hd - el) * 0.9, 2.45 * u * thick, 2.25 * u * thick, "gold")
    c.capsule(el + (hd - el) * 0.79, el + (hd - el) * 0.83, 2.65 * u * thick, 2.55 * u * thick, "turq")
    _hand(x, hd, hd - el, item=item)


def draw(c, spec, J, pose, u=None):
    """Draw onto canvas `c`; returns drawing info (head position, part ids, arm count)."""
    name = pose.get("name", "stand0")
    u = u or spec["height"] / 100.0
    x = _Ctx(c, u)
    pel, chest, neck, hd = J["pelvis"], J["chest"], J["neck"], J["head"]
    upv = neck - pel
    upv = upv / (np.linalg.norm(upv) + 1e-9)
    fwd = np.array([upv[1], -upv[0], 0.0])
    hv = hd - neck
    hv = hv / (np.linalg.norm(hv) + 1e-9)
    hf = np.array([hv[1], -hv[0], 0.0])
    lying = name in ("lie", "bounce", "fall")
    flow = max(-3.0, min(12.0, pose["x"] + pose["lift"] * 0.5 + (6 if name.startswith(("run", "rush", "dive")) else 0)
                         + (2.5 * np.sin(int(name[-1]) / 4 * 3.14159) if name.startswith("stand") else 0)))

    def at(base, fx=0.0, uy=0.0, z=0.0):
        return base + fwd * fx * u + upv * uy * u + Z(z * u)

    def floor(p):
        q = p.copy()
        q[1] = max(q[1], 3.0 * u)
        return q

    # ---- four extra arms: two mirrored pairs, behind the torso
    ang = _extra_angles(name)
    roll = pose["roll"]
    items = {("upper", -1): "lotus", ("upper", 1): "water", ("lower", -1): "shen", ("lower", 1): "sun"}
    for (pair, side), (sy, z, ua, fa) in {("upper", -1): (1.5, -10, 16.0, 15.0), ("upper", 1): (1.5, -10, 16.0, 15.0),
                                          ("lower", -1): (-7.0, -8, 15.5, 15.0), ("lower", 1): (-7.0, -8, 15.5, 15.0)}.items():
        a0, a1 = ang[(pair, side)]
        sh = at(chest, side * 5.0, sy, z)
        el = floor(sh + d(a0 + roll) * ua * u)
        hand = floor(el + d(a1 + roll) * fa * u)
        _arm(x, sh, el, hand, items[(pair, side)], thick=0.92)

    # ---- the seventh arm, from the upper back, holding the ankh
    a0, a1 = ang["crown"]
    root = at(chest, -6.5, 4.0, -13)
    el = floor(root + d(a0 + roll) * 22 * u)
    hand = floor(el + d(a1 + roll) * 21 * u)
    _arm(x, root, el, hand, "ankh", thick=0.9)

    # ---- long straight hair, behind the body
    x.part()
    tail = at(chest, -3.0 - flow, -15.0 + flow * 0.4, -5)
    for off in (-4.2, -1.4, 1.4, 4.2):
        c.chain([hd + hf * off * u * 0.8 + hv * 2 * u + Z(-4 * u), at(neck, off * 1.15 - 1.0 - flow * 0.3, -3, -5),
                 floor(tail + fwd * off * 1.3 * u)], [3.6 * u, 3.4 * u, 1.9 * u], "hair")

    # ---- legs
    for s, z in (("b", -1), ("f", 1)):
        hip, kn, an, toe = J[s + "hip"], J[s + "knee"], J[s + "ankle"], J[s + "toe"]
        x.part()
        c.capsule(hip, kn, 4.0 * u, 2.9 * u, "skin")
        c.capsule(kn, an, 3.0 * u, 1.8 * u, "skin")
        c.capsule(an, toe, 2.3 * u, 1.6 * u, "skin")
        c.capsule(an + np.array([-1.6, -1.6, 0]) * u, toe + np.array([0, -1.4, 0]) * u, 1.0 * u, 1.0 * u, "gold")
        c.capsule(kn + (an - kn) * 0.84, kn + (an - kn) * 0.93, 2.8 * u, 2.6 * u, "gold")

    # ---- linen sheath: skirt panels and the drape between them
    ends, raised = [], []
    for s, z in (("b", -1), ("f", 1)):
        hip, kn, an = J[s + "hip"], J[s + "knee"], J[s + "ankle"]
        # a leg lifted toward the horizontal slips out of the slit: the linen stays on the thigh
        steep = (hip[1] - kn[1]) / (np.linalg.norm(kn - hip) + 1e-9)
        up_leg = not lying and steep < 0.55 and an[1] > 12 * u
        raised.append(up_leg)
        thigh, low = hip + (kn - hip) * 0.55, kn + (an - kn) * 0.72
        if up_leg:
            thigh, low = hip + (kn - hip) * 0.3, hip + (kn - hip) * 0.62
        ends.append((hip, thigh, low))
    x.part()
    for hip, thigh, low in ends:
        c.chain([at(pel, 0, 1), thigh, thigh + (low - thigh) * 0.5, low],
                [7.0 * u, 6.0 * u, 5.0 * u, 4.6 * u], "linen")
    for t in () if any(raised) else (0.2, 0.45, 0.7, 0.92):
        p0 = ends[0][1] + (ends[0][2] - ends[0][1]) * t
        p1 = ends[1][1] + (ends[1][2] - ends[1][1]) * t
        c.capsule(p0, p1, 4.4 * u, 4.4 * u, "linen")
    if not any(raised):
        c.capsule(ends[0][1], ends[1][1], 5.0 * u, 5.0 * u, "linen")
    x.part()
    for _, thigh, low in ends:  # golden hem
        side = low - thigh
        side = side / (np.linalg.norm(side) + 1e-9)
        across = np.array([-side[1], side[0], 0.0])
        c.capsule(low - across * 3.8 * u + Z(2 * u), low + across * 3.8 * u + Z(2 * u), 1.3 * u, 1.3 * u, "gold")

    # ---- torso: a narrow-waisted, front-facing hourglass
    x.part()
    hips, waist, bust = at(pel, 0, 1.5, 1), at(pel, 0, 10.5, 1), at(chest, 0, -0.5, 1)
    c.ellipsoid(hips, (8.0 * u, 6.2 * u, 6.0 * u), "linen")
    c.capsule(at(pel, 0, 5, 1), waist, 6.0 * u, 4.4 * u, "linen")
    c.capsule(waist, bust, 4.4 * u, 6.2 * u, "linen")
    for side in (-1, 1):
        c.ellipsoid(at(bust, side * 3.3, 0.2, 4.0), (3.5 * u, 3.3 * u, 3.6 * u), "linen")
    c.capsule(at(bust, -5.6, 2.6, 2), at(bust, 5.6, 2.6, 2), 2.6 * u, 2.6 * u, "linen")
    x.part()  # bare shoulders
    c.capsule(at(chest, -6.6, 6.2, 0), at(chest, 6.6, 6.2, 0), 3.7 * u, 3.7 * u, "skin")
    c.capsule(at(chest, 0, 4.0, 0), at(neck, 0, -1.0, 0), 5.4 * u, 3.0 * u, "skin")

    # ---- sash and apron
    x.part()
    c.capsule(at(waist, -4.6, -0.6, 4.5), at(waist, 4.6, -0.6, 4.5), 1.9 * u, 1.9 * u, "gold")
    c.sphere(at(waist, 0.6, -0.6, 7), 2.0 * u, "turq")
    x.part()
    knee_mid = (J["fknee"] + J["bknee"]) / 2
    apron_top = at(waist, 0.8, -2.0, 8)
    apron_end = apron_top + (knee_mid - apron_top) * 0.92 + Z(9 * u - (apron_top + (knee_mid - apron_top) * 0.92)[2])
    if not lying:
        for k in range(7):
            p0 = apron_top + (apron_end - apron_top) * (k / 7)
            p1 = apron_top + (apron_end - apron_top) * ((k + 0.82) / 7)
            c.capsule(p0, p1, (2.3 + k * 0.12) * u, (2.4 + k * 0.12) * u, "gold" if k % 2 == 0 else "lapis")

    # ---- Wesekh collar: concentric bands
    x.part()
    centre = at(neck, 0.3, 0.2, 0)
    for r, mat in ((3.6, "gold"), (5.2, "turq"), (6.8, "gold"), (8.4, "lapis"), (10.0, "gold")):
        for t in np.linspace(-1.42, 1.42, 30):
            p = centre + fwd * np.sin(t) * r * 0.98 * u - upv * np.cos(t) * r * 0.80 * u + Z((10.5 - r * 0.1) * u * np.cos(t * 0.6))
            c.sphere(p, 0.95 * u, mat)

    # ---- neck and head
    x.part()
    c.capsule(at(neck, 0, -1), hd - hv * 3.0 * u, 2.5 * u, 2.3 * u, "skin")
    head_part = x.part()
    hu = 1.16 * u  # everything on the head is measured in this unit
    c.ellipsoid(hd + Z(3 * hu), (6.0 * hu, 6.9 * hu, 6.0 * hu), "face")
    c.capsule(hd + hf * 0.8 * hu - hv * 3.0 * hu + Z(3 * hu), hd + hf * 2.6 * hu - hv * 5.0 * hu + Z(3 * hu), 3.6 * hu, 2.0 * hu, "face")
    c.capsule(hd + hf * 4.8 * hu + Z(4 * hu), hd + hf * 5.7 * hu - hv * 1.6 * hu + Z(4 * hu), 0.6 * hu, 0.75 * hu, "face")

    # ---- hair framing the face
    x.part()
    c.ellipsoid(hd + hv * 4.4 * hu - hf * 1.0 * hu + Z(3.5 * hu), (6.5 * hu, 3.7 * hu, 6.6 * hu), "hair")
    c.ellipsoid(hd - hf * 5.0 * hu - hv * 0.6 * hu + Z(2 * hu), (3.2 * hu, 6.6 * hu, 6.0 * hu), "hair")
    x.part()
    c.chain([hd - hf * 5.4 * hu + hv * 2 * hu + Z(6 * hu), at(neck, -6.0 - flow * 0.3, -1, 9), at(chest, -7.4 - flow * 0.5, -5, 9)],
            [2.6 * hu, 2.3 * hu, 1.0 * hu], "hair")
    c.chain([hd + hf * 3.6 * hu + hv * 3 * hu, at(neck, 7.0, -0.5, -2), at(chest, 7.8, -4, -2)],
            [1.7 * hu, 2.0 * hu, 0.9 * hu], "hair")

    # ---- Atef crown
    def crown(fx, uy, z=3.0):
        return hd + hf * fx * hu + hv * uy * hu + Z(z * hu)

    x.part()  # tall ostrich plumes, banded
    for side in (-1, 1):
        pts = [crown(side * 4.4, 7.0, 1), crown(side * 7.0, 13.0, 1), crown(side * 7.4, 19.0, 1), crown(side * 5.4, 24.5, 1)]
        radii = [1.7, 2.5, 2.7, 1.1]
        for k in range(9):
            def point(t):
                i = min(2, int(t * 3))
                f = t * 3 - i
                return pts[i] + (pts[i + 1] - pts[i]) * f, radii[i] + (radii[i + 1] - radii[i]) * f
            (p0, r0), (p1, r1) = point(k / 9), point((k + 1) / 9)
            c.capsule(p0, p1, r0 * hu, r1 * hu, "turq" if k % 3 == 1 else "gold")
    x.part()  # white central crown with its bulb
    c.chain([crown(0, 6.0), crown(-0.2, 12.0), crown(-0.6, 18.0), crown(-0.8, 21.0)],
            [4.8 * hu, 4.2 * hu, 2.6 * hu, 1.9 * hu], "linen")
    c.sphere(crown(-0.8, 22.6), 2.7 * hu, "linen")
    c.sphere(crown(-0.8, 25.8), 1.2 * hu, "gold")
    x.part()  # ram horns, spread level
    for side in (-1, 1):
        c.chain([crown(side * 2.0, 6.6, 7), crown(side * 6.5, 7.8, 7), crown(side * 10.0, 6.2, 6), crown(side * 13.0, 8.6, 5)],
                [1.6 * hu, 1.45 * hu, 1.2 * hu, 0.6 * hu], "gold")
    x.part()  # circlet, sun disc and uraeus
    c.capsule(crown(-4.8, 5.6, 7), crown(4.8, 5.6, 7), 1.3 * hu, 1.3 * hu, "gold")
    c.sphere(crown(0.4, 9.6, 9), 2.5 * hu, "light", emit=1)
    c.sphere(crown(1.4, 5.8, 10), 1.1 * hu, "turq")

    # ---- the fighting pair, in front
    for s, z in (("b", -2.0), ("f", 3.0)):
        sh, el, hand = J[s + "sh"] + Z(z * u), J[s + "el"] + Z(z * u * 1.4), J[s + "hand"] + Z(z * u * 1.8)
        _arm(x, sh, el, hand, thick=1.04)

    fx = pose.get("fx")
    x.part()
    if fx in ("charge", "charge2"):
        mid = (J["fhand"] + J["bhand"]) / 2 + np.array([0, 5 * u, 0])
        c.sphere(mid + Z(18 * u), (3.5 if fx == "charge" else 6) * u, "turq", emit=1)
        c.sphere(mid + Z(24 * u), (1.6 if fx == "charge" else 3) * u, "linen", emit=1)
    elif fx == "burst":
        mid = J["fhand"] + np.array([10 * u, 0, 16 * u])
        for a in range(0, 360, 45):
            c.capsule(mid, mid + d(a) * 15 * u, 2.0 * u, 0.5 * u, "turq", emit=1)
        c.sphere(mid, 6 * u, "linen", emit=1)

    return dict(head=hd, up=hv, head_part=head_part, arms=x.arms)


# ---------------------------------------------------------------------------
# face: placed by hand, because shading cannot resolve an eye three pixels wide
_FACE = [
    ".kkkk...kkk.",
    "k...........",
    ".kkkk...kkk.",
    "kEEek..kEEk.",
    "kkkkk...kk..",
    "......hh....",
    "......hd....",
    ".....dDD....",
    "............",
    "....cccc....",
    "....llll....",
    ".....cc.....",
]
_KEY = {"k": 1, "E": 12, "e": 9, "h": 6, "d": 3, "D": 2, "l": 11, "c": 10}


def _stamp_face(img, canvas, info):
    hx, hy = canvas._tf(info["head"])[:2]
    col = canvas.ax + float(hx) - canvas.crop[0]
    row = canvas.ay - float(hy) - canvas.crop[1]
    grid = np.array([[_KEY.get(ch, 0) for ch in r] for r in _FACE], np.uint8)
    up_x, up_y = info["up"][0], info["up"][1]
    off = np.array([0.6, 0.8])  # features sit forward of and just below centre
    if abs(up_x) > abs(up_y):  # head on its side
        grid = np.rot90(grid, 1 if up_x < 0 else -1)
        off = np.array([0.8, -0.6]) if up_x < 0 else np.array([-0.8, 0.6])
    h, w = grid.shape
    x0, y0 = int(round(col + off[0] - w / 2)), int(round(row + off[1] - h / 2))
    part = canvas.last_part[canvas.crop[1]:canvas.crop[1] + img.shape[0], canvas.crop[0]:canvas.crop[0] + img.shape[1]]
    for j in range(h):
        for i in range(w):
            y, x = y0 + j, x0 + i
            if grid[j, i] and 0 <= y < img.shape[0] and 0 <= x < img.shape[1] and part[y, x] == info["head_part"]:
                img[y, x] = grid[j, i]
    return img


def render_pose(spec, pose, pal):
    u = spec["height"] / 100.0
    c = Canvas(240, 230, 120, 206, yaw=YAW, ss=3)
    J = adjust(skeleton(spec, pose), pose, u)
    info = draw(c, spec, J, pose)
    img, ax, ay = c.resolve(pal, _textures(u), grain=0.012, seams=True)
    img = _stamp_face(img, c, info)
    boxes = {}
    for k, v in J.items():
        w = c._tf(v)
        boxes[k] = (float(w[0]), float(-w[1]))
    boxes["_arms"] = info["arms"]
    return img, ax, ay, boxes


def _big_face(img, col, row, s):
    """Portrait face: drawn as shapes at `s` pixels per world unit."""
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)

    def P(*pts):
        return [(col + px * s, row + py * s) for px, py in pts]

    for cx, w in ((-0.9, 1.9), (4.0, 1.35)):  # near and far eye
        dr.line(P((cx - w * 1.05, -2.6), (cx, -3.15), (cx + w, -2.6)), fill=1, width=max(1, int(s * 0.55)))
        dr.polygon(P((cx - w, -0.9), (cx - w * 0.3, -1.75), (cx + w * 0.5, -1.65), (cx + w, -0.8),
                     (cx + w * 0.2, -0.05), (cx - w * 0.5, -0.15)), fill=9, outline=1)
        dr.ellipse(P((cx - 0.75, -1.65), (cx + 0.95, -0.15)), fill=12)
        dr.ellipse(P((cx - 0.02, -1.15), (cx + 0.38, -0.65)), fill=1)
        dr.line(P((cx - w * 1.1, -0.9), (cx - w * 0.3, -1.85), (cx + w * 0.55, -1.75), (cx + w * 1.05, -0.8)),
                fill=1, width=max(1, int(s * 0.5)))
    dr.line(P((-2.7, -0.9), (-5.4, -1.7)), fill=1, width=max(1, int(s * 0.8)))   # kohl wing
    dr.line(P((-2.6, -0.25), (-4.4, -0.45)), fill=1, width=max(1, int(s * 0.35)))
    dr.line(P((2.2, -1.2), (2.9, 1.0), (3.7, 1.9)), fill=6, width=max(1, int(s * 0.45)))
    dr.line(P((2.3, 2.3), (3.6, 2.4)), fill=2, width=max(1, int(s * 0.45)))
    dr.polygon(P((0.5, 3.9), (1.7, 3.35), (2.3, 3.7), (3.0, 3.4), (3.9, 3.9), (2.2, 4.05)), fill=10)
    dr.polygon(P((0.7, 4.05), (2.2, 4.15), (3.7, 4.05), (2.9, 4.9), (1.6, 4.9)), fill=11)
    dr.line(P((0.5, 3.95), (2.2, 4.1), (3.9, 3.95)), fill=1, width=1)
    return np.array(im)


def portraits(spec, pal):
    """Returns (28x28 face, 100x120 bust)."""
    from .poses import P
    scale = 1.7
    big = dict(spec, height=spec["height"] * scale)
    pose = dict(P(lean=0, head=0, fa=(-26, 34), ba=(40, 126), fl=(8, 0), bl=(-8, -10)), name="intro1x")
    u = big["height"] / 100.0
    c = Canvas(520, 560, 260, 520, yaw=YAW + 8, ss=2)
    J = adjust(skeleton(big, pose), pose, u)
    info = draw(c, big, J, pose)
    img, ax, ay = c.resolve(pal, _textures(u), grain=0.012, seams=True)
    hx, hy = c._tf(info["head"])[:2]
    col, row = c.ax + float(hx) - c.crop[0], c.ay - float(hy) - c.crop[1]
    img = _big_face(img, col + 0.4 * u, row + 0.3 * u, u)

    def crop(src, w, h, cx, top):
        out = np.zeros((h, w), np.uint8)
        x0, y0 = int(round(cx)) - w // 2, int(round(top))
        sx0, sy0 = max(0, x0), max(0, y0)
        sx1, sy1 = min(src.shape[1], x0 + w), min(src.shape[0], y0 + h)
        out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = src[sy0:sy1, sx0:sx1]
        return out

    large = crop(img, 100, 120, col, row - 70)
    from .poses import POSES
    sprite, sax, say, boxes = render_pose(spec, spec.get("poses", {}).get("stand0", POSES["stand0"][2]), pal)
    small = crop(sprite, 28, 28, sax + boxes["head"][0] + 1, say + boxes["head"][1] - 15)
    return small, large
