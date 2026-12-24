"""Types real key presses at match point and checks the special and both
Severance commands are recognised.  Needs xdotool:  xvfb-run -a python3 tests/test_input.py"""
import os, subprocess, sys, time, shutil, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "game"); TMP = tempfile.mkdtemp(prefix="mh-input-")
os.environ.update(SDL_AUDIODRIVER="dummy", LIBGL_ALWAYS_SOFTWARE="1", LD_LIBRARY_PATH=G+"/lib")
def x(*a): subprocess.run(["xdotool",*a],check=True)
def down(k): x("keydown",k); time.sleep(0.07)
def up(k): x("keyup",k); time.sleep(0.02)
def seq(name):
    if name=="qcf": down("Down"); down("Right"); up("Down"); down("a"); up("a"); up("Right")
    if name=="sev_end": down("Down"); up("Down"); time.sleep(.04); down("Down"); up("Down"); down("s"); up("s")
    if name=="sev_mercy": down("Down"); up("Down"); time.sleep(.04); down("Down"); up("Down"); down("x"); up("x")
failed = 0
for name, want in (("qcf", "1000"), ("sev_end", "3001"), ("sev_mercy", "3001")):
    w=TMP+"/"+name; shutil.rmtree(w,ignore_errors=True); os.makedirs(w+"/save")
    for e in os.listdir(G):
        if e!="save": os.symlink(G+"/"+e, w+"/"+e)
    cfg=open(G+"/config.default.ini").read().replace("[Common]","[Common]\nLua = loop(), dofile('%s/tests/inputtest.lua')" % ROOT)
    open(w+"/save/config.ini","w").write(cfg)
    p=subprocess.Popen(["./Ikemen_GO_Linux","-p1","kheper","-p2","aurek","-s","stages/temple.def","-time","-1","-nosound","-nojoy"],cwd=w,stdout=open(w+"/out.log","w"),stderr=subprocess.STDOUT)
    for i in range(200):
        time.sleep(0.25)
        if os.path.exists(w+"/save/ready"): break
    x("mousemove","512","384"); subprocess.run("xdotool getmouselocation --shell | grep WINDOW | cut -d= -f2 | xargs -r xdotool windowfocus",shell=True); time.sleep(0.5)
    seq(name); time.sleep(0.9)
    time.sleep(2.5); p.kill(); p.wait()
    seen = open(w+"/save/states.txt").read().split()
    failed += want not in seen
    print("%-4s %-10s states visited: %s" % ("ok" if want in seen else "FAIL", name, " ".join(seen)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if failed else 0)
