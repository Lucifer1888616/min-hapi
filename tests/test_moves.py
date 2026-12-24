#!/usr/bin/env python3
"""Force every fighter's normals, throw, specials and both Severances against a
passive dummy and check each one has its intended effect.

    xvfb-run -a python3 tests/test_moves.py [--only key,key] [--jobs N]
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from mh.fighters import F, BY_KEY  # noqa: E402

GAP = {"proj": 110, "wave": 110, "sky": 110, "rush": 110, "rise": 34, "dive": 100, "blink": 90,
       "counter": 40, "grab": 36, "mend": 90}
NORMAL_GAP = {200: 36, 210: 38, 230: 36, 240: 42, 400: 36, 410: 34, 430: 38, 440: 40}


def plan_for(f):
    rows = [("normal%d" % s, s, g, "hit") for s, g in NORMAL_GAP.items()] + [("throw", 800, 32, "hit")]
    for i, (cmd, kind, name, p) in enumerate(f["specials"]):
        rows.append(("%s:%s" % (kind, name.replace(" ", "_")), 1000 + i * 100, GAP[kind],
                     "counter" if kind == "counter" else "hit"))
    return rows


def run(game, key, mode, rows):
    """Each run gets a private copy of the save directory, so runs may overlap."""
    work = tempfile.mkdtemp(prefix="mh-mv-")
    for entry in os.listdir(game):
        if entry != "save":
            os.symlink(os.path.join(os.path.abspath(game), entry), os.path.join(work, entry))
    os.mkdir(os.path.join(work, "save"))
    cfg = open(os.path.join(game, "config.default.ini")).read()
    cfg = cfg.replace("[Common]", "[Common]\nLua = loop(), dofile('%s')" % os.path.join(ROOT, "tests", "movetest.lua"))
    cfg = cfg.replace("[Options]", "[Options]\nGameSpeed = 9\nGameSpeedStep = 20")
    cfg = cfg.replace("[Video]", "[Video]\nVSync = 0\nFramerate = 240")
    open(os.path.join(work, "save", "config.ini"), "w").write(cfg)
    rows = rows + [("severance-" + mode, 3000, 60, mode)]
    open(os.path.join(work, "save", "movetest_plan.txt"), "w").write(
        "".join("%s %d %d %s\n" % r for r in rows))
    env = dict(os.environ, SDL_AUDIODRIVER="dummy", LD_LIBRARY_PATH=os.path.join(game, "lib"))
    dummy = "kheper" if key != "kheper" else "aurek"
    args = ["./Ikemen_GO_Linux", "-p1", key, "-p2", dummy, "-s", "stages/temple.def", "-time", "-1",
            "-rounds", "2", "-nosound", "-nojoy"]
    try:
        r = subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, timeout=240)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = "TIMEOUT\n" + str(e.stdout)[-1500:]
    path = os.path.join(work, "save", "movetest_result.txt")
    res = open(path).read().splitlines() if os.path.exists(path) else []
    shutil.rmtree(work, ignore_errors=True)
    return rows, res, out


def judge(rows, res, out):
    bad = []
    if len(res) < len(rows):
        tail = [l for l in out.splitlines() if "WARNING: glyphs" not in l][-12:]
        bad.append("only %d of %d moves ran: %s" % (len(res), len(rows), " | ".join(tail)))
    for (name, state, gap, mode), line in zip(rows, res):
        v = dict(re.findall(r"(\w+)=(-?\d+)", line))
        kind = name.split(":")[0]
        if kind == "blink":
            ok = v["crossed"] == "1"
        elif kind == "mend":
            ok = int(v["healed"]) > 0
        else:
            ok = int(v["dmg"]) > 0
        if not name.startswith("severance") and v["endstate"] not in ("0", "11", "20", "52"):
            ok = False
        if not ok:
            bad.append(line)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=os.path.join(ROOT, "game"))
    ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    keys = a.only.split(",") if a.only else [f["key"] for f in F]
    jobs = [(k, "kill" if i % 2 else "mercy") for i, k in enumerate(keys)]
    failed = total = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for (key, mode), (rows, res, out) in zip(
                jobs, ex.map(lambda j: run(a.game, j[0], j[1], plan_for(BY_KEY[j[0]])), jobs)):
            bad = judge(rows, res, out)
            total += len(rows)
            failed += len(bad)
            print("%-4s %-10s %d moves" % ("FAIL" if bad else "ok", key, len(rows)), flush=True)
            for b in bad:
                print("       " + b[:400])
    print("%d moves checked, %d problems" % (total, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
