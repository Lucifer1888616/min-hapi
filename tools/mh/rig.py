"""Builds a fighter's skeleton for a pose and draws it on a Canvas."""
import numpy as np
from .render import Canvas
from .palette import Palette

YAW = -28.0


def d(a):
    r = np.radians(a)
    return np.array([np.sin(r), -np.cos(r), 0.0])


def up(a):
    r = np.radians(a)
    return np.array([np.sin(r), np.cos(r), 0.0])


def Z(z):
    return np.array([0.0, 0.0, z])


def skeleton(spec, pose):
    h = spec.get("height", 100.0)
    b = spec.get("bulk", 1.0)
    legs = spec.get("legs", 1.0)
    thigh, shin = 0.235 * h * legs, 0.235 * h * legs
    torso = 0.275 * h
    uarm, farm = 0.165 * h, 0.155 * h
    hip_z, sh_z = 0.040 * h * b, 0.085 * h * b
    J = {}
    pel = np.array([0.0, 0.0, 0.0])
    J["pelvis"] = pel
    chest = pel + up(pose["lean"]) * torso * 0.68
    neck = pel + up(pose["lean"]) * torso
    J["chest"], J["neck"] = chest, neck
    J["head"] = neck + up(pose["lean"] + pose["head"]) * 0.082 * h
    for side, sz, arm, leg in (("f", 1, pose["fa"], pose["fl"]), ("b", -1, pose["ba"], pose["bl"])):
        sh = neck - up(pose["lean"]) * 0.035 * h + Z(sz * sh_z)
        el = sh + d(arm[0]) * uarm
        J[side + "sh"], J[side + "el"] = sh, el
        J[side + "hand"] = el + d(arm[1]) * farm
        hip = pel + Z(sz * hip_z)
        kn = hip + d(leg[0]) * thigh
        an = kn + d(leg[1]) * shin
        J[side + "hip"], J[side + "knee"], J[side + "ankle"] = hip, kn, an
        J[side + "toe"] = an + np.array([0.075 * h, -0.012 * h, 0])
    # whole-body roll (falling, lying): positive tips backwards
    if pose["roll"]:
        r = np.radians(pose["roll"])
        M = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
        J = {k: M @ v for k, v in J.items()}
    low = min(v[1] for k, v in J.items() if k.endswith(("ankle", "toe", "knee", "hand", "head", "pelvis")))
    clearance = 0.030 * h * b if not pose["roll"] else 0.07 * h * b
    shift = np.array([pose["x"] * h / 100.0, -low + clearance + pose["lift"] * h / 100.0, 0])
    if pose["roll"]:
        shift[0] -= (J["head"][0] + J["ankle" if "ankle" in J else "fankle"][0]) / 2
    return {k: v + shift for k, v in J.items()}


# ---------------------------------------------------------------------------
# drawing
def _limb(c, a, b_, r0, r1, mat, belly=0.18):
    mid = a + (b_ - a) * 0.4
    c.capsule(a, mid, r0, max(r0, r1) * (1 + belly), mat)
    c.capsule(mid, b_, max(r0, r1) * (1 + belly), r1, mat)


def draw(c, spec, J, pose):
    c.arms = 0  # counted so tests can hold seven-armed fighters to seven
    h = spec.get("height", 100.0)
    b = spec.get("bulk", 1.0)
    u = h / 100.0
    kind = spec.get("body", "human")
    skin = "skin"
    outfit = spec.get("outfit", "kilt")
    lean = pose["lean"] + pose["roll"] * -1
    upv = J["neck"] - J["pelvis"]
    upv = upv / (np.linalg.norm(upv) + 1e-9)
    fwd = np.array([upv[1], -upv[0], 0.0])

    def limb_mats(side):
        leg = {"pants": "cloth", "armor": "cloth", "robe": skin, "kilt": skin, "bare": skin}[outfit]
        sleeve = skin
        if spec.get("sleeves"):
            sleeve = "cloth"
        if kind == "machine":
            leg = sleeve = skin
        return leg, sleeve

    leg_m, arm_m = limb_mats("f")

    # back-of-body features
    if spec.get("wings"):
        for s, z in ((-1, -9), (1, -12)):
            root = J["chest"] + Z(z * u) - fwd * 4 * u
            ang = 200 + s * 14 + pose["lean"]
            tip = root + d(-150 if s < 0 else -112) * 36 * u
            elbow = root + d(-128) * 24 * u
            c.chain([root, elbow, tip], [3 * u, 2.6 * u, 1 * u], "accent")
            for i in range(6):
                t = i / 5
                base = root + (elbow - root) * t * 2 if t < 0.5 else elbow + (tip - elbow) * (t - 0.5) * 2
                c.capsule(base, base + d(-34 - i * 7) * (24 - i * 2) * u, 3.0 * u, 0.7 * u, "accent")
    if spec.get("cape"):
        top = J["neck"] - fwd * 3 * u
        for z in (-7, 0, 7):
            mid = J["pelvis"] - fwd * (9 + pose["lift"] * 0.4) * u + Z(z * u * b)
            end = np.array([mid[0] - (6 + pose["lift"] * 0.6) * u, max(4 * u, mid[1] - 30 * u), mid[2]])
            c.chain([top + Z(z * u * 0.7), mid, end], [3 * u, 4.6 * u, 3.4 * u], "accent")
    if spec.get("hair") == "long":
        for z in (-4, 0, 4):
            top = J["head"] + np.array([-2.0 * u, 3 * u, z * u])
            low = J["chest"] - fwd * 6 * u + Z(z * u * 1.2) - upv * 6 * u
            c.chain([top, J["neck"] - fwd * 5 * u + Z(z * u), low], [4.2 * u, 4.2 * u, 2.0 * u], "hair")
    if spec.get("tail"):
        p = J["pelvis"] - fwd * 3 * u
        pts = [p, p + np.array([-12, -9, 0]) * u, p + np.array([-24, -16, 0]) * u,
               p + np.array([-35, -10, 0]) * u]
        for q in pts:
            q[1] = max(q[1], 3 * u)
        c.chain(pts, [5.5 * u * b, 4 * u * b, 2.6 * u, 1 * u], skin)

    # seven arms: three extra mirrored limbs behind plus one ceremonial arm above
    if spec.get("arms", 2) == 7:
        breathe = (pose["fa"][0] - 30) * 0.5
        uarm, farm = 0.155 * h, 0.14 * h
        for base_y, a0, a1, z in ((0.0, -96, -140, -8), (-5.0, -62, -18, -9), (-9.0, 118, 168, -10)):
            for mirror, zz in ((1, z), (-0.55, -z * 0.4)):
                sh = J["chest"] + upv * base_y * u + Z(zz * u)
                el = sh + d(a0 * mirror + breathe) * uarm
                hd = el + d(a1 * mirror + breathe) * farm
                if mirror != 1 and base_y != -9.0:
                    continue
                c.arms += 1
                _limb(c, sh, el, 2.7 * u, 2.2 * u, skin)
                _limb(c, el, hd, 2.2 * u, 1.5 * u, skin)
                c.sphere(hd, 2.4 * u, skin)
                c.capsule(el + (hd - el) * 0.72, el + (hd - el) * 0.9, 2.3 * u, 2.3 * u, "gold")
        top = J["neck"] - fwd * 7 * u + upv * 2 * u
        el = top + np.array([-7, 17, 0]) * u
        hd = el + np.array([7, 12, 0]) * u
        c.arms += 1
        _limb(c, top, el, 2.6 * u, 2.0 * u, skin)
        _limb(c, el, hd, 2.0 * u, 1.5 * u, skin)
        c.sphere(hd, 2.4 * u, skin)
        c.sphere(hd + np.array([0, 5, 0]) * u, 3.0 * u, "accent", emit=1)

    def leg(s):
        hip, kn, an, toe = J[s + "hip"], J[s + "knee"], J[s + "ankle"], J[s + "toe"]
        if kind == "mantid":
            back = kn - fwd * 3 * u
            _limb(c, hip, kn, 4.0 * u * b, 2.4 * u * b, skin)
            _limb(c, kn, an, 2.2 * u * b, 1.4 * u * b, skin)
            c.sphere(back, 2.6 * u, "accent")
        else:
            _limb(c, hip, kn, 6.0 * u * b, 4.0 * u * b, leg_m, 0.10)
            _limb(c, kn, an, 4.1 * u * b, 2.5 * u * b, leg_m, 0.16)
        foot = "metal" if outfit in ("armor", "pants") else skin
        c.capsule(an, toe, 2.9 * u * b, 2.0 * u * b, foot)
        if outfit in ("armor", "pants") or kind == "machine":
            c.capsule(kn + (an - kn) * 0.45, an, 3.9 * u * b, 3.3 * u * b, "metal")
            c.sphere(kn, 3.6 * u * b, "metal")
        else:
            c.capsule(kn + (an - kn) * 0.82, kn + (an - kn) * 0.93, 3.2 * u * b, 3.2 * u * b, "gold")

    def arm(s):
        sh, el, hd = J[s + "sh"], J[s + "el"], J[s + "hand"]
        c.arms += 1
        if kind == "mantid":
            _limb(c, sh, el, 3.2 * u * b, 2.0 * u * b, skin)
            _limb(c, el, hd, 2.6 * u * b, 1.2 * u * b, skin)
            dv = (hd - el) / (np.linalg.norm(hd - el) + 1e-9)
            c.capsule(hd, hd + dv * 9 * u + np.array([0, -5 * u, 0]), 1.8 * u, 0.5 * u, "accent")
            return
        c.sphere(sh, 4.9 * u * b, "metal" if outfit == "armor" else arm_m)
        _limb(c, sh, el, 4.3 * u * b, 3.0 * u * b, arm_m)
        _limb(c, el, hd, 3.1 * u * b, 2.0 * u * b, arm_m)
        c.capsule(el + (hd - el) * 0.55, el + (hd - el) * 0.88, 3.2 * u * b, 2.7 * u * b,
                  "gold" if outfit != "armor" else "metal")
        c.sphere(hd, 3.0 * u * b, "metal" if kind == "machine" else skin)
        if kind == "reptile":
            for k in (-1.5, 1.5):
                c.capsule(hd, hd + np.array([3.6, k, 0]) * u, 1.0 * u, 0.4 * u, "accent")

    def weapon():
        w = spec.get("weapon")
        if not w:
            return
        el, hd = J["fel"], J["fhand"]
        dv = (hd - el) / (np.linalg.norm(hd - el) + 1e-9)
        perp = np.array([-dv[1], dv[0], 0.0])
        if perp[1] < 0:
            perp = -perp
        if w == "sword":
            aim = perp * 0.85 + dv * 0.5
            c.capsule(hd, hd + aim * 33 * u, 1.9 * u, 0.6 * u, "metal")
            c.capsule(hd + aim * 4 * u - dv * 4 * u, hd + aim * 4 * u + dv * 4 * u, 1.2 * u, 1.2 * u, "gold")
        elif w == "khopesh":
            a = hd + perp * 13 * u
            m = a + perp * 9 * u + dv * 8 * u
            c.chain([hd, a, m, a + perp * 17 * u + dv * 2 * u], [1.3 * u, 1.6 * u, 2.2 * u, 0.6 * u], "gold")
        elif w in ("staff", "spear"):
            top = hd + perp * 34 * u
            c.capsule(hd - perp * 24 * u, top, 1.4 * u, 1.4 * u, "gold" if w == "staff" else "cloth")
            if w == "spear":
                c.capsule(top, top + perp * 11 * u, 2.8 * u, 0.4 * u, "metal")
            else:
                c.sphere(top + perp * 3 * u, 3.6 * u, "accent", emit=1)

    leg("b")
    arm("b")

    # torso
    pel, chest, neck = J["pelvis"], J["chest"], J["neck"]
    waist = pel + (chest - pel) * 0.45
    torso_m = {"robe": "cloth", "armor": "metal", "pants": skin, "kilt": skin, "bare": skin}[outfit]
    if kind == "machine":
        torso_m = "metal"
    if kind == "mantid":
        c.chain([pel - fwd * 9 * u - upv * 4 * u, pel, waist], [6.5 * u * b, 4 * u, 3 * u], skin)
        c.chain([waist, chest, neck], [3 * u, 6.2 * u * b, 2.4 * u], skin)
        c.ellipsoid(chest + fwd * 2 * u + Z(4 * u), (5 * u, 7 * u, 4 * u), "accent")
    else:
        for z in (-3.2, 3.2):
            zz = Z(z * u * b)
            c.chain([pel + zz * 0.7, waist + zz * 0.6, chest + zz], [6.0 * u * b, 4.9 * u * b, 7.0 * u * b], torso_m)
        c.capsule(chest + Z(0), neck - upv * 2 * u, 7.0 * u * b, 4.0 * u * b, torso_m)
        c.capsule(chest + Z(-7 * u * b) + upv * 3 * u, chest + Z(7 * u * b) + upv * 3 * u, 4.6 * u * b, 4.6 * u * b, torso_m)
        if spec.get("female") or spec.get("arms") == 7:
            for z in (-4, 4):
                c.sphere(chest + fwd * 4.6 * u + Z(z * u) - upv * 1.0 * u, 3.3 * u, "cloth")
            c.capsule(chest + fwd * 2 * u - upv * 2 * u + Z(-6 * u), chest + fwd * 2 * u - upv * 2 * u + Z(6 * u),
                      5.0 * u, 5.0 * u, "cloth")
    c.capsule(neck - upv * 2 * u, J["head"], 2.8 * u * b, 2.6 * u * b, skin)

    # hips / skirts
    if outfit in ("kilt", "robe"):
        long = outfit == "robe"
        ends = []
        for side, z in (("b", -1), ("f", 1)):
            hip, kn, an = J[side + "hip"], J[side + "knee"], J[side + "ankle"]
            end = kn + (an - kn) * 0.62 if long else hip + (kn - hip) * 0.66
            mid = hip + (kn - hip) * 0.35
            ends.append((mid, end))
            c.chain([waist - upv * 4 * u + Z(z * 2.4 * u), mid + Z(z * u), end + Z(z * u)],
                    [6.8 * u * b, 7.8 * u * b, (7.0 if long else 6.0) * u * b], "cloth")
        if long:
            # drape joining the legs, so the robe reads as one garment
            for t in (0.3, 0.55, 0.8):
                p = ends[0][0] + (ends[0][1] - ends[0][0]) * t
                q = ends[1][0] + (ends[1][1] - ends[1][0]) * t
                c.capsule(p, q, 4.6 * u, 4.6 * u, "cloth")
        c.chain([pel + fwd * 8 * u, pel - upv * 19 * u + fwd * 9 * u], [3.0 * u, 2.2 * u], "accent")
    if kind not in ("mantid",):
        c.capsule(waist - upv * 4.5 * u + Z(-6.5 * u * b), waist - upv * 4.5 * u + Z(6.5 * u * b),
                  4.0 * u * b, 4.0 * u * b, "gold" if outfit != "armor" else "metal")
    if spec.get("collar"):
        for z in (-5, 0, 5):
            c.ellipsoid(neck - upv * 4.6 * u + fwd * 3.6 * u + Z(z * u * b), (5.0 * u, 3.0 * u, 4.6 * u), "gold")
        c.sphere(neck - upv * 6.6 * u + fwd * 7.6 * u + Z(2 * u), 1.7 * u, "accent")

    # head
    hd = J["head"]
    hv = hd - neck
    hv = hv / (np.linalg.norm(hv) + 1e-9)
    hf = np.array([hv[1], -hv[0], 0.0])
    r = 6.8 * u * spec.get("headsize", 1.0)
    if kind == "mantid":
        c.ellipsoid(hd + hf * 1.5 * u, (r * 1.15, r * 0.9, r * 1.1), skin)
        c.capsule(hd + hf * 3 * u, hd + hf * 7 * u - hv * 6 * u, 3 * u, 1.2 * u, skin)
        for z in (-5, 5):
            c.sphere(hd + hf * 4 * u + hv * 1.5 * u + Z(z * u), 3.0 * u, "eye", emit=0.6)
            c.chain([hd + hv * 4 * u + Z(z * 0.4 * u), hd + hv * 13 * u + hf * 2 * u + Z(z * u),
                     hd + hv * 15 * u + hf * 10 * u + Z(z * 1.4 * u)], [0.9 * u, 0.7 * u, 0.5 * u], "accent")
    elif kind == "reptile":
        c.sphere(hd, r, skin)
        c.capsule(hd + hf * 2 * u - hv * 1 * u, hd + hf * 11 * u - hv * 2 * u, r * 0.72, r * 0.40, skin)
        c.capsule(hd + hf * 2 * u - hv * 5 * u, hd + hf * 9 * u - hv * 5 * u, r * 0.42, r * 0.28, skin)
        for k in range(4):
            base = hd + hv * (r - 1) - hf * (k * 2.8 - 2) * u
            c.capsule(base, base + hv * (5 - k) * u - hf * 3 * u, 1.6 * u, 0.4 * u, "accent")
        for z in (-4.6, 4.6):
            c.sphere(hd + hf * 4 * u + hv * 1.8 * u + Z(z * u), 1.5 * u, "eye", emit=1)
    else:
        c.ellipsoid(hd, (r * 0.92, r * 1.08, r * 0.92), "metal" if kind == "machine" else skin,
                    angle=0)
        if kind == "machine":
            c.capsule(hd + hf * 5.4 * u + hv * 1.2 * u + Z(-4 * u), hd + hf * 5.4 * u + hv * 1.2 * u + Z(4 * u),
                      1.6 * u, 1.6 * u, "eye", emit=1)
            c.capsule(hd + hv * r, hd + hv * (r + 7 * u) - hf * 3 * u, 1.0 * u, 0.6 * u, "metal")
        else:
            c.capsule(hd + hf * 2 * u - hv * 3.5 * u, hd + hf * 3.5 * u - hv * 4.2 * u, 3.0 * u, 2.2 * u, skin)
            c.capsule(hd + hf * 5.4 * u + hv * 0.8 * u, hd + hf * 6.6 * u - hv * 1.6 * u, 1.0 * u, 1.2 * u, skin)
            for z in (-2.6, 2.6):
                eye = hd + hf * 5.7 * u + hv * 1.2 * u + Z(z * u)
                c.capsule(eye - hf * 2.0 * u + hv * 0.2 * u, eye + hf * 0.2 * u, 0.75 * u, 0.75 * u, "ink")
                c.sphere(eye + hf * 0.3 * u, 0.9 * u, "eye", emit=1)
            c.capsule(hd + hf * 5.0 * u - hv * 3.4 * u + Z(-1.6 * u), hd + hf * 5.0 * u - hv * 3.4 * u + Z(1.8 * u),
                      0.7 * u, 0.7 * u, "ink")
    hair = spec.get("hair")
    if hair and kind == "human":
        c.ellipsoid(hd + hv * 2.6 * u - hf * 1.2 * u, (r * 0.99, r * 0.86, r * 1.02), "hair")
        c.ellipsoid(hd - hf * 3.2 * u, (r * 0.72, r * 0.98, r * 1.0), "hair")
        if hair == "long":
            for z in (-5.4, 5.4):
                c.chain([hd + hv * 2 * u + Z(z * u), hd - hv * 9 * u - hf * 1 * u + Z(z * u * 1.25)],
                        [2.6 * u, 1.6 * u], "hair")

    gear = spec.get("head")
    if gear == "atef":
        c.capsule(hd + hv * 5 * u + Z(-6 * u), hd + hv * 5 * u + Z(6 * u), 1.8 * u, 1.8 * u, "gold")
        c.chain([hd + hv * 6 * u - hf * 1 * u, hd + hv * 17 * u - hf * 2 * u, hd + hv * 21 * u - hf * 2.4 * u],
                [4.6 * u, 2.6 * u, 2.2 * u], "cloth")
        for s in (-1, 1):
            c.chain([hd + hv * 7 * u + Z(s * 4 * u), hd + hv * 17 * u - hf * 2 * u + Z(s * 6 * u),
                     hd + hv * 21 * u - hf * 4 * u + Z(s * 4 * u)], [2.2 * u, 2.4 * u, 0.8 * u], "accent")
        c.capsule(hd + hv * 5.5 * u + Z(-11 * u), hd + hv * 5.5 * u + Z(11 * u), 1.0 * u, 1.0 * u, "gold")
        c.sphere(hd + hv * 22.5 * u - hf * 2.4 * u, 2.0 * u, "gold")
    elif gear == "nemes":
        c.ellipsoid(hd + hv * 3 * u - hf * 1.4 * u, (r * 1.08, r * 0.86, r * 1.12), "gold")
        for z in (-6, 6):
            c.chain([hd + hv * 2 * u - hf * 2 * u + Z(z * u * 0.8), neck - upv * 6 * u + Z(z * u * 1.2) + fwd * 2 * u],
                    [3.6 * u, 2.4 * u], "accent")
        c.sphere(hd + hv * 4 * u + hf * 6 * u, 1.8 * u, "accent", emit=0.4)
    elif gear == "hood":
        c.ellipsoid(hd + hv * 2.2 * u - hf * 2.2 * u, (r * 1.18, r * 1.15, r * 1.2), "accent")
        c.chain([hd - hf * 4 * u, neck - upv * 7 * u - fwd * 4 * u], [5 * u, 3 * u], "accent")
    elif gear == "horns":
        for z in (-5, 5):
            c.chain([hd + hv * 4 * u + Z(z * u), hd + hv * 11 * u - hf * 2 * u + Z(z * u * 1.8),
                     hd + hv * 15 * u + hf * 3 * u + Z(z * u * 1.4)], [2.4 * u, 1.6 * u, 0.5 * u], "accent")
    elif gear == "helm":
        c.ellipsoid(hd + hv * 2.4 * u - hf * 0.6 * u, (r * 1.10, r * 0.90, r * 1.14), "metal")
        c.chain([hd + hv * 7 * u + hf * 3 * u, hd + hv * 11 * u - hf * 3 * u, hd + hv * 3 * u - hf * 11 * u],
                [1.6 * u, 2.4 * u, 1.0 * u], "accent")
    elif gear == "crown":
        c.capsule(hd + hv * 5.4 * u + Z(-5 * u), hd + hv * 5.4 * u + Z(5 * u), 2.2 * u, 2.2 * u, "gold")
        for k, z in enumerate((-5, 0, 5)):
            c.capsule(hd + hv * 6 * u + Z(z * u), hd + hv * (13 + (k == 1) * 4) * u + Z(z * u), 1.4 * u, 0.4 * u, "gold")
    elif gear == "wrap":
        for k in range(4):
            y = hv * (4.6 - k * 3.0) * u
            c.capsule(hd + y + hf * 1.0 * u + Z(-3.6 * u), hd + y + hf * 1.0 * u + Z(3.6 * u), 4.0 * u, 4.0 * u, "cloth")
        for z in (-2.6, 2.6):
            c.sphere(hd + hf * 6.3 * u + hv * 1.6 * u + Z(z * u), 1.1 * u, "eye", emit=1)

    leg("f")
    weapon()
    arm("f")

    fx = pose.get("fx")
    if fx in ("charge", "charge2"):
        mid = (J["fhand"] + J["bhand"]) / 2 + np.array([0, 5 * u, 0])
        c.sphere(mid + Z(8 * u), (3.5 if fx == "charge" else 6) * u, "eye", emit=1)
    elif fx == "burst":
        mid = J["fhand"] + np.array([9 * u, 0, 8 * u])
        c.sphere(mid, 6 * u, "eye", emit=1)
        for a in range(0, 360, 45):
            c.capsule(mid, mid + d(a) * 14 * u, 2.0 * u, 0.5 * u, "eye", emit=0.6)


def _noise(p, scale):
    q = np.floor(p / scale)
    v = np.sin(q[..., 0] * 12.9898 + q[..., 1] * 78.233 + q[..., 2] * 37.719) * 43758.5453
    return (v - np.floor(v)) - 0.5


def textures(spec):
    kind = spec.get("body", "human")
    t = {
        "skin": (0.06, lambda p: 0.07 * _noise(p, 1.3)),
        "cloth": (0.0, lambda p: 0.11 * np.sin(p[..., 0] * 1.25 + np.sin(p[..., 1] * 0.21) * 2.0) - 0.02),
        "gold": (0.75, lambda p: 0.14 * _noise(p, 1.6) - 0.06),
        "metal": (0.65, lambda p: 0.08 * np.sign(np.sin(p[..., 1] * 0.9)) - 0.08),
        "hair": (0.35, lambda p: 0.10 * np.sin(p[..., 0] * 2.6) - 0.05),
        "accent": (0.20, lambda p: 0.09 * _noise(p, 2.0)),
    }
    if kind in ("reptile", "mantid"):
        t["skin"] = (0.25, lambda p: 0.22 * np.sign(np.sin(p[..., 0] * 1.9) * np.sin(p[..., 1] * 1.9)) * 0.6
                     + 0.06 * _noise(p, 1.0))
    if spec.get("head") == "wrap":
        t["skin"] = (0.0, lambda p: 0.20 * np.sign(np.sin(p[..., 1] * 1.3 + p[..., 0] * 0.35)) * 0.6)
    return t


def make_palette(spec, alt=False):
    if spec.get("hero") == "minhapi":
        from . import hero_minhapi
        return hero_minhapi.palette(alt)
    cols = dict(spec["alt"] if alt else {})
    base = dict(spec["colors"])
    base.update(cols)
    mats = {
        "ink": (base.get("ink", (26, 14, 30)), 1),
        "skin": (base["skin"], 4),
        "cloth": (base["cloth"], 3),
        "gold": (base.get("gold", (219, 170, 40)), 2),
        "accent": (base["accent"], 2),
        "metal": (base.get("metal", (130, 130, 160)), 1),
        "hair": (base.get("hair", (30, 24, 40)), 1),
        "eye": (base.get("eye", (255, 219, 73)), 1),
    }
    # A material that carries most of a fighter needs more shades than a trim.
    if spec.get("outfit") == "armor" or spec.get("body") == "machine":
        mats["metal"] = (mats["metal"][0], 3)
        mats["gold"] = (mats["gold"][0], 1); mats["cloth"] = (mats["cloth"][0], 2)
    return Palette(mats)


def render_pose(spec, pose, pal):
    if spec.get("hero") == "minhapi":
        from . import hero_minhapi
        return hero_minhapi.render_pose(spec, pose, pal)
    c = Canvas(200, 190, 100, 172, yaw=YAW)
    J = skeleton(spec, pose)
    draw(c, spec, J, pose)
    img, ax, ay = c.resolve(pal, textures(spec))
    # joints in sprite-space (y up is negative, as in AIR collision boxes)
    boxes = {}
    for k, v in J.items():
        w = c._tf(v)
        boxes[k] = (float(w[0]), float(-w[1]))
    return img, ax, ay, boxes
