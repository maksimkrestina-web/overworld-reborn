"""Mod blocks: biome stones, bricks and glowing plants. Textures are 16x16 in vanilla style:
stones re-ramp a vanilla texture's light structure onto a new palette, bricks are laid out procedurally,
plants are hand-drawn pixel sprites."""
import json, os, random
from PIL import Image

from paths import VANILLA_TEXTURES
VB = os.path.join(VANILLA_TEXTURES, "block")

BLOCKS = [
    dict(id="volcanic_rock", kind="cube", tool="pickaxe", hard=1.8, sound="BASALT", color="COLOR_BLACK", ru="Вулканическая порода", en="Volcanic Rock"),
    dict(id="volcanic_bricks", kind="cube", tool="pickaxe", hard=2.0, sound="NETHER_BRICKS", color="COLOR_BLACK", ru="Вулканический кирпич", en="Volcanic Bricks"),
    dict(id="ash_block", kind="cube", tool="shovel", hard=0.6, sound="SAND", color="COLOR_GRAY", ru="Вулканический пепел", en="Volcanic Ash"),
    dict(id="glowing_moss", kind="cube", tool="hoe", hard=0.2, sound="MOSS", color="COLOR_CYAN", light=7, ru="Светящийся мох", en="Glowing Moss"),
    dict(id="jade_stone", kind="cube", tool="pickaxe", hard=1.5, sound="STONE", color="COLOR_GREEN", ru="Нефритовый камень", en="Jade Stone"),
    dict(id="jade_bricks", kind="cube", tool="pickaxe", hard=1.8, sound="STONE", color="COLOR_GREEN", ru="Нефритовый кирпич", en="Jade Bricks"),
    dict(id="ancient_shrine", kind="shrine", tool="pickaxe", hard=4.0, sound="DEEPSLATE_BRICKS", color="COLOR_CYAN",
         ru="Древнее святилище", en="Ancient Shrine"),
    dict(id="crystal_sprout", kind="plant", sound="AMETHYST_CLUSTER", color="COLOR_PURPLE", light=5, ru="Кристальный росток", en="Crystal Sprout"),
    dict(id="glow_cap", kind="plant", sound="FUNGUS", color="COLOR_LIGHT_BLUE", light=10, ru="Светогриб", en="Glow Cap"),
    dict(id="ember_bloom", kind="plant", sound="GRASS", color="COLOR_ORANGE", light=7, ru="Угольный цвет", en="Ember Bloom"),
    dict(id="frost_lily", kind="plant", sound="GRASS", color="SNOW", light=3, ru="Морозная лилия", en="Frost Lily"),
]


def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def remap(base, ramp, seed=0):
    """Rank-map the luminance of a vanilla texture onto a dark->light ramp (keeps vanilla's pixel structure)."""
    im = Image.open(f"{VB}/{base}.png").convert("RGBA")
    px = [(x, y) for y in range(16) for x in range(16)]
    lum = {p: sum(im.getpixel(p)[:3]) for p in px}
    order = sorted(px, key=lambda p: (lum[p], (p[0] * 7 + p[1] * 13 + seed) % 5))
    out = Image.new("RGBA", (16, 16))
    for i, p in enumerate(order):
        out.putpixel(p, hx(ramp[min(len(ramp) - 1, i * len(ramp) // len(order))]))
    return out, order


def bricks(ramp, mortar, seed):
    """Vanilla-like brick course: 4 rows of 8px bricks, offset every other row, shaded top-left lit."""
    rng = random.Random(seed)
    out = Image.new("RGBA", (16, 16), hx(mortar))
    for row in range(4):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for b in range(-1, 3):
            x0 = b * 8 + off
            base = rng.randint(1, len(ramp) - 2)
            for y in range(y0, y0 + 3):
                for x in range(x0, x0 + 7):
                    if not 0 <= x < 16: continue
                    k = base + rng.choice((0, 0, 0, -1, 1))
                    if y == y0 or x == x0: k += 1
                    if y == y0 + 2 or x == x0 + 6: k -= 1
                    out.putpixel((x, y), hx(ramp[max(0, min(len(ramp) - 1, k))]))
    return out


SPRITES = {
    "crystal_sprout": ("""
................
................
.......E........
......EeE.......
......Ee....E...
..E...Ee...EeE..
.EeE..Ee...Ee...
..Ee.EEe..Eee...
..Eee.Ee..Ee....
...Ee.Ee.Ee.....
...EeeEeeEe.....
....EeEeEe......
.....eEeE.......
......gGg.......
.....gGgGg......
................""", {"E": "#d8a8ff", "e": "#8a5ad0", "g": "#4a6a3a", "G": "#5a8a40"}),
    "glow_cap": ("""
................
................
................
....LLLL........
...LcCcCL.......
..LcCcCcCL..LL..
..LLLLLLLL.LcCL.
....sSs...LLLLL.
....sSs.....sS..
....sSs.....sS..
.LL.sSs.....sS..
LcCLsSs.....sS..
LLLLsSs.....sS..
..sSsSs..g..sS..
..sS.Ss.gGg.sS..
................""", {"L": "#2a8aa8", "c": "#7ae8ff", "C": "#c8fbff", "s": "#a8b8b0", "S": "#d0dcd4", "g": "#2a5a3a", "G": "#3a7a4a"}),
    "ember_bloom": ("""
................
................
......R.R.......
.....RoRoR......
....RoYYYoR.....
.....oYWYo......
....RoYYYoR.....
.....RoRoR......
......RgR.......
.......g........
...ll..g..ll....
....ll.g.ll.....
.....llgll......
.......g........
......ggg.......
................""", {"R": "#b8301a", "o": "#ff6a1a", "Y": "#ffb030", "W": "#fff0a0", "g": "#3a3a2a", "l": "#5a4a30"}),
    "frost_lily": ("""
................
................
.......W........
......WbW.......
...W..WbW..W....
..WbW.WbW.WbW...
...WbWbbbWbW....
....WbBcBbW.....
.....WbbbW......
......WgW.......
.......g........
...tt..g........
....tt.g..tt....
.....ttg.tt.....
......tgt.......
................""", {"W": "#f0faff", "b": "#a8d8ff", "B": "#7ab8f0", "c": "#ffffff", "g": "#4a7a6a", "t": "#6a9a8a"}),
}


def sprite(name):
    rows, pal = SPRITES[name]
    rows = [r for r in rows.strip("\n").split("\n")]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, r in enumerate(rows[:16]):
        for x, ch in enumerate(r[:16]):
            if ch in pal: im.putpixel((x, y), hx(pal[ch]))
    return im


def textures():
    T = {}
    v, order = remap("blackstone", ["#1a1618", "#241e20", "#2e2628", "#3a3032", "#4a3c3a", "#5a4840"], 1)
    for p in order[:6]: v.putpixel(p, hx("#ff6a1a") if (p[0] + p[1]) % 2 else hx("#c8401a"))   # magma seams in the cracks
    T["volcanic_rock"] = v
    T["volcanic_bricks"] = bricks(["#1e1a1c", "#2a2224", "#382c2c", "#46363a", "#58443e"], "#120e10", 3)
    T["ash_block"] = remap("sand", ["#4e4a48", "#5e5a56", "#6e6a66", "#7e7a74", "#8e8a84", "#a09a92"], 2)[0]
    g, order = remap("moss_block", ["#163a30", "#1e5040", "#28664e", "#327a5a", "#3e9068"], 3)
    for p in order[-7:]: g.putpixel(p, hx("#9affd8"))                                         # glowing specks
    T["glowing_moss"] = g
    T["jade_stone"] = remap("calcite", ["#1a4a38", "#22604a", "#2c7656", "#3a8e68", "#4ea87e", "#76c89c"], 4)[0]
    T["jade_bricks"] = bricks(["#1e5440", "#286a50", "#348060", "#449874", "#5cb48a"], "#123a2c", 5)
    for b in BLOCKS:
        if b["kind"] == "plant": T[b["id"]] = sprite(b["id"])
    T.update(shrine_textures())
    return T


def shrine_textures():
    """Mossy carved pedestal; the top holds a rune that glows while the shrine is charged."""
    side, _ = remap("stone_bricks", ["#2a2e34", "#3c424a", "#525a62", "#6a727a", "#868e94"], 7)
    rng = random.Random(9)
    for x in range(16):                                   # moss creeping down from the top
        for y in range(rng.randint(1, 4)):
            side.putpixel((x, y), hx("#4a7a34" if (x + y) % 3 else "#5e9440"))
    for y in range(6, 12):                                # carved rune channel
        side.putpixel((7, y), hx("#1a1e24")); side.putpixel((8, y), hx("#1a1e24"))
    for x in (5, 6, 9, 10): side.putpixel((x, 8), hx("#1a1e24"))
    top_off = Image.new("RGBA", (16, 16), hx("#3c424a"))
    base, _ = remap("stone_bricks", ["#2e3238", "#40464e", "#565e66", "#6e767e", "#8a9298"], 11)
    top_off = base.copy()
    top_on = base.copy()
    rune = [(7, 2), (8, 2), (7, 3), (8, 3), (7, 4), (8, 4), (5, 5), (6, 5), (9, 5), (10, 5), (4, 6), (11, 6), (4, 7), (11, 7),
            (5, 8), (10, 8), (6, 9), (7, 9), (8, 9), (9, 9), (7, 10), (8, 10), (7, 11), (8, 11), (6, 12), (9, 12), (5, 13), (10, 13)]
    for (x, y) in rune:
        top_off.putpixel((x, y), hx("#1e2228"))
        top_on.putpixel((x, y), hx("#8ffcff") if (x + y) % 2 else hx("#4ae0f0"))
    for x in range(16):
        for y in (0, 15):
            for im in (top_on, top_off): im.putpixel((x, y), hx("#262a30"))
    for y in range(16):
        for x in (0, 15):
            for im in (top_on, top_off): im.putpixel((x, y), hx("#262a30"))
    return {"ancient_shrine_side": side, "ancient_shrine_top": top_on, "ancient_shrine_top_off": top_off,
            "ancient_shrine_bottom": base}


SOUND = lambda s: f"SoundType.{s}"


def java():
    lines = []
    for b in BLOCKS:
        c = b["id"].upper()
        light = f".lightLevel(s -> {b['light']})" if b.get("light") else ""
        if b["kind"] == "shrine":
            props = (f"BlockBehaviour.Properties.of().mapColor(MapColor.{b['color']}).strength({b['hard']}f, 1200f)"
                     f".requiresCorrectToolForDrops().sound({SOUND(b['sound'])}).lightLevel(ShrineBlock::light)")
            lines.append(f'\tpublic static final Block {c} = register("{b["id"]}", ShrineBlock::new, {props});')
            continue
        if b["kind"] == "plant":
            props = (f"BlockBehaviour.Properties.of().mapColor(MapColor.{b['color']}).noCollision().instabreak()"
                     f".sound({SOUND(b['sound'])}){light}.pushReaction(PushReaction.DESTROY)")
            lines.append(f'\tpublic static final Block {c} = register("{b["id"]}", ModPlant::new, {props});')
        else:
            req = ".requiresCorrectToolForDrops()" if b["tool"] == "pickaxe" else ""
            props = (f"BlockBehaviour.Properties.of().mapColor(MapColor.{b['color']}).strength({b['hard']}f, {b['hard'] * 3}f)"
                     f"{req}.sound({SOUND(b['sound'])}){light}")
            lines.append(f'\tpublic static final Block {c} = register("{b["id"]}", Block::new, {props});')
    return "\n".join(lines)


def generate(L, ASSETS, RES, JAVA):
    os.makedirs(f"{ASSETS}/textures/block", exist_ok=True)
    for d in ("blockstates", "models/block", "models/item", "items"):
        os.makedirs(f"{ASSETS}/{d}", exist_ok=True)
    w = lambda p, o: json.dump(o, open(p, "w"), indent=1)
    for bid, im in textures().items():
        im.save(f"{ASSETS}/textures/block/{bid}.png")
    for b in BLOCKS:
        bid = b["id"]
        L(f"block.overworld_reborn.{bid}", b["ru"], b["en"])
        w(f"{ASSETS}/blockstates/{bid}.json", {"variants": {"": {"model": f"overworld_reborn:block/{bid}"}}})
        if b["kind"] == "shrine":
            for tag, top in (("", "ancient_shrine_top"), ("_off", "ancient_shrine_top_off")):
                w(f"{ASSETS}/models/block/{bid}{tag}.json", {"parent": "minecraft:block/cube_bottom_top", "textures": {
                    "top": f"overworld_reborn:block/{top}", "bottom": "overworld_reborn:block/ancient_shrine_bottom",
                    "side": "overworld_reborn:block/ancient_shrine_side"}})
            w(f"{ASSETS}/blockstates/{bid}.json", {"variants": {"charged=true": {"model": f"overworld_reborn:block/{bid}"},
                                                              "charged=false": {"model": f"overworld_reborn:block/{bid}_off"}}})
            w(f"{ASSETS}/items/{bid}.json", {"model": {"type": "minecraft:model", "model": f"overworld_reborn:block/{bid}"}})
            continue
        if b["kind"] == "plant":
            w(f"{ASSETS}/models/block/{bid}.json", {"parent": "minecraft:block/cross", "textures": {"cross": f"overworld_reborn:block/{bid}"}})
            w(f"{ASSETS}/models/item/{bid}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"overworld_reborn:block/{bid}"}})
            w(f"{ASSETS}/items/{bid}.json", {"model": {"type": "minecraft:model", "model": f"overworld_reborn:item/{bid}"}})
        else:
            w(f"{ASSETS}/models/block/{bid}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"overworld_reborn:block/{bid}"}})
            w(f"{ASSETS}/items/{bid}.json", {"model": {"type": "minecraft:model", "model": f"overworld_reborn:block/{bid}"}})
    code = JAVA_TEMPLATE.replace("%BLOCKS%", java())
    open(f"{JAVA}/registry/ModBlocks.java", "w").write(code)
    client = "\n".join(f"\t\tBlockRenderLayerMap.putBlock(ModBlocks.{b['id'].upper()}, ChunkSectionLayer.CUTOUT);" for b in BLOCKS if b["kind"] == "plant")
    return client


def data(put, FILES):
    """Data-pack side (called from worldgen, which owns the data folder)."""
    tools = {}
    for b in BLOCKS:
        bid = b["id"]
        put(f"data/overworld_reborn/loot_table/blocks/{bid}.json", {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": f"overworld_reborn:{bid}"}], "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
        if b["kind"] in ("cube", "shrine"): tools.setdefault(b["tool"], []).append(f"overworld_reborn:{bid}")
    for tool, vals in tools.items():
        path = f"data/minecraft/tags/block/mineable/{tool}.json"
        old = FILES.get(path, {"replace": False, "values": []})
        old["values"] = old["values"] + vals
        put(path, old)
    for out, inp in (("volcanic_bricks", "volcanic_rock"), ("jade_bricks", "jade_stone")):
        put(f"data/overworld_reborn/recipe/{out}.json", {"type": "minecraft:crafting_shaped", "category": "building", "pattern": ["SS", "SS"],
                                                     "key": {"S": f"overworld_reborn:{inp}"}, "result": {"id": f"overworld_reborn:{out}", "count": 4}})
        put(f"data/overworld_reborn/recipe/{out}_stonecutting.json", {"type": "minecraft:stonecutting", "ingredient": f"overworld_reborn:{inp}",
                                                                  "result": {"id": f"overworld_reborn:{out}", "count": 1}})
    put("data/overworld_reborn/recipe/glowing_moss.json", {"type": "minecraft:crafting_shapeless", "category": "building",
                                                       "ingredients": ["minecraft:moss_block", "overworld_reborn:glow_cap"],
                                                       "result": {"id": "overworld_reborn:glowing_moss", "count": 1}})


JAVA_TEMPLATE = '''package com.overworldreborn.registry;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.block.ModPlant;
import com.overworldreborn.block.ShrineBlock;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;

/** Generated by tools/blocks.py */
public final class ModBlocks {
	private ModBlocks() {
	}

	public static final List<Item> ITEMS = new ArrayList<>();

	private static Block register(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties props) {
		ResourceKey<Block> key = ResourceKey.create(Registries.BLOCK, OverworldReborn.id(name));
		Block block = Registry.register(BuiltInRegistries.BLOCK, key, factory.apply(props.setId(key)));
		ResourceKey<Item> itemKey = ResourceKey.create(Registries.ITEM, OverworldReborn.id(name));
		Item item = Registry.register(BuiltInRegistries.ITEM, itemKey, new BlockItem(block, new Item.Properties().setId(itemKey).useBlockDescriptionPrefix()));
		ITEMS.add(item);
		return block;
	}

%BLOCKS%

	public static void init() {
	}
}
'''
