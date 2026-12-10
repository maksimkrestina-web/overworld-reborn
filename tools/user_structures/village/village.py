#!/usr/bin/env python3
"""Build the beastfolk village: structure templates, jigsaw pools, processor list and the structure definition.

Output (relative to OUT): data/overworld_reborn/...  -> unzip into tools/overrides/ (or straight into src/main/resources/).
"""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbtio
import village_pieces as VP
import village_pieces2   # noqa: F401
import village_streets as VS
from village_pools import POOLS, POOL_NS, START_POOL, SIZE, MAX_DIST, elements

NS = "overworld_reborn"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "village_out")


def wjson(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def build_all():
    return {name: fn() for name, (fn, pool, w) in VP.PIECES.items()}


def pool_json(pool):
    fb = POOLS[pool][0]
    out = []
    for n, w, proj, procs in elements(pool):
        et = "minecraft:single_pool_element" if proj == "rigid" else "minecraft:legacy_single_pool_element"
        out.append({"weight": w, "element": {"element_type": et, "location": f"{NS}:{POOL_NS}/{n}", "processors": procs, "projection": proj}})
    return {"fallback": f"{NS}:{POOL_NS}/{fb}" if fb else "minecraft:empty", "elements": out}


STREET_PROCESSORS = {"processors": [{"processor_type": "minecraft:rule", "rules": [
    {"input_predicate": {"predicate_type": "minecraft:block_match", "block": f"minecraft:{b}"},
     "location_predicate": {"predicate_type": "minecraft:block_match", "block": "minecraft:water"},
     "output_state": {"Name": "minecraft:spruce_planks"}}
    for b in ("dirt_path", "gravel", "coarse_dirt", "cobblestone", "mossy_cobblestone", "podzol")]}]}


def structure_json():
    return {
        "type": "minecraft:jigsaw",
        "biomes": "#overworld_reborn:has_structure/forest_shrine",
        "step": "surface_structures",
        "spawn_overrides": {},
        "terrain_adaptation": "beard_thin",
        "start_pool": f"{NS}:{POOL_NS}/{START_POOL}",
        "size": SIZE,
        "start_height": {"absolute": -VS.GC},
        "project_start_to_heightmap": "WORLD_SURFACE_WG",
        "max_distance_from_center": MAX_DIST,
        "use_expansion_hack": True,
    }


def write_all(out=OUT, templates=None):
    templates = templates or build_all()
    base = os.path.join(out, "data", NS)
    if os.path.isdir(out): shutil.rmtree(out)
    for name, t in templates.items():
        p = os.path.join(base, "structure", POOL_NS, name + ".nbt")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        nbtio.dump(t.to_nbt(), p)
    for pool in POOLS:
        wjson(os.path.join(base, "worldgen", "template_pool", POOL_NS, pool + ".json"), pool_json(pool))
    wjson(os.path.join(base, "worldgen", "processor_list", "beastfolk_street.json"), STREET_PROCESSORS)
    wjson(os.path.join(base, "worldgen", "structure", "forest_shrine.json"), structure_json())
    return templates


if __name__ == "__main__":
    tpl = write_all()
    tot = sum(len(t.b) for t in tpl.values())
    print(f"{len(tpl)} templates, {tot} blocks ->", OUT)
