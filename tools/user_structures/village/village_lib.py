#!/usr/bin/env python3
"""Shared helpers for the beastfolk village generator (Minecraft 1.21.11 structure templates).

* st()   builds a block state and checks it against the vanilla block table (vanilla_blocks.json.gz) -- unknown blocks,
         unknown properties and bad values raise immediately, missing properties get their vanilla default.
* VT     a structure template with entities and jigsaw connectors.
* the builders below (walls, roofs, doors, furniture, plants ...) are used by village_pieces.py.
"""
import gzip, json, math, os, random, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nbtio
from nbtio import NList, Tag, COMPOUND, INT, DOUBLE, BYTE
import observatory as O
from observatory import Blk, AIR, DIRV, OPP, P, vnoise, with_nbt

NS = "overworld_reborn"
LOOT = f"{NS}:chests/forest_shrine"          # forest goods: apples, berries, arrows ... (already in the mod)

try:
    _DEF = json.load(gzip.open(os.path.join(HERE, "vanilla_blocks.json.gz"), "rt"))
except OSError:
    _DEF = {}


def st(name, **props):
    """Validated block state (see module docstring)."""
    d = _DEF.get(name)
    p = {}
    if d:
        p = dict(d["default"])
        for k, v in props.items():
            v = str(v).lower() if isinstance(v, bool) else str(v)
            if k not in d["props"]: raise ValueError(f"{name}: unknown property {k!r}")
            if v not in d["props"][k]: raise ValueError(f"{name}: bad value {k}={v!r} (allowed {d['props'][k]})")
            p[k] = v
    elif _DEF and name != "air":
        raise ValueError(f"unknown block {name!r}")
    else:
        p = {k: (str(v).lower() if isinstance(v, bool) else str(v)) for k, v in props.items()}
    return Blk("minecraft:" + name, p)


AIR = st("air")
LEFT = {"north": "west", "south": "east", "east": "north", "west": "south"}      # direction to the left when looking along `facing`
RIGHT = {v: k for k, v in LEFT.items()}


# ----------------------------------------------------------------------------- block constructors
def stairs(mat, facing, half="bottom"): return st(mat + "_stairs", facing=facing, half=half)
def slab(mat, typ="bottom"): return st(mat + "_slab", type=typ)
def fence(mat="spruce"): return st(mat + "_fence")
def gate(mat, facing, open=False): return st(mat + "_fence_gate", facing=facing, open=open)
def wall(mat): return st(mat + "_wall")
def log(mat, axis="y"): return st(mat, axis=axis)
def door(mat, facing, half, hinge="left", open=False): return st(mat + "_door", facing=facing, half=half, hinge=hinge, open=open)
def trapdoor(mat, facing, half="bottom", open=False): return st(mat + "_trapdoor", facing=facing, half=half, open=open)
def pane(mat="glass"): return st(mat + "_pane")
def bed(colour, facing, part): return st(colour + "_bed", facing=facing, part=part)
def ladder(facing): return st("ladder", facing=facing)
def campfire(lit=True, facing="north"): return st("campfire", lit=lit, facing=facing)
def machine(kind, facing, lit=False): return st(kind, facing=facing, lit=lit)
def hay(axis="y"): return st("hay_block", axis=axis)
def lantern(hanging=False): return st("lantern", hanging=hanging)
def plate(mat="spruce"): return st(mat + "_pressure_plate")
def banner(colour, rot): return st(colour + "_banner", rotation=rot)
def wall_banner(colour, facing): return st(colour + "_wall_banner", facing=facing)
def leaves(kind="oak_leaves"): return st(kind, persistent=True)
def chest(facing, loot=LOOT): return with_nbt(st("chest", facing=facing), {"id": "minecraft:chest", "LootTable": loot})
def barrel(facing="up", loot=None):
    b = st("barrel", facing=facing)
    return with_nbt(b, {"id": "minecraft:barrel", "LootTable": loot}) if loot else b


def jigsaw(front, name, target, pool, final="minecraft:air", joint="rollable"):
    b = st("jigsaw", orientation=f"{front}_up")
    return with_nbt(b, {"id": "minecraft:jigsaw", "name": name, "target": target, "pool": pool,
                        "final_state": final, "joint": joint, "placement_priority": 0, "selection_priority": 0})


# ----------------------------------------------------------------------------- template with entities
class VT(O.T):
    def __init__(self, name, sx, sy, sz, seed=1, ground=0):
        super().__init__(sx, sy, sz, seed, ground=ground)
        self.name = name
        self.entities = []
        self.jigsaws = []          # (x, y, z, front, name, target, pool)

    def ent(self, x, y, z, eid, **extra):
        nbt = {"id": eid, "PersistenceRequired": Tag(BYTE, 1)}
        nbt.update(extra)
        self.entities.append({"pos": NList(DOUBLE, [Tag(DOUBLE, x + 0.5), Tag(DOUBLE, float(y)), Tag(DOUBLE, z + 0.5)]),
                              "blockPos": NList(INT, [Tag(INT, int(x)), Tag(INT, int(y)), Tag(INT, int(z))]), "nbt": nbt})

    SOFT = ("air", "short_grass", "tall_grass", "fern", "large_fern", "leaf_litter", "vine", "moss_carpet", "jigsaw", "dandelion", "poppy",
            "cornflower", "azure_bluet", "oxeye_daisy", "lily_of_the_valley", "allium", "red_tulip", "white_tulip", "pink_tulip", "sweet_berry_bush",
            "wheat", "carrots", "potatoes", "red_mushroom", "brown_mushroom", "ladder")

    def _soft(self, x, y, z):
        b = self.b.get((x, y, z))
        if b is None: return True
        n = b.name[10:]
        return n in self.SOFT or n.endswith("_carpet") or n.endswith("_door") or n.endswith("_pressure_plate") or "banner" in n

    def _stand_ok(self, x, y, z):
        if not (0 <= x < self.size[0] and 0 <= z < self.size[2]): return False
        if not (self._soft(x, y, z) and self._soft(x, y + 1, z)): return False
        below = self.b.get((x, y - 1, z))
        return below is not None and not self._soft(x, y - 1, z) and below.name[10:] not in ("water", "farmland") and "stairs" not in below.name and "slab" not in below.name

    def resolve_entities(self):
        """Move every entity to the nearest cell where it can stand (free feet + head room, solid floor)."""
        for e in self.entities:
            x, y, z = (int(v.v) for v in e["blockPos"].v)
            if self._stand_ok(x, y, z): continue
            found = None
            for r in range(1, 5):
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if max(abs(dx), abs(dz)) != r: continue
                        for dy in (0, 1, -1):
                            if self._stand_ok(x + dx, y + dy, z + dz): found = (x + dx, y + dy, z + dz); break
                        if found: break
                    if found: break
                if found: break
            if found:
                fx, fy, fz = found
                e["pos"] = NList(DOUBLE, [Tag(DOUBLE, fx + 0.5), Tag(DOUBLE, float(fy)), Tag(DOUBLE, fz + 0.5)])
                e["blockPos"] = NList(INT, [Tag(INT, fx), Tag(INT, fy), Tag(INT, fz)])
            else:
                print("WARNING: could not place entity", e["nbt"]["id"], (x, y, z))

    def jig(self, x, y, z, front, name, target, pool, final="minecraft:air"):
        self.p(x, y, z, jigsaw(front, name, target, pool, final))
        self.jigsaws.append((x, y, z, front, name, target, pool))

    def to_nbt(self):
        root = super().to_nbt()
        root["entities"] = NList(COMPOUND, self.entities)
        return root


# ----------------------------------------------------------------------------- styles
class Style:
    def __init__(self, **kw):
        self.__dict__.update(kw)


# every style names plain materials; the builders pick the blocks
LOG = Style(kind="log", wall="spruce_log", post="stripped_spruce_log", plank="spruce_planks", floor="spruce_planks",
            base=("mossy_cobblestone", "cobblestone", "mossy_cobblestone", "andesite"), roof="dark_oak", gable="spruce_planks",
            door="spruce", fence="spruce", trim="stripped_spruce_log", shutters="spruce", carpet="brown", bed="brown")
TIMBER = Style(kind="timber", frame="dark_oak_log", post="dark_oak_log", infill=("mud_bricks", "mud_bricks", "packed_mud"),
               plank="dark_oak_planks", floor="spruce_planks", base=("cobblestone", "mossy_cobblestone", "cobblestone"),
               roof="spruce", gable="mud_bricks", door="dark_oak", fence="dark_oak", trim="dark_oak_log", shutters="dark_oak",
               carpet="green", bed="green")
PLANK = Style(kind="plank", wall="oak_planks", post="stripped_oak_log", plank="oak_planks", floor="oak_planks",
              base=("cobblestone", "mossy_cobblestone", "stone_bricks"), roof="mossy_stone_brick", gable="oak_planks",
              door="oak", fence="oak", trim="stripped_oak_log", shutters="spruce", carpet="red", bed="red")
BIRCH = Style(kind="plank", wall="birch_planks", post="stripped_birch_log", plank="birch_planks", floor="birch_planks",
              base=("mossy_cobblestone", "cobblestone"), roof="spruce", gable="birch_planks", door="birch", fence="birch",
              trim="stripped_birch_log", shutters="oak", carpet="white", bed="white")


def pick(rng, opts):
    return opts[rng.randrange(len(opts))] if isinstance(opts, (tuple, list)) else opts


# ----------------------------------------------------------------------------- ground
def ground_cover(rng, near_path=False):
    r = rng.random()
    if near_path: return st("coarse_dirt") if r < 0.5 else st("dirt_path") if r < 0.8 else st("gravel")
    if r < 0.72: return st("grass_block", snowy=False)
    if r < 0.82: return st("podzol", snowy=False)
    if r < 0.92: return st("coarse_dirt")
    return st("moss_block")


def lawn(t, x0, z0, x1, z1, G, depth=4, rng=None, solid=True):
    """Ground layer at y=G over the rectangle (grass / podzol / moss), dirt + stone below down to y=0."""
    rng = rng or t.rng
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(0, G):
                t.p(x, y, z, st("dirt") if y >= G - 2 else st("stone") if rng.random() < 0.8 else st("cobblestone"))
            t.p(x, G, z, ground_cover(rng))


def clear_air(t, x0, z0, x1, z1, y0, y1):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(y0, y1 + 1):
                if (x, y, z) not in t.b: t.p(x, y, z, AIR)


def path_cell(t, x, y, z, rng=None):
    rng = rng or t.rng
    r = rng.random()
    t.p(x, y, z, st("dirt_path") if r < 0.62 else st("gravel") if r < 0.82 else st("coarse_dirt") if r < 0.92 else st("cobblestone"))


# ----------------------------------------------------------------------------- vegetation / small props
FLOWERS = ("dandelion", "poppy", "azure_bluet", "cornflower", "lily_of_the_valley", "oxeye_daisy", "allium", "red_tulip", "white_tulip", "pink_tulip")


def plant(t, x, y, z, rng=None):
    """A random bit of undergrowth on top of grass at (x, y-1, z)."""
    rng = rng or t.rng
    r = rng.random()
    if r < 0.50: t.p(x, y, z, st("short_grass"))
    elif r < 0.70: t.p(x, y, z, st("fern"))
    elif r < 0.78:
        t.p(x, y, z, st("tall_grass", half="lower")); t.p(x, y + 1, z, st("tall_grass", half="upper"))
    elif r < 0.84:
        t.p(x, y, z, st("large_fern", half="lower")); t.p(x, y + 1, z, st("large_fern", half="upper"))
    elif r < 0.96: t.p(x, y, z, st(rng.choice(FLOWERS)))
    else: t.p(x, y, z, st("leaf_litter", facing=rng.choice(list(DIRV)), segment_amount=rng.randint(1, 4)))


def scatter_plants(t, x0, z0, x1, z1, G, density, rng=None):
    rng = rng or t.rng
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b = t.b.get((x, G, z))
            if b and b.name in ("minecraft:grass_block", "minecraft:podzol") and (x, G + 1, z) not in t.b and rng.random() < density:
                plant(t, x, G + 1, z, rng)


def bush(t, x, y, z, rng=None, big=False):
    rng = rng or t.rng
    kind = rng.choice(("oak_leaves", "oak_leaves", "azalea_leaves", "flowering_azalea_leaves"))
    t.p(x, y, z, leaves(kind))
    if big:
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if rng.random() < 0.6: t.p(x + dx, y, z + dz, leaves(kind))
        if rng.random() < 0.7: t.p(x, y + 1, z, leaves(kind))


def stump(t, x, y, z, rng=None):
    rng = rng or t.rng
    t.p(x, y, z, log("oak_log", "y"))
    if rng.random() < 0.5: t.p(x, y + 1, z, slab("oak", "bottom"))


def woodpile(t, x, y, z, axis, length, rows=2, mat="oak_log", rng=None):
    """Stacked firewood: `length` logs along `axis`, `rows` high (pyramid-ish), 2 wide."""
    for i in range(length):
        for k in range(2):
            for r in range(rows):
                if r == 1 and (i == 0 or i == length - 1): continue
                xx, zz = (x + i, z + k) if axis == "x" else (x + k, z + i)
                t.p(xx, y + r, zz, log(mat, axis))


def hay_stack(t, x, y, z, rng=None):
    rng = rng or t.rng
    t.p(x, y, z, hay(rng.choice("xz")))
    if rng.random() < 0.5: t.p(x, y + 1, z, hay("y"))


def lamp_post(t, x, y, z, mat="spruce", h=3):
    """Fence post with a lantern on top (y is the first fence cell)."""
    for k in range(h): t.p(x, y + k, z, fence(mat))
    t.p(x, y + h, z, lantern())


def fence_line(t, x0, z0, x1, z1, y, mat="spruce"):
    n = max(abs(x1 - x0), abs(z1 - z0))
    for i in range(n + 1):
        t.p(x0 + (x1 - x0) * i // max(1, n) if x1 != x0 else x0, y, z0 + (z1 - z0) * i // max(1, n) if z1 != z0 else z0, fence(mat))


def autoconnect_fences(t):
    """Set fence / wall / pane connection properties from the neighbours (placement with knownShape does not update them)."""
    def solid(b):
        n = b.name[10:]
        if n == "air" or n == "jigsaw": return False
        return O.is_host(n) or n in ("glass",)
    for (x, y, z), b in list(t.b.items()):
        n = b.name[10:]
        if n.endswith("_fence") or n.endswith("_wall") or n.endswith("_pane") or n == "iron_bars":
            props = dict(b.props)
            for d, (dx, _, dz) in DIRV.items():
                nb = t.b.get((x + dx, y, z + dz))
                ok = False
                if nb:
                    nn = nb.name[10:]
                    if n.endswith("_fence"): ok = nn.endswith("_fence") or (nn.endswith("_fence_gate") and nb.props.get("facing") in (LEFT[d], RIGHT[d])) or solid(nb) and nn not in ("hay_block",) and not nn.endswith("_leaves")
                    elif n.endswith("_wall"): ok = nn.endswith("_wall") or solid(nb) or nn.endswith("_fence_gate")
                    else: ok = nn.endswith("_pane") or nn == "iron_bars" or solid(nb)
                if n.endswith("_wall"): props[d] = "low" if ok else "none"
                else: props[d] = "true" if ok else "false"
            if n.endswith("_wall"):
                above = t.b.get((x, y + 1, z))
                nsides = sum(1 for d in DIRV if props[d] != "none")
                straight = (props["north"] != "none" and props["south"] != "none" and props["east"] == "none" and props["west"] == "none") or \
                           (props["east"] != "none" and props["west"] != "none" and props["north"] == "none" and props["south"] == "none")
                props["up"] = "true" if (above is not None and above.name != "minecraft:air") or not straight or nsides == 0 else "false"
            t.b[(x, y, z)] = Blk(b.name, props, b.nbt)


# ----------------------------------------------------------------------------- walls, doors, windows
def wall_block(rng, s, x, y, z, ybot, ytop, corner, ax, post_every=None, idx=0):
    """Block of the outer wall for style `s` (ax = axis along the wall)."""
    if s.kind == "log":
        if corner: return log(s.post, "y")
        return log(s.wall, ax)
    if s.kind == "timber":
        if corner or (post_every and idx % post_every == 0): return log(s.post, "y")
        if y == ytop: return log(s.frame, ax)
        return st(pick(rng, s.infill))
    # plank
    if corner: return log(s.post, "y")
    if y == ytop: return log(s.trim, ax)
    return st(s.wall)


def walls(t, x0, z0, x1, z1, y0, y1, s, rng=None, post_every=4):
    rng = rng or t.rng
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                corner = x in (x0, x1)
                t.p(x, y, z, wall_block(rng, s, x, y, z, y0, y1, corner, "x", post_every, x - x0))
        for z in range(z0 + 1, z1):
            for x in (x0, x1):
                t.p(x, y, z, wall_block(rng, s, x, y, z, y0, y1, False, "z", post_every, z - z0))


def put_door(t, x, y, z, outward, s, rng=None):
    inward = OPP[outward]
    mat = s.door
    t.p(x, y, z, door(mat, inward, "lower"))
    t.p(x, y + 1, z, door(mat, inward, "upper"))


def put_window(t, x, y, z, outward, s, shutters=True, width_axis=None, glass="glass", avoid=()):
    """Pane in the wall cell (x,y,z) with open trapdoor shutters beside it on the outside (never in front of `avoid` cells)."""
    t.p(x, y, z, pane(glass))
    if shutters:
        ox, _, oz = DIRV[outward]
        side = [(1, 0), (-1, 0)] if outward in ("north", "south") else [(0, 1), (0, -1)]
        for sx, sz in side:
            cx, cz = x + sx + ox, z + sz + oz
            if (cx, cz) in avoid or (cx - ox, cz - oz) in avoid: continue
            t.p(cx, y, cz, trapdoor(s.shutters, outward, "bottom", open=True))


def windows_on(t, x, y, z, outward, s, rng=None, shutters=True):
    put_window(t, x, y, z, outward, s, shutters)


# ----------------------------------------------------------------------------- roofs
def gable_roof(t, x0, z0, x1, z1, y, axis, s, over=1, rng=None, moss=0.18, gable_mat=None, solid_fill=False, ends_open=False, over_u=1):
    """Gable roof over the wall rectangle x0..x1 / z0..z1 whose top wall row is y-1.  Ridge along `axis`.
    The interior stays open under the roof (the gable ends are filled with `gable_mat`).  Returns the ridge y."""
    rng = rng or t.rng
    roof = s.roof
    gable_mat = gable_mat or s.gable
    if axis == "x":
        u0, u1, v0, v1 = x0, x1, z0, z1
        lo_face, hi_face = "south", "north"
    else:
        u0, u1, v0, v1 = z0, z1, x0, x1
        lo_face, hi_face = "east", "west"

    def put(u, v, yy, b):
        if axis == "x": t.p(u, yy, v, b)
        else: t.p(v, yy, u, b)

    vlo, vhi = v0 - over, v1 + over
    k = 0
    top_y = y
    while vlo + k <= vhi - k:
        yy = y + k
        a, b = vlo + k, vhi - k
        for u in range(u0 - over_u, u1 + over_u + 1):
            if a == b: put(u, a, yy, slab(roof, "bottom"))
            else:
                put(u, a, yy, stairs(roof, lo_face))
                put(u, b, yy, stairs(roof, hi_face))
        for v in range(a + 1, b):
            for u in (u0, u1):
                put(u, v, yy, st(gable_mat))
            if solid_fill:
                for u in range(u0 + 1, u1):
                    put(u, v, yy, st(s.plank))
        top_y = yy
        k += 1
    for (x, yy, z), blk in list(t.b.items()):
        if yy >= y and blk.name.endswith("_stairs") and blk.name[10:-7] == roof and rng.random() < moss and (x, yy + 1, z) not in t.b:
            t.p(x, yy + 1, z, st("moss_carpet"))
    return top_y


def beams(t, x0, z0, x1, z1, y, axis, s, step=3):
    """Tie beams across the room under the roof (logs at row y, every `step` cells along the ridge) + hanging lanterns."""
    cells = []
    if axis == "x":
        for u in range(x0 + 1, x1, step):
            for z in range(z0, z1 + 1): t.p(u, y, z, log(s.trim, "z")); 
            cells.append((u, (z0 + z1) // 2))
    else:
        for u in range(z0 + 1, z1, step):
            for x in range(x0, x1 + 1): t.p(x, y, u, log(s.trim, "x"))
            cells.append(((x0 + x1) // 2, u))
    return cells


def lean_roof(t, x0, z0, x1, z1, y, high, s, rng=None, over=1, fill=True):
    """Single-slope roof; `high` is the side (n/s/e/w) where it is highest.  Rises 1 per row.  Returns top y."""
    rng = rng or t.rng
    roof = s.roof
    if high in ("north", "south"):
        rows = list(range(z0 - over, z1 + over + 1))
        if high == "north": rows.reverse()
        along = range(x0 - over, x1 + over + 1)
        face = "north" if high == "north" else "south"
        for i, v in enumerate(rows):
            for u in along:
                t.p(u, y + i, v, stairs(roof, face))
                if fill and 0 < i:
                    for yy in range(y, y + i): pass
        return y + len(rows) - 1
    cols = list(range(x0 - over, x1 + over + 1))
    if high == "west": cols.reverse()
    along = range(z0 - over, z1 + over + 1)
    face = "west" if high == "west" else "east"
    for i, u in enumerate(cols):
        for v in along:
            t.p(u, y + i, v, stairs(roof, face))
    return y + len(cols) - 1


# ----------------------------------------------------------------------------- chimney / fireplace
def chimney(t, x, z, fy, side, top, rng=None, stone=("cobblestone", "mossy_cobblestone", "stone_bricks", "cobblestone", "mossy_cobblestone")):
    """Hearth + stone chimney built on the gable wall `side` ('north' / 'west' ...) at wall-line cell (x, z).
    fy = floor level (the hearth stone sits there).  The stack is 3 wide, 2 deep (wall line + outside), flue in the wall-line cell."""
    rng = rng or t.rng
    ox, _, oz = DIRV[side]
    tx, tz = (0, 1) if side in ("west", "east") else (1, 0)
    for y in range(fy - 1, top + 1):
        for a in (-1, 0, 1):
            for d in (0, 1):
                xx, zz = x + tx * a + ox * d, z + tz * a + oz * d
                if a == 0 and d == 0 and y >= fy + 1:
                    t.p(xx, y, zz, AIR)
                else:
                    t.p(xx, y, zz, st(pick(rng, stone)))
    t.p(x, fy + 1, z, campfire(True, OPP[side]))
    t.p(x, fy, z, st("cobblestone"))
    # hearth apron inside the room
    t.p(x - ox, fy, z - oz, st("stone_bricks"))
    for a in (-1, 1): t.p(x - ox + tx * a, fy, z - oz + tz * a, st("cobblestone"))
    # cap with a notch for the smoke
    for a in (-1, 0, 1):
        for d in (0, 1):
            if a == 0 and d == 0: continue
            t.p(x + tx * a + ox * d, top + 1, z + tz * a + oz * d, slab("cobblestone"))
    for a in (-1, 1): t.p(x + tx * a, top + 2, z + tz * a, wall("mossy_cobblestone")) if rng.random() < 0.4 else None


# ----------------------------------------------------------------------------- furniture
def table(t, x, y, z, mat="spruce", chairs=(), cloth=None):
    t.p(x, y, z, fence(mat))
    t.p(x, y + 1, z, plate(mat))
    for (dx, dz, face) in chairs:
        t.p(x + dx, y, z + dz, stairs(mat, face))


def bed_at(t, x, y, z, facing, colour):
    """Bed with its foot at (x, y, z) and head one step in `facing`."""
    dx, _, dz = DIRV[facing]
    t.p(x, y, z, bed(colour, facing, "foot"))
    t.p(x + dx, y, z + dz, bed(colour, facing, "head"))


def bookshelf_wall(t, x, y, z, h=2):
    for k in range(h): t.p(x, y + k, z, st("bookshelf"))


def sill_pot(t, x, y, z, kind=None, rng=None):
    rng = rng or t.rng
    t.p(x, y, z, st(kind or rng.choice(("potted_fern", "potted_dandelion", "potted_poppy", "potted_azure_bluet", "potted_cornflower", "potted_red_mushroom", "potted_oxeye_daisy"))))


# ----------------------------------------------------------------------------- quick checks
def count_blocks(t):
    from collections import Counter
    return Counter(b.name[10:] for b in t.b.values())


# ----------------------------------------------------------------------------- biome touches (Great Forest: damp, mossy, overgrown)
def tree(t, x, y, z, kind="oak", h=6, rng=None):
    """Small decorative tree: trunk from (x, y, z) upwards, rounded canopy of persistent leaves."""
    rng = rng or t.rng
    lg, lv = {"oak": ("oak_log", "oak_leaves"), "birch": ("birch_log", "birch_leaves"), "spruce": ("spruce_log", "spruce_leaves"),
              "azalea": ("oak_log", "flowering_azalea_leaves")}[kind]
    for k in range(h): t.p(x, y + k, z, log(lg, "y"))
    if kind == "spruce":
        for k, r in enumerate((3, 2, 2, 1, 1, 0)):
            yy = y + h - 1 - (5 - k) + 1 if False else y + 2 + k
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if abs(dx) + abs(dz) <= r + (1 if r > 1 else 0) and (dx or dz or yy >= y + h): t.p(x + dx, yy, z + dz, leaves(lv), only_empty=True)
        t.p(x, y + h, z, leaves(lv)); t.p(x, y + h + 1, z, leaves(lv))
        return
    for (dy, r) in ((h - 3, 2), (h - 2, 2), (h - 1, 2), (h, 1), (h + 1, 1)):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if dx == 0 and dz == 0 and dy < h: continue
                if abs(dx) == r and abs(dz) == r and (r == 2 or rng.random() < 0.5): continue
                if rng.random() < 0.08: continue
                t.p(x + dx, y + dy, z + dz, leaves(lv), only_empty=True)
    # a few hanging leaves / roots flare
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if rng.random() < 0.5: t.p(x + dx, y, z + dz, log(lg, "y")) if False else None


def fallen_log(t, x, y, z, axis, length, rng=None):
    rng = rng or t.rng
    for i in range(length):
        xx, zz = (x + i, z) if axis == "x" else (x, z + i)
        t.p(xx, y, zz, log("oak_log" if rng.random() < 0.8 else "stripped_oak_log", axis))
        if rng.random() < 0.55: t.p(xx, y + 1, zz, st("moss_carpet"))
        elif rng.random() < 0.3: t.p(xx, y + 1, zz, st(rng.choice(("red_mushroom", "brown_mushroom"))))


def mushrooms(t, x0, z0, x1, z1, G, density, rng):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b = t.b.get((x, G, z))
            if b and b.name in ("minecraft:podzol", "minecraft:moss_block") and (x, G + 1, z) not in t.b and rng.random() < density:
                t.p(x, G + 1, z, st(rng.choice(("red_mushroom", "brown_mushroom"))))


def vines_on_walls(t, rng, ymin, ymax, density=0.09, faces=("north", "east", "west", "south"), skip=lambda x, y, z: False):
    """Hang vines on the outer faces of solid wall blocks (only into air cells that are inside the template)."""
    cells = {}
    for (x, y, z), b in list(t.b.items()):
        if y < ymin or y > ymax: continue
        n = b.name[10:]
        if not (n.endswith("_log") or n.endswith("_planks") or n in ("stone_bricks", "mossy_stone_bricks", "cobblestone", "mossy_cobblestone", "mud_bricks", "white_terracotta")): continue
        for f in faces:
            dx, _, dz = DIRV[f]
            p = (x + dx, y, z + dz)
            if p in t.b or not t.inb(*p) or skip(*p): continue
            if rng.random() < density:
                cells.setdefault(p, set()).add(OPP[f])
    for (x, y, z), fs in cells.items():
        props = {d: (d in fs) for d in ("north", "east", "south", "west")}
        n = 1 + (rng.random() < 0.5) + (rng.random() < 0.25)
        for k in range(n):
            if (x, y - k, z) in t.b or not t.inb(x, y - k, z): break
            if k > 0 and y - k <= ymin - 1: break
            t.p(x, y - k, z, st("vine", **props))


def touches(t, G, rng, box=None, trees=0, logs=1, vine_rows=(2, 6)):
    """Mushrooms, a fallen log, vines on the walls.  box = (x0, z0, x1, z1) of the building (kept free of the fallen log)."""
    sx, sy, sz = t.size
    mushrooms(t, 0, 0, sx - 1, sz - 1, G, 0.05, rng)
    for _ in range(logs):
        for attempt in range(30):
            axis = rng.choice("xz")
            x, z = rng.randrange(1, sx - 5), rng.randrange(1, sz - 5)
            cells = [(x + i, z) if axis == "x" else (x, z + i) for i in range(3)]
            if all((c[0], G + 1, c[1]) not in t.b and t.b.get((c[0], G, c[1])) is not None and t.b[(c[0], G, c[1])].name in ("minecraft:grass_block", "minecraft:podzol", "minecraft:moss_block")
                   and (box is None or not (box[0] - 1 <= c[0] <= box[2] + 1 and box[1] - 1 <= c[1] <= box[3] + 1)) and c[1] < sz - 3 for c in cells):
                fallen_log(t, x, G + 1, z, axis, 3, rng); break
    vines_on_walls(t, rng, G + vine_rows[0], G + vine_rows[1])
