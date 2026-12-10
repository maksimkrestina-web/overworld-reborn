#!/usr/bin/env python3
"""More buildings for the beastfolk village (smithy, granary, great hall, healer, farm, animal pen, watchtower, woodyard)."""
from village_pieces import *


# =============================================================================================== smithy
@piece("houses", 3)
def smithy():
    h = House("smithy", 9, 7, STONEH, door_x=6, axis="x", front=5)
    h.shell()
    t, s = h.t, h.s
    # open workshop: take out the south wall between the corner posts, keep two piers
    for x in range(h.x0 + 1, h.x1):
        for y in range(h.w0, h.wtop + 1): t.p(x, y, h.z1, AIR)
    for x in (h.x0 + 4,):
        for y in range(h.w0, h.wtop + 1): t.p(x, y, h.z1, log("stripped_spruce_log", "y"))
    for x in range(h.x0 + 1, h.x1):
        if abs(x - h.door_x) > 1 and x != h.x0 + 4: t.p(x, h.w0, h.z1, fence("spruce"))
    # make the north / east wall of the forge a bit lower & airy: window slits
    h.win("north", 5); h.win("north", 9); h.win("east", h.zc)
    # steps at the open front
    t.p(h.door_x, h.fy, h.z1 + 1, stairs("cobblestone", "north"))
    for y in range(G, h.fy): t.p(h.door_x, y, h.z1 + 1, st("cobblestone"))
    h.roof(moss=0.3); h.gable_window("east")
    # forge furniture
    h.put(-2, 0, st("lava_cauldron")); h.put(2, 0, st("water_cauldron", level=3))
    h.put(-2, 1, st("blast_furnace", facing=h.away, lit=False)); h.put(2, 1, st("furnace", facing=h.away, lit=False))
    h.put(-2, 2, st("smithing_table")) if False else None
    h.put(0, 3, st("anvil", facing=h.tpos))
    h.put(-2, 4, st("grindstone", face="wall", facing=h.tneg if False else "north")) if False else None
    h.put(-2, 4, st("grindstone", face="floor", facing="north"))
    h.put(2, 4, st("smithing_table")); h.put(2, 5, barrel("up")); h.put(2, 6, chest(h.tneg))
    h.put(-2, 6, barrel("up")); h.put(-2, 5, barrel("up"))
    h.put(0, 6, st("stripped_spruce_log", axis="y")) if False else None
    for d in (2, 5): h.hang(0, d)
    h.rug(-1, 1, 1, 1, "gray")
    h.ent(0, 5, "npc"); h.ent(1, 2, "warrior")
    h.chimney(extra=2)
    # outside: weapon rack + water trough + coal / log stack
    x, z = h.x1 + 1, h.z0 + 1
    t.p(x, G + 1, z, st("water_cauldron", level=3)); t.p(x, G + 1, z + 1, barrel("up")); t.p(x, G + 1, z + 2, st("anvil", facing="north"))
    for xx in (h.x0 + 1, h.x0 + 2):
        t.p(xx, G + 1, h.z1 + 3, fence("spruce")); t.p(xx, G + 2, h.z1 + 3, st("target") if xx == h.x0 + 2 else fence("spruce"))
    return finish_home(h, side=("wood", "west"))


# =============================================================================================== granary
@piece("houses", 2)
def granary():
    h = House("granary", 5, 5, BIRCHS, axis="z", front=7, stilts=2, door_x=None)
    t, s, rng = h.t, h.s, h.rng
    # stilts
    for x in range(h.x0, h.x1 + 1):
        for z in range(h.z0, h.z1 + 1):
            edge = x in (h.x0, h.x1) or z in (h.z0, h.z1)
            if edge and (x in (h.x0, h.x1, h.xc)) and (z in (h.z0, h.z1, h.zc)):
                for y in range(G, h.fy): t.p(x, y, z, log("stripped_oak_log", "y") if y > G else st("cobblestone"))
            t.p(x, h.fy, z, log(s.trim, "x") if edge else st("spruce_planks"))
    h.shell(plinth=False)
    h.door()
    # remove plinth steps that House.door() adds for ground floors and build a landing + stairs instead
    for y in range(G, h.fy + 1): t.p(h.door_x, y, h.z1 + 1, AIR)
    t.p(h.door_x, h.fy, h.z1 + 1, st("spruce_planks"))
    for dx in (-1, 1): t.p(h.door_x + dx, h.fy + 1, h.z1 + 1, fence(s.fence))
    for k in range(3):
        y = G + 3 - k
        t.p(h.door_x, y, h.z1 + 2 + k, stairs("spruce", "north"))
        for yy in range(G + 1, y): t.p(h.door_x, yy, h.z1 + 2 + k, st("spruce_planks"))
        if k < 3:
            for dx in (-1, 1): t.p(h.door_x + dx, y + 1, h.z1 + 2 + k, fence(s.fence)) if False else None
    h.win("east", h.zc); h.win("west", h.zc); h.win("north", h.xc)
    h.roof(); h.gable_window("south")
    # contents: hay, barrels (the room is 3 x 3: a = -1..1, d = 0..2, door in the middle of d = 3)
    for a, d in ((-1, 0), (0, 0), (1, 0), (-1, 1), (1, 1)):
        h.put(a, d, hay("y"))
    h.put(-1, 0, hay("y"), dy=1); h.put(0, 0, hay("y"), dy=1)
    h.put(1, 2, barrel("up", loot=LOOT)); h.put(-1, 2, chest(h.tpos))
    h.hang(0, 1)
    # open under-floor store
    for x, z in ((h.xc - 1, h.z0 + 1), (h.xc + 1, h.z0 + 1)): t.p(x, G + 1, z, barrel("up"))
    t.p(h.xc, G + 1, h.z0 + 1, hay("y")); t.p(h.xc - 1, G + 1, h.zc + 1, hay("y"))
    h.ent(0, 3, "child")
    yard_front(h)
    return h.finish()


# =============================================================================================== great hall
@piece("landmarks", 1)
def great_hall():
    h = House("great_hall", 13, 9, TIMB2, axis="x", wall_h=4, front=6, side=4)
    h.shell(); h.door()
    t, s = h.t, h.s
    for x in (h.x0 + 3, h.x1 - 3): h.win("south", x, tall=True); h.win("north", x, tall=True)
    h.win("north", h.xc, tall=True); h.win("south", h.xc + 3, tall=True) if False else None
    h.win("east", h.zc, tall=True)
    h.roof(moss=0.12); h.gable_window("east");
    # hanging sign (banner) over the door
    t.p(h.door_x, h.w0 + 3, h.z1 + 1, wall_banner("red", "south"))
    # benches on the porch
    for dx in (-3, 3):
        t.p(h.door_x + dx, G + 1, h.z1 + 1, stairs("spruce", "north"))
        t.p(h.door_x + dx + (1 if dx < 0 else -1), G + 1, h.z1 + 1, barrel("up"))
    # --- interior ------------------------------------------------------------------------------
    h.rug(-1, 1, 2, 8, "red", "white") if False else None
    for ta in (-2, 2):
        for d in range(2, 8):
            h.put(ta, d, fence("spruce")); h.put(ta, d, plate("spruce"), dy=1)
    for d in (2, 4, 6):
        h.put(-3, d, stairs("spruce", h.tneg)); h.put(-1, d, stairs("spruce", h.tpos))
        h.put(3, d, stairs("spruce", h.tpos)); h.put(1, d, stairs("spruce", h.tneg))
    # bar along the east end
    for a in range(-2, 3):
        h.put(a, 9, barrel("up") if a % 2 == 0 else log("stripped_spruce_log", "y" if False else "x" if h.fire == "north" else "z"))
        h.put(a, 9, slab("spruce", "top") if False else lantern(False) if a == 0 else st("potted_fern") if a in (-2, 2) else AIR, dy=1)
    for a in range(-3, 4):
        h.put(a, 10, st("bookshelf") if abs(a) < 3 else barrel("up"))
        h.put(a, 10, st("bookshelf") if abs(a) < 3 else AIR, dy=1)
    h.put(-3, 9, st("brewing_stand")) if False else None
    h.put(-3, 8, chest(h.tpos)); h.put(3, 8, chest(h.tneg)); h.put(3, 9, st("cauldron")); h.put(-3, 9, st("brewing_stand"))
    # hearth side props
    h.put(-3, 0, barrel("up")); h.put(3, 0, barrel("up")); h.put(-3, 1, st("composter", level=2)) if False else None
    for d in (2, 5, 8): h.hang(0, d); h.hang(-2, d + (1 if d == 5 else 0)) if False else None
    for d in (3, 7): h.hang(-2, d); h.hang(2, d)
    h.ent(0, 10, "npc"); h.ent(1, 4, "npc"); h.ent(-1, 6, "warrior"); h.ent(0, 3, "child")
    h.chimney(extra=2)
    t.p(h.xc, G + 1, h.z0 - 1, barrel("up")); t.p(h.xc + 1, G + 1, h.z0 - 1, barrel("up"))
    yard_front(h)
    return h.finish()


# =============================================================================================== healer
@piece("houses", 3)
def healer():
    h = House("healer", 7, 7, BIRCHS, axis="z", side=6, front=5)
    h.shell(); h.door()
    t, s, rng = h.t, h.s, h.rng
    h.win("south", h.x0 + 1); h.win("south", h.x1 - 1); h.win("east", h.zc); h.win("west", h.zc); h.win("north", h.xc)
    h.roof(moss=0.4); h.gable_window("south")
    h.rug(-1, 1, 1, 3, "green", "lime")
    h.bed(-2, 1, "white")
    h.put(-2, 0, st("potted_fern")); h.put(-2, 0, AIR) if False else None
    h.put(-2, 0, barrel("up"))
    h.put(2, 0, st("brewing_stand")); h.put(2, 1, st("cauldron")); h.put(2, 2, st("lectern", facing=h.tneg)); h.put(2, 3, st("bookshelf"))
    h.put(-2, h.Di - 1, chest(h.tpos)); h.put(2, h.Di - 1, st("potted_lily_of_the_valley")); h.put(1, h.Di - 1, barrel("up"))
    h.table(0, 3, "nt")
    h.hang(0, 2); h.hang(0, 4)
    h.ent(0, 3, "npc")
    h.chimney()
    # herb garden on the east side
    gx0, gz0 = h.x1 + 2, h.z0
    for gx in range(gx0, gx0 + 4):
        for gz in range(gz0, gz0 + 6):
            t.p(gx, G, gz, st("grass_block", snowy=False) if gz % 2 == 0 else st("coarse_dirt") if False else st("podzol", snowy=False))
    for gz in range(gz0, gz0 + 6):
        r = rng.random()
        for gx in range(gx0, gx0 + 4):
            if gz % 2 == 1: continue
            kind = ("lilac", "peony", "rose_bush")[gx % 3]
            if gx == gx0 + 1: t.p(gx, G + 1, gz, st("sweet_berry_bush", age=3))
            elif gx == gx0 + 3: t.p(gx, G + 1, gz, st("fern"))
            else:
                t.p(gx, G + 1, gz, st(kind, half="lower")); t.p(gx, G + 2, gz, st(kind, half="upper"))
    for gz in range(gz0, gz0 + 6):
        for gx in range(gx0, gx0 + 4):
            if gz % 2 == 1: t.p(gx, G + 1, gz, st(rng.choice(("lily_of_the_valley", "cornflower", "azure_bluet", "oxeye_daisy", "short_grass"))))
    for gx in range(gx0 - 1, gx0 + 5):
        for gz in (gz0 - 1, gz0 + 6):
            t.p(gx, G + 1, gz, fence("birch"))
    for gz in range(gz0, gz0 + 6): t.p(gx0 + 4, G + 1, gz, fence("birch"))
    for z in (gz0 + 1, gz0 + 3, gz0 + 5):
        t.p(gx0 + 4, G + 2, z, st("beehive", facing="west", honey_level=rng.choice((0, 2, 5))))
    t.ent(gx0 + 3, G + 2, gz0 + 1, "minecraft:bee"); t.ent(gx0 + 3, G + 2, gz0 + 3, "minecraft:bee")
    # west side: drying rack with herbs
    for x in (h.x0 - 3, h.x0 - 1): t.p(x, G + 1, h.zc, fence("birch")); t.p(x, G + 2, h.zc, fence("birch"))
    for x in (h.x0 - 3, h.x0 - 2, h.x0 - 1): t.p(x, G + 3, h.zc, fence("birch"))
    t.p(h.x0 - 2, G + 2, h.zc, st("hanging_roots"))
    yard_front(h)
    return h.finish()


# =============================================================================================== open-air pieces (no house frame)
def open_pad(name, sx, sz, sy, seed=None):
    t = VT(name, sx, sy, sz, seed=seed or (zlib.crc32(name.encode()) & 0xFFFF), ground=G)
    lawn(t, 0, 0, sx - 1, sz - 1, G, rng=t.rng)
    return t


def open_finish(t, door_x, sz, *, plants=0.3, box=None):
    t.jig(door_x, JY, sz - 1, "south", f"{NS}:building_entrance", f"{NS}:building_entrance", "minecraft:empty")
    touches(t, G, t.rng, box=box, logs=1, vine_rows=(2, 8))
    top = max(y for (_, y, _) in t.b) + 1
    clear_air(t, 0, 0, t.size[0] - 1, t.size[2] - 1, G + 1, top)
    scatter_plants(t, 0, 0, t.size[0] - 1, t.size[2] - 1, G, plants, t.rng)
    autoconnect_fences(t)
    trim_size(t)
    return t


def fenced(t, x0, z0, x1, z1, mat="spruce", gate=None, y=G + 1):
    """Rectangular fence with an optional fence gate at (gx, side) -> gate = (x, z)."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                t.p(x, y, z, fence(mat))
    if gate: t.p(gate[0], y, gate[1], st(mat + "_fence_gate", facing="north", open=False))


def scarecrow(t, x, y, z):
    t.p(x, y, z, fence("oak")); t.p(x, y + 1, z, hay("y"))
    t.p(x, y + 2, z, st("carved_pumpkin", facing="south"))
    t.p(x - 1, y + 1, z, fence("oak")); t.p(x + 1, y + 1, z, fence("oak"))
    t.p(x, y + 3, z, banner("brown", 0)) if False else None


@piece("houses", 3)
def farm():
    sx, sz = 19, 17
    t = open_pad("farm", sx, sz, 12)
    rng = t.rng
    dx = 9                                     # centre column / door column
    # field 15 x 9 in rows separated by water
    fx0, fz0, fx1, fz1 = 2, 2, 16, 10
    fenced(t, fx0 - 1, fz0 - 1, fx1 + 1, fz1 + 1, "spruce", gate=(dx, fz1 + 1))
    for x in range(fx0, fx1 + 1):
        for z in range(fz0, fz1 + 1):
            if z in (fz0 + 3, fz0 + 6) and x not in (dx,):
                t.p(x, G, z, st("water", level=0)); t.p(x, G + 1, z, AIR)
            elif z in (fz0 + 3, fz0 + 6):
                t.p(x, G, z, st("dirt_path")); 
            else:
                t.p(x, G, z, st("farmland", moisture=7))
                row = (z - fz0) // 3
                crop = ("wheat", "carrots", "potatoes")[row % 3] if row < 3 else "wheat"
                if x == dx: t.p(x, G, z, st("dirt_path")); continue
                t.p(x, G + 1, z, st(crop, age=rng.randint(5, 7)))
    # centre aisle path / stepping logs
    scarecrow(t, 4, G + 1, 5) if t.n(4, G, 5) != "water" else None
    scarecrow(t, 14, G + 1, fz0 + 4) if False else None
    # tool shed table and stacks next to the field
    t.p(1, G + 1, 12, hay("y")); t.p(2, G + 1, 12, hay("y")); t.p(1, G + 2, 12, hay("y"))
    t.p(16, G + 1, 12, barrel("up")); t.p(17, G + 1, 12, st("composter", level=5)); t.p(17, G + 1, 13, barrel("up"))
    t.p(dx - 3, G + 1, 13, st("water_cauldron", level=3))
    lamp_post(t, dx + 2, G + 1, 13, "spruce", 2)
    lamp_post(t, 0, G + 1, 1, "spruce", 2)
    for z in range(fz1 + 2, sz): path_cell(t, dx, G, z, rng)
    t.ent(dx + 2, G + 1, 5, f"{NS}:beastfolk"); t.ent(dx - 2, G + 1, 8, f"{NS}:beastfolk_child")
    return open_finish(t, dx, sz)


@piece("houses", 3)
def animal_pen():
    sx, sz = 19, 17
    t = open_pad("animal_pen", sx, sz, 12)
    rng = t.rng
    dx = 9
    x0, z0, x1, z1 = 2, 2, 16, 11
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            t.p(x, G, z, rng.choice((st("podzol", snowy=False), st("coarse_dirt"), st("grass_block", snowy=False), st("dirt"))))
    fenced(t, x0, z0, x1, z1, "oak", gate=(dx, z1))
    # shelter along the north fence: posts + slab roof + hay
    for x in (x0 + 1, x0 + 7, x0 + 13): 
        for y in (G + 1, G + 2, G + 3): t.p(x, y, z0 + 1, log("stripped_oak_log", "y") if False else fence("oak"))
    for x in range(x0 + 1, x0 + 14):
        for z in (z0 + 1, z0 + 2, z0 + 3): t.p(x, G + 4, z, slab("spruce", "bottom"))
    for x in range(x0 + 1, x0 + 14, 2): t.p(x, G + 1, z0 + 1, hay("y"))
    for x in (x0 + 3, x0 + 4, x0 + 10): t.p(x, G + 1, z0 + 2, hay("y"))
    for x in (x0 + 7, x0 + 13):
        for z in (z0 + 3,):
            for y in (G + 1, G + 2, G + 3): t.p(x, y, z, fence("oak"))
    t.p(x0 + 6, G + 4, z0 + 1, lantern(hanging=True)) if False else None
    t.p(x0 + 7, G + 3, z0 + 2, lantern(hanging=True)) if False else None
    # trough
    for x in (x1 - 4, x1 - 3, x1 - 2): t.p(x, G + 1, z1 - 2, trapdoor("oak", "south", "bottom", False) if False else st("oak_slab", type="bottom"))
    t.p(x1 - 3, G, z1 - 2, st("water", level=0)) if False else None
    t.p(x1 - 3, G + 1, z1 - 2, st("water_cauldron", level=3))
    t.p(x0 + 2, G + 1, z1 - 2, hay("y")); t.p(x0 + 3, G + 1, z1 - 2, hay("y"))
    # animals
    for (x, z, e, extra) in ((6, 7, "minecraft:sheep", {"Color": Tag(BYTE, 0)}), (8, 8, "minecraft:sheep", {"Color": Tag(BYTE, 0)}),
                             (12, 7, "minecraft:sheep", {"Color": Tag(BYTE, 7)}), (14, 8, "minecraft:cow", {}),
                             (5, 9, "minecraft:pig", {}), (11, 9, "minecraft:pig", {}), (7, 5, "minecraft:chicken", {}), (13, 5, "minecraft:chicken", {}),
                             (10, 6, "minecraft:chicken", {})):
        t.ent(x, G + 1, z, e, **extra)
    t.ent(dx, G + 1, z1 + 2, f"{NS}:beastfolk_child")
    for z in range(z1 + 1, sz): path_cell(t, dx, G, z, rng)
    lamp_post(t, dx + 2, G + 1, 13, "oak", 2)
    return open_finish(t, dx, sz)


@piece("houses", 2)
def watchtower():
    sx, sz = 15, 15
    t = open_pad("watchtower", sx, sz, 26)
    rng = t.rng
    x0, z0, x1, z1 = 5, 5, 9, 9
    xc, zc = 7, 7
    # stone base 5x5, three-high log room, open timber frame above
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            t.p(x, G, z, st("cobblestone")); t.p(x, G + 1, z, st("mossy_cobblestone") if x in (x0, x1) or z in (z0, z1) else st("spruce_planks"))
    for y in range(G + 2, G + 12):
        for (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            t.p(x, y, z, log("stripped_spruce_log", "y"))
    for y in range(G + 2, G + 5):                           # walls of the ground room
        for x in range(x0 + 1, x1):
            for z in (z0, z1): t.p(x, y, z, st("spruce_planks") if y != G + 3 or x == xc and z == z0 else st("spruce_planks"))
        for z in range(z0 + 1, z1):
            for x in (x0, x1): t.p(x, y, z, st("spruce_planks"))
    # cross braces higher up
    for y in (G + 6, G + 8):
        for x in range(x0 + 1, x1): t.p(x, y, z0, log("spruce_log", "x")); t.p(x, y, z1, log("spruce_log", "x"))
        for z in range(z0 + 1, z1): t.p(x0, y, z, log("spruce_log", "z")); t.p(x1, y, z, log("spruce_log", "z"))
    for y in (G + 7,):
        for x in range(x0 + 1, x1):
            t.p(x, y, z0, fence("spruce")); t.p(x, y, z1, fence("spruce"))
        for z in range(z0 + 1, z1):
            t.p(x0, y, z, fence("spruce")); t.p(x1, y, z, fence("spruce"))
    # door in the south wall
    put_door(t, xc, G + 2, z1, "south", Style(door="spruce"))
    t.p(xc, G + 1, z1 + 1, stairs("cobblestone", "north"))
    for z in range(z1 + 1, sz): path_cell(t, xc, G, z, rng)
    # window slits
    t.p(x0, G + 3, zc, pane()); t.p(x1, G + 3, zc, pane()); t.p(xc, G + 3, z0, pane())
    # platform at G+9 (floor y), railing, hole for the ladder
    py = G + 9
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1): t.p(x, py, z, st("spruce_planks"))
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1):
                t.p(x, py, z, st("spruce_planks"))
                t.p(x, py + 1, z, fence("spruce"))
    t.p(xc, py, zc, AIR)
    lx, lz = xc, z0 + 1
    for y in range(G + 2, py + 2): t.p(lx, y, lz, ladder("south"))
    t.p(lx, py, lz, AIR)
    # ceiling of the ground room has a hatch at the ladder
    t.p(lx, G + 5, lz, AIR)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) != (lx, lz): t.p(x, G + 5, z, st("spruce_planks"))
    # roof: pyramid of stairs on four posts
    ry = py + 5
    for x in (x0 - 1, x1 + 1):
        for z in (z0 - 1, z1 + 1):
            for y in range(py + 1, ry): t.p(x, y, z, log("stripped_spruce_log", "y") if y == py + 1 else fence("spruce"))
    lo, hi = x0 - 2, x1 + 2
    y = ry
    while lo < hi:
        for x in range(lo, hi + 1):
            for z in range(lo, hi + 1):
                edge_x, edge_z = x in (lo, hi), z in (lo, hi)
                if not (edge_x or edge_z): continue
                if x == lo: face = "east"
                elif x == hi: face = "west"
                elif z == lo: face = "south"
                else: face = "north"
                t.p(x, y, z, stairs("dark_oak", face))
        lo += 1; hi -= 1; y += 1
    t.p((lo + hi) // 2 if lo == hi else xc, y, zc, slab("dark_oak", "bottom")) if lo >= hi else None
    if lo == hi: t.p(lo, y, lo, slab("dark_oak", "bottom"))
    # contents
    t.p(x0 + 1, py + 1, z1 - 1, st("bell", attachment="floor", facing="north", powered=False)) if False else None
    t.p(x1 - 1, py + 1, z0 + 1, barrel("up")); t.p(x1 - 1, py + 1, z0 + 2, chest("west", LOOT))
    t.p(x0 + 1, py + 1, z1 - 1, lantern()) if False else None
    t.p(xc, py + 4, zc, lantern(hanging=True))
    t.p(x0 + 1, G + 2, z0 + 1, barrel("up")); t.p(x1 - 1, G + 2, z0 + 1, chest("west", LOOT))
    t.p(x0 + 1, G + 2, zc, bed("red", "east", "foot")); t.p(x0 + 2, G + 2, zc, bed("red", "east", "head")) if False else None
    t.p(xc, G + 2, zc, st("crafting_table")) if False else None
    t.p(x0 + 1, G + 2, z1 - 1, hay("y"))
    t.ent(x1 - 1, py + 1, z1 - 1, f"{NS}:beastfolk_warrior"); t.ent(x0 + 1, py + 1, z0 + 1, f"{NS}:beastfolk_warrior")
    t.ent(xc, G + 2, zc + 1, f"{NS}:beastfolk")
    lamp_post(t, xc + 2, G + 1, z1 + 2, "spruce", 2)
    # bushes round the base
    for (x, z) in ((x0 - 1, z1 + 1), (x1 + 1, z0 - 1), (x0 - 1, z0 - 1)): bush(t, x, G + 1, z, rng, big=True)
    return open_finish(t, xc, sz)


@piece("houses", 3)
def woodyard():
    h = House("woodyard", 11, 7, LOG2, axis="x", front=5)
    t, s, rng = h.t, h.s, h.rng
    # open shed: corner / mid posts, floor stays lawn / podzol, gable roof
    for x in (h.x0, h.x0 + 5, h.x1):
        for z in (h.z0, h.z1):
            for y in range(G + 1, h.wtop + 1): t.p(x, y, z, log("stripped_spruce_log", "y"))
            t.p(x, G, z, st("cobblestone"))
    for x in range(h.x0, h.x1 + 1):
        for z in range(h.z0, h.z1 + 1):
            if (x, z) not in ((h.x0, h.z0),):
                if rng.random() < 0.7: t.p(x, G, z, st("podzol", snowy=False) if rng.random() < 0.5 else st("coarse_dirt"))
    h.roof(moss=0.35)
    for z in range(h.z0 + 1, h.z1): t.p(h.x0, h.wtop, z, log("spruce_log", "z")); t.p(h.x1, h.wtop, z, log("spruce_log", "z"))
    for x in range(h.x0 + 1, h.x1): t.p(x, h.wtop, h.z0, log("spruce_log", "x")); t.p(x, h.wtop, h.z1, log("spruce_log", "x"))
    # woodpiles along the north wall (3 rows high) and the west end
    woodpile(t, h.x0 + 1, G + 1, h.z0 + 0, "x", 9, rows=2) if False else None
    for x in range(h.x0 + 1, h.x1):
        for z in (h.z0, h.z0 + 1):
            for y in range(G + 1, G + 4 if x % 3 else G + 3): t.p(x, y, z, log("oak_log" if (x + z + y) % 3 else "spruce_log", "x" if False else "z"))
    for z in range(h.z0 + 2, h.z0 + 5):
        for y in (G + 1, G + 2): t.p(h.x1 - 1, y, z, log("birch_log", "x"))
    # saw bench, chopping stumps, barrels
    t.p(h.xc, G + 1, h.zc + 1, st("stonecutter", facing="south")) if False else t.p(h.xc, G + 1, h.zc + 1, st("stonecutter", facing="south"))
    t.p(h.xc + 2, G + 1, h.zc + 1, log("oak_log", "y")); t.p(h.xc + 3, G + 1, h.zc + 2, log("oak_log", "y"))
    t.p(h.xc - 2, G + 1, h.z1 - 1, barrel("up")); t.p(h.xc - 3, G + 1, h.z1 - 1, barrel("up"))
    t.p(h.x1 - 1, G + 1, h.z1 - 1, chest("west", LOOT))
    t.p(h.xc, h.wtop - 1, h.zc, lantern(hanging=True)) if False else None
    for x in (h.xc - 2, h.xc + 2): t.p(x, h.wtop - 0, h.zc, lantern(hanging=True)) if False else None
    for (x, z) in ((h.xc - 2, h.zc), (h.xc + 3, h.zc)): t.p(x, h.w0 + 1, z, lantern(hanging=True))
    t.ent(h.xc - 1, G + 1, h.zc + 2, f"{NS}:beastfolk"); t.ent(h.xc + 1, G + 1, h.z1 + 2, f"{NS}:beastfolk_child")
    # stacks of cut logs in the yard + a felled log
    for dz in range(3): t.p(h.x1 + 2, G + 1, h.z0 + dz + 1, log("oak_log", "z"))
    for dz in range(3): t.p(h.x1 + 2, G + 2, h.z0 + dz + 1, log("oak_log", "z")) if dz == 1 else None
    yard_front(h)
    return h.finish()


@piece("houses", 2)
def orchard():
    sx, sz = 19, 17
    t = open_pad("orchard", sx, sz, 14)
    rng = t.rng
    dx = 9
    fenced(t, 1, 1, 17, 11, "oak", gate=(dx, 11))
    for (x, z, kind) in ((4, 4, "oak"), (9, 4, "azalea"), (14, 4, "oak"), (6, 8, "birch"), (12, 8, "oak")):
        tree(t, x, G + 1, z, kind, h=rng.choice((5, 6)), rng=rng)
        for ddx, ddz in ((1, 1), (-1, 1), (1, -1)):
            if rng.random() < 0.5: t.p(x + ddx * 2, G + 1, z + ddz, st("sweet_berry_bush", age=3))
    for z in range(11, sz): path_cell(t, dx, G, z, rng)
    for x in (3, 15): t.p(x, G + 1, 10, hay("y"))
    t.p(dx - 2, G + 1, 10, stairs("spruce", "north")); t.p(dx + 2, G + 1, 10, stairs("spruce", "north"))
    t.p(dx, G + 1, 6, st("beehive", facing="south", honey_level=3)) if False else None
    t.p(2, G + 1, 2, fence("oak")); t.p(2, G + 2, 2, st("beehive", facing="east", honey_level=4))
    t.p(16, G + 1, 2, fence("oak")); t.p(16, G + 2, 2, st("beehive", facing="west", honey_level=2))
    t.ent(3, G + 1, 2, "minecraft:bee"); t.ent(15, G + 1, 3, "minecraft:bee")
    t.ent(dx + 1, G + 1, 7, f"{NS}:beastfolk"); t.ent(dx - 2, G + 1, 9, f"{NS}:beastfolk_child")
    lamp_post(t, dx + 3, G + 1, 13, "oak", 2)
    return open_finish(t, dx, sz)
