# ================================================================ small wonders scattered across the world (Twilight-Forest-like)
# Executed in the worldgen namespace right after dungeons.py (DG, P, st, stairs, slab, wallb, lantern, chest, barrel, STRUCT, put ...).
WONDER_TPL = {}
SHRINE = lambda: st(f"{NS}:ancient_shrine", charged="true")
GLOWCAP = lambda: st(f"{NS}:glow_cap")


def small(name, size, seed):
    t = DG(size[0], size[1], size[2], seed)
    return t, t.rng


def ground(t, cells, y, pal, depth=2):
    for (x, z) in cells:
        t.p(x, y, z, pal)
        for k in range(1, depth + 1): t.p(x, y - k, z, st("dirt"), only_empty=True)
        for yy in range(y + 1, t.size[1]): t.p(x, yy, z, AIR, only_empty=True)


def disc(cx, cz, r):
    return [(x, z) for x in range(int(cx - r), int(cx + r) + 1) for z in range(int(cz - r), int(cz + r) + 1) if math.hypot(x - cx, z - cz) <= r]


def hollow_log():
    t, rng = small("hollow_log", (13, 7, 7), 101)
    G = 2
    LOG = lambda: st(rng.choice(["oak_log", "dark_oak_log"]) if False else "oak_log", axis="x")
    for x in range(1, 12):
        for y in range(G + 1, G + 6):
            for z in range(1, 6):
                d = math.hypot(y - (G + 3), z - 3)
                if 1.6 < d <= 2.6:
                    t.p(x, y, z, st("oak_log", axis="x") if rng.random() > 0.15 else st("moss_block"))
                elif d <= 1.6:
                    t.p(x, y, z, AIR)
        if rng.random() < 0.5: t.p(x, G + 6, 3, st("moss_carpet"))
    for x in range(1, 12):
        t.p(x, G + 1, 3, st("moss_carpet") if x % 3 else GLOWCAP())
    for x in (0, 12):
        for z in range(1, 6):
            t.p(x, G + 1, z, st("brown_mushroom") if rng.random() < 0.4 else AIR)
    t.p(6, G + 1, 2, *chest("east", f"{NS}:chests/wonder_small"))
    for (x, z) in ((3, 6), (9, 0), (10, 6)): t.p(x, G + 1, z, st("fern"))
    t.finalize()
    return t, G


def stone_circle():
    t, rng = small("stone_circle", (15, 8, 15), 202)
    G = 2; C = 7
    ground(t, disc(C, C, 7), G, P(("grass_block", 5), ("moss_block", 3), ("podzol", 1)))
    for k in range(8):
        a = k * math.pi / 4
        x, z = C + int(round(math.cos(a) * 5.5)), C + int(round(math.sin(a) * 5.5))
        h = rng.randint(2, 4)
        for y in range(G + 1, G + 1 + h):
            t.p(x, y, z, P(("mossy_stone_bricks", 3), ("stone_bricks", 2), ("cracked_stone_bricks", 1), ("mossy_cobblestone", 1)))
        if h >= 3 and k % 2 == 0:
            nx, nz = C + int(round(math.cos(a + math.pi / 4) * 5.5)), C + int(round(math.sin(a + math.pi / 4) * 5.5))
            t.p(nx, G + h, nz, slab("mossy_stone_brick"))
        t.p(x, G + 1 + h, z, st("moss_carpet") if rng.random() < 0.5 else AIR)
    for (x, z) in disc(C, C, 1.5): t.p(x, G, z, st("chiseled_stone_bricks") if (x + z) % 2 else st("mossy_stone_bricks"))
    t.p(C, G + 1, C, SHRINE())
    for (x, z) in ((C - 2, C), (C + 2, C), (C, C - 2), (C, C + 2)): t.p(x, G + 1, z, candle(None, True, rng))
    for _ in range(10):
        x, z = rng.randint(1, 13), rng.randint(1, 13)
        if t.is_air(x, G + 1, z) and math.hypot(x - C, z - C) < 6.5: t.p(x, G + 1, z, rng.choice([st("fern"), st("short_grass"), st("firefly_bush")]))
    t.finalize()
    return t, G


def fairy_ring():
    t, rng = small("fairy_ring", (11, 6, 11), 303)
    G = 2; C = 5
    ground(t, disc(C, C, 5), G, P(("grass_block", 4), ("moss_block", 2)))
    for k in range(16):
        a = k * math.pi / 8
        x, z = C + int(round(math.cos(a) * 4)), C + int(round(math.sin(a) * 4))
        t.p(x, G + 1, z, GLOWCAP() if k % 3 == 0 else st("red_mushroom" if k % 2 else "brown_mushroom"))
    t.p(C, G, C, st("moss_block")); t.p(C, G + 1, C, st("firefly_bush"))
    for (x, z) in ((C - 1, C + 1), (C + 1, C - 1)): t.p(x, G + 1, z, st("lily_of_the_valley"))
    t.p(C + 1, G + 1, C + 1, st("allium")); t.p(C - 1, G + 1, C - 1, st("blue_orchid"))
    t.p(C, G - 1, C, *barrel(f"{NS}:chests/wonder_small"))                               # buried fairy gift
    t.finalize()
    return t, G


def wanderer_camp():
    t, rng = small("wanderer_camp", (13, 8, 13), 404)
    G = 2; C = 6
    ground(t, disc(C, C, 6), G, P(("grass_block", 4), ("coarse_dirt", 2), ("dirt_path", 1)))
    t.p(C, G, C, st("cobblestone")); t.p(C, G + 1, C, st("campfire", facing="north", lit="false", signal_fire="false", waterlogged="false"))
    for (x, z) in ((C - 2, C), (C + 2, C), (C, C + 2)): t.p(x, G + 1, z, st("spruce_log", axis="x" if x != C else "z"))
    for x in range(C - 5, C - 1):                                                       # lean-to tent
        for y in range(G + 1, G + 4):
            z = C - 3 + (y - G - 1)
            t.p(x, y, C - 4 + (y - G - 1), st("brown_wool") if (x + y) % 3 else st("white_wool"))
    for y in range(G + 1, G + 4): t.p(C - 1, y, C - 4, st("spruce_fence"))
    t.p(C - 4, G + 1, C - 3, st("white_bed", facing="west", part="head", occupied="false"))
    t.p(C - 3, G + 1, C - 3, st("white_bed", facing="west", part="foot", occupied="false"))
    t.p(C + 3, G + 1, C - 2, *barrel(f"{NS}:chests/wonder_small"))
    t.p(C + 3, G + 2, C - 2, st("lantern", hanging="false", waterlogged="false"))
    t.p(C + 4, G + 1, C - 2, st("crafting_table"))
    for (x, z) in ((C + 2, C + 4), (C - 3, C + 4)): t.p(x, G + 1, z, st("hay_block", axis="y"))
    t.finalize()
    return t, G


def crystal_geode():
    t, rng = small("crystal_geode", (11, 9, 11), 505)
    G = 3; C = 5
    for x in range(11):
        for y in range(9):
            for z in range(11):
                d = math.sqrt((x - C) ** 2 + ((y - G) * 1.2) ** 2 + (z - C) ** 2)
                if d <= 3.2: t.p(x, y, z, AIR)
                elif d <= 4.0: t.p(x, y, z, st("amethyst_block") if rng.random() > 0.25 else st("budding_amethyst"))
                elif d <= 4.8: t.p(x, y, z, st("calcite"))
                elif d <= 5.3 and y <= G + 2: t.p(x, y, z, st("smooth_basalt"))
    for x in range(11):                                                                 # cracked open at the top
        for z in range(11):
            for y in range(G + 3, 9):
                if math.hypot(x - C - 1, z - C) < 2.6: t.p(x, y, z, AIR)
    for x in range(1, 10):
        for z in range(1, 10):
            for y in range(1, 8):
                if t.is_air(x, y, z) and t.n(x, y - 1, z) in ("amethyst_block", "budding_amethyst") and rng.random() < 0.5:
                    t.p(x, y, z, st("amethyst_cluster" if rng.random() < 0.6 else "large_amethyst_bud", facing="up", waterlogged="false"))
    t.p(C, G - 2, C, *chest("north", f"{NS}:chests/wonder_crystal"))
    t.p(C + 1, G - 2, C, st(f"{NS}:crystal_sprout"))
    t.finalize()
    return t, G


def frost_shrine():
    t, rng = small("frost_shrine", (11, 10, 11), 606)
    G = 2; C = 5
    ground(t, disc(C, C, 5), G, P(("snow_block", 4), ("packed_ice", 2), ("blue_ice", 1)))
    for (x, z) in ((C - 3, C), (C + 3, C)):
        for y in range(G + 1, G + 7): t.p(x, y, z, st("packed_ice") if y < G + 6 else st("blue_ice"))
    for x in range(C - 3, C + 4): t.p(x, G + 7, C, st("blue_ice") if abs(x - C) < 3 else st("packed_ice"))
    t.p(C, G + 6, C, st("ice"))
    t.p(C, G + 1, C, SHRINE())
    for (x, z) in ((C - 1, C - 2), (C + 1, C + 2), (C + 2, C - 1)): t.p(x, G + 1, z, st(f"{NS}:frost_lily"))
    t.p(C, G + 1, C + 3, *chest("north", f"{NS}:chests/wonder_small"))
    t.finalize()
    return t, G


def ash_pit():
    t, rng = small("ash_pit", (11, 6, 11), 707)
    G = 3; C = 5
    for (x, z) in disc(C, C, 5):
        d = math.hypot(x - C, z - C)
        if d <= 2.2:
            t.p(x, G - 1, z, st("magma_block")); t.p(x, G, z, st("lava", level="0") if d < 1.5 else st("magma_block"))
        elif d <= 3.4:
            t.p(x, G, z, st("obsidian") if rng.random() < 0.5 else st("crying_obsidian") if rng.random() < 0.2 else st("blackstone"))
        else:
            t.p(x, G, z, st(f"{NS}:ash_block") if rng.random() < 0.6 else st(f"{NS}:volcanic_rock"))
            if rng.random() < 0.25: t.p(x, G + 1, z, st(f"{NS}:ember_bloom"))
        for k in (1, 2): t.p(x, G - k - (1 if d <= 2.2 else 0), z, st("basalt", axis="y"), only_empty=True)
        for y in range(G + 1, 6): t.p(x, y, z, AIR, only_empty=True)
    t.p(C + 4, G + 1, C, *chest("west", f"{NS}:chests/wonder_small"))
    for (x, z) in ((C - 4, C - 1), (C - 1, C + 4)):
        t.p(x, G + 1, z, st(f"{NS}:volcanic_bricks")); t.p(x, G + 2, z, st("campfire", facing="north", lit="true", signal_fire="false", waterlogged="false"))
    t.finalize()
    return t, G


def druid_grove():
    t, rng = small("druid_grove", (15, 16, 15), 808)
    G = 2; C = 7
    ground(t, disc(C, C, 7), G, P(("moss_block", 4), ("grass_block", 3), ("rooted_dirt", 1)))
    for y in range(G + 1, G + 9):                                                       # old twisted tree
        for (dx, dz) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            t.p(C + dx, y, C + dz, st("dark_oak_log", axis="y"))
    for (dx, dz, ax) in ((2, 0, "x"), (-1, 1, "x"), (0, 2, "z"), (1, -1, "z")):
        t.p(C + dx, G + 1, C + dz, st("dark_oak_log", axis=ax))
    for x in range(C - 5, C + 7):
        for z in range(C - 5, C + 7):
            for y in range(G + 8, G + 13):
                d = math.sqrt((x - C - 0.5) ** 2 + ((y - G - 10) * 1.6) ** 2 + (z - C - 0.5) ** 2)
                if d <= 5.2 and rng.random() > 0.08: t.p(x, y, z, st("dark_oak_leaves", persistent="true", distance="1", waterlogged="false"))
    for (x, z) in ((C - 3, C - 3), (C + 4, C - 2), (C - 2, C + 4), (C + 4, C + 4)):        # lanterns hanging from the crown
        for y in range(G + 5, G + 8): t.p(x, y, z, st("iron_chain", axis="y", waterlogged="false"))
        t.p(x, G + 4, z, st("lantern", hanging="true", waterlogged="false"))
    t.p(C + 3, G + 1, C + 1, SHRINE())
    for (x, z) in ((C - 3, C + 1), (C + 1, C - 4)): t.p(x, G + 1, z, st("firefly_bush"))
    for _ in range(14):
        x, z = rng.randint(1, 13), rng.randint(1, 13)
        if t.is_air(x, G + 1, z): t.p(x, G + 1, z, rng.choice([st("fern"), GLOWCAP(), st("lily_of_the_valley"), st("moss_carpet")]))
    t.finalize()
    return t, G


FOREST = [B["forest"], "minecraft:forest", "minecraft:dark_forest", "minecraft:birch_forest", "minecraft:old_growth_birch_forest",
          "minecraft:flower_forest", "minecraft:taiga", "minecraft:old_growth_spruce_taiga", "minecraft:old_growth_pine_taiga"]
GRASSY = FOREST + ["minecraft:plains", "minecraft:meadow", "minecraft:cherry_grove", "minecraft:savanna", B["jade"], B["crimson"]]
WONDERS = (
    ("hollow_log", hollow_log, FOREST + [B["marsh"], "minecraft:swamp"], 9, 3, 51001),
    ("stone_circle", stone_circle, GRASSY, 14, 5, 51002),
    ("fairy_ring", fairy_ring, FOREST + [B["marsh"], "minecraft:flower_forest", "minecraft:meadow"], 12, 4, 51003),
    ("wanderer_camp", wanderer_camp, GRASSY + ["minecraft:snowy_taiga", B["oasis"]], 16, 6, 51004),
    ("crystal_geode", crystal_geode, [B["crystal"]], 8, 3, 51005),
    ("frost_shrine", frost_shrine, [B["frost"], "minecraft:snowy_plains", "minecraft:ice_spikes", "minecraft:grove"], 12, 4, 51006),
    ("ash_pit", ash_pit, [B["volcano"]], 9, 3, 51007),
    ("druid_grove", druid_grove, FOREST, 18, 7, 51008),
)
for (name, fn, biomes, spacing, sep, salt) in WONDERS:
    tpl, depth = fn()
    put(f"data/{NS}/structure/wonders/{name}.nbt", tpl.to_nbt())
    WONDER_TPL[name] = tpl
    STRUCT[name] = ([f"wonders/{name}"], "minecraft:empty", biomes, "surface_structures", "beard_thin", -(depth + 1), spacing, sep, salt)
