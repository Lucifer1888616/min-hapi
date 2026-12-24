"""Shared pose library.  Angles in degrees: 0 = hanging down, 90 = forward.

Every fighter uses the same pose names and sprite numbers, so throws can animate
any victim with their own art.
"""


def P(lean=4, head=0, fa=(30, 150), ba=(55, 160), fl=(24, 2), bl=(-22, -30),
      lift=0, roll=0, x=0, fx=None, mouth=0):
    return dict(lean=lean, head=head, fa=fa, ba=ba, fl=fl, bl=bl, lift=lift,
                roll=roll, x=x, fx=fx)


POSES = {}


def add(name, group, image, pose):
    POSES[name] = (group, image, dict(pose, name=name))


# idle breathing
for i, d in enumerate((0, 1, 2, 1)):
    add("stand%d" % i, 0, i, P(lean=4 + d, fa=(30 + d * 2, 148 - d * 3), ba=(55 + d, 160 - d * 4),
                              fl=(24 + d, 2), bl=(-22 - d, -30)))
_walk = [((34, 12), (-26, -38)), ((18, 8), (-12, -34)), ((2, -2), (2, -46)),
         ((-14, -30), (22, -6)), ((-24, -34), (32, 14)), ((8, -30), (4, -6))]
for i, (fl, bl) in enumerate(_walk):
    add("walk%d" % i, 20, i, P(lean=6, fl=fl, bl=bl, fa=(32, 145), ba=(56, 158)))
add("crouchmid", 10, 0, P(lean=14, fa=(36, 150), ba=(56, 160), fl=(58, -14), bl=(-4, -66)))
add("crouch", 11, 0, P(lean=20, head=-6, fa=(40, 155), ba=(62, 165), fl=(96, -20), bl=(14, -96)))
add("jumpstart", 40, 0, P(lean=16, fa=(10, 90), ba=(40, 120), fl=(62, -18), bl=(0, -70)))
add("jumpup", 41, 0, P(lean=2, fa=(60, 160), ba=(100, 170), fl=(40, -20), bl=(-6, -50), lift=4))
add("jumpdown", 41, 1, P(lean=8, fa=(70, 130), ba=(30, 110), fl=(22, -6), bl=(-16, -36), lift=2))
add("jumptuck", 42, 0, P(lean=22, fa=(50, 140), ba=(70, 150), fl=(100, -30), bl=(60, -70), lift=10))
for i, (fl, bl, fa, ba) in enumerate([((55, 20), (-40, -80), (-20, 60), (70, 150)),
                                      ((20, -40), (10, -20), (20, 100), (40, 130)),
                                      ((-40, -80), (55, 20), (70, 150), (-20, 60)),
                                      ((10, -20), (20, -40), (40, 130), (20, 100))]):
    add("run%d" % i, 100, i, P(lean=24, head=-10, fl=fl, bl=bl, fa=fa, ba=ba, lift=2))
add("hopback", 105, 0, P(lean=-10, fa=(50, 140), ba=(70, 150), fl=(45, -5), bl=(5, -55), lift=8))
add("guard", 130, 0, P(lean=-6, head=8, fa=(52, 172), ba=(68, 178), fl=(22, -4), bl=(-24, -34)))
add("cguard", 131, 0, P(lean=8, head=4, fa=(60, 172), ba=(76, 178), fl=(96, -20), bl=(14, -96)))
add("aguard", 132, 0, P(lean=-4, fa=(55, 170), ba=(70, 176), fl=(70, -30), bl=(30, -60), lift=8))

# standing attacks
add("lp0", 200, 0, P(lean=8, fa=(10, 140), ba=(55, 158)))
add("lp1", 200, 1, P(lean=12, fa=(88, 90), ba=(30, 165), fl=(30, 4), x=2))
add("hp0", 210, 0, P(lean=-8, fa=(50, 160), ba=(-40, 100), fl=(20, 0)))
add("hp1", 210, 1, P(lean=26, head=-10, fa=(-10, 120), ba=(94, 92), fl=(44, 6), bl=(-30, -34), x=5))
add("hp2", 210, 2, P(lean=14, fa=(20, 135), ba=(70, 130), fl=(32, 4)))
add("lk0", 230, 0, P(lean=-4, fl=(62, -30), bl=(-10, -16)))
add("lk1", 230, 1, P(lean=-12, fl=(74, 68), bl=(-10, -14), fa=(10, 120)))
add("hk0", 240, 0, P(lean=-10, fl=(88, -34), bl=(-6, -10), fa=(20, 120), ba=(60, 150)))
add("hk1", 240, 1, P(lean=-34, head=18, fl=(118, 112), bl=(-8, -12), fa=(-30, 40), ba=(40, 130)))
add("hk2", 240, 2, P(lean=-14, fl=(60, 10), bl=(-8, -14)))
# crouching attacks
add("clp", 400, 0, P(lean=22, fa=(88, 90), ba=(50, 165), fl=(96, -20), bl=(14, -96)))
add("upper0", 410, 0, P(lean=34, head=-14, fa=(-20, 70), ba=(60, 160), fl=(96, -20), bl=(14, -96)))
add("upper1", 410, 1, P(lean=-10, head=14, fa=(150, 172), ba=(10, 100), fl=(28, 0), bl=(-20, -28), lift=3))
add("clk", 430, 0, P(lean=6, fa=(30, 140), ba=(50, 150), fl=(84, 86), bl=(14, -96)))
add("sweep0", 440, 0, P(lean=30, fa=(10, 40), ba=(60, 140), fl=(100, -40), bl=(10, -100)))
add("sweep1", 440, 1, P(lean=-28, head=14, fa=(-40, 10), ba=(30, 120), fl=(84, 88), bl=(40, -100)))
# air attacks
add("jp", 600, 0, P(lean=20, fa=(62, 66), ba=(40, 150), fl=(70, -30), bl=(20, -70), lift=14))
add("jk", 630, 0, P(lean=-18, fa=(20, 110), ba=(60, 150), fl=(68, 66), bl=(60, -80), lift=14))
# throws
add("grab", 800, 0, P(lean=20, fa=(86, 96), ba=(78, 100), fl=(36, 6), bl=(-30, -36)))
add("throwlift", 810, 0, P(lean=-12, head=10, fa=(150, 170), ba=(140, 165), fl=(30, -4), bl=(-28, -30)))
add("throwdown", 810, 1, P(lean=42, head=-16, fa=(70, 30), ba=(60, 20), fl=(58, -10), bl=(-30, -52)))
add("counter", 700, 0, P(lean=-10, head=6, fa=(100, 176), ba=(40, 96), fl=(40, -6), bl=(-30, -40)))
# specials
add("cast0", 1000, 0, P(lean=-6, fa=(-40, 60), ba=(-20, 70), fl=(34, -2), bl=(-30, -36)))
add("cast1", 1000, 1, P(lean=16, fa=(84, 96), ba=(96, 90), fl=(46, 2), bl=(-34, -40), x=3))
add("rush0", 1100, 0, P(lean=30, head=-12, fa=(-30, 50), ba=(50, 150), fl=(60, -10), bl=(-30, -70)))
add("rush1", 1100, 1, P(lean=56, head=-40, fa=(92, 94), ba=(-70, -40), fl=(30, -30), bl=(-64, -72), lift=8, x=6))
add("rise0", 1200, 0, P(lean=24, fa=(-10, 80), ba=(40, 130), fl=(80, -20), bl=(0, -84)))
add("rise1", 1200, 1, P(lean=-8, head=12, fa=(166, 178), ba=(20, 70), fl=(80, -40), bl=(-4, -20), lift=16))
add("dive", 1300, 0, P(lean=36, head=-20, fa=(-60, -20), ba=(-40, 20), fl=(48, 44), bl=(20, -90), lift=16))
# severance
add("sev0", 3000, 0, P(lean=0, head=10, fa=(110, 160), ba=(130, 170), fl=(20, 0), bl=(-20, -24), fx="charge"))
add("sev1", 3000, 1, P(lean=-8, head=14, fa=(160, 176), ba=(170, 180), fl=(22, 0), bl=(-22, -26), fx="charge2"))
add("sev2", 3000, 2, P(lean=22, fa=(92, 92), ba=(86, 96), fl=(48, 4), bl=(-36, -40), x=4, fx="burst"))
# reactions
add("hit_hi", 5000, 0, P(lean=-18, head=26, fa=(10, 80), ba=(30, 110), fl=(14, -4), bl=(-26, -32)))
add("hit_hard", 5000, 10, P(lean=-32, head=40, fa=(-20, 30), ba=(70, 120), fl=(8, -10), bl=(-32, -36), x=-3))
add("hit_lo", 5010, 0, P(lean=34, head=18, fa=(10, 80), ba=(20, 110), fl=(30, -12), bl=(-8, -36), x=-3))
add("hit_crouch", 5020, 0, P(lean=-4, head=30, fa=(20, 90), ba=(40, 110), fl=(96, -20), bl=(14, -96)))
add("air_hit", 5030, 0, P(lean=-40, head=30, fa=(-60, -20), ba=(100, 140), fl=(70, 0), bl=(30, -40), lift=14))
add("air_rec", 5040, 0, P(lean=-10, fa=(70, 130), ba=(90, 150), fl=(60, -30), bl=(20, -60), lift=10))
add("fall", 5050, 0, P(lean=-6, head=20, roll=68, fa=(-70, -40), ba=(120, 150), fl=(50, 30), bl=(10, -20), lift=10))
add("bounce", 5100, 0, P(lean=0, head=10, roll=90, fa=(-30, 0), ba=(40, 60), fl=(30, 10), bl=(-6, -20), lift=3))
add("lie", 5110, 0, P(lean=2, head=4, roll=90, fa=(-10, 10), ba=(14, 30), fl=(12, 2), bl=(-6, -14)))
add("getup", 5120, 0, P(lean=40, head=-10, fa=(20, 10), ba=(60, 40), fl=(96, -30), bl=(-10, -90)))
add("trip", 5070, 0, P(lean=-20, head=20, roll=36, fa=(-40, 0), ba=(110, 130), fl=(70, 50), bl=(20, -10), lift=8))
# presentation
add("win0", 181, 0, P(lean=-4, head=6, fa=(120, 176), ba=(20, 60), fl=(14, 0), bl=(-14, -18)))
add("win1", 181, 1, P(lean=-8, head=10, fa=(164, 180), ba=(24, 70), fl=(14, 0), bl=(-14, -18), fx="charge"))
add("intro0", 190, 0, P(lean=2, head=12, fa=(34, 168), ba=(44, 172), fl=(10, 0), bl=(-10, -12)))
add("intro1", 190, 1, P(lean=0, head=0, fa=(76, 150), ba=(-30, -10), fl=(16, 0), bl=(-16, -20)))
add("lose", 170, 0, P(lean=22, head=34, fa=(14, 20), ba=(24, 30), fl=(14, -6), bl=(-8, -100)))
