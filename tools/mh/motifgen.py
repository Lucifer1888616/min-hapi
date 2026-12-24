"""Front end: menus, select screen, lifebars, announcer, storyboards."""
import os
import numpy as np
from PIL import Image
from . import font, synth
from .fighters import F, BY_KEY
from .palette import BAYER4, snap
from .sff import SffWriter
from .stagegen import STAGES, sky, far, mid, floor, palette, compose, dither, particles, FLOOR

WHITE = "255,255,255"


def text_art(s, scale, ramp_idx, shadow_idx):
    g = font.glyphs()
    w = len(s) * 6 * scale
    img = np.zeros((7 * scale + scale, w + scale), np.uint8)
    for i, ch in enumerate(s):
        if ch == " ":
            continue
        big = np.kron(g[ch], np.ones((scale, scale))).astype(bool)
        x = i * 6 * scale
        img[scale:scale + 7 * scale, x + scale:x + 6 * scale][big] = shadow_idx
        face = img[:7 * scale, x:x + 5 * scale]
        for y in range(7 * scale):
            face[y][big[y]] = ramp_idx[min(len(ramp_idx) - 1, y * len(ramp_idx) // (7 * scale))]
    return img


def system_art(out, portraits):
    """system.sff: title backdrop, logo, panels, cursors."""
    w = SffWriter()
    rng = np.random.default_rng(77)
    pal = palette((4, 2, 20), (80, 30, 90), (170, 140, 90), (90, 60, 50), (255, 200, 40))
    p = w.add_palette(pal, 1, 1)
    title = compose({0: (np.array(sky(rng, (160, 92, 46, "eclipse"), 160)),), 1: (np.array(far("pyramids", rng)),),
                     2: (np.array(mid("temple", rng)),), 3: (np.array(floor("tiles", rng)),)})
    w.add(100, 0, title, 0, 0, p)
    dim = np.array(sky(rng, None, 90))
    w.add(100, 1, dim[:, 40:360], 0, 0, p)
    vs = compose({0: (np.array(sky(rng, (200, 70, 30, "moon"), 40)),), 1: (np.array(far("spires", rng)),),
                  2: (np.array(mid("columns", rng)),), 3: (np.array(floor("slabs", rng)),)})
    w.add(100, 2, vs, 0, 0, p)

    lp = w.add_palette([(255, 0, 255), (20, 0, 30), (255, 255, 219), (255, 219, 109), (255, 182, 36), (219, 109, 0),
                        (146, 36, 0), (146, 255, 219), (36, 182, 146), (0, 109, 109)], 1, 2)
    a = text_art("MIN-HAPI", 5, [2, 2, 3, 3, 4, 5, 6], 1)
    b = text_art("REALM OF THE ARCHONS", 2, [7, 7, 8, 9], 1)
    logo = np.zeros((a.shape[0] + b.shape[0] + 6, max(a.shape[1], b.shape[1])), np.uint8)
    logo[:a.shape[0], (logo.shape[1] - a.shape[1]) // 2:][:, :a.shape[1]] = a
    logo[a.shape[0] + 6:, (logo.shape[1] - b.shape[1]) // 2:][:, :b.shape[1]] = b
    w.add(110, 0, logo, logo.shape[1] // 2, 0, lp)

    up = w.add_palette([(255, 0, 255), (10, 4, 16), (36, 24, 56), (73, 46, 92), (146, 109, 46), (219, 182, 73),
                        (255, 255, 182), (219, 36, 36), (36, 109, 219), (36, 182, 73), (109, 0, 0), (255, 146, 0)], 1, 3)

    def frame(wd, ht, fill, edge, hi):
        im = np.full((ht, wd), fill, np.uint8)
        if fill:
            bay = np.tile(BAYER4, (ht // 4 + 1, wd // 4 + 1))[:ht, :wd]
            im[bay < np.linspace(0.6, 0.0, ht)[:, None]] = fill + 1
        im[0, :] = im[-1, :] = im[:, 0] = im[:, -1] = edge
        im[1, 1:-1] = im[1:-1, 1] = hi
        return im

    def cursor(c):
        im = np.zeros((30, 30), np.uint8)
        for t in (0, 1):
            im[t, :] = im[-1 - t, :] = im[:, t] = im[:, -1 - t] = c
        im[0, 8:22] = im[-1, 8:22] = im[8:22, 0] = im[8:22, -1] = 0
        return im

    w.add(150, 0, frame(28, 28, 2, 4, 3), 0, 0, up)          # select cell
    w.add(160, 0, cursor(7), 1, 1, up)                        # p1 cursor
    w.add(161, 0, cursor(8), 1, 1, up)                        # p2 cursor
    w.add(162, 0, cursor(6), 1, 1, up)                        # flash
    w.add(170, 0, frame(96, 118, 2, 4, 3), 0, 0, up)          # big portrait panel
    w.add(180, 0, frame(320, 20, 2, 4, 3), 0, 0, up)          # header bar
    q = np.full((28, 28), 2, np.uint8)
    g = np.kron(font.glyphs()["?"], np.ones((3, 3))).astype(bool)
    q[4:25, 7:22][g] = 5
    w.add(151, 0, q, 0, 0, up)
    w.save(os.path.join(out, "data", "system.sff"))


def icon(out):
    """Window icon, rendered from Min-Hapi's own portrait."""
    from .chargen import portraits
    from .rig import make_palette
    spec = BY_KEY["minhapi"]["spec"]
    pal = make_palette(spec)
    small, _ = portraits(spec, pal)
    im = Image.fromarray(small, "P")
    im.putpalette(sum((list(c) for c in pal.colors), []))
    im.info["transparency"] = 0
    d = os.path.join(out, "external", "icons")
    os.makedirs(d, exist_ok=True)
    im.convert("RGBA").resize((252, 252) if im.width != 28 else (im.width * 9, im.height * 9), Image.NEAREST).save(
        os.path.join(d, "minhapi.png"))


def menu_sounds(path):
    t = synth.t_
    move = synth.norm(synth.fm(660, 0.06, ratio=2, index=1.5, d=0.02, s=0), 0.35)
    done = synth.norm(np.concatenate([synth.fm(520, 0.07, ratio=2, index=2, d=0.05), synth.fm(780, 0.18, ratio=2, index=2, d=0.1, s=0)]), 0.5)
    cancel = synth.norm(synth.fm(180, 0.14, ratio=1.4, index=3, d=0.08, s=0), 0.5)
    gong = synth.norm(synth.fm(130, 1.2, ratio=1.41, index=5, d=0.6, s=0, mod_d=0.8), 0.7)
    synth.write_snd(path, [(100, 0, synth.pcm(move)), (100, 1, synth.pcm(done)), (100, 2, synth.pcm(cancel)),
                           (100, 3, synth.pcm(gong))])


MENU = [("arcade", "ARCADE TOURNAMENT"), ("storymode", "STORY CAMPAIGN"), ("versus", "LOCAL VERSUS"),
        ("menunetplay", "ONLINE VERSUS"), ("survival", "SURVIVAL"), ("bossrush", "BOSS CHALLENGE"),
        ("tournament", "TOURNAMENT MODE"), ("freebattle", "CUSTOM MATCH"), ("training", "TRAINING"),
        ("watch", "CPU VERSUS CPU"), ("encyclopedia", "ENCYCLOPEDIA"), ("archives", "SACRED ARCHIVES"),
        ("gallery", "GALLERY"), ("options", "OPTIONS"), ("exit", "EXIT")]


def system_def(path):
    items = ""
    for key, label in MENU:
        if key == "menunetplay":
            items += f"menu.itemname.menunetplay = {label}\n"
            items += ("menu.itemname.menunetplay.serverhost = HOST GAME\n"
                      "menu.itemname.menunetplay.serverjoin = JOIN GAME\n"
                      "menu.itemname.menunetplay.serverjoin.joinadd = NEW ADDRESS\n"
                      "menu.itemname.menunetplay.serverjoin.back = BACK\n"
                      "menu.itemname.menunetplay.back = BACK\n"
                      "; shown once two players are connected\n"
                      "menu.itemname.server.netplayversus = VERSUS\n"
                      "menu.itemname.server.back = DISCONNECT\n")
        elif key == "storymode":
            items += f"menu.itemname.storymode = {label}\nmenu.itemname.storymode.storymode_back = BACK\n"
        else:
            items += f"menu.itemname.{key} = {label}\n"

    def music(n):
        return f"{n}.bgm = sound/{n}.ogg\n{n}.bgm.volume = 70\n"

    lc = "localcoord = 320,224"
    open(path, "w").write(f"""; generated by tools/mh/motifgen.py
[Info]
name = "Min-Hapi: Realm of the Archons"
author = "Min-Hapi project"
versiondate = 12,24,2026
mugenversion = 1.0
localcoord = 320,224

[Files]
spr = system.sff
snd = system.snd
logo.storyboard =
intro.storyboard = intro.def
select = select.def
fight = fight.def
font0 = mh-small.def
font1 = mh-big.def
font2 = mh-gold.def
glyphs =

[Music]
{music('title')}{music('select')}{music('vs')}{music('victory')}
[Title Info]
menu.pos = 160, 92
menu.item.font = mh-small.def, 0, 0
menu.item.active.font = mh-gold.def, 0, 0
menu.item.spacing = 0, 11
menu.item.localcoord = 320,224
menu.item.active.localcoord = 320,224
menu.localcoord = 320,224
menu.window.margins.y = 0, 0
menu.window.visibleitems = 10
menu.boxcursor.visible = 1
menu.boxcursor.coords = -72, -1, 72, 9
menu.boxcursor.col = 73, 36, 110
menu.boxcursor.alpharange = 96, 160, 3, 96, 96
cursor.move.snd = 100, 0
cursor.done.snd = 100, 1
cancel.snd = 100, 2
footer.title.text =
footer.info.text =
footer.version.text = PROTOTYPE 0.1
footer.version.font = mh-small.def, 0, -1
footer.version.offset = 317, 219
footer.version.localcoord = 320,224
footer.overlay.alpha = 0, 256
connecting.host.font = mh-small.def, 0, 1
connecting.join.font = mh-small.def, 0, 1

[TitleBGdef]
bgclearcolor = 0,0,0
[TitleBG 0]
type = normal
spriteno = 100, 0
start = -160, 0
[TitleBG 1]
type = normal
spriteno = 110, 0
start = 0, 12
mask = 1
[TitleBG embers]
type = anim
actionno = 200
start = 0, 20
mask = 1
trans = add

[Begin Action 200]
120,0, 0,0, 7
120,1, 0,0, 7
120,2, 0,0, 7
120,3, 0,0, 7
120,4, 0,0, 7
120,5, 0,0, 7
120,6, 0,0, 7
120,7, 0,0, 7


[Select Info]
rows = 3
columns = 8
pos = 46, 136
cell.size = 28, 28
cell.spacing = 1, 1
cell.bg.spr = 150, 0
cell.random.spr = 151, 0
cell.random.switchtime = 4
localcoord = 320,224
portrait.spr = 9000, 0
portrait.offset = 0, 0
p1.cursor.startcell = 0, 1
p1.cursor.active.spr = 160, 0
p1.cursor.done.spr = 162, 0
p1.cursor.move.snd = 100, 0
p1.cursor.done.snd = 100, 1
p2.cursor.startcell = 0, 7
p2.cursor.active.spr = 161, 0
p2.cursor.done.spr = 162, 0
p2.cursor.blink = 1
p2.cursor.move.snd = 100, 0
p2.cursor.done.snd = 100, 1
random.move.snd = 100, 0
p1.face.spr = 9000, 1
p1.face.offset = 6, 14
p1.face.scale = .9, .9
p1.face.window = 0, 0, 111, 119
p2.face.spr = 9000, 1
p2.face.offset = 314, 14
p2.face.facing = -1
p2.face.scale = .9, .9
p2.face.window = 208, 0, 319, 119
p1.name.font = mh-gold.def, 0, 1
p1.name.offset = 6, 122
p2.name.font = mh-gold.def, 0, -1
p2.name.offset = 314, 122
title.offset = 160, 11
title.font = mh-small.def, 0, 0
title.text.arcade = ARCADE TOURNAMENT
title.text.versus = VERSUS
title.text.teamversus = TEAM VERSUS
title.text.survival = SURVIVAL
title.text.training = TRAINING
title.text.freebattle = CUSTOM MATCH
title.text.watch = CPU VERSUS CPU
record.font = mh-small.def, 0, 0
record.offset = 160, 14
timer.font = mh-small.def, 0, -1
stage.pos = 160, 60
stage.active.font = mh-gold.def, 0, 0
stage.active2.font = mh-small.def, 0, 0
stage.done.font = mh-gold.def, 0, 0
stage.text = STAGE %i
stage.random.text = RANDOM STAGE
stage.portrait.spr = 9000, 0
stage.portrait.offset = -20, -36
stage.move.snd = 100, 0
stage.done.snd = 100, 1
cancel.snd = 100, 2
p1.teammenu.pos = 6, 60
p1.teammenu.item.font = mh-small.def, 0, 1
p1.teammenu.item.active.font = mh-gold.def, 0, 1
p2.teammenu.pos = 314, 60
p2.teammenu.item.font = mh-small.def, 0, -1
p2.teammenu.item.active.font = mh-gold.def, 0, -1
p1.teammenu.selftitle.font = mh-gold.def, 0, 1
p1.teammenu.enemytitle.font = mh-gold.def, 0, 1
p2.teammenu.selftitle.font = mh-gold.def, 0, -1
p2.teammenu.enemytitle.font = mh-gold.def, 0, -1

[SelectBGdef]
bgclearcolor = 0,0,0
[SelectBG 0]
type = normal
spriteno = 100, 1
start = -160, 0

[VS Screen]
time = 150
match.text = GATE %i
match.font = mh-gold.def, 0, 0
match.offset = 160, 12
p1.spr = 9000, 1
p1.offset = 20, 40
p1.scale = 1.1, 1.1
p1.window = 0, 0, 159, 223
p2.spr = 9000, 1
p2.offset = 300, 40
p2.facing = -1
p2.scale = 1.1, 1.1
p2.window = 160, 0, 319, 223
p1.name.font = mh-big.def, 0, 1
p1.name.offset = 8, 190
p2.name.font = mh-big.def, 0, -1
p2.name.offset = 312, 190

[VersusBGdef]
bgclearcolor = 0,0,0
[VersusBG 0]
type = normal
spriteno = 100, 2
start = -160, 0

[Victory Screen]
enabled = 1
time = 420
p1.spr = 9000, 1
p1.offset = 20, 24
p1.scale = 1.1, 1.1
p2.spr = -1, 0
p1.name.font = mh-gold.def, 0, 1
p1.name.offset = 16, 168
winquote.text = THE GATE IS OPEN.
winquote.font = mh-small.def, 0, 1
winquote.offset = 16, 184
winquote.textwrap = w
winquote.window = 12, 180, 308, 222

[VictoryBGdef]
bgclearcolor = 0,0,0
[VictoryBG 0]
type = normal
spriteno = 100, 1
start = -160, 0

[Option Info]
title.font = mh-gold.def, 0, 0
title.offset = 160, 8
menu.pos = 90, 30
menu.item.font = mh-small.def, 0, 1
menu.item.active.font = mh-gold.def, 0, 1
menu.item.value.font = mh-small.def, 0, -1
menu.item.value.active.font = mh-gold.def, 0, -1
menu.item.selected.font = mh-gold.def, 0, 1
menu.item.selected.active.font = mh-gold.def, 0, 1
menu.item.info.font = mh-small.def, 0, -1
menu.item.info.active.font = mh-gold.def, 0, -1
menu.item.spacing = 150, 11
menu.window.visibleitems = 14
menu.boxcursor.coords = -5, -1, 155, 9
keymenu.item.font = mh-small.def, 0, 1
keymenu.item.active.font = mh-gold.def, 0, 1
keymenu.item.value.font = mh-small.def, 0, -1
keymenu.item.value.active.font = mh-gold.def, 0, -1
cursor.move.snd = 100, 0
cursor.done.snd = 100, 1
cancel.snd = 100, 2

[OptionBGdef]
bgclearcolor = 0,0,0
[OptionBG 0]
type = normal
spriteno = 100, 1
start = -160, 0

[Pause Menu]
title.font = mh-gold.def, 0, 0
menu.item.font = mh-small.def, 0, 1
menu.item.active.font = mh-gold.def, 0, 1
menu.item.value.font = mh-small.def, 0, -1
menu.item.value.active.font = mh-gold.def, 0, -1

[Continue Screen]
pos = 160, 112
continue.font = mh-big.def, 0, 0

[Hiscore Info]
title.font = mh-gold.def, 0, 0
""" + "")
    with open(path, "a") as f:
        f.write("\n[Title Info]\n" + items) if False else None
    s = open(path).read().replace("[Title Info]\n", "[Title Info]\n" + items, 1)
    open(path, "w").write(s)


def native_coords(system_def_path, defaults_path):
    """The engine's built-in motif places every element in 320x240 space; restate
    each one in 320x224 so pixel fonts are never resampled."""
    wanted, sec = {}, None
    for line in open(defaults_path, encoding="utf-8-sig"):
        line = line.strip()
        if line.startswith("["):
            sec = line
        elif "localcoord" in line and "=" in line and not line.startswith(";"):
            key, val = (p.strip() for p in line.split("=", 1))
            if key.endswith("localcoord") and val.replace(" ", "") == "320,240":
                wanted.setdefault(sec, []).append(key)
    out, done = [], set()
    for line in open(system_def_path):
        out.append(line)
        head = line.strip()
        if head in wanted and head not in done:
            done.add(head)
            out += ["%s = 320,224\n" % k for k in wanted[head]]
    for head, keys in wanted.items():
        if head not in done:
            out += ["\n" + head + "\n"] + ["%s = 320,224\n" % k for k in keys]
    open(system_def_path, "w").write("".join(out))


def fight_screen(out):
    w = SffWriter()
    p = w.add_palette([(255, 0, 255), (10, 4, 16), (73, 0, 0), (182, 36, 0), (219, 182, 36), (255, 255, 146),
                       (146, 109, 46), (219, 182, 73), (73, 46, 92), (36, 182, 146), (255, 36, 36)], 1, 1)

    def bar(fill_hi, fill_lo, edge=True):
        im = np.zeros((9, 122), np.uint8)
        im[1:8, 1:121] = fill_lo
        im[1:4, 1:121] = fill_hi
        return im

    bg = np.zeros((11, 126), np.uint8)
    bg[:, :] = 6
    bg[1:10, 1:125] = 1
    bg[2:9, 2:124] = 2
    w.add(10, 0, bg, 0, 0, p)
    w.add(11, 0, bar(3, 10)[:, 1:121][1:8], 0, 0, p)    # recoverable damage
    w.add(12, 0, bar(5, 4)[:, 1:121][1:8], 0, 0, p)     # life
    face = np.full((28, 28), 1, np.uint8)
    face[0, :] = face[-1, :] = face[:, 0] = face[:, -1] = 6
    w.add(20, 0, face, 0, 0, p)
    gem = np.array(Image.new("L", (7, 7), 0))
    for y in range(7):
        for x in range(7):
            d = abs(x - 3) + abs(y - 3)
            gem[y, x] = 9 if d < 3 else 7 if d == 3 else 0
    off = gem.copy()
    off[off == 9] = 8
    w.add(30, 0, off, 0, 0, p)
    w.add(31, 0, gem, 0, 0, p)
    w.save(os.path.join(out, "data", "fight.sff"))

    ann = {"r1": "THE FIRST GATE", "final": "THE LAST GATE", "fight": "CONTEND", "ko": "FALLEN"}
    t = synth.t_

    def stab(f, d=0.8):
        return synth.norm(synth.fm(f, d, ratio=1.0, index=5, a=0.01, d=0.3, s=0.2) + synth.fm(f * 1.5, d, ratio=2, index=3, d=0.2, s=0.1), 0.7)

    synth.write_snd(os.path.join(out, "data", "fight.snd"),
                    [(1, 0, synth.pcm(stab(146))), (1, 1, synth.pcm(stab(196, 0.5))), (2, 0, synth.pcm(stab(73, 1.2))),
                     (3, 0, synth.pcm(stab(261)))])
    side = ""
    for pn, x, al, d in (("p1", 30, 1, 1), ("p2", 290, -1, -1)):
        side += f"""{pn}.pos = {x}, 10
{pn}.range.x = {0 if d > 0 else 0}, {119 * d}
"""
    bars = f"""[Lifebar]
p1.pos = 143, 10
p1.bg0.spr = 10, 0
p1.bg0.offset = -123, -2
p1.mid.spr = 11, 0
p1.mid.offset = -121, 0
p1.front.spr = 12, 0
p1.front.offset = -121, 0
p1.range.x = -1, -120
p2.pos = 177, 10
p2.bg0.spr = 10, 0
p2.bg0.offset = -3, -2
p2.mid.spr = 11, 0
p2.mid.offset = -1, 0
p2.front.spr = 12, 0
p2.front.offset = -1, 0
p2.range.x = 0, 119
"""
    open(os.path.join(out, "data", "fight.def"), "w").write(f"""; generated by tools/mh/motifgen.py
[Info]
name = "Min-Hapi fight screen"
localcoord = 320,224

[Files]
sff = fight.sff
snd = fight.snd
font1 = mh-small.def
font2 = mh-big.def
font3 = mh-gold.def

{bars}
[Face]
p1.pos = 1, 3
p1.bg.spr = 20, 0
p1.face.spr = 9000, 0
p1.face.offset = 0, 0
p2.pos = 291, 3
p2.bg.spr = 20, 0
p2.face.spr = 9000, 0
p2.face.offset = 28, 0
p2.face.facing = -1

[Name]
p1.pos = 32, 29
p1.name.font = 1, 0, 1
p2.pos = 288, 29
p2.name.font = 1, 0, -1

[Time]
pos = 160, 22
counter.font = 2, 0, 0
framespercount = 60

[WinIcon]
p1.pos = 132, 26
p1.iconoffset = -9, 0
p2.pos = 182, 26
p2.iconoffset = 9, 0
p1.n.spr = 31, 0
p1.s.spr = 31, 0
p1.h.spr = 31, 0
p1.throw.spr = 31, 0
p1.c.spr = 31, 0
p1.t.spr = 31, 0
p1.suicide.spr = 31, 0
p1.teammate.spr = 31, 0
p1.perfect.spr = 30, 0
p2.n.spr = 31, 0
p2.s.spr = 31, 0
p2.h.spr = 31, 0
p2.throw.spr = 31, 0
p2.c.spr = 31, 0
p2.t.spr = 31, 0
p2.suicide.spr = 31, 0
p2.teammate.spr = 31, 0
p2.perfect.spr = 30, 0

[Combo]
pos = 6, 60
start.x = -80
counter.font = 2, 0, 1
counter.shake = 1
text.text = HITS
text.font = 3, 0, 1
text.offset = 6, 4
displaytime = 60

[Round]
match.wins = 2
match.maxdrawgames = 1
start.waittime = 30
pos = 160, 80
round.time = 30
round.sndtime = 0
round.default.text = GATE %i
round.default.font = 2, 0, 0
round.default.displaytime = 60
round.default.snd = 1, 0
round.final.text = THE LAST GATE
round.final.font = 2, 0, 0
round.final.displaytime = 70
round.final.snd = 1, 0
fight.time = 0
fight.sndtime = 0
fight.text = CONTEND!
fight.font = 2, 0, 0
fight.displaytime = 40
fight.snd = 1, 1
callfight.time = 70
ctrl.time = 30
ko.text = FALLEN
ko.font = 2, 0, 0
ko.displaytime = 90
ko.snd = 2, 0
dko.text = BOTH FALL
dko.font = 2, 0, 0
dko.displaytime = 90
to.text = THE HOUR ENDS
to.font = 2, 0, 0
to.displaytime = 90
slow.time = 60
slow.fadetime = 30
slow.speed = .3
over.waittime = 45
over.hittime = 10
over.wintime = 45
over.forcewintime = 400
over.time = 160
win.time = 60
win.text = %s PREVAILS
win.font = 2, 0, 0
win.displaytime = 90
win.snd = 3, 0
draw.text = THE SCALES BALANCE
draw.font = 3, 0, 0
draw.displaytime = 90
p1.n.text =
""")
    # team layouts reuse the single-fighter elements
    path = os.path.join(out, "data", "fight.def")
    text = open(path).read()
    extra = ""
    for name in ("Lifebar", "Face", "Name"):
        body = text.split("\n[%s]\n" % name, 1)[1].split("\n[", 1)[0]
        for team in ("Simul", "Turns"):
            extra += "\n[%s %s]\n%s\n" % (team, name, body)
    # no meters are shown for these, but the engine still needs the sections
    for name in ("Powerbar", "Guardbar", "Stunbar"):
        for team in ("", "Simul ", "Turns ", "Tag "):
            extra += "\n[%s%s]\np1.pos = 0,0\np2.pos = 0,0\n" % (team, name)
    open(path, "w").write(text + extra)


def scene(path, spr, bgm, pages):
    """A simple storyboard: one backdrop, one page of text per scene."""
    out = f"; generated\n[SceneDef]\nspr = {spr}\nlocalcoord = 320,224\nstartscene = 0\nfont0 = mh-small.def\nfont1 = mh-gold.def\n"
    for i, (head, body) in enumerate(pages):
        body = body.replace('"', "'")
        out += f"""
[Scene {i}]
fadein.time = 20
fadeout.time = 20
clearcolor = 0,0,0
end.time = 1500
{f'bgm = {bgm}' if i == 0 and bgm else ''}
layer0.spriteno = 100, {1 if i else 0}
layer0.offset = 0, 0
layer0.localcoord = 320,224
layer1.text = "{head}"
layer1.font = 1, 0, 0
layer1.localcoord = 320,224
layer1.offset = 160, 24
layer2.text = "{body}"
layer2.font = 0, 0, 1
layer2.localcoord = 320,224
layer2.offset = 20, 62
layer2.textwindow = 16, 50, 304, 220
layer2.textwrap = w
layer2.textdelay = 1
"""
    open(path, "w").write(out)


def storyboards(out):
    scene(os.path.join(out, "data", "intro.def"), "system.sff", "", [
        ("THE ENCLOSURE", "There is a universe that believes it is the only one. It was assembled by an intelligence that forgot being assembled, and named itself Creator."),
        ("THE SEVEN GATES", "Each great cycle the seven Archons call a tournament and promise immortality to the victor. What the contest really makes is resonance: fear, hatred and craving, harvested."),
        ("MIN-HAPI", "One has entered who was not sent. She claims no throne. She says only that whatever arose from conditions can cease."),
    ])
    for f in F:
        scene(os.path.join(out, "chars", f["key"], "ending.def"), "../../data/system.sff", "",
              [(f["name"].upper(), f["motive"]), (f["title"].upper(), f["ending"])])


def select_def(path):
    lines = ["; generated by tools/mh/motifgen.py", "[Characters]"]
    stage_keys = [s["key"] for s in STAGES]
    home = {"minhapi": "temple", "kheper": "desert", "asethara": "waters", "ankhsekh": "reincarnation",
            "eryndor": "citadel", "vaelith": "garden", "sethrak": "mars", "kharzun": "cube", "xilith": "mantid",
            "nemesis": "simulation", "mordakai": "citadel", "seraphel": "shore", "nekhar": "necropolis",
            "vespera": "simulation", "aurek": "tribunal", "varkhos": "furnace", "nephrax": "garden",
            "khemur": "necropolis", "sathrion": "sea", "morveth": "reincarnation", "zelkara": "tribunal",
            "thamuz": "cube", "aionnull": "throne"}
    for i, f in enumerate(F):
        order = 3 if f["key"] == "aionnull" else 2 if f.get("archon") else 1
        line = f"{f['key']}, stages/{home[f['key']]}.def, order={order}"
        if f["key"] == "aionnull":
            line += ", includestage=0"
        if f.get("locked"):
            line += f", hidden=2, unlock = mh.unlocked('{f['key']}')"
        lines.append(line)
    lines += ["randomselect", "", "[ExtraStages]"] + [f"stages/{k}.def" for k in stage_keys]
    lines += ["", "[Options]", "arcade.maxmatches = 6,2,1", "team.maxmatches = 3,1,1", "timeattack.maxmatches = 6,2,1",
              "survival.maxmatches = -1,0,0", "", "[StoryMode]",
              "name = liberator", "displayname = THE LIBERATOR", "path = external/mh/story_liberator.lua", "",
              "name = revolutionary", "displayname = THE REVOLUTIONARY", "path = external/mh/story_revolutionary.lua", "",
              "name = prince", "displayname = THE HEIR OF MARS", "path = external/mh/story_prince.lua", ""]
    open(path, "w").write("\n".join(lines) + "\n")


def build(out, engine=None):
    data = os.path.join(out, "data")
    os.makedirs(data, exist_ok=True)
    os.makedirs(os.path.join(out, "sound"), exist_ok=True)
    os.makedirs(os.path.join(out, "font"), exist_ok=True)
    font.build(os.path.join(out, "font", "mh-small.def"), 1, (255, 255, 255), (146, 182, 219))
    font.build(os.path.join(out, "font", "mh-gold.def"), 1, (255, 255, 146), (219, 109, 0))
    font.build(os.path.join(out, "font", "mh-big.def"), 2, (255, 255, 182), (182, 36, 0))
    # engine defaults name these fonts; point them at ours
    import shutil
    for alias in ("Open_Sans.def",):
        shutil.copy(os.path.join(out, "font", "mh-small.def"), os.path.join(out, "font", alias))
    system_art(out, None)
    menu_sounds(os.path.join(data, "system.snd"))
    icon(out)
    system_def(os.path.join(data, "system.def"))
    engine = engine or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "build", "engine")
    native_coords(os.path.join(data, "system.def"), os.path.join(engine, "src", "resources", "defaultMotif.ini"))
    fight_screen(out)
    select_def(os.path.join(data, "select.def"))
    storyboards(out)
    for i, (name, bpm, root, scale, style) in enumerate((("title", 84, 50, "hijaz", "ritual"), ("select", 112, 45, "phrygian", "industrial"),
                                                          ("vs", 126, 43, "double", "march"), ("victory", 92, 55, "hijaz", "ritual"))):
        synth.song(os.path.join(out, "sound", name + ".ogg"), 900 + i, bpm, root, scale, 12, style)
