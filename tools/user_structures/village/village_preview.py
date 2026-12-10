"""Preview helpers for the village pieces (isometric views without the tiny plants that would hide the buildings)."""
import sys, copy
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render, observatory as O

VCOL = [("moss_carpet", (86, 128, 44)), ("jigsaw", (235, 60, 210)), ("stripped_spruce", (128, 102, 62)), ("spruce_log", (72, 52, 30)), ("spruce_planks", (118, 88, 54)),
        ("dark_oak_log", (58, 40, 20)), ("dark_oak", (68, 44, 22)), ("stripped_oak", (172, 142, 92)), ("oak_log", (108, 84, 50)), ("oak_planks", (162, 132, 82)),
        ("birch", (205, 190, 135)), ("mud_brick", (146, 110, 92)), ("packed_mud", (142, 107, 80)), ("hay_block", (205, 175, 35)),
        ("grass_block", (84, 142, 52)), ("podzol", (96, 70, 34)), ("coarse_dirt", (112, 80, 52)), ("dirt_path", (152, 126, 72)),
        ("farmland", (92, 58, 34)), ("moss_block", (72, 120, 34)), ("mossy_cobblestone", (96, 126, 96)), ("mossy_stone_brick", (104, 130, 98)),
        ("stone_brick", (122, 122, 122)), ("oak_leaves", (44, 108, 40)), ("azalea_leaves", (78, 128, 52)), ("flowering_azalea", (120, 130, 80)), ("leaves", (46, 110, 42)),
        ("wheat", (206, 184, 60)), ("carrots", (230, 130, 30)), ("potatoes", (190, 170, 80)), ("beetroots", (160, 50, 70)), ("pumpkin", (214, 132, 30)), ("melon", (120, 170, 60)),
        ("campfire", (245, 135, 30)), ("bell", (240, 200, 60)), ("beehive", (210, 170, 70)), ("bee_nest", (210, 170, 70)), ("furnace", (112, 112, 112)), ("smoker", (120, 100, 90)),
        ("blast_furnace", (100, 100, 110)), ("anvil", (60, 60, 64)), ("grindstone", (150, 150, 150)), ("loom", (190, 160, 110)), ("composter", (110, 80, 50)),
        ("green_carpet", (80, 120, 40)), ("brown_carpet", (120, 80, 40)), ("red_carpet", (170, 40, 40)), ("white_carpet", (230, 230, 230)),
        ("carpet", (150, 150, 150)), ("bed", (170, 40, 40)), ("banner", (170, 60, 60)), ("white_wool", (230, 230, 230)), ("wool", (170, 170, 170)),
        ("composter", (110, 80, 50)), ("hopper", (80, 80, 80)), ("lectern", (160, 120, 80)), ("cartography", (160, 130, 90)), ("fletching", (190, 160, 100)),
        ("smithing", (60, 60, 70)), ("potted", (200, 100, 120)), ("ladder", (140, 100, 60)), ("trapdoor", (110, 80, 50)), ("pressure_plate", (130, 100, 60)),
        ("tall_grass", (90, 150, 60)), ("short_grass", (90, 150, 60)), ("podzol", (96, 70, 34)), ("sweet_berry", (70, 120, 50)), ("cobblestone", (118, 118, 118))]
render.COL = VCOL + render.COL

HIDE = ("jigsaw", "short_grass", "tall_grass", "fern", "leaf_litter", "dandelion", "poppy", "azure", "cornflower", "lily_of", "oxeye", "allium", "tulip",
        "potted", "sweet_berry")


def stripped(t, hide=HIDE):
    c = copy.copy(t)
    c.b = {p: b for p, b in t.b.items() if b.name != "minecraft:air" and not any(h in b.name for h in hide)}
    return c


def preview(t, path, scale=9, view=0, hide=HIDE):
    c = stripped(t, hide)
    return render.iso(c, path, scale=scale, view=view)


def plan(t, path, scale=12):
    c = stripped(t)
    y = max(y for (_, y, _) in c.b)
    return render.plan(c, path, y, scale=scale, below=y)


def sheet(t, path, scale=16, cut=None):
    """Two outside views + (optionally) a roofless cutaway from above, side by side."""
    from PIL import Image
    c = stripped(t)
    imgs = [render.iso(c, "/tmp/_s0.png", scale=scale, view=0), render.iso(c, "/tmp/_s1.png", scale=scale, view=3)]
    if cut is not None:
        c2 = copy.copy(c); c2.b = {p: b for p, b in c.b.items() if p[1] <= cut}
        imgs.append(render.iso(c2, "/tmp/_s2.png", scale=scale, view=0))
    W = sum(i.width for i in imgs); H = max(i.height for i in imgs)
    im = Image.new("RGB", (W, H), (24, 26, 34)); x = 0
    for i in imgs: im.paste(i, (x, 0)); x += i.width
    im.save(path)
    return im


def sheet(t, path, scale=16, cut=None):
    """Two outside views + (optionally) a roofless cutaway, side by side."""
    from PIL import Image
    c = stripped(t)
    imgs = [render.iso(c, "/tmp/_s0.png", scale=scale, view=0), render.iso(c, "/tmp/_s1.png", scale=scale, view=3)]
    if cut is not None:
        c2 = copy.copy(c); c2.b = {p: b for p, b in c.b.items() if p[1] <= cut}
        imgs.append(render.iso(c2, "/tmp/_s2.png", scale=scale, view=0))
    W = sum(i.width for i in imgs); H = max(i.height for i in imgs)
    im = Image.new("RGB", (W, H), (24, 26, 34)); x = 0
    for i in imgs: im.paste(i, (x, 0)); x += i.width
    im.save(path)
    return im


def elev(t, path, side="south", scale=20, ymin=3, cut=None):
    """Flat elevation looking at the house from `side` (south = street side)."""
    from PIL import Image, ImageDraw
    c = stripped(t)
    sx, sy, sz = t.size
    n = sx if side in ("south", "north") else sz
    img = Image.new("RGB", (n * scale, (sy - ymin) * scale), (60, 70, 90)); d = ImageDraw.Draw(img)
    for y in range(ymin, sy):
        for u in range(n):
            depth = range(sz - 1, -1, -1) if side == "south" else range(sz) if side == "north" else None
            found = None
            if side in ("south", "north"):
                for i, z in enumerate(depth):
                    b = c.b.get((u, y, z))
                    if b is not None and (cut is None or y <= cut): found = (b, (u, y, z), i); break
            else:
                rng_x = range(sx - 1, -1, -1) if side == "east" else range(sx)
                for i, x in enumerate(rng_x):
                    b = c.b.get((x, y, u))
                    if b is not None and (cut is None or y <= cut): found = (b, (x, y, u), i); break
            if found:
                col = render.colour(found[0].name[10:], found[1])
                f = max(0.55, 1 - found[2] * 0.02)
                col = tuple(int(v * f) for v in col)
                x0, y0 = u * scale, (sy - 1 - y) * scale
                d.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=col)
    img.save(path)
    return img
