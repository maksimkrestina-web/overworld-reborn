"""Generates Java registries + all client assets of the mod from content.py."""
import json, os, re, sys, shutil
sys.path.insert(0, os.path.dirname(__file__))
from content import ITEMS, ENTITIES, BIOME_NAMES, P
import sprites
import icons
import vrecolor
import sprites16
import sprites_hd
import armor_paint
import geo_mobs
import armor as armor_painter
import models
from PIL import Image

from paths import RES, ASSETS, JAVA, CJAVA, clean_generated, apply_overrides, need_vanilla

need_vanilla()
clean_generated([os.path.join(ASSETS, d) for d in
                 ("textures/item", "textures/entity", "models/item", "items", "reborn_models", "lang", "equipment")])


def wjson(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def sprites_hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def const(s):
    return s.upper()


ATTR = {k: k.upper() for k in ["attack_damage", "attack_speed", "movement_speed", "max_health", "armor", "armor_toughness", "knockback_resistance",
                                "luck", "safe_fall_distance", "jump_strength", "block_interaction_range", "entity_interaction_range",
                                "step_height", "mining_efficiency", "sneaking_speed", "burning_time", "explosion_knockback_resistance",
                                "oxygen_bonus", "attack_knockback"]}
OPS = {"add": "ADD_VALUE", "base": "ADD_MULTIPLIED_BASE", "total": "ADD_MULTIPLIED_TOTAL"}
SLOTS = {"mainhand": "MAINHAND", "offhand": "OFFHAND", "head": "HEAD", "chest": "CHEST", "legs": "LEGS", "feet": "FEET"}
ARMOR = {  # material -> piece -> armor, toughness, kb
    "DIAMOND": ({"HELMET": 3, "CHESTPLATE": 8, "LEGGINGS": 6, "BOOTS": 3}, 2, 0),
    "IRON": ({"HELMET": 2, "CHESTPLATE": 6, "LEGGINGS": 5, "BOOTS": 2}, 0, 0),
    "GOLD": ({"HELMET": 2, "CHESTPLATE": 5, "LEGGINGS": 3, "BOOTS": 1}, 0, 0),
    "LEATHER": ({"HELMET": 1, "CHESTPLATE": 3, "LEGGINGS": 2, "BOOTS": 1}, 0, 0),
    "NETHERITE": ({"HELMET": 3, "CHESTPLATE": 8, "LEGGINGS": 6, "BOOTS": 3}, 3, 0.1),
}
PIECE_SLOT = {"HELMET": "HEAD", "CHESTPLATE": "CHEST", "LEGGINGS": "LEGS", "BOOTS": "FEET"}
WEAPON = {  # kind -> material -> (base damage modifier, speed)
    "sword": {"DIAMOND": (6, -2.4), "IRON": (5, -2.4), "NETHERITE": (7, -2.4)},
    "axe": {"DIAMOND": (8, -3.0), "IRON": (8, -3.1)},
    "pickaxe": {"DIAMOND": (4, -2.8), "IRON": (3, -2.8)},
    "hoe": {"IRON": (0, -1.0), "DIAMOND": (0, 0.0)},
}

lang = {"ru_ru": {}, "en_us": {}}


def L(key, ru, en):
    lang["ru_ru"][key] = ru
    lang["en_us"][key] = en


L("itemGroup.overworld_reborn", "Overworld Reborn", "Overworld Reborn")
L("boss.overworld_reborn.shield_broken", "Резонансные кристаллы разбиты — щит Колосса пал!", "The resonance crystals are shattered — the Colossus is exposed!")
L("entity.overworld_reborn.crystal_shard", "Аметистовый осколок", "Amethyst Shard")
for k, (ru, en) in {"beam_charge": ("Колосс заряжает луч", "Colossus charges a beam"), "beam_loop": ("Гудит луч", "Beam hums"),
                    "crystal_grow": ("Растут кристаллы", "Crystals grow"), "dash": ("Колосс совершает рывок", "Colossus dashes"),
                    "hurt": ("Колосс ранен", "Colossus hurts"), "roar": ("Колосс ревёт", "Colossus roars"), "death": ("Колосс рассыпается", "Colossus shatters"),
                    "shoot": ("Летят кристаллы", "Crystals fly"), "step": ("Тяжёлые шаги", "Heavy footsteps"), "slam": ("Удар о землю", "Ground slam")}.items():
    L(f"subtitles.overworld_reborn.colossus.{k}", ru, en)
L("item.overworld_reborn.resonant_prism.need_altar", "Используйте призму на магнетите в центре кристальной арены", "Use the prism on the lodestone in the crystal arena's centre")
L("item.overworld_reborn.resonant_prism.already", "Колосс уже пробуждён", "The Colossus is already awake")
L("boss.overworld_reborn.frenzy", "Колосс впадает в кристальное безумие!", "The Colossus enters a crystal frenzy!")
for k, ru, en in (
        ("king.decree", "Королевский указ! Уходите с отмеченной земли!", "Royal decree! Leave the marked ground!"),
        ("king.guards", "Король призывает костяных стражей — пока они живы, его не ранить!", "The King calls his bone guards — while they stand, he cannot be harmed!"),
        ("king.exposed", "Стражи пали — Король уязвим!", "The guards have fallen — the King is exposed!"),
        ("chief.drum", "Вождь бьёт в боевой барабан — гоблины звереют!", "The Chieftain beats the war drum — the goblins go wild!"),
        ("chief.spin", "Вождь впадает в боевое безумие!", "The Chieftain goes berserk!"),
        ("chief.stunned", "Вождь врезался в стену и оглушён — бей!", "The Chieftain smashed into a wall and is stunned — strike!"),
        ("keeper.vent", "Хранитель горна перегрелся и стравливает пар — сейчас его броня бессильна!", "The Forge Keeper overheats and vents steam — its armour is useless now!"),
        ("warden.constellation", "Страж чертит созвездие — не стойте на линиях!", "The Warden draws a constellation — stay off the lines!"),
        ("warden.mirror", "Страж расщепляется на отражения!", "The Warden splits into reflections!")):
    L(f"boss.overworld_reborn.{k}", ru, en)
for k, ru, en in (("sleeping", "Святилище дремлет. Вернитесь позже.", "The shrine is dormant. Come back later."),
                  ("regen", "Благословение жизни", "Blessing of Life"), ("speed", "Благословение ветра", "Blessing of the Wind"),
                  ("strength", "Благословение силы", "Blessing of Strength"), ("luck", "Благословение удачи", "Blessing of Fortune"),
                  ("haste", "Благословение ремесла", "Blessing of Craft"), ("sight", "Благословение совы", "Blessing of the Owl"),
                  ("shield", "Благословение щита", "Blessing of the Shield"), ("leap", "Благословение зайца", "Blessing of the Hare"),
                  ("stone", "Благословение камня", "Blessing of Stone")):
    L(f"block.overworld_reborn.ancient_shrine.{k}", ru, en)
L("entity.overworld_reborn.spectral_blade", "Призрачный клинок", "Spectral Blade")
L("entity.overworld_reborn.bone_guard", "Костяной страж", "Bone Guard")
L("boss.overworld_reborn.pylons", "Колосс поднимает резонансные кристаллы! Разбейте аметистовые столпы киркой, чтобы снять щит.", "The Colossus raises resonance crystals! Mine the amethyst pillars to break its shield.")
L("boss.overworld_reborn.enraged", "%s впадает в ярость!", "%s becomes enraged!")
BOSS_TITLES = {
    "amethyst_colossus": ("Страж кристальных пустошей", "Warden of the Crystal Wastes"),
    "forgotten_king": ("Владыка некрополя", "Lord of the Necropolis"),
    "goblin_chieftain": ("Хозяин Святилища корней", "Master of the Root Sanctum"),
    "forge_keeper": ("Последний мастер Пламенной кузни", "Last Master of the Flame Forge"),
    "star_warden": ("Хранитель звёздного неба", "Keeper of the Starry Sky"),
    "elder_treant": ("Древнейший из Великого леса", "Eldest of the Great Forest"),
    "magma_tyrant": ("Владыка вулканических разломов", "Lord of the Volcanic Crags"),
    "yeti_king": ("Повелитель Морозных клыков", "Ruler of the Frost Fangs"),
    "scorpion_queen": ("Мать песков", "Mother of the Sands"),
    "bog_mother": ("Та, что ждёт в тине", "She Who Waits in the Murk"),
    "pumpkin_king": ("Хозяин Багряной рощи", "Master of the Crimson Grove"),
    "jade_ronin": ("Клинок без господина", "The Masterless Blade"),
}
GUIDE = [
    ("§5§lOverworld Reborn§r\n\nПутеводитель по обновлённому миру.\n\nБиомы, подземелья, их стражи и Аметистовый Колосс.\n\n§8Потеряли книгу? Книга + осколок аметиста.",
     "§5§lOverworld Reborn§r\n\nA guide to the reborn world.\n\nBiomes, dungeons, their guardians and the Amethyst Colossus.\n\n§8Lost it? Book + amethyst shard."),
    ("§lБиомы§r\n\nКристальные пустоши\nВеликий лес\nВулканические скалы\nМорозные клыки\nОазис пустыни\nСветящиеся топи\nБагровая роща\nНефритовые скалы\n\nУ каждого свои мобы и звери.",
     "§lBiomes§r\n\nCrystal Wastes\nGreat Forest\nVolcanic Crags\nFrost Fangs\nDesert Oasis\nGlowing Marsh\nCrimson Grove\nJade Cliffs\n\nEach has its own mobs and wildlife."),
    ("§lПодземелья§r\n\n§9Звёздная обсерватория§0 — горы, кристаллы, снега\n\n§8Забытый некрополь§0 — тёмные леса, тайга, топи\n\n§cПламенная кузня§0 — вулканы\n\n§2Святилище корней§0 — леса\n\nКарты продают зверолюди.",
     "§lDungeons§r\n\n§9Star Observatory§0 — mountains, crystals, snow\n\n§8Forgotten Necropolis§0 — dark forests, taiga, marsh\n\n§cFlame Forge§0 — volcanoes\n\n§2Root Sanctum§0 — forests\n\nThe beastfolk sell maps."),
    ("§lКлючи и хранилища§r\n\nСпавнеры испытаний в подземельях выпускают волны врагов. Победите их — получите ключ.\n\nКлюч открывает хранилище подземелья с лучшей добычей.",
     "§lKeys and vaults§r\n\nThe dungeons' trial spawners release waves of foes. Beat them to earn a key.\n\nThe key opens the dungeon's vault with its best loot."),
    ("§lСтражи§r\n\nЗвёздный страж\nЗабытый Король\nХранитель горна\nВождь гоблинов\n\nУ каждого полоса здоровья и ярость на половине. Сильный натиск сбивает стража с ног.",
     "§lGuardians§r\n\nStar Warden\nThe Forgotten King\nForge Keeper\nGoblin Chieftain\n\nEach has a boss bar and rages at half health. A fierce burst of hits staggers them."),
    ("§lПечати§r\n\nВ хранилище каждого подземелья лежит печать: Звёзд, Склепа, Горна и Леса.\n\nСтраж тоже может её обронить.",
     "§lSeals§r\n\nEach dungeon vault holds a seal: Star, Crypt, Forge and Forest.\n\nThe guardian may drop one too."),
    ("§lРезонансная призма§r\n\n4 печати, 4 кристальных осколка и аметистовый блок.\n\nОсколки падают с кристальных ползунов и продаются у зверолюдей.",
     "§lResonant Prism§r\n\n4 seals, 4 crystal shards and an amethyst block.\n\nShards drop from crystal crawlers and are sold by the beastfolk."),
    ("§5§lАметистовый Колосс§r\n\nНайдите арену в Кристальных пустошах. ПКМ призмой по магнетиту в центре.\n\nКогда он поднимет кристаллы — разбейте аметистовые столпы киркой.",
     "§5§lAmethyst Colossus§r\n\nFind the arena in the Crystal Wastes. Use the prism on the lodestone in its centre.\n\nWhen it raises crystals, mine the amethyst pillars."),
    ("§lБроня Колосса§r\n\nС Колосса падают Ядра. Ядро, осколки и алмазный предмет брони дают часть брони Колосса.\n\nПолный комплект: сопротивление и залп осколков в ответ на удар.",
     "§lColossus armour§r\n\nThe Colossus drops Cores. A core, shards and a diamond armour piece make a Colossus piece.\n\nFull set: resistance and a shard volley when hit."),
    ("§lЗелья§r\n\nНеловкое зелье + кристальный осколок = Зелье кристальной кожи.\n\nНеловкое зелье + чешуя саламандры = Зелье саламандры.\n\nРедстоун продлевает оба.",
     "§lPotions§r\n\nAwkward potion + crystal shard = Potion of Crystal Skin.\n\nAwkward potion + salamander scale = Salamander Potion.\n\nRedstone extends both."),
]
for i, (ru, en) in enumerate(GUIDE, 1):
    L(f"guide.overworld_reborn.p{i}", ru, en)
for pid, ru, en in (("crystal_skin", "кристальной кожи", "Crystal Skin"), ("salamander", "саламандры", "the Salamander")):
    for k in ("", "long_"):
        for kind, ru_k, en_k in (("potion", "Зелье", "Potion"), ("splash_potion", "Взрывное зелье", "Splash Potion"),
                                 ("lingering_potion", "Туманное зелье", "Lingering Potion"), ("tipped_arrow", "Стрела", "Arrow")):
            L(f"item.minecraft.{kind}.effect.{k}{pid}", f"{ru_k} {ru}", f"{en_k} of {en}")
for k, (ru, en) in BOSS_TITLES.items():
    L(f"boss.overworld_reborn.{k}.title", ru, en)
for k, (ru, en) in BIOME_NAMES.items():
    L(f"biome.overworld_reborn.{k}", ru, en)

# ================================================================ items
java_items = []
for it in ITEMS:
    iid = it["id"]
    L(f"item.overworld_reborn.{iid}", it["ru"], it["en"])
    fl = it.get("fl")
    nfl = 0
    if fl:
        L(f"item.overworld_reborn.{iid}.flavor0", fl[0], fl[1]); nfl = 1
    ab = it.get("ab", [])
    for i, (ru, en) in enumerate(ab):
        L(f"item.overworld_reborn.{iid}.ability{i}", "▸ " + ru, "▸ " + en)
    dr = it.get("dr", [])
    for i, (ru, en) in enumerate(dr):
        L(f"item.overworld_reborn.{iid}.drawback{i}", "▾ " + ru, "▾ " + en)

    kind = it["kind"]
    mods = []
    speed_override = it.get("speed")
    if kind in ("sword", "axe", "pickaxe", "hoe", "relic_sword"):
        wk = "sword" if kind == "relic_sword" else kind
        dmg, spd = WEAPON[wk][it["mat"]]
        if speed_override is not None:
            spd = speed_override
        mods.append(f'base("attack_damage", Attributes.ATTACK_DAMAGE, {dmg}, EquipmentSlotGroup.MAINHAND)')
        mods.append(f'base("attack_speed", Attributes.ATTACK_SPEED, {spd}, EquipmentSlotGroup.MAINHAND)')
    if kind == "armor":
        vals, tough, kb = ARMOR[it["mat"]]
        slot = PIECE_SLOT[it["piece"]]
        mods.append(f'mod("{iid}_armor", Attributes.ARMOR, {vals[it["piece"]]}, AttributeModifier.Operation.ADD_VALUE, EquipmentSlotGroup.{slot})')
        if tough:
            mods.append(f'mod("{iid}_toughness", Attributes.ARMOR_TOUGHNESS, {tough}, AttributeModifier.Operation.ADD_VALUE, EquipmentSlotGroup.{slot})')
        if kb:
            mods.append(f'mod("{iid}_kb", Attributes.KNOCKBACK_RESISTANCE, {kb}, AttributeModifier.Operation.ADD_VALUE, EquipmentSlotGroup.{slot})')
    for i, (a, amt, op, slot) in enumerate(it.get("attrs", [])):
        mods.append(f'mod("{iid}_{i}", Attributes.{ATTR[a]}, {amt}, AttributeModifier.Operation.{OPS[op]}, EquipmentSlotGroup.{SLOTS[slot]})')
    props = ["p"]
    if kind in ("sword", "relic_sword", "axe", "hoe"):
        props.append(f".sword(ToolMaterial.{it['mat']}, 3.0f, -2.4f)")
    elif kind == "pickaxe":
        props.append(f".pickaxe(ToolMaterial.{it['mat']}, 1.0f, -2.8f)")
    elif kind == "armor":
        dur = {"DIAMOND": 33, "IRON": 18, "GOLD": 20, "LEATHER": 12, "NETHERITE": 37}[it["mat"]]
        props.append(f'.humanoidArmor(armor("{iid}", {dur}), ArmorType.{it["piece"]})')
    elif kind == "bow":
        props.append(".durability(500).enchantable(1)")
    elif kind in ("relic", "charm", "totem", "summon"):
        props.append(".stacksTo(1)")
    elif kind == "seal":
        props.append(".stacksTo(16)")
    if mods:
        props.append(".attributes(attrs(" + ", ".join(mods) + "))")
    if kind != "material":
        props.append(f".rarity(Rarity.{it.get('rarity', 'RARE')})")
        props.append(f'.component(DataComponents.LORE, lore("{iid}", {nfl}, {len(ab)}, {len(dr)}))')
    if kind == "totem":
        props.append(".component(DataComponents.DEATH_PROTECTION, DeathProtection.TOTEM_OF_UNDYING)")
    if kind in ("relic", "charm", "totem") or it.get("rarity") == "EPIC":
        props.append(".component(DataComponents.ENCHANTMENT_GLINT_OVERRIDE, true)") if kind in ("relic", "charm", "totem") else None
    if it.get("fire"):
        props.append(".fireResistant()")
    pexpr = "".join(props)
    if kind == "bow":
        ctor = f"p -> new BowItem({pexpr})"
    elif kind == "summon":
        ctor = f"p -> new ResonantPrism({pexpr})"
    elif kind in ("relic", "relic_sword"):
        ctor = f"p -> new RelicItem({pexpr}, RelicItem.Power.{it['power']}, {it['cd']})"
    else:
        ctor = f"p -> new Item({pexpr})"
    java_items.append(f'\tpublic static final Item {const(iid)} = register("{iid}", {ctor});')

    # sprite + models
    pal = it["pal"] if isinstance(it["pal"], dict) else P[it["pal"]]
    sprites_hd.render(it, f"{ASSETS}/textures/item/{iid}.png")
    if kind == "armor":
        style = {"crown": "crown", "mask": "mask"}.get(it["shape"], "plate")
        style = {"smith_apron": "apron", "beastfolk_cloak": "cloak", "yeti_fur_boots": "fur"}.get(iid, style)
        mat = {"beastfolk_cloak": "cloth", "smith_apron": "cloth", "tracker_boots": "cloth", "yeti_fur_boots": "fur",
               "elder_bark_chestplate": "bark"}.get(iid, "metal")
        main = pal.get("blade", "#888888")
        trim = pal.get("guard") or "#%02x%02x%02x" % tuple(max(0, int(c * 0.6)) for c in sprites_hex(main))
        layer = "humanoid_leggings" if it["piece"] == "LEGGINGS" else "humanoid"
        os.makedirs(f"{ASSETS}/textures/entity/equipment/{layer}", exist_ok=True)
        if not armor_paint.paint(iid, f"{ASSETS}/textures/entity/equipment/{layer}/{iid}.png"):
            vrecolor.armor_layer(it["piece"], main, trim, f"{ASSETS}/textures/entity/equipment/{layer}/{iid}.png", leather=it.get("mat") == "LEATHER")
        wjson(f"{ASSETS}/equipment/{iid}.json", {"layers": {layer: [{"texture": f"overworld_reborn:{iid}"}]}})
    parent = "minecraft:item/handheld" if kind in ("sword", "axe", "pickaxe", "hoe", "relic_sword") or it["shape"] in ("staff",) else "minecraft:item/generated"
    wjson(f"{ASSETS}/models/item/{iid}.json", {"parent": parent, "textures": {"layer0": f"overworld_reborn:item/{iid}"}})
    wjson(f"{ASSETS}/items/{iid}.json", {"model": {"type": "minecraft:model", "model": f"overworld_reborn:item/{iid}"}})

# ================================================================ creatures
java_entities, java_eggs, java_client = [], [], []
for e in ENTITIES:
    eid = e["id"]
    L(f"entity.overworld_reborn.{eid}", e["ru"], e["en"])
    L(f"item.overworld_reborn.{eid}_spawn_egg", f"Яйцо призыва: {e['ru']}", f"{e['en']} Spawn Egg")
    cls = e["cls"]
    w, h = e["size"]
    fire = "true" if e.get("fire") else "false"
    if e["cat"] == "creature":
        java_entities.append(f'\tpublic static final EntityType<{cls}> {const(eid)} = creature("{eid}", {cls}::new, {e.get("attrs", cls + "::createAttributes")}, {w}f, {h}f, {fire});')
    else:
        natural = "true" if e["cat"] == "monster" else "false"
        java_entities.append(f'\tpublic static final EntityType<{cls}> {const(eid)} = monster("{eid}", {cls}::new, {cls}::createAttributes, {w}f, {h}f, {fire}, {natural});')
    java_eggs.append(f'\tpublic static final Item {const(eid)}_SPAWN_EGG = register("{eid}_spawn_egg", p -> new SpawnEggItem(p.spawnEgg(ModEntities.{const(eid)})));')
    if e.get("geo"):
        java_client.append(f'\t\tEntityRenderers.register(ModEntities.{const(eid)}, ColossusRenderer::new);')
    elif eid in geo_mobs.BUILDERS:
        shadow = round(min(1.5, w * 0.55), 2)
        nv = 3 if eid in ("beastfolk", "beastfolk_warrior") else 1
        java_client.append(f'\t\tEntityRenderers.register(ModEntities.{const(eid)}, ctx -> new GeoMobRenderer<>(ctx, "{eid}", {shadow}f, {nv}));')
    else:
        m = models.build(eid)
        wjson(f"{ASSETS}/reborn_models/{eid}.json", m.spec())
        variants = models.VARIANTS.get(eid, [None])
        for i, rec in enumerate(variants):
            m.paint(seed=i, recolor=rec).save(f"{ASSETS}/textures/entity/{eid}{'' if i == 0 else '_' + str(i)}.png")
        shadow = round(min(2.0, w * 0.55), 2)
        java_client.append(f'\t\tEntityModelLayerRegistry.registerModelLayer(SpecRenderer.layer("{eid}"), () -> ModelSpec.get("{eid}").createLayer());')
        java_client.append(f'\t\tEntityRenderers.register(ModEntities.{const(eid)}, ctx -> new SpecRenderer<{cls}>(ctx, "{eid}", {shadow}f, {e["scale"]}f, {len(variants)}));')
    vrecolor.egg(e["egg"][0], e["egg"][1], f"{ASSETS}/textures/item/{eid}_spawn_egg.png")
    wjson(f"{ASSETS}/models/item/{eid}_spawn_egg.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"overworld_reborn:item/{eid}_spawn_egg"}})
    wjson(f"{ASSETS}/items/{eid}_spawn_egg.json", {"model": {"type": "minecraft:model", "model": f"overworld_reborn:item/{eid}_spawn_egg"}})

import blocks as _blocks
_bclient = _blocks.generate(L, ASSETS, RES, JAVA)
open(f"{CJAVA}/ModBlocksClient.java", "w").write("""package com.overworldreborn.client;

import com.overworldreborn.registry.ModBlocks;
import net.fabricmc.fabric.api.client.rendering.v1.BlockRenderLayerMap;
import net.minecraft.client.renderer.chunk.ChunkSectionLayer;

/** Generated by tools/blocks.py: cut-out render layer for plants. */
public final class ModBlocksClient {
	private ModBlocksClient() {
	}

	public static void init() {
""" + _bclient + """
	}
}
""")
# keys owned by worldgen.py (signs, structures, potions, ...), saved there so this script alone keeps them
_wl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worldgen_lang.json")
if os.path.exists(_wl):
    for k, (ru, en) in json.load(open(_wl, encoding="utf-8")).items():
        lang["ru_ru"][k] = ru; lang["en_us"][k] = en
for code, d in lang.items():
    wjson(f"{ASSETS}/lang/{code}.json", d)

# mod icon
icon = Image.new("RGBA", (64, 64), (24, 20, 36, 255))
star = sprites.SHAPES["staff"](P["star"]).image().resize((48, 48), Image.NEAREST)
icon.alpha_composite(star, (8, 8))
icon.save(f"{ASSETS}/icon.png")

# ================================================================ java
ITEMS_JAVA = '''package com.overworldreborn.registry;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.Beastfolk;
import com.overworldreborn.entity.ModCreatures;
import com.overworldreborn.entity.Colossus;
import com.overworldreborn.entity.CrystalShard;
import com.overworldreborn.entity.ModMobs;
import com.overworldreborn.entity.MiniBosses;
import com.overworldreborn.item.RelicItem;
import com.overworldreborn.item.ResonantPrism;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.item.ToolMaterial;
import net.minecraft.world.item.component.DeathProtection;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.equipment.ArmorMaterial;
import net.minecraft.world.item.equipment.EquipmentAssets;
import net.minecraft.tags.ItemTags;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.equipment.ArmorType;

/** Generated by tools/gen_mod.py — do not edit by hand. */
public final class ModItems {
	public static final List<Item> ALL = new ArrayList<>();

	private record Mod(Identifier id, Holder<Attribute> attribute, double amount, AttributeModifier.Operation op, EquipmentSlotGroup slot) {
	}

	private static Mod mod(String id, Holder<Attribute> attribute, double amount, AttributeModifier.Operation op, EquipmentSlotGroup slot) {
		return new Mod(OverworldReborn.id(id), attribute, amount, op, slot);
	}

	private static Mod base(String vanillaId, Holder<Attribute> attribute, double amount, EquipmentSlotGroup slot) {
		return new Mod(Identifier.withDefaultNamespace("base_" + vanillaId), attribute, amount, AttributeModifier.Operation.ADD_VALUE, slot);
	}

	private static ItemAttributeModifiers attrs(Mod... mods) {
		ItemAttributeModifiers.Builder builder = ItemAttributeModifiers.builder();
		for (Mod m : mods) {
			builder.add(m.attribute(), new AttributeModifier(m.id(), m.amount(), m.op()), m.slot());
		}
		return builder.build();
	}

	private static ArmorMaterial armor(String asset, int durability) {
		return new ArmorMaterial(durability, Map.of(ArmorType.HELMET, 3, ArmorType.CHESTPLATE, 8, ArmorType.LEGGINGS, 6, ArmorType.BOOTS, 3, ArmorType.BODY, 11),
				15, SoundEvents.ARMOR_EQUIP_IRON, 0.0f, 0.0f, ItemTags.REPAIRS_IRON_ARMOR,
				ResourceKey.create(EquipmentAssets.ROOT_ID, OverworldReborn.id(asset)));
	}

	private static ItemLore lore(String id, int flavor, int abilities, int drawbacks) {
		List<Component> lines = new ArrayList<>();
		String base = "item.overworld_reborn." + id + ".";
		for (int i = 0; i < flavor; i++) lines.add(Component.translatable(base + "flavor" + i).withStyle(ChatFormatting.GRAY, ChatFormatting.ITALIC));
		for (int i = 0; i < abilities; i++) lines.add(Component.translatable(base + "ability" + i).withStyle(ChatFormatting.AQUA));
		for (int i = 0; i < drawbacks; i++) lines.add(Component.translatable(base + "drawback" + i).withStyle(ChatFormatting.RED));
		return new ItemLore(lines);
	}

	private static <T extends Item> T register(String name, Function<Item.Properties, T> factory) {
		ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, OverworldReborn.id(name));
		T item = factory.apply(new Item.Properties().setId(key));
		Registry.register(BuiltInRegistries.ITEM, key, item);
		ALL.add(item);
		return item;
	}

%ITEMS%

%EGGS%

	public static void init() {
		CreativeModeTab tab = FabricItemGroup.builder()
				.title(Component.translatable("itemGroup.overworld_reborn"))
				.icon(() -> new ItemStack(STARFALL_STAFF))
				.displayItems((params, output) -> {
					ALL.forEach(output::accept);
					ModBlocks.ITEMS.forEach(output::accept);
				})
				.build();
		Registry.register(BuiltInRegistries.CREATIVE_MODE_TAB, OverworldReborn.id("main"), tab);
	}
}
'''
with open(f"{JAVA}/registry/ModItems.java" if os.path.isdir(f"{JAVA}/registry") else (os.makedirs(f"{JAVA}/registry") or f"{JAVA}/registry/ModItems.java"), "w") as f:
    f.write(ITEMS_JAVA.replace("%ITEMS%", "\n".join(java_items)).replace("%EGGS%", "\n".join(java_eggs)))

ENT_JAVA = '''package com.overworldreborn.registry;

import java.util.function.Supplier;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.Beastfolk;
import com.overworldreborn.entity.ModCreatures;
import com.overworldreborn.entity.Colossus;
import com.overworldreborn.entity.CrystalShard;
import com.overworldreborn.entity.ModMobs;
import com.overworldreborn.entity.MiniBosses;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricEntityType;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.levelgen.Heightmap;

/** Generated by tools/gen_mod.py — do not edit by hand. */
public final class ModEntities {
	private static <T extends Monster> EntityType<T> monster(String name, EntityType.EntityFactory<T> factory, Supplier<AttributeSupplier.Builder> attributes,
															 float width, float height, boolean fireImmune, boolean natural) {
		ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE, OverworldReborn.id(name));
		EntityType.Builder<T> builder = FabricEntityType.Builder.createMob(factory, MobCategory.MONSTER, mob -> {
			mob.defaultAttributes(attributes);
			if (natural) {
				mob.spawnRestriction(SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkMonsterSpawnRules);
			}
			return mob;
		}).sized(width, height).clientTrackingRange(10);
		if (fireImmune) builder = builder.fireImmune();
		return Registry.register(BuiltInRegistries.ENTITY_TYPE, key, builder.build(key));
	}

	private static <T extends Mob> EntityType<T> creature(String name, EntityType.EntityFactory<T> factory, Supplier<AttributeSupplier.Builder> attributes,
														  float width, float height, boolean fireImmune) {
		ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE, OverworldReborn.id(name));
		EntityType.Builder<T> builder = FabricEntityType.Builder.createMob(factory, MobCategory.CREATURE, mob -> mob
				.defaultAttributes(attributes)
				.spawnRestriction(SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Mob::checkMobSpawnRules))
				.sized(width, height).clientTrackingRange(10);
		if (fireImmune) builder = builder.fireImmune();
		return Registry.register(BuiltInRegistries.ENTITY_TYPE, key, builder.build(key));
	}

%ENTITIES%

	private static final ResourceKey<EntityType<?>> SHARD_KEY = ResourceKey.create(Registries.ENTITY_TYPE, OverworldReborn.id("crystal_shard"));
	public static final EntityType<CrystalShard> CRYSTAL_SHARD = Registry.register(BuiltInRegistries.ENTITY_TYPE, SHARD_KEY,
			EntityType.Builder.<CrystalShard>of(CrystalShard::new, MobCategory.MISC).sized(0.6f, 0.6f).clientTrackingRange(8).updateInterval(1).build(SHARD_KEY));

	public static void init() {
	}
}
'''
with open(f"{JAVA}/registry/ModEntities.java", "w") as f:
    f.write(ENT_JAVA.replace("%ENTITIES%", "\n".join(java_entities)))

CLIENT_JAVA = '''package com.overworldreborn.client;

import com.overworldreborn.entity.Beastfolk;
import com.overworldreborn.entity.ModCreatures;
import com.overworldreborn.entity.Colossus;
import com.overworldreborn.entity.CrystalShard;
import com.overworldreborn.entity.ModMobs;
import com.overworldreborn.entity.MiniBosses;
import com.overworldreborn.registry.ModEntities;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.minecraft.client.renderer.entity.EntityRenderers;

/** Generated by tools/gen_mod.py — do not edit by hand. */
public final class ClientRegistry {
	public static void init() {
%CLIENT%
		EntityRenderers.register(ModEntities.CRYSTAL_SHARD, ShardRenderer::new);
	}
}
'''
with open(f"{CJAVA}/ClientRegistry.java", "w") as f:
    f.write(CLIENT_JAVA.replace("%CLIENT%", "\n".join(java_client)))

shutil.copy(os.path.join(os.path.dirname(__file__), "sounds.json"), f"{ASSETS}/sounds.json")
import geo
geo.colossus(); geo.shard(); geo.write_animations(); geo_mobs.build_all()
apply_overrides()
print("items:", len(ITEMS), "entities:", len(ENTITIES), "lang keys:", len(lang["en_us"]))
