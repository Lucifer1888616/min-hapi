#!/usr/bin/env python3
"""Canon checks on generated art: seven-armed fighters have exactly seven arms
in every pose, and every palette fits 15 colours plus transparency.

    python3 tests/test_art.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from mh import rig  # noqa: E402
from mh.fighters import F  # noqa: E402
from mh.poses import POSES  # noqa: E402


def arms_drawn(spec, pose):
    if spec.get("hero"):
        return rig.render_pose(spec, pose, rig.make_palette(spec))[3]["_arms"]
    c = rig.Canvas(200, 190, 100, 172, yaw=rig.YAW)
    rig.draw(c, spec, rig.skeleton(spec, pose), pose)
    return c.arms


def main():
    bad = []
    for f in F:
        spec = f["spec"]
        if len(rig.make_palette(spec).colors) > 16:
            bad.append("%s: palette over 16 entries" % f["key"])
        if spec.get("arms") != 7:
            continue
        table = {n: p for n, (_, _, p) in POSES.items()}
        table.update({n: p for n, (_, _, p) in spec.get("extra_poses", {}).items()})
        table.update(spec.get("poses", {}))
        counts = {n: arms_drawn(spec, p) for n, p in table.items()}
        wrong = {n: k for n, k in counts.items() if k != 7}
        print("%-10s %d poses checked, %d without seven arms" % (f["key"], len(counts), len(wrong)))
        if wrong:
            bad.append("%s: %s" % (f["key"], dict(list(wrong.items())[:5])))
    for b in bad:
        print("FAIL", b)
    print("ok" if not bad else "%d problems" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
