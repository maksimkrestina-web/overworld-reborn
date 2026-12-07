"""Ports the Overworld Reborn data pack (v3 builder parts) into the mod, with the v4 fixes:
coherent Great Forest, beastfolk village, calmer marsh, mod mobs in biomes, boss arenas, mod-item loot, English names."""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from content import ITEMS, ENTITIES

BUILD = "/home/claude/build"
RES = "/home/claude/mod/src/main/resources"
PARTS = ["part_head", "part_biomes3", "part_caves", "part_ores", "part_features3", "part_nbt", "part_sign", "part_structures3"]
src = {p: open(f"{BUILD}/{p}.py", encoding="utf-8").read() for p in PARTS}
EXTRA_LANG = {}


def sub(part, old, new, regex=False, count=1):
    s = src[part]
    if regex:
        s2, n = re.subn(old, new, s, count=count, flags=re.S)
    else:
        n = s.count(old); s2 = s.replace(old, new)
    assert n >= 1, (part, old[:70])
    src[part] = s2


# ---------------------------------------------------------------- NBT: doubles/floats + entities in templates
sub("part_nbt", "    elif tag == TAG_STRING:", "    elif tag == TAG_DOUBLE: buf.write(struct.pack('>d', float(v)))\n"
    "    elif tag == TAG_FLOAT: buf.write(struct.pack('>f', float(v)))\n    elif tag == TAG_STRING:")
sub("part_nbt", '"entities": L(TAG_COMPOUND, [])', '"entities": L(TAG_COMPOUND, getattr(self, "entities", []))')
sub("part_nbt", "    if isinstance(v, bool): return TAG_BYTE", "    if isinstance(v, bool): return TAG_BYTE\n    if isinstance(v, float): return TAG_DOUBLE")

# ---------------------------------------------------------------- signs + named dungeon mobs become translatable
SIGN_EN = {"Здесь покоится": "Here lies", "Забытый Король": "the Forgotten King", "Не тревожь сон": "Do not wake him"}
sub("part_sign", 'msgs = [{"text": l} for l in (lines + ["", "", "", ""])[:4]]',
    'msgs = [({"translate": SIGN_KEY[l], "fallback": l} if l in SIGN_KEY else {"text": l}) for l in (lines + ["", "", "", ""])[:4]]')
NAMED_EN = {"Звёздный страж": "Star Guardian", "Страж склепа": "Crypt Guard", "Иссохший латник": "Withered Man-at-Arms",
            "Костяной лучник": "Bone Archer", "Забытый Король": "The Forgotten King", "Гигантский паук": "Giant Spider",
            "Ядовитый прыгун": "Venomous Leaper", "Пламенный дух": "Flame Spirit", "Сердце горна": "Forge Heart",
            "Кузнец-изгнанник": "Exiled Smith", "Лесной браконьер": "Forest Poacher"}
sub("part_structures3", 'def txt(t_, color): return {"text": t_, "color": color, "italic": False}',
    'def txt(t_, color): return {"translate": NAMED_KEY[t_], "fallback": t_, "color": color, "italic": False}')

# ---------------------------------------------------------------- Great Forest: one coherent family of giant oaks
sub("part_features3", r'put\(f"\{CF\}/trees_great_forest\.json".*?"minecraft:mega_spruce_checked"\)\)',
    'put(f"{CF}/trees_great_forest.json", selector([(f"{NS}:great_oak_checked", 0.55), (f"{NS}:elder_dark_oak_checked", 0.3)], '
    '"minecraft:fancy_oak_checked"))', regex=True)
sub("part_features3", '"distribution": [{"data": 7, "weight": 8}, {"data": 10, "weight": 2}]',
    '"distribution": [{"data": 8, "weight": 7}, {"data": 11, "weight": 3}]')
sub("part_features3", 'put(f"{PF}/great_forest_canopy_oaks.json", tree_placed("minecraft:fancy_oak", 2, "oak_sapling"))',
    'put(f"{PF}/great_forest_canopy_oaks.json", tree_placed("minecraft:dark_oak", 2, "dark_oak_sapling"))')
sub("part_biomes3", '"forest_fireflies", "forest_huge_mushrooms"])}', '"forest_fireflies"])}')
# giant trees: same species, varied size, denser grid
sub("part_structures3", r'for i, \(H, r0, log, lv\) in enumerate\(\[.*?\]\):',
    'for i, (H, r0, log, lv) in enumerate([(46, 2.6, "oak_log", ("oak_leaves", "oak_leaves", "jungle_leaves")),\n'
    '                                       (56, 3.1, "oak_log", ("oak_leaves", "oak_leaves", "jungle_leaves")),\n'
    '                                       (40, 2.3, "oak_log", ("oak_leaves", "jungle_leaves")),\n'
    '                                       (50, 2.8, "oak_log", ("oak_leaves", "oak_leaves", "jungle_leaves"))]):', regex=True)
sub("part_structures3", '[f"great_tree/tree_{i}" for i in range(3)], "minecraft:empty", [B["forest"]], "surface_structures", "none", -6, 4, 1,',
    '[f"great_tree/tree_{i}" for i in range(4)], "minecraft:empty", [B["forest"]], "surface_structures", "none", -6, 3, 1,')
# ---------------------------------------------------------------- Glowing Marsh: fewer giant mushrooms
sub("part_features3", 'placed(f"{NS}:giant_glow_mushroom", RARITY(2)', 'placed(f"{NS}:giant_glow_mushroom", RARITY(7)')
sub("part_features3", 'placed(f"{NS}:glow_mushroom", COUNT(2)', 'placed(f"{NS}:glow_mushroom", RARITY(3)')

# ---------------------------------------------------------------- Beastfolk village: ground huts + villagers
sub("part_structures3", 'sh.finalize()\nput(f"data/{NS}/structure/forest_shrine/great_tree_village.nbt"', '''
def add_entity(t, x, y, z, eid, **extra):
    if not hasattr(t, "entities"): t.entities = []
    nbt = {"id": eid, "PersistenceRequired": T(TAG_BYTE, 1)}
    nbt.update(extra)
    t.entities.append({"pos": L(TAG_DOUBLE, [x + 0.5, float(y), z + 0.5]), "blockPos": L(TAG_INT, [x, y, z]), "nbt": nbt})


for (hx, hz, door) in ((cx + 14, cz + 11, "west"), (cx - 19, cz + 9, "east"), (cx - 3, cz - 21, "south"), (cx + 13, cz - 17, "west")):
    for x in range(hx - 1, hx + 6):
        for z in range(hz - 1, hz + 6):
            for y in range(G - 3, G): sh.safe(x, y, z, st("dirt"))
            sh.safe(x, G, z, st("spruce_planks") if hx <= x <= hx + 4 and hz <= z <= hz + 4 else st("coarse_dirt"))
            for y in range(G + 1, G + 8): sh.safe(x, y, z, AIR)
    hut(sh, hx, G, hz, door, rng)
    ddx, ddz = DIRV[door]
    add_entity(sh, hx + 2 + ddx * 3, G + 1, hz + 2 + ddz * 3, f"{NS}:beastfolk")
    sh.safe(hx + 2 + ddx * 4, G + 1, hz + 2 + ddz * 4 + 1, st("campfire", facing="north", lit="true", signal_fire="false", waterlogged="false"))
for (x, z, eid) in ((cx + 3, cz + 4, "beastfolk"), (cx - 4, cz + 3, "beastfolk"), (cx + 4, cz - 4, "beastfolk"),
                    (cx + 3, cz + 10, "beastfolk_warrior"), (cx - 3, cz - 10, "beastfolk_warrior"), (cx - 4, cz - 4, "beastfolk_warrior")):
    add_entity(sh, x, P + 1, z, f"{NS}:{eid}")
add_entity(sh, cx + 9, G + 1, cz + 2, f"{NS}:beastfolk_warrior")
add_entity(sh, cx - 9, G + 1, cz - 3, f"{NS}:beastfolk_warrior")
sh.finalize()
put(f"data/{NS}/structure/forest_shrine/great_tree_village.nbt"''')
# goblins raid the village instead of skeleton poachers (beastfolk warriors fight them)
sub("part_structures3", 'spawner_cfg("forest_hunters", [mob("skeleton", "Лесной браконьер", "#6fbf3a", 24, equipment=eq_hunter)], 6, 2)',
    'spawner_cfg("forest_hunters", [{"data": {"entity": {"id": f"{NS}:forest_goblin"}}, "weight": 1}], 8, 3)')

# ---------------------------------------------------------------- boss arenas (inserted before the structure writer)
ARENA = r'''
# ================================================================ BOSS ARENAS
BOSS_OF = {"crystal": "amethyst_colossus", "forest": "elder_treant", "volcano": "magma_tyrant", "frost": "yeti_king",
           "oasis": "scorpion_queen", "marsh": "bog_mother", "crimson": "pumpkin_king", "jade": "jade_ronin"}
Y = lambda n: st(n, axis="y")
ARENA_STYLE = {
    "crystal": dict(floor=[st("calcite"), st("polished_diorite"), st("smooth_quartz")], accent=st("amethyst_block"),
                    pillar=st("tuff_bricks"), cap=st("chiseled_tuff_bricks"), wall="tuff_brick_wall",
                    deco=[st("amethyst_cluster", facing="up", waterlogged="false"), st("large_amethyst_bud", facing="up", waterlogged="false")],
                    light=st("end_rod", facing="up")),
    "forest": dict(floor=[st("mossy_stone_bricks"), st("stone_bricks"), st("moss_block")], accent=st("moss_block"),
                   pillar=Y("oak_log"), cap=st("mossy_cobblestone"), wall="mossy_stone_brick_wall",
                   deco=[st("moss_carpet"), st("oak_leaves", distance="1", persistent="true", waterlogged="false")], light=lantern(False)),
    "volcano": dict(floor=[st("polished_blackstone_bricks"), st("blackstone"), Y("basalt")], accent=st("crying_obsidian"),
                    pillar=Y("polished_basalt"), cap=st("gilded_blackstone"), wall="polished_blackstone_brick_wall",
                    deco=[st("magma_block")], light=lantern(False, True)),
    "frost": dict(floor=[st("snow_block"), st("polished_andesite"), st("stone_bricks")], accent=st("blue_ice"),
                  pillar=st("packed_ice"), cap=st("blue_ice"), wall="stone_brick_wall",
                  deco=[st("snow", layers="2")], light=lantern(False)),
    "oasis": dict(floor=[st("smooth_sandstone"), st("cut_sandstone"), st("sandstone")], accent=st("chiseled_sandstone"),
                  pillar=st("cut_sandstone"), cap=st("chiseled_sandstone"), wall="sandstone_wall",
                  deco=[st("decorated_pot", facing="north", cracked="false", waterlogged="false")], light=lantern(False)),
    "marsh": dict(floor=[st("mud_bricks"), st("packed_mud"), st("mossy_cobblestone")], accent=st("moss_block"),
                  pillar=Y("mangrove_log"), cap=st("mud_bricks"), wall="mud_brick_wall",
                  deco=[st("moss_carpet")], light=Y("ochre_froglight")),
    "crimson": dict(floor=[st("spruce_planks"), st("dark_oak_planks"), st("coarse_dirt")], accent=st("red_terracotta"),
                    pillar=Y("dark_oak_log"), cap=st("jack_o_lantern", facing="south"), wall="cobblestone_wall",
                    deco=[st("pumpkin"), st("carved_pumpkin", facing="south")], light=st("jack_o_lantern", facing="north")),
    "jade": dict(floor=[st("polished_andesite"), st("stone_bricks"), st("bamboo_mosaic")], accent=st("waxed_oxidized_cut_copper"),
                 pillar=st("waxed_oxidized_copper"), cap=st("prismarine_bricks"), wall="stone_brick_wall",
                 deco=[st("lantern", hanging="false", waterlogged="false")], light=lantern(False)),
}
R_A = 13; W_A = 2 * R_A + 5; C_A = W_A // 2; F_A = 3
for bi, (biome, boss) in enumerate(BOSS_OF.items()):
    S_ = ARENA_STYLE[biome]; rng_a = random.Random(4242 + bi)
    a = Tpl(W_A, F_A + 15, W_A)
    for x in range(W_A):
        for z in range(W_A):
            d = math.hypot(x - C_A, z - C_A)
            if d > R_A + 0.5: continue
            for y in range(F_A): a.set(x, y, z, S_["floor"][1])
            if d < 2.5 or 6.5 < d < 7.5: f = S_["accent"]
            elif int(d) % 4 == 0: f = S_["floor"][1]
            else: f = S_["floor"][0] if rng_a.random() < 0.8 else S_["floor"][2]
            a.set(x, F_A, z, f)
            for y in range(F_A + 1, F_A + 15): a.set(x, y, z, AIR)
            if d > R_A - 0.6 and not (z > C_A and abs(x - C_A) <= 2):          # ruined ring wall, entrance to the south
                h = rng_a.choice((0, 1, 1, 2, 2, 3))
                for y in range(F_A + 1, F_A + 1 + h): a.set(x, y, z, S_["pillar"] if h == 3 and y == F_A + 1 else wallb(S_["wall"]))
    for k in range(8):                                                       # broken pillars
        ang = math.radians(k * 45 + 22.5)
        px, pz = C_A + int(round((R_A - 2.5) * math.cos(ang))), C_A + int(round((R_A - 2.5) * math.sin(ang)))
        h = rng_a.randint(4, 10)
        for y in range(F_A + 1, F_A + 1 + h): a.set(px, y, pz, S_["pillar"])
        a.set(px, F_A + 1 + h, pz, S_["cap"])
        if h >= 7: a.set(px, F_A + 2 + h, pz, S_["deco"][rng_a.randrange(len(S_["deco"]))])
        else:
            a.set(px + (1 if px < C_A else -1), F_A + 1, pz, S_["pillar"])     # fallen chunk
            a.set(px, F_A + 2 + h, pz, S_["deco"][0])
        a.set(px + (1 if px < C_A else -1), F_A + 3, pz, lantern(False)) if False else None
    for k in range(6):                                                       # light posts
        ang = math.radians(k * 60)
        lx, lz = C_A + int(round(9 * math.cos(ang))), C_A + int(round(9 * math.sin(ang)))
        a.set(lx, F_A + 1, lz, wallb(S_["wall"])); a.set(lx, F_A + 2, lz, S_["light"])
    a.set(C_A, F_A + 1, C_A, *trial_spawner(f"boss_{boss}"))
    a.set(C_A, F_A + 1, C_A - R_A + 3, *vault("south", f"{NS}:vault/boss_{biome}"))
    a.set(C_A - 2, F_A + 1, C_A - R_A + 3, *chest("south", f"{NS}:chests/boss_arena"))
    a.set(C_A + 2, F_A + 1, C_A - R_A + 3, *barrel(f"{NS}:chests/boss_arena"))
    a.finalize()
    put(f"data/{NS}/structure/boss_arena/{biome}.nbt", a.to_nbt())
    STRUCT[f"boss_arena_{biome}"] = ([f"boss_arena/{biome}"], f"{NS}:arena_decay", [B[biome]], "surface_structures", "beard_thin",
                                     -F_A, 14, 5, 91000417 + bi * 7919)
'''
sub("part_structures3", "# ================================================================ PROCESSORS, POOLS, STRUCTURES, SETS",
    ARENA + "\n# ================================================================ PROCESSORS, POOLS, STRUCTURES, SETS")
sub("part_structures3", 'put(f"data/{NS}/worldgen/processor_list/forge_decay.json"',
    'put(f"data/{NS}/worldgen/processor_list/arena_decay.json", {"processors": [{"processor_type": "minecraft:rule", "rules": [\n'
    '    rule("stone_bricks", 0.2, st("cracked_stone_bricks")), rule("mossy_stone_bricks", 0.1, st("cobblestone")),\n'
    '    rule("polished_blackstone_bricks", 0.2, st("cracked_polished_blackstone_bricks")), rule("tuff_bricks", 0.1, st("tuff")),\n'
    '    rule("mud_bricks", 0.15, st("packed_mud")), rule("sandstone", 0.2, st("sand")), rule("spruce_planks", 0.1, st("coarse_dirt"))]}]})\n'
    'put(f"data/{NS}/worldgen/processor_list/forge_decay.json"')

PRE = """
SIGN_KEY = {ru: "sign.overworld_reborn.l%d" % i for i, ru in enumerate(SIGN_EN)}
NAMED_KEY = {ru: "entity.overworld_reborn.named.%d" % i for i, ru in enumerate(NAMED_EN)}
"""
code = src["part_head"] + PRE
for p in PARTS[1:]:
    code += "\n" + src[p]
G = {"__name__": "worldgen", "SIGN_EN": SIGN_EN, "NAMED_EN": NAMED_EN}
exec(compile(code, "worldgen_parts", "exec"), G)
FILES, put, NS, B, vload = G["FILES"], G["put"], G["NS"], G["B"], G["vload"]
for i, (ru, en) in enumerate(SIGN_EN.items()):
    EXTRA_LANG[f"sign.overworld_reborn.l{i}"] = (ru, en)
for i, (ru, en) in enumerate(NAMED_EN.items()):
    EXTRA_LANG[f"entity.overworld_reborn.named.{i}"] = (ru, en)
for biome in G["BOSS_OF"]:
    ru = {"crystal": "Арена Колосса", "forest": "Роща Древнего Энта", "volcano": "Трон Тирана", "frost": "Ледяной трон",
          "oasis": "Гнездо Королевы", "marsh": "Логово Матери", "crimson": "Тыквенный двор", "jade": "Додзё Ронина"}[biome]
    en = {"crystal": "Colossus Arena", "forest": "Elder Treant Grove", "volcano": "Tyrant's Throne", "frost": "Frozen Throne",
          "oasis": "Queen's Nest", "marsh": "Mother's Lair", "crimson": "Pumpkin Court", "jade": "Ronin Dojo"}[biome]
    EXTRA_LANG[f"structure.overworld_reborn.boss_arena_{biome}"] = (ru, en)

# ================================================================ NO LAKE FEATURES (crash with C2ME/VMP: lakes read biomes outside the gen region)
LAKES = {f"{NS}:{k}" for k in ("crystal_pool", "volcanic_lava_lake", "oasis_ponds", "marsh_pools", "cave_pools")}
def wdisk(name, targets, r):
    put(f"data/{NS}/worldgen/configured_feature/{name}.json", {"type": "minecraft:disk", "config": {
        "half_height": 1, "radius": {"type": "minecraft:uniform", "min_inclusive": r[0], "max_inclusive": r[1]},
        "state_provider": {"fallback": {"type": "minecraft:simple_state_provider", "state": {"Name": "minecraft:water", "Properties": {"level": "0"}}}, "rules": []},
        "target": {"type": "minecraft:matching_blocks", "blocks": targets}}})
    put(f"data/{NS}/worldgen/placed_feature/{name}.json", {"feature": f"{NS}:{name}", "placement": [
        {"type": "minecraft:rarity_filter", "chance": 2}, {"type": "minecraft:in_square"},
        {"type": "minecraft:heightmap", "heightmap": "WORLD_SURFACE_WG"}, {"type": "minecraft:random_offset", "xz_spread": 0, "y_spread": -1},
        {"type": "minecraft:biome"}]})
wdisk("oasis_water", ["minecraft:sand", "minecraft:grass_block", "minecraft:coarse_dirt"], (2, 4))
wdisk("marsh_water", ["minecraft:mud", "minecraft:grass_block", "minecraft:dirt"], (2, 5))
for path_, obj in list(FILES.items()):
    if "/worldgen/biome/" in path_ and isinstance(obj, dict) and "features" in obj:
        obj["features"] = [[f for f in step if f not in LAKES] for step in obj["features"]]
FILES[f"data/{NS}/worldgen/biome/desert_oasis.json"]["features"][1].append(f"{NS}:oasis_water")
FILES[f"data/{NS}/worldgen/biome/glowing_marsh.json"]["features"][1].append(f"{NS}:marsh_water")
for k in ("crystal_pool", "volcanic_lava_lake", "oasis_pond", "marsh_pool", "cave_pool"):
    FILES.pop(f"data/{NS}/worldgen/configured_feature/{k}.json", None)
for k in LAKES:
    FILES.pop(f"data/{NS}/worldgen/placed_feature/{k.split(':')[1]}.json", None)

# ================================================================ MOD MOB SPAWNS
M = lambda eid, w, a, b: {"type": f"{NS}:{eid}", "weight": w, "minCount": a, "maxCount": b}
CUSTOM_SPAWNS = {
    "crystal": {"monster": [M("crystal_crawler", 70, 1, 3)]},
    "forest": {"monster": [M("forest_goblin", 90, 2, 4)], "creature": [M("beastfolk", 3, 1, 2), M("beastfolk_warrior", 2, 1, 2)]},
    "volcano": {"monster": [M("magma_salamander", 80, 1, 3)]},
    "frost": {"monster": [M("snow_troll", 30, 1, 1)]},
    "oasis": {"monster": [M("desert_scorpion", 80, 1, 3)]},
    "marsh": {"monster": [M("bog_lurker", 70, 1, 2)]},
    "crimson": {"monster": [M("scarecrow", 60, 1, 2)]},
    "jade": {"monster": [M("jade_mantis", 60, 1, 2)]},
}
WILD = {"crystal": "crystal_beetle", "forest": "forest_deer", "volcano": "ash_boar", "frost": "snow_hare",
        "oasis": "sand_fennec", "marsh": "bog_capybara", "jade": "jade_red_panda", "crimson": "forest_deer"}
for key, eid in WILD.items():
    CUSTOM_SPAWNS[key].setdefault("creature", []).append(M(eid, 12, 2, 4))
for key, cats in CUSTOM_SPAWNS.items():
    b = FILES[f"data/{NS}/worldgen/biome/{B[key].split(':')[1]}.json"]
    for cat, lst in cats.items():
        b["spawners"][cat] = b["spawners"].get(cat, []) + lst
VANILLA_SPAWNS = {"desert": [M("desert_scorpion", 25, 1, 2)], "badlands": [M("desert_scorpion", 25, 1, 2)],
                  "dark_forest": [M("forest_goblin", 30, 2, 3)], "old_growth_birch_forest": [M("forest_goblin", 15, 1, 3)],
                  "snowy_plains": [M("snow_troll", 6, 1, 1)], "snowy_slopes": [M("snow_troll", 8, 1, 1)],
                  "swamp": [M("bog_lurker", 25, 1, 2)], "mangrove_swamp": [M("bog_lurker", 25, 1, 2)],
                  "meadow": [M("crystal_crawler", 10, 1, 2)], "dripstone_caves": [M("crystal_crawler", 20, 1, 2)]}
VANILLA_WILD = {"snowy_plains": "snow_hare", "snowy_taiga": "snow_hare", "grove": "snow_hare", "desert": "sand_fennec",
                "swamp": "bog_capybara", "mangrove_swamp": "bog_capybara", "forest": "forest_deer", "birch_forest": "forest_deer",
                "taiga": "forest_deer", "old_growth_spruce_taiga": "forest_deer", "bamboo_jungle": "jade_red_panda", "savanna": "sand_fennec"}
for name, eid in VANILLA_WILD.items():
    path = f"data/minecraft/worldgen/biome/{name}.json"
    b = FILES.get(path) or vload(f"worldgen/biome/{name}.json")
    b["spawners"]["creature"] = b["spawners"].get("creature", []) + [M(eid, 6, 2, 3)]
    put(path, b)
for name, lst in VANILLA_SPAWNS.items():
    path = f"data/minecraft/worldgen/biome/{name}.json"
    b = FILES.get(path) or vload(f"worldgen/biome/{name}.json")
    b["spawners"]["monster"] = b["spawners"].get("monster", []) + lst
    put(path, b)

# ================================================================ LIVELIER BIOMES (modern ground cover, own ids -> no order cycles)
DECO_ORDER = []
def deco(name, feature, count=None, rarity=None, hm="MOTION_BLOCKING_NO_LEAVES"):
    first = {"type": "minecraft:rarity_filter", "chance": rarity} if rarity else {"type": "minecraft:count", "count": count}
    put(f"data/{NS}/worldgen/placed_feature/{name}.json", {"feature": feature, "placement": [
        first, {"type": "minecraft:in_square"}, {"type": "minecraft:heightmap", "heightmap": hm}, {"type": "minecraft:biome"}]})
    DECO_ORDER.append(f"{NS}:{name}")
deco("deco_fallen_oak", "minecraft:fallen_oak_tree", rarity=5, hm="WORLD_SURFACE_WG")
deco("deco_leaf_litter", "minecraft:patch_leaf_litter", count=3)
deco("deco_bush", "minecraft:patch_bush", count=2)
deco("deco_wildflowers", "minecraft:wildflowers_meadow", count=2)
deco("deco_berry_bush", "minecraft:patch_berry_bush", rarity=4)
deco("deco_dry_grass", "minecraft:patch_dry_grass", count=3)
deco("deco_firefly_bush", "minecraft:patch_firefly_bush", count=3)
BIOME_DECO = {"forest": ["deco_fallen_oak", "deco_leaf_litter", "deco_bush", "deco_wildflowers", "deco_berry_bush", "deco_firefly_bush"],
              "marsh": ["deco_bush", "deco_firefly_bush"], "crimson": ["deco_fallen_oak", "deco_leaf_litter", "deco_bush"],
              "jade": ["deco_bush", "deco_wildflowers"], "oasis": ["deco_bush", "deco_dry_grass"], "volcano": ["deco_dry_grass"],
              "frost": [], "crystal": []}
for key, names in BIOME_DECO.items():
    b = FILES[f"data/{NS}/worldgen/biome/{B[key].split(':')[1]}.json"]
    want = {f"{NS}:{n}" for n in names}
    b["features"][9] += [d for d in DECO_ORDER if d in want]

# ================================================================ BIGGER, PRETTIER VANILLA TREES
VCF = "/home/claude/vanilla/data/data/minecraft/worldgen/configured_feature"
n_trees = 0
for fn in sorted(os.listdir(VCF)):
    d = json.load(open(os.path.join(VCF, fn)))
    if d.get("type") != "minecraft:tree": continue
    cfg = d["config"]; tp = cfg["trunk_placer"]; fp = cfg["foliage_placer"]; t = tp["type"]; name = fn[:-5]
    if t == "minecraft:straight_trunk_placer" and name.startswith("oak"):
        tp.update(base_height=6, height_rand_a=3); fp.update(radius=3, height=4) if fp["type"] == "minecraft:blob_foliage_placer" else None
    elif t == "minecraft:straight_trunk_placer" and name.startswith("birch"):
        tp.update(base_height=7, height_rand_a=3); fp.update(radius=3, height=4) if fp["type"] == "minecraft:blob_foliage_placer" else None
    elif t == "minecraft:straight_trunk_placer" and name.startswith(("super_birch", "birch_tall")):
        tp.update(base_height=9, height_rand_a=4, height_rand_b=4)
    elif t == "minecraft:straight_trunk_placer" and name.startswith(("spruce", "pine")):
        tp["base_height"] = tp["base_height"] + 4; tp["height_rand_a"] = tp["height_rand_a"] + 2
        if isinstance(fp.get("radius"), dict): fp["radius"]["max_inclusive"] = fp["radius"].get("max_inclusive", 3) + 1
    elif t == "minecraft:fancy_trunk_placer":
        tp.update(base_height=9, height_rand_a=4); fp.update(radius=3, height=5)
    elif t in ("minecraft:dark_oak_trunk_placer", "minecraft:forking_trunk_placer", "minecraft:cherry_trunk_placer", "minecraft:mega_jungle_trunk_placer", "minecraft:giant_trunk_placer"):
        tp["base_height"] = min(tp["base_height"] + 3, 32)
    else:
        continue
    put(f"data/minecraft/worldgen/configured_feature/{fn}", d); n_trees += 1
print("vanilla trees enlarged:", n_trees)

# ================================================================ LOOT
def it(name, weight=1, *fns):
    e = {"type": "minecraft:item", "name": name if ":" in name else "minecraft:" + name, "weight": weight}
    if fns: e["functions"] = list(fns)
    return e


def cnt(a, b): return {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": a, "max": b}}
def looting(a=0, b=1): return {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting", "count": {"type": "minecraft:uniform", "min": a, "max": b}}
def chance(c, per=0.02): return {"condition": "minecraft:random_chance_with_enchanted_bonus", "enchantment": "minecraft:looting",
                                 "unenchanted_chance": c, "enchanted_chance": {"type": "minecraft:linear", "base": c + per, "per_level_above_first": per}}
PLAYER = {"condition": "minecraft:killed_by_player"}
ENCH = {"function": "minecraft:enchant_with_levels", "levels": {"type": "minecraft:uniform", "min": 12, "max": 28}, "options": "#minecraft:on_random_loot"}
GEAR = ("sword", "axe", "pickaxe", "hoe", "bow", "armor", "relic_sword")
BY_ID = {i["id"]: i for i in ITEMS}


def mod_item(iid, weight=1):
    return it(f"{NS}:{iid}", weight, ENCH) if BY_ID[iid]["kind"] in GEAR else it(f"{NS}:{iid}", weight)


SETS = {}
for i in ITEMS:
    SETS.setdefault(i.get("set", "material"), []).append(i["id"])
for s in ("observatory", "crypt", "forge", "shrine"):
    put(f"data/{NS}/loot_table/legendary/{s}.json", {"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": [mod_item(i) for i in SETS[s]]}]})
put(f"data/{NS}/loot_table/legendary/showcase.json", {"type": "minecraft:chest", "pools": [
    {"rolls": 1, "entries": [it(f"{NS}:{i['id']}")]} for i in ITEMS if i["kind"] != "material"][:27]})

POTIONS = {"stargazer": ("Эликсир Звездочёта", "Stargazer's Elixir"), "mourner": ("Слёзы Плакальщицы", "Mourner's Tears"),
           "shadow": ("Настой Тени", "Shadow Brew"), "fireblood": ("Огненная кровь", "Fireblood"), "hunter": ("Отвар Охотника", "Hunter's Draught")}
for k, (ru, en) in POTIONS.items():
    EXTRA_LANG[f"potion.overworld_reborn.{k}"] = (ru, en)


def potion(key, color, effects, weight=8):
    return it("potion", weight, {"function": "minecraft:set_components", "components": {
        "minecraft:potion_contents": {"custom_color": color, "custom_effects": [{"id": "minecraft:" + e, "amplifier": a, "duration": d} for e, a, d in effects]},
        "minecraft:custom_name": {"translate": f"potion.overworld_reborn.{key}", "color": "aqua", "italic": False}, "minecraft:rarity": "uncommon"}})


BOOK = lambda wt: it("book", wt, {"function": "minecraft:enchant_randomly", "options": "#minecraft:on_random_loot"})
LEG = lambda k, wt=1: {"type": "minecraft:loot_table", "value": f"{NS}:legendary/{k}", "weight": wt}
R = lambda a, b: {"type": "minecraft:uniform", "min": a, "max": b}


def chest_table(key, common, rare, leg, ch):
    put(f"data/{NS}/loot_table/chests/{key}.json", {"type": "minecraft:chest", "random_sequence": f"{NS}:chests/{key}", "pools": [
        {"rolls": R(4, 7), "entries": common}, {"rolls": R(1, 2), "entries": rare},
        {"rolls": 1, "conditions": [{"condition": "minecraft:random_chance", "chance": ch}], "entries": [LEG(leg)]}]})


def vault_table(key, entries):
    put(f"data/{NS}/loot_table/vault/{key}.json", {"type": "minecraft:chest", "pools": [
        {"rolls": 1, "entries": entries},
        {"rolls": R(1, 2), "entries": [it("diamond", 3, cnt(1, 2)), it("emerald", 4, cnt(2, 5)), BOOK(3),
                                         it("golden_apple", 2), it("experience_bottle", 4, cnt(3, 6))]}]})


chest_table("abandoned_observatory",
    [it("paper", 15, cnt(2, 6)), it("book", 10, cnt(1, 3)), it("glow_ink_sac", 8, cnt(1, 3)), it("amethyst_shard", 12, cnt(2, 6)),
     it("spyglass", 4), it("compass", 6), it("clock", 5), it("map", 6), it("experience_bottle", 8, cnt(2, 5)),
     it("gold_ingot", 8, cnt(1, 3)), it("iron_ingot", 10, cnt(2, 5)), it("firework_rocket", 5, cnt(2, 5)), it(f"{NS}:crystal_shard", 6, cnt(1, 3))],
    [BOOK(20), it("diamond", 8, cnt(1, 2)), it("eye_armor_trim_smithing_template", 2), it("wayfinder_armor_trim_smithing_template", 4),
     potion("stargazer", 7368959, [("night_vision", 0, 6000), ("slow_falling", 0, 1800)])], "observatory", 0.12)
chest_table("forgotten_crypt",
    [it("bone", 20, cnt(2, 8)), it("rotten_flesh", 15, cnt(2, 6)), it("gold_ingot", 12, cnt(1, 4)), it("gold_nugget", 10, cnt(4, 12)),
     it("iron_ingot", 10, cnt(2, 5)), it("emerald", 8, cnt(1, 3)), it("soul_torch", 5, cnt(2, 6)), it("name_tag", 4),
     it("golden_apple", 3), it("experience_bottle", 6, cnt(2, 5))],
    [BOOK(15), it("diamond", 8, cnt(1, 3)), it("ward_armor_trim_smithing_template", 3), it("vex_armor_trim_smithing_template", 3),
     it("silence_armor_trim_smithing_template", 1), it("netherite_upgrade_smithing_template", 2), it("totem_of_undying", 1),
     potion("mourner", 9055202, [("regeneration", 0, 600), ("resistance", 0, 1200)]),
     potion("shadow", 3355443, [("invisibility", 0, 2400), ("night_vision", 0, 2400)], 6)], "crypt", 0.10)
chest_table("flame_forge",
    [it("iron_ingot", 15, cnt(3, 8)), it("gold_ingot", 10, cnt(2, 6)), it("coal", 15, cnt(4, 12)), it("magma_cream", 8, cnt(1, 4)),
     it("blaze_powder", 6, cnt(1, 3)), it("obsidian", 6, cnt(2, 5)), it("lava_bucket", 3), it("fire_charge", 6, cnt(2, 5)),
     it("netherite_scrap", 1), it(f"{NS}:salamander_scale", 6, cnt(1, 3))],
    [BOOK(12), it("diamond", 8, cnt(1, 3)), it("snout_armor_trim_smithing_template", 3), it("rib_armor_trim_smithing_template", 3),
     it("netherite_upgrade_smithing_template", 2), it("ancient_debris", 2),
     potion("fireblood", 16737843, [("fire_resistance", 0, 6000), ("strength", 0, 1200)])], "forge", 0.12)
chest_table("forest_shrine",
    [it("apple", 15, cnt(2, 6)), it("sweet_berries", 12, cnt(3, 8)), it("arrow", 12, cnt(6, 16)), it("leather", 10, cnt(2, 6)),
     it("bone", 8, cnt(2, 6)), it("oak_sapling", 6, cnt(1, 3)), it("honey_bottle", 6, cnt(1, 2)), it("lead", 4),
     it("iron_ingot", 8, cnt(1, 4)), it(f"{NS}:goblin_ear", 6, cnt(1, 4))],
    [BOOK(15), it("diamond", 6, cnt(1, 2)), it("wild_armor_trim_smithing_template", 4), it("bolt_armor_trim_smithing_template", 2),
     it("emerald", 8, cnt(2, 6)), it(f"{NS}:wolf_fang_charm", 3),
     potion("hunter", 5635925, [("speed", 0, 2400), ("jump_boost", 0, 2400), ("night_vision", 0, 2400)])], "shrine", 0.12)
vault_table("observatory", [LEG("observatory", 3), it("diamond", 2, cnt(2, 3))])
vault_table("crypt", [LEG("crypt", 3), it("enchanted_golden_apple", 1), it("netherite_upgrade_smithing_template", 1)])
vault_table("flame_forge", [LEG("forge", 3), it("netherite_scrap", 2, cnt(1, 2))])
vault_table("forest_shrine", [LEG("shrine", 3), it("totem_of_undying", 1)])

# boss arenas: spawner reward (key), vault (boss relic/weapon), arena chest
put(f"data/{NS}/loot_table/spawners/boss_reward.json", {"type": "minecraft:chest", "pools": [
    {"rolls": 1, "entries": [it("trial_key")]}, {"rolls": 1, "entries": [it("experience_bottle", 1, cnt(4, 8))]}]})
chest_table("boss_arena",
    [it("iron_ingot", 12, cnt(2, 6)), it("gold_ingot", 10, cnt(2, 5)), it("emerald", 8, cnt(2, 5)), it("arrow", 8, cnt(8, 16)),
     it("experience_bottle", 8, cnt(2, 5)), it("golden_carrot", 8, cnt(2, 5)), it("ender_pearl", 4, cnt(1, 2))]
    + [it(f"{NS}:{m}", 3, cnt(1, 3)) for m in SETS["material"]],
    [BOOK(15), it("diamond", 10, cnt(1, 3)), it("golden_apple", 6), it("totem_of_undying", 1), it("netherite_scrap", 2)], "showcase", 0.0)
BOSSES = [e for e in ENTITIES if e["cat"] == "boss"]
for e in BOSSES:
    vault_table(f"boss_{e['biome']}", [mod_item(e["relic"], 3), mod_item(e["weapon"], 3), it("enchanted_golden_apple", 1)])
    put(f"data/{NS}/trial_spawner/boss_{e['id']}.json", {
        "spawn_potentials": [{"data": {"entity": {"id": f"{NS}:{e['id']}"}}, "weight": 1}],
        "spawn_range": 4, "total_mobs": 1.0, "simultaneous_mobs": 1.0, "total_mobs_added_per_player": 0.0,
        "simultaneous_mobs_added_per_player": 0.0, "ticks_between_spawn": 20,
        "loot_tables_to_eject": [{"data": f"{NS}:spawners/boss_reward", "weight": 1}]})
    put(f"data/{NS}/loot_table/entities/{e['id']}.json", {"type": "minecraft:entity", "random_sequence": f"{NS}:entities/{e['id']}", "pools": [
        {"rolls": 1, "conditions": [PLAYER, chance(0.35, 0.1)], "entries": [mod_item(e["relic"])]},
        {"rolls": 1, "conditions": [PLAYER, chance(0.25, 0.1)], "entries": [mod_item(e["weapon"])]},
        {"rolls": 1, "entries": [it("diamond", 1, cnt(2, 4), looting(0, 1))]},
        {"rolls": 1, "entries": [it("experience_bottle", 1, cnt(4, 8))]},
        {"rolls": R(2, 3), "entries": [it(f"{NS}:{m}", 1, cnt(1, 3)) for m in SETS["material"]]}]})
# regular mobs and wildlife drop nothing (by request); only bosses have loot

# ================================================================ WRITE
DATA = os.path.join(RES, "data")
if os.path.exists(DATA): shutil.rmtree(DATA)
n = 0
for rel, obj in FILES.items():
    if not rel.startswith("data/"): continue
    if rel.endswith(".mcfunction") or "/function/" in rel or "/tags/function/" in rel: continue
    p = os.path.join(RES, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    if isinstance(obj, bytes): open(p, "wb").write(obj)
    elif isinstance(obj, str): open(p, "w", encoding="utf-8").write(obj)
    else:
        t = json.dumps(obj, ensure_ascii=False, indent=1); json.loads(t); open(p, "w", encoding="utf-8").write(t)
    n += 1
for code_, idx in (("ru_ru", 0), ("en_us", 1)):
    p = f"{RES}/assets/{NS}/lang/{code_}.json"
    d = json.load(open(p, encoding="utf-8"))
    for k, v in EXTRA_LANG.items(): d[k] = v[idx]
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("data files:", n, "structures:", sorted(G["STRUCT"]))
