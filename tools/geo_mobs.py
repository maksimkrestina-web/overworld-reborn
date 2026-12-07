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


def beastfolk(warrior):
    g = mk("beastfolk_warrior" if warrior else "beastfolk")
    SK, HAIR = "#e8b894", "#7a5232"
    tunic = ("#4a6a34", "#a88a50") if not warrior else ("#5a4632", "#8a8a90")
    top = biped(g, (4, 12), (8, 12, 4), (8, 8, 8), (4, 12), SK, tunic, "#4a3a2a", "x_human_scar" if warrior else "x_human", "#d09a30")
    C(g, "body", -4.5, 12, -2.5, 9, 2, 5, "metal", "#3a2a1a", "#c8a060")           # belt
    C(g, "body", -4.5, 22, -2.5, 9, 2, 5, "fur", "#c8b8a0")                         # fur collar
    for s in (-1, 1):
        C(g, f"leg_{'l' if s > 0 else 'r'}", s * 2.2 - 2.5, 0, -2.5, 5, 4, 5, "cloth", "#3a2a1a")   # boots
    C(g, "head", -4.5, top + 5, -4.5, 9, 4, 9, "fur", HAIR)                         # hair
    C(g, "head", -4.5, top + 1, 2.5, 9, 4, 2, "fur", HAIR)                          # hair back
    for s, n in ((1, "l"), (-1, "r")):                                               # wolf ears
        g.bone(f"ear_{n}", "head", (3 * s, top + 8, 0), (0, 0, -15 * s))
        C(g, f"ear_{n}", 3 * s - 1.5, top + 8, -1, 3, 4, 2, "fur", HAIR)
        C(g, f"arm_{n}", 4 * s + 2 * s - 2.5, top - 10, -2.5, 5, 2, 5, "metal", "#3a2a1a")  # wristband
    g.bone("tail", "body", (0, 13, 2), (35, 0, 0))
    C(g, "tail", -1.5, 4, 2, 3, 3, 9, "fur", HAIR, "#e8d8c0")
    for x in (-2, 0, 2):
        C(g, "body", x - 0.5, 20, -2.6, 1, 1, 1, "bone", "#f0e6d0")                  # fang necklace
    if warrior:
        C(g, "arm_l", 6 - 2.5, top - 4, -2.5, 5, 4, 5, "metal", "#7a7a80")             # pauldron
        C(g, "body", -4.5, 14, -2.6, 9, 7, 1, "metal", "#6a5a48", "#9a9aa0")            # leather breastplate
        g.bone("weapon", "arm_r", (-6, 2, 0), (10, 0, 0))
        C(g, "weapon", -6.5, -6, -0.5, 1, 30, 1, "wood", "#5a3a20")                   # spear
        C(g, "weapon", -7, 23, -1, 2, 5, 2, "metal", "#d0d0d8")
    else:
        g.bone("bag", "body", (4, 20, 0))
        C(g, "bag", 3.5, 13, -3, 3, 4, 3, "cloth", "#8a6a40")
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


def deer():
    g = mk("forest_deer")
    hy, fr = quad(g, 15, (6, 6, 12), (4, 5, 6), (2, 12), "#8a5a34", "#6e4628", neck_up=7)
    C(g, "body", -3.05, 12, -6.1, 6, 3, 12, "fur", "#e8d8b8")                    # pale belly
    g.bone("neck", "body", (0, 17, -5), (-25, 0, 0))
    C(g, "neck", -1.5, 16, -7, 3, 7, 3, "fur", "#8a5a34")
    snout(g, hy, fr, 2, 2, 2, "#2a1a14")
    ears(g, hy - 1, 2.5, (1, 3, 2), "#7a4e2c", tilt=60)
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"antler_{n}", "head", (1.5 * s, hy, -9), (-10, 0, -25 * s))
        C(g, f"antler_{n}", 1.5 * s - 0.5, hy, -9.5, 1, 7, 1, "bone", "#e8dcc0")
        C(g, f"antler_{n}", 1.5 * s - 0.5, hy + 4, -12.5, 1, 1, 3, "bone", "#e8dcc0")
        C(g, f"antler_{n}", 1.5 * s - 0.5 + 1.5 * s, hy + 6, -9.5, 1, 3, 1, "bone", "#f0e6cc")
    tail(g, (0, 17, 6), (2, 3, 2), "#f4ecdc", up=-20)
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
    g = mk("ash_boar")
    hy, fr = quad(g, 10, (9, 8, 13), (7, 6, 6), (3, 6), "#4a4040", "#3a3232", neck_up=0, eye="#ff7a1a")
    snout(g, hy, fr, 4, 3, 2, "#6a5050")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"tusk_{n}", "head", (2 * s, hy - 5, fr - 1), (-20, 0, 0))
        C(g, f"tusk_{n}", 2 * s - 0.5, hy - 5, fr - 1.5, 1, 3, 1, "bone", "#f0e8d0")
    ears(g, hy, 3, (2, 2, 1), "#3e3434", tilt=20)
    g.bone("mane", "body", (0, 14, 0))
    C(g, "mane", -1.5, 14, -5, 3, 2, 10, "magma", "#2a2020", "#ff8a2a", glow=False)
    tail(g, (0, 11, 6.5), (1, 4, 1), "#3a3232", up=40)
    return g


def hare():
    g = mk("snow_hare")
    hy, fr = quad(g, 5, (5, 5, 7), (4, 4, 4), (2, 3), "#f0f4f8", "#e0e8f0", neck_up=1)
    snout(g, hy, fr, 1, 1, 1, "#e8a0a8")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (1 * s, hy, -4), (-10, 0, -10 * s))
        C(g, f"ear_{n}", s - 0.5, hy, -5, 1, 6, 2, "fur", "#f4f8fc")
    tail(g, (0, 6, 3.5), (3, 3, 2), "#ffffff", up=0)
    return g


def fennec():
    g = mk("sand_fennec")
    hy, fr = quad(g, 7, (5, 5, 9), (5, 4, 5), (2, 5), "#e8c088", "#d8a868", neck_up=1)
    snout(g, hy, fr, 3, 2, 2, "#f4dcb0")
    ears(g, hy - 1, 2, (3, 5, 1), "#e0b478", tilt=25)
    tail(g, (0, 8, 4.5), (3, 3, 8), "#e8c088", "#fff4e0", up=25)
    return g


def capybara():
    g = mk("bog_capybara")
    hy, fr = quad(g, 8, (9, 8, 13), (6, 6, 7), (3, 4), "#8a6a48", "#6a5038", neck_up=0)
    snout(g, hy, fr, 5, 3, 2, "#6a4e36")
    ears(g, hy, 2.5, (1, 1, 1), "#5a4030")
    g.bone("lily", "head", (0, hy, -6), (0, 20, 0))
    C(g, "lily", -2, hy, -8, 4, 1, 4, "leaf", "#4f8a3a", "#ffb0d0")
    return g


def panda():
    g = mk("jade_red_panda")
    hy, fr = quad(g, 8, (6, 6, 10), (6, 5, 5), (2, 5), "#c8502a", "#2e221e", neck_up=1)
    C(g, "body", -3.05, 5, -5.05, 6, 2, 10, "fur", "#3a2420")                    # dark belly
    snout(g, hy, fr, 4, 2, 2, "#f4ece0")
    C(g, "head", -3.05, hy - 3, fr - 0.1, 2, 2, 1, "fur", "#f4ece0")              # white face marks
    C(g, "head", 1.05, hy - 3, fr - 0.1, 2, 2, 1, "fur", "#f4ece0")
    ears(g, hy, 2.5, (2, 2, 1), "#f0e8dc", tilt=20)
    tail(g, (0, 9, 5), (3, 3, 9), "#c8502a", "#5a2a18", up=20)
    return g


BUILDERS = {"forest_goblin": goblin, "beastfolk": lambda: beastfolk(False), "beastfolk_warrior": lambda: beastfolk(True),
            "snow_troll": troll, "bog_lurker": lurker, "scarecrow": scarecrow, "crystal_crawler": crawler,
            "desert_scorpion": scorpion, "jade_mantis": mantis, "magma_salamander": salamander, "forest_deer": deer,
            "crystal_beetle": beetle, "ash_boar": boar, "snow_hare": hare, "sand_fennec": fennec, "bog_capybara": capybara,
            "jade_red_panda": panda}


# ================================================================ dungeon mini-bosses
def cape(g, parent, y_top, z, w, h, col, col2=None):
    g.bone("cape", parent, (0, y_top, z), (8, 0, 0))
    C(g, "cape", -w / 2, y_top - h, z, w, h, 1, "cloth", col, col2)


def king():
    g = mk("forgotten_king")
    BONE_, ROBE, GOLD = "#d8d0b8", ("#2a1a3a", "#4a2a5a"), "#d8b040"
    top = biped(g, (4, 18), (12, 16, 7), (10, 10, 10), (4, 18), BONE_, ROBE, "#1e1428", "x_hollow", "#40e0ff")
    for s, n in ((1, "l"), (-1, "r")):
        C(g, f"leg_{n}", s * 3.2 - 2.5, 0, -2.5, 5, 5, 5, "metal", "#4a4250", GOLD)
        C(g, f"arm_{n}", s * 8 - 3.5, top - 5, -3.5, 7, 5, 7, "metal", GOLD, "#8a6a20")
        g.spike(f"pspike_{n}", f"arm_{n}", (s * 8, top, 0), (0, 0, -25 * s), 2, 4, GOLD, "metal")
    for i in range(4):
        C(g, "body", -4.5, top - 4 - i * 3, -3.8, 9, 1, 1, "bone", "#e8e0c8")
    C(g, "body", -0.5, top - 14, -3.9, 1, 13, 1, "bone", "#e8e0c8")
    C(g, "body", -6.5, 18, -4, 13, 2, 8, "metal", "#3a2a1a", GOLD)
    C(g, "body", -6.5, 6, -4, 13, 12, 8, "cloth", "#24162e", GOLD)
    g.bone("crown", "head", (0, top + 10, 0))
    C(g, "crown", -5.5, top + 9, -5.5, 11, 2, 11, "metal", GOLD, "#ff3040")
    for i, (x, z) in enumerate(((-4.5, -5), (0, -5.5), (4.5, -5), (-5, 0), (5, 0), (-4.5, 4.5), (4.5, 4.5))):
        g.spike(f"cr{i}", "crown", (x, top + 11, z), (0, 0, 0), 2, 4 if i != 1 else 6, GOLD, "metal")
    C(g, "crown", -1, top + 11, -6, 2, 2, 1, "glow", "#ff3040", glow=True)
    C(g, "head", -2, top, -5.6, 4, 2, 1, "bone", "#c8c0a8")
    cape(g, "body", top - 1, 3.6, 13, 26, "#3a1048", "#6a2070")
    g.bone("weapon", "arm_r", (-8, top - 16, 0), (-25, 0, 0))
    C(g, "weapon", -8.5, top - 19, -1, 1, 6, 2, "wood", "#3a2010")
    C(g, "weapon", -10.5, top - 13, -2, 5, 1, 4, "metal", GOLD)
    C(g, "weapon", -9, top - 12, -1.5, 2, 22, 3, "metal", "#9ab8c8", "#40e0ff")
    C(g, "weapon", -8.5, top + 10, -1, 1, 2, 2, "glow", "#40e0ff", glow=True)
    return g


def chieftain():
    g = mk("goblin_chieftain")
    SK = "#4f8a3a"
    top = biped(g, (6, 10), (14, 12, 9), (12, 10, 10), (6, 14), SK, ("#5a3a20", "#a87a40"), "#3a2a18", "x_goblin", "#ff4020", arm_gap=0.5, hunch=10)
    C(g, "body", -7.5, 9, -5, 15, 3, 10, "metal", "#3a2a1a", "#c8a060")
    C(g, "body", -4, 3, -5.2, 8, 7, 1, "fur", "#6a4a2a")
    C(g, "body", -6, 15, -4.8, 12, 5, 1, "skin", "#3a6a2a")
    for i, x in enumerate((-5, -2.5, 0, 2.5, 5)):
        C(g, "body", x - 0.5, 20 - abs(x) * 0.3, -5, 1, 2, 1, "bone", "#f0e6d0")
    C(g, "head", -1.5, top + 3, -6, 3, 3, 2, "skin", "#3f7a2e")
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"ear_{n}", "head", (6 * s, top + 6, 0), (0, 0, -20 * s))
        C(g, f"ear_{n}", 6 * s if s > 0 else -13, top + 5, -1, 7, 3, 2, "skin", SK)
        C(g, "head", 2.5 * s - 0.5, top + 1, -5.6, 1, 2, 1, "bone", "#f0e6d0")
        C(g, f"arm_{n}", s * 10.5 - 3.5, top - 4, -3.5, 7, 4, 7, "bone", "#e8dcc0")
        g.spike(f"horn_{n}", "head", (5 * s, top + 10, -2), (-20, 0, -35 * s), 2, 7, "#e8dcc0", "bone")
    g.bone("skullcap", "head", (0, top + 10, 0))
    C(g, "skullcap", -5, top + 9, -6, 10, 4, 9, "bone", "#e8dcc0")
    C(g, "skullcap", -3.5, top + 10, -7, 2, 2, 1, "glow", "#ff4020", glow=True)
    C(g, "skullcap", 1.5, top + 10, -7, 2, 2, 1, "glow", "#ff4020", glow=True)
    for i, x in enumerate((-3, 0, 3)):
        g.spike(f"feather{i}", "skullcap", (x, top + 13, 2), (-25, 0, x * 6), 2, 8, ("#d83020", "#2a6ad8", "#e8c020")[i], "leaf")
    g.bone("weapon", "arm_r", (-10.5, top - 13, 0), (-30, 0, 0))
    C(g, "weapon", -11, top - 16, -1, 2, 18, 2, "wood", "#5a3a20")
    C(g, "weapon", -12.5, top, -2.5, 5, 7, 5, "bone", "#e8dcc0")
    g.spike("wspike", "weapon", (-10, top + 4, -2.5), (-90, 0, 0), 1, 3, "#c8c8d0", "metal")
    return g


def keeper():
    g = mk("forge_keeper")
    IRON, DARK, MAG = "#5a5a64", "#2e2a30", "#ff7a1a"
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "hurt_root", (5 * s, 16, 0))
        C(g, f"leg_{n}", 5 * s - 3.5, 0, -3.5, 7, 16, 7, "metal", IRON, DARK)
        C(g, f"leg_{n}", 5 * s - 4, 0, -5, 8, 4, 9, "metal", DARK)
        C(g, f"leg_{n}", 5 * s - 2.5, 7, -4, 5, 3, 1, "magma", "#3a1a10", MAG)
    g.bone("body", "hurt_root", (0, 16, 0), (8, 0, 0))
    C(g, "body", -9, 16, -6, 18, 18, 12, "metal", IRON, DARK)
    C(g, "body", -5, 21, -6.5, 10, 8, 1, "magma", "#4a1a0a", MAG)
    C(g, "body", -3, 23, -7, 6, 4, 1, "glow", "#ffb040", glow=True)
    C(g, "body", -8, 12, -6.6, 16, 12, 1, "cloth", "#6a4028", "#3a2416")
    for s in (-1, 1):
        g.spike(f"pipe_{'l' if s > 0 else 'r'}", "body", (s * 5, 34, 4), (-10, 0, s * 8), 3, 8, "#3a3036", "metal")
    g.bone("head", "body", (0, 34, -2))
    C(g, "head", -5, 34, -7, 10, 9, 10, "metal", "#4a4a54", DARK)
    C(g, "head", -4, 37, -7.5, 8, 2, 1, "glow", MAG, glow=True)
    C(g, "head", -6, 34, -4, 12, 3, 4, "metal", DARK)
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"arm_{n}", "body", (12 * s, 32, -1))
        C(g, f"arm_{n}", 12 * s - 3.5, 12, -4.5, 7, 20, 7, "metal", IRON, DARK)
        C(g, f"arm_{n}", 12 * s - 5, 26, -5.5, 10, 7, 9, "metal", DARK, MAG)
        C(g, f"arm_{n}", 12 * s - 4, 10, -5, 8, 5, 8, "metal", "#3a3a42")
    g.bone("weapon", "arm_r", (-12, 13, -1), (-20, 0, 0))
    C(g, "weapon", -13, 0, -1, 2, 28, 2, "wood", "#3a2414")
    C(g, "weapon", -16, 22, -5, 8, 8, 10, "metal", "#3a3a42", "#8a8a94")
    C(g, "weapon", -16.5, 24, -5.5, 9, 4, 11, "magma", "#4a1a0a", MAG)
    return g


def warden():
    g = mk("star_warden")
    ROBE, GOLD, STAR = ("#1a2a5a", "#2e4a8a"), "#d8b040", "#a8d8ff"
    top = biped(g, (4, 20), (10, 16, 6), (9, 10, 9), (4, 18), "#2a3a6a", ROBE, "#14204a", "x_hollow", STAR)
    C(g, "body", -6, 4, -4, 12, 16, 8, "cloth", "#142048", "#3a5aa8")
    C(g, "body", -5.5, 30, -3.5, 11, 2, 7, "metal", GOLD)
    C(g, "body", -0.5, 8, -4.1, 1, 22, 1, "metal", GOLD)
    C(g, "body", -2, 24, -3.7, 4, 4, 1, "glow", STAR, glow=True)
    g.bone("hood", "head", (0, top + 10, 0))
    C(g, "hood", -5.5, top - 0.5, -3.5, 11, 11, 9, "cloth", "#101a40")
    C(g, "hood", -5.5, top + 10, -5, 11, 1, 10, "cloth", "#101a40")
    for s, n in ((1, "l"), (-1, "r")):
        C(g, f"arm_{n}", s * 7 - 3, top - 7, -3, 6, 7, 6, "cloth", "#142048", GOLD)
    cape(g, "body", top - 1, 3.2, 12, 30, "#0e1638", "#2e4a8a")
    for i in range(5):
        C(g, "cape", -5 + i * 2.5, top - 25 + (i * 7) % 11, 3.5, 1, 1, 1, "glow", "#fff4c0", glow=True)
    g.bone("orbit", "hurt_root", (0, top + 6, 0))
    for i in range(5):
        a = i * 72
        x, z = 11 * math.cos(math.radians(a)), 11 * math.sin(math.radians(a))
        g.spike(f"star{i}", "orbit", (x, top + 6 + (i % 2) * 3, z), (0, a, 0), 2, 3, "#fff4c0", "glow")
    g.bone("weapon", "arm_r", (-7, top - 16, 0), (-10, 0, 0))
    C(g, "weapon", -7.5, top - 24, -0.5, 1, 34, 1, "wood", "#3a2a5a")
    C(g, "weapon", -9, top + 8, -2, 4, 1, 4, "metal", GOLD)
    g.spike("staff_star", "weapon", (-7, top + 9, 0), (0, 45, 0), 3, 6, STAR, "crystal")
    C(g, "weapon", -8, top + 10, -1, 2, 2, 2, "glow", "#ffffff", glow=True)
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
    if has("body"): idle["body"] = {"rotation": [S(90, 1.5), 0, 0]}
    if has("head"): idle["head"] = {"rotation": [S(70, 3, 40), S(40, 6), 0]}
    for n in ("l", "r"):
        sg = 1 if n == "l" else -1
        if has(f"arm_{n}"): idle[f"arm_{n}"] = {"rotation": [S(90, 3), 0, S(90, 3 * sg)]}
        if has(f"ear_{n}"): idle[f"ear_{n}"] = {"rotation": [0, 0, S(180, 6 * sg, 90 if n == "l" else 0)]}
    if has("tail"): idle["tail"] = {"rotation": [0, S(120, 15), 0]}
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
    if has("body"): walk["body"] = {"rotation": [S(2 * W, 1.5), S(W, 3), S(W, 2)], "position": [0, f"math.abs({S(W, 0.8)})", 0]}
    if has("cape"):
        idle["cape"] = {"rotation": [S(80, 4, 30), 0, S(60, 2)]}
        walk["cape"] = {"rotation": [f"20+{S(400, 8)}", 0, S(200, 3)]}
    if has("orbit"):
        idle["orbit"] = {"rotation": [0, "query.anim_time*60", 0], "position": [0, S(90, 1.2), 0]}
        walk["orbit"] = idle["orbit"]
    if has("crown"): idle["crown"] = {"rotation": [0, 0, S(45, 1.5)]}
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
    A["misc.hurt"] = {"animation_length": 0.35, "bones": {"hurt_root": {"rotation": kf([(0, [0, 0, 0]), (0.08, [-10, 0, 5]), (0.2, [4, 0, -2]), (0.35, [0, 0, 0])])}}}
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
