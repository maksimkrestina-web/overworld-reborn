#!/usr/bin/env python3
"""Static checks of the generated village (no Minecraft needed)."""
import collections, gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbtio
import village_pieces as VP, village_pieces2, village_streets as VS
import village_assemble as A
from village_pools import POOLS, POOL_NS, START_POOL, SIZE, elements, projection_of
from village_lib import _DEF, DIRV, OPP

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "village_out")
NS = "overworld_reborn"
KNOWN_ENT = {f"{NS}:beastfolk", f"{NS}:beastfolk_warrior", f"{NS}:beastfolk_child", "minecraft:sheep", "minecraft:pig", "minecraft:cow",
             "minecraft:chicken", "minecraft:bee"}
problems = []


def bad(msg):
    problems.append(msg); print("  PROBLEM:", msg)


# ------------------------------------------------------------------------------------------------ 1. files / pools
def check_files(templates):
    base = os.path.join(OUT, "data", NS)
    for pool, (fb, elems, proj, procs) in POOLS.items():
        pj = json.load(open(os.path.join(base, "worldgen/template_pool", POOL_NS, pool + ".json")))
        if fb and fb not in POOLS: bad(f"pool {pool}: fallback {fb} missing")
        for n, w, _pr, _pc in elements(pool):
            if n not in templates: bad(f"pool {pool}: template {n} not built")
            if not os.path.exists(os.path.join(base, "structure", POOL_NS, n + ".nbt")): bad(f"template file {n}.nbt missing")
        if pj["fallback"] != (f"{NS}:{POOL_NS}/{fb}" if fb else "minecraft:empty"): bad(f"pool {pool}: fallback json")
    used = {e[0] for fb, el, p, pr in POOLS.values() for e in el}
    for n in templates:
        if n not in used: bad(f"template {n} is not in any pool")
    sj = json.load(open(os.path.join(base, "worldgen/structure/forest_shrine.json")))
    assert sj["start_pool"] == f"{NS}:{POOL_NS}/{START_POOL}"
    for f in os.listdir(os.path.join(base, "worldgen/template_pool", POOL_NS)): json.load(open(os.path.join(base, "worldgen/template_pool", POOL_NS, f)))
    json.load(open(os.path.join(base, "worldgen/processor_list/beastfolk_street.json")))
    print("files / pools ok")


# ------------------------------------------------------------------------------------------------ 2. blocks & entities & jigsaws (from the written .nbt)
def check_nbt(name, projection):
    d = nbtio.plain(nbtio.load(os.path.join(OUT, "data", NS, "structure", POOL_NS, name + ".nbt")))
    sx, sy, sz = d["size"]
    pal = d["palette"]
    for p in pal:
        n = p["Name"][10:]
        dd = _DEF.get(n)
        if n == "air": continue
        if dd is None: bad(f"{name}: unknown block {n}"); continue
        props = p.get("Properties", {})
        for k, v in props.items():
            if k not in dd["props"] or str(v) not in dd["props"][k]: bad(f"{name}: {n} bad property {k}={v}")
        for k in dd["props"]:
            if k not in props: bad(f"{name}: {n} missing property {k}")
    cells = {}
    jig = []
    for b in d["blocks"]:
        x, y, z = b["pos"]
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz): bad(f"{name}: block outside size {b['pos']}")
        p = pal[b["state"]]
        cells[(x, y, z)] = (p["Name"][10:], p.get("Properties", {}), b.get("nbt"))
        if p["Name"] == "minecraft:jigsaw":
            n = b["nbt"]
            jig.append(((x, y, z), p["Properties"]["orientation"], n))
    for e in d["entities"]:
        eid = e["nbt"]["id"]
        if eid not in KNOWN_ENT: bad(f"{name}: unknown entity {eid}")
        bx, by, bz = e["blockPos"]
        if not (0 <= bx < sx and 0 <= by < sy and 0 <= bz < sz): bad(f"{name}: entity outside {e['blockPos']}")
        if "PersistenceRequired" not in e["nbt"]: bad(f"{name}: entity without PersistenceRequired")
        c = cells.get((bx, by, bz))
        if c and c[0] not in ("air", "short_grass", "fern", "tall_grass", "dandelion", "poppy", "cornflower", "azure_bluet", "oxeye_daisy", "lily_of_the_valley",
                              "leaf_litter", "red_carpet", "white_carpet", "brown_carpet", "green_carpet", "black_carpet", "gray_carpet") and not c[0].endswith("_carpet") \
                and not c[0].endswith("_door") and "banner" not in c[0] and not c[0].endswith("_pressure_plate") and c[0] not in ("wheat", "carrots", "potatoes", "sweet_berry_bush", "jigsaw", "moss_carpet", "vine", "red_mushroom", "brown_mushroom"):
            bad(f"{name}: entity {eid} inside block {c[0]} at {e['blockPos']}")
        below = cells.get((bx, by - 1, bz))
        if below is None and by > 1: bad(f"{name}: entity {eid} at {e['blockPos']} stands over nothing")
    # jigsaw sanity
    for (pos, ori, n) in jig:
        front = ori.split("_")[0]
        if front not in DIRV: bad(f"{name}: jigsaw {pos} bad orientation {ori}")
        for k in ("name", "target", "pool", "final_state", "joint"):
            if k not in n: bad(f"{name}: jigsaw {pos} missing {k}")
        if n["pool"] != "minecraft:empty":
            pn = n["pool"].replace(f"{NS}:{POOL_NS}/", "")
            if pn not in POOLS: bad(f"{name}: jigsaw {pos} pool {n['pool']} unknown")
        fs = n["final_state"].replace("minecraft:", "")
        if fs not in _DEF: bad(f"{name}: jigsaw final_state {fs}")
        x, y, z = pos
        edge = {"north": z == 0, "south": z == sz - 1, "west": x == 0, "east": x == sx - 1}[front]
        if not edge: bad(f"{name}: jigsaw {pos} front {front} is not on the template edge")
    return d, cells, jig, (sx, sy, sz)


# ------------------------------------------------------------------------------------------------ 3. walkability
SOFT = ("air", "short_grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy", "azure_bluet", "cornflower", "oxeye_daisy", "lily_of_the_valley",
        "allium", "red_tulip", "white_tulip", "pink_tulip", "leaf_litter", "vine", "ladder", "jigsaw", "moss_carpet", "sweet_berry_bush", "wheat", "carrots",
        "potatoes", "beetroots", "red_mushroom", "brown_mushroom", "lilac", "peony", "rose_bush", "hanging_roots", "water")


def soft(n):
    if n is None: return True
    return n in SOFT or n.endswith("_carpet") or n.endswith("_door") or n.endswith("_pressure_plate") or n.endswith("_fence_gate") or "banner" in n \
        or n.startswith("potted") or n.endswith("_wall_sign") or n.endswith("_trapdoor") and False


def walk(cells, size, start, ground_y):
    sx, sy, sz = size

    def nm(x, y, z):
        c = cells.get((x, y, z))
        if c is None: return "air" if y > ground_y else "stone"
        return c[0]

    def passable(x, y, z): return soft(nm(x, y, z)) and nm(x, y, z) != "water"

    def solid_below(x, y, z):
        n = nm(x, y - 1, z)
        return not soft(n) or n in ("ladder",) or n.endswith("_pressure_plate") and False

    def valid(x, y, z):
        if not (-2 <= x < sx + 2 and -2 <= z < sz + 2 and -1 <= y < sy): return False
        if not (passable(x, y, z) and passable(x, y + 1, z)): return False
        return solid_below(x, y, z) or nm(x, y, z) == "ladder" or nm(x, y - 1, z) == "ladder"

    seen = {start}; q = collections.deque([start])
    while q:
        x, y, z = q.popleft()
        here_ladder = nm(x, y, z) == "ladder"
        nxt = []
        if here_ladder:
            nxt += [(x, y + 1, z), (x, y - 1, z)]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (1, 0, -1, -2, -3):
                nx, ny, nz = x + dx, y + dy, z + dz
                if dy == 1 and not passable(x, y + 2, z): continue
                if dy < 0 and not all(passable(nx, y + k, nz) for k in range(0, 2)): continue
                nxt.append((nx, ny, nz))
        for n in nxt:
            if n in seen or not valid(*n): continue
            seen.add(n); q.append(n)
    return seen, nm, passable


def check_reach(name, cells, size, start, ground_y):
    R, nm, passable = walk(cells, size, start, ground_y)
    if start not in R: bad(f"{name}: start {start} not standable"); return
    n = 0
    for (x, y, z), (bn, props, nbt) in cells.items():
        if bn not in ("chest", "barrel"): continue
        if not nbt or "LootTable" not in nbt: continue
        n += 1
        ok = any((x + dx, y, z + dz) in R or (x + dx, y - 1, z + dz) in R or (x + dx, y + 1, z + dz) in R for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        above = nm(x, y + 1, z)
        if bn == "chest" and not soft(above): bad(f"{name}: chest at {(x, y, z)} blocked by {above}")
        if not ok: bad(f"{name}: loot {bn} at {(x, y, z)} not reachable")
    print(f"  {name}: {len(R)} standing cells, {n} loot containers")


# ------------------------------------------------------------------------------------------------ 4. layouts
def check_layouts(templates, seeds=120):
    cnt = collections.Counter(); fails = collections.Counter(); sizes = []
    for s in range(seeds):
        placed, f = A.assemble(s, templates)
        sizes.append(len(placed))
        for p in placed: cnt[p.name] += 1
        for fx in f: fails[fx[0]] += 1
    print(f"layouts: {seeds} seeds, pieces per village min/avg/max = {min(sizes)}/{sum(sizes) / len(sizes):.1f}/{max(sizes)}")
    for n in templates:
        if cnt[n] == 0: bad(f"{n} never placed in {seeds} layouts")
    print("  placed counts:", dict(cnt.most_common()))
    houses = sum(cnt[e[0]] for e in POOLS["houses"][1]) + cnt["great_hall"]
    print("  buildings per village avg:", round(houses / seeds, 1))
    return sizes


def main():
    templates = {n: f() for n, (f, p, w) in VP.PIECES.items()}
    check_files(templates)
    proj = {n: projection_of(n) for n in templates}
    info = {}
    for n in templates:
        d, cells, jig, size = check_nbt(n, proj[n])
        info[n] = (cells, jig, size)
    print("nbt files: blocks / entities / jigsaws checked")
    for n in templates:
        cells, jig, size = info[n]
        sx, sy, sz = size
        if n in [e[0] for e in POOLS["houses"][1]] or n == "great_hall":
            # houses: connector is the single south jigsaw; start on the cell in front of it
            (jx, jy, jz) = jig[0][0]
            check_reach(n, cells, size, (jx, VP.G + 1, jz), VP.G)
        elif n == "plaza":
            check_reach(n, cells, size, (VS.PLAZA // 2, VS.GC + 1, 1), VS.GC)
    check_layouts(templates)
    print("\nTOTAL PROBLEMS:", len(problems))
    for p in problems: print(" -", p)
    return len(problems)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
