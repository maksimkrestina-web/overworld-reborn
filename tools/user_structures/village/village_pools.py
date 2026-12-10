"""Single source of truth for the jigsaw pools of the beastfolk village (used by the generator, the checker and the preview)."""
POOL_NS = "beastfolk_village"
# pool -> (fallback pool or None, [(template, weight)], projection, processors)
POOLS = {
    "town_centers": (None, [("plaza", 1)], "rigid", "minecraft:empty"),
    "streets": ("terminators", [("street_long", 3), ("street_mid", 4), ("street_short", 1), ("crossroad", 2)], "terrain_matching", "overworld_reborn:beastfolk_street"),
    "terminators": (None, [("street_end_lamp", 3), ("street_end_shrine", 2), ("street_end_oak", 2, "rigid", "minecraft:empty")], "terrain_matching", "overworld_reborn:beastfolk_street"),
    "houses": (None, [("cabin_small", 5), ("cabin_medium", 5), ("longhouse", 3), ("timber_house", 4), ("hunter_lodge", 3), ("smithy", 3),
                      ("granary", 2), ("healer", 3), ("farm", 3), ("animal_pen", 3), ("watchtower", 2), ("woodyard", 3), ("orchard", 2)], "rigid", "minecraft:empty"),
    "landmarks": ("houses", [("great_hall", 1)], "rigid", "minecraft:empty"),
}
START_POOL = "town_centers"
SIZE = 6                 # jigsaw depth
MAX_DIST = 80


def elements(pool):
    """[(template, weight, projection, processors)] with the pool defaults filled in."""
    fb, elems, proj, procs = POOLS[pool]
    out = []
    for e in elems:
        n, w = e[0], e[1]
        out.append((n, w, e[2] if len(e) > 2 else proj, e[3] if len(e) > 3 else procs))
    return out


def projection_of(name):
    for pool in POOLS:
        for n, w, pr, pc in elements(pool):
            if n == name: return pr
    return None
