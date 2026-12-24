#!/usr/bin/env python3
"""Run CPU-versus-CPU bouts covering every fighter and arena; fail on any crash,
error dialog, hang or a bout in which nobody lands a hit.

    xvfb-run -a python3 tests/test_matches.py [--game DIR] [--jobs N] [--pairs a:b,c:d]
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from mh.fighters import F  # noqa: E402
from mh.stagegen import STAGES  # noqa: E402


def bout(game, p1, p2, stage, level, timeout):
    tmp = tempfile.mkdtemp(prefix="mh-test-")
    cfg = open(os.path.join(game, "config.default.ini")).read()
    cfg = cfg.replace("[Options]", "[Options]\nGameSpeed = 9\nGameSpeedStep = 20")
    cfg = cfg.replace("[Video]", "[Video]\nVSync = 0\nFramerate = 240")
    cfg_path = os.path.join(game, "save", "test_%s_%s.ini" % (p1, p2))
    open(cfg_path, "w").write(cfg)
    log = os.path.join(tmp, "stats.log")
    exe = "./Ikemen_GO.exe" if os.name == "nt" else "./Ikemen_GO_Linux"
    env = dict(os.environ, SDL_AUDIODRIVER="dummy", LD_LIBRARY_PATH=os.path.join(game, "lib"))
    args = [exe, "-config", os.path.relpath(cfg_path, game), "-p1", p1, "-p2", p2, "-p1.ai", str(level),
            "-p2.ai", str(level), "-s", "stages/%s.def" % stage, "-rounds", "1", "-time", "60",
            "-nosound", "-nojoy", "-log", log]
    problems, out = [], ""
    try:
        r = subprocess.run(args, cwd=game, env=env, capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
        if r.returncode:
            problems.append("exit status %d" % r.returncode)
    except subprocess.TimeoutExpired as e:
        out = "".join(s.decode(errors="replace") if isinstance(s, bytes) else (s or "") for s in (e.stdout, e.stderr))
        problems.append("timed out (hang or error dialog)")
    for line in out.splitlines():
        if re.search(r"^Panic|WARNING: (?!glyphs|hiscore)|invalid|Failed to load (?!f-4x6)", line):
            problems.append(line.strip()[:200])
    stats = open(log).read() if os.path.exists(log) else ""
    if not problems and not stats:
        problems.append("no match statistics written")
    lives = re.findall(r'\["Life"\] => (-?\d+)\s*\n\s*\["LifeMax"\] => (\d+)', stats)
    if stats and lives and all(a == b for a, b in lives):
        problems.append("no damage dealt by either side")
    shutil.rmtree(tmp, ignore_errors=True)
    os.remove(cfg_path)
    return problems, stats, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=os.path.join(ROOT, "game"))
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--level", type=int, default=7)
    ap.add_argument("--timeout", type=int, default=200)
    ap.add_argument("--pairs")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    keys = [f["key"] for f in F]
    if a.pairs:
        pairs = [tuple(p.split(":")) for p in a.pairs.split(",")]
    else:
        pairs = [(keys[i], keys[(i + 1) % len(keys)]) for i in range(0, len(keys), 2)]
        # second pass so every arena is loaded at least once
        pairs += [(keys[i], keys[(i + 11) % len(keys)]) for i in range(max(0, len(STAGES) - len(pairs)))]
    jobs = [(p1, p2, STAGES[i % len(STAGES)]["key"]) for i, (p1, p2) in enumerate(pairs)]
    failed = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for (p1, p2, st), (problems, stats, out) in zip(
                jobs, ex.map(lambda j: bout(a.game, j[0], j[1], j[2], a.level, a.timeout), jobs)):
            print("%-4s %-10s vs %-10s on %s" % ("FAIL" if problems else "ok", p1, p2, st), flush=True)
            for p in problems[:8]:
                print("       " + p)
            if a.verbose:
                print(stats[:3000])
                print(out[-2000:])
            failed += bool(problems)
    print("%d/%d bouts passed" % (len(jobs) - failed, len(jobs)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
