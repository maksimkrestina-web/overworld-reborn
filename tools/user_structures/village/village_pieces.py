#!/usr/bin/env python3
"""Pieces of the beastfolk village.  Every house template is built facing SOUTH (the street / jigsaw connector is on the +z side).

Ground convention
  houses  : ground layer y = G (flush with the terrain surface), jigsaw cell at y = G + 1 (the engine puts the connector at the
            first free height of the street, so the ground layer ends up at terrain level), foundation columns below y = G.
  streets : terrain_matching pieces, the path layer is local y = 0.
"""
import math, random, zlib
from village_lib import *

PIECES = {}          # name -> (builder, pool, weight)
G = 4                # ground layer of every house template
JY = G + 1           # y of the building_entrance connector
LOG1 = Style(kind="log", wall="oak_log", post="stripped_oak_log", plank="spruce_planks", floor="spruce_planks",
             base=("mossy_cobblestone", "cobblestone", "mossy_cobblestone", "andesite"), roof="dark_oak", gable="oak_planks",
             door="spruce", fence="spruce", trim="stripped_oak_log", shutters="spruce", carpet="brown", bed="brown")
LOG2 = Style(kind="log", wall="spruce_log", post="stripped_spruce_log", plank="spruce_planks", floor="dark_oak_planks",
             base=("cobblestone", "mossy_cobblestone", "andesite", "cobblestone"), roof="spruce", gable="spruce_planks",
             door="dark_oak", fence="dark_oak", trim="stripped_spruce_log", shutters="dark_oak", carpet="red", bed="red")
TIMB1 = Style(kind="timber", frame="dark_oak_log", post="dark_oak_log", infill=("mud_bricks", "mud_bricks", "packed_mud"),
              plank="spruce_planks", floor="spruce_planks", base=("cobblestone", "mossy_cobblestone", "cobblestone"),
              roof="dark_oak", gable="mud_bricks", door="dark_oak", fence="dark_oak", trim="dark_oak_log", shutters="spruce",
              carpet="green", bed="green")
TIMB2 = Style(kind="timber", frame="spruce_log", post="spruce_log", infill=("white_terracotta", "white_terracotta", "white_terracotta", "birch_planks"),
              plank="spruce_planks", floor="dark_oak_planks", base=("stone_bricks", "mossy_stone_bricks", "cobblestone"),
              roof="dark_oak", gable="white_terracotta", door="spruce", fence="spruce", trim="stripped_spruce_log", shutters="spruce",
              carpet="red", bed="red")
BIRCHS = Style(kind="plank", wall="birch_planks", post="stripped_birch_log", plank="birch_planks", floor="birch_planks",
               base=("mossy_cobblestone", "cobblestone"), roof="spruce", gable="birch_planks", door="birch", fence="birch",
               trim="stripped_birch_log", shutters="oak", carpet="white", bed="white")
STONEH = Style(kind="plank", wall="stone_bricks", post="stripped_spruce_log", plank="spruce_planks", floor="spruce_planks",
               base=("cobblestone", "mossy_cobblestone"), roof="cobblestone", gable="stone_bricks", door="spruce", fence="spruce",
               trim="stripped_spruce_log", shutters="spruce", carpet="gray", bed="gray")

ENT = {"npc": f"{NS}:beastfolk", "warrior": f"{NS}:beastfolk_warrior", "child": f"{NS}:beastfolk_child"}


def piece(pool, weight=1):
    def deco(fn):
        PIECES[fn.__name__] = (fn, pool, weight)
        return fn
    return deco


# =============================================================================================== house frame
class House:
    """Canonical house.  Body x0..x1 / z0..z1, street on the south side, door in the south wall.
    Gable ends carry the chimney: axis 'z' -> end-on to the street (fireplace in the north wall), axis 'x' -> long side to the
    street (fireplace in the west wall)."""

    def __init__(self, name, bw, bl, style, *, side=3, back=3, front=4, floors=1, wall_h=3, seed=None, door_x=None, axis=None, stilts=0):
        self.name, self.s = name, style
        self.x0, self.z0 = side, back
        self.x1, self.z1 = side + bw - 1, back + bl - 1
        self.sx, self.sz = bw + 2 * side, back + bl + front
        self.floors, self.wh = floors, wall_h
        self.axis = axis or ("x" if bw > bl else "z")
        self.fy = G + 1 + stilts
        self.w0 = self.fy + 1
        self.wtop = self.w0 + floors * wall_h + (floors - 1) - 1
        self.xc, self.zc = (self.x0 + self.x1) // 2, (self.z0 + self.z1) // 2
        self.door_x = door_x if door_x is not None else self.xc
        self.fire = "north" if self.axis == "z" else "west"
        sy = self.wtop + 3 + max(bw, bl) // 2 + 8 + stilts
        self.t = VT(name, self.sx, sy, self.sz, seed=seed or (zlib.crc32(name.encode()) & 0xFFFF), ground=G)
        self.rng = self.t.rng
        self.ridge = self.wtop + 2
        self.stilts = stilts
        self._pad()

    # ---- coordinates inside the room: a = offset along the fireplace wall, d = depth from the fireplace wall -------------------
    def room(self, a, d):
        if self.fire == "north": return (self.xc + a, self.z0 + 1 + d)
        return (self.x0 + 1 + d, self.zc + a)

    @property
    def Wi(self): return (self.x1 - self.x0 - 1) if self.fire == "north" else (self.z1 - self.z0 - 1)

    @property
    def Di(self): return (self.z1 - self.z0 - 1) if self.fire == "north" else (self.x1 - self.x0 - 1)

    @property
    def toward(self): return "north" if self.fire == "north" else "west"          # direction from the room to the fireplace

    @property
    def away(self): return OPP[self.toward]

    @property
    def tpos(self): return "east" if self.fire == "north" else "south"            # direction of +a

    @property
    def tneg(self): return OPP[self.tpos]

    # ---- ground ----------------------------------------------------------------------------------------------------------------
    def _pad(self):
        t, rng = self.t, self.rng
        lawn(t, 0, 0, self.sx - 1, self.sz - 1, G, rng=rng)
        for z in range(self.z1 + 1, self.sz):
            path_cell(t, self.door_x, G, z, rng)
        for z in range(self.z1 + 2, self.sz):
            for dx in (-1, 1):
                if rng.random() < 0.4: path_cell(t, self.door_x + dx, G, z, rng)

    # ---- shell -----------------------------------------------------------------------------------------------------------------
    def plinth(self):
        t, s = self.t, self.s
        for x in range(self.x0, self.x1 + 1):
            for z in range(self.z0, self.z1 + 1):
                edge = x in (self.x0, self.x1) or z in (self.z0, self.z1)
                t.p(x, G, z, st("cobblestone"))
                for y in range(G + 1, self.fy): t.p(x, y, z, st(pick(self.rng, s.base)) if edge else st("cobblestone"))
                t.p(x, self.fy, z, st(pick(self.rng, s.base)) if edge else st(s.floor))

    def shell(self, plinth=True):
        if plinth: self.plinth()
        t, s = self.t, self.s
        for f in range(self.floors):
            y0 = self.w0 + f * (self.wh + 1)
            walls(t, self.x0, self.z0, self.x1, self.z1, y0, y0 + self.wh - 1, s, self.rng, post_every=3)
            if f > 0:
                ys = y0 - 1
                for x in range(self.x0, self.x1 + 1):
                    for z in range(self.z0, self.z1 + 1):
                        edge = x in (self.x0, self.x1) or z in (self.z0, self.z1)
                        t.p(x, ys, z, log(s.trim, "x" if self.axis == "x" else "z") if edge else st(s.floor))

    def door(self):
        t, s = self.t, self.s
        put_door(t, self.door_x, self.w0, self.z1, "south", s)
        t.p(self.door_x, self.fy, self.z1 + 1, stairs("cobblestone", "north"))
        for y in range(G, self.fy): t.p(self.door_x, y, self.z1 + 1, st("cobblestone"))

    def win(self, wall, k, f=0, row=1, shutters=True, glass="glass", tall=False):
        """Window in the given wall ('south', 'north', 'east', 'west') at coordinate k (x for n/s walls, z for e/w walls)."""
        y = self.w0 + f * (self.wh + 1) + row
        x, z = {"south": (k, self.z1), "north": (k, self.z0), "east": (self.x1, k), "west": (self.x0, k)}[wall]
        if wall == "south" and abs(k - self.door_x) < 2:
            raise ValueError(f"{self.name}: window at x={k} too close to the door at x={self.door_x}")
        put_window(self.t, x, y, z, wall, self.s, shutters, glass=glass, avoid={(self.door_x, self.z1 + 1)})
        if tall: self.t.p(x, y + 1, z, pane(glass))

    def roof(self, **kw):
        t, s = self.t, self.s
        y = self.wtop + 1
        self.ridge = gable_roof(t, self.x0, self.z0, self.x1, self.z1, y, self.axis, s, rng=self.rng, **kw)
        self.beam_cells = beams(t, self.x0, self.z0, self.x1, self.z1, y, self.axis, s)
        return self.ridge

    def gable_window(self, wall, glass="glass"):
        x, z = {"south": (self.xc, self.z1), "north": (self.xc, self.z0), "east": (self.x1, self.zc), "west": (self.x0, self.zc)}[wall]
        self.t.p(x, self.wtop + 3, z, pane(glass))

    def chimney(self, extra=1):
        fx, fz = {"north": (self.xc, self.z0), "west": (self.x0, self.zc)}[self.fire]
        chimney(self.t, fx, fz, self.fy, self.fire, self.ridge + extra, self.rng)

    # ---- placement helpers in room coordinates ---------------------------------------------------------------------------------
    def put(self, a, d, b, dy=0, f=0):
        x, z = self.room(a, d)
        self.t.p(x, self.fy + 1 + dy + f * (self.wh + 1), z, b)

    def ent(self, a, d, kind="npc", f=0):
        x, z = self.room(a, d)
        self.t.ent(x, self.fy + 1 + f * (self.wh + 1), z, ENT[kind])

    def hang(self, a, d, f=0):
        x, z = self.room(a, d)
        y = self.w0 + self.wh - 1 + f * (self.wh + 1)
        self.t.p(x, y, z, lantern(hanging=True))

    def rug(self, a0, a1, d0, d1, colour, border=None):
        for a in range(a0, a1 + 1):
            for d in range(d0, d1 + 1):
                c = border if border and (a in (a0, a1) or d in (d0, d1)) else colour
                self.put(a, d, st(c + "_carpet"))

    def bed(self, a, d, colour):
        """Bed whose head cell is (a, d); the foot is one cell further from the fireplace."""
        x, z = self.room(a, d + 1)
        face = self.toward
        dx, _, dz = DIRV[face]
        self.t.p(x, self.fy + 1, z, bed(colour, face, "foot"))
        self.t.p(x + dx, self.fy + 1, z + dz, bed(colour, face, "head"))

    def table(self, a, d, chairs="nt", mat=None):
        mat = mat or self.s.fence
        x, z = self.room(a, d)
        y = self.fy + 1
        self.t.p(x, y, z, fence(mat)); self.t.p(x, y + 1, z, plate(mat))
        for c in chairs:
            # a chair is a stair whose high side (the back) points away from the table = the same way as the offset
            if c == "t": face = self.tpos
            elif c == "n": face = self.tneg
            elif c == "f": face = self.toward
            else: face = self.away
            dx, _, dz = DIRV[face]
            self.t.p(x + dx, y, z + dz, stairs(mat, face))

    # ---- finish -----------------------------------------------------------------------------------------------------------------
    def finish(self, pad_plants=0.35, jig=True):
        t = self.t
        if jig:
            t.jig(self.door_x, JY, self.sz - 1, "south", f"{NS}:building_entrance", f"{NS}:building_entrance", "minecraft:empty")
        touches(t, G, self.rng, box=(self.x0, self.z0, self.x1, self.z1))
        top = max(y for (_, y, _) in t.b) + 1
        clear_air(t, 0, 0, self.sx - 1, self.sz - 1, G + 1, top)
        scatter_plants(t, 0, 0, self.sx - 1, self.sz - 1, G, pad_plants, self.rng)
        autoconnect_fences(t)
        trim_size(t)
        return t


def trim_size(t):
    t.resolve_entities()
    mx = max(y for (_, y, _) in t.b)
    ey = max([int(e["pos"].v[1].v) + 2 for e in t.entities] + [0])
    t.size = (t.size[0], max(mx + 1, ey), t.size[2])


# =============================================================================================== yard decoration
def yard_front(h, lamp=True):
    t, s = h.t, h.s
    if lamp:
        lx = h.door_x + 2 if h.door_x + 2 < h.sx - 1 else h.door_x - 2
        lamp_post(t, lx, G + 1, h.z1 + 2, s.fence, 2)


def yard_side(h, kind="wood", side="east"):
    t, rng = h.t, h.rng
    x = h.x1 + 1 if side == "east" else h.x0 - 2
    zs = h.z0 + 1
    if kind == "wood":
        woodpile(t, x, G + 1, zs, "z", 4)
    elif kind == "hay":
        hay_stack(t, x, G + 1, zs, rng); hay_stack(t, x, G + 1, zs + 1, rng)
    elif kind == "barrels":
        t.p(x, G + 1, zs, barrel("up")); t.p(x, G + 1, zs + 1, barrel("up")); t.p(x, G + 2, zs, barrel("up"))


# =============================================================================================== interiors
def interior_cabin(h, bed_c, beds=1):
    """One-room home: hearth, bed(s), table, storage.  Works for both fire orientations."""
    s = h.s
    a_l, a_r = -(h.Wi // 2), h.Wi // 2
    dD = h.Di - 1
    h.rug(-1, 1, 1, 2, s.carpet, "white" if s.carpet != "white" else "light_gray")
    h.bed(a_l, 1, bed_c)
    if beds > 1: h.bed(a_r, 1, "light_blue" if bed_c != "light_blue" else "green")
    h.put(a_l, 0, barrel("up"))
    h.table(0, 3, "ntf" if h.Di > 5 else "nt")
    h.put(a_r, dD, st("crafting_table"))
    h.put(a_l, dD, chest(h.tpos))
    h.put(a_r, dD - 1, barrel("up"))
    h.hang(0, 2); h.hang(0, dD - 1)
    h.ent(0, 2, "npc")
    h.ent(1, 3, "child")


# =============================================================================================== pieces
def finish_home(h, *, front=True, side=("wood", "east")):
    if front: yard_front(h)
    if side: yard_side(h, *side)
    return h.finish()


@piece("houses", 5)
def cabin_small():
    h = House("cabin_small", 7, 8, LOG1)
    h.shell(); h.door()
    h.win("south", h.x0 + 1); h.win("south", h.x1 - 1)
    h.win("east", h.zc); h.win("west", h.zc + 1); h.win("north", h.xc + 2)
    h.roof(); h.gable_window("south")
    interior_cabin(h, "brown")
    h.chimney()
    return finish_home(h)


@piece("houses", 5)
def cabin_medium():
    h = House("cabin_medium", 9, 7, LOG1, door_x=8)
    h.shell(); h.door()
    h.win("south", 5); h.win("south", 10)
    h.win("north", 5); h.win("north", 9); h.win("east", h.zc)
    h.roof(); h.gable_window("east")
    interior_cabin(h, "red", beds=2)
    h.chimney()
    return finish_home(h, side=("hay", "east"))


@piece("houses", 3)
def longhouse():
    h = House("longhouse", 7, 15, LOG2)
    h.shell(); h.door()
    for z in (h.z0 + 3, h.z0 + 7, h.z1 - 3):
        h.win("east", z); h.win("west", z)
    h.win("south", h.x0 + 1); h.win("south", h.x1 - 1)
    h.roof(); h.gable_window("south")
    # beds along both side walls
    for d, c in ((1, "red"), (4, "orange")):
        h.bed(-2, d, c); h.bed(2, d, c)
        h.put(-1, d, barrel("up")); h.put(1, d, chest("south" if False else h.tneg))
    h.rug(-1, 1, 6, 9, "brown", "white")
    for d in range(7, 10):
        h.table(0, d, "nt", ) if d == 8 else None
    h.table(0, 7, "nt"); h.table(0, 9, "nt")
    h.put(-2, 8, barrel("up")); h.put(2, 8, st("crafting_table"))
    h.put(-2, h.Di - 1, chest(h.tpos)); h.put(2, h.Di - 1, barrel("up")); h.put(-1, h.Di - 1, barrel("up"))
    for d in (3, 8, 11): h.hang(0, d)
    h.ent(0, 6, "npc"); h.ent(1, 10, "child"); h.ent(-1, 9, "npc")
    h.chimney()
    return finish_home(h, side=("barrels", "east"))


@piece("houses", 4)
def timber_house():
    h = House("timber_house", 9, 7, TIMB1, floors=2, door_x=6, axis="x")
    h.shell(); h.door()
    for x in (4, 8): h.win("south", x); h.win("south", x, f=1)
    h.win("north", 5); h.win("north", 9); h.win("north", 5, f=1); h.win("north", 9, f=1)
    h.win("east", h.zc); h.win("east", h.zc, f=1)
    h.roof(); h.gable_window("east")
    t = h.t
    # ground floor: kitchen / living room
    h.rug(-1, 1, 2, 4, "green", "lime")
    h.table(0, 3, "ntf")
    h.put(-2, 0, barrel("up")); h.put(2, 0, st("smoker", facing="south"))
    h.put(2, 1, st("crafting_table")); h.put(-2, 1, chest(h.tpos)); h.put(-2, 2, barrel("up"))
    h.put(2, h.Di - 1, st("composter", level=3)) if False else None
    h.put(-2, h.Di - 1, st("bookshelf")); h.put(-2, h.Di - 1, st("bookshelf"), dy=1)
    # stairs up: ladder in the north-east corner of the room
    lx, lz = h.room(-2, h.Di - 2)
    ys = h.w0 + h.wh
    t.p(lx, ys, lz, AIR)
    for y in range(h.fy + 1, ys + 2): t.p(lx, y, lz, ladder(h.tpos if False else "south"))
    # second floor: two bedrooms
    h.rug(-1, 1, 2, 4, "brown", "white")
    h.put(-2, 1, bed("blue", h.toward, "foot"), f=1) if False else None
    h.bed(-2, 1, "blue"); h.t  # (ground floor bed removed below)
    return _timber_upper(h)


def _timber_upper(h):
    t = h.t
    # the ground-floor bed call above placed a bed on floor 0: remove it, then furnish floor 1
    for a in (-2,):
        for d in (1, 2):
            x, z = h.room(a, d)
            t.p(x, h.fy + 1, z, AIR)
    h.put(-2, 0, barrel("up"))
    fl = 1
    h.rug(-1, 1, 2, 4, "brown", "white")
    for (a, d, c) in ((-2, 1, "blue"), (2, 1, "light_blue")):
        x, z = h.room(a, d + 1)
        y = h.fy + 1 + fl * (h.wh + 1)
        dx, _, dz = DIRV[h.toward]
        t.p(x, y, z, bed(c, h.toward, "foot")); t.p(x + dx, y, z + dz, bed(c, h.toward, "head"))
    h.put(-1, 0, chest(h.tpos), f=fl) if False else None
    h.put(2, 0, chest(h.tneg if False else h.tpos), f=fl)
    h.put(0, 4, st("lectern", facing=h.away), f=fl)
    h.put(-2, 4, st("bookshelf"), f=fl); h.put(2, 4, barrel("up"), f=fl)
    h.hang(0, 3, f=fl); h.hang(0, 3); h.hang(0, 5)
    h.ent(0, 3, "npc"); h.ent(1, 2, "child"); h.ent(0, 3, "child", f=fl)
    h.chimney()
    # flower boxes under the upper windows (south wall)
    for x in (4, 8):
        t.p(x, h.w0 + 4, h.z1 + 1, trapdoor(h.s.shutters, "south", "bottom", open=False))
        t.p(x, h.w0 + 5, h.z1 + 1, st(h.rng.choice(("poppy", "azure_bluet", "cornflower", "red_tulip"))))
    return finish_home(h, side=("wood", "east"))


@piece("houses", 3)
def hunter_lodge():
    h = House("hunter_lodge", 11, 7, LOG2, door_x=8, axis="x", front=6)
    h.shell(); h.door()
    t = h.t
    h.win("south", 5); h.win("south", 11)
    h.win("north", 5); h.win("north", 9); h.win("east", h.zc)
    h.roof(); h.gable_window("east")
    # interior
    h.rug(-1, 1, 3, 6, "brown", "black")
    h.bed(-2, 1, "green"); h.bed(2, 1, "green")
    h.put(-2, 0, barrel("up")); h.put(2, 0, chest(h.tpos))
    h.put(-2, 4, st("fletching_table")); h.put(-2, 5, st("smoker", facing=h.tpos))
    h.put(2, 3, st("crafting_table")); h.put(2, 5, barrel("up")); h.put(2, 6, barrel("up")); h.put(-2, 6, chest(h.tpos))
    h.table(0, 7, "ntf")
    for d in (2, 6, 8): h.hang(0, d)
    h.ent(0, 5, "warrior"); h.ent(1, 7, "npc")
    # antlers over the door and a hide rack on the porch
    h.chimney()
    # deck in front of the lodge with rail
    for x in range(h.x0, h.x1 + 1):
        for z in (h.z1 + 1, h.z1 + 2):
            if x != h.door_x or z > h.z1 + 1 or True:
                t.p(x, G, z, st("cobblestone")) if False else None
    # woodshed to the side + hide frames
    for x in (h.x0 + 1, h.x0 + 5):
        for y in (G + 1, G + 2): t.p(x, y, h.z1 + 3, fence("dark_oak"))
        t.p(x, G + 3, h.z1 + 3, fence("dark_oak"))
    for x in range(h.x0 + 1, h.x0 + 6): t.p(x, G + 3, h.z1 + 3, fence("dark_oak"))
    for x in (h.x0 + 2, h.x0 + 3, h.x0 + 4):
        t.p(x, G + 2, h.z1 + 3, st(("brown_wool", "white_wool", "gray_wool")[x % 3]))
    t.p(h.x1 + 1, G + 1, h.z1 + 3, st("target"))
    hay_stack(t, h.x1 + 1, G + 1, h.z1 + 4, h.rng) if False else None
    t.p(h.x1 + 1, G + 1, h.z1 + 2, hay("y")); t.p(h.x1 + 1, G + 1, h.z1 + 3, hay("y")); t.p(h.x1 + 1, G + 2, h.z1 + 3, st("target"))
    return finish_home(h, side=("wood", "east"))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from village_preview import preview
    for n in sys.argv[1:] or PIECES:
        t = PIECES[n][0]()
        preview(t, f"/tmp/v_{n}.png")
        print(n, t.size, len(t.b))
