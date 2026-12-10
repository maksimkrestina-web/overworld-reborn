#!/usr/bin/env python3
"""Abandoned Star Observatory, overgrown with amethyst -- structure template generator.

Writes data/overworld_reborn/structure/abandoned_observatory/tower.nbt (DataVersion 4671 = Minecraft 1.21.11).
Self-contained: only needs Python 3 + nbtio.py next to it.  Everything else the mod already has
(template pool, processor list, loot tables, trial spawner configs, star_warden boss) is reused unchanged.

Usage:  python3 observatory.py [out.nbt]
"""
import math, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbtio
from nbtio import NList, Tag, COMPOUND, INT

NS = "overworld_reborn"
LOOT = f"{NS}:chests/abandoned_observatory"
VAULT_LOOT = f"{NS}:vault/observatory"
DATA_VERSION = 4671

# ----------------------------------------------------------------------------- geometry constants
W = 45                       # footprint (x and z)
C = 22                       # centre column
U = 12                       # depth of the underground part == y of the courtyard floor
G0 = U
F1, F2, TOP = G0 + 7, G0 + 14, G0 + 21
H = 56


# ----------------------------------------------------------------------------- blocks
class Blk:
    __slots__ = ("name", "props", "nbt")

    def __init__(self, name, props=None, nbt=None):
        self.name, self.props, self.nbt = name, props or {}, nbt

    def key(self):
        return (self.name, tuple(sorted(self.props.items())))


def st(name, **props):
    return Blk("minecraft:" + name, {k: (str(v).lower() if isinstance(v, bool) else str(v)) for k, v in props.items()})


AIR = st("air")
DIRV = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}
D6 = dict(DIRV, up=(0, 1, 0), down=(0, -1, 0))
OPP = {"north": "south", "south": "north", "west": "east", "east": "west", "up": "down", "down": "up"}
VDIR = {(v[0], v[2]): k for k, v in DIRV.items()}
RING8 = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]


def stairs(mat, facing, half="bottom", shape="straight"):
    return st(mat + "_stairs", facing=facing, half=half, shape=shape, waterlogged=False)


def slab(mat, typ="bottom"):
    return st(mat + "_slab", type=typ, waterlogged=False)


def wallb(mat): return st(mat + "_wall", up=True, north="none", east="none", south="none", west="none", waterlogged=False)
def pane(mat="glass"): return st(mat + "_pane", north=False, east=False, south=False, west=False, waterlogged=False)
def bars(): return st("iron_bars", north=False, east=False, south=False, west=False, waterlogged=False)
def lantern(hanging=False, soul=False): return st("soul_lantern" if soul else "lantern", hanging=hanging, waterlogged=False)
def chain(): return st("iron_chain", axis="y", waterlogged=False)
def rod(): return st("end_rod", facing="up")
def log_axis(name, axis): return st(name, axis=axis)


CLUSTER = {"small": "small_amethyst_bud", "medium": "medium_amethyst_bud", "large": "large_amethyst_bud", "full": "amethyst_cluster"}


def cluster(kind, facing, water=False):
    return st(CLUSTER[kind], facing=facing, waterlogged=water)


def candle(n=2, lit=True, colour=None):
    return st((colour + "_" if colour else "") + "candle", candles=n, lit=lit, waterlogged=False)


def with_nbt(b, nbt):
    return Blk(b.name, dict(b.props), nbt)


def chest(facing, loot=LOOT):
    b = st("chest", facing=facing, type="single", waterlogged=False)
    return with_nbt(b, {"id": "minecraft:chest", "LootTable": loot})


def barrel(loot=LOOT, facing="up"):
    return with_nbt(st("barrel", facing=facing, open=False), {"id": "minecraft:barrel", "LootTable": loot})


def trial_spawner(cfg):
    b = st("trial_spawner", ominous=False, trial_spawner_state="waiting_for_players")
    return with_nbt(b, {"id": "minecraft:trial_spawner", "normal_config": f"{NS}:{cfg}", "ominous_config": f"{NS}:{cfg}"})


def vault(facing, loot=None):
    b = st("vault", facing=facing, ominous=False, vault_state="inactive")
    return with_nbt(b, {"id": "minecraft:vault", "config": {
        "loot_table": loot or VAULT_LOOT, "key_item": {"id": "minecraft:trial_key", "count": 1}}})


def P(*opts):
    """Weighted palette: P((block_or_name, weight), ...) -> callable(rng)."""
    items = [(st(o) if isinstance(o, str) else o, w) for o, w in opts]
    total = sum(w for _, w in items)

    def pick(rng):
        r = rng.random() * total
        for b, w in items:
            r -= w
            if r <= 0: return b
        return items[-1][0]
    return pick


def outward(dx, dz):
    if abs(dx) >= abs(dz): return "east" if dx > 0 else "west"
    return "south" if dz > 0 else "north"


# ----------------------------------------------------------------------------- noise
_lat = {}


def _lattice(ix, iy, iz, seed):
    k = (ix, iy, iz, seed)
    v = _lat.get(k)
    if v is None:
        h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        h ^= h >> 16
        v = _lat[k] = h / 0xFFFFFFFF
    return v


def vnoise(x, y, z, seed=0):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    def l(a, b, c): return _lattice(ix + a, iy + b, iz + c, seed)
    x00 = l(0, 0, 0) * (1 - fx) + l(1, 0, 0) * fx; x10 = l(0, 1, 0) * (1 - fx) + l(1, 1, 0) * fx
    x01 = l(0, 0, 1) * (1 - fx) + l(1, 0, 1) * fx; x11 = l(0, 1, 1) * (1 - fx) + l(1, 1, 1) * fx
    return (x00 * (1 - fy) + x10 * fy) * (1 - fz) + (x01 * (1 - fy) + x11 * fy) * fz


# ----------------------------------------------------------------------------- template
class T:
    def __init__(self, sx, sy, sz, seed, ground=None):
        self.ground = G0 if ground is None else ground
        self.size = (sx, sy, sz)
        self.b = {}
        self.rng = random.Random(seed)
        self.clear = set()            # cells that must stay free of crystals (stairs, doorways, ...)

    def inb(self, x, y, z):
        return 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]

    def p(self, x, y, z, b, only_empty=False):
        x, y, z = int(x), int(y), int(z)
        if not self.inb(x, y, z): return
        if only_empty and (x, y, z) in self.b: return
        if callable(b): b = b(self.rng)
        elif isinstance(b, str): b = st(b)
        self.b[(x, y, z)] = b

    def box(self, x0, y0, z0, x1, y1, z1, b, only_empty=False):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.p(x, y, z, b, only_empty)

    def n(self, x, y, z):
        b = self.b.get((x, y, z))
        return b.name[10:] if b else None

    def air(self, x0, y0, z0, x1, y1, z1): self.box(x0, y0, z0, x1, y1, z1, AIR)

    def free(self, x, y, z, *, strict=False):
        """Air-like cell for crystal growth purposes."""
        if not self.inb(x, y, z): return False
        n = self.n(x, y, z)
        if n is None: return (not strict) and y > self.ground     # untouched cell above the ground = open sky
        return n == "air"

    def keep(self, x, y, z, h=3):
        for k in range(h): self.clear.add((x, y + k, z))

    def to_nbt(self):
        pal, idx, blocks = [], {}, []
        for (x, y, z), b in sorted(self.b.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            k = b.key()
            if k not in idx:
                idx[k] = len(pal)
                e = {"Name": b.name}
                if b.props: e["Properties"] = dict(b.props)
                pal.append(e)
            ent = {"pos": NList(INT, [Tag(INT, x), Tag(INT, y), Tag(INT, z)]), "state": Tag(INT, idx[k])}
            if b.nbt: ent["nbt"] = b.nbt
            blocks.append(ent)
        return {"DataVersion": Tag(INT, DATA_VERSION),
                "size": NList(INT, [Tag(INT, s) for s in self.size]),
                "palette": NList(COMPOUND, pal), "blocks": NList(COMPOUND, blocks), "entities": NList(COMPOUND, [])}


# ----------------------------------------------------------------------------- crystal growth field
SEEDS = []        # (x, y, z, radius, strength)


def infest(x, y, z):
    n = vnoise(x / 3.3, y / 3.3, z / 3.3, 11)
    scale = 0.6 + 0.8 * n
    s = 0.04
    for (sx, sy, sz, r, k) in SEEDS:
        d = math.sqrt((x - sx) ** 2 + (y - sy) ** 2 + (z - sz) ** 2) / scale
        if d < r: s = max(s, k * (1 - d / r) ** 0.7)
    return min(1.0, s)


NOT_FULL = ("stairs", "slab", "wall", "pane", "bars", "carpet", "lantern", "chain", "rod", "candle", "cluster", "bud", "door",
            "chest", "barrel", "water", "air", "table", "bed", "fence", "vine", "cobweb", "grass", "fern", "lichen", "stand",
            "cauldron", "lectern", "spawner", "vault", "glass", "lily", "trapdoor", "ladder", "froglight", "end_rod", "lodestone_")
REPLACEABLE = ("stone_bricks", "cobblestone", "polished_andesite", "andesite", "deepslate_bricks", "deepslate_tiles", "polished_deepslate",
               "cut_copper", "moss_block", "polished_blackstone", "smooth_quartz", "chiseled_stone_bricks", "stone", "gravel")


def is_host(n): return n is not None and not any(k in n for k in NOT_FULL)
def is_replaceable(n): return n is not None and any(n.endswith(k) for k in REPLACEABLE) and "slab" not in n and "stairs" not in n


def pick_kind(rng, s, d):
    w = {"small": 3.0, "medium": 3.0, "large": 1.5 + 2 * s, "full": 0.8 + 2.6 * s}
    if d == "up": w["full"] *= 0.8
    tot = sum(w.values()); r = rng.random() * tot
    for k, v in w.items():
        r -= v
        if r <= 0: return k
    return "small"


def overgrow(t, density=1.0):
    """Turn masonry into amethyst/budding amethyst/calcite and grow clusters on every exposed face, driven by SEEDS."""
    rng = t.rng
    for (x, y, z), blk in list(t.b.items()):
        n = blk.name[10:]
        if not is_host(n): continue
        s = infest(x, y, z)
        if s < 0.12: continue
        exp = []
        for d, (dx, dy, dz) in D6.items():
            c = (x + dx, y + dy, z + dz)
            if t.free(*c) and c not in t.clear: exp.append((d, c))
        if not exp: continue
        if is_replaceable(n) and s > 0.45 and rng.random() < min(0.7, (s - 0.4) * 1.1):
            r = rng.random()
            t.p(x, y, z, st("budding_amethyst") if (r < 0.22 and s > 0.5) else st("calcite") if r > 0.93 else st("amethyst_block"))
            n = t.n(x, y, z)
        if n in ("amethyst_block", "budding_amethyst", "calcite") or is_host(n):
            for d, c in exp:
                if rng.random() < s * 0.30 * density:
                    t.p(c[0], c[1], c[2], cluster(pick_kind(rng, s, d), d))


def spire(t, base, direction, length, r0, *, cells_only=False, budding=0.12, skip_clear=True):
    """Tapered crystal prism from `base` along `direction`; returns the set of cells it filled."""
    rng = t.rng
    bx, by, bz = base
    n = math.sqrt(sum(v * v for v in direction)); ux, uy, uz = (v / n for v in direction)
    cells = set()
    steps = max(2, int(length * 2.2))
    for i in range(steps + 1):
        s = i * length / steps
        cx, cy, cz = bx + ux * s, by + uy * s, bz + uz * s
        r = r0 * (1 - s / length) ** 0.85 + 0.45
        R = int(math.ceil(r))
        for ix in range(int(cx) - R, int(cx) + R + 1):
            for iy in range(int(cy) - R, int(cy) + R + 1):
                for iz in range(int(cz) - R, int(cz) + R + 1):
                    # slightly squared cross-section reads as faceted crystal
                    q = ((abs(ix + .5 - cx) ** 3 + abs(iy + .5 - cy) ** 3 + abs(iz + .5 - cz) ** 3) ** (1 / 3))
                    if q <= r: cells.add((ix, iy, iz))
    if skip_clear: cells = {c for c in cells if c not in t.clear}
    cells = {c for c in cells if t.inb(*c) and (t.n(*c) in (None, 'air') or is_host(t.n(*c)) or 'glass' in t.n(*c)) and t.n(*c) not in ('chest', 'barrel', 'lodestone', 'bookshelf', 'chiseled_bookshelf', 'enchanting_table')}
    for (x, y, z) in cells:
        t.p(x, y, z, st("budding_amethyst") if rng.random() < budding else st("amethyst_block"))
    if cells_only: return cells
    for (x, y, z) in cells:
        for d, (dx, dy, dz) in D6.items():
            c = (x + dx, y + dy, z + dz)
            if c in cells or c in t.clear or not t.free(*c): continue
            if rng.random() < 0.25: t.p(c[0], c[1], c[2], cluster(pick_kind(rng, 0.8, d), d))
    return cells


# ============================================================================= BUILD
def build():
    t = T(W, H, W, 20261209)
    rng = t.rng
    SB = P(("stone_bricks", 7), ("mossy_stone_bricks", 2), ("cracked_stone_bricks", 2))
    PAVE = P(("stone_bricks", 5), ("mossy_stone_bricks", 3), ("cobblestone", 1), ("moss_block", 2), ("gravel", 1), ("andesite", 1),
             ("cracked_stone_bricks", 2))
    DS = P(("deepslate_tiles", 6), ("deepslate_bricks", 3), ("cracked_deepslate_tiles", 1), ("cracked_deepslate_bricks", 1))
    GLASS = P(("glass", 5), ("purple_stained_glass", 3), ("tinted_glass", 1), ("light_blue_stained_glass", 1))
    cells = []

    # --- crystal growth seeds -------------------------------------------------------------------------
    BA = math.radians(-48)                                    # breach direction (north-east)
    bxo, bzo = math.cos(BA), math.sin(BA)
    SEEDS.extend([
        (C + bxo * 6, F2 + 2, C + bzo * 6, 12, 1.0),           # the breach: heaviest growth
        (C, TOP + 5, C, 9, 0.75),                              # dome crown
        (C + 9, G0 + 1, C - 9, 8, 0.95),                       # foot of the tower, NE
        (C - 12, G0 + 1, C + 8, 5, 0.8), (C + 15, G0 + 1, C + 14, 5, 0.7), (C - 14, G0 + 1, C - 12, 5, 0.9),
        (C + 4, G0 + 1, C - 17, 5, 0.9), (C - 4, G0 + 1, C + 17, 4, 0.6),
        (C + 16, G0 + 2, C + 4, 5, 0.65),                      # stair-house
        (C - 3, F1 + 3, C - 3, 4, 0.8), (C + 3, F2 + 2, C + 3, 4, 0.65), (C - 3, G0 + 2, C - 3, 3, 0.7),
        (C, 9, C, 13, 1.0),                                    # planetarium: crown of the geode
        (C - 9, 3, C - 3, 5, 0.8), (C + 8, 3, C - 6, 5, 0.8), (C - 4, 3, C + 9, 5, 0.9),
        (C, 3, 5, 6, 0.95),                                    # treasury: crystal garden
    ])

    # --- 1. courtyard ----------------------------------------------------------------------------------
    for x in range(W):
        for z in range(W):
            dx, dz = x - C, z - C
            d = math.hypot(dx, dz)
            if d > 20.5: continue
            th = math.atan2(dz, dx)
            cells.append((x, z))
            ang = (math.degrees(th) + 360 + 22.5) % 45 - 22.5          # offset from nearest of 8 compass rays
            ray = abs(ang) * math.pi / 180 * d < 0.55 and d > 7.6
            if d <= 7.6:
                f = st("polished_andesite") if d > 6.6 else st("deepslate_tiles")
            elif d <= 8.4:
                f = st("polished_deepslate")
            elif d <= 9.4:
                f = st("waxed_weathered_cut_copper") if int(math.degrees(th) + 360) % 15 < 3 else st("polished_deepslate")
            elif ray and d < 19:
                f = st("polished_andesite") if round(th / (math.pi / 4)) % 2 == 0 else st("smooth_quartz")
            elif 13.6 < d <= 14.4:
                f = st("chiseled_stone_bricks") if int(math.degrees(th) + 360) % 30 < 5 else PAVE
            elif z > C and abs(dx) <= 1 and d < 20:
                f = st("polished_andesite")
            else:
                f = PAVE
            t.p(x, G0, z, f)
            for y in range(G0 + 1, G0 + 7): t.p(x, y, z, AIR)
            for y in range(G0 - 5, G0):
                t.p(x, y, z, P(("stone", 4), ("cobblestone", 2), ("dirt", 1)), only_empty=True)

    # moss / weeds on the paving
    for _ in range(90):
        x, z = rng.randint(2, W - 3), rng.randint(2, W - 3)
        if 9.5 < math.hypot(x - C, z - C) < 19.5 and t.n(x, G0, z) in ("moss_block", "stone_bricks", "mossy_stone_bricks", "cobblestone", "cracked_stone_bricks"):
            t.p(x, G0 + 1, z, rng.choice([st("moss_carpet"), st("moss_carpet"), st("short_grass"), st("fern")]))

    # --- 2. ruined outer wall, gatehouse, corner turrets -------------------------------------------------
    for (x, z) in cells:
        dx, dz = x - C, z - C
        d = math.hypot(dx, dz); th = math.atan2(dz, dx)
        if 19.4 < d <= 20.5:
            if dz > 0 and abs(dx) <= 3: continue                                   # gate opening
            h = 1 + int(1.6 * (1 + math.sin(th * 5 + 1.3)) + rng.random() * 1.6)
            if rng.random() < 0.07: h = max(1, h - 3)
            for y in range(G0 + 1, G0 + 1 + h): t.p(x, y, z, SB)
            if h >= 3 and rng.random() < 0.75: t.p(x, G0 + 1 + h, z, wallb("stone_brick"))
    gz = C + 20
    for gx0 in (C - 4, C + 2):                                                       # gate piers 3x3, 9 high
        for gx in range(gx0, gx0 + 3):
            for dz in (-1, 0, 1):
                for y in range(G0 + 1, G0 + 10):
                    rim = gx in (gx0, gx0 + 2) or dz in (-1, 1)
                    t.p(gx, y, gz + dz, (st("chiseled_stone_bricks") if y in (G0 + 1, G0 + 5, G0 + 9) else SB) if rim else SB)
    for gx in range(C - 1, C + 2):                                                   # lintel + arch
        for dz in (-1, 0, 1):
            t.p(gx, G0 + 6, gz + dz, st("stone_bricks"))
            t.p(gx, G0 + 7, gz + dz, slab("stone_brick"))
    t.p(C - 1, G0 + 5, gz, stairs("stone_brick", "east", "top")); t.p(C + 1, G0 + 5, gz, stairs("stone_brick", "west", "top"))
    t.p(C, G0 + 5, gz, st("chiseled_stone_bricks"))
    t.p(C, G0 + 4, gz - 1, lantern(True))
    for gx in range(C - 3, C + 4):
        t.p(gx, G0, gz, st("polished_andesite") if abs(gx - C) <= 1 else PAVE)
    for y in range(G0 + 1, G0 + 5):                                                  # gate clearance
        for gx in range(C - 1, C + 2):
            for dz in (-1, 0, 1): t.p(gx, y, gz + dz, AIR); t.keep(gx, y, gz + dz, 1)
    # corner turrets with a chest each (NW and SE are intact enough to hold loot)
    for (tx, tz, hgt, chest_face) in ((C - 14, C - 14, 8, "south"), (C + 14, C + 14, 7, "north"), (C + 14, C - 14, 5, None), (C - 14, C + 14, 4, None)):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                rim = max(abs(dx), abs(dz)) == 2
                for y in range(G0 + 1, G0 + 1 + hgt):
                    if rim:
                        hole = (chest_face == "south" and dz == 2 and dx == 0 and y < G0 + 4) or (chest_face == "north" and dz == -2 and dx == 0 and y < G0 + 4)
                        if hole: t.p(tx + dx, y, tz + dz, AIR)
                        elif y < G0 + hgt - 1 or rng.random() < 0.55: t.p(tx + dx, y, tz + dz, st("chiseled_stone_bricks") if y == G0 + 1 else SB)
                    else:
                        t.p(tx + dx, y, tz + dz, AIR)
                t.p(tx + dx, G0, tz + dz, st("polished_deepslate") if not rim else SB)
        if chest_face:
            t.p(tx, G0 + 1, tz - (1 if chest_face == "south" else -1) * 1, chest("south" if chest_face == "south" else "north"))
            t.p(tx + 1, G0 + 1, tz, candle(3, True, "purple"))
            for k in range(2, 5):
                t.keep(tx, G0 + 1, tz + k if chest_face == "south" else tz - k, 3)
                t.keep(tx - 1, G0 + 1, tz + k if chest_face == "south" else tz - k, 3); t.keep(tx + 1, G0 + 1, tz + k if chest_face == "south" else tz - k, 3)
    # reflecting pool (west) with crystals growing out of the water, sundial (east)
    for x in range(C - 15, C - 9):
        for z in range(C - 3, C + 4):
            rim = x in (C - 15, C - 10) or z in (C - 3, C + 3)
            t.p(x, G0, z, st("polished_andesite") if rim else st("water", level=0))
            if not rim:
                t.p(x, G0 - 1, z, st("mossy_cobblestone"))
            elif (x + z) % 3 == 0: t.p(x, G0 + 1, z, slab("stone_brick"))
    t.p(C - 12, G0 - 1, C, st("sea_lantern"))
    for (x, z, k) in ((C - 13, C - 1, "medium"), (C - 12, C + 1, "full"), (C - 14, C + 1, "small"), (C - 11, C - 2, "large")):
        t.p(x, G0, z, st("amethyst_block"))
        t.p(x, G0 + 1, z, cluster(k, "up"))
    sx_, sz_ = C + 12, C - 9
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if dx * dx + dz * dz <= 5: t.p(sx_ + dx, G0, sz_ + dz, st("smooth_quartz") if (dx + dz) % 2 else st("chiseled_quartz_block"))
    t.p(sx_, G0 + 1, sz_, wallb("andesite")); t.p(sx_, G0 + 2, sz_, st("lightning_rod", facing="up", powered=False, waterlogged=False))
    # toppled brass telescope lying in the grass
    for i in range(9):
        x, z = C - 9 + i, C - 12 + (i // 3)
        t.p(x, G0 + 1, z, st("waxed_oxidized_cut_copper") if i % 4 else st("waxed_chiseled_copper"))
    t.p(C - 10, G0 + 1, C - 12, st("copper_grate")); t.p(C, G0 + 1, C - 10, st("tinted_glass"))
    # lantern posts and the broken colonnade
    for a in range(0, 360, 45):
        rad = math.radians(a + 22.5)
        x, z = C + int(round(15.5 * math.cos(rad))), C + int(round(15.5 * math.sin(rad)))
        if z > C + 10 and abs(x - C) < 5: continue
        if abs(x - (C + 16)) <= 5 and abs(z - (C + 4)) <= 5: continue
        if abs(x - (C - 12)) <= 4 and abs(z - C) <= 5: continue
        if t.n(x, G0 + 1, z) not in (None, "air", "moss_carpet", "short_grass", "fern"): continue
        t.p(x, G0 + 1, z, wallb("stone_brick")); t.p(x, G0 + 2, z, wallb("stone_brick")); t.p(x, G0 + 3, z, lantern(False))
    for k, z in enumerate(range(C + 10, C + 19, 3)):
        for xx in (C - 4, C + 4):
            h = 2 + (k + (xx > C)) % 4
            for y in range(G0 + 1, G0 + 1 + h):
                t.p(xx, y, z, st("quartz_pillar", axis="y") if y < G0 + h else st("chiseled_quartz_block"))

    # --- 3. tower shell -----------------------------------------------------------------------------------
    for x in range(C - 9, C + 10):
        for z in range(C - 9, C + 10):
            dx, dz = x - C, z - C
            d = math.hypot(dx, dz)
            for y in range(G0 + 1, TOP + 1):
                if 5.2 < d <= 6.5:
                    band = (y - G0) % 7 == 0
                    t.p(x, y, z, st("chiseled_stone_bricks") if band else SB)
                elif d <= 5.2:
                    t.p(x, y, z, AIR)
            if d <= 5.2:
                for fy in (F1, F2):
                    t.p(x, fy, z, st("spruce_planks"))
                t.p(x, TOP, z, st("polished_deepslate") if d > 3.6 else st("deepslate_tiles"))
            if 6.5 < d <= 7.6:                                         # plinth + string course
                t.p(x, G0 + 1, z, stairs("stone_brick", OPP[outward(dx, dz)]))
            if 6.5 < d <= 7.5 and rng.random() < 0.9:
                t.p(x, TOP, z, stairs("stone_brick", OPP[outward(dx, dz)], "top"))
            # interior floor medallion
            if d <= 5.2:
                if d <= 1.5: t.p(x, G0, z, st("chiseled_stone_bricks"))
                elif int(round(math.degrees(math.atan2(dz, dx)) + 360)) % 45 < 6 and d > 2.4: t.p(x, G0, z, st("amethyst_block"))
                else: t.p(x, G0, z, st("polished_deepslate") if int(d) % 2 else st("deepslate_tiles"))

    for x in range(C - 9, C + 10):                                     # balcony railing on the cornice
        for z in range(C - 9, C + 10):
            d = math.hypot(x - C, z - C)
            if 7.0 < d <= 7.55 and rng.random() < 0.75 and t.n(x, TOP, z) and "stairs" in t.n(x, TOP, z):
                t.p(x, TOP + 1, z, wallb("stone_brick"))
    for k in range(8):                                                 # buttresses (ruined, uneven)
        rad = math.radians(22.5 + 45 * k)
        bx, bz = C + int(round(7.1 * math.cos(rad))), C + int(round(7.1 * math.sin(rad)))
        f_ = outward(bx - C, bz - C)
        hgt = 8 + (k * 5) % 7
        for y in range(G0 + 2, G0 + hgt): t.p(bx, y, bz, SB)
        t.p(bx, G0 + hgt, bz, stairs("stone_brick", OPP[f_]))
        ox, oz = bx + DIRV[f_][0], bz + DIRV[f_][2]
        for y in range(G0 + 2, G0 + hgt - 4): t.p(ox, y, oz, SB)
        t.p(ox, G0 + hgt - 4, oz, stairs("stone_brick", OPP[f_]))

    for fy in (G0, F1, F2):                                            # windows: 8 per level, stained-glass panes
        for k in range(8):
            a = math.radians(45 * k)
            for dd in (5.6, 6.0):
                x, z = C + int(round(dd * math.cos(a))), C + int(round(dd * math.sin(a)))
                if fy == G0 and k == 2: continue                       # south = door
                for y in (fy + 3, fy + 4):
                    t.p(x, y, z, st(rng.choice(["glass_pane", "purple_stained_glass_pane", "glass_pane", "light_blue_stained_glass_pane"])))
    for y in range(G0 + 1, G0 + 4):                                    # entrance
        for x in (C - 1, C, C + 1):
            for z in (C + 5, C + 6, C + 7): t.p(x, y, z, AIR)
    for x in (C - 1, C, C + 1):
        for z in (C + 5, C + 6): t.keep(x, G0 + 1, z, 3)
    t.p(C, G0 + 4, C + 6, st("chiseled_stone_bricks")); t.p(C - 1, G0 + 4, C + 6, stairs("stone_brick", "east", "top"))
    t.p(C + 1, G0 + 4, C + 6, stairs("stone_brick", "west", "top"))
    t.p(C - 1, G0 + 4, C + 5, stairs("stone_brick", "east", "top")); t.p(C + 1, G0 + 4, C + 5, stairs("stone_brick", "west", "top"))

    # --- dome ----------------------------------------------------------------------------------------------
    for x in range(C - 8, C + 9):
        for z in range(C - 8, C + 9):
            dx, dz = x - C, z - C
            d = math.hypot(dx, dz); th = math.atan2(dz, dx)
            rib = abs(((math.degrees(th) + 360) % 22.5) - 11.25) > 11.25 - 0.5 / max(d, 1) * 57.3 * 0.9
            for y in range(TOP + 1, TOP + 12):
                r = math.sqrt(d * d + ((y - TOP) * 1.05) ** 2)
                if 5.3 < r <= 6.5:
                    ring = y in (TOP + 1, TOP + 4)
                    if rib or ring:
                        t.p(x, y, z, st("waxed_oxidized_cut_copper") if y > TOP + 4 else st("waxed_weathered_cut_copper"))
                    else:
                        t.p(x, y, z, GLASS)
                elif r <= 5.3:
                    t.p(x, y, z, AIR)

    # observation slit (north) + telescope
    for y in range(TOP + 3, TOP + 12):
        for x in (C - 1, C, C + 1):
            for z in range(C - 8, C):
                if math.hypot(x - C, z - C) > 4.4 and t.n(x, y, z) not in (None, "air"): t.p(x, y, z, AIR)
    for i in range(8):                                                 # tube rising towards the slit
        t.p(C, TOP + 2 + i // 2, C - 1 - i, st("waxed_cut_copper") if i < 7 else st("tinted_glass"))
        if i in (2, 5): t.p(C, TOP + 2 + i // 2, C - 1 - i, st("waxed_chiseled_copper"))
    t.p(C, TOP + 1, C - 1, st("waxed_chiseled_copper")); t.p(C, TOP + 1, C - 2, st("waxed_chiseled_copper"))
    t.p(C, TOP + 1, C - 3, st("waxed_weathered_cut_copper"))

    # --- 4. spiral stair through every floor ------------------------------------------------------------------
    for y in range(G0 + 1, TOP + 1):
        t.p(C, y, C, st("polished_andesite") if (y - G0) % 7 else st("chiseled_stone_bricks"))
        for dx, dz in RING8: t.p(C + dx, y, C + dz, AIR)
    steps = {}
    for k in range(TOP - G0):
        y = G0 + 1 + k
        px, pz = RING8[k % 8]; nx, nz = RING8[(k + 1) % 8]
        t.p(C + px, y, C + pz, stairs("spruce", VDIR[(nx - px, nz - pz)]))
        steps[(C + px, y, C + pz)] = 1
        t.keep(C + px, y + 1, C + pz, 3)
    for fy in (F1, F2):
        for c in RING8:
            if not any(((C + c[0], yy, C + c[1]) in steps) for yy in (fy - 2, fy - 1, fy)):
                t.p(C + c[0], fy, C + c[1], st("spruce_planks"))
            else:
                for yy in range(fy - 2, fy + 3): t.clear.add((C + c[0], yy, C + c[1]))
    for c in RING8:                                                     # top landing
        if not any(((C + c[0], yy, C + c[1]) in steps) for yy in (TOP - 2, TOP - 1, TOP)):
            t.p(C + c[0], TOP, C + c[1], st("polished_deepslate"))
    t.p(C, TOP + 1, C, st("lodestone"))

    # --- 5. interiors --------------------------------------------------------------------------------------------
    wins = [math.radians(45 * k) for k in range(8)]

    def near_window(x, z):
        a = math.atan2(z - C, x - C)
        return any(abs(math.atan2(math.sin(a - w), math.cos(a - w))) < 0.30 for w in wins)

    # ground floor: library
    for x in range(C - 5, C + 6):
        for z in range(C - 5, C + 6):
            d = math.hypot(x - C, z - C)
            if 4.2 < d <= 5.2 and not near_window(x, z) and not (z > C + 3 and abs(x - C) <= 1) and rng.random() < 0.88:
                for y in (G0 + 1, G0 + 2): t.p(x, y, z, st("bookshelf"))
                t.p(x, G0 + 3, z, st("chiseled_bookshelf", facing=outward(C - x, C - z), **{f"slot_{i}_occupied": False for i in range(6)}))
    t.p(C - 4, G0 + 1, C, chest("east"))
    t.p(C + 4, G0 + 1, C, st("cartography_table"))
    t.p(C, G0 + 1, C - 4, st("lectern", facing="south", has_book=False, powered=False))
    t.p(C + 3, G0 + 1, C - 3, st("red_carpet")); t.p(C - 3, G0 + 1, C + 3, st("red_carpet")); t.p(C + 3, G0 + 1, C + 2, st("red_carpet"))
    for (x, z) in ((C + 3, C + 3), (C - 3, C - 3)):
        t.p(x, F1 - 1, z, chain()); t.p(x, F1 - 2, z, chain()); t.p(x, F1 - 3, z, lantern(True))
    # floor 1: star hall with the guardian spawner
    for (x, z) in ((C - 3, C - 1), (C + 2, C - 3), (C + 3, C + 2), (C - 2, C + 3), (C, C - 4), (C - 4, C + 1), (C + 4, C - 1)):
        t.p(x, F1, z, st("sea_lantern"))
    t.p(C + 4, F1 + 1, C + 1, trial_spawner("star_guardians"))
    t.p(C - 3, F1 + 1, C - 2, st("enchanting_table"))
    t.p(C - 4, F1 + 1, C + 1, barrel())
    t.p(C + 3, F1 + 1, C + 3, chest("north"))
    t.p(C - 2, F1 + 1, C + 4, st("lectern", facing="north", has_book=False, powered=False))
    t.p(C, F2 - 1, C + 4, chain()); t.p(C, F2 - 2, C + 4, chain()); t.p(C, F2 - 3, C + 4, lantern(True, True))
    # floor 2: astronomer's quarters
    t.p(C - 4, F2 + 1, C - 1, st("red_bed", facing="north", part="head", occupied=False))
    t.p(C - 4, F2 + 1, C, st("red_bed", facing="north", part="foot", occupied=False))
    t.p(C + 4, F2 + 1, C - 1, st("brewing_stand", has_bottle_0=False, has_bottle_1=False, has_bottle_2=False))
    t.p(C + 4, F2 + 1, C, st("cauldron")); t.p(C + 4, F2 + 1, C + 1, st("crafting_table"))
    t.p(C - 3, F2 + 1, C + 3, chest("north"))
    t.p(C + 3, F2 + 1, C + 3, st("cartography_table"))
    t.p(C, F2 + 1, C - 4, st("lectern", facing="south", has_book=False, powered=False))
    for (x, y, z) in ((C - 4, F2 + 5, C + 2), (C + 4, F2 + 6, C - 2), (C - 2, F2 + 6, C - 4)): t.p(x, y, z, st("cobweb"))
    t.p(C + 2, TOP - 1, C - 3, chain()); t.p(C + 2, TOP - 2, C - 3, lantern(True))
    # dome room
    t.p(C + 3, TOP + 1, C + 2, chest("west"))
    t.p(C - 3, TOP + 1, C - 2, st("cartography_table"))
    t.p(C - 3, TOP + 1, C + 3, candle(3, True, "purple"))
    t.p(C, TOP + 5, C + 2, st("waxed_weathered_cut_copper")); t.p(C, TOP + 4, C + 2, chain()); t.p(C, TOP + 3, C + 2, chain()); t.p(C, TOP + 2, C + 2, lantern(True, True))

    return t, cells, SB, DS, GLASS


# ============================================================================= underground
def underground(t, DS):
    rng = t.rng

    def inside(x, y, z):
        if y < 1: return False
        d = math.hypot(x - C, z - C)
        if y <= 4: return d <= 10.6
        return d * d + ((y - 4) * 2.1) ** 2 <= 10.6 ** 2

    box = [(x, y, z) for x in range(C - 14, C + 15) for z in range(C - 14, C + 15) for y in range(0, U)]
    inner = {p for p in box if inside(*p)}
    def nb(p): return [(p[0] + d[0], p[1] + d[1], p[2] + d[2]) for d in D6.values()]
    L1 = {q for p in inner for q in nb(p) if q not in inner and q[1] >= 0}
    L2 = {q for p in L1 for q in nb(p) if q not in inner and q not in L1 and q[1] >= 0}
    for p in inner: t.p(*p, AIR)
    for p in L1 | L2: t.p(p[0], p[1], p[2], DS if p[1] > 0 else st("polished_blackstone"))
    t.inside = inside

    # --- star-map floor
    CONST = [[(-7, -3), (-5, -5), (-2, -6), (0, -8)], [(3, 4), (5, 2), (7, 3), (8, 0), (6, -2)],
             [(-4, 3), (-6, 5), (-3, 7), (-1, 5)], [(2, -3), (4, -5), (6, -6)]]
    for x in range(C - 11, C + 12):
        for z in range(C - 11, C + 12):
            d = math.hypot(x - C, z - C)
            if d > 10.6: continue
            ang = int(math.degrees(math.atan2(z - C, x - C)) + 360)
            if 9.0 < d <= 10.6:
                f = st("waxed_chiseled_copper") if ang % 30 < 4 else st("waxed_cut_copper")
            elif d <= 3.6:
                if d <= 1.6: f = st("chiseled_deepslate")
                elif 2.8 < d <= 3.6: f = st("waxed_cut_copper")
                elif ang % 45 < 8: f = st("amethyst_block")
                else: f = st("polished_deepslate")
            else:
                f = st("polished_blackstone") if (x + z) % 7 else st("polished_blackstone_bricks")
            t.p(x, 0, z, f)
    for poly in CONST:
        for (a, b) in zip(poly, poly[1:]):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
            for i in range(n):
                x = C + round(a[0] + (b[0] - a[0]) * i / max(1, n - 1)); z = C + round(a[1] + (b[1] - a[1]) * i / max(1, n - 1))
                if math.hypot(x - C, z - C) > 3.7: t.p(x, 0, z, st("amethyst_block"))
        for (a0, b0) in poly:
            if math.hypot(a0, b0) > 3.7: t.p(C + a0, 0, C + b0, st("pearlescent_froglight", axis="y"))
    for _ in range(40):
        x, z = C + rng.randint(-9, 9), C + rng.randint(-9, 9)
        if 3.9 < math.hypot(x - C, z - C) < 8.8 and t.n(x, 0, z) in ("polished_blackstone", "polished_blackstone_bricks"):
            t.p(x, 0, z, st("sea_lantern"))
    # --- boss spawner on the dais, crying obsidian at its corners
    t.p(C, 1, C, trial_spawner("star_warden"))
    for (dx, dz) in ((2, 2), (-2, 2), (2, -2), (-2, -2)):
        t.p(C + dx, 1, C + dz, st("crying_obsidian"))
        t.p(C + dx, 2, C + dz, candle(3, True, "purple"))
    # --- armillary sphere hanging in the dome (centre y=7, R=2.8)
    cy, R_ = 7, 2.8
    ring_mat = [st("waxed_oxidized_cut_copper"), st("waxed_weathered_cut_copper"), st("waxed_cut_copper"), st("waxed_oxidized_cut_copper")]
    c45, s45 = math.cos(math.pi / 4), math.sin(math.pi / 4)
    for dx in range(-4, 5):
        for dy in range(-4, 5):
            for dz in range(-4, 5):
                x, y, z = C + dx, cy + dy, C + dz
                if not inside(x, y, z) and y < 10: pass
                hits = []
                if abs(dy) < 0.6 and abs(math.hypot(dx, dz) - R_) < 0.6: hits.append(0)
                if abs(dz) < 0.6 and abs(math.hypot(dx, dy) - R_) < 0.6: hits.append(1)
                if abs(dx) < 0.6 and abs(math.hypot(dz, dy) - R_) < 0.6: hits.append(2)
                u, w = dx * c45 + dz * s45, -dx * s45 + dz * c45
                if abs(w) < 0.6 and abs(math.hypot(u, dy) - R_) < 0.6: hits.append(3)
                if hits and (inside(x, y, z) or y == 10):
                    if inside(x, y, z): t.p(x, y, z, ring_mat[hits[0]])
    t.p(C, cy, C, st("sea_lantern"))
    for (dx, dy, dz) in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)): t.p(C + dx, cy + dy, C + dz, st("amethyst_block"))
    for (ang, blk, rr, dy) in ((20, "lapis_block", R_, 0), (140, "red_terracotta", R_, 0), (245, "raw_copper_block", R_, 0),
                               (330, "ochre_froglight", R_, 0)):
        px, pz = C + int(round(rr * math.cos(math.radians(ang)))), C + int(round(rr * math.sin(math.radians(ang))))
        t.p(px, cy + dy, pz, st(blk, axis="y") if "froglight" in blk else st(blk))
    # --- six pillars (cover for the fight), some broken
    for k in range(6):
        a = math.radians(30 + 60 * k)
        px, pz = C + int(round(7.4 * math.cos(a))), C + int(round(7.4 * math.sin(a)))
        h = (5, 3, 5, 4, 2, 5)[k]
        t.p(px, 0, pz, st("chiseled_deepslate"))
        for y in range(1, h + 1): t.p(px, y, pz, st("quartz_pillar", axis="y") if y < h or h < 5 else st("chiseled_quartz_block"))
        if h == 5: t.p(px, 6, pz, slab("smooth_quartz")) if t.inside(px, 6, pz) else None
        for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if k % 2 == 0: t.p(px + dx, 1, pz + dz, st("deepslate_brick_stairs", facing=OPP[outward(dx, dz)], half="bottom", shape="straight", waterlogged=False))
    # --- sea-lantern panels in the wall, end-rod stars on the ceiling
    for a in range(0, 360, 30):
        rad = math.radians(a + 15)
        x, z = C + int(round(10.9 * math.cos(rad))), C + int(round(10.9 * math.sin(rad)))
        t.p(x, 3, z, st("sea_lantern"))
    # --- crawler spawner and loot niches
    t.p(C - 5, 1, C - 5, trial_spawner("star_crawlers"))
    t.p(C - 10, 1, C + 1, chest("east")); t.p(C - 10, 1, C + 2, candle(2, True, "purple"))
    t.p(C - 6, 1, C + 8, chest("north")); t.p(C - 7, 1, C + 8, candle(1, True, "purple"))
    t.p(C + 8, 1, C + 5, barrel(facing="up"))
    # --- treasury north of the arena
    t.box(C - 4, 0, 1, C + 4, 7, 9, DS)
    t.box(C - 3, 1, 2, C + 3, 6, 8, AIR)
    t.box(C - 3, 0, 2, C + 3, 0, 8, st("polished_deepslate"))
    t.box(C - 1, 1, 9, C + 1, 3, 11, AIR); t.box(C - 1, 0, 9, C + 1, 0, 11, st("polished_deepslate"))
    t.box(C - 2, 1, 9, C - 2, 4, 11, DS); t.box(C + 2, 1, 9, C + 2, 4, 11, DS)
    t.box(C - 1, 4, 9, C + 1, 4, 11, DS)
    for x in (C - 1, C + 1):
        for y in (1, 2, 3): t.p(x, y, 9, bars())
    t.p(C, 3, 9, bars())
    for z in range(9, 12): t.keep(C, 1, z, 3)
    t.p(C, 1, 2, vault("south"))
    t.p(C - 3, 1, 2, chest("south")); t.p(C + 3, 1, 2, barrel())
    t.p(C - 2, 1, 2, candle(3, True, "purple")); t.p(C + 2, 1, 2, candle(3, True, "purple"))
    for x in (C - 3, C + 3):
        for y in range(1, 7): t.p(x, y, 5, st("quartz_pillar", axis="y"))
    for x in range(C - 2, C + 3): t.p(x, 0, 4, st("amethyst_block"))
    for z in range(3, 9):
        t.p(C, 0, z, st("amethyst_block") if z % 2 else st("waxed_chiseled_copper"))
    t.p(C, 6, 5, chain()); t.p(C, 5, 5, chain()); t.p(C, 4, 5, lantern(True, True))
    t.p(C - 1, 6, 7, chain()); t.p(C - 1, 5, 7, lantern(True))
    t.p(C + 1, 6, 7, chain()); t.p(C + 1, 5, 7, lantern(True))
    for x in range(C - 3, C + 4):
        for z in range(2, 9): t.clear.add((x, 1, z)) if (x == C or z in (3, 4)) else None

    # --- stair-house in the courtyard (east) and the way down
    SX, SZ = C + 16, C + 4
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            rim = max(abs(dx), abs(dz)) == 2
            for y in range(0, G0 + 1):
                t.p(SX + dx, y, SZ + dz, DS if (rim and y < G0) else (st("stone_bricks") if rim else AIR))
            if rim:
                for y in range(G0 + 1, G0 + 4):
                    t.p(SX + dx, y, SZ + dz, st("chiseled_stone_bricks") if y == G0 + 1 else P(("stone_bricks", 5), ("mossy_stone_bricks", 2), ("cracked_stone_bricks", 2))(rng))
            else:
                for y in range(G0 + 1, G0 + 5): t.p(SX + dx, y, SZ + dz, AIR)
            t.p(SX + dx, G0 + 4, SZ + dz, slab("stone_brick") if rng.random() < 0.85 else AIR)
    for dz in (-1, 0, 1):
        for y in range(G0 + 1, G0 + 4): t.p(SX - 2, y, SZ + dz, AIR)
        t.p(SX - 2, G0, SZ + dz, st("polished_andesite"))
    t.p(SX - 2, G0 + 4, SZ, st("chiseled_stone_bricks"))
    t.p(SX - 1, G0 + 4, SZ, AIR) if False else None
    # landing + spiral (clockwise, stairs ascend towards the previous cell)
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            for y in range(1, G0 + 1): t.p(SX + dx, y, SZ + dz, AIR)
    for y in range(1, G0 + 5): t.p(SX, y, SZ, st("polished_andesite") if y % 4 else st("chiseled_stone_bricks"))
    t.p(SX - 1, G0, SZ, st("polished_andesite"))                                      # landing right behind the door
    for k in range(G0):
        y = G0 - k
        idx = k % 8
        px, pz = RING8[idx]
        prev = RING8[(idx - 1) % 8] if k else (-1, 0)
        t.p(SX + px, y, SZ + pz, stairs("stone_brick", VDIR[(prev[0] - px, prev[1] - pz)]))
        t.keep(SX + px, y + 1, SZ + pz, 3)
    for dx in range(-1, 2):
        for dz in range(-1, 2): t.p(SX + dx, 0, SZ + dz, st("polished_deepslate"))
    for z in range(SZ - 2, SZ + 3):
        t.p(SX, 1, z, st("polished_andesite")) if False else None
    t.p(SX + 1, G0 + 4, SZ, st("stone_bricks")); t.p(SX + 1, G0 + 3, SZ, chain()); t.p(SX + 1, G0 + 2, SZ, lantern(True))
    # corridor
    for x in range(C + 9, SX - 1):
        for z in range(SZ - 2, SZ + 3):
            for y in range(0, 6):
                if inside(x, y, z): continue
                edge = abs(z - SZ) == 2 or y in (0, 5)
                t.p(x, y, z, (st("polished_deepslate") if y == 0 else DS) if edge else AIR)
        for z in range(SZ - 1, SZ + 2): t.keep(x, 1, z, 4)
    for z in range(SZ - 1, SZ + 2):
        for y in range(1, 5): t.p(SX - 2, y, z, AIR)
    t.p(C + 12, 4, SZ, chain()); t.p(C + 12, 3, SZ, lantern(True))
    t.p(C + 10, 1, SZ - 1, candle(2, True, "purple")); t.p(C + 10, 1, SZ + 1, candle(1, True, "purple"))
    return inside


# ============================================================================= breach, crystals, finishing
def breach(t):
    rng = t.rng
    BA = math.radians(-48)
    for (x, y, z), blk in list(t.b.items()):
        dx, dz = x - C, z - C
        d = math.hypot(dx, dz)
        if not (4.9 < d < 9.0) or y < F1 + 2: continue
        n = blk.name[10:]
        da = math.degrees(math.atan2(math.sin(math.atan2(dz, dx) - BA), math.cos(math.atan2(dz, dx) - BA)))
        hw = min(62, 13 + 3.0 * (y - (F1 + 2))) + 11 * (vnoise(y / 2.3, math.atan2(dz, dx) * 3, 5) - 0.5) * 2
        if abs(da) < hw and n != "air":
            if rng.random() < 0.10: continue                                # a few stray fragments stay
            t.p(x, y, z, AIR)
    for (x, y, z), blk in list(t.b.items()):                                # broken floor edge
        dx, dz = x - C, z - C
        d = math.hypot(dx, dz)
        if y in (F2, TOP) and 4.4 < d <= 5.2 and blk.name != "minecraft:air":
            da = math.degrees(math.atan2(math.sin(math.atan2(dz, dx) + math.radians(48)), math.cos(math.atan2(dz, dx) + math.radians(48))))
            if abs(da) < 40 and rng.random() < 0.7: t.p(x, y, z, AIR)


def crystals(t):
    # main eruption through the breach, then secondary growths
    spire(t, (C + 3.5, F1 + 1, C - 3.5), (0.55, 0.72, -0.55), 14, 1.9)
    spire(t, (C + 5.2, F1 + 1, C - 2.2), (0.75, 0.55, -0.25), 8, 1.2)
    spire(t, (C + 4.5, F2 + 1, C - 4.5), (0.5, 0.85, -0.5), 8, 1.3)
    spire(t, (C + 3.2, TOP + 1, C - 3.2), (0.2, 1.0, -0.45), 8, 1.3)
    spire(t, (C - 5, TOP + 1, C - 1), (-0.5, 1.0, -0.2), 6, 1.1)
    spire(t, (C + 9, G0 + 1, C - 9), (0.3, 1.0, -0.3), 9, 1.9)
    spire(t, (C + 11.5, G0 + 1, C - 6), (0.5, 1.0, -0.1), 5, 1.2)
    spire(t, (C + 4, G0 + 1, C - 17), (0.1, 1.0, -0.2), 7, 1.6)
    spire(t, (C - 18, G0 + 1, C - 5), (-0.1, 1.0, 0.1), 6, 1.4)
    spire(t, (C - 12, G0 + 1, C + 8), (-0.2, 1.0, 0.1), 4, 1.1)
    # underground
    spire(t, (C - 9, 1, C - 4), (0.25, 1.0, 0.1), 6, 1.6)
    spire(t, (C + 8, 1, C - 7), (-0.2, 1.0, 0.2), 5, 1.4)
    spire(t, (C - 3, 1, C + 9.5), (0.2, 1.0, -0.2), 6, 1.5)
    spire(t, (C + 9.5, 1, C + 7), (-0.2, 1.0, -0.1), 4, 1.2)
    for (x, y, z, l, r) in ((C + 5, 8, C + 3, 3.0, 0.9), (C - 5, 7.5, C - 3, 2.6, 0.8), (C + 2, 8.5, C - 6.5, 2.6, 0.8), (C - 3, 8, C + 6, 3.0, 0.9)):
        spire(t, (x, y, z), (0.05, -1.0, 0.05), l, r)
    spire(t, (C - 3, 1, 7), (0.1, 1.0, 0.1), 3.5, 1.0)
    spire(t, (C + 3, 1, 7), (-0.1, 1.0, 0.1), 3.0, 0.9)


def finish(t, inside):
    rng = t.rng
    # --- end-rod stars hanging under the planetarium ceiling
    for (x, y, z), blk in list(t.b.items()):
        if y >= 6 and y <= 10 and t.n(x, y, z) == "air" and inside(x, y, z) and t.n(x, y + 1, z) not in (None, "air") and rng.random() < 0.05:
            if (x, y, z) not in t.clear and is_host(t.n(x, y + 1, z)): t.p(x, y, z, st("end_rod", facing="down"))
    # --- cobwebs in tower corners / hanging moss
    for (x, y, z), blk in list(t.b.items()):
        if t.n(x, y, z) != "air": continue
        if y > G0 and rng.random() < 0.012 and t.n(x, y + 1, z) not in (None, "air") and is_host(t.n(x, y + 1, z)) and (x, y, z) not in t.clear:
            sides = sum(1 for d in DIRV.values() if is_host(t.n(x + d[0], y + d[1], z + d[2])))
            if sides >= 2: t.p(x, y, z, st("cobweb"))
    autoconnect(t)


def autoconnect(t):
    """Set connection properties of panes / bars / walls from their neighbours."""
    def solid_for_conn(n): return n is not None and is_host(n) and "glass" not in n
    for (x, y, z), blk in list(t.b.items()):
        n = blk.name[10:]
        if n.endswith("_pane") or n == "iron_bars":
            for d, (dx, dy, dz) in DIRV.items():
                m = t.n(x + dx, y, z + dz)
                blk.props[d] = str(m is not None and (m.endswith("_pane") or m == "iron_bars" or solid_for_conn(m))).lower()
            blk.props.setdefault("waterlogged", "false")
        elif n.endswith("_wall"):
            conn = {}
            for d, (dx, dy, dz) in DIRV.items():
                m = t.n(x + dx, y, z + dz)
                conn[d] = m is not None and (m.endswith("_wall") or solid_for_conn(m))
                blk.props[d] = "low" if conn[d] else "none"
            straight = (conn["north"] and conn["south"] and not conn["east"] and not conn["west"]) or (conn["east"] and conn["west"] and not conn["north"] and not conn["south"])
            above = t.n(x, y + 1, z)
            blk.props["up"] = "true" if (not straight or (above not in (None, "air"))) else "false"
            blk.props.setdefault("waterlogged", "false")


FLOATERS = ("chest", "barrel", "cartography_table", "lectern", "enchanting_table", "brewing_stand", "cauldron", "crafting_table",
            "red_bed", "trial_spawner", "red_carpet", "moss_carpet", "vault")


def vines(t):
    """Moss-green vines creeping over the tower and the outer wall (outside faces only)."""
    rng = t.rng
    for (x, y, z), blk in list(t.b.items()):
        n = blk.name[10:]
        if n not in ("stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks") or y <= t.ground + 1: continue
        d0 = math.hypot(x - C, z - C)
        if not (5.9 < d0 < 7.8 or 19.2 < d0 < 21.2): continue
        for d, (dx, dy, dz) in DIRV.items():
            c = (x + dx, y, z + dz)
            if t.n(*c) != "air" and t.n(*c) is not None: continue
            if c in t.clear or t.n(*c) is None and y <= t.ground: continue
            if math.hypot(c[0] - C, c[2] - C) < d0: continue            # outside faces only
            if rng.random() < 0.05:
                for k in range(rng.randint(1, 4)):
                    cc = (c[0], y - k, c[2])
                    if t.n(*cc) not in (None, "air") or cc in t.clear: break
                    support = t.n(x, y - k, z)
                    if support is None or not is_host(support): break
                    t.p(*cc, st("vine", **{OPP[d]: True}))


def validate(t):
    """Drop crystals that lost their support; report decorative blocks that float."""
    removed, problems = 0, []
    for (x, y, z), b in list(t.b.items()):
        n = b.name[10:]
        if n.endswith("cluster") or n.endswith("_bud"):
            dx, dy, dz = D6[b.props["facing"]]
            s = (x - dx, y - dy, z - dz)
            sn = t.n(*s)
            if sn is None and s[1] <= t.ground: continue
            if not (sn and is_host(sn)):
                del t.b[(x, y, z)]; removed += 1
        elif any(n.endswith(k) for k in FLOATERS) or n.endswith("candle"):
            below = t.n(x, y - 1, z)
            if below is None and y - 1 <= t.ground: continue
            if below is None or below == "air" or "cobweb" in below or "vine" in below:
                problems.append((n, (x, y, z), below))
        elif n.endswith("lantern") and b.props.get("hanging") == "true":
            above = t.n(x, y + 1, z)
            if above is None or above == "air": problems.append((n, (x, y, z), "nothing above"))
        elif n == "iron_chain":
            above = t.n(x, y + 1, z)
            if above is None or above == "air": problems.append((n, (x, y, z), "chain hangs from nothing"))
    return removed, problems


def build_all():
    t, cells, SB, DS, GLASS = build()
    inside = underground(t, DS)
    breach(t)
    crystals(t)
    overgrow(t)
    vines(t)
    finish(t, inside)
    removed, problems = validate(t)
    t.report = {"unsupported_crystals_removed": removed, "floating": problems}
    return t


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "tower.nbt"
    t = build_all()
    nbtio.dump(t.to_nbt(), out)
    print("wrote", out, len(t.b), "blocks;", t.report["unsupported_crystals_removed"], "orphan crystals dropped;", len(t.report["floating"]), "floating props")
