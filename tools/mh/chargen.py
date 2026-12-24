"""Generate a complete IKEMEN GO character folder from a roster entry."""
import os
import numpy as np
from . import synth
from .anims import A
from .fx import EFFECT_PALETTE, effects
from .poses import POSES
from .rig import make_palette, render_pose
from .sff import SffWriter

CMDS = {
    "qcf": (["~D, DF, F, x", "~D, DF, F, y"], "special"),
    "qcb": (["~D, DB, B, a", "~D, DB, B, b", "~D, DB, B, x"], "special"),
    "dp": (["~F, D, DF, x", "~F, D, DF, y"], "special"),
}
SPECIAL_STATE = 1000


def portraits(spec, pal):
    """Head-and-shoulders renders at higher scale for menus and lifebars."""
    if spec.get("hero") == "minhapi":
        from . import hero_minhapi
        return hero_minhapi.portraits(spec, pal)
    big = dict(spec, height=spec["height"] * 2.6, x=0)
    pose = dict(POSES["stand0"][2], fa=(16, 40), ba=(-6, 20), x=0, lean=2)
    from .render import Canvas
    from .rig import skeleton, draw, textures, YAW
    c = Canvas(400, 420, 200, 400, yaw=YAW - 8)
    J = skeleton(big, pose)
    draw(c, big, J, pose)
    img, ax, ay = c.resolve(pal, textures(big))
    head = c._tf(J["head"])
    hx, hy = ax + int(head[0]), ay - int(head[1])

    def crop(w, h, top):
        out = np.zeros((h, w), np.uint8)
        x0, y0 = hx - w // 2, hy - top
        sx0, sy0 = max(0, x0), max(0, y0)
        sx1, sy1 = min(img.shape[1], x0 + w), min(img.shape[0], y0 + h)
        out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = img[sy0:sy1, sx0:sx1]
        return out

    large = crop(100, 120, 50)
    face = crop(56, 56, 30)
    small = face[::2, ::2].copy()
    return small, large


def boxes_for(pose_name, J, spec, active, reach):
    u = spec["height"] / 100.0

    def box(keys, pad):
        xs = [J[k][0] for k in keys]
        ys = [J[k][1] for k in keys]
        return (int(min(xs) - pad), int(min(ys) - pad), int(max(xs) + pad), int(max(ys) + pad))

    hurt = [box(["head"], 7 * u), box(["neck", "pelvis", "fsh", "bsh", "fhip", "bhip"], 7 * u),
            box(["fhip", "bhip", "fknee", "bknee", "fankle", "bankle"], 5 * u)]
    hit = []
    if active == "counter":
        hit = [(-4, int(-spec["height"] * 1.05), int(34 * u), -2)]
    elif active:
        base = {"fhand": "fel", "ftoe": "fknee"}[active]
        x0, y0, x1, y1 = box([active, base], 6 * u)
        x1 += int(5 * u)
        if active == "fhand":
            x1 += int(reach * 22 * u)
            if reach:
                y0 -= int(8 * u)
        if pose_name in ("upper1", "rise1"):
            # the whole rising arm strikes, so a standing opponent up close is hit
            y0, x1 = y0 - int(8 * u), x1 + int(14 * u)
            y1 = max(y1, -int(spec["height"] * 0.45))
        hit = [(x0, y0, x1, y1)]
    return hurt, hit


def air_action(n, lines, loop=None):
    out = ["[Begin Action %d]" % n]
    for i, (group, image, ticks, hurt, hit, flip) in enumerate(lines):
        if loop == i:
            out.append("LoopStart")
        if hurt:
            out.append("Clsn2: %d" % len(hurt))
            out += [" Clsn2[%d] = %d,%d,%d,%d" % ((j,) + b) for j, b in enumerate(hurt)]
        if hit:
            out.append("Clsn1: %d" % len(hit))
            out += [" Clsn1[%d] = %d,%d,%d,%d" % ((j,) + b) for j, b in enumerate(hit)]
        out.append("%d,%d, 0,0, %d%s" % (group, image, ticks, flip))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# state code helpers
def st(n, t="S", mt="A", ph="S", anim=None, ctrl=0, extra=""):
    s = "\n[Statedef %d]\ntype = %s\nmovetype = %s\nphysics = %s\nctrl = %d\n" % (n, t, mt, ph, ctrl)
    if anim is not None:
        s += "anim = %d\n" % anim
    if ph != "A" and ph != "N":
        s += "velset = 0,0\n"
    return s + "sprpriority = 1\n" + extra


def sc(kind, trigger="time = 0", **kw):
    s = "\n[State x]\ntype = %s\n" % kind
    trig = trigger if isinstance(trigger, list) else [trigger]
    for t in trig:
        s += "trigger1 = %s\n" % t
    for k, v in kw.items():
        s += "%s = %s\n" % (k.replace("__", "."), v)
    return s


def end(value=0, trigger="AnimTime = 0"):
    return sc("ChangeState", trigger, value=value, ctrl=1)


def snd(n, time=0):
    return sc("PlaySnd", "time = %d" % time, value=n)


HIT_KINDS = {
    "light": dict(animtype="Light", pausetime="7, 8", ground__type="High", ground__slidetime=5,
                  ground__hittime=12, ground__velocity="-3.5", air__velocity="-1.6,-3", guard__velocity="-4",
                  hitsound="S1,0", getpower=30),
    "heavy": dict(animtype="Hard", pausetime="11, 11", ground__type="High", ground__slidetime=10,
                  ground__hittime=17, ground__velocity="-6", air__velocity="-3,-4", guard__velocity="-6",
                  hitsound="S1,1", getpower=60),
    "launch": dict(animtype="Up", pausetime="12, 13", ground__type="High", ground__velocity="-2,-8",
                   air__velocity="-2,-7", fall=1, hitsound="S1,1", getpower=70, fall__recover=0),
    "trip": dict(animtype="Back", pausetime="10, 11", ground__type="Trip", ground__velocity="-2.5,-3",
                 air__velocity="-2.5,-3", fall=1, hitsound="S1,1", getpower=60, fall__recover=0),
    "knock": dict(animtype="Back", pausetime="11, 12", ground__type="High", ground__velocity="-5,-4",
                  air__velocity="-5,-4", fall=1, hitsound="S1,1", getpower=70, fall__recover=0),
}


def hitdef_params(kind, damage, attr, guardflag, spark_y):
    p = dict(attr=attr, damage="%d, %d" % (damage, 0 if attr.endswith("NA") else max(1, damage // 8)),
             hitflag="MAF", guardflag=guardflag, sparkno="S7000", guard__sparkno="S7010",
             sparkxy="-6, %d" % spark_y, guardsound="S2,0", air__hittime=18)
    p.update(HIT_KINDS[kind])
    return p


def blood(n, y):
    return sc("Explod", ["movehit = 1", "!map(noblood)"], anim=7002, postype="p2", pos="0, %d" % y,
              removetime=-2, sprpriority=6, ownpal=1, persistent=0)


def normal_states(spec):
    hh = int(spec["height"])
    out = ""
    table = [
        # state, type, phys, damage, kind, attr, guardflag, sparky, sndswing, bleed
        (200, "S", "S", 32, "light", "S, NA", "MA", -hh * 70 // 100, 0, False),
        (210, "S", "S", 75, "heavy", "S, NA", "MA", -hh * 68 // 100, 1, True),
        (230, "S", "S", 40, "light", "S, NA", "MA", -hh * 45 // 100, 0, False),
        (240, "S", "S", 90, "knock", "S, NA", "MA", -hh * 65 // 100, 1, True),
        (400, "C", "C", 28, "light", "C, NA", "M", -hh * 42 // 100, 0, False),
        (410, "C", "C", 105, "launch", "C, NA", "MA", -hh * 70 // 100, 1, True),
        (430, "C", "C", 30, "light", "C, NA", "L", -12, 0, False),
        (440, "C", "C", 70, "trip", "C, NA", "L", -10, 1, False),
        (600, "A", "A", 70, "heavy", "A, NA", "HA", -hh * 50 // 100, 0, False),
        (630, "A", "A", 80, "heavy", "A, NA", "HA", -hh * 30 // 100, 1, False),
    ]
    for n, t, ph, dmg, kind, attr, guard, sy, sw, bleed in table:
        out += st(n, t, "A", ph, anim=n)
        out += sc("HitDef", **hitdef_params(kind, dmg, attr, guard, sy))
        out += snd("0,%d" % sw, 2)
        if sw:
            out += snd("4,0", 1)
        if bleed:
            out += blood(n, sy)
        if t != "A":
            out += end(11 if t == "C" else 0)
    return out


def throw_states():
    out = st(800, anim=800)
    out += sc("VarSet", v=5, value=95)
    out += sc("HitDef", attr="S, NT", hitflag="M-", priority="1, Miss", sparkno=-1, p1stateno=810,
              p2stateno=820, guard__dist=0, numhits=0, p1facing=1, p2facing=1, fall=1, hitsound="S1,0",
              pausetime="0,0", damage=0)
    out += end()
    out += st(810, anim=810)
    out += sc("TargetBind", "time = [0, 23]", pos="26, -8", time=1)
    out += sc("TargetLifeAdd", "time = 24", value="-var(5)")
    out += sc("TargetState", "time = 24", value=821)
    out += snd("1,1", 24)
    out += snd("4,0", 2)
    out += end()
    out += st(820, "A", "H", "N", extra="velset = 0,0\n")
    out += sc("ChangeAnim2", value=820)
    out += st(821, "A", "H", "N")
    out += sc("VelSet", x=-3.5, y=-5)
    out += sc("SelfState", value=5050)
    return out


def special_states(f, idx, spec_entry):
    """One state family per special; idx 0..2."""
    cmd, kind, name, p = spec_entry
    n = SPECIAL_STATE + idx * 100
    hh = int(f["spec"]["height"])
    dmg = p.get("dmg", 80)
    out = "\n; --- %s (%s)\n" % (name, kind)
    if kind in ("proj", "wave", "sky"):
        out += st(n, anim=n)
        out += snd("3,0", 4) + snd("4,0", 6)
        hd = hitdef_params("heavy" if kind != "sky" else "launch", dmg, "S, SP",
                           {"proj": "MA", "wave": "L", "sky": "HA"}[kind], -4)
        if p.get("height") == "low":
            hd["guardflag"] = "L"
        hd.pop("sparkxy")
        base = dict(projid=n, projhitanim=7000, projremanim=7001, projcancelanim=7001, projremovetime=150,
                    projstagebound=40, projedgebound=40, projpriority=1, projsprpriority=4, ownpal=1)
        if kind == "proj":
            y = -18 if p.get("height") == "low" else -hh * 62 // 100
            base.update(projanim=7100 + idx, velocity="%s, 0" % p["speed"], offset="30, %d" % y)
        elif kind == "wave":
            base.update(projanim=7100 + idx, velocity="%s, 0" % p["speed"], offset="26, 0")
        else:
            base.update(projanim=7100 + idx, velocity="0, 0", offset="0, 0", postype="p2",
                        projremovetime=52, projhits=1)
            base.pop("projremanim")
        base.update(hd)
        out += sc("Projectile", "AnimElem = 2", **base)
        out += end()
    elif kind == "rush":
        out += st(n, anim=n)
        out += snd("3,0", 2) + snd("4,0", 10)
        out += sc("VelSet", "time = [12, 34]", x=7.0)
        out += sc("VelSet", "time = 35", x=0)
        out += sc("AfterImage", "time = 12", time=24, length=8, palbright="10,10,40", palcontrast="120,120,200")
        out += sc("HitDef", "AnimElem = 2", **hitdef_params("knock", dmg, "S, SA", "MA", -hh // 2))
        out += blood(n, -hh // 2)
        out += end()
    elif kind == "rise":
        out += st(n, "S", "A", "N", anim=n)
        out += sc("VelSet", "time = 0", x=0, y=0)
        out += sc("NotHitBy", "time = [0, 8]", value="SCA", time=1)
        out += sc("HitDef", "AnimElem = 2", **hitdef_params("launch", dmg, "S, SA", "MA", -hh * 6 // 10))
        out += snd("3,0", 1) + snd("4,0", 4)
        out += sc("StateTypeSet", "time = 5", statetype="A")
        out += sc("VelSet", "time = 5", x=1.6, y=-8.0)
        out += sc("VelAdd", "time > 5", y=0.42)
        out += blood(n, -hh * 6 // 10)
        out += sc("ChangeState", ["time > 8", "pos y >= 0", "vel y > 0"], value=n + 50)
        out += st(n + 50, anim=47) + sc("PosSet", y=0) + end()
    elif kind == "dive":
        out += st(n, "A", "A", "N", anim=n)
        out += sc("VelSet", "time = 0", x=0, y=0)
        out += sc("VelSet", "time = 5", x=2.0, y=-8.0)
        out += sc("VelAdd", "time = [6, 20]", y=0.45)
        out += sc("VelSet", "time = 21", x=5.2, y=5.4)
        out += sc("HitDef", "time = 21", **hitdef_params("knock", dmg, "A, SA", "HA", -20))
        out += snd("3,0", 1) + snd("4,0", 21)
        out += sc("ChangeState", ["time > 21", "pos y >= 0"], value=n + 50)
        out += st(n + 50, anim=47) + sc("PosSet", y=0) + sc("VelSet", x=0, y=0) + end()
    elif kind == "blink":
        out += st(n, anim=n)
        out += snd("3,0", 1)
        out += sc("NotHitBy", "time = [4, 22]", value="SCA", time=1)
        out += sc("AssertSpecial", "time = [6, 18]", flag="invisible", flag2="noshadow")
        out += sc("PosAdd", "time = 16", x="p2dist x + 42")
        out += sc("Turn", ["time = 17", "p2dist x < 0"])
        out += end()
    elif kind == "counter":
        out += st(n, anim=n)
        out += sc("ReversalDef", "AnimElem = 2", reversal__attr="SCA, NA, SA, NP", pausetime="4, 18",
                  sparkno="S7010", hitsound="S2,0", p1stateno=n + 50)
        out += snd("3,0", 1)
        out += sc("Explod", "time = 1", anim=7003, pos="8, %d" % (-hh // 2), removetime=-2, ownpal=1)
        out += end()
        out += st(n + 50, anim=701)
        out += sc("NotHitBy", "time = [0, 14]", value="SCA", time=1)
        out += sc("HitDef", **hitdef_params("launch", 130, "S, SA", "MA", -hh * 6 // 10))
        out += snd("4,0", 1) + blood(n, -hh * 6 // 10) + end()
    elif kind == "grab":
        out += st(n, anim=n)
        out += sc("VarSet", v=5, value=dmg)
        out += sc("VelSet", "time = [6, 16]", x=4.5)
        out += sc("VelSet", "time = 17", x=0)
        out += sc("HitDef", "AnimElem = 2", attr="S, ST", hitflag="M-", priority="6, Hit", sparkno=-1,
                  p1stateno=810, p2stateno=820, guard__dist=0, numhits=0, p1facing=1, p2facing=1, fall=1,
                  hitsound="S1,0", pausetime="0,0", damage=0)
        out += snd("4,0", 2) + end()
    elif kind == "mend":
        heal = p.get("heal", 80)
        out += st(n, anim=n)
        out += snd("3,0", 2)
        out += sc("Explod", "time = 24", anim=7003, pos="0, %d" % (-hh // 2), removetime=-2, ownpal=1)
        out += sc("LifeAdd", "time = 30", value=heal, absolute=1)
        out += sc("VarAdd", "time = 30", v=6, value=1)
        out += end()
    return out


def severance_states(f):
    hh = int(f["spec"]["height"])
    out = "\n; --- Severances: %s / %s\n" % f["sev"]
    out += st(3000, anim=3000)
    out += sc("NotHitBy", "1", value="SCA", time=1)
    out += sc("SuperPause", time=45, movetime=45, anim=-1, sound="S6,0", darken=1, unhittable=1, poweradd=0)
    out += sc("HitDef", attr="S, NT", hitflag="MAF", priority="7, Hit", sparkno=-1, p1stateno=3001,
              p2stateno=3010, guard__dist=0, numhits=0, p1facing=1, p2facing=1, damage=0, pausetime="0,0")
    out += end()
    out += st(3001, anim=3001)
    out += sc("NotHitBy", "1", value="SCA", time=1)
    out += sc("AssertSpecial", "1", flag="nokoslow")
    out += sc("BGPalFX", "time = 0", time=130, add="-90,-90,-70", mul="256,256,256", color=90)
    out += snd("3,0", 40)
    out += sc("Explod", ["time = 70", "var(7) = 1"], anim=7004, postype="p2", pos="0, 0", removetime=-2,
              sprpriority=7, ownpal=1)
    out += sc("TargetState", ["time = 75", "var(7) = 0"], value=3020)
    out += sc("TargetState", ["time = 75", "var(7) = 1"], value=3030)
    out += snd("4,2", 75)
    out += sc("ChangeState", "time >= 150", value=0, ctrl=1)
    out += st(3010, "S", "H", "N", extra="velset = 0,0\n")
    out += sc("ChangeAnim2", value=3010)
    # destroying
    out += st(3020, "A", "H", "N")
    out += sc("VelSet", x=-1.5, y=-9)
    for i, (dx, dy) in enumerate(((0, 30), (-8, 55), (8, 70), (0, 45))):
        out += sc("Explod", ["time = %d" % (i * 3), "!map(noblood)"], anim=7002, pos="%d, %d" % (dx, -dy),
                  removetime=-2, sprpriority=6, ownpal=1)
    out += sc("LifeAdd", value=-9999, absolute=1, kill=1)
    out += sc("SelfState", value=5050)
    # releasing: the fighter is freed, kneels in light, and the bout ends
    out += st(3030, "S", "H", "N", extra="velset = 0,0\n")
    out += sc("ChangeAnim2", value=3030)
    out += sc("LifeAdd", "time = 2", value=-9999, absolute=1, kill=1)
    out += sc("PalFX", "time = 0", time=120, add="120,120,80", sinadd="60,60,40,30")
    return out


def presentation_states():
    out = st(170, mt="I", anim=170)
    out += st(175, mt="I", anim=175)
    out += st(181, mt="I", anim=181)
    out += st(180, mt="I") + sc("ChangeState", value=181)
    out += st(190, mt="I", anim=190) + sc("ChangeState", "AnimTime = 0", value=0, ctrl=1)
    out += st(191, mt="I") + sc("ChangeState", value=190)
    return out


def ai_states(f):
    spec = f["spec"]
    out = ""
    for n, vel, anim in ((6100, "const(velocity.walk.fwd.x)", 20), (6101, "const(velocity.walk.back.x)", 21)):
        out += st(n, "S", "I", "S", anim=anim, ctrl=1)
        out += sc("VelSet", "1", x=vel)
        out += sc("ChangeState", ["time > 18"], value=0, ctrl=1)
        out += sc("ChangeState", ["p2bodydist x < 18", "stateno = 6100"], value=0, ctrl=1)
    return out


def constants(f):
    s = f["speed"]
    u = f["spec"]["height"] / 100.0
    hh = int(f["spec"]["height"])
    air = f.get("air_jumps", 0)
    return f"""
[Data]
life = {f['life']}
power = 3000
attack = {f['power']}
defence = {f['defence']}
fall.defence_up = 50
liedown.time = 40
airjuggle = 15
sparkno = -1
guard.sparkno = -1
KO.echo = 0
volume = 0

[Size]
xscale = 1
yscale = 1
ground.back = {int(14 * u * f['spec'].get('bulk', 1))}
ground.front = {int(15 * u * f['spec'].get('bulk', 1))}
air.back = 12
air.front = 12
height = {hh}
attack.dist = 130
proj.attack.dist = 90
proj.doscale = 0
head.pos = 0, {-int(hh * 0.9)}
mid.pos = 0, {-int(hh * 0.55)}
shadowoffset = 0
draw.offset = 0,0

[Velocity]
walk.fwd  = {s}
walk.back = {-s * 0.85:.2f}
run.fwd  = {s * 1.9:.2f}, 0
run.back = -4.2,-3.6
jump.neu = 0,{f['jump']}
jump.back = {-s * 1.05:.2f}
jump.fwd = {s * 1.1:.2f}
runjump.back = -2.6,{f['jump']}
runjump.fwd = 4,{f['jump']}
airjump.neu = 0,{f['jump'] + 0.6:.1f}
airjump.back = -2.5
airjump.fwd = 2.5

[Movement]
airjump.num = {air}
airjump.height = 35
yaccel = .44
stand.friction = .85
crouch.friction = .82
"""


def cmd_file(f):
    out = """[Remap]
x = x
y = y
z = z
a = a
b = b
c = c
s = s

[Defaults]
command.time = 15
command.buffer.time = 1
"""
    def command(name, c, time=None, buf=None):
        s = '\n[Command]\nname = "%s"\ncommand = %s\n' % (name, c)
        if time:
            s += "time = %d\n" % time
        if buf:
            s += "buffer.time = %d\n" % buf
        return s

    names = {}
    for idx, (cmd, kind, name, p) in enumerate(f["specials"]):
        for c in CMDS[cmd][0]:
            out += command("spec%d" % idx, c, 24, 3)
    out += command("sev_end", "D, D, y", 30, 4) + command("sev_mercy", "D, D, b", 30, 4)
    for n, c, t in (("FF", "F, F", 10), ("BB", "B, B", 10), ("recovery", "x+y", 1)):
        out += command(n, c, t)
    for b in "abcxyzs":
        out += command(b, b, 1)
    for n, c in (("holdfwd", "/$F"), ("holdback", "/$B"), ("holdup", "/$U"), ("holddown", "/$D")):
        out += command(n, c, 1)

    out += "\n[Statedef -1]\n"

    def change(state, *alls, ors=None, extra=None):
        s = "\n[State -1]\ntype = ChangeState\nvalue = %d\n" % state
        for t in alls:
            s += "triggerall = %s\n" % t
        for i, t in enumerate(ors or ["1"]):
            s += "trigger%d = %s\n" % (i + 1, t) if isinstance(t, str) else \
                "".join("trigger%d = %s\n" % (i + 1, q) for q in t)
        return s

    hum = "!AILevel"
    canc = "stateno = [200, 450]"
    # severances: only on match point against a weakened opponent
    sev = ["roundstate = 2", "statetype != A", "enemynear, life <= enemynear, lifemax / 4", "roundswon >= 1",
           "p2bodydist x < 140", "enemynear, statetype != L"]
    for name, mercy in (("sev_end", 0), ("sev_mercy", 1)):
        out += "\n[State -1]\ntype = VarSet\n" + "".join(
            "triggerall = %s\n" % t for t in [hum, 'command = "%s"' % name] + sev) + \
            "trigger1 = ctrl\ntrigger2 = %s\nv = 7\nvalue = %d\n" % (canc, mercy)
        out += change(3000, hum, 'command = "%s"' % name, *sev, ors=["ctrl", canc])
    for idx, (cmd, kind, name, p) in enumerate(f["specials"]):
        extra = []
        if kind == "mend":
            extra = ["var(6) < 2", "life < lifemax"]
        if kind in ("proj", "wave", "sky"):
            extra = ["!numprojid(%d)" % (SPECIAL_STATE + idx * 100)]
        out += change(SPECIAL_STATE + idx * 100, hum, 'command = "spec%d"' % idx, "statetype != A", *extra,
                      ors=["ctrl", [canc, "movecontact"]])
    out += change(100, hum, 'command = "FF"', "statetype = S", ors=["ctrl"])
    out += change(105, hum, 'command = "BB"', "statetype = S", ors=["ctrl"])
    out += change(800, hum, 'command = "z"', "statetype = S", ors=["ctrl"])
    out += change(700, hum, 'command = "c"', "statetype != A", ors=["ctrl"])
    # chains differ with the fighter's build
    if f["speed"] >= 2.4:
        chains = {200: [200], 210: [200], 230: [200, 230], 240: [230], 440: [430], 410: [400]}
    elif f["power"] >= 110:
        chains = {210: [200], 410: [400]}
    else:
        chains = {210: [200], 240: [230], 440: [430], 410: [400]}

    def normal(state, button, cond):
        ors = ["ctrl"]
        for src in chains.get(state, []):
            ors.append(["stateno = %d" % src, "movecontact", "time > 5"])
        return change(state, hum, 'command = "%s"' % button, *cond, ors=ors)

    out += normal(410, "y", ["statetype != A", 'command = "holddown"'])
    out += normal(400, "x", ["statetype != A", 'command = "holddown"'])
    out += normal(440, "b", ["statetype != A", 'command = "holddown"'])
    out += normal(430, "a", ["statetype != A", 'command = "holddown"'])
    out += normal(200, "x", ["statetype = S", 'command != "holddown"'])
    out += normal(210, "y", ["statetype = S", 'command != "holddown"'])
    out += normal(230, "a", ["statetype = S", 'command != "holddown"'])
    out += normal(240, "b", ["statetype = S", 'command != "holddown"'])
    out += change(600, hum, 'command = "x" || command = "y"', "statetype = A", ors=["ctrl"])
    out += change(630, hum, 'command = "a" || command = "b"', "statetype = A", ors=["ctrl"])
    out += ai_rules(f)
    out += always_rules(f)
    return out


def ai_rules(f):
    """CPU logic.  It never reads inputs: it sees only what is on screen, after a
    reaction delay, and re-decides at intervals that shrink with difficulty."""
    agg, dfn, zone = f["ai"]
    kinds = {k: SPECIAL_STATE + i * 100 for i, (_, k, _, _) in enumerate(f["specials"])}
    ranged = [kinds[k] for k in ("proj", "wave", "sky") if k in kinds]
    anti = kinds.get("rise", 410)
    gap = kinds.get("rush", kinds.get("blink", kinds.get("dive", 6100)))
    out = "\n; --- artificial intelligence ---\n"
    think = ["AILevel", "roundstate = 2", "ctrl", "statetype != A", "var(12) = 0"]

    def ai(state, *conds, extra=None):
        s = "\n[State -1, ai]\ntype = ChangeState\nvalue = %d\n" % state
        for t in think + list(conds):
            s += "triggerall = %s\n" % t
        return s + "trigger1 = 1\n" + (extra or "")

    seen = "var(10) >= var(13)"
    # severance
    sev = ["enemynear, life <= enemynear, lifemax / 4", "roundswon >= 1", "p2bodydist x < 130",
           "enemynear, statetype != L", "random < AILevel * 90"]
    out += "\n[State -1]\ntype = VarSet\ntriggerall = AILevel\ntriggerall = ctrl\ntrigger1 = 1\nv = 7\nvalue = %d\n" % (dfn >= 60)
    out += ai(3000, *sev)
    # react: counter, anti-air
    if "counter" in kinds:
        out += ai(kinds["counter"], seen, "p2bodydist x < 55", "enemynear, movetype = A",
                  "random < %d" % (dfn * 3))
    out += ai(700, seen, "p2bodydist x < 50", "enemynear, movetype = A", "random < %d + AILevel * 12" % dfn)
    out += ai(anti, seen, "enemynear, statetype = A", "p2bodydist x < 70", "random < 200 + AILevel * 80")
    # punish a recovering opponent
    out += ai(410, "enemynear, movetype = A", "var(10) >= var(13) + 10", "p2bodydist x < 26",
              "random < AILevel * 70")
    # grabs
    if "grab" in kinds:
        out += ai(kinds["grab"], "p2bodydist x < 34", "enemynear, statetype != A", "enemynear, movetype != H",
                  "random < %d" % (agg * 2))
    out += ai(800, "p2bodydist x < 16", "enemynear, statetype != A", "enemynear, movetype != H", "random < 180")
    # close range mix
    close = "p2bodydist x < 26"
    for state, chance in ((200, 250), (430, 200), (210, 200), (440, 200), (410, 150), (230, 200)):
        out += ai(state, close, "enemynear, statetype != L", "random < %d" % (chance * agg // 100))
    mid = "p2bodydist x = [26, 62]"
    for state, chance in ((240, 300), (440, 260), (230, 150)):
        out += ai(state, mid, "enemynear, statetype != L", "random < %d" % (chance * agg // 100))
    # long range
    for i, r in enumerate(ranged):
        out += ai(r, "p2bodydist x > 70", "!numprojid(%d)" % r, "random < %d" % (zone * (4 - i)))
    if "mend" in kinds:
        out += ai(kinds["mend"], "p2bodydist x > 110", "var(6) < 2", "life < lifemax * 3 / 4", "random < 300")
    if gap != 6100:
        out += ai(gap, "p2bodydist x = [70, 170]", "random < %d" % (agg * 2))
    out += ai(40, "p2bodydist x = [50, 110]", "random < %d" % (agg // 2))
    out += ai(6101, "p2bodydist x < 45", "random < %d" % (zone * 3))
    out += ai(6100, "p2bodydist x > 30", "random < %d" % (400 + agg * 5))
    # cancel a connected attack into a special (skill scales with level)
    for idx, (cmd, kind, name, p) in enumerate(f["specials"]):
        if kind in ("rush", "rise"):
            out += "\n[State -1, ai combo]\ntype = ChangeState\nvalue = %d\ntriggerall = AILevel\n" \
                   "triggerall = statetype != A\ntriggerall = movehit\ntriggerall = stateno = [200, 450]\n" \
                   "trigger1 = random < AILevel * 12\n" % (SPECIAL_STATE + idx * 100)
    # air attacks
    out += "\n[State -1, ai air]\ntype = ChangeState\nvalue = 630\ntriggerall = AILevel\ntriggerall = statetype = A\n" \
           "triggerall = ctrl\ntriggerall = vel y > 0\ntrigger1 = p2bodydist x < 55\ntrigger1 = random < 100 + AILevel * 60\n"
    # var(12): ticks until the next decision.  Must run after the rules above,
    # which act only on the tick where it reads zero.
    out += "\n[State -1, think]\ntype = VarSet\ntriggerall = AILevel\ntriggerall = var(12) <= 0\n" \
           "trigger1 = 1\nv = 12\nvalue = 18 - AILevel * 2 + (random % 5)\n"
    out += "\n[State -1, think]\ntype = VarAdd\ntrigger1 = var(12) > 0\nv = 12\nvalue = -1\n"
    return out


def always_rules(f):
    return ""


def upkeep_states():
    """Statedef -3 runs every tick while the fighter is in its own states."""
    out = "\n[Statedef -3]\n"
    out += sc("VarSet", "roundstate != 2", v=6, value=0)
    out += sc("AssertSpecial", "AILevel", flag="noaibuttonjam", flag2="noaicheat")
    out += sc("AssertSpecial", "AILevel", flag="nowalk", flag2="nojump", flag3="nocrouch")
    # var(13): reaction delay in ticks (26 at level 1, never below 10)
    out += sc("VarSet", "AILevel", v=13, value="26 - AILevel * 2")
    out += sc("VarSet", "AILevel && enemynear, movetype != A && !numenemy", v=10, value=0)
    out += sc("VarAdd", ["AILevel", "enemynear, movetype = A || enemynear, statetype = A || enemynear, numproj > 0"],
              v=10, value=1)
    out += sc("VarSet", ["AILevel", "enemynear, movetype != A && enemynear, statetype != A && !enemynear, numproj"],
              v=10, value=0)
    # reactive guarding, with a chance to fail that falls with skill and defence
    out += sc("VarSet", ["AILevel", "var(10) = var(13)"], v=14, value="random < %d + AILevel * 60" % 200)
    out += sc("AssertSpecial", ["AILevel", "var(14)", "var(10) >= var(13)", "inguarddist || enemynear, numproj"],
              flag="autoguard")
    return out


# ---------------------------------------------------------------------------
def build(f, root):
    key = f["key"]
    spec = f["spec"]
    out_dir = os.path.join(root, "chars", key)
    os.makedirs(out_dir, exist_ok=True)
    pal = make_palette(spec)
    alt = make_palette(spec, alt=True)

    w = SffWriter()
    w.add_palette(pal.colors, 1, 1)
    w.add_palette(alt.colors, 1, 2)
    fx_pal = w.add_palette(EFFECT_PALETTE, 2, 1)

    joints = {}
    # a fighter may restate shared poses, add frames of its own and replay them
    table = dict(POSES)
    table.update(spec.get("extra_poses", {}))
    for name, pose in spec.get("poses", {}).items():
        table[name] = (table[name][0], table[name][1], pose)
    for name, (group, image, pose) in table.items():
        img, ax, ay, J = render_pose(spec, pose, pal)
        w.add(group, image, img, ax, ay, 0)
        joints[name] = J
    small, large = portraits(spec, pal)
    w.add(9000, 0, small, 0, 0, 0)
    w.add(9000, 1, large, 0, 0, 0)
    w.add(9000, 2, large, 50, 120, 0)

    fx_sprites, fx_actions = effects(f)
    for group, image, img, ax, ay in fx_sprites:
        w.add(group, image, img, ax, ay, fx_pal)
    w.save(os.path.join(out_dir, key + ".sff"))

    reach = f.get("reach", 1.0 if spec.get("weapon") in ("sword",) else 0.8 if spec.get("weapon") else 0.0)

    def frames(seq):
        lines = []
        for pose, ticks, active in seq:
            group, image, _ = table[pose]
            hurt, hit = boxes_for(pose, joints[pose], spec, active, reach)
            if pose in ("lie", "bounce") :
                hurt = hurt[1:]
            lines.append((group, image, ticks, hurt, hit, ""))
        return lines

    air = ["; generated by tools/mh/chargen.py"]
    for n, a in {**A, **spec.get("anims", {})}.items():
        air.append(air_action(n, frames(a["frames"]), a["loop"]))
    # special moves
    for idx, (cmd, kind, name, p) in enumerate(f["specials"]):
        n = SPECIAL_STATE + idx * 100
        seq = {
            "proj": [("cast0", 14, None), ("cast1", 4, None), ("cast1", 22, None)],
            "wave": [("cast0", 16, None), ("sweep1", 4, None), ("crouchmid", 20, None)],
            "sky": [("cast0", 12, None), ("win0", 4, None), ("win0", 24, None)],
            "rush": [("rush0", 12, None), ("rush1", 24, "fhand"), ("crouchmid", 16, None)],
            "rise": [("rise0", 5, None), ("rise1", 14, "fhand"), ("rise1", -1, None)],
            "dive": [("jumpstart", 5, None), ("jumptuck", 16, None), ("dive", -1, "ftoe")],
            "blink": [("cast0", 10, None), ("crouchmid", 12, None), ("stand0", 8, None)],
            "counter": [("counter", 3, None), ("counter", 24, "counter"), ("guard", 18, None)],
            "grab": [("grab", 8, None), ("grab", 8, "fhand"), ("grab", 24, None)],
            "mend": [("cast0", 22, None), ("win1", 20, None), ("stand0", 8, None)],
        }[kind]
        air.append(air_action(n, frames(seq)))
    # severance: a wide, unblockable first frame
    g0, i0, _ = POSES["sev0"]
    h0, _ = boxes_for("sev0", joints["sev0"], spec, None, 0)
    air.append(air_action(3000, [(g0, i0, 30, h0, [(-10, -150, 160, 0)], "")]))
    air.append(air_action(3001, frames([("sev1", 40, None), ("sev2", -1, None)])))

    def victim(n, seq):
        """Actions played on the *opponent's* sprites during throws/severances."""
        lines = []
        for pose, ticks in seq:
            g, i, _ = POSES[pose]
            lines.append((g, i, ticks, [], [], ""))
        air.append(air_action(n, lines))

    victim(820, [("hit_hard", 14), ("air_hit", 10), ("fall", -1)])
    victim(3010, [("hit_hi", 20), ("hit_lo", -1)])
    victim(3030, [("lose", -1)])
    air += fx_actions
    open(os.path.join(out_dir, key + ".air"), "w").write("\n".join(air))

    cns = "; generated by tools/mh/chargen.py -- edit tools/mh/fighters.py instead\n"
    cns += constants(f) + normal_states(spec) + throw_states()
    for idx, s in enumerate(f["specials"]):
        cns += special_states(f, idx, s)
    cns += severance_states(f) + presentation_states() + ai_states(f) + upkeep_states()
    open(os.path.join(out_dir, key + ".cns"), "w").write(cns)
    open(os.path.join(out_dir, key + ".cmd"), "w").write(cmd_file(f))

    synth.char_sounds(os.path.join(out_dir, key + ".snd"), f.get("voice", 150),
                      sum(map(ord, key)))

    ending = "intro.def" if False else "ending.def"
    open(os.path.join(out_dir, key + ".def"), "w").write(f"""; {f['name']} - {f['title']}
[Info]
name = "{key}"
displayname = "{f['name']}"
versiondate = 12,24,2026
mugenversion = 1.0
author = "Min-Hapi project"
pal.defaults = 1,2
localcoord = 320,224

[Files]
cmd = {key}.cmd
cns = {key}.cns
st = {key}.cns
stcommon = common1.cns
sprite = {key}.sff
anim = {key}.air
sound = {key}.snd

[Arcade]
ending.storyboard = {ending}

[Palette Keymap]
x = 1
y = 2
""")
    return dict(joints=joints, small=small, large=large, pal=pal)
