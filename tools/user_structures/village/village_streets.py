#!/usr/bin/env python3
"""Village plaza (rigid start piece), streets (terrain_matching) and street terminators."""
import math
from village_pieces import *
import village_pieces2  # noqa: F401  (registers the other houses)

POOL = f"{NS}:beastfolk_village"
GC = 4                      # ground layer of the plaza
PLAZA = 27


def jig_street(front):  # args for t.jig
    return (front, f"{NS}:street", f"{NS}:street", f"{POOL}/streets", "minecraft:dirt_path")


def jig_side(front):
    return (front, f"{NS}:building_entrance", f"{NS}:building_entrance", f"{POOL}/houses", "minecraft:dirt_path")


def sjig(t, x, y, z, args):
    front, name, target, pool, final = args
    t.jig(x, y, z, front, name, target, pool, final)


# =============================================================================================== streets
VERGE_PLANTS = 0.38


def street_surface(t, x, z, W, rng):
    if x in (0, W - 1):
        r = rng.random()
        if r < 0.20: path_cell(t, x, 0, z, rng)
        else: t.p(x, 0, z, ground_cover(rng))
    else:
        path_cell(t, x, 0, z, rng)


def street_props(t, W, L, rng, lamps=(), keep=()):
    """Lamp posts on the verge, bushes, boulders, benches, wood stacks (all on y>=1)."""
    for (x, z) in lamps:
        lamp_post(t, x, 1, z, "spruce", 3)
    free = [(x, z) for x in (0, W - 1) for z in range(1, L - 1)
            if (x, z) not in keep and all(abs(z - kz) > 1 for (kx, kz) in list(keep) + list(lamps) if kx == x)]
    rng.shuffle(free)
    n = max(2, L // 5)
    for i, (x, z) in enumerate(free[:n * 2]):
        kind = i % 6
        if kind == 0: bush(t, x, 1, z, rng, big=True)
        elif kind == 1:
            t.p(x, 1, z, st("mossy_cobblestone"));
            if rng.random() < 0.5: t.p(x, 2, z, st("mossy_cobblestone_slab", type="bottom"))
        elif kind == 2: stump(t, x, 1, z, rng)
        elif kind == 3: t.p(x, 1, z, barrel("up"));
        elif kind == 4: t.p(x, 1, z, hay(rng.choice("xz")))
        else:
            t.p(x, 1, z, log("oak_log", "z")); t.p(x, 1, z + 1, log("oak_log", "z")) if z + 1 < L - 1 else None
    scatter_plants(t, 0, 0, W - 1, L - 1, 0, VERGE_PLANTS, rng)


def make_street(name, L, side_z=(), ends=("north", "south"), W=5, lamp_z=(), seed=None):
    t = VT(name, W, 7, L, seed=seed or (zlib.crc32(name.encode()) & 0xFFFF), ground=0)
    rng = t.rng
    for z in range(L):
        for x in range(W): street_surface(t, x, z, W, rng)
    mid = W // 2
    keep = set()
    for z in side_z:
        sjig(t, 0, 0, z, jig_side("west")); sjig(t, W - 1, 0, z, jig_side("east"))
        keep |= {(0, z), (W - 1, z)}
    for f in ends:
        z = 0 if f == "north" else L - 1
        sjig(t, mid, 0, z, jig_street(f))
    lamps = []
    for i, z in enumerate(lamp_z):
        lamps.append((0 if i % 2 == 0 else W - 1, z))
    street_props(t, W, L, rng, lamps, keep)
    autoconnect_fences(t)
    trim_size(t)
    return t


@piece("streets", 4)
def street_long():
    return make_street("street_long", 31, side_z=(8, 23), lamp_z=(3, 15, 28))


@piece("streets", 3)
def street_mid():
    return make_street("street_mid", 17, side_z=(8,), lamp_z=(3, 13))


@piece("streets", 2)
def street_short():
    return make_street("street_short", 11, side_z=(5,), lamp_z=(2, 9))


@piece("streets", 1)
def crossroad():
    W = L = 7
    t = VT("crossroad", W, 7, L, seed=4242, ground=0)
    rng = t.rng
    for z in range(L):
        for x in range(W):
            inside = (2 <= x <= 4) or (2 <= z <= 4)
            if inside: path_cell(t, x, 0, z, rng)
            else: t.p(x, 0, z, ground_cover(rng))
    for (x, z) in ((2, 2), (4, 2), (2, 4), (4, 4)): path_cell(t, x, 0, z, rng)
    for k in range(7):
        path_cell(t, 3, 0, k, rng); path_cell(t, k, 0, 3, rng)
    sjig(t, 3, 0, 0, jig_street("north")); sjig(t, 3, 0, L - 1, jig_street("south"))
    sjig(t, 0, 0, 3, jig_street("west")); sjig(t, L - 1, 0, 3, jig_street("east"))
    # signpost + lanterns on the corners
    for (x, z) in ((1, 1), (5, 5)): lamp_post(t, x, 1, z, "spruce", 3)
    bush(t, 5, 1, 1, rng, big=True); stump(t, 1, 1, 5, rng)
    scatter_plants(t, 0, 0, W - 1, L - 1, 0, 0.35, rng)
    autoconnect_fences(t)
    trim_size(t)
    return t


# =============================================================================================== terminators
@piece("terminators", 3)
def street_end_lamp():
    W, L = 5, 6
    t = VT("street_end_lamp", W, 7, L, seed=77, ground=0)
    rng = t.rng
    for z in range(L):
        for x in range(W):
            if z <= 3 and 1 <= x <= 3: path_cell(t, x, 0, z, rng)
            elif z <= 1 and x in (0, 4): t.p(x, 0, z, ground_cover(rng))
            else: t.p(x, 0, z, ground_cover(rng))
    sjig(t, 2, 0, 0, jig_street("north"))
    # a lamp post, a bench and bushes close the street
    lamp_post(t, 2, 1, 4, "spruce", 3)
    t.p(1, 1, 3, stairs("spruce", "north")); t.p(3, 1, 3, stairs("spruce", "north"))
    for x in (0, 1, 3, 4): bush(t, x, 1, 5, rng, big=(x in (0, 4)))
    scatter_plants(t, 0, 0, W - 1, L - 1, 0, 0.5, rng)
    autoconnect_fences(t); trim_size(t)
    return t


@piece("terminators", 2)
def street_end_shrine():
    W, L = 5, 7
    t = VT("street_end_shrine", W, 8, L, seed=78, ground=0)
    rng = t.rng
    for z in range(L):
        for x in range(W):
            if z <= 4 and 1 <= x <= 3: path_cell(t, x, 0, z, rng)
            else: t.p(x, 0, z, ground_cover(rng))
    sjig(t, 2, 0, 0, jig_street("north"))
    # small forest shrine: three moss stones round a stump with flowers + lanterns
    t.p(2, 0, 5, st("mossy_cobblestone")); t.p(2, 1, 5, st("mossy_cobblestone_wall")) if False else None
    t.p(2, 1, 5, wall("mossy_cobblestone")); t.p(2, 2, 5, wall("mossy_cobblestone")); t.p(2, 3, 5, lantern())
    for x in (1, 3):
        t.p(x, 1, 5, st("mossy_cobblestone_slab", type="bottom")); t.p(x, 1, 4, st(rng.choice(("poppy", "cornflower", "azure_bluet"))))
    for x in (0, 4): bush(t, x, 1, 4, rng, big=True)
    t.p(2, 1, 6, st("potted_dandelion")) if False else None
    for x in (1, 2, 3): t.p(x, 1, 6, st(rng.choice(("fern", "lily_of_the_valley", "oxeye_daisy", "short_grass"))))
    scatter_plants(t, 0, 0, W - 1, L - 1, 0, 0.4, rng)
    autoconnect_fences(t); trim_size(t)
    return t


# =============================================================================================== plaza
def ring_pos(cx, cz, r, k, n):
    a = 2 * math.pi * (k + 0.5) / n
    return int(round(cx + r * math.cos(a))), int(round(cz + r * math.sin(a))), a


def outward(dx, dz):
    if abs(dx) >= abs(dz): return "east" if dx > 0 else "west"
    return "south" if dz > 0 else "north"


def totem(t, x, z, y0):
    """Carved wooden totem: stacked stripped logs with beak trapdoors, wing stairs, banners and lantern arms."""
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1): t.p(x + dx, y0, z + dz, st("mossy_cobblestone") if (dx or dz) else st("cobblestone"))
    for dx, dz in ((0, -1), (0, 1), (-1, 0), (1, 0)): t.p(x + dx, y0 + 1, z + dz, st("mossy_cobblestone_slab", type="bottom"))
    for k in range(9):
        t.p(x, y0 + 1 + k, z, log("stripped_spruce_log" if k % 3 else "stripped_dark_oak_log", "y"))
    # faces: trapdoor snouts + ears on the south side
    for k in (2, 5):
        t.p(x, y0 + 1 + k, z + 1, trapdoor("dark_oak", "south", "bottom", True))
        t.p(x - 1, y0 + 1 + k + 1, z, stairs("dark_oak", "west", "bottom")) if False else None
    for dx in (-1, 1):
        t.p(x + dx, y0 + 4, z, stairs("spruce", "east" if dx < 0 else "west", "top"))
        t.p(x + dx, y0 + 7, z, stairs("spruce", "east" if dx < 0 else "west", "bottom"))
    t.p(x, y0 + 10, z, stairs("dark_oak", "south", "bottom")); t.p(x - 1, y0 + 10, z, stairs("dark_oak", "east", "bottom")); t.p(x + 1, y0 + 10, z, stairs("dark_oak", "west", "bottom"))
    t.p(x, y0 + 11, z, lantern())
    t.p(x, y0 + 3, z + 1, wall_banner("green", "south")); t.p(x, y0 + 6, z + 1, wall_banner("red", "south"))
    t.p(x, y0 + 4, z - 1, wall_banner("green", "north")); t.p(x - 1, y0 + 5, z, wall_banner("white", "west")); t.p(x + 1, y0 + 5, z, wall_banner("white", "east"))


def well(t, x, z, y0):
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx == 0 and dz == 0:
                t.p(x, y0, z, st("water", level=0)); t.p(x, y0 - 1, z, st("water", level=0)); t.p(x, y0 + 1, z, AIR)
            else:
                t.p(x + dx, y0, z + dz, st("cobblestone")); t.p(x + dx, y0 + 1, z + dz, st("mossy_stone_bricks") if (dx + dz) % 2 else st("stone_bricks"))
    for dx in (-1, 1):
        for dz in (-1, 1):
            for k in (2, 3, 4): t.p(x + dx, y0 + k, z + dz, fence("spruce"))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            ring = dx in (-1, 1) or dz in (-1, 1)
            t.p(x + dx * 2 // 1 if False else x + dx, y0 + 5, z + dz, slab("spruce", "bottom") if ring else stairs("spruce", "south") if False else slab("spruce", "bottom"))
    t.p(x, y0 + 6, z, slab("spruce", "bottom")); t.p(x, y0 + 5, z, st("spruce_planks"))
    t.p(x, y0 + 4, z, lantern(hanging=True))
    t.p(x - 1, y0 + 2, z, st("potted_fern")) if False else None


def stall(t, x, z, y0, facing, colour_a="red", colour_b="white"):
    """3 x 3 market stall; (x, z) = front-centre cell, `facing` = direction customers stand (the counter is in the front row)."""
    fdx, _, fdz = DIRV[facing]
    ux, uz = (1, 0) if facing in ("north", "south") else (0, 1)

    def cell(u, v):                     # u across (-1..1), v from the back (0) to the front (2)
        return (x + ux * u - fdx * (2 - v), z + uz * u - fdz * (2 - v))
    for u in (-1, 1):
        for v in (0, 2):
            cx, cz = cell(u, v)
            for k in range(1, 4): t.p(cx, y0 + k, cz, fence("spruce"))
    for u in (-1, 0, 1):
        for v in (0, 1, 2):
            cx, cz = cell(u, v)
            t.p(cx, y0 + 4, cz, st((colour_a if (u + 1) % 2 == 0 else colour_b) + "_wool"))
    goods = (hay("y"), st("pumpkin"), barrel("up"))
    for u in (-1, 0, 1):
        cx, cz = cell(u, 2)
        t.p(cx, y0 + 1, cz, goods[u + 1])
    cx, cz = cell(0, 0)
    t.p(cx, y0 + 1, cz, chest(facing, LOOT))
    t.p(*(cell(0, 1)[0], y0 + 3, cell(0, 1)[1]), lantern(hanging=True))
    return cell(0, 1)


@piece("centers", 1)
def plaza():
    S, C = PLAZA, PLAZA // 2
    t = VT("plaza", S, GC + 15, S, seed=2024, ground=GC)
    rng = t.rng
    paving = P(("cobblestone", 30), ("mossy_cobblestone", 22), ("gravel", 14), ("andesite", 8), ("dirt_path", 16), ("coarse_dirt", 10))
    for x in range(S):
        for z in range(S):
            r = math.hypot(x - C, z - C) + 1.1 * (vnoise(x / 2.5, 0, z / 2.5, 5) - 0.5) * 2
            for y in range(0, GC): t.p(x, y, z, st("dirt") if y >= GC - 2 else st("stone") if rng.random() < 0.85 else st("cobblestone"))
            if r <= 10.5:
                if 7.3 <= r <= 8.3: t.p(x, GC, z, st("stone_bricks") if rng.random() < 0.6 else st("mossy_stone_bricks"))
                else: t.p(x, GC, z, paving(rng))
            elif r <= 12: t.p(x, GC, z, st("dirt_path") if rng.random() < 0.4 else st("coarse_dirt") if rng.random() < 0.5 else ground_cover(rng))
            else: t.p(x, GC, z, ground_cover(rng))
    # approach paths to the street connectors
    for k in range(0, 14):
        for w in (-1, 0, 1):
            path_cell(t, C + w, GC, k, rng); path_cell(t, C + w, GC, S - 1 - k, rng); path_cell(t, S - 1 - k, GC, C + w, rng)
            path_cell(t, k, GC, C + w, rng)
    # --- fire pit ---
    t.p(C, GC, C, st("cobblestone")); t.p(C, GC + 1, C, campfire(True, "south"))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx or dz:
                t.p(C + dx, GC, C + dz, st("mossy_cobblestone") if (dx + dz) % 2 else st("cobblestone"))
                t.p(C + dx, GC + 1, C + dz, slab("cobblestone" if (dx * dz) else "mossy_cobblestone", "bottom"))
    for k in range(8):
        x, z, a = ring_pos(C, C, 3.4, k, 8)
        t.p(x, GC + 1, z, stairs("spruce", outward(x - C, z - C)))
    # --- landmarks ---
    totem(t, C, C - 8, GC)
    well(t, C + 8, C + 1, GC)
    s1 = stall(t, C - 7, C + 6, GC, "north", "red", "white")
    s2 = stall(t, C + 5, C + 8, GC, "north", "green", "white")
    t.ent(*(s1[0], GC + 1, s1[1]), ENT["npc"]) if False else None
    # --- lamp posts, planters, benches ---
    for k in range(8):
        x, z, a = ring_pos(C, C, 10.0, k, 8)
        if abs(x - C) < 3 or abs(z - C) < 3: continue
        lamp_post(t, x, GC + 1, z, "spruce", 3)
    for (x, z) in ((C - 5, C - 4), (C + 5, C - 5), (C - 4, C + 3), (C + 4, C + 3)):
        for dx, dz in ((0, 0), (1, 0)):
            t.p(x + dx, GC + 1, z + dz, st("oak_planks")) if False else None
        t.p(x, GC + 1, z, barrel("up")); t.p(x + 1, GC + 1, z, st("potted_" + rng.choice(("dandelion", "poppy", "cornflower", "fern", "azure_bluet", "oxeye_daisy"))))
    for k in (1, 3, 5, 7):
        x, z, a = ring_pos(C, C, 6.2, k, 8)
        t.p(x, GC + 1, z, stairs("spruce", outward(x - C, z - C)))
    # woodpile + hay by the totem, flowers
    woodpile(t, C - 3, GC + 1, C - 11, "x", 4)
    for (x, z) in ((C + 3, C - 10), (C + 4, C - 9)): hay_stack(t, x, GC + 1, z, rng)
    for (x, z) in ((2, 2), (S - 3, 2), (2, S - 3), (S - 3, S - 3), (4, 5), (S - 5, S - 6)): bush(t, x, GC + 1, z, rng, big=True)
    # --- people ---
    for (x, z, k) in ((C - 2, C + 4, "npc"), (C + 2, C + 3, "child"), (C + 5, C, "warrior"), (C - 4, C - 2, "warrior"), (C + 4, C - 3, "npc"),
                      (C - 7, C + 5, "npc"), (C + 5, C + 7, "child")):
        t.ent(x, GC + 1, z, ENT[k])
    # --- connectors: north / east / south streets, west landmark (great hall) ---
    sjig(t, C, GC, 0, jig_street("north")); sjig(t, S - 1, GC, C, jig_street("east")); sjig(t, C, GC, S - 1, jig_street("south"))
    t.jig(0, GC + 1, C, "west", f"{NS}:building_entrance", f"{NS}:building_entrance", f"{POOL}/landmarks", "minecraft:air")
    scatter_plants(t, 0, 0, S - 1, S - 1, GC, 0.22, rng)
    top = max(y for (_, y, _) in t.b) + 1
    clear_air(t, 0, 0, S - 1, S - 1, GC + 1, top)
    autoconnect_fences(t)
    trim_size(t)
    return t


@piece("terminators", 2)
def street_end_oak():
    """The old village oak: a big tree with benches round the trunk closes the street (rigid pad with foundation)."""
    from village_pieces2 import open_pad
    W, L = 13, 13
    t = open_pad("street_end_oak", W, L, 24, seed=79)
    rng = t.rng
    y0 = G + 1
    for z in range(L):
        for x in range(W):
            if x in (5, 6, 7) and z <= 6: path_cell(t, x, G, z, rng)
            elif (x - 6) ** 2 + (z - 8) ** 2 <= 9: t.p(x, G, z, st("podzol", snowy=False) if rng.random() < 0.6 else st("coarse_dirt"))
    t.jig(6, JY, 0, "north", f"{NS}:street", f"{NS}:street", "minecraft:empty", "minecraft:air")
    for (x, z) in ((6, 8), (7, 8), (6, 9), (7, 9)):
        for k in range(8): t.p(x, y0 + k, z, log("oak_log", "y"))
    for (x, z) in ((5, 8), (8, 9), (6, 10), (7, 7)):
        if rng.random() < 0.7: t.p(x, y0, z, log("oak_log", "y"))
    for (dy, r) in ((6, 3), (7, 4), (8, 4), (9, 4), (10, 3), (11, 2)):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                x, z = 6 + dx, 8 + dz
                if dx * dx + dz * dz > r * r + 1 or not (0 <= x < W and 0 <= z < L): continue
                if rng.random() < 0.07: continue
                t.p(x, y0 + dy, z, leaves("oak_leaves"), only_empty=True)
    for (x, z, f) in ((4, 8, "west"), (4, 9, "west"), (9, 8, "east"), (9, 9, "east"), (6, 11, "south"), (7, 11, "south")):
        t.p(x, y0, z, stairs("spruce", f))
    lamp_post(t, 3, y0, 5, "spruce", 2); lamp_post(t, 9, y0, 5, "spruce", 2)
    for (x, z) in ((1, 3), (11, 3), (1, 11), (11, 11)): bush(t, x, y0, z, rng, big=True)
    t.ent(5, y0, 10, f"{NS}:beastfolk_child") if False else None
    top = max(y for (_, y, _) in t.b) + 1
    clear_air(t, 0, 0, W - 1, L - 1, G + 1, top)
    scatter_plants(t, 0, 0, W - 1, L - 1, G, 0.4, rng)
    mushrooms(t, 0, 0, W - 1, L - 1, G, 0.12, rng)
    autoconnect_fences(t); trim_size(t)
    return t
