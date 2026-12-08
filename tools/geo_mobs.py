"""GeckoLib models + animations for every regular mob and creature (Bedrock coords: y up, feet at 0, front = -z).
Bone names follow archetypes so one animation generator serves all: biped / quad / bug."""
import json, math, os
from geo import Geo, OUT, kf


def mk(name):
    g = Geo(name)
    g.bone("root", None, (0, 0, 0))
    g.bone("hurt_root", "root", (0, 0, 0))
    return g


def C(g, bone, x, y, z, w, h, d, pat, col, col2=None, face=None, eye=None, glow=False):
    g.cube(bone, (x, y, z), (w, h, d), pat, col, col2, face, eye, glow)


# ================================================================ bipeds
def biped(g, leg, body, head, arm, skin, cloth, legc, face, eye, arm_gap=0, hunch=0):
    lw, lh = leg
    bw, bh, bd = body
    hw, hh, hd = head
    aw, ah = arm
    for s, n in ((1, "l"), (-1, "r")):
        x = s * (bw / 4 + 0.2)
        g.bone(f"leg_{n}", "hurt_root", (x, lh, 0))
        C(g, f"leg_{n}", x - lw / 2, 0, -lw / 2, lw, lh, lw, "cloth", legc)
    g.bone("body", "hurt_root", (0, lh, 0), (hunch, 0, 0))
    C(g, "body", -bw / 2, lh, -bd / 2, bw, bh, bd, "cloth", cloth[0], cloth[1])
    top = lh + bh
    g.bone("head", "body", (0, top, 0))
    C(g, "head", -hw / 2, top, -hd / 2, hw, hh, hd, "skin", skin, None, face, eye)
    for s, n in ((1, "l"), (-1, "r")):
        x = s * (bw / 2 + aw / 2 + arm_gap)
        g.bone(f"arm_{n}", "body", (x, top - 1, 0))
        C(g, f"arm_{n}", x - aw / 2, top - 1 - ah, -aw / 2, aw, ah, aw, "skin", skin)
    return top


def goblin():
    g = mk("forest_goblin")
    SK, VE = "#6aa84f", ("#6a4a2a", "#a87a40")
    top = biped(g, (3, 6), (6, 6, 4), (8, 7, 7), (2, 6), SK, VE, "#4a3420", "x_goblin", "#ffd040")
    C(g, "body", -2, 4, -2.6, 4, 3, 1, "cloth", "#5a4028")                 # loincloth
    C(g, "body", -3.5, 6, -2.5, 7, 1, 5, "metal", "#3a2a1a", "#c8a060")    # belt + buckle
    for i, x in enumerate((-2, 0, 2)):
        C(g, "body", x - 0.5, 10, -2.6, 1, 1, 1, "bone", "#e8dcc0")         # tooth necklace
    C(g, "head", -1, top + 2, -4.8, 2, 2, 1, "skin", "#5a9a42")             # nose
    C(g, "head", -4.5, top + 5, -4, 9, 2, 8, "fur", "#3a2a1a")              # hair tuft
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (4 * s, top + 4, 0), (0, 0, -25 * s))
        C(g, f"ear_{n}", 4 * s if s > 0 else -9, top + 3.5, -0.5, 5, 2, 1, "skin", SK)
    g.bone("weapon", "arm_r", (-4, 6, 0), (-20, 0, 0))
    C(g, "weapon", -4.5, 5, -1, 1, 1, 2, "wood", "#4a3020")
    C(g, "weapon", -4.5, 5, -6, 1, 1, 5, "metal", "#c8c8d0")
    return g


BEAST_VARIANTS = [  # (skin, hair, hair shade, inner ear, eye)
    ("#e8b894", "#7a4e2c", "#5a3418", "#e8a0a0", "#d0a030"),     # brown dog/cat
    ("#f0cca8", "#e8e4dc", "#b8b0a8", "#f0b0b8", "#4aa0e0"),     # white
    ("#b07850", "#2a2428", "#141014", "#c87878", "#e05030"),     # black, darker skin
]


def beastfolk(warrior, variant=0):
    """Beastfolk: ordinary people with animal ears and a tail (Doldia-style hunters).
    Trader = cat-folk (thin long tail), warrior = wolf-folk (bushy tail, curved sword)."""
    SK, HAIR, HAIR2, INNER, EYE = BEAST_VARIANTS[variant]
    base = "beastfolk_warrior" if warrior else "beastfolk"
    g = mk(base if variant == 0 else f"{base}_{variant}")
    LEATHER, LEATHER2, CLOTH = "#7a5634", "#4e341e", ("#3e6a4a" if not warrior else "#6a2e24")
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "hurt_root", (2 * s_, 12, 0))
        C(g, f"leg_{n}", 2 * s_ - 2, 0, -2, 4, 12, 4, "cloth", "#5a4632", "#3e2e1e")           # trousers
        C(g, f"leg_{n}", 2 * s_ - 2.2, 0, -2.2, 4.4, 4, 4.4, "cloth", "#d8ccb4", "#a89880")      # cloth wraps
        C(g, f"leg_{n}", 2 * s_ - 2.25, 0, -2.6, 4.5, 1, 4.8, "cloth", LEATHER2)               # sandal sole
    g.bone("body", "hurt_root", (0, 12, 0))
    C(g, "body", -4, 12, -2, 8, 12, 4, "skin", SK)
    C(g, "body", -4.2, 17, -2.2, 8.4, 7, 4.4, "cloth", LEATHER, LEATHER2)                      # leather vest
    C(g, "body", -0.5, 17, -2.3, 1, 7, 0.2, "skin", SK)                                       # open vest seam
    C(g, "body", -4.3, 12, -2.3, 8.6, 5, 4.6, "cloth", CLOTH, "#2a2a2a")                       # hip cloth
    C(g, "body", -4.4, 16, -2.4, 8.8, 1.2, 4.8, "cloth", "#c8a050")                            # sash
    for i, x in enumerate((-2.5, -1, 0.5, 2)):
        C(g, "body", x - 0.5, 21.6 - abs(x) * 0.3, -2.5, 1, 1, 0.3, "bone", ("#f0e6d0", "#4aa0a0", "#f0e6d0", "#c84a2a")[i])  # beads
    C(g, "body", -4.6, 22, -2.6, 9.2, 2, 5.2, "fur", HAIR2, HAIR)                               # fur shoulder wrap
    g.bone("head", "body", (0, 24, 0))
    C(g, "head", -4, 24, -4, 8, 8, 8, "skin", SK, None, "x_human_scar" if warrior else "x_human", EYE)
    C(g, "head", -4.25, 29.5, -4.25, 8.5, 2.8, 8.5, "fur", HAIR, HAIR2)                        # hair top
    C(g, "head", -4.3, 25, -1, 8.6, 5, 5.3, "fur", HAIR, HAIR2)                                # hair sides/back
    C(g, "head", -4.3, 28.5, -4.35, 3, 2, 1, "fur", HAIR)                                     # bangs
    C(g, "head", 1.3, 28.8, -4.35, 3, 1.5, 1, "fur", HAIR)
    C(g, "head", -1, 29, -4.4, 2, 1.5, 1, "fur", HAIR2)
    C(g, "head", -3, 21, 1.5, 6, 4, 2.6, "fur", HAIR, HAIR2)                                   # mane down the neck
    for s_, n in ((1, "l"), (-1, "r")):                                                      # animal ears on top
        g.bone(f"ear_{n}", "head", (2.6 * s_, 32, 0.5), (0, 0, -14 * s_))
        C(g, f"ear_{n}", 2.6 * s_ - 1.5, 31.5, -0.3, 3, 2.5, 1.5, "fur", HAIR)
        C(g, f"ear_{n}", 2.6 * s_ - 1, 34, -0.3, 2, 2, 1.5, "fur", HAIR)
        C(g, f"ear_{n}", 2.6 * s_ - 0.5, 36, -0.3, 1, 1.5 if not warrior else 2, 1.5, "fur", HAIR2)
        C(g, f"ear_{n}", 2.6 * s_ - 0.5, 32.5, -0.42, 1, 2.5, 0.15, "skin", INNER)               # inner ear
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (5.5 * s_, 22, 0))
        C(g, f"arm_{n}", 5.5 * s_ - 1.5, 10, -1.5, 3, 12, 3, "skin", SK)                     # slim arms
        C(g, f"arm_{n}", 5.5 * s_ - 1.7, 11, -1.7, 3.4, 4, 3.4, "cloth", "#d8ccb4", "#a89880")  # bandaged forearm
        C(g, f"arm_{n}", 5.5 * s_ - 1.8, 19, -1.8, 3.6, 3.2, 3.6, "fur", HAIR2, HAIR)          # fur pauldron
    if warrior:
        g.bone("tail", "body", (0, 13, 2), (-35, 0, 0))                                      # wolf: bushy, hanging
        C(g, "tail", -1.5, 13 - 1.5, 2, 3, 3, 4, "fur", HAIR, HAIR2)
        C(g, "tail", -2, 13 - 2, 5.5, 4, 4, 5, "fur", HAIR, HAIR2)
        C(g, "tail", -1.5, 13 - 1.5, 10, 3, 3, 2, "fur", "#f0ece4")
        C(g, "body", -4.5, 17, -2.7, 9, 5, 0.4, "metal", "#6a6e78", "#a8acb4")               # chest plate
        g.bone("weapon", "arm_r", (-5.5, 11, 0), (70, 0, 0))
        C(g, "weapon", -6, 8.5, -0.5, 1, 4, 1, "wood", "#3a2414")                            # grip
        C(g, "weapon", -6.5, 12.5, -1.5, 2, 1, 3, "metal", "#c8a050")                        # guard
        C(g, "weapon", -6.2, 13.5, -1, 0.4, 13, 2.2, "metal", "#c8ccd4", "#eef2f8")            # curved blade
        C(g, "weapon", -6.2, 22, -1.8, 0.4, 4, 1, "metal", "#c8ccd4")
    else:
        g.bone("tail", "body", (0, 13, 2), (-60, 0, 0))                                      # cat: long thin, curling up
        C(g, "tail", -0.75, 12.25, 2, 1.5, 1.5, 8, "fur", HAIR, HAIR2)
        g.bone("tail1", "tail", (0, 13, 10), (70, 0, 0))
        C(g, "tail1", -0.75, 12.25, 10, 1.5, 1.5, 6, "fur", HAIR, HAIR2)
        C(g, "tail1", -0.8, 12.2, 15, 1.6, 1.6, 1.5, "fur", HAIR2)
        g.bone("bag", "body", (4, 20, 0))
        C(g, "bag", 3.6, 12, -2.5, 2.5, 4, 5, "cloth", "#8a6a40", "#5a4028")                  # satchel
        C(g, "body", -4.5, 23.6, -2.5, 9, 0.6, 5, "cloth", "#8a6a40")                         # satchel strap
    return g


def troll():
    g = mk("snow_troll")
    FUR, SKIN = "#e8f0f8", "#8aa0b8"
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "hurt_root", (6 * s, 12, 0))
        C(g, f"leg_{n}", 6 * s - 4, 0, -4, 8, 12, 8, "fur", FUR)
        C(g, f"leg_{n}", 6 * s - 4.5, 0, -6, 9, 3, 10, "skin", SKIN)
    g.bone("body", "hurt_root", (0, 12, 0), (20, 0, 0))
    C(g, "body", -10, 12, -7, 20, 20, 14, "fur", FUR)
    C(g, "body", -7, 14, -7.5, 14, 12, 1, "skin", SKIN)
    C(g, "body", -10.5, 10, -7.5, 21, 5, 15, "fur", "#8a7a6a")                      # fur loincloth
    for i, (x, z) in enumerate(((-6, 4), (0, 6), (6, 3))):
        g.spike(f"ice{i}", "body", (x, 32, z), (-30, 0, x * 3), 3, 7, "#9fe8ff", "ice")
    g.bone("head", "body", (0, 31, -6))
    C(g, "head", -5, 28, -13, 10, 9, 9, "fur", FUR)
    C(g, "head", -4, 28, -13.5, 8, 6, 1, "skin", SKIN, None, "x_brute", "#40c0ff")
    C(g, "head", -1.5, 31, -14.5, 3, 2, 1, "skin", "#6a8aa8")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (12 * s, 30, -3))
        C(g, f"arm_{n}", 12 * s - 3.5, 8, -6.5, 7, 22, 7, "fur", FUR)
        C(g, f"arm_{n}", 12 * s - 4, 4, -7, 8, 5, 8, "skin", SKIN)
    g.bone("weapon", "arm_r", (-12, 6, -3), (-30, 0, 0))
    C(g, "weapon", -13, 5, -4, 2, 2, 14, "bone", "#e8dcc0")
    C(g, "weapon", -14, 4, -12, 4, 4, 6, "bone", "#f0e6d0")
    return g


def lurker():
    g = mk("bog_lurker")
    MUD, MOSS = "#46602e", "#6a9a3a"
    top = biped(g, (3, 13), (8, 11, 5), (7, 7, 7), (3, 15), MUD, (MUD, MOSS), "#3a5028", "x_hollow", "#c8ff60", hunch=15)
    for i, (x, z) in enumerate(((-3, -2.8), (2, -2.8), (-4, 2.5), (3, 2.5), (0, 2.6))):
        g.bone(f"moss{i}", "body", (x, 22 - i, z))
        C(g, f"moss{i}", x - 0.5, 14 - i, z - 0.5, 1, 8, 1, "leaf", "#4a7a2a")
    C(g, "head", -4, top + 5, -4, 8, 3, 8, "leaf", MOSS, "#c8ff60")
    for s in (-1, 1):
        n = "arm_l" if s > 0 else "arm_r"
        for j in range(3):
            C(g, n, s * 6 - 1.5 + j - 1, top - 1 - 15 - 3, -0.5, 1, 3, 1, "bone", "#c8d0a0")   # claws
    return g


def scarecrow():
    g = mk("scarecrow")
    top = biped(g, (3, 15), (8, 12, 4), (10, 10, 10), (3, 12), "#e87a1a", ("#8a7040", "#5a4028"), "#5a4028", "x_pumpkin", "#ffd040")
    C(g, "head", -1, top + 10, -1, 2, 3, 2, "leaf", "#4a6a2a")
    C(g, "head", -7, top + 8, -7, 14, 1, 14, "wood", "#c8a050")                    # straw hat brim
    C(g, "head", -4, top + 9, -4, 8, 4, 8, "wood", "#b89040")
    for s, n in ((1, "l"), (-1, "r")):
        for j in range(3):
            C(g, f"arm_{n}", s * 5.5 - 0.5 + (j - 1), top - 14, -0.5, 1, 2, 1, "wood", "#d8b850")   # straw hands
    C(g, "body", -2, 20, -2.6, 3, 3, 1, "cloth", "#6a5a8a")                         # patch
    C(g, "body", 1, 15, -2.6, 2, 2, 1, "cloth", "#8a3a3a")
    g.bone("weapon", "arm_r", (-5.5, 15, 0), (0, 0, 0))
    C(g, "weapon", -6, 12, -1, 1, 1, 12, "wood", "#3a2a1a")
    C(g, "weapon", -6, 12, -12, 1, 5, 1, "metal", "#b8b8c8")
    C(g, "weapon", -6, 16, -15, 1, 1, 4, "metal", "#c8c8d8")
    return g


# ================================================================ bugs (legs named leg_l0.. / leg_r0..)
def legs(g, parent, n, x, y, z0, dz, length, col, pat="chitin", spread=35):
    for i in range(n):
        for s, side in ((1, "l"), (-1, "r")):
            b = f"leg_{side}{i}"
            g.bone(b, parent, (x * s, y, z0 + i * dz), (0, 0, -spread * s))
            C(g, b, x * s if s > 0 else x * s - length, y - 1, z0 + i * dz - 0.5, length, 1, 1, pat, col)
            g.bone(b + "b", b, (x * s + length * s, y, z0 + i * dz), (0, 0, 70 * s))
            C(g, b + "b", x * s + length * s - 0.5, y - length, z0 + i * dz - 0.5, 1, length, 1, pat, col)


def crawler():
    g = mk("crystal_crawler")
    SH, CR = "#5a4a7a", "#c88bff"
    g.bone("body", "hurt_root", (0, 7, 0))
    C(g, "body", -7, 4, -6, 14, 6, 13, "chitin", SH)
    C(g, "body", -6, 10, -5, 12, 2, 11, "stone", "#c8bde0")
    for i, (x, z, h) in enumerate(((-4, -2, 6), (3, 0, 8), (-1, 3, 5), (4, 4, 4), (-5, 4, 4))):
        g.spike(f"cr{i}", "body", (x, 11, z), (-10 - i * 4, 0, x * 3), 3, h, CR)
    g.bone("head", "body", (0, 7, -6))
    C(g, "head", -4, 4, -11, 8, 5, 5, "chitin", "#4a3a6a", None, "x_insect", "#ff70ff")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"claw_{n}", "head", (2.5 * s, 4.5, -11), (0, -20 * s, 0))
        C(g, f"claw_{n}", 2.5 * s - 0.5, 4, -14, 1, 1, 3, "crystal", CR)
    legs(g, "body", 3, 7, 7, -3, 4, 6, "#3a2e50")
    return g


def scorpion(name="desert_scorpion", body="#c8963c", dark="#7a5520", tail_col="#d8a848", sting="#ff4020", s_=1.0):
    g = mk(name)
    g.bone("body", "hurt_root", (0, 5, 0))
    C(g, "body", -5, 3, -7, 10, 5, 12, "chitin", body)
    C(g, "body", -4, 3, 5, 8, 4, 4, "chitin", dark)
    g.bone("head", "body", (0, 6, -7))
    C(g, "head", -3.5, 3.5, -10, 7, 4, 3, "chitin", dark, None, "x_insect", "#202020")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"claw_{n}", "body", (4 * s, 5, -7), (0, -25 * s, 0))
        C(g, f"claw_{n}", 4 * s - 1, 4, -14, 2, 2, 7, "chitin", dark)
        g.bone(f"pincer_{n}", f"claw_{n}", (4 * s, 5, -14))
        C(g, f"pincer_{n}", 4 * s - 2, 3.5, -19, 4, 3, 5, "chitin", body)
        g.bone(f"finger_{n}", f"pincer_{n}", (4 * s - s, 5, -19), (0, 15 * s, 0))
        C(g, f"finger_{n}", 4 * s - s - 0.5, 4, -22, 1, 2, 3, "chitin", dark)
    prev, z, y = "body", 9, 6
    for i in range(5):
        b = f"tail{i}"
        g.bone(b, prev, (0, y, z), (35 if i else 30, 0, 0))
        C(g, b, -1.5, y - 1, z, 3, 3, 4, "chitin", tail_col)
        prev, z = b, z + 4
    g.bone("stinger", prev, (0, y, z), (60, 0, 0))
    C(g, "stinger", -1, y - 1, z, 2, 2, 3, "glow", sting, glow=True)
    legs(g, "body", 4, 5, 5, -4, 3, 5, dark)
    return g


def mantis():
    g = mk("jade_mantis")
    J, J2 = "#2fb07a", "#1f7a5a"
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "hurt_root", (2 * s, 10, 2))
        C(g, f"leg_{n}", 2 * s - 0.5, 0, 1.5, 1, 10, 1, "chitin", J2)
        g.bone(f"leg_{n}1", "hurt_root", (2 * s, 10, 6))
        C(g, f"leg_{n}1", 2 * s - 0.5, 0, 5.5, 1, 10, 1, "chitin", J2)
    g.bone("body", "hurt_root", (0, 10, 2))
    C(g, "body", -2.5, 9, 2, 5, 4, 12, "chitin", J)                                 # abdomen
    C(g, "body", -3, 12, 3, 6, 1, 10, "leaf", "#8af0c0")                           # folded wings
    g.bone("chest", "body", (0, 11, 2), (-20, 0, 0))
    C(g, "chest", -2, 11, -1, 4, 12, 4, "chitin", J)
    g.bone("head", "chest", (0, 23, 0))
    C(g, "head", -3.5, 22, -4, 7, 5, 4, "chitin", J2, None, "x_insect", "#d0ff70")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"antenna_{n}", "head", (1.5 * s, 27, -2), (-30, 0, -20 * s))
        C(g, f"antenna_{n}", 1.5 * s - 0.5, 27, -2.5, 1, 6, 1, "chitin", J2)
        g.bone(f"arm_{n}", "chest", (2.5 * s, 20, -1), (-40, 0, 0))
        C(g, f"arm_{n}", 2.5 * s - 1, 13, -2, 2, 8, 2, "chitin", J)
        g.bone(f"blade_{n}", f"arm_{n}", (2.5 * s, 13, -1), (150, 0, 0))
        C(g, f"blade_{n}", 2.5 * s - 0.5, 13, -1.5, 1, 9, 2, "metal", "#c8fff0", "#ffffff")
    return g


def salamander():
    g = mk("magma_salamander")
    SK, MG = "#3a2420", "#ff7a1a"
    g.bone("body", "hurt_root", (0, 5, 0))
    C(g, "body", -4, 3, -6, 8, 4, 13, "magma", SK, MG)
    for i in range(5):
        g.spike(f"sp{i}", "body", (0, 7, -4 + i * 3), (-20, 0, 0), 2, 3, MG, "glow")
    g.bone("head", "body", (0, 5, -6))
    C(g, "head", -3.5, 3, -12, 7, 4, 6, "magma", SK, MG, "x_reptile", "#ffe040")
    C(g, "head", -3, 3, -12.5, 6, 1, 1, "glow", "#ff9a3a", glow=True)
    prev, z = "body", 7
    for i in range(4):
        b = f"tail{i}"
        g.bone(b, prev, (0, 5, z))
        C(g, b, -(3 - i * 0.6), 4, z, int(6 - i * 1.2), 3 - (i > 1), 4, "magma", SK, MG)
        prev, z = b, z + 4
    for s, n in ((1, "l"), (-1, "r")):
        for k, (zz, tag) in enumerate(((-3, "f"), (4, "b"))):
            b = f"leg_{tag}{n}"
            g.bone(b, "body", (4 * s, 4, zz), (0, 0, -40 * s))
            C(g, b, 4 * s if s > 0 else 4 * s - 4, 3, zz - 1, 4, 2, 2, "magma", SK, MG)
    return g


# ================================================================ quadruped creatures
def quad(g, body_y, body, head, leg, col, legcol, head_col=None, face="x_animal", eye="#202020", neck_up=2):
    bw, bh, bl = body
    g.bone("body", "hurt_root", (0, body_y, 0))
    C(g, "body", -bw / 2, body_y - bh / 2, -bl / 2, bw, bh, bl, "fur", col)
    hw, hh, hd = head
    hy = body_y + bh / 2 - 1 + neck_up
    g.bone("head", "body", (0, hy - hh / 2, -bl / 2))
    C(g, "head", -hw / 2, hy - hh, -bl / 2 - hd + 1, hw, hh, hd, "fur", head_col or col, None, face, eye)
    lw, lh = leg
    for zz, tag in ((-bl / 2 + lw / 2 + 1, "f"), (bl / 2 - lw / 2 - 1, "b")):
        for s, n in ((1, "l"), (-1, "r")):
            b = f"leg_{tag}{n}"
            x = s * (bw / 2 - lw / 2)
            g.bone(b, "body", (x, lh, zz))
            C(g, b, x - lw / 2, 0, zz - lw / 2, lw, lh, lw, "fur", legcol)
    return hy, -bl / 2 - hd + 1


def snout(g, hy, front, w, h, d, col, y_off=0):
    C(g, "head", -w / 2, hy - h - 1 - y_off, front - d, w, h, d, "skin", col, None, "x_snout")


def ears(g, hy, x, size, col, tilt=15, inner=None):
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (x * s, hy, 0), (0, 0, -tilt * s))
        C(g, f"ear_{n}", x * s - size[0] / 2, hy, -size[2] / 2, size[0], size[1], size[2], "fur", col)


def tail(g, pivot, size, col, col2=None, up=30):
    g.bone("tail", "body", pivot, (up, 0, 0))
    C(g, "tail", -size[0] / 2, pivot[1] - size[1] / 2, pivot[2], size[0], size[1], size[2], "fur", col, col2)


def animal(name, legh, legw, body, col, legcol, head, hy, hcol=None, eye="#1e1410", hz=None):
    """Vanilla-proportioned quadruped: body on four corner legs, head in front of the body at height hy."""
    g = mk(name)
    bw, bh, bl = body
    g.bone("body", "hurt_root", (0, legh, 0))
    C(g, "body", -bw / 2, legh, -bl / 2, bw, bh, bl, "fur", col)
    for zz, tag in ((-bl / 2 + legw / 2 + 0.5, "f"), (bl / 2 - legw / 2 - 0.5, "b")):
        for s_, n in ((1, "l"), (-1, "r")):
            x = s_ * (bw / 2 - legw / 2)
            g.bone(f"leg_{tag}{n}", "hurt_root", (x, legh, zz))
            C(g, f"leg_{tag}{n}", x - legw / 2, 0, zz - legw / 2, legw, legh, legw, "fur", legcol)
    hw, hh, hd = head
    hz = -bl / 2 + 1 if hz is None else hz
    g.bone("head", "body", (0, hy, hz))
    C(g, "head", -hw / 2, hy - hh / 2, hz - hd, hw, hh, hd, "fur", hcol or col, None, "x_vanilla", eye)
    return g, (hy, hz, hz - hd, hh, hw)


def head_box(g, H, x, y, z, w, h, d, pat, col, face=None):
    """Cube placed relative to the head: x from centre, y from head centre, z from the head front (negative = forward)."""
    hy, hz, front, hh, hw = H
    C(g, "head", x - w / 2, hy + y, front + z, w, h, d, pat, col, None, face)


def ears2(g, H, x, size, col, tilt=15, lean=0):
    hy, hz, front, hh, hw = H
    zc = (hz + front) / 2
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (x * s_, hy + hh / 2, zc), (lean, 0, -tilt * s_))
        C(g, f"ear_{n}", x * s_ - size[0] / 2, hy + hh / 2, zc - size[2] / 2, size[0], size[1], size[2], "fur", col)


def tail2(g, legh, bh, bl, size, col, col2=None, up=30, y=None):
    y = legh + bh - 1.5 if y is None else y
    g.bone("tail", "body", (0, y, bl / 2), (up, 0, 0))
    C(g, "tail", -size[0] / 2, y - size[1] / 2, bl / 2, size[0], size[1], size[2], "fur", col, col2)


def deer():
    g, H = animal("forest_deer", 11, 2, (6, 7, 12), "#93603a", "#6e4628", (4, 4, 6), 23, hz=-6.5)
    C(g, "body", -3.05, 11, -6.05, 6.1, 2, 12.1, "fur", "#ead8b4")                    # pale belly
    g.bone("neck", "body", (0, 16, -5))
    C(g, "neck", -1.5, 16, -6.5, 3, 7, 3, "fur", "#93603a")                            # neck rising to the head
    head_box(g, H, 0, -2, -2, 3, 2, 2, "skin", "#3a2418", "x_snout")                 # muzzle
    ears2(g, H, 2.2, (2, 1, 1), "#7a4e2c", tilt=-70)
    for s_, n in ((1, "l"), (-1, "r")):                                                # antlers
        g.bone(f"antler_{n}", "head", (1.2 * s_, 25, -9.5), (0, 0, -18 * s_))
        C(g, f"antler_{n}", 1.2 * s_ - 0.5, 25, -10, 1, 6, 1, "bone", "#e4d4b0")
        C(g, f"antler_{n}", 1.2 * s_ + (0.5 if s_ > 0 else -2.5), 28, -10, 2, 1, 1, "bone", "#e4d4b0")
        C(g, f"antler_{n}", 1.2 * s_ - 0.5, 29, -11.5, 1, 1, 2, "bone", "#e4d4b0")
    tail2(g, 11, 7, 12, (2, 2, 2), "#f4ece0", up=-20)
    return g


def beetle():
    g = mk("crystal_beetle")
    g.bone("body", "hurt_root", (0, 5, 0))
    C(g, "body", -4, 2, -4, 8, 5, 10, "chitin", "#4a3a7a")
    C(g, "body", -4.5, 6, -3.5, 9, 2, 9, "crystal", "#9a6ae8")
    for i, (x, z, h) in enumerate(((-2, -1, 5), (2, 1, 6), (0, 3, 4))):
        g.spike(f"cr{i}", "body", (x, 8, z), (-15, 0, x * 8), 2, h, "#e0b8ff")
    g.bone("head", "body", (0, 4, -4))
    C(g, "head", -3, 2, -8, 6, 4, 4, "chitin", "#3a2e60", None, "x_insect", "#e0b0ff")
    g.bone("horn", "head", (0, 5, -8), (-50, 0, 0))
    C(g, "horn", -0.5, 5, -8.5, 1, 4, 1, "crystal", "#e0b8ff")
    legs(g, "body", 3, 4, 4, -2, 3, 4, "#2e2450")
    return g


def boar():
    g, H = animal("ash_boar", 5, 3, (9, 8, 14), "#4a4446", "#2e2a2c", (7, 6, 5), 10, hz=-6)
    head_box(g, H, 0, -3, -2, 4, 3, 2, "skin", "#7a5a5a", "x_snout")                 # snout
    for s_ in (-1, 1):
        head_box(g, H, 2.6 * s_, -2, -1.5, 1, 2, 1, "bone", "#f0e4c8")                  # tusks
    ears2(g, H, 2.5, (2, 2, 1), "#3a3436", tilt=25)
    for i in range(5):
        C(g, "body", -1, 13 - (i % 2) * 0.5, -5 + i * 2.6, 2, 1.5, 2, "fur", "#1e1a1c")  # bristle ridge
    for (x, z) in ((-2, -3), (2, 1), (-1, 4)):
        C(g, "body", x, 12.9, z, 1, 0.2, 2, "glow", "#ff7a1a", glow=True)               # smouldering embers
    tail2(g, 5, 8, 14, (1, 3, 1), "#2e2a2c", up=-20)
    return g


def hare():
    g = mk("snow_hare")
    W, W2 = "#f4f8fc", "#c8d8e8"
    g.bone("body", "hurt_root", (0, 2, 0))
    C(g, "body", -2.5, 2, -3, 5, 4, 7, "fur", W)
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_f{n}", "hurt_root", (1.5 * s_, 2, -2.5))
        C(g, f"leg_f{n}", 1.5 * s_ - 0.5, 0, -3, 1, 2, 1, "fur", W2)
        g.bone(f"leg_b{n}", "hurt_root", (2 * s_, 3, 3))
        C(g, f"leg_b{n}", 2 * s_ - 1, 0, 1, 2, 3, 4, "fur", W2)                          # big hind feet
    g.bone("head", "body", (0, 6, -3))
    C(g, "head", -2, 5, -6.5, 4, 4, 4, "fur", W, None, "x_vanilla", "#2a1a2a")
    C(g, "head", -0.5, 5.5, -6.7, 1, 1, 1, "skin", "#e8a0b0")                          # pink nose
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (1.3 * s_, 9, -4.5), (-15, 0, -14 * s_))
        C(g, f"ear_{n}", 1.3 * s_ - 0.5, 9, -5, 1, 5, 2, "fur", W)
        C(g, f"ear_{n}", 1.3 * s_ - 0.55, 12.5, -5.05, 1.1, 1.5, 2.1, "fur", "#2a2a30")              # dark ear tips
    tail2(g, 2, 4, 7, (2, 2, 2), "#ffffff", up=0, y=5)
    return g


def fennec():
    g, H = animal("sand_fennec", 4, 1.5, (4, 4, 8), "#e8b878", "#c89050", (4, 4, 4), 9, hz=-3.5)
    C(g, "body", -2.05, 4, -4.05, 4.1, 1.5, 8.1, "fur", "#f8e8c8")                    # cream belly
    head_box(g, H, 0, -2, -2, 2, 2, 2, "skin", "#f4e0c0", "x_snout")                 # pointed muzzle
    ears2(g, H, 1.4, (2, 4, 1), "#e8b878", tilt=28)
    tail2(g, 4, 4, 8, (3, 3, 7), "#e8b878", "#3a2414", up=-25)
    return g


def capybara():
    g, H = animal("bog_capybara", 3, 2, (8, 7, 12), "#8a6440", "#6a4a2c", (5, 5, 7), 11, hz=-5)
    head_box(g, H, 0, -2.5, -1, 4, 2, 1, "skin", "#5a3a24", "x_snout")               # blunt nose
    ears2(g, H, 2.2, (1, 1, 1), "#6a4a2c", tilt=0)
    C(g, "head", -2, 13.5, -10, 4, 0.5, 4, "leaf", "#4a8a3a")                         # lily pad hat
    C(g, "head", -0.5, 14, -8.5, 1, 1, 1, "glow", "#ffd84a", glow=True)               # little flower
    return g


def panda():
    g, H = animal("jade_red_panda", 4, 2, (5, 5, 9), "#c8502a", "#2a1c18", (6, 5, 4), 10, hz=-3.5)
    C(g, "body", -2.55, 4, -4.55, 5.1, 1.5, 9.1, "fur", "#3a2420")                    # dark belly
    head_box(g, H, 0, -2, -1, 3, 2, 1, "skin", "#f4ece0", "x_snout")                 # white muzzle
    for s_ in (-1, 1):
        head_box(g, H, 1.9 * s_, 0.4, -0.15, 1, 1, 0.2, "fur", "#f4ece0")              # white brow marks
    ears2(g, H, 2.2, (2, 2, 1), "#f0e8dc", tilt=12)
    tail2(g, 4, 5, 9, (3, 3, 8), "#c8502a", "#5a2a18", up=-10)
    return g


BUILDERS = {"forest_goblin": goblin, "beastfolk": lambda: beastfolk(False), "beastfolk_warrior": lambda: beastfolk(True),
            "beastfolk_1": lambda: beastfolk(False, 1), "beastfolk_2": lambda: beastfolk(False, 2),
            "beastfolk_warrior_1": lambda: beastfolk(True, 1), "beastfolk_warrior_2": lambda: beastfolk(True, 2),
            "snow_troll": troll, "bog_lurker": lurker, "scarecrow": scarecrow, "crystal_crawler": crawler,
            "desert_scorpion": scorpion, "jade_mantis": mantis, "magma_salamander": salamander, "forest_deer": deer,
            "crystal_beetle": beetle, "ash_boar": boar, "snow_hare": hare, "sand_fennec": fennec, "bog_capybara": capybara,
            "jade_red_panda": panda}


# ================================================================ dungeon mini-bosses
def cape(g, parent, y_top, z, w, h, col, col2=None):
    g.bone("cape", parent, (0, y_top, z), (8, 0, 0))
    C(g, "cape", -w / 2, y_top - h, z, w, h, 1, "cloth", col, col2)


def king():
    """Lich king: floats in a tattered royal robe, skull under a tall crown, soul flames orbit him, rune greatsword."""
    g = mk("forgotten_king")
    BONE_, ROBE, ROBE2, GOLD, SOUL = "#ddd5bc", "#2a1638", "#4a2660", "#e0b040", "#40f0ff"
    g.bone("hover", "hurt_root", (0, 0, 0))
    g.bone("body", "hover", (0, 16, 0))
    C(g, "body", -6, 4, -4, 12, 12, 8, "cloth", ROBE, ROBE2)                         # robe skirt
    C(g, "body", -7, 3, -5, 14, 5, 10, "cloth", "#1e1028", GOLD)                     # wide hem with gold trim
    for i, x in enumerate((-6, -3, 0, 3, 5)):
        C(g, "body", x, 0, -5 + (i % 2), 2, 3 + (i % 2), 1, "cloth", "#1e1028")      # tattered hem strips
    C(g, "body", -4.5, 16, -2.5, 9, 14, 5, "cloth", "#140a1a")                         # dark hollow chest
    for i in range(4):
        C(g, "body", -4.5, 18 + i * 3, -3.1, 9, 1, 1, "bone", BONE_)                 # ribs
    C(g, "body", -0.5, 16, -3.2, 1, 13, 1, "bone", "#f0e8d0")                         # sternum
    C(g, "body", -1.5, 21, -3.4, 3, 3, 1, "glow", SOUL, glow=True)                   # soul heart behind the ribs
    C(g, "body", -9, 27, -4, 18, 4, 8, "cloth", ROBE2, GOLD)                          # royal mantle
    C(g, "body", -7, 30, -4.5, 14, 2, 9, "fur", "#f0ece4", "#2a2a30")                 # ermine collar
    C(g, "body", -6.5, 14, -3, 13, 2, 6, "metal", "#3a2a1a", GOLD)                     # belt
    C(g, "body", -1, 13, -3.3, 2, 3, 1, "glow", "#ff3040", glow=True)                 # ruby buckle
    g.bone("cape", "body", (0, 30, 3.5), (6, 0, 0))
    C(g, "cape", -7, 2, 3.5, 14, 28, 1, "cloth", "#3a0e48", "#6a1e78")
    for i, x in enumerate((-7, -3, 1, 5)):
        C(g, "cape", x, 0, 3.5, 2, 2 + i % 2, 1, "cloth", "#3a0e48")
    g.bone("head", "body", (0, 31, 0))
    C(g, "head", -4, 32, -4, 8, 7, 8, "bone", BONE_, None, "x_hollow", SOUL)
    g.bone("jaw", "head", (0, 32.5, 1))
    C(g, "jaw", -3, 30.5, -4.2, 6, 2, 5, "bone", "#c8c0a8")
    for x in (-2, 0, 2):
        C(g, "jaw", x - 0.5, 32.5, -4.3, 1, 1, 1, "bone", "#f8f4e8")                  # teeth
    g.bone("crown", "head", (0, 39, 0))
    C(g, "crown", -5, 38, -5, 10, 2, 10, "metal", GOLD, "#8a6010")
    for i, (x, z, h) in enumerate(((-4, -5, 4), (-1.5, -5.4, 6), (1.5, -5.4, 6), (4, -5, 4), (-5, 0, 3), (5, 0, 3), (0, 5, 4))):
        g.spike(f"cr{i}", "crown", (x, 40, z), (0, 0, 0), 2, h, GOLD, "metal")
    for x in (-3, 0, 3):
        C(g, "crown", x - 0.5, 38.5, -5.3, 1, 1, 1, "glow", "#ff3040" if x == 0 else SOUL, glow=True)
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (8 * s_, 29, 0))
        C(g, f"arm_{n}", 8 * s_ - 1.5, 15, -1.5, 3, 14, 3, "bone", BONE_)               # bone arm
        C(g, f"arm_{n}", 8 * s_ - 3.5, 25, -4, 7, 6, 8, "metal", GOLD, "#8a6010")     # skull pauldron
        C(g, f"arm_{n}", 8 * s_ - 2.5, 26, -4.3, 5, 3, 1, "bone", BONE_, None, "x_hollow", SOUL)
        g.spike(f"psp_{n}", f"arm_{n}", (8 * s_, 31, 0), (0, 0, -30 * s_), 2, 5, GOLD, "metal")
        C(g, f"arm_{n}", 8 * s_ - 2, 13, -2, 4, 4, 4, "metal", "#5a4a30", GOLD)          # gauntlet
    g.bone("weapon", "arm_r", (-8, 14, 0), (-15, 0, 0))
    C(g, "weapon", -8.5, 9, -1, 1, 7, 2, "wood", "#2a1420")                          # grip
    C(g, "weapon", -11, 15, -2, 6, 2, 4, "metal", GOLD, "#8a6010")                   # crossguard
    C(g, "weapon", -9.5, 17, -1.5, 3, 26, 3, "metal", "#8aa0b0", "#d8f0ff")          # blade
    C(g, "weapon", -8.5, 18, -1.7, 1, 22, 1, "glow", SOUL, glow=True)                # rune channel
    g.bone("orbit", "hover", (0, 34, 0))
    for i in range(3):
        a = math.radians(i * 120)
        C(g, "orbit", 13 * math.cos(a) - 1, 33 + i, 13 * math.sin(a) - 1, 2, 3, 2, "glow", SOUL, glow=True)
    return g


def chieftain():
    """Huge pot-bellied goblin warlord: painted war mask, feather crest, war drum on his back, spiked log club."""
    g = mk("goblin_chieftain")
    SK, SK2 = "#5f9a3e", "#3f6e2a"
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "hurt_root", (4.5 * s_, 10, 0))
        C(g, f"leg_{n}", 4.5 * s_ - 3, 0, -3, 6, 10, 6, "skin", SK)
        C(g, f"leg_{n}", 4.5 * s_ - 3.5, 4, -3.5, 7, 3, 7, "fur", "#6a4a2a")          # fur wraps
        C(g, f"leg_{n}", 4.5 * s_ - 3.5, 0, -5, 7, 2, 8, "skin", SK2)                 # big feet
    g.bone("body", "hurt_root", (0, 10, 0))
    C(g, "body", -9, 9, -7, 18, 13, 12, "skin", SK, SK2)                               # belly
    C(g, "body", -7, 11, -7.3, 14, 9, 1, "skin", "#78b050")                             # paler belly
    C(g, "body", -9.5, 9, -7.5, 19, 3, 13, "metal", "#4a321a", "#c8a050")              # belt
    C(g, "body", -1.5, 9.5, -7.8, 3, 2, 1, "bone", "#f0e6d0")                          # skull buckle
    C(g, "body", -5, 3, -6, 10, 7, 1, "fur", "#5a3a20", "#3a2414")                     # loin fur
    C(g, "body", -8, 22, -5, 16, 8, 10, "skin", SK, SK2)                               # chest
    for y in (24, 27):
        C(g, "body", -6, y, -5.3, 12, 1, 1, "cloth", "#c82a1a")                        # war paint stripes
    for i, x in enumerate((-5, -3, -1, 1, 3, 5)):
        C(g, "body", x - 0.5, 23 + abs(x) * 0.4, -5.5, 1, 2, 1, "bone", "#f4ead4")     # fang necklace
    g.bone("drum", "body", (0, 22, 5))
    C(g, "drum", -5, 16, 5, 10, 10, 6, "wood", "#7a5028", "#4a2e14")
    C(g, "drum", -4.5, 16.5, 11, 9, 9, 1, "skin", "#e8d8b0")                          # drum skin
    for y in (17, 25):
        C(g, "drum", -5.3, y, 4.7, 10.6, 1, 6.6, "cloth", "#c82a1a")                  # red cords
    g.bone("head", "body", (0, 30, -1))
    C(g, "head", -6, 30, -7, 12, 9, 10, "skin", SK, None, "x_goblin", "#ff3a20")
    C(g, "head", -5, 29, -7.6, 10, 3, 4, "skin", SK2)                                  # heavy jaw
    for s_ in (-1, 1):
        g.spike(f"tusk_{'l' if s_ > 0 else 'r'}", "head", (3.5 * s_, 31, -7), (-20, 0, -10 * s_), 1, 4, "#f4ead4", "bone")
    g.bone("mask", "head", (0, 34, -7.5))
    C(g, "mask", -5, 32, -8, 10, 8, 1, "wood", "#c89a50", "#7a4a20", "x_hollow", "#ff4020")   # painted war mask
    C(g, "mask", -5.2, 35, -8.3, 10.4, 1, 1, "cloth", "#c82a1a")
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (6 * s_, 35, -2), (0, 10 * s_, -15 * s_))
        C(g, f"ear_{n}", 6 * s_ if s_ > 0 else -15, 34, -3, 9, 4, 2, "skin", SK)
    g.bone("crest", "head", (0, 39, 0))
    for i, (x, rz, col) in enumerate(((-6, 40, "#d83020"), (-3, 20, "#2a6ad8"), (0, 0, "#e8c020"), (3, -20, "#2a6ad8"), (6, -40, "#d83020"))):
        g.spike(f"feather{i}", "crest", (x * 0.8, 39, 1), (-10, 0, rz), 2, 11 - abs(x) * 0.6, col, "leaf")
    C(g, "crest", -6, 38, -6, 12, 2, 10, "fur", "#3a2a1a")                             # fur headband
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (11 * s_, 28, 0))
        C(g, f"arm_{n}", 11 * s_ - 3, 13, -3, 6, 15, 6, "skin", SK)
        C(g, f"arm_{n}", 11 * s_ - 4, 25, -4, 8, 5, 8, "bone", "#e8dcc0")            # bone pauldron
        C(g, f"arm_{n}", 11 * s_ - 3.5, 14, -3.5, 7, 3, 7, "fur", "#6a4a2a")         # fur bracer
    g.bone("weapon", "arm_r", (-11, 14, 0), (-25, 0, 0))
    C(g, "weapon", -12, 0, -1, 2, 16, 2, "wood", "#5a3a20")                            # handle
    C(g, "weapon", -13.5, 16, -2.5, 5, 12, 5, "wood", "#6a4628", "#3a2414")            # club head
    for i, (dy, rx) in enumerate(((18, -90), (22, -90), (26, -90), (20, 90), (24, 90))):
        g.spike(f"nail{i}", "weapon", (-11, dy, -2.5 if rx < 0 else 2.5), (rx, 0, 0), 1, 3, "#c8c8d0", "metal")
    g.bone("bomb", "arm_l", (11, 13, 0))
    C(g, "bomb", 9, 9, -2, 4, 4, 4, "wood", "#6a4a2a")
    C(g, "bomb", 10.5, 13, -0.5, 1, 2, 1, "glow", "#ffd040", glow=True)
    return g


def keeper():
    """Living forge: armoured hulk with an open furnace belly, twin chimneys, a hammer for a right hand, tongs for a left."""
    g = mk("forge_keeper")
    IRON, DARK, MAG = "#5a5660", "#2a262e", "#ff7a1a"
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "hurt_root", (6 * s_, 15, 0))
        C(g, f"leg_{n}", 6 * s_ - 4, 0, -4, 8, 15, 8, "metal", IRON, DARK)
        C(g, f"leg_{n}", 6 * s_ - 4.5, 0, -6, 9, 4, 10, "metal", DARK, "#4a4650")
        C(g, f"leg_{n}", 6 * s_ - 4.5, 8, -4.5, 9, 4, 9, "metal", DARK)               # knee plate
        C(g, f"leg_{n}", 6 * s_ - 1, 9, -4.8, 2, 2, 1, "glow", MAG, glow=True)
    g.bone("body", "hurt_root", (0, 15, 0))
    C(g, "body", -12, 15, -8, 24, 19, 16, "metal", IRON, DARK)
    C(g, "body", -7, 17, -8.5, 14, 11, 1, "magma", "#3a1208", MAG)                     # furnace mouth
    C(g, "body", -5, 18, -8.8, 10, 8, 1, "glow", "#ffb040", glow=True)                 # fire inside
    for x in (-5, -2, 1, 4):
        C(g, "body", x, 17, -9.2, 1, 11, 1, "metal", "#1e1a20")                        # grate bars
    C(g, "body", -12.5, 28, -8.5, 25, 3, 17, "metal", DARK, "#7a7480")                 # rivetted band
    C(g, "body", -10, 12, -8.6, 20, 6, 1, "cloth", "#5a3820", "#3a2416")               # leather apron
    for s_ in (-1, 1):
        n = "l" if s_ > 0 else "r"
        g.bone(f"chimney_{n}", "body", (6 * s_, 34, 5))
        C(g, f"chimney_{n}", 6 * s_ - 2, 30, 3, 4, 14, 4, "metal", "#3a3640", DARK)
        C(g, f"chimney_{n}", 6 * s_ - 2.5, 43, 2.5, 5, 2, 5, "metal", DARK)
        C(g, f"chimney_{n}", 6 * s_ - 1.5, 44.5, 3.5, 3, 1, 3, "glow", MAG, glow=True)
    g.bone("head", "body", (0, 34, -3))
    C(g, "head", -4.5, 33, -8, 9, 8, 9, "metal", "#4a4650", DARK)
    C(g, "head", -3.5, 36, -8.4, 7, 1, 1, "glow", MAG, glow=True)                      # visor slit
    C(g, "head", -1, 41, -8, 2, 3, 9, "metal", DARK, MAG)                              # crest
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (15 * s_, 31, 0))
        C(g, f"arm_{n}", 15 * s_ - 5, 26, -6, 10, 9, 12, "metal", DARK, MAG)         # huge pauldron
        C(g, f"arm_{n}", 15 * s_ - 3.5, 12, -3.5, 7, 15, 7, "metal", IRON, DARK)
        C(g, f"arm_{n}", 15 * s_ - 1, 30, -6.4, 2, 2, 1, "glow", MAG, glow=True)
    C(g, "arm_r", -21, 0, -6, 12, 12, 12, "metal", "#3a3640", "#8a8490")               # hammer-fist
    C(g, "arm_r", -21.5, 4, -6.5, 13, 4, 13, "magma", "#3a1208", MAG)
    for i, x in enumerate((13, 15.5, 18)):
        C(g, "arm_l", x - 1, 5, -4, 2, 7, 2, "metal", "#3a3640")                       # tong fingers
        C(g, "arm_l", x - 1, 4, -5, 2, 2, 3, "metal", "#8a8490")
    g.bone("ingot", "arm_l", (15.5, 6, -3))
    C(g, "ingot", 13, 3, -5, 5, 2, 3, "glow", "#ffa030", glow=True)
    return g


def warden():
    """Astral mage: floats, star-spattered robe tapering into nothing, void face with star eyes, halo, moon staff."""
    g = mk("star_warden")
    NAVY, BLUE, GOLD, STAR = "#121c48", "#2e4a9a", "#e0b040", "#fff4c0"
    g.bone("hover", "hurt_root", (0, 0, 0))
    g.bone("body", "hover", (0, 16, 0))
    for i, (w, y0, h) in enumerate(((5, 3, 5), (8, 7, 5), (11, 11, 6))):               # robe tapering down
        C(g, "body", -w / 2, y0, -w / 2.6, w, h, w / 1.3, "cloth", NAVY, BLUE)
    C(g, "body", -6, 16, -4, 12, 14, 8, "cloth", NAVY, BLUE)                          # torso
    C(g, "body", -6.5, 16, -4.5, 13, 2, 9, "metal", GOLD, "#8a6010")                   # sash
    C(g, "body", -0.5, 4, -4.2, 1, 26, 1, "metal", GOLD)                               # gold seam
    C(g, "body", -2, 23, -4.6, 4, 4, 1, "glow", "#a8d8ff", glow=True)                  # star brooch
    import random as _r
    rr = _r.Random(7)
    for i in range(14):
        x, y = rr.uniform(-5, 4), rr.uniform(5, 28)
        C(g, "body", x, y, -4.3 if y > 15 else -3.6, 1, 1, 1, "glow", STAR, glow=True)  # embroidered stars
    C(g, "body", -8, 28, -4.5, 16, 3, 9, "metal", GOLD, "#8a6010")                     # mantle
    for s_ in (-1, 1):
        g.spike(f"mantle_{'l' if s_ > 0 else 'r'}", "body", (7 * s_, 31, 0), (0, 0, -20 * s_), 3, 6, GOLD, "metal")
    g.bone("head", "body", (0, 31, 0))
    C(g, "head", -5, 31, -5, 10, 11, 10, "cloth", "#0c1434", BLUE)                      # hood
    C(g, "head", -3.5, 32, -5.2, 7, 7, 1, "cloth", "#02030a")                           # void inside the hood
    for x in (-2, 1):
        C(g, "head", x, 35, -5.4, 1, 1, 1, "glow", "#ffffff", glow=True)                # star eyes
    g.spike("hood_tip", "head", (0, 42, 2), (-35, 0, 0), 3, 5, "#0c1434", "cloth")
    g.bone("halo", "head", (0, 38, 6))
    for i in range(12):
        a = math.radians(i * 30)
        C(g, "halo", 7 * math.cos(a) - 0.5, 38 + 7 * math.sin(a) - 0.5, 6, 1, 1, 1, "glow", "#ffe880", glow=True)
    for s_, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (8 * s_, 29, 0))
        C(g, f"arm_{n}", 8 * s_ - 2.5, 16, -2.5, 5, 13, 5, "cloth", NAVY, GOLD)
        C(g, f"arm_{n}", 8 * s_ - 3.5, 14, -3.5, 7, 5, 7, "cloth", BLUE, GOLD)          # wide cuff
        C(g, f"arm_{n}", 8 * s_ - 1.5, 12, -1.5, 3, 2, 3, "glow", "#a8d8ff", glow=True)  # glowing hand
    g.bone("weapon", "arm_r", (-8, 13, 0))
    C(g, "weapon", -8.5, -4, -0.5, 1, 40, 1, "wood", "#3a2a5a")                         # staff
    C(g, "weapon", -10, 30, -1.5, 4, 2, 3, "metal", GOLD)
    for i, (dy, rz) in enumerate(((32, 30), (35, 10), (38, -15))):
        g.spike(f"moon{i}", "weapon", (-9.5 + i, dy, 0), (0, 0, rz), 2, 3, "#e8f0ff", "glow")  # crescent
    C(g, "weapon", -7.5, 34, -1, 2, 2, 2, "glow", STAR, glow=True)
    g.bone("orbit", "hover", (0, 24, 0))
    for i in range(6):
        a = math.radians(i * 60)
        g.spike(f"star{i}", "orbit", (14 * math.cos(a), 22 + (i % 2) * 4, 14 * math.sin(a)), (0, i * 60, 45), 2, 3, STAR, "glow")
    return g


BUILDERS.update({"forgotten_king": king, "goblin_chieftain": chieftain, "forge_keeper": keeper, "star_warden": warden})


# ================================================================ animations generated from the bones present
def S(speed, amp, phase=0):
    return f"math.sin(query.anim_time*{speed}+{phase})*{amp}"


def animations(g):
    names = {p["name"] for p in g.m.parts}
    has = lambda n: n in names
    A = {}
    idle, walk = {}, {}
    if has("body"): idle["body"] = {"position": [0, S(90, 0.25), 0]}
    if has("head"): idle["head"] = {"rotation": [S(70, 2, 40), 0, 0]}
    for n in ("l", "r"):
        sg = 1 if n == "l" else -1
        if has(f"arm_{n}"): idle[f"arm_{n}"] = {"rotation": [S(90, 2), 0, 0]}
        if has(f"ear_{n}"): idle[f"ear_{n}"] = {"rotation": [0, 0, f"math.max(0,math.sin(query.anim_time*240)-0.9)*{60 * sg}"]}
    if has("tail"): idle["tail"] = {"rotation": [0, S(100, 8), 0]}
    if has("hover"): idle["hover"] = {"position": [0, f"2+{S(100, 1.5)}", 0]}
    if has("jaw"): idle["jaw"] = {"rotation": [f"math.max(0,{S(70, 10)})", 0, 0]}
    if has("halo"): idle["halo"] = {"rotation": [0, 0, "query.anim_time*-45"]}
    if has("drum"): idle["drum"] = {"rotation": [0, 0, S(90, 1)]}
    if has("crest"): idle["crest"] = {"rotation": [S(120, 2), 0, 0]}
    if has("chimney_l"):
        idle["chimney_l"] = {"rotation": [S(200, 1.5), 0, 0]}
        idle["chimney_r"] = {"rotation": [S(200, 1.5, 90), 0, 0]}
    for i in range(6):
        if has(f"tail{i}"): idle[f"tail{i}"] = {"rotation": [S(60, 3, i * 40), S(50, 4, i * 30), 0]}
    walk.update(idle)
    W = 400
    for n, sg in (("l", 1), ("r", -1)):
        if has(f"leg_{n}"): walk[f"leg_{n}"] = {"rotation": [S(W, 32 * sg), 0, 0]}
        if has(f"arm_{n}"): walk[f"arm_{n}"] = {"rotation": [S(W, -26 * sg), 0, 0]}
        if has(f"leg_f{n}"): walk[f"leg_f{n}"] = {"rotation": [S(W, 30 * sg), 0, 0]}
        if has(f"leg_b{n}"): walk[f"leg_b{n}"] = {"rotation": [S(W, -30 * sg), 0, 0]}
        if has(f"leg_{n}1"): walk[f"leg_{n}1"] = {"rotation": [S(W, -28 * sg), 0, 0]}
        for i in range(4):
            if has(f"leg_{n}{i}"):
                walk[f"leg_{n}{i}"] = {"rotation": [0, S(W * 1.5, 18, (i % 2) * 180 + (0 if n == 'l' else 180)),
                                                    S(W * 1.5, 10, (i % 2) * 180 + (90 if n == 'l' else 270))]}
    if has("body") and not has("hover"): walk["body"] = {"position": [0, f"math.abs({S(W, 0.6)})", 0]}
    if has("hover"): walk["hover"] = {"position": [0, f"2+{S(200, 1)}", 0]}; walk["body"] = {"rotation": [8, 0, 0]}
    if has("cape"):
        idle["cape"] = {"rotation": [S(80, 4, 30), 0, S(60, 2)]}
        walk["cape"] = {"rotation": [f"20+{S(400, 8)}", 0, S(200, 3)]}
    if has("orbit"):
        idle["orbit"] = {"rotation": [0, "query.anim_time*60", 0], "position": [0, S(90, 1.2), 0]}
        walk["orbit"] = idle["orbit"]

    A["misc.idle"] = {"loop": True, "animation_length": 4.0, "bones": idle}
    A["move.walk"] = {"loop": True, "animation_length": 0.9, "bones": walk}
    melee = {}
    if has("arm_r"):
        melee["arm_r"] = {"rotation": kf([(0, [0, 0, 0]), (0.15, [-120, 0, -10]), (0.3, [-20, 0, 10]), (0.5, [0, 0, 0])])}
        if has("body"): melee["body"] = {"rotation": kf([(0, [0, 0, 0]), (0.15, [0, 20, 0]), (0.3, [8, -15, 0]), (0.5, [0, 0, 0])])}
    elif has("claw_l"):
        for n, sg in (("l", 1), ("r", -1)):
            melee[f"claw_{n}"] = {"rotation": kf([(0, [0, 0, 0]), (0.15, [-20, 25 * sg, 0]), (0.3, [5, -15 * sg, 0]), (0.5, [0, 0, 0])])}
            if has(f"finger_{n}"): melee[f"finger_{n}"] = {"rotation": kf([(0, [0, 0, 0]), (0.2, [0, -30 * sg, 0]), (0.3, [0, 0, 0])])}
    elif has("blade_l"):
        for n in ("l", "r"):
            melee[f"arm_{n}"] = {"rotation": kf([(0, [0, 0, 0]), (0.12, [-60, 0, 0]), (0.3, [40, 0, 0]), (0.5, [0, 0, 0])])}
    elif has("head"):
        melee["head"] = {"rotation": kf([(0, [0, 0, 0]), (0.12, [-25, 0, 0]), (0.25, [20, 0, 0]), (0.5, [0, 0, 0])])}
        if has("body"): melee["body"] = {"position": kf([(0, [0, 0, 0]), (0.25, [0, 0, -2]), (0.5, [0, 0, 0])])}
    if has("tail0"):
        for i in range(6):
            if has(f"tail{i}"):
                melee[f"tail{i}"] = {"rotation": kf([(0, [0, 0, 0]), (0.15, [-15, 0, 0]), (0.3, [25, 0, 0]), (0.5, [0, 0, 0])])}
    A["attack.melee"] = {"animation_length": 0.5, "bones": melee}
    cast = {}
    for n in ("l", "r"):
        if has(f"arm_{n}"): cast[f"arm_{n}"] = {"rotation": kf([(0, [0, 0, 0]), (0.3, [-160, 0, 15 if n == 'l' else -15]), (0.8, [-160, 0, 0]), (1.0, [0, 0, 0])])}
    if has("head"): cast["head"] = {"rotation": kf([(0, [0, 0, 0]), (0.3, [-25, 0, 0]), (1.0, [0, 0, 0])])}
    if has("body") and not cast.get("arm_l"): cast["body"] = {"rotation": kf([(0, [0, 0, 0]), (0.3, [-15, 0, 0]), (1.0, [0, 0, 0])])}
    A["attack.cast"] = {"animation_length": 1.0, "bones": cast}
    slam = {}
    for n in ("l", "r"):
        if has(f"arm_{n}"): slam[f"arm_{n}"] = {"rotation": kf([(0, [0, 0, 0]), (0.35, [-170, 0, 0]), (0.5, [-20, 0, 0]), (0.8, [0, 0, 0])])}
    if has("body"): slam["body"] = {"rotation": kf([(0, [0, 0, 0]), (0.35, [-12, 0, 0]), (0.5, [20, 0, 0]), (0.8, [0, 0, 0])]),
                                    "position": kf([(0, [0, 0, 0]), (0.35, [0, 1.5, 0]), (0.5, [0, -1.5, 0]), (0.8, [0, 0, 0])])}
    A["attack.slam"] = {"animation_length": 0.8, "bones": slam}
    roar = {}
    if has("head"): roar["head"] = {"rotation": kf([(0, [0, 0, 0]), (0.25, [-35, 0, 0]), (0.8, [-30, 0, 0]), (1.0, [0, 0, 0])])}
    for n, sg in (("l", 1), ("r", -1)):
        if has(f"arm_{n}"): roar[f"arm_{n}"] = {"rotation": kf([(0, [0, 0, 0]), (0.25, [-40, 0, -60 * sg]), (0.8, [-40, 0, -60 * sg]), (1.0, [0, 0, 0])])}
    A["attack.roar"] = {"animation_length": 1.0, "bones": roar}
    A["misc.hurt"] = {"animation_length": 0.35, "bones": {"hurt_root": {"rotation": kf([(0, [0, 0, 0]), (0.08, [-8, 0, 0]), (0.2, [3, 0, 0]), (0.35, [0, 0, 0])])}}}
    os.makedirs(f"{OUT}/geckolib/animations/entity", exist_ok=True)
    json.dump({"format_version": "1.8.0", "animations": A}, open(f"{OUT}/geckolib/animations/entity/{g.m.name}.animation.json", "w"), indent=1)


def build_all():
    for name, fn in BUILDERS.items():
        g = fn()
        g.export()
        animations(g)
    return list(BUILDERS)


if __name__ == "__main__":
    print(build_all())
