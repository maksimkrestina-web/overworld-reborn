#!/usr/bin/env python3
"""Amethyst Colossus arena -- structure template generator.

Writes data/overworld_reborn/structure/boss_arena/crystal.nbt (DataVersion 4671 = Minecraft 1.21.11).
69 x 44 x 69 blocks, floor level F = 8  ->  boss_arena_crystal.json needs  start_height = -8.

Layout (all measured from the centre column C):
    r <= 22.5          flat fight floor, lodestone altar in the middle, four flush pylon pads at (+-6, +-6)
    22.5 .. 31.5       six rising rings of seats
    31.5 .. 34.5       crown wall with buttresses, glass bays, spires and broken arch ribs
    south              9-wide gate avenue with two gate towers
    north              raised dais (vault + chests + barrels) in an alcove of the wall

Usage:  python3 arena.py [out.nbt]          (needs observatory.py and nbtio.py next to it)
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbtio
import observatory as O
from observatory import (T, st, AIR, stairs, wallb, pane, lantern, cluster, chest, barrel, vault, P, outward, OPP, DIRV,
                         vnoise, spire, overgrow, autoconnect, validate)

NS = "overworld_reborn"
CHEST_LOOT = f"{NS}:chests/boss_arena"
VAULT_LOOT = f"{NS}:vault/boss_crystal"

# ----------------------------------------------------------------------------- geometry
W = 69                      # footprint (x and z)
C = 34                      # centre column
F = 8                       # y of the floor blocks (the walking surface is F + 1)
H = F + 36
R_FLOOR, R_CLEAR, R_SEAT, R_OUT = 22.5, 21.5, 31.5, 34.5
TIER_W = 1.55
PI = math.pi
START_HEIGHT = -F           # value for boss_arena_crystal.json

# ----------------------------------------------------------------------------- palettes
FOUND = P(("tuff", 8), ("polished_tuff", 1), ("calcite", 1))
BODY = P(("tuff", 6), ("polished_tuff", 1), ("tuff_bricks", 2))
SEATTOP = P(("polished_tuff", 5), ("tuff_bricks", 3), ("calcite", 1))
WALLM = P(("tuff_bricks", 6), ("polished_tuff", 3), ("tuff", 1), ("calcite", 1))
BUTT = P(("tuff_bricks", 5), ("polished_tuff", 3), ("chiseled_tuff_bricks", 1))
DAIS = P(("polished_tuff", 4), ("tuff_bricks", 3), ("calcite", 1))
FLOOR_BASE = P(("polished_tuff", 5), ("tuff_bricks", 4), ("calcite", 2), ("smooth_quartz", 1))
FROG = st("pearlescent_froglight", axis="y")


def polar(x, z):
    dx, dz = x - C, z - C
    return math.hypot(dx, dz), math.atan2(dz, dx), dx, dz


def tier_of(d):
    return int((d - R_FLOOR) / TIER_W)


def in_gate(dx, dz): return dz > 0 and abs(dx) <= 4 and math.hypot(dx, dz) > R_FLOOR
def in_apse(dx, dz): return dz < 0 and abs(dx) <= 7 and math.hypot(dx, dz) > R_FLOOR
def in_tower(dx, dz): return 5 <= abs(dx) <= 8 and dz >= 28 and math.hypot(dx, dz) <= R_OUT


def bay(d, th):
    """(distance to the nearest buttress axis, distance to the centre of the bay between two buttresses)"""
    kb = round(th / (PI / 8))
    dth = th - kb * PI / 8
    return abs(d * dth), d * (PI / 16 - abs(dth))


def wall_height(x, z):
    return F + 12 + int(vnoise(x / 6, 0, z / 6, 5) * 4)           # F+12 .. F+15


# ----------------------------------------------------------------------------- fight floor
def floor_block(d, th, dx, dz):
    m = max(abs(dx), abs(dz))
    if m <= 2:                                                       # altar: 5x5 quartz inlay around the lodestone
        if m == 0: return st("chiseled_quartz_block")
        return st("smooth_quartz") if m == 1 else st("polished_diorite")
    for sx in (-6, 6):                                               # pylon pads (flush, the mod grows crystals on them)
        for sz in (-6, 6):
            px, pz = abs(dx - sx), abs(dz - sz)
            if max(px, pz) <= 1: return st("chiseled_tuff_bricks") if px == pz == 0 else st("polished_tuff")
            if max(px, pz) == 2: return st("tuff_bricks")
    if d > R_CLEAR: return st("polished_deepslate") if (round(dx) + round(dz)) % 2 == 0 else st("deepslate_tiles")
    spoke = 99.0                                                     # perpendicular distance to the nearest of 8 spokes
    for j in range(8):
        dl = (th - j * PI / 4 + PI) % (2 * PI) - PI
        if abs(dl) < PI / 4: spoke = min(spoke, d * abs(math.sin(dl)))
    ring = min(abs(d - 12), abs(d - 18)) <= 0.5
    on_spoke = spoke <= 0.55 and 3.5 < d < 21
    if ring and on_spoke: return FROG                                # light nodes where spokes cross rings
    if ring: return st("amethyst_block")
    if on_spoke: return st("polished_diorite")
    return FLOOR_BASE


# ----------------------------------------------------------------------------- seats and wall
def seat_cell(t, x, z, d, dx, dz):
    k = tier_of(d)
    h = F + 1 + k
    for y in range(F, h): t.p(x, y, z, BODY)
    out = outward(dx, dz)
    ux, _, uz = DIRV[out]
    nd = math.hypot(dx - ux, dz - uz)
    nk = tier_of(nd) if nd > R_FLOOR else -1
    t.p(x, h, z, stairs("polished_tuff", out) if nk < k else SEATTOP)    # inner edge of a ring is a stair step


def wall_cell(t, x, z, d, th):
    top = wall_height(x, z)
    u, mid = bay(d, th)
    for y in range(F, top + 1):
        if mid <= 1.5 and F + 8 <= y <= F + (12 if mid <= 0.8 else 11):   # glass bay, recessed from both sides
            t.p(x, y, z, pane("purple_stained_glass") if 32.4 <= d < 33.6 else AIR)
            continue
        if y >= F + 9 and vnoise(x / 3.5, y / 3.5, z / 3.5, 7) > 0.76: continue        # collapsed section
        t.p(x, y, z, st("chiseled_tuff_bricks") if y == F + 7 else WALLM)
    if (x + z) % 2 == 0 and vnoise(x / 2.5, 7, z / 2.5, 9) > 0.3: t.p(x, top + 1, z, WALLM)   # broken battlements


def buttresses(t):
    for x in range(W):
        for z in range(W):
            d, th, dx, dz = polar(x, z)
            if not (29.0 <= d <= R_OUT) or in_gate(dx, dz) or in_apse(dx, dz) or in_tower(dx, dz): continue
            u, mid = bay(d, th)
            if u > 1.4: continue
            ytop = F + 17 if d >= 32.5 else F + 16 if d >= 31.5 else F + 13 if d >= 30.3 else F + 10
            y0 = F + 2 + tier_of(d) if d <= R_SEAT else F
            for y in range(y0, ytop + 1): t.p(x, y, z, BUTT)


# ----------------------------------------------------------------------------- gate (south)
def gate_floor(dx, dz):
    ax = abs(dx)
    if ax <= 1: return st("polished_diorite") if dz % 2 else st("smooth_quartz")
    if ax == 3 and dz in (26, 30): return FROG
    if ax == 2: return st("polished_tuff")
    return st("tuff_bricks") if ax == 4 else st("calcite")


def gate_cell(t, x, z, dx, dz):
    ax = abs(dx)
    t.p(x, F, z, stairs("polished_tuff", "north") if dz == W - 1 - C else gate_floor(dx, dz))
    if dz < 31: return                                                # open corridor between the seat rings
    open_top = F + 8 if ax <= 3 else F + 7
    top = F + 14 + int(vnoise(x / 3, 0, z / 3, 23) * 2)
    for y in range(F + 1, top + 1):
        if y <= open_top: t.p(x, y, z, AIR)
        elif y == open_top + 1: t.p(x, y, z, st("chiseled_tuff_bricks"))
        else: t.p(x, y, z, WALLM)
    if (x + z) % 2 == 0: t.p(x, top + 1, z, WALLM)


def tower_cell(t, x, z, dx, dz):
    ax = abs(dx)
    top = (F + 22 if ax in (6, 7) else F + 20) + int(vnoise(x / 3, 0, z / 3, 17) * 2)
    for y in range(F, top + 1):
        t.p(x, y, z, st("chiseled_tuff_bricks") if y in (F + 8, F + 15) else WALLM)
    if ax == 5 and dz in (31, 33):                                    # arrow slits facing the avenue
        for y in (F + 11, F + 12): t.p(x, y, z, pane("purple_stained_glass"))
    if (x + z) % 2 == 0: t.p(x, top + 1, z, WALLM)


# ----------------------------------------------------------------------------- dais (north)
def apse_cell(t, x, z, d, dx, dz):
    r, ax = -dz, abs(dx)
    if r >= 33:                                                       # back wall of the alcove
        for y in range(F, wall_height(x, z) + 1):
            t.p(x, y, z, st("chiseled_tuff_bricks") if (y == F + 7 or (ax in (2, 6) and y > F + 3)) else WALLM)
        return
    top = F if r <= 22 else F + min(r - 22, 3)
    for y in range(F, top): t.p(x, y, z, BODY)
    if 23 <= r <= 25: t.p(x, top, z, stairs("polished_tuff", "north"))      # three steps up from the arena
    elif r <= 22: t.p(x, top, z, FLOOR_BASE)
    else: t.p(x, top, z, st("amethyst_block") if ax == 0 and r % 4 == 0 else DAIS)
    if d >= R_SEAT:                                                   # arch of the crown wall over the dais
        open_top = F + 10 if ax <= 5 else F + 9
        for y in range(F + 4, wall_height(x, z) + 1):
            t.p(x, y, z, AIR if y <= open_top else st("chiseled_tuff_bricks") if y == open_top + 1 else WALLM)


# ----------------------------------------------------------------------------- set pieces
def obelisk(t, cx, cz):
    for ox in (-1, 0, 1):
        for oz in (-1, 0, 1):
            t.p(cx + ox, F + 1, cz + oz, "polished_tuff")
            for y in (F + 2, F + 3, F + 4):
                t.p(cx + ox, y, cz + oz, "chiseled_tuff_bricks" if (y == F + 3 and (ox or oz)) else "tuff_bricks")
            if ox and oz: t.p(cx + ox, F + 5, cz + oz, st("tuff_brick_slab", type="bottom", waterlogged=False))
            elif ox or oz: t.p(cx + ox, F + 5, cz + oz, stairs("tuff_brick", outward(ox, oz) and OPP[outward(ox, oz)]))
    t.p(cx, F + 5, cz, "amethyst_block")
    t.p(cx, F + 6, cz, "budding_amethyst")
    t.clear -= {(cx + a, y, cz + b) for a in range(-3, 4) for b in range(-3, 4) for y in range(F + 5, F + 16)}
    spire(t, (cx, F + 7, cz), (0, 1, 0), 4, 1.1, skip_clear=False)


def rib(t, k, tmax):
    """A broken dome rib: springs from a buttress top and arcs in over the arena like the skeleton of a shattered dome."""
    th = k * PI / 8
    c, s = math.cos(th), math.sin(th)
    RH, RV, D0, Y0 = 30.0, 16.0, 2.8, F + 16.0              # ellipse: horizontal / vertical radius, centre
    n = int(240 * tmax)
    last = None
    for i in range(n + 1):
        a = i / 240 * PI / 2
        d, y = D0 + RH * math.cos(a), Y0 + RV * math.sin(a)
        cx, cz = C + d * c, C + d * s
        r = 1.65 - 0.55 * (a / (PI / 2))
        R = int(math.ceil(r))
        tip = a > (tmax * PI / 2) * 0.82
        for x in range(int(cx) - R, int(cx) + R + 2):
            for z in range(int(cz) - R, int(cz) + R + 2):
                for yy in range(int(y) - R, int(y) + R + 2):
                    if (x + .5 - cx) ** 2 + (yy + .5 - y) ** 2 + (z + .5 - cz) ** 2 <= r * r:
                        if tip: t.p(x, yy, z, st("budding_amethyst") if (x * 7 + yy * 3 + z) % 9 == 0 else st("amethyst_block"))
                        elif i % 24 < 3: t.p(x, yy, z, st("chiseled_tuff_bricks"))
                        else: t.p(x, yy, z, WALLM)
        last = (cx, y, cz, a)
    cx, y, cz, a = last                                       # crystal tuft growing off the broken end, along the rib
    tx, ty = -RH * math.sin(a), RV * math.cos(a)             # tangent in (d, y)
    spire(t, (round(cx), round(y), round(cz)), (tx / math.hypot(tx, ty) * c, ty / math.hypot(tx, ty), tx / math.hypot(tx, ty) * s),
          5, 1.3, skip_clear=False)


def corner_spires(t):
    for sx, sz in ((5, 5), (W - 6, 5), (5, W - 6), (W - 6, W - 6)):
        ox, oz = (-1 if sx < C else 1), (-1 if sz < C else 1)
        for a in range(-5, 6):                                         # tuff plinth, so the crystal never floats
            for b in range(-5, 6):
                if math.hypot(a, b) <= 4.7:
                    for y in range(0, F): t.p(sx + a, y, sz + b, "tuff")
        spire(t, (sx, F, sz), (0.10 * ox, 1, 0.10 * oz), 19, 2.7, skip_clear=False)
        spire(t, (sx - 4 * ox, F, sz - 4 * oz), (0.05 * ox, 1, 0.05 * oz), 10, 1.6, skip_clear=False)


def pick_top(t, d0, th):
    """A plain full block (not a stair edge) on the top seat rings, as close as possible to polar (d0, th); (x, y_of_block, z) or None."""
    tx, tz = C + d0 * math.cos(th), C + d0 * math.sin(th)
    cands = []
    for x in range(int(tx) - 4, int(tx) + 6):
        for z in range(int(tz) - 4, int(tz) + 6):
            d, _, dx, dz = polar(x, z)
            if not (R_FLOOR + 4 < d <= R_SEAT - 0.6) or in_gate(dx, dz) or in_apse(dx, dz): continue
            y = F + 1 + tier_of(d)
            if t.n(x, y, z) in ("polished_tuff", "tuff_bricks", "calcite"): cands.append((math.hypot(x - tx, z - tz), x, y, z))
    return min(cands)[1:] if cands else None


# ============================================================================= BUILD
def build():
    O.SEEDS.clear()
    O.REPLACEABLE = O.REPLACEABLE + ("tuff", "tuff_bricks", "calcite", "chiseled_tuff_bricks")
    t = T(W, H, W, 20261210, ground=F - 1)
    rng = t.rng

    # crystal growth seeds: rim, gate towers, rib tips, dais wall
    for k in range(16):
        th = k * PI / 8
        O.SEEDS.append((C + 32.5 * math.cos(th), F + 13, C + 32.5 * math.sin(th), 7.5, 0.25 + 0.5 * vnoise(k, 0, 0, 3)))
    O.SEEDS.extend([(C - 6.5, F + 20, C + 31, 7, 0.8), (C + 6.5, F + 20, C + 31, 7, 0.8), (C, F + 9, C - 32, 6, 0.55)])
    ribs = {1: .62, 3: .85, 5: .5, 7: .75, 9: .6, 11: .9, 13: .55, 15: .8}
    for k, tm in ribs.items():
        th = k * PI / 8
        O.SEEDS.append((C + 22 * math.cos(th), F + 24, C + 22 * math.sin(th), 5, 0.6))

    # --- ground pass -------------------------------------------------------------------------------------
    for x in range(W):
        for z in range(W):
            d, th, dx, dz = polar(x, z)
            if d > R_OUT: continue
            for y in range(F): t.p(x, y, z, FOUND)
            if d <= R_FLOOR: t.p(x, F, z, floor_block(d, th, dx, dz))
            elif in_gate(dx, dz): gate_cell(t, x, z, dx, dz)
            elif in_apse(dx, dz): apse_cell(t, x, z, d, dx, dz)
            elif in_tower(dx, dz): tower_cell(t, x, z, dx, dz)
            elif d <= R_SEAT: seat_cell(t, x, z, d, dx, dz)
            else: wall_cell(t, x, z, d, th)
    buttresses(t)

    # --- keep-clear volumes (no crystals, no clutter) ------------------------------------------------------
    for x in range(W):
        for z in range(W):
            d, th, dx, dz = polar(x, z)
            if d <= R_CLEAR:
                for y in range(F + 1, F + 15): t.clear.add((x, y, z))
            elif in_gate(dx, dz):
                for y in range(F + 1, F + 10): t.clear.add((x, y, z))
            elif in_apse(dx, dz) and -dz >= 23:
                for y in range(F + 1, F + 11): t.clear.add((x, y, z))

    # --- dais: vault, chests, barrels, lantern posts ---------------------------------------------------------
    zv = C - 32
    t.p(C, F + 4, zv, vault("south", VAULT_LOOT))
    for sx in (-4, 4): t.p(C + sx, F + 4, zv, chest("south", CHEST_LOOT))
    for sx in (-6, 6): t.p(C + sx, F + 4, zv, barrel(CHEST_LOOT))
    for sx in (-2, 2):
        t.p(C + sx, F + 4, zv, wallb("polished_tuff")); t.p(C + sx, F + 5, zv, wallb("polished_tuff"))
        t.p(C + sx, F + 6, zv, lantern())
    for sx in (-3, 3, -5, 5): t.p(C + sx, F + 4, zv + 2, st("candle", candles=3, lit=True, waterlogged=False))
    # gate lanterns hang from the lintel
    for sx in (-2, 2): t.p(C + sx, F + 8, C + 32, lantern(hanging=True))

    # --- cover obelisks and altar ---------------------------------------------------------------------------
    for j in range(8):
        th = (22.5 + 45 * j) * PI / 180
        obelisk(t, round(C + 15 * math.cos(th)), round(C + 15 * math.sin(th)))
    t.p(C, F + 1, C, "lodestone")

    # --- seat-ring chests and lantern posts -----------------------------------------------------------------
    for kb in (0.5, 8.5):
        spot = pick_top(t, 30.6, kb * PI / 8)
        if spot:
            x, y, z = spot
            face = OPP[outward(x - C, z - C)]
            t.p(x, y + 1, z, chest(face, CHEST_LOOT))
            for d6 in DIRV.values():
                for yy in range(y + 1, y + 4): t.clear.add((x + d6[0], yy, z + d6[2]))
            for yy in range(y + 1, y + 4): t.clear.add((x, yy, z))
    for kb in (1.5, 2.5, 5.5, 6.5, 7.5, 9.5, 10.5, 13.5, 14.5, 15.5):
        spot = pick_top(t, 30.8, kb * PI / 8)
        if spot:
            x, y, z = spot
            t.p(x, y + 1, z, wallb("polished_tuff")); t.p(x, y + 2, z, wallb("polished_tuff")); t.p(x, y + 3, z, lantern())

    # --- carve open air above the whole arena (explicit air so hills/trees are cleared) ---------------------------
    for x in range(W):
        for z in range(W):
            d = polar(x, z)[0]
            if d > R_OUT: continue
            for y in range(F + 1, F + (23 if d <= 26 else 19)):
                if (x, y, z) not in t.b: t.p(x, y, z, AIR)

    # --- crystal architecture ---------------------------------------------------------------------------------
    for k, tm in ribs.items(): rib(t, k, tm)
    for k in (0, 2, 6, 8, 10, 14):
        th = k * PI / 8
        spire(t, (round(C + 32.8 * math.cos(th)), F + 17, round(C + 32.8 * math.sin(th))),
              (-0.22 * math.cos(th), 1, -0.22 * math.sin(th)), rng.randint(9, 13), 1.9)
    for sx in (-1, 1):
        spire(t, (C + 6 * sx, F + 22, C + 31), (0.15 * sx, 1, 0), 8, 1.7)
    corner_spires(t)
    overgrow(t, density=0.6)

    # --- the altar crown of clusters (after overgrowth so nothing removes them) --------------------------------------
    for ox, oz in ((2, 0), (-2, 0), (0, 2), (0, -2)): t.p(C + ox, F + 1, C + oz, cluster("full", "up"))

    autoconnect(t)
    t.report = dict(zip(("unsupported_crystals_removed", "floating"), validate(t)))
    return t


def stats(t):
    from collections import Counter
    c = Counter(b.name[10:] for b in t.b.values())
    return c


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "crystal.nbt"
    t = build()
    nbtio.dump(t.to_nbt(), out)
    c = stats(t)
    print("wrote", out, len(t.b), "blocks;", t.report["unsupported_crystals_removed"], "orphan crystals dropped;",
          len(t.report["floating"]), "floating props;", "amethyst blocks", c["amethyst_block"], "budding", c["budding_amethyst"],
          "clusters", c["amethyst_cluster"] + sum(v for k, v in c.items() if k.endswith("_bud")))
    for p in t.report["floating"][:10]: print("  floating:", p)
