"""Ports the Overworld Reborn data pack (v3 builder parts) into the mod, with the v4 fixes:
coherent Great Forest, beastfolk village, calmer marsh, mod mobs in biomes, boss arenas, mod-item loot, English names."""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from content import ITEMS, ENTITIES

from paths import RES, BUILDER as BUILD, VANILLA_DATA, TOOLS, need, need_vanilla, clean_generated, apply_overrides

PARTS = ["part_head", "part_biomes3", "part_caves", "part_ores", "part_features3", "part_nbt", "part_sign", "part_structures3"]
need_vanilla()
for _p in PARTS:
    need(f"{BUILD}/{_p}.py", f"data-pack builder part {_p}.py",
         "worldgen.py patches the old v3 data-pack builder, which is not in the repository. "
         "Put part_*.py into tools/builder/ or set OWR_BUILDER to their folder.")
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
            "Кузнец-изгнанник": "Exiled Smith", "Лесной браконьер": "Forest Poacher",
            "Звёздный ползун": "Star Crawler", "Утопленник склепа": "Crypt Drowned", "Хранитель горна": "Forge Keeper",
            "Вождь гоблинов": "Goblin Chieftain", "Саламандра горна": "Forge Salamander", "Гоблин-налётчик": "Goblin Raider"}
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

# ---------------------------------------------------------------- beastfolk village is peaceful now (the sanctum holds the forest vault)
sub("part_structures3", 'sh.set(cx - 8, P + 1, cz + 1, *vault("east", f"{NS}:vault/forest_shrine"))',
    'sh.set(cx - 8, P + 1, cz + 1, *barrel(LOOT_SHRINE))')
sub("part_structures3", 'sh.set(cx, P + 1, cz + 9, *trial_spawner("forest_hunters"))',
    'sh.set(cx, P + 1, cz + 9, st("composter", level="0"))')
sub("part_structures3", 'sh.set(cx, P + 1, cz - 9, *trial_spawner("forest_beasts"))',
    'sh.set(cx, P + 1, cz - 9, st("smoker", facing="north", lit="false"))')

# ---------------------------------------------------------------- dungeons v5: replace the old observatory / crypt / forge builders
sub("part_structures3", r"# -{64} Abandoned Observatory.*?(?=\n# ={64} PROCESSORS)",
    lambda m: "".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), encoding="utf-8").read() + "\n"
                      for f in ("dungeons.py", "tf_features.py")), regex=True)

# ---------------------------------------------------------------- boss arenas (inserted before the structure writer)
ARENA = r'''
# ================================================================ THE COLOSSUS ARENA (single grand amphitheatre)
BOSS_OF = {"crystal": "amethyst_colossus"}
R_A = 18; W_A = 2 * R_A + 9; C_A = W_A // 2; F_A = 4; H_A = F_A + 17
rng_a = random.Random(777)
a = Tpl(W_A, H_A, W_A)
CL = st("amethyst_cluster", facing="up", waterlogged="false")
for x in range(W_A):
    for z in range(W_A):
        d = math.hypot(x - C_A, z - C_A); th = math.atan2(z - C_A, x - C_A)
        if d > R_A + 4.2: continue
        gate = z > C_A and abs(x - C_A) <= 3
        for y in range(F_A): a.set(x, y, z, st("tuff_bricks") if y == F_A - 1 else st("tuff"))
        if d <= R_A + 0.5:
            if d < 2.5: f = st("amethyst_block")
            elif abs(d - 7.5) < 0.6 or abs(d - 13.5) < 0.6: f = st("polished_tuff")
            elif abs(math.sin(4 * th)) < 0.11 and d < R_A - 1: f = st("smooth_quartz")
            else: f = st("calcite") if rng_a.random() < 0.85 else st("polished_diorite")
            a.set(x, F_A, z, f)
            for y in range(F_A + 1, H_A): a.set(x, y, z, AIR)
        elif d <= R_A + 3.2:                       # tiered amphitheatre seats
            tier = int(d - R_A)
            top = F_A + (0 if gate else tier + 1)
            for y in range(F_A, top + 1): a.set(x, y, z, st("tuff_bricks") if y < top else (st("polished_tuff") if tier % 2 else st("calcite")))
            for y in range(top + 1, H_A): a.set(x, y, z, AIR)
        else:                                      # outer crown wall
            if gate:
                a.set(x, F_A, z, st("polished_tuff"))
                for y in range(F_A + 1, H_A): a.set(x, y, z, AIR)
                continue
            for y in range(F_A, F_A + 5): a.set(x, y, z, st("tuff_bricks"))
            a.set(x, F_A + 5, z, wallb("tuff_brick_wall"))
            if int((th + math.pi) * 10) % 9 == 0: a.set(x, F_A + 3, z, st("tinted_glass"))
            for y in range(F_A + 6, H_A): a.set(x, y, z, AIR)
for k in range(8):                                  # giant crystal spires on the seats
    ang = math.radians(k * 45 + 22.5)
    px, pz = C_A + int(round((R_A + 1.6) * math.cos(ang))), C_A + int(round((R_A + 1.6) * math.sin(ang)))
    if pz > C_A and abs(px - C_A) <= 4: continue
    base = F_A + 3
    h = 8 + rng_a.randint(0, 6)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            a.set(px + dx, base, pz + dz, st("chiseled_tuff_bricks"))
    for y in range(base + 1, min(H_A - 1, base + h)):
        a.set(px, y, pz, st("amethyst_block"))
        if y < base + h - 3:
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if rng_a.random() < 0.35: a.set(px + dx, y, pz + dz, st("budding_amethyst") if rng_a.random() < 0.3 else st("amethyst_block"))
    a.set(px, min(H_A - 1, base + h), pz, CL)
    for dx, dz, f in ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")):
        a.set(px + dx, base + h - 2, pz + dz, st("large_amethyst_bud", facing=f, waterlogged="false"))
for k in range(4):                                  # pylon pedestals (phase two crystals rise here)
    ang = math.radians(45 + 90 * k)
    px, pz = C_A + int(round(8 * math.cos(ang))), C_A + int(round(8 * math.sin(ang)))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            a.set(px + dx, F_A, pz + dz, st("polished_tuff"))
    a.set(px, F_A, pz, st("chiseled_tuff_bricks"))
for k in range(8):                                  # light posts
    ang = math.radians(k * 45)
    lx, lz = C_A + int(round(12 * math.cos(ang))), C_A + int(round(12 * math.sin(ang)))
    a.set(lx, F_A + 1, lz, wallb("tuff_brick_wall")); a.set(lx, F_A + 2, lz, wallb("tuff_brick_wall"))
    a.set(lx, F_A + 3, lz, st("end_rod", facing="up"))
gz = C_A + R_A + 3                                  # entrance gate with a crystal arch
for gx in (C_A - 4, C_A + 4):
    for dz in (-1, 0, 1):
        for y in range(F_A + 1, F_A + 10): a.set(gx, y, gz + dz, st("tuff_bricks") if y % 4 else st("chiseled_tuff_bricks"))
for gx in range(C_A - 4, C_A + 5):
    for dz in (-1, 0, 1):
        a.set(gx, F_A + 10, gz + dz, st("polished_tuff"))
    if abs(gx - C_A) <= 3: a.set(gx, F_A + 9, gz, st("amethyst_cluster", facing="down", waterlogged="false"))
a.set(C_A, F_A + 11, gz, st("amethyst_block")); a.set(C_A, F_A + 12, gz, CL)
for dx in (-1, 0, 1):                               # summoning altar: lodestone on a chiseled dais
    for dz in (-1, 0, 1):
        a.set(C_A + dx, F_A, C_A + dz, st("chiseled_tuff_bricks"))
a.set(C_A, F_A + 1, C_A, st("lodestone"))
for dx, dz, f in ((2, 0, "east"), (-2, 0, "west"), (0, 2, "south"), (0, -2, "north")):
    a.set(C_A + dx, F_A + 1, C_A + dz, st("amethyst_cluster", facing="up", waterlogged="false"))
vz = C_A - R_A + 2
a.set(C_A, F_A + 1, vz, *vault("south", f"{NS}:vault/boss_crystal"))
a.set(C_A - 2, F_A + 1, vz, *chest("south", f"{NS}:chests/boss_arena"))
a.set(C_A + 2, F_A + 1, vz, *barrel(f"{NS}:chests/boss_arena"))
a.finalize()
put(f"data/{NS}/structure/boss_arena/crystal.nbt", a.to_nbt())
STRUCT["boss_arena_crystal"] = (["boss_arena/crystal"], "minecraft:empty", [B["crystal"]], "surface_structures", "beard_thin", -F_A, 12, 4, 91000417)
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

for sid in ("abandoned_observatory", "forgotten_crypt", "flame_forge", "root_sanctum"):
    put(f"data/{NS}/tags/worldgen/structure/on_beastfolk_maps/{sid}.json", {"values": [f"{NS}:{sid}"]})
for sid, ru, en in (("abandoned_observatory", "Карта Звёздной обсерватории", "Star Observatory Map"),
                    ("forgotten_crypt", "Карта Забытого некрополя", "Forgotten Necropolis Map"),
                    ("flame_forge", "Карта Пламенной кузни", "Flame Forge Map"), ("root_sanctum", "Карта Святилища корней", "Root Sanctum Map")):
    EXTRA_LANG[f"filled_map.overworld_reborn.{sid}"] = (ru, en)

# ================================================================ dungeon spawners with the mod's own mobs
spawner_cfg, vmob, txt_ = G["spawner_cfg"], G["mob"], G["txt"]


def modmob(eid, name=None, color="#ffffff", health=None, dmg=None, weight=1):
    ent = {"id": f"{NS}:{eid}", "PersistenceRequired": True}
    if name: ent["CustomName"] = txt_(name, color)
    attrs = []
    if health: attrs.append({"id": "minecraft:max_health", "base": float(health)}); ent["Health"] = float(health)
    if dmg: attrs.append({"id": "minecraft:attack_damage", "base": float(dmg)})
    if attrs: ent["attributes"] = attrs
    return {"data": {"entity": ent}, "weight": weight}


spawner_cfg("star_crawlers", [modmob("crystal_crawler", "Звёздный ползун", "#c9a2ff", 30, weight=3),
                              vmob("stray", "Звёздный страж", "#9fd4ff", 26, equipment=f"{NS}:equipment/star_guardian")], 7, 3)
spawner_cfg("crypt_drowned", [vmob("drowned", "Утопленник склепа", "#5fa08a", 28, weight=2), modmob("bog_lurker")], 6, 2)
spawner_cfg("forge_salamanders", [modmob("magma_salamander", "Саламандра горна", "#ff8a3a", 34)], 5, 2)
spawner_cfg("forge_heart", [vmob("blaze", "Хранитель горна", "#ffb347", 60, weight=1),
                            vmob("magma_cube", "Сердце горна", "#ffaa00", None, extra={"Size": 3}, weight=2),
                            modmob("magma_salamander", "Саламандра горна", "#ff8a3a", 34, weight=2)], 8, 3)
spawner_cfg("root_goblins", [modmob("forest_goblin", "Гоблин-налётчик", "#8fbf4a", 26)], 8, 3)
# dungeon guardians: one boss per dungeon, its own spawner (key + loot on death)
for cfg, eid in (("forgotten_king", "forgotten_king"), ("goblin_chief", "goblin_chieftain"), ("forge_heart", "forge_keeper"),
                 ("star_warden", "star_warden")):
    spawner_cfg(cfg, [modmob(eid)], 1, 1, 20, per_player=False)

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

# ---------------------------------------------------------------- Twilight-Forest-like atmosphere: thicker fog, drifting lights, ambient sounds
def atmos(biome, fog_mult, particles, additions=None, mood="minecraft:ambient.cave", fog=None, sky=None):
    attrs = FILES[f"data/{NS}/worldgen/biome/{biome}.json"]["attributes"]
    attrs["minecraft:visual/fog_end_distance"] = {"modifier": "multiply", "argument": fog_mult}
    attrs["minecraft:visual/ambient_particles"] = [{"particle": {"type": f"minecraft:{p_}"}, "probability": pr} for p_, pr in particles]
    if fog: attrs["minecraft:visual/fog_color"] = fog
    if sky: attrs["minecraft:visual/sky_color"] = sky
    if "minecraft:audio/ambient_sounds" not in attrs:
        snd = {"mood": {"block_search_extent": 8, "offset": 2.0, "sound": mood, "tick_delay": 6000}}
        if additions: snd["additions"] = {"sound": additions[0], "tick_chance": additions[1]}
        attrs["minecraft:audio/ambient_sounds"] = snd


atmos("great_forest", 0.42, [("firefly", 0.006), ("spore_blossom_air", 0.005)], ("minecraft:block.firefly_bush.idle", 0.006), fog="#8fa88a")
atmos("glowing_marsh", 0.38, [("firefly", 0.009), ("warped_spore", 0.012), ("spore_blossom_air", 0.003)], ("minecraft:entity.frog.ambient", 0.006), fog="#6f9a86")
atmos("crystal_wastes", 0.6, [("end_rod", 0.0015), ("glow", 0.004), ("white_ash", 0.004)], ("minecraft:block.amethyst_block.chime", 0.012), fog="#b6a2d8")
atmos("frost_fangs", 0.5, [("snowflake", 0.025), ("white_ash", 0.01)], ("minecraft:block.powder_snow.step", 0.004), fog="#d8e4f0")
atmos("crimson_grove", 0.48, [("crimson_spore", 0.012), ("firefly", 0.004)], ("minecraft:block.firefly_bush.idle", 0.004), fog="#b07a6a")
atmos("jade_cliffs", 0.55, [("spore_blossom_air", 0.004), ("firefly", 0.003), ("cherry_leaves", 0.003)], ("minecraft:block.bamboo.step", 0.003), fog="#9cc4ae")
atmos("desert_oasis", 0.7, [("firefly", 0.002)], ("minecraft:block.dry_grass.ambient", 0.006))

# loot for the small wonders
put(f"data/{NS}/loot_table/chests/wonder_small.json", {"type": "minecraft:chest", "pools": [
    {"rolls": {"type": "minecraft:uniform", "min": 3, "max": 6}, "entries": [
        {"type": "minecraft:item", "name": "minecraft:bread", "weight": 10, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 4}}]},
        {"type": "minecraft:item", "name": "minecraft:torch", "weight": 8, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 3, "max": 8}}]},
        {"type": "minecraft:item", "name": "minecraft:emerald", "weight": 6, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 3}}]},
        {"type": "minecraft:item", "name": f"{NS}:crystal_shard", "weight": 6, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 3}}]},
        {"type": "minecraft:item", "name": f"{NS}:glow_cap", "weight": 6, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 3}}]},
        {"type": "minecraft:item", "name": "minecraft:golden_carrot", "weight": 4},
        {"type": "minecraft:item", "name": "minecraft:map", "weight": 3},
        {"type": "minecraft:item", "name": "minecraft:name_tag", "weight": 2},
        {"type": "minecraft:item", "name": "minecraft:golden_apple", "weight": 1},
        {"type": "minecraft:item", "name": "minecraft:book", "weight": 3, "functions": [{"function": "minecraft:enchant_randomly"}]}]}]})
put(f"data/{NS}/loot_table/chests/wonder_crystal.json", {"type": "minecraft:chest", "pools": [
    {"rolls": {"type": "minecraft:uniform", "min": 3, "max": 5}, "entries": [
        {"type": "minecraft:item", "name": f"{NS}:crystal_shard", "weight": 10, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 2, "max": 5}}]},
        {"type": "minecraft:item", "name": "minecraft:amethyst_shard", "weight": 8, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 3, "max": 8}}]},
        {"type": "minecraft:item", "name": "minecraft:diamond", "weight": 2},
        {"type": "minecraft:item", "name": "minecraft:spyglass", "weight": 2},
        {"type": "minecraft:item", "name": "minecraft:experience_bottle", "weight": 4, "functions": [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 3}}]}]}]})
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
def rock(name, block, rarity):
    put(f"data/{NS}/worldgen/configured_feature/{name}.json", {"type": "minecraft:forest_rock", "config": {"state": {"Name": block}}})
    deco(name, f"{NS}:{name}", rarity=rarity, hm="MOTION_BLOCKING")
def scatter(name, state, tries, rarity):
    put(f"data/{NS}/worldgen/configured_feature/{name}.json", {"type": "minecraft:random_patch", "config": {
        "tries": tries, "xz_spread": 6, "y_spread": 2, "feature": {"feature": {"type": "minecraft:simple_block", "config": {
            "to_place": {"type": "minecraft:simple_state_provider", "state": state}}}, "placement": [{"type": "minecraft:block_predicate_filter",
            "predicate": {"type": "minecraft:all_of", "predicates": [{"type": "minecraft:matching_blocks", "blocks": "minecraft:air"},
                                                                     {"type": "minecraft:would_survive", "state": state}]}}]}}})
    deco(name, f"{NS}:{name}", rarity=rarity, hm="MOTION_BLOCKING")
rock("rock_calcite", "minecraft:calcite", 3); rock("rock_amethyst", "minecraft:amethyst_block", 6)
rock("rock_mossy", "minecraft:mossy_cobblestone", 3); rock("rock_blackstone", "minecraft:blackstone", 2)
rock("rock_basalt", "minecraft:smooth_basalt", 4); rock("rock_ice", "minecraft:packed_ice", 3)
rock("rock_sandstone", "minecraft:smooth_sandstone", 3); rock("rock_tuff", "minecraft:tuff", 3)
scatter("patch_amethyst_buds", {"Name": "minecraft:amethyst_cluster", "Properties": {"facing": "up", "waterlogged": "false"}}, 20, 2)
scatter("patch_mushrooms_red", {"Name": "minecraft:red_mushroom"}, 16, 4)
scatter("patch_pumpkins", {"Name": "minecraft:pumpkin"}, 10, 5)
scatter("patch_snow_layers", {"Name": "minecraft:snow", "Properties": {"layers": "2"}}, 30, 1)
scatter("patch_dead_bush", {"Name": "minecraft:dead_bush"}, 12, 2)
# ---- the mod's own blocks in their biomes
import blocks as _blocks
_blocks.data(put, FILES)
GROUND = ["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:stone", "minecraft:calcite", "minecraft:tuff",
          "minecraft:basalt", "minecraft:smooth_basalt", "minecraft:blackstone", "minecraft:moss_block", "minecraft:mud", "minecraft:podzol",
          "minecraft:gravel", "minecraft:andesite", "minecraft:deepslate", "minecraft:magma_block", "minecraft:mycelium", "minecraft:rooted_dirt"]
def gdisk(name, block, r, count):
    put(f"data/{NS}/worldgen/configured_feature/{name}.json", {"type": "minecraft:disk", "config": {
        "half_height": 1, "radius": {"type": "minecraft:uniform", "min_inclusive": r[0], "max_inclusive": r[1]},
        "state_provider": {"fallback": {"type": "minecraft:simple_state_provider", "state": {"Name": block}}, "rules": []},
        "target": {"type": "minecraft:matching_blocks", "blocks": GROUND}}})
    deco(name, f"{NS}:{name}", count=count, hm="WORLD_SURFACE_WG")
gdisk("disk_ash", f"{NS}:ash_block", (2, 4), 3)
gdisk("disk_volcanic_rock", f"{NS}:volcanic_rock", (2, 3), 2)
gdisk("disk_glowing_moss", f"{NS}:glowing_moss", (2, 3), 2)
gdisk("disk_jade_stone", f"{NS}:jade_stone", (2, 4), 2)
rock("rock_volcanic", f"{NS}:volcanic_rock", 3); rock("rock_jade", f"{NS}:jade_stone", 3)
scatter("patch_crystal_sprout", {"Name": f"{NS}:crystal_sprout"}, 24, 1)
scatter("patch_glow_cap", {"Name": f"{NS}:glow_cap"}, 20, 1)
scatter("patch_ember_bloom", {"Name": f"{NS}:ember_bloom"}, 18, 1)
scatter("patch_frost_lily", {"Name": f"{NS}:frost_lily"}, 16, 2)
BIOME_EXTRA = {"crystal": ["rock_calcite", "rock_amethyst", "patch_amethyst_buds", "patch_crystal_sprout"],
               "forest": ["rock_mossy", "patch_mushrooms_red"],
               "volcano": ["rock_blackstone", "rock_basalt", "disk_ash", "disk_volcanic_rock", "rock_volcanic", "patch_ember_bloom"],
               "frost": ["rock_ice", "patch_snow_layers", "patch_frost_lily"],
               "oasis": ["rock_sandstone", "patch_dead_bush"],
               "marsh": ["rock_mossy", "patch_mushrooms_red", "disk_glowing_moss", "patch_glow_cap"],
               "crimson": ["rock_mossy", "patch_pumpkins", "patch_mushrooms_red"],
               "jade": ["rock_tuff", "rock_mossy", "disk_jade_stone", "rock_jade"]}
BIOME_DECO = {"forest": ["deco_fallen_oak", "deco_leaf_litter", "deco_bush", "deco_wildflowers", "deco_berry_bush", "deco_firefly_bush"],
              "marsh": ["deco_bush", "deco_firefly_bush"], "crimson": ["deco_fallen_oak", "deco_leaf_litter", "deco_bush"],
              "jade": ["deco_bush", "deco_wildflowers"], "oasis": ["deco_bush", "deco_dry_grass"], "volcano": ["deco_dry_grass"],
              "frost": [], "crystal": []}
for key, names in BIOME_DECO.items():
    b = FILES[f"data/{NS}/worldgen/biome/{B[key].split(':')[1]}.json"]
    want = {f"{NS}:{n}" for n in names + BIOME_EXTRA.get(key, [])}
    b["features"][9] += [d for d in DECO_ORDER if d in want]

# ================================================================ BIGGER, PRETTIER VANILLA TREES
VCF = os.path.join(VANILLA_DATA, "worldgen", "configured_feature")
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
        {"rolls": 1, "conditions": [{"condition": "minecraft:random_chance", "chance": ch}], "entries": [LEG(leg)]}]
        + ([{"rolls": 1, "conditions": [{"condition": "minecraft:random_chance", "chance": 0.35}], "entries": [it(f"{NS}:{SEAL[key]}")]}]
           if key in SEAL else [])})


SEAL = {"abandoned_observatory": "star_seal", "observatory": "star_seal", "forgotten_crypt": "crypt_seal", "crypt": "crypt_seal",
        "flame_forge": "forge_seal", "forest_shrine": "forest_seal"}


def vault_table(key, entries):
    extra = [{"rolls": 1, "entries": [it(f"{NS}:{SEAL[key]}")]}] if key in SEAL else []
    put(f"data/{NS}/loot_table/vault/{key}.json", {"type": "minecraft:chest", "pools": extra + [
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
     it("iron_ingot", 8, cnt(1, 4)), it(f"{NS}:crystal_shard", 3, cnt(1, 2))],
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
    + [it(f"{NS}:crystal_shard", 6, cnt(2, 4))],
    [BOOK(15), it("diamond", 10, cnt(1, 3)), it("golden_apple", 6), it("totem_of_undying", 1), it("netherite_scrap", 2)], "showcase", 0.0)
BOSSES = [e for e in ENTITIES if e["cat"] == "boss"]
for e in BOSSES:
    vault_table(f"boss_{e['biome']}", [mod_item(e["relic"], 3), mod_item(e["weapon"], 3), it("enchanted_golden_apple", 1)])
    if False: put(f"data/{NS}/trial_spawner/boss_{e['id']}.json", {
        "spawn_potentials": [{"data": {"entity": {"id": f"{NS}:{e['id']}"}}, "weight": 1}],
        "spawn_range": 4, "total_mobs": 1.0, "simultaneous_mobs": 1.0, "total_mobs_added_per_player": 0.0,
        "simultaneous_mobs_added_per_player": 0.0, "ticks_between_spawn": 20,
        "loot_tables_to_eject": [{"data": f"{NS}:spawners/boss_reward", "weight": 1}]})
    put(f"data/{NS}/loot_table/entities/{e['id']}.json", {"type": "minecraft:entity", "random_sequence": f"{NS}:entities/{e['id']}", "pools": [
        {"rolls": 1, "conditions": [PLAYER, chance(0.35, 0.1)], "entries": [mod_item(e["relic"])]},
        {"rolls": 1, "conditions": [PLAYER, chance(0.25, 0.1)], "entries": [mod_item(e["weapon"])]},
        {"rolls": 1, "entries": [it("diamond", 1, cnt(2, 4), looting(0, 1))]},
        {"rolls": 1, "entries": [it("experience_bottle", 1, cnt(4, 8))]},
        {"rolls": 1, "entries": [it("trial_key", 1, cnt(1, 1))]},
        {"rolls": 1, "entries": [it(f"{NS}:crystal_shard", 1, cnt(4, 8))]},
        {"rolls": 1, "entries": [it(f"{NS}:colossus_core", 1, cnt(2, 3))]}]})
for e in [e for e in ENTITIES if e["cat"] == "miniboss"]:
    put(f"data/{NS}/loot_table/entities/{e['id']}.json", {"type": "minecraft:entity", "random_sequence": f"{NS}:entities/{e['id']}", "pools": [
        {"rolls": 1, "entries": [LEG(e["set"])]},
        {"rolls": 1, "conditions": [chance(0.5, 0.1)], "entries": [it(f"{NS}:{e['seal']}")]},
        {"rolls": 1, "entries": [it("diamond", 1, cnt(1, 3), looting(0, 1))]},
        {"rolls": 1, "entries": [it("experience_bottle", 1, cnt(3, 6))]},
        {"rolls": 1, "conditions": [chance(0.3, 0.05)], "entries": [it("golden_apple", 3), it("enchanted_golden_apple", 1)]}]})
# only the crystal crawler drops something useful (crystal shards for crafting); the rest drop nothing
put(f"data/{NS}/loot_table/entities/crystal_crawler.json", {"type": "minecraft:entity", "pools": [
    {"rolls": 1, "conditions": [PLAYER, chance(0.6, 0.1)], "entries": [it(f"{NS}:crystal_shard", 1, cnt(1, 2), looting())]}]})

# ================================================================ RECIPES
def shaped(name, pattern, key, result, count=1):
    put(f"data/{NS}/recipe/{name}.json", {"type": "minecraft:crafting_shaped", "category": "misc", "pattern": pattern,
                                          "key": key, "result": {"id": result, "count": count}})
shaped("resonant_prism", ["1C2", "CAC", "3C4"], {"1": f"{NS}:star_seal", "2": f"{NS}:crypt_seal", "3": f"{NS}:forge_seal",
                                                "4": f"{NS}:forest_seal", "C": f"{NS}:crystal_shard", "A": "minecraft:amethyst_block"},
       f"{NS}:resonant_prism")
for piece, pat in (("helmet", ["SKS", "SHS"]), ("chestplate", ["SKS", "SHS", "SSS"]), ("leggings", ["SKS", "SHS", "S S"]),
                   ("boots", ["SKS", "SHS"])):
    shaped(f"colossus_{piece}", pat, {"S": f"{NS}:crystal_shard", "K": f"{NS}:colossus_core", "H": f"minecraft:diamond_{piece}"},
           f"{NS}:colossus_{piece}")
put(f"data/{NS}/recipe/guide_book.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
    "ingredients": ["minecraft:book", "minecraft:amethyst_shard"],
    "result": {"id": "minecraft:written_book", "count": 1, "components": {"minecraft:written_book_content": {
        "title": "Overworld Reborn", "author": "Overworld Reborn", "generation": 0, "resolved": True,
        "pages": [{"translate": f"guide.overworld_reborn.p{i}"} for i in range(1, 11)]}}}})
shaped("meteor_pickaxe", ["CDC", " S ", " S "], {"C": f"{NS}:crystal_shard", "D": "minecraft:diamond", "S": "minecraft:stick"}, f"{NS}:meteor_pickaxe")
shaped("star_blade", ["C", "D", "S"], {"C": f"{NS}:crystal_shard", "D": "minecraft:diamond_sword", "S": "minecraft:echo_shard"}, f"{NS}:star_blade")
shaped("constellation_helm", ["CCC", "CHC"], {"C": f"{NS}:crystal_shard", "H": "minecraft:diamond_helmet"}, f"{NS}:constellation_helm")
shaped("falling_star_boots", ["C C", "CBC"], {"C": f"{NS}:crystal_shard", "B": "minecraft:diamond_boots"}, f"{NS}:falling_star_boots")
shaped("volcano_helm", ["SSS", "SHS"], {"S": f"{NS}:salamander_scale", "H": "minecraft:iron_helmet"}, f"{NS}:volcano_helm")
shaped("smith_apron", ["S S", "SLS", "SSS"], {"S": f"{NS}:salamander_scale", "L": "minecraft:leather_chestplate"}, f"{NS}:smith_apron")
shaped("amethyst_lantern", ["C", "L"], {"C": f"{NS}:crystal_shard", "L": "minecraft:lantern"}, "minecraft:soul_lantern", 2)
put(f"data/{NS}/loot_table/entities/magma_salamander.json", {"type": "minecraft:entity", "pools": [
    {"rolls": 1, "conditions": [PLAYER, chance(0.5, 0.1)], "entries": [it(f"{NS}:salamander_scale", 1, cnt(1, 2), looting())]}]})

# ================================================================ WRITE
DATA = os.path.join(RES, "data")
clean_generated([DATA])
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
# lang keys for signs, structures, potions... are kept in tools/worldgen_lang.json; gen_mod.py merges them into lang/,
# so running gen_mod.py on its own never drops them.
json.dump({k: list(v) for k, v in EXTRA_LANG.items()},
          open(os.path.join(TOOLS, "worldgen_lang.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for code_, idx in (("ru_ru", 0), ("en_us", 1)):
    p = f"{RES}/assets/{NS}/lang/{code_}.json"
    d = json.load(open(p, encoding="utf-8"))
    for k, v in EXTRA_LANG.items(): d[k] = v[idx]
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("data files:", n, "structures:", sorted(G["STRUCT"]))

apply_overrides()
