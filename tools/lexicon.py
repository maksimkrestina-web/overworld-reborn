"""Builds the in-game Lexicon: book texts (ru/en), item texture, model, name and recipe.

Safe to run on its own:  python3 tools/lexicon.py
gen_mod.py and worldgen.py call it at the end, because they wipe or rewrite assets.
Item names, tooltips, recipes and "where to find" lines are read from the mod's own files.
"""
import glob
import json
import os

from PIL import Image

NS = "overworld_reborn"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "src/main/resources")
ASSETS = f"{RES}/assets/{NS}"
DATA = f"{RES}/data/{NS}"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, obj, indent=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)


def M(name):
    return f"{NS}:{name}"


def V(name):
    return f"minecraft:{name}"


# ====================================================================== texture
def texture():
    """16x16 closed tome: violet leather, gold corners, amethyst in the middle. Only the gem shimmers."""
    pal = {".": None, "o": "#24103a", "d": "#43216b", "m": "#5e2f96", "l": "#7d45bd",
           "g": "#f2c94c", "G": "#a87a1f", "p": "#efe3c2", "P": "#bfae86",
           "a": "#b37bff", "A": "#7a45c9", "w": "#ecdcff", "r": "#c8402f"}
    art = [
        "................",
        "...ooooooooooo..",
        "..odggmmmmmggdo.",
        "..odgllllllllgo.",
        "..odmlmmwmmmlmo.",
        "..odmmmwaammmmo.",
        "..odmmwaaaAmmmo.",
        "..odmmaaaAAmmmo.",
        "..odmmmaAAmmmmo.",
        "..odmmmmAmmmmmo.",
        "..odgmmmmmmmmgo.",
        "..odggmmmmmggdo.",
        "..oooooooooooo..",
        "..opppppppppPo..",
        "...oooooorroo...",
        ".........rr.....",
    ]
    frames = 12
    img = Image.new("RGBA", (16, 16 * frames), (0, 0, 0, 0))
    # a single soft glint walks over the gem, then rests
    glint = {2: (8, 5), 3: (7, 6), 4: (8, 7), 5: (9, 7)}
    for f in range(frames):
        for y, row in enumerate(art):
            for x, ch in enumerate(row):
                if pal[ch]:
                    img.putpixel((x, f * 16 + y), tuple(int(pal[ch][i:i + 2], 16) for i in (1, 3, 5)) + (255,))
        if f in glint:
            x, y = glint[f]
            img.putpixel((x, f * 16 + y), (214, 180, 255, 255))
    os.makedirs(f"{ASSETS}/textures/item", exist_ok=True)
    img.save(f"{ASSETS}/textures/item/lexicon.png")
    save(f"{ASSETS}/textures/item/lexicon.png.mcmeta", {"animation": {"frametime": 4, "interpolate": True}})
    save(f"{ASSETS}/models/item/lexicon.json", {"parent": "minecraft:item/generated", "textures": {"layer0": M("item/lexicon")}})
    save(f"{ASSETS}/items/lexicon.json", {"model": {"type": "minecraft:model", "model": M("item/lexicon")}})


# ====================================================================== names and recipe
def names():
    for code, name, hint in (("ru_ru", "Лексикон Возрождения", "ПКМ: открыть. Всё о Overworld Reborn"),
                             ("en_us", "Lexicon of Rebirth", "Use to open. All about Overworld Reborn")):
        path = f"{ASSETS}/lang/{code}.json"
        d = load(path)
        d[f"item.{NS}.lexicon"] = name
        d[f"item.{NS}.lexicon.hint"] = hint
        save(path, d, 2)
    save(f"{DATA}/recipe/guide_book.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
                                            "ingredients": [V("book"), V("amethyst_shard")],
                                            "result": {"id": M("lexicon"), "count": 1}})


# ====================================================================== book
def build(code):
    ru = code == "ru_ru"
    lang = load(f"{ASSETS}/lang/{code}.json")

    def T(r, e):
        return r if ru else e

    def item_name(i):
        return lang.get(f"item.{NS}.{i}") or lang.get(f"block.{NS}.{i}") or i

    def text(r, e, title=None, icon=None):
        p = {"t": "text", "text": T(r, e)}
        if title:
            p["title"] = T(*title)
        if icon:
            p["icon"] = icon
        return p

    def shelf(title, ids, r="", e=""):
        return {"t": "items", "title": T(*title), "items": ids, "text": T(r, e)}

    def recipe(name):
        r = load(f"{DATA}/recipe/{name}.json")
        grid = [""] * 9
        if r["type"] == "minecraft:crafting_shaped":
            for y, row in enumerate(r["pattern"]):
                for x, ch in enumerate(row):
                    if ch != " ":
                        grid[y * 3 + x] = r["key"][ch]
        else:
            for i, ing in enumerate(r["ingredients"]):
                grid[i] = ing
        return {"t": "recipe", "result": r["result"]["id"], "count": r["result"].get("count", 1), "grid": grid}

    def entry(eid, name, icon, pages):
        return {"id": eid, "name": name if isinstance(name, str) else T(*name), "icon": icon, "pages": pages}

    def category(cid, name, icon, desc, entries):
        return {"id": cid, "name": T(*name), "icon": icon, "desc": T(*desc), "entries": entries}

    # ------------------------------------------------------------------ start
    start = category("start", ("Начало пути", "Getting started"), M("lexicon"),
                     ("С чего начать и куда идти дальше.", "Where to begin and where to go next."), [
        entry("about", ("О лексиконе", "About the Lexicon"), M("lexicon"), [
            text("Эта книга выдаётся каждому при первом входе в мир.\n\nВыбирайте раздел, потом статью. Стрелки внизу листают страницы, «Назад» возвращает.\n\nНаведите на предмет, чтобы увидеть его название и свойства.",
                 "Every traveller receives this book on first joining a world.\n\nPick a section, then an entry. The arrows turn pages and Back returns.\n\nHover an item to see its name and powers."),
            text("Флажок у верхнего края ставит закладку на статью. Закладки висят справа от книги.\n\nКнига открывается там, где вы её закрыли.\n\nПотеряли лексикон? Соберите новый.",
                 "The flag near the top bookmarks an entry. Bookmarks hang on the right side of the book.\n\nThe book reopens where you left it.\n\nLost the Lexicon? Craft a new one."),
            recipe("guide_book"),
        ]),
        entry("first_steps", ("Первые шаги", "First steps"), V("compass"), [
            text("1. Найдите Великий лес и деревню зверолюдей. Там торгуют и продают карты подземелий.\n\n2. Добывайте кристальные осколки в Кристальных пустошах.\n\n3. Соберите снаряжение получше и идите в подземелья.",
                 "1. Find the Great Forest and a beastfolk village. They trade and sell dungeon maps.\n\n2. Collect crystal shards in the Crystal Wastes.\n\n3. Gear up and head into the dungeons."),
        ]),
        entry("path", ("Путь к Колоссу", "Road to the Colossus"), M("resonant_prism"), [
            text("Главная цель мира — Аметистовый Колосс.\n\nЧтобы его пробудить, нужна Резонансная призма. Для неё добудьте четыре печати из четырёх подземелий.",
                 "The great goal of this world is the Amethyst Colossus.\n\nWaking it takes a Resonant Prism, made from the four seals of the four dungeons."),
            shelf(("Четыре печати", "The four seals"), [M("star_seal"), M("crypt_seal"), M("forge_seal"), M("forest_seal")],
                  "Печать всегда лежит в хранилище своего подземелья.", "Each seal is always in its dungeon's vault."),
            recipe("resonant_prism"),
            text("С призмой идите на арену в Кристальных пустошах и используйте её на магнетите в центре.",
                 "Take the prism to the arena in the Crystal Wastes and use it on the lodestone in the centre."),
        ]),
    ])

    # ------------------------------------------------------------------ biomes
    biome_rows = [
        ("crystal_wastes", V("amethyst_cluster"), "Равнины, поросшие аметистом. Здесь стоит арена Колосса.", "Plains overgrown with amethyst. The Colossus arena stands here.",
         "Кристальный ползун", "Crystal Crawler", "Кристальный жук", "Crystal Beetle", "Арена Колосса, обсерватория, кристальные жеоды.", "Colossus arena, observatory, crystal geodes."),
        ("great_forest", V("oak_sapling"), "Огромный древний лес, дом зверолюдей.", "A vast ancient forest, home of the beastfolk.",
         "Лесной гоблин", "Forest Goblin", "Лесной олень", "Forest Deer", "Деревня зверолюдей, Святилище корней, великое древо.", "Beastfolk village, Root Sanctum, the great tree."),
        ("volcanic_crags", M("volcanic_rock"), "Чёрные скалы, пепел и лава.", "Black crags, ash and lava.",
         "Магмовая саламандра", "Magma Salamander", "Пепельный кабан", "Ash Boar", "Пламенная кузня, пепельные ямы.", "Flame Forge, ash pits."),
        ("frost_fangs", V("blue_ice"), "Ледяные пики, острые как клыки.", "Icy peaks sharp as fangs.",
         "Снежный тролль", "Snow Troll", "Снежный заяц", "Snow Hare", "Обсерватория, морозные святилища.", "Observatory, frost shrines."),
        ("desert_oasis", V("cactus"), "Зелёные оазисы среди песков.", "Green oases among the sands.",
         "Пустынный скорпион", "Desert Scorpion", "Фенек", "Fennec Fox", "Лагеря странников.", "Wanderer camps."),
        ("glowing_marsh", M("glow_cap"), "Топи, где по ночам светятся грибы.", "A marsh where mushrooms glow at night.",
         "Болотный топляк", "Bog Lurker", "Капибара", "Capybara", "Забытый некрополь, ведьмины круги, полые брёвна.", "Forgotten Necropolis, fairy rings, hollow logs."),
        ("crimson_grove", V("carved_pumpkin"), "Осенняя роща тыкв и туманов. Хэллоуин круглый год.", "An autumn grove of pumpkins and mist. Halloween all year.",
         "Пугало", "Scarecrow", "Лесной олень", "Forest Deer", "Забытый некрополь, каменные круги, лагеря.", "Forgotten Necropolis, stone circles, camps."),
        ("jade_cliffs", M("jade_stone"), "Высокие нефритовые утёсы и водопады.", "Tall jade cliffs and waterfalls.",
         "Нефритовый богомол", "Jade Mantis", "Красная панда", "Red Panda", "Обсерватория, каменные круги, лагеря.", "Observatory, stone circles, camps."),
    ]
    biomes = category("biomes", ("Биомы", "Biomes"), V("grass_block"),
                      ("Восемь новых земель Верхнего мира.", "Eight new lands of the Overworld."), [
        entry(b, lang[f"biome.{NS}.{b}"], icon, [
            text(dr, de, icon=icon),
            text(f"§lОпасность§r\n{mr}\n\n§lЗверь§r\n{ar}\n\n§lЧто найти§r\n{sr}",
                 f"§lDanger§r\n{me}\n\n§lWildlife§r\n{ae}\n\n§lLandmarks§r\n{se}"),
        ]) for b, icon, dr, de, mr, me, ar, ae, sr, se in biome_rows])

    # ------------------------------------------------------------------ beastfolk
    folk = category("beastfolk", ("Зверолюди", "Beastfolk"), V("emerald"),
                    ("Мирный народ Великого леса.", "The peaceful people of the Great Forest."), [
        entry("village", ("Народ и деревни", "People and villages"), V("campfire"), [
            text("Зверолюди живут деревнями в Великом лесу: жители, воины и дети.\n\nОни нейтральны. Воины нападают на чудовищ и на тех, кто их тронет.\n\nВоин: 40 здоровья, 7 урона.",
                 "The beastfolk live in villages in the Great Forest: villagers, warriors and children.\n\nThey are neutral. Warriors fight monsters and anyone who harms them.\n\nWarrior: 40 health, 7 damage."),
        ]),
        entry("trade", ("Торговля", "Trading"), V("emerald"), [
            shelf(("Покупают", "They buy"), [V("bone"), V("leather"), M("crystal_shard"), M("salamander_scale"), M("glow_cap"), M("ember_bloom")],
                  "Платят изумрудами за дары дикой природы.", "They pay emeralds for the gifts of the wild."),
            shelf(("Продают", "They sell"), [V("arrow"), V("cooked_porkchop"), M("crystal_shard"), V("honey_bottle"), M("wolf_fang_charm"), M("beastfolk_cloak"), M("forest_hunter_bow"), M("lexicon")],
                  "Оберег — 12, плащ — 18, лук — 24 изумруда.", "Charm: 12, cloak: 18, bow: 24 emeralds."),
        ]),
        entry("maps", ("Карты подземелий", "Dungeon maps"), V("filled_map"), [
            text("Торговец предлагает карты двух из четырёх подземелий.\n\nЦена: 8 или 12 изумрудов и компас.\n\nНет нужной карты? Поищите другого торговца.",
                 "A trader offers maps to two of the four dungeons.\n\nPrice: 8 or 12 emeralds plus a compass.\n\nMissing the one you need? Find another trader."),
        ]),
    ])

    # ------------------------------------------------------------------ wildlife
    animal_rows = [("forest_deer", V("apple"), 14, "Великий лес, Багряная роща", "Great Forest, Crimson Grove"),
                   ("crystal_beetle", V("amethyst_shard"), 10, "Кристальные пустоши", "Crystal Wastes"),
                   ("ash_boar", V("beetroot"), 16, "Вулканические разломы", "Volcanic Crags"),
                   ("snow_hare", V("carrot"), 6, "Морозные клыки", "Frost Fangs"),
                   ("sand_fennec", V("sweet_berries"), 8, "Пустынный оазис", "Desert Oasis"),
                   ("bog_capybara", V("melon_slice"), 14, "Мерцающие топи", "Glowing Marsh"),
                   ("jade_red_panda", V("bamboo"), 10, "Нефритовые утёсы", "Jade Cliffs")]
    animals = category("animals", ("Звери", "Wildlife"), V("apple"),
                       ("Мирные звери. Их можно приманивать и разводить.", "Peaceful animals. You can lure and breed them."), [
        entry(a, lang[f"entity.{NS}.{a}"], food, [
            text(f"Здоровье: {hp}\nГде живёт: {wr}", f"Health: {hp}\nHome: {we}", icon=M(f"{a}_spawn_egg")),
            shelf(("Любимая еда", "Favourite food"), [food], "Приманивает и позволяет разводить.", "Lures it and lets you breed it."),
        ]) for a, food, hp, wr, we in animal_rows])

    # ------------------------------------------------------------------ monsters
    mob_rows = [
        ("crystal_crawler", 22, 4, "Прыгает, выпускает кольцо осколков, укус замедляет.", "Leaps, bursts a ring of shards, its bite slows.", [M("crystal_shard")]),
        ("forest_goblin", 16, 3, "Быстрый, нападает стаей, прыгает. Удар может ослабить.", "Fast pack hunter that leaps. Hits may weaken.", []),
        ("magma_salamander", 26, 5, "Плюётся огнём, дышит пламенем и поджигает. Не горит сама.", "Spits and breathes fire, sets you alight. Immune to fire.", [M("salamander_scale")]),
        ("snow_troll", 44, 8, "Бьёт по земле и швыряется морозом. Всё это замедляет.", "Slams the ground and hurls frost. Both slow you.", []),
        ("desert_scorpion", 22, 4, "Прыгает на жертву. Жало отравляет.", "Pounces. Its sting poisons.", []),
        ("bog_lurker", 28, 5, "Тянет к себе и оставляет ядовитые облака.", "Drags you in and leaves toxic clouds.", []),
        ("scarecrow", 24, 4, "Переносится вам за спину и нагоняет медлительный ужас.", "Blinks behind you and spreads slowing dread.", []),
        ("jade_mantis", 22, 6, "Очень быстрый, пронзает рывком.", "Very fast, dashes through its prey.", []),
    ]
    mobs = category("monsters", ("Чудовища", "Monsters"), V("iron_sword"),
                    ("Кто охотится на вас в новых землях.", "What hunts you in the new lands."), [
        entry(m, lang[f"entity.{NS}.{m}"], M(f"{m}_spawn_egg"), [
            text(f"Здоровье: {hp}\nУрон: {dmg}\n\n{r}", f"Health: {hp}\nDamage: {dmg}\n\n{e}", icon=M(f"{m}_spawn_egg"))
        ] + ([shelf(("Добыча", "Drops"), drops)] if drops else []))
        for m, hp, dmg, r, e, drops in mob_rows])

    # ------------------------------------------------------------------ dungeons
    def dungeon(eid, name, icon, where, guard, seal):
        return entry(eid, name, icon, [
            text(f"{where[0]}\n\nСтраж: {guard[0]}.\n\nКарту продают зверолюди.", f"{where[1]}\n\nGuardian: {guard[1]}.\n\nThe beastfolk sell a map."),
            shelf(("Печать", "Seal"), [M(seal)], "Ждёт в хранилище.", "Waits in the vault."),
        ])

    dungeons = category("dungeons", ("Подземелья", "Dungeons"), V("trial_key"),
                        ("Четыре подземелья, ключи и хранилища.", "Four dungeons, keys and vaults."), [
        entry("keys", ("Ключи и хранилища", "Keys and vaults"), V("vault"), [
            text("Спавнеры испытаний выпускают волны врагов. Победите всех и получите ключ испытаний.\n\nКлюч открывает хранилище с лучшей добычей и печатью.",
                 "Trial spawners release waves of foes. Beat them all to earn a trial key.\n\nThe key opens the vault with the best loot and the seal."),
            shelf(("Ключ и хранилище", "Key and vault"), [V("trial_key"), V("vault"), V("trial_spawner")]),
        ]),
        dungeon("observatory", ("Звёздная обсерватория", "Star Observatory"), V("spyglass"),
                ("Заброшенная башня звездочётов в горах, снегах и кристальных пустошах.", "An abandoned stargazers' tower in mountains, snow and crystal wastes."),
                ("Звёздный страж", "the Star Warden"), "star_seal"),
        dungeon("crypt", ("Забытый некрополь", "Forgotten Necropolis"), V("skeleton_skull"),
                ("Склепы в тёмных лесах, тайге, топях и Багряной роще.", "Crypts in dark forests, taiga, marshes and the Crimson Grove."),
                ("Забытый Король", "the Forgotten King"), "crypt_seal"),
        dungeon("forge", ("Пламенная кузня", "Flame Forge"), V("anvil"),
                ("Древняя кузница в Вулканических разломах. Возьмите огнестойкость.", "An ancient smithy in the Volcanic Crags. Bring fire resistance."),
                ("Хранитель горна", "the Forge Keeper"), "forge_seal"),
        dungeon("sanctum", ("Святилище корней", "Root Sanctum"), V("moss_block"),
                ("Подземное святилище под лесами, захваченное гоблинами и пауками.", "A sanctum beneath the forests, overrun by goblins and spiders."),
                ("Вождь гоблинов", "the Goblin Chieftain"), "forest_seal"),
    ])

    # ------------------------------------------------------------------ bosses
    def guardian(eid, hp, dmg, seal, r, e, tip_r, tip_e):
        return entry(eid, lang[f"entity.{NS}.{eid}"], M(f"{eid}_spawn_egg"), [
            text(f"§o{lang[f'boss.{NS}.{eid}.title']}§r\n\nЗдоровье: {hp}\nУрон: {dmg}\n\n{r}",
                 f"§o{lang[f'boss.{NS}.{eid}.title']}§r\n\nHealth: {hp}\nDamage: {dmg}\n\n{e}", icon=M(f"{eid}_spawn_egg")),
            text(tip_r, tip_e, title=("Как победить", "How to win")),
            shelf(("Добыча", "Drops"), [M(seal), V("diamond"), V("experience_bottle")],
                  "Одна редкая вещь подземелья — всегда. Печать — с шансом 50%.", "Always one rare item of the dungeon. The seal: 50% chance."),
        ])

    bosses = category("bosses", ("Боссы", "Bosses"), V("nether_star"),
                      ("Стражи подземелий и Аметистовый Колосс.", "The dungeon guardians and the Amethyst Colossus."), [
        entry("rules", ("Общие правила", "Common rules"), V("shield"), [
            text("У каждого босса есть полоса здоровья.\n\nНа половине здоровья он впадает в ярость: на миг неуязвим и отбрасывает всех волной.\n\nСильный быстрый натиск сбивает босса с равновесия — тогда он получает больше урона.",
                 "Every boss has a health bar.\n\nAt half health it rages: briefly invulnerable, it throws everyone back.\n\nA fierce burst of hits staggers it, and it takes extra damage."),
        ]),
        guardian("star_warden", 230, 9, "star_seal",
                 "Звёздные снаряды, пылающие созвездия, гравитационный колодец. В ярости — отражения и звездопад.",
                 "Star bolts, burning constellations, a gravity well. Enraged: mirror images and starfall.",
                 "Не стойте на линиях созвездия. Когда страж расщепится, не тратьте силы на отражения.",
                 "Keep off the constellation lines. When it splits, do not waste effort on the reflections."),
        guardian("forgotten_king", 260, 11, "crypt_seal",
                 "Широкие взмахи меча, залпы душ, королевский указ: отмеченная земля взрывается. В ярости зовёт призрачные клинки.",
                 "Wide sword sweeps, soul volleys, royal decrees that erupt marked ground. Enraged: spectral blades.",
                 "Пока живы два костяных стража, Король неуязвим. Сначала убейте их. С указом — бегите с отметки.",
                 "While two bone guards live, the King cannot be hurt. Kill them first. Leave marked ground."),
        guardian("forge_keeper", 300, 13, "forge_seal",
                 "Тяжёлая броня снижает урон на 40%. В ярости обрушивает метеоры и зовёт саламандр.",
                 "Heavy armour cuts damage by 40%. Enraged: meteors and salamanders.",
                 "Когда горн перегреется и повалит пар, бейте изо всех сил: урон удвоен, а атаковать он не может.",
                 "When the furnace overheats and vents steam, strike hard: double damage and it cannot attack."),
        guardian("goblin_chieftain", 230, 10, "forest_seal",
                 "Боевой барабан усиливает всех вокруг, бомбы оставляют яд, бычий рывок. В ярости крутится в бою.",
                 "War drum buffs allies, bombs leave poison, a bull charge. Enraged: spinning frenzy.",
                 "Заманите рывок в стену: вождь оглушён и получает намного больше урона.",
                 "Bait the charge into a wall: the stunned chief takes far more damage."),
        entry("amethyst_colossus", lang[f"entity.{NS}.amethyst_colossus"], M("colossus_core"), [
            text(f"§o{lang[f'boss.{NS}.amethyst_colossus.title']}§r\n\nЗдоровье: 760\n\nПробуждается Резонансной призмой на магнетите в центре арены.",
                 f"§o{lang[f'boss.{NS}.amethyst_colossus.title']}§r\n\nHealth: 760\n\nAwakened with a Resonant Prism on the lodestone in the arena.", icon=M("amethyst_colossus_spawn_egg")),
            text("§lКрасная руна§r на полу заполняется: когда она полная, туда ударит. Красная полоса — так же, но по линии.\n\n§lПрыжок§r и §lЗвездопад§r бьют в руны.\n§lГлыба§r: он кидает её в руну, осколки летят во все стороны.",
                 "A §lred rune§r on the floor fills up: when it is full, something hits there. A red lane works the same along a line.\n\n§lLeap§r and §lStarfall§r land on runes.\n§lBoulder§r: thrown at a rune, it bursts into shards.", title=("Атаки", "Attacks")),
            text("§lВолна§r по полу: перепрыгните, когда блоки вздыбятся рядом.\n§lВихрь§r тянет к себе и взрывается: бегите между рывками.\n§lКлетка§r: выбегайте через проход до удара в центре.",
                 "A §lwave§r through the floor: jump as the blocks heave next to you.\n§lVortex§r drags you in and bursts: run between the pulls.\n§lCage§r: leave through the gap before the middle is impaled.", title=("Уклонение", "Dodging")),
            text("Ниже половины: §lтаран§r (врежется в столп — оглушён), §lкруговой луч§r (встаньте вплотную или прыгайте) и §lкристальный лес§r: шахматка рун, стойте на пустых клетках.\n\nНиже четверти — безумие.",
                 "Below half: a §lcharge§r (stunned if it hits a pillar), a §lspinning beam§r (stand close or jump) and the §lcrystal forest§r: a chessboard of runes, stand on the empty squares.\n\nBelow a quarter: frenzy.", title=("Ярость", "Rage")),
            text("На половине здоровья Колосс поднимает четыре аметистовых столпа. Пока они стоят, он лечится и почти не получает урона.\n\n§lРазбейте столпы киркой!",
                 "At half health it raises four amethyst pillars. While they stand it heals and takes little damage.\n\n§lMine the pillars!", title=("Столпы", "Pillars")),
            shelf(("Добыча", "Drops"), [M("colossus_core"), M("crystal_shard"), M("colossus_heart"), M("amethyst_greatsword"), V("diamond"), V("trial_key")],
                  "Ядра выпадают всегда, сердце и двуручник — не всегда. Ключ открывает хранилище арены.", "Cores always drop; heart and greatsword only sometimes. The key opens the arena vault."),
        ]),
    ])

    # ------------------------------------------------------------------ equipment (generated from loot tables and tooltips)
    def walk(o, items, tables):
        if isinstance(o, dict):
            if o.get("type") == "minecraft:item" and "name" in o:
                items.add(o["name"])
            if o.get("type") == "minecraft:loot_table" and isinstance(o.get("value"), str):
                tables.add(o["value"].split(":")[1])
            for v in o.values():
                walk(v, items, tables)
        elif isinstance(o, list):
            for v in o:
                walk(v, items, tables)

    def contents(table):
        items, tables = set(), set()
        walk(load(f"{DATA}/loot_table/{table}.json"), items, tables)
        for t in tables:
            items |= contents(t)
        return items

    places = [
        (("Обсерватория", "Observatory"), ["chests/abandoned_observatory", "vault/observatory"]),
        (("Некрополь", "Necropolis"), ["chests/forgotten_crypt", "vault/crypt"]),
        (("Кузня", "Flame Forge"), ["chests/flame_forge", "vault/flame_forge"]),
        (("Святилище корней и деревни зверолюдей", "Root Sanctum and beastfolk villages"), ["chests/forest_shrine"]),
        (("Хранилище Святилища корней", "Root Sanctum vault"), ["vault/forest_shrine"]),
        (("Арена Колосса", "Colossus arena"), ["chests/boss_arena", "vault/boss_crystal"]),
        (("Находки в чудесах мира", "Wonders of the world"), ["chests/wonder_small", "chests/wonder_crystal"]),
    ] + [((lang[f"entity.{NS}.{m}"], lang[f"entity.{NS}.{m}"]), [f"entities/{m}"])
         for m in ("star_warden", "forgotten_king", "forge_keeper", "goblin_chieftain", "amethyst_colossus", "crystal_crawler", "magma_salamander")]
    found = [(T(*n), set().union(*(contents(t) for t in ts))) for n, ts in places]
    sold = {"wolf_fang_charm", "beastfolk_cloak", "forest_hunter_bow", "crystal_shard"}
    recipes = {load(p)["result"]["id"]: os.path.basename(p)[:-5] for p in sorted(glob.glob(f"{DATA}/recipe/*.json"))}

    def item_entry(i):
        lines = []
        for kind, style in (("flavor", "§o§8"), ("ability", "§1"), ("drawback", "§4")):
            n = 0
            while f"item.{NS}.{i}.{kind}{n}" in lang:
                lines.append(style + lang[f"item.{NS}.{i}.{kind}{n}"] + "§r")
                n += 1
        where = [n for n, s in found if M(i) in s]
        if i in sold:
            where.append(T("Торговцы-зверолюди", "Beastfolk traders"))
        if M(i) in recipes:
            where.append(T("Крафт (см. дальше)", "Crafting (next page)"))
        pages = [{"t": "text", "icon": M(i), "text": "\n".join(lines)}]
        if where:
            pages.append({"t": "text", "title": T("Где взять", "How to get"), "text": "\n".join("• " + w for w in where)})
        if M(i) in recipes:
            pages.append(recipe(recipes[M(i)]))
        return entry(i, item_name(i), M(i), pages)

    weapons = category("weapons", ("Оружие и инструменты", "Weapons and tools"), M("star_blade"),
                       ("Клинки, топоры, лук и кирки.", "Blades, axes, a bow and pickaxes."), [item_entry(i) for i in (
        "star_blade", "forgotten_king_blade", "flame_blade", "jade_katana", "amethyst_greatsword", "tyrant_axe", "reaper_scythe",
        "shadow_dagger", "pack_leader_fang", "forest_hunter_bow", "meteor_pickaxe", "deep_pickaxe")])

    set_page = text("Полный комплект брони Колосса даёт Сопротивление. Когда вас ранят, он иногда отвечает залпом из трёх самонаводящихся осколков.",
                    "The full Colossus set grants Resistance. When you are hurt it sometimes answers with three homing shards.",
                    title=("Сила комплекта", "Set bonus"))
    armour_ids = ["colossus_helmet", "colossus_chestplate", "colossus_leggings", "colossus_boots", "constellation_helm",
                  "forgotten_king_crown", "volcano_helm", "ronin_mask", "polar_night_chestplate", "smith_apron", "beastfolk_cloak",
                  "elder_bark_chestplate", "sandstrider_leggings", "falling_star_boots", "tracker_boots", "yeti_fur_boots"]
    armour_entries = [item_entry(i) for i in armour_ids]
    for e in armour_entries[:4]:
        e["pages"].append(set_page)
    armour = category("armour", ("Броня", "Armour"), M("colossus_chestplate"),
                      ("Редкие доспехи и сила комплекта Колосса.", "Rare armour and the Colossus set."), armour_entries)

    relics = category("relics", ("Реликвии", "Relics"), M("starfall_staff"),
                      ("Предметы с силой по ПКМ и талисманы для второй руки.", "Right-click powers and off-hand charms."), [item_entry(i) for i in (
        "starfall_staff", "kings_sigil", "tyrant_core", "treant_seed", "colossus_heart", "yeti_fang", "queen_stinger", "bog_eye",
        "pumpkin_lantern", "astronomer_pendant", "crypt_heart", "obsidian_aegis", "great_tree_seed", "wolf_fang_charm")])

    # ------------------------------------------------------------------ nature and craft
    craft = category("craft", ("Ремесло и природа", "Craft and nature"), V("brewing_stand"),
                     ("Материалы, блоки, растения, святилища и зелья.", "Materials, blocks, plants, shrines and potions."), [
        entry("materials", ("Материалы", "Materials"), M("crystal_shard"), [
            shelf(("Материалы", "Materials"), [M("crystal_shard"), M("salamander_scale"), M("colossus_core")],
                  "Осколки — с кристальных ползунов, чешуя — с саламандр, ядра — с Колосса.", "Shards from crawlers, scales from salamanders, cores from the Colossus."),
        ]),
        entry("shrine", ("Древнее святилище", "Ancient Shrine"), M("ancient_shrine"), [
            text("Стоит в каменных кругах, друидских рощах и морозных святилищах.\n\nКоснитесь его пустой рукой и получите случайное благословение. Потом святилище засыпает и просыпается не сразу.",
                 "Found in stone circles, druid groves and frost shrines.\n\nTouch it with an empty hand for a random blessing. It then sleeps and wakes later.", icon=M("ancient_shrine")),
            shelf(("Подношения", "Offerings"), [V("gold_ingot"), V("emerald"), M("crystal_shard")],
                  "С подношением благословение сильнее и дольше, а святилище дарит подарок.", "An offering makes the blessing stronger and longer, with a gift."),
        ]),
        entry("potions", ("Зелья", "Potions"), "potion:" + M("salamander"), [
            shelf(("Кристальная кожа", "Crystal Skin"), ["potion:" + V("awkward"), M("crystal_shard"), "potion:" + M("crystal_skin")],
                  "Неловкое зелье + кристальный осколок. Сопротивление на 3 минуты. Редстоун продлевает.", "Awkward potion + crystal shard. Resistance for 3 minutes. Redstone extends it."),
            shelf(("Саламандра", "Salamander"), ["potion:" + V("awkward"), M("salamander_scale"), "potion:" + M("salamander")],
                  "Неловкое зелье + чешуя саламандры. Огнестойкость 3 минуты и сила 1,5 минуты. Редстоун продлевает.", "Awkward potion + salamander scale. Fire resistance 3 min, strength 1.5 min. Redstone extends it."),
        ]),
        entry("plants", ("Растения", "Plants"), M("glow_cap"), [
            shelf(("Светящиеся растения", "Glowing plants"), [M("crystal_sprout"), M("glow_cap"), M("ember_bloom"), M("frost_lily")],
                  "Все они светятся. Светогриб и угольный цвет покупают зверолюди.", "All of them glow. The beastfolk buy glow caps and ember blooms."),
            recipe("glowing_moss"),
        ]),
        entry("stone", ("Камень и кирпич", "Stone and bricks"), M("jade_bricks"), [
            shelf(("Новые блоки", "New blocks"), [M("volcanic_rock"), M("volcanic_bricks"), M("ash_block"), M("jade_stone"), M("jade_bricks"), M("glowing_moss")],
                  "Кирпич можно делать и на камнерезе.", "Bricks can also be cut on a stonecutter."),
            recipe("volcanic_bricks"),
            recipe("jade_bricks"),
        ]),
        entry("lantern", ("Кристальный фонарь", "Crystal lantern"), V("soul_lantern"), [recipe("amethyst_lantern")]),
    ])

    return {
        "title": T("Лексикон Возрождения", "Lexicon of Rebirth"),
        "welcome": T("Всё о новом Верхнем мире: земли, народы, чудовища и сокровища.",
                     "All about the reborn Overworld: its lands, people, monsters and treasures."),
        "ui": {"back": T("Назад", "Back"), "home": T("Содержание", "Contents"), "prev": T("Предыдущая страница", "Previous page"),
               "next": T("Следующая страница", "Next page"), "mark": T("Поставить закладку", "Add bookmark"),
               "unmark": T("Убрать закладку", "Remove bookmark")},
        "categories": [start, biomes, folk, animals, mobs, dungeons, bosses, weapons, armour, relics, craft],
    }


def run():
    texture()
    names()
    for code in ("ru_ru", "en_us"):
        save(f"{ASSETS}/lexicon/{code}.json", build(code))
    print("lexicon: ok")


if __name__ == "__main__":
    run()
