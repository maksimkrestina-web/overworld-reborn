"""3D preview of worn armour: a player-shaped box model wearing the merged armour textures."""
import json, sys
from PIL import Image
import armor_paint, geo_render

SETS = {"star": ["constellation_helm", "polar_night_chestplate", "falling_star_boots"],
        "colossus": ["colossus_helmet", "colossus_chestplate", "colossus_boots", "colossus_leggings"],
        "king_smith": ["forgotten_king_crown", "smith_apron", "tracker_boots"],
        "volcano_bark": ["volcano_helm", "elder_bark_chestplate", "yeti_fur_boots", "sandstrider_leggings"],
        "ronin_cloak": ["ronin_mask", "beastfolk_cloak"]}


def player_geo(name, legs_only=False):
    bones = [{"name": "root", "pivot": [0, 0, 0], "cubes": []}]
    c = bones[0]["cubes"]
    if not legs_only:
        c += [{"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0]}, {"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16]},
              {"origin": [-8, 12, -2], "size": [4, 12, 4], "uv": [40, 16]}, {"origin": [4, 12, -2], "size": [4, 12, 4], "uv": [40, 16]}]
    else:
        c += [{"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16]}]
    c += [{"origin": [-4, 0, -2], "size": [4, 12, 4], "uv": [0, 16]}, {"origin": [0, 0, -2], "size": [4, 12, 4], "uv": [0, 16]}]
    json.dump({"minecraft:geometry": [{"description": {"texture_width": 64, "texture_height": 32}, "bones": bones}]},
              open(f"/tmp/arm/geckolib/models/entity/{name}.geo.json", "w"))


geo_render.ROOT = "/tmp/arm"
names = []
for sname, items in SETS.items():
    hum = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    for iid in items:
        armor_paint.paint(iid, "/tmp/_p.png")
        im = Image.open("/tmp/_p.png")
        if armor_paint.DESIGNS[iid][4] is armor_paint.leggings:
            continue
        hum.alpha_composite(im)
    hum.save(f"/tmp/arm/textures/entity/{sname}.png")
    player_geo(sname)
    names.append(sname)
size = 300
out = Image.new("RGBA", (size * len(names), size * 2), (40, 42, 52, 255))
for i, n in enumerate(names):
    geo_render.render(n, size, -30, 10, out, i * size)
    tmp = Image.new("RGBA", (size, size), (34, 36, 46, 255))
    geo_render.render(n, size, 150, 10, tmp)
    out.paste(tmp, (i * size, size))
out.save(sys.argv[1])
