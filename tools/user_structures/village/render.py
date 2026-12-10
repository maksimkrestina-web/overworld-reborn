"""Quick isometric / slice previews of a template (for checking the build without Minecraft)."""
import math, hashlib
from PIL import Image, ImageDraw

COL = [("budding", (176, 120, 232)), ("amethyst_block", (150, 100, 205)), ("amethyst_cluster", (190, 130, 255)), ("amethyst_bud", (175, 120, 240)),
       ("calcite", (225, 225, 220)), ("smooth_basalt", (60, 60, 66)), ("purple_stained", (150, 90, 200)), ("tinted", (60, 40, 80)),
       ("light_blue", (150, 200, 235)), ("glass", (185, 225, 240)), ("sea_lantern", (210, 240, 235)), ("lantern", (255, 200, 90)),
       ("froglight", (240, 225, 170)), ("shroomlight", (255, 170, 70)), ("end_rod", (245, 245, 255)), ("candle", (210, 170, 240)),
       ("oxidized", (70, 170, 150)), ("weathered", (90, 160, 120)), ("exposed", (170, 130, 100)), ("copper", (190, 110, 70)),
       ("water", (50, 90, 220)), ("moss", (90, 130, 50)), ("grass", (95, 150, 60)), ("fern", (80, 130, 60)), ("vine", (70, 120, 40)),
       ("quartz", (235, 230, 220)), ("lapis", (40, 70, 170)), ("red_terracotta", (150, 70, 60)), ("red_carpet", (170, 30, 30)), ("red_bed", (170, 30, 30)),
       ("bookshelf", (150, 110, 70)), ("spruce", (105, 80, 50)), ("planks", (140, 105, 65)), ("deepslate", (75, 75, 85)), ("blackstone", (45, 40, 50)),
       ("obsidian", (30, 20, 50)), ("andesite", (135, 135, 135)), ("mossy", (100, 125, 90)), ("cobble", (120, 120, 120)), ("cracked_stone", (118, 118, 118)),
       ("tuff", (116, 120, 106)), ("diorite", (196, 196, 198)), ("stone", (128, 128, 128)), ("gravel", (130, 125, 120)), ("dirt", (120, 85, 55)), ("iron_bars", (150, 150, 150)), ("chain", (90, 90, 100)),
       ("cobweb", (235, 235, 235)), ("chest", (190, 130, 40)), ("barrel", (140, 100, 60)), ("vault", (60, 120, 140)), ("trial_spawner", (230, 50, 60)),
       ("lodestone", (110, 110, 120)), ("enchanting", (150, 30, 80)), ("table", (160, 120, 80)), ("lectern", (150, 110, 70)), ("lightning", (200, 120, 80)),
       ("brewing", (160, 160, 160)), ("cauldron", (60, 60, 70)), ("crafting", (140, 100, 60))]


def colour(name, pos):
    for k, c in COL:
        if k in name:
            h = int(hashlib.md5(repr(pos).encode()).hexdigest()[:2], 16) / 255
            f = 0.9 + 0.2 * h
            return tuple(min(255, int(v * f)) for v in c)
    h = int(hashlib.md5(repr(pos).encode()).hexdigest()[:2], 16) / 255
    return tuple(int(v * (0.9 + 0.2 * h)) for v in (150, 150, 150))


def iso(t, path, keep=lambda x, y, z: True, scale=7, bg=(24, 26, 34), view=0):
    blocks = {p: b.name[10:] for p, b in t.b.items() if b.name != "minecraft:air" and keep(*p)}
    sx, sy, sz = t.size
    a, b, c = scale, scale / 2, scale
    # view rotation: 0 = from SE, 1 = from SW, 2 = from NW, 3 = from NE
    def rot(x, z):
        if view == 0: return x, z
        if view == 1: return z, sx - 1 - x
        if view == 2: return sx - 1 - x, sz - 1 - z
        return sz - 1 - z, x
    R = {rot(*(p[0], p[2])) + (p[1],): n for p, n in blocks.items()}
    R = {(x, y, z): n for (x, z, y), n in R.items()}
    W = int((sx + sz) * a) + 20; Hh = int((sx + sz) * b + sy * c) + 20
    img = Image.new("RGB", (W, Hh), bg); d = ImageDraw.Draw(img)
    ox, oy = sz * a + 10, sy * c + 10
    P = lambda x, y, z: (ox + (x - z) * a, oy + (x + z) * b - y * c)
    for (x, y, z), n in sorted(R.items(), key=lambda q: (q[0][0] + q[0][2], q[0][1])):
        col = colour(n, (x, y, z))
        if "bud" in n or "cluster" in n:
            sz_ = 0.3 if "small" in n else 0.45 if "medium" in n else 0.6 if "large" in n else 0.75
            x0, z0 = x + 0.5 - sz_ / 2, z + 0.5 - sz_ / 2
            x1, z1, y1 = x0 + sz_, z0 + sz_, y + sz_ * 1.2
            d.polygon([P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], fill=col)
            d.polygon([P(x0, y, z1), P(x1, y, z1), P(x1, y1, z1), P(x0, y1, z1)], fill=tuple(int(v * 0.6) for v in col))
            d.polygon([P(x1, y, z0), P(x1, y, z1), P(x1, y1, z1), P(x1, y1, z0)], fill=tuple(int(v * 0.8) for v in col))
            continue
        if (x, y + 1, z) not in R:
            d.polygon([P(x, y + 1, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)], fill=col)
        if (x, y, z + 1) not in R:
            d.polygon([P(x, y, z + 1), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)], fill=tuple(int(v * 0.6) for v in col))
        if (x + 1, y, z) not in R:
            d.polygon([P(x + 1, y, z), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x + 1, y + 1, z)], fill=tuple(int(v * 0.8) for v in col))
    img.save(path)
    return img


def section(t, path, axis, at, scale=14, ylo=0, yhi=None, depth=0):
    """Vertical slice: axis 'x' (looking along x, plane x=at) or 'z'."""
    sx, sy, sz = t.size
    yhi = yhi or sy
    n = sz if axis == "x" else sx
    img = Image.new("RGB", (n * scale, (yhi - ylo) * scale), (24, 26, 34)); d = ImageDraw.Draw(img)
    for y in range(ylo, yhi):
        for u in range(n):
            blk = None
            for k in range(depth + 1):
                p = (at + k, y, u) if axis == "x" else (u, y, at + k)
                bb = t.b.get(p)
                if bb and bb.name != "minecraft:air": blk = (bb, p); break
            if blk:
                col = colour(blk[0].name[10:], blk[1])
                x0, y0 = u * scale, (yhi - 1 - y) * scale
                d.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=col)
    img.save(path)


def plan(t, path, y, scale=14, below=0):
    sx, sy, sz = t.size
    img = Image.new("RGB", (sx * scale, sz * scale), (24, 26, 34)); d = ImageDraw.Draw(img)
    for x in range(sx):
        for z in range(sz):
            blk = None
            for yy in range(y, y - below - 1, -1):
                bb = t.b.get((x, yy, z))
                if bb and bb.name != "minecraft:air": blk = (bb, (x, yy, z)); break
            if blk:
                col = colour(blk[0].name[10:], blk[1])
                d.rectangle([x * scale, z * scale, x * scale + scale - 1, z * scale + scale - 1], fill=col)
    img.save(path)
