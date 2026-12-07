"""Item / armour textures made the vanilla way: take the vanilla texture of the same kind of item
(a sword for swords, boots for boots...) and repaint its material with a new colour ramp, keeping
vanilla's pixel structure, shading and stick handle."""
import os
from PIL import Image
from models import shade, hexc
from icons import jappa

VT = "/home/claude/va/mca/assets/minecraft/textures"
STICK = {(40, 30, 11), (73, 54, 21), (104, 78, 30), (137, 103, 39)}

TEMPLATE = {
    "sword": "diamond_sword", "greatsword": "netherite_sword", "dagger": "iron_sword", "katana": "iron_sword",
    "axe": "diamond_axe", "big_axe": "diamond_axe", "pickaxe": "diamond_pickaxe", "scythe": "diamond_hoe",
    "bow": "bow", "staff": "breeze_rod", "helmet": "diamond_helmet", "crown": "golden_helmet", "mask": "iron_helmet",
    "chestplate": "diamond_chestplate", "leggings": "diamond_leggings", "boots": "diamond_boots",
    "orb": "heart_of_the_sea", "eye": "ender_eye", "crystal": "amethyst_shard", "scale": "armadillo_scute",
}
LEATHER = {"chestplate": "leather_chestplate", "boots": "leather_boots"}


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def ramp(base, n, lo=-0.55, hi=0.45):
    base = jappa(hexc(base) if isinstance(base, str) else base)
    return [shade(base, lo + (hi - lo) * i / max(1, n - 1)) for i in range(n)]


def repaint(img, base, region=None, keep_stick=True):
    """Rank-map every material pixel's luminance onto a ramp of `base` (optionally only in `region`)."""
    px = img.load()
    pts = [(x, y) for y in range(img.height) for x in range(img.width)
           if px[x, y][3] and not (keep_stick and px[x, y][:3] in STICK) and (region is None or region(x, y))]
    levels = sorted({round(lum(px[p])) for p in pts})
    if not levels: return
    r = ramp(base, len(levels))
    idx = {l: i for i, l in enumerate(levels)}
    for p in pts:
        px[p] = r[idx[round(lum(px[p]))]] + (px[p][3],)


def sword_guard(x, y):
    return (x <= 5 and y >= 6) or (y >= 10 and x <= 8)


def item(shape, pal, path, leather=False):
    name = LEATHER.get(shape) if leather and shape in LEATHER else TEMPLATE.get(shape)
    if not name: return False
    img = Image.open(f"{VT}/item/{name}.png").convert("RGBA")
    main = pal.get("blade") or pal.get("gem")
    if shape in ("sword", "greatsword", "dagger", "katana"):
        repaint(img, pal.get("guard") or main, sword_guard)
        repaint(img, main, lambda x, y: not sword_guard(x, y))
    elif shape in ("staff",):
        repaint(img, pal.get("grip") if pal.get("grip") not in (None, "#2a2a4a") else "#4a3a5a")
        p = img.load()
        for x, y in ((12, 1), (13, 1), (12, 2), (13, 2), (14, 2), (13, 3)):
            if 0 <= x < 16: p[x, y] = ramp(pal.get("gem", "#b37bff"), 3)[1 + (x + y) % 2] + (255,)
    else:
        repaint(img, main)
    if pal.get("gem") and shape in ("helmet", "chestplate", "crown", "leggings"):
        p = img.load()
        spot = {"helmet": (7, 4), "chestplate": (7, 6), "crown": (7, 6), "leggings": (7, 2)}[shape]
        if p[spot][3]: p[spot] = ramp(pal["gem"], 3)[2] + (255,)
    img.save(path)
    return True


def armor_layer(piece, base, trim, path, leather=False):
    layer = "humanoid_leggings" if piece == "LEGGINGS" else "humanoid"
    img = Image.open(f"{VT}/entity/equipment/{layer}/{'leather' if leather else 'diamond'}.png").convert("RGBA")
    repaint(img, base, keep_stick=False)
    img.save(path)
    return layer


def egg(primary, secondary, path, template="zombie_spawn_egg"):
    img = Image.open(f"{VT}/item/{template}.png").convert("RGBA")
    px = img.load()
    pts = [(x, y) for y in range(16) for x in range(16) if px[x, y][3]]
    cols = [px[p][:3] for p in pts]
    a, b = cols[0], max(cols, key=lambda c: sum((u - v) ** 2 for u, v in zip(c, cols[0])))
    for _ in range(8):
        ga = [c for c in cols if sum((u - v) ** 2 for u, v in zip(c, a)) <= sum((u - v) ** 2 for u, v in zip(c, b))]
        gb = [c for c in cols if c not in ga]
        if not gb: break
        a = tuple(sum(c[i] for c in ga) / len(ga) for i in range(3)); b = tuple(sum(c[i] for c in gb) / len(gb) for i in range(3))
    big = set(ga) if len(ga) >= len(gb) else set(gb)
    prim = {p for p in pts if px[p][:3] in big}
    repaint(img, primary, lambda x, y: (x, y) in prim, keep_stick=False)
    repaint(img, secondary, lambda x, y: (x, y) not in prim, keep_stick=False)
    img.save(path)
