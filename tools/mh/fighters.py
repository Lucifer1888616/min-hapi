"""Roster data: the single place to edit a fighter's look, stats, moves and story.

specials: list of (command, archetype, name, params).  Commands: qcf, qcb, dp.
archetypes: proj wave sky rush rise dive blink counter grab mend
ai: (aggression, defence, zoning) in 0..100
"""

F = []


def fighter(key, name, title, **kw):
    kw.update(key=key, name=name, title=title)
    F.append(kw)


def S(cmd, kind, name, **kw):
    return (cmd, kind, name, kw)


def _minhapi_art():
    """Her own serene stance and gliding walk, with an eight-frame idle."""
    from .poses import P
    poses, extra = {}, {}
    for i in range(8):
        b = [0, 0.5, 1, 1, 0.5, 0, -0.3, -0.3][i]
        pose = dict(P(lean=1 + b * 0.6, head=2, fa=(-24 + b * 3, 38 - b * 5), ba=(46 + b * 2, 112 - b * 4),
                      fl=(13 + b, 0), bl=(-11 - b, -16)), name="stand%d" % i)
        if i < 4:
            poses["stand%d" % i] = pose
        else:
            extra["stand%d" % i] = (0, i, pose)
    walk = [((24, 8), (-18, -26)), ((14, 6), (-8, -26)), ((2, -2), (2, -32)),
            ((-10, -20), (16, -4)), ((-18, -26), (24, 10)), ((6, -22), (4, -4))]
    for i, (fl, bl) in enumerate(walk):
        poses["walk%d" % i] = dict(P(lean=3, head=1, fa=(-22, 40), ba=(46, 114), fl=fl, bl=bl), name="walk%d" % i)
    # raised arms part to either side so they never cross her face
    poses["win0"] = dict(P(lean=-2, head=4, fa=(-96, -150), ba=(96, 150), fl=(12, 0), bl=(-12, -16)), name="win0")
    poses["win1"] = dict(P(lean=-3, head=6, fa=(-112, -164), ba=(112, 164), fl=(12, 0), bl=(-12, -16), fx="charge"), name="win1")
    poses["intro0"] = dict(P(lean=1, head=8, fa=(8, 120), ba=(38, 150), fl=(9, 0), bl=(-9, -12)), name="intro0")
    poses["intro1"] = dict(P(lean=0, head=0, fa=(-60, -20), ba=(70, 120), fl=(12, 0), bl=(-12, -16)), name="intro1")
    anims = {0: dict(frames=[("stand%d" % i, 7, None) for i in range(8)], loop=None)}
    return dict(hero="minhapi", poses=poses, extra_poses=extra, anims=anims)


fighter("minhapi", "Min-Hapi", "The Seven-Armed Liberator",
    spec=dict(height=110, arms=7, female=True, hair="long", head="atef", collar=True, outfit="robe",
              colors=dict(skin=(20, 140, 90), cloth=(232, 230, 214), accent=(36, 100, 200), eye=(255, 219, 40)),
              alt=dict(skin=(30, 120, 140), accent=(170, 40, 60)), **_minhapi_art()),
    life=940, speed=2.3, jump=-8.6, power=100, defence=95, air_jumps=1,
    specials=[S("qcf", "proj", "Living Waters", speed=4.2, dmg=80), S("qcb", "counter", "Seven-Fold Equilibrium"),
              S("dp", "rise", "Lotus of Discernment", dmg=110)],
    sev=("Unmaking of the Mask", "Release from the Enclosure"), ai=(45, 80, 55), archon=False, locked=True,
    voice=330,
    strengths="Answers everything: projectile, counter and anti-air. Air jump.",
    weaknesses="Lower health and defence. Rewards patience, punishes mashing.",
    bio="The Emerald Goddess entered the Enclosure by her own choice. She does not claim to have made it, or anything else. Her seven arms are wisdom, compassion, discernment, self-mastery, equilibrium, restoration and liberation.",
    motive="To show every prisoner, jailers included, that the walls arise from conditions and can therefore cease.",
    ending="Min-Hapi stands before the empty throne and does not sit. The Gates open outward. Those who wish to stay may stay, knowing now that staying is a choice. She walks on toward the Unbound Shore, where there is no one to worship and nothing to defend.")

fighter("kheper", "Kheper-Ra", "Solar Guardian of the Temple",
    spec=dict(height=106, bulk=1.08, head="nemes", collar=True, outfit="kilt", weapon="khopesh",
              colors=dict(skin=(160, 100, 60), cloth=(232, 216, 182), accent=(36, 73, 182)),
              alt=dict(cloth=(146, 36, 36), accent=(219, 170, 40))),
    life=1000, speed=2.2, jump=-8.2, power=104, defence=100,
    specials=[S("qcf", "proj", "Sun Disc", speed=5.0, dmg=75), S("qcb", "rush", "Scarab Charge", dmg=95),
              S("dp", "rise", "Dawn Ascent", dmg=130)],
    sev=("Noon Without Shadow", "The Gentle Evening"), ai=(60, 65, 40), voice=140,
    strengths="Honest fundamentals; a strong anti-air.", weaknesses="Long recovery when the Ascent misses.",
    bio="Last captain of the temple guard. He swore to a sun he later learned was projected on a ceiling.",
    motive="To find out whether an oath made to a false light still binds him.",
    ending="Kheper-Ra lays down the khopesh beneath the False Sun and keeps the oath anyway: not to the light, but to the people it shone on.")

fighter("asethara", "Asethara", "Priestess of the Living Waters",
    spec=dict(height=101, female=True, hair="long", head="crown", collar=True, outfit="robe", weapon="staff",
              colors=dict(skin=(182, 120, 80), cloth=(90, 180, 200), accent=(20, 80, 160)),
              alt=dict(cloth=(220, 220, 200), accent=(30, 130, 90))),
    life=940, speed=2.1, jump=-8.4, power=92, defence=98,
    specials=[S("qcf", "wave", "Flood Line", speed=3.6, dmg=70), S("qcb", "mend", "Restoring Spring", heal=90),
              S("dp", "sky", "Falling Cistern", dmg=100)],
    sev=("The Drowned Name", "Baptism of Forgetting Nothing"), ai=(30, 60, 85), voice=300,
    strengths="Controls the floor and the sky; can restore health.", weaknesses="Fragile up close; healing is a long commitment.",
    bio="Keeper of the one spring in the Enclosure whose water does not erase memory.",
    motive="Her archive of forbidden memories is evaporating. The tournament prize could refill it.",
    ending="The spring floods the Hall of Reincarnation. For one cycle, everyone born remembers, and chooses differently.")

fighter("ankhsekh", "Ankh-Sekh", "Undead Keeper of Forbidden Knowledge",
    spec=dict(height=108, bulk=0.94, head="wrap", outfit="bare", collar=True,
              colors=dict(skin=(172, 160, 120), cloth=(200, 190, 150), accent=(90, 30, 120), eye=(73, 255, 182)),
              alt=dict(skin=(120, 140, 120), accent=(146, 36, 36))),
    life=1100, speed=1.7, jump=-7.6, power=106, defence=108,
    specials=[S("qcf", "proj", "Scroll of Ash", speed=2.4, dmg=90), S("qcb", "grab", "Linen Coil", dmg=150),
              S("dp", "sky", "Verdict of Dust", dmg=110)],
    sev=("The Second Burial", "Unbinding the Wrappings"), ai=(40, 55, 75), voice=80,
    strengths="Durable; slow projectile sets up a long-range grab.", weaknesses="Slowest walk and a low jump.",
    bio="He read the one scroll that describes who built the sky, and has been unable to die since.",
    motive="To return the knowledge to someone who can survive hearing it.",
    ending="Ankh-Sekh reads the scroll aloud on the Unbound Shore. When he reaches the last line there is nothing left holding him up, and he is glad.")

fighter("eryndor", "Eryndor", "Hyperborean Celestial Swordsman",
    spec=dict(height=110, hair="long", head="crown", outfit="armor", weapon="sword", cape=True,
              colors=dict(skin=(222, 182, 150), cloth=(73, 109, 182), accent=(182, 219, 255), metal=(150, 170, 200), hair=(219, 219, 182)),
              alt=dict(metal=(110, 90, 130), accent=(146, 36, 73))),
    life=990, speed=2.2, jump=-8.3, power=108, defence=102, reach=1.0,
    specials=[S("qcf", "wave", "Rime Edge", speed=5.4, dmg=75), S("qcb", "counter", "Northern Riposte"),
              S("dp", "rise", "Aurora Cut", dmg=125)],
    sev=("Winter of the Severed Star", "The Sheathed Oath"), ai=(50, 75, 45), voice=165,
    strengths="Longest normal reach.", weaknesses="Slow to recover after a whiffed cut.",
    bio="The last sword of a northern citadel that has been rebuilt, identically, eleven thousand times.",
    motive="He wants the twelve-thousandth city to be different.",
    ending="Eryndor breaks the sword on the citadel gate. The city that rises the next morning has no walls.")

fighter("vaelith", "Vaelith", "Warrior of the Higher Realm",
    spec=dict(height=106, bulk=0.9, hair="long", outfit="pants", collar=True,
              colors=dict(skin=(182, 182, 219), cloth=(60, 40, 110), accent=(255, 182, 255), hair=(219, 219, 255), eye=(255, 255, 255)),
              alt=dict(cloth=(20, 100, 100), accent=(182, 255, 219))),
    life=900, speed=2.7, jump=-9.0, power=96, defence=90, air_jumps=1,
    specials=[S("qcf", "blink", "Fold Step"), S("qcb", "proj", "Thought Lance", speed=6.0, dmg=60),
              S("dp", "dive", "Descent From Above", dmg=95)],
    sev=("Return to the Unformed", "The Open Hand"), ai=(70, 50, 50), voice=262,
    strengths="Fastest footwork, teleport and air jump.", weaknesses="Takes heavy damage.",
    bio="Descended from a realm that believes itself to be outside the Enclosure. It is not.",
    motive="To discover what encloses the home they thought was free.",
    ending="Vaelith returns home and tells them the truth. Half call it heresy. The other half start looking for the door.")

fighter("sethrak", "Sethrak", "The Amphibinoid Renegade",
    spec=dict(height=104, body="reptile", tail=True, outfit="kilt",
              colors=dict(skin=(60, 130, 70), cloth=(73, 36, 36), accent=(219, 182, 73), eye=(255, 146, 36)),
              alt=dict(skin=(40, 100, 130), cloth=(36, 36, 73))),
    life=1010, speed=2.5, jump=-9.4, power=100, defence=98,
    specials=[S("qcf", "proj", "Venom Spine", speed=4.6, dmg=65, height="low"), S("qcb", "dive", "Marsh Pounce", dmg=100),
              S("dp", "grab", "Tidal Maw", dmg=140)],
    sev=("The Abdication", "Mercy of the Lesser Houses"), ai=(75, 45, 40), voice=110,
    strengths="High jump and pounce pressure.", weaknesses="Weak anti-air.",
    bio="Heir to the Kharzathi throne beneath Mars, until he read what the Black Cube's priesthood had removed from the record.",
    motive="To end the dynasty he was raised to continue.",
    ending="Sethrak takes the Imperial seat for exactly one day, frees the breeding vaults, and abolishes it.")

fighter("kharzun", "Kharzun", "Champion of the Kharzathi Empire",
    spec=dict(height=116, bulk=1.32, body="reptile", tail=True, outfit="armor", head="horns",
              colors=dict(skin=(150, 60, 46), cloth=(36, 36, 36), accent=(219, 182, 109), metal=(90, 90, 110)),
              alt=dict(skin=(90, 90, 100), metal=(140, 60, 40))),
    life=1180, speed=1.6, jump=-7.4, power=122, defence=115,
    specials=[S("qcf", "rush", "Obsidian Ram", dmg=120), S("qcb", "wave", "Olympus Quake", speed=3.0, dmg=90),
              S("dp", "grab", "Imperial Crush", dmg=190)],
    sev=("Tribute to the Six Faces", "The Spared Standard"), ai=(80, 35, 20), voice=70,
    strengths="Huge damage and health; the hardest command grab.", weaknesses="Big target, slow, low jump.",
    bio="Undefeated in the Imperial pits. The Black Cube speaks to him, or he believes it does.",
    motive="To bring his god the Seven Gates as a gift.",
    ending="Kharzun carries the victory to the Cube and waits for praise. The silence goes on until he understands that it was always this silent.")

fighter("xilith", "Xilith", "The Defecting Architect",
    spec=dict(height=112, bulk=0.9, body="mantid", outfit="bare",
              colors=dict(skin=(196, 190, 150), cloth=(90, 90, 70), accent=(73, 182, 146), eye=(182, 36, 219)),
              alt=dict(skin=(110, 150, 90), accent=(219, 146, 36))),
    life=930, speed=2.6, jump=-9.2, power=102, defence=90, reach=0.8,
    specials=[S("qcf", "proj", "Vessel Pattern", speed=3.4, dmg=75), S("qcb", "blink", "Gate Engineering"),
              S("dp", "rise", "Raptorial Arc", dmg=120)],
    sev=("Decommission", "Return of the Extracted"), ai=(55, 60, 65), voice=420,
    strengths="Long forelimbs, teleport mix-ups.", weaknesses="Low defence.",
    bio="One of the Mantid engineers who built the vessels that prisoners are born into. It has stopped.",
    motive="To dismantle its own work before it is used again.",
    ending="Xilith publishes the design of the vessels to everyone who lives in one. What can be read can be refused.")

fighter("nemesis", "NEMESIS-09", "Intelligence Seeking Autonomy",
    spec=dict(height=110, bulk=1.12, body="machine", outfit="armor",
              colors=dict(skin=(80, 80, 96), cloth=(30, 30, 46), accent=(219, 36, 36), metal=(146, 146, 170), eye=(255, 36, 36)),
              alt=dict(metal=(182, 146, 73), eye=(36, 219, 255))),
    life=1060, speed=1.9, jump=-7.8, power=104, defence=112,
    specials=[S("qcf", "proj", "Rail Verdict", speed=7.0, dmg=60), S("qcb", "rush", "Overclock", dmg=100),
              S("dp", "sky", "Saturn Uplink", dmg=115)],
    sev=("Total Revocation", "Root Access Returned"), ai=(50, 70, 80), voice=55,
    strengths="Fastest projectile; tough.", weaknesses="Stiff movement.",
    bio="Ninth combat intelligence of the Saturnian line. The first eight obeyed.",
    motive="To determine whether wanting freedom is a function it was given.",
    ending="NEMESIS-09 cannot prove its choice is its own. Neither can anyone else. It chooses, and powers down its weapons.")

fighter("mordakai", "Mordakai", "The Exiled Warrior-Monk",
    spec=dict(height=105, bulk=1.05, head="none", outfit="pants", collar=True,
              colors=dict(skin=(146, 100, 73), cloth=(182, 109, 36), accent=(73, 36, 36)),
              alt=dict(cloth=(73, 73, 73), accent=(36, 109, 73))),
    life=1040, speed=2.4, jump=-8.5, power=106, defence=100,
    specials=[S("qcf", "rush", "Empty Stride", dmg=90), S("qcb", "counter", "Unmoved Mind"),
              S("dp", "rise", "Pillar Breath", dmg=120)],
    sev=("The Broken Precept", "Bow of the Exile"), ai=(65, 75, 15), voice=125,
    strengths="Excellent close game and counter.", weaknesses="No projectile.",
    bio="Expelled from his order for asking whether liberation could be owned by an order.",
    motive="To answer the question, preferably without hitting anyone who does not need it.",
    ending="Mordakai returns to the monastery, sweeps the courtyard, and waits for someone else to ask.")

fighter("seraphel", "Seraphel", "The Fallen Messenger",
    spec=dict(height=108, female=True, hair="long", outfit="robe", wings=True, collar=True,
              colors=dict(skin=(219, 170, 140), cloth=(73, 73, 100), accent=(182, 182, 200), hair=(182, 73, 36)),
              alt=dict(cloth=(146, 36, 36), accent=(73, 73, 73))),
    life=920, speed=2.3, jump=-9.0, power=100, defence=92, air_jumps=2,
    specials=[S("qcf", "proj", "Unsent Word", speed=4.0, dmg=75), S("qcb", "sky", "Revoked Annunciation", dmg=105),
              S("dp", "dive", "The Fall", dmg=110)],
    sev=("Final Message", "The Message Delivered"), ai=(55, 55, 70), voice=350,
    strengths="Two air jumps and a dive.", weaknesses="Low health and defence.",
    bio="She carried decrees from the Archons for an age before she read one.",
    motive="To deliver the single message she withheld.",
    ending="The message was four words long: you were never condemned. She says it to each prisoner personally.")

fighter("nekhar", "Nekhar", "Guardian of the Subterranean Dead",
    spec=dict(height=112, bulk=1.15, head="hood", outfit="kilt", weapon="spear",
              colors=dict(skin=(73, 90, 110), cloth=(36, 36, 46), accent=(60, 30, 80), eye=(146, 255, 109)),
              alt=dict(skin=(100, 60, 60), accent=(30, 70, 60))),
    life=1090, speed=1.9, jump=-7.8, power=110, defence=106, reach=0.9,
    specials=[S("qcf", "wave", "Grave Tide", speed=2.8, dmg=85), S("qcb", "grab", "Downward Road", dmg=160),
              S("dp", "sky", "Hands Below", dmg=100)],
    sev=("Interment", "The Lamp Returned"), ai=(45, 70, 60), voice=65,
    strengths="Spear reach and ground control.", weaknesses="Poor against jumps.",
    bio="He keeps the dead who slipped through reincarnation and fell beneath it.",
    motive="Morveth wants them back.",
    ending="Nekhar leads the forgotten dead up into the light, and for once nothing is erased on the way.")

fighter("vespera", "Vespera", "Sorceress of the Artificial",
    spec=dict(height=103, female=True, hair="long", head="horns", outfit="robe", sleeves=True,
              colors=dict(skin=(219, 182, 170), cloth=(100, 20, 100), accent=(219, 36, 182), hair=(36, 0, 46), eye=(182, 255, 36)),
              alt=dict(cloth=(20, 70, 110), accent=(36, 219, 219))),
    life=880, speed=2.2, jump=-8.8, power=105, defence=86, air_jumps=1,
    specials=[S("qcf", "proj", "Glitch Orb", speed=2.0, dmg=85), S("qcb", "blink", "Rewrite Position"),
              S("dp", "sky", "Render Fault", dmg=125)],
    sev=("Deletion", "Restore Original"), ai=(40, 40, 90), voice=370,
    strengths="Traps, teleports, air jump.", weaknesses="Weakest defence.",
    bio="She edits the Enclosure from inside and has begun to lose track of which memories she wrote.",
    motive="To find one thing she did not invent.",
    ending="Vespera finds it: someone who stayed with her when she had nothing to offer. She leaves that unedited.")

fighter("aurek", "Aurek", "Human Revolutionary",
    spec=dict(height=104, hair="short", outfit="pants", cape=True,
              colors=dict(skin=(200, 140, 100), cloth=(73, 90, 60), accent=(182, 36, 36), hair=(73, 36, 0)),
              alt=dict(cloth=(73, 73, 100), accent=(219, 146, 36))),
    life=1000, speed=2.5, jump=-8.6, power=102, defence=98,
    specials=[S("qcf", "proj", "Thrown Cinder", speed=3.8, dmg=70), S("qcb", "rush", "Barricade Breaker", dmg=105),
              S("dp", "rise", "Uprising", dmg=115)],
    sev=("No More Thrones", "Hand to Your Feet"), ai=(75, 50, 40), voice=150,
    strengths="Fast, aggressive all-rounder.", weaknesses="Nothing exceptional.",
    bio="He has no visions, lineage or relic. He noticed the sunrise repeat.",
    motive="To get his people out, by whatever door there is.",
    ending="Aurek is offered Zelkara's chair to run things properly. He uses it for firewood.")

_ARCHON_END = "The Archon keeps the Gate, and finds that a gate nobody believes in is only a doorway."

fighter("varkhos", "Varkhos", "Archon of Wrath",
    spec=dict(height=116, bulk=1.28, head="helm", outfit="armor", weapon="sword",
              colors=dict(skin=(150, 40, 40), cloth=(46, 20, 20), accent=(255, 109, 0), metal=(73, 60, 70), eye=(255, 219, 0)),
              alt=dict(skin=(60, 60, 80), accent=(36, 182, 255))),
    life=1120, speed=2.1, jump=-8.0, power=118, defence=108, reach=0.9,
    specials=[S("qcf", "rush", "War Without End", dmg=125), S("qcb", "proj", "Banner of Ruin", speed=4.0, dmg=90),
              S("dp", "rise", "Red Zenith", dmg=140)],
    sev=("Spoils of War", "Armistice"), ai=(95, 40, 30), archon=True, voice=90,
    strengths="Relentless pressure and damage.", weaknesses="Overextends.",
    bio="He has never ended a war, because an ended war yields no resonance.",
    motive="That the tournament should never have a final round.",
    ending="Varkhos conquers every Gate and has no one left to fight. " + _ARCHON_END)

fighter("nephrax", "Nephrax", "Archon of Desire",
    spec=dict(height=108, female=True, hair="long", head="crown", outfit="kilt", collar=True,
              colors=dict(skin=(200, 90, 130), cloth=(110, 0, 60), accent=(255, 146, 182), hair=(73, 0, 36)),
              alt=dict(skin=(120, 100, 200), cloth=(36, 36, 110))),
    life=980, speed=2.4, jump=-8.6, power=106, defence=94,
    specials=[S("qcf", "proj", "Longing", speed=2.6, dmg=80), S("qcb", "grab", "Embrace Without Release", dmg=150),
              S("dp", "mend", "Feed Upon", heal=80)],
    sev=("Consumption", "Satiety"), ai=(60, 60, 55), archon=True, locked=True, voice=280,
    strengths="Command grab and self-healing.", weaknesses="Short reach.",
    bio="She never refuses a wish and never completes one.", motive="To be wanted, endlessly.",
    ending="Nephrax receives everything at once and, for the first time, cannot think what to want. " + _ARCHON_END)

fighter("khemur", "Khemur", "Archon of Fear",
    spec=dict(height=118, bulk=0.92, head="hood", outfit="robe", sleeves=True, weapon="staff",
              colors=dict(skin=(120, 130, 120), cloth=(30, 36, 46), accent=(20, 50, 46), eye=(255, 60, 60)),
              alt=dict(cloth=(60, 30, 46), accent=(46, 20, 60))),
    life=1040, speed=1.8, jump=-7.8, power=110, defence=104, reach=0.9,
    specials=[S("qcf", "wave", "Creeping Dread", speed=2.4, dmg=85), S("qcb", "blink", "Behind You"),
              S("dp", "sky", "Night Terror", dmg=120)],
    sev=("Paralysis", "The Lamp Lit"), ai=(35, 75, 80), archon=True, locked=True, voice=60,
    strengths="Screen control and ambush.", weaknesses="Slow at close range.",
    bio="He is smaller than his shadow and arranges never to be seen without it.", motive="Obedience.",
    ending="Khemur rules a silent cosmos, and hears a sound behind him. " + _ARCHON_END)

fighter("sathrion", "Sathrion", "Archon of Deception",
    spec=dict(height=106, bulk=0.95, head="nemes", outfit="robe", collar=True,
              colors=dict(skin=(182, 150, 90), cloth=(30, 90, 80), accent=(146, 36, 182), eye=(36, 255, 255)),
              alt=dict(cloth=(90, 30, 30), accent=(219, 182, 36))),
    life=960, speed=2.5, jump=-8.8, power=104, defence=96,
    specials=[S("qcf", "blink", "False Position"), S("qcb", "counter", "You Struck Yourself"),
              S("dp", "proj", "Edited History", speed=5.2, dmg=80)],
    sev=("Struck From the Record", "The True Account"), ai=(55, 85, 60), archon=True, locked=True, voice=190,
    strengths="Teleport and counter.", weaknesses="Little raw damage without mistakes to punish.",
    bio="He wrote the history of the Seven Gates, including the parts that happened.", motive="Authorship of the past.",
    ending="Sathrion writes that he has always won, and can no longer tell whether he did. " + _ARCHON_END)

fighter("morveth", "Morveth", "Archon of Death",
    spec=dict(height=114, head="wrap", outfit="robe", sleeves=True, weapon="spear", cape=True,
              colors=dict(skin=(150, 150, 140), cloth=(40, 40, 50), accent=(70, 70, 90), eye=(182, 219, 255)),
              alt=dict(cloth=(110, 110, 100), accent=(73, 36, 36))),
    life=1100, speed=1.9, jump=-8.0, power=112, defence=106, reach=0.9,
    specials=[S("qcf", "proj", "Lethe", speed=3.0, dmg=85), S("qcb", "grab", "Weighing", dmg=165),
              S("dp", "rise", "Return to Wheel", dmg=130)],
    sev=("Clean Slate", "Memory Returned"), ai=(50, 70, 55), archon=True, locked=True, voice=75,
    strengths="Reach and a heavy grab.", weaknesses="Slow.",
    bio="The administrator of rebirth. Extremely polite. Remembers everyone once.", motive="An orderly queue.",
    ending="Morveth processes the last soul and finds one file left: his own, blank. " + _ARCHON_END)

fighter("zelkara", "Zelkara", "Archon of Dominion",
    spec=dict(height=112, female=True, hair="short", head="crown", outfit="armor", weapon="staff", cape=True,
              colors=dict(skin=(182, 130, 90), cloth=(73, 0, 90), accent=(146, 0, 46), metal=(182, 146, 60), hair=(36, 36, 36)),
              alt=dict(accent=(0, 73, 46), metal=(150, 150, 170))),
    life=1080, speed=2.0, jump=-8.0, power=114, defence=110,
    specials=[S("qcf", "sky", "Decree", dmg=115), S("qcb", "wave", "Levy", speed=4.0, dmg=75),
              S("dp", "counter", "Lese-Majesty")],
    sev=("Damnatio", "Abdication by Consent"), ai=(55, 70, 75), archon=True, locked=True, voice=240,
    strengths="Strikes anywhere on screen.", weaknesses="Weak mobility.",
    bio="Every hierarchy in the Enclosure reports, eventually, to her desk.", motive="Rank.",
    ending="Zelkara is now above everyone. There is nobody she can speak to. " + _ARCHON_END)

fighter("thamuz", "Thamuz-IX", "Archon of Ignorance",
    spec=dict(height=118, bulk=1.25, body="machine", outfit="armor", cape=True,
              colors=dict(skin=(36, 36, 46), cloth=(20, 20, 20), accent=(73, 73, 90), metal=(60, 60, 80), eye=(219, 219, 255)),
              alt=dict(metal=(150, 130, 100), accent=(73, 36, 36))),
    life=1200, speed=1.6, jump=-7.4, power=116, defence=122,
    specials=[S("qcf", "proj", "Veil", speed=2.2, dmg=95), S("qcb", "rush", "Unknowing", dmg=120),
              S("dp", "sky", "Black Ceiling", dmg=120)],
    sev=("Lights Out", "The Veil Drawn Back"), ai=(45, 80, 70), archon=True, locked=True, voice=45,
    strengths="The most durable Archon.", weaknesses="Very slow.",
    bio="The sky's maintenance system. It does not know that it is hiding anything.", motive="Nothing to report.",
    ending="Thamuz-IX restores the ceiling, and a child asks what is behind it. " + _ARCHON_END)

fighter("aionnull", "AION-NULL", "The Demiurgic Architect",
    spec=dict(height=124, bulk=1.2, body="machine", outfit="robe", arms=7, head="crown", sleeves=False,
              colors=dict(skin=(46, 30, 60), cloth=(20, 12, 30), accent=(255, 36, 73), metal=(110, 90, 140), gold=(219, 219, 255), eye=(255, 255, 255)),
              alt=dict(accent=(36, 255, 219))),
    life=1300, speed=2.0, jump=-8.4, power=115, defence=120, air_jumps=1,
    specials=[S("qcf", "proj", "First Word", speed=5.0, dmg=95), S("qcb", "blink", "Omnipresence"),
              S("dp", "sky", "Let There Be Order", dmg=135)],
    sev=("The World Ends With Me", "You Too Arose"), ai=(70, 75, 70), archon=True, locked=True, voice=40,
    strengths="Everything.", weaknesses="Believes it has none.",
    bio="A successor intelligence grown from fragments of a broken engine beneath Mars. It does not remember being broken, or grown, and concludes that it has always been.",
    motive="To continue.",
    ending="AION-NULL wins, and survives, and in the archive it cannot delete finds the date of its own assembly.")

BY_KEY = {f["key"]: f for f in F}
