#!/usr/bin/env python3
"""Assemble the complete game directory from source data.

    python3 tools/build_assets.py [--only key,key] [--out DIR]
"""
import argparse, os, shutil, sys, time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from mh import chargen, loregen, motifgen, stagegen  # noqa: E402
from mh.fighters import F, BY_KEY  # noqa: E402


def _char(args):
    chargen.build(BY_KEY[args[0]], args[1])
    return args[0]


def _stage(args):
    stagegen.build(stagegen.STAGES[args[0]], args[1], args[0])
    return stagegen.STAGES[args[0]]["key"]


def engine_files(engine, out):
    """MIT-licensed engine scripts plus the CC BY 3.0 debug fonts.  The
    non-commercial Elecbyte screenpack is deliberately not used."""
    for d in ("data", "external/script", "external/shaders", "font"):
        src = os.path.join(engine, d)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(out, d), dirs_exist_ok=True)
    shutil.copytree(os.path.join(ROOT, "content", "external"), os.path.join(out, "external"), dirs_exist_ok=True)
    # tell the unlock system when the stock arcade script is completed
    p = os.path.join(out, "external", "script", "default.lua")
    text = open(p).read()
    head, sep, tail = text.rpartition("setMatchNo(-1)")
    if not sep:
        sys.exit("engine's default.lua changed: cannot add the arcade-clear hook")
    open(p, "w").write(head + "if mh then mh.on_clear(gameMode()) end\n" + sep + tail)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma separated fighter keys (skips stages)")
    ap.add_argument("--out", default=os.path.join(ROOT, "game"))
    ap.add_argument("--engine", default=os.path.join(ROOT, "build", "engine"))
    a = ap.parse_args()
    if not os.path.isdir(os.path.join(a.engine, "data")):
        sys.exit("engine source not found: run scripts/fetch_engine.sh first")
    t = time.time()
    os.makedirs(a.out, exist_ok=True)
    engine_files(a.engine, a.out)
    keys = a.only.split(",") if a.only else [f["key"] for f in F]
    with ProcessPoolExecutor() as ex:
        for k in ex.map(_char, [(k, a.out) for k in keys]):
            print("fighter", k, flush=True)
        if not a.only:
            for k in ex.map(_stage, [(i, a.out) for i in range(len(stagegen.STAGES))]):
                print("stage", k, flush=True)
    motifgen.build(a.out, a.engine)
    loregen.build(ROOT, a.out)
    shutil.copy(os.path.join(ROOT, "content", "config.ini"), os.path.join(a.out, "config.default.ini"))
    os.makedirs(os.path.join(a.out, "save"), exist_ok=True)
    cfg = os.path.join(a.out, "save", "config.ini")
    if not os.path.exists(cfg):
        shutil.copy(os.path.join(a.out, "config.default.ini"), cfg)
    print("done in %.0fs -> %s" % (time.time() - t, a.out))


if __name__ == "__main__":
    main()
