"""Isometric preview of the dungeon templates: full exterior and an underground cut-away."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import worldgen

COL = [("lava", (255, 120, 20)), ("water", (50, 90, 220)), ("magma", (190, 70, 20)), ("shroomlight", (255, 170, 70)),
       ("froglight", (240, 220, 160)), ("sea_lantern", (200, 240, 240)), ("lantern", (255, 200, 90)), ("campfire", (255, 140, 40)),
       ("candle", (240, 230, 200)), ("amethyst", (160, 100, 220)), ("copper", (90, 160, 140)), ("glass", (180, 220, 240)),
       ("gold", (240, 200, 60)), ("gilded", (180, 140, 50)), ("crying", (90, 30, 150)), ("quartz", (235, 230, 220)),
       ("calcite", (225, 225, 220)), ("bone", (220, 215, 190)), ("skull", (230, 230, 220)), ("moss", (90, 130, 50)),
       ("grass", (95, 150, 60)), ("leaves", (60, 120, 40)), ("azalea", (90, 140, 60)), ("vine", (70, 120, 40)),
       ("lichen", (110, 160, 120)), ("root", (110, 85, 60)), ("podzol", (100, 70, 40)), ("dirt", (120, 85, 55)),
       ("mud", (110, 90, 75)), ("oak", (140, 105, 65)), ("spruce", (105, 80, 50)), ("dark_oak", (70, 50, 30)),
       ("bookshelf", (150, 110, 70)), ("deepslate", (75, 75, 82)), ("blackstone", (45, 40, 48)), ("basalt", (80, 80, 85)),
       ("tuff", (110, 110, 100)), ("andesite", (135, 135, 135)), ("mossy", (100, 120, 90)), ("cobble", (120, 120, 120)),
       ("stone", (128, 128, 128)), ("brick", (150, 80, 60)), ("iron", (200, 200, 205)), ("bars", (150, 150, 150)),
       ("chain", (90, 90, 100)), ("cobweb", (235, 235, 235)), ("chest", (170, 120, 50)), ("barrel", (140, 100, 60)),
       ("vault", (60, 70, 80)), ("trial_spawner", (220, 60, 60)), ("wool", (170, 30, 30)), ("banner", (30, 30, 30)),
       ("soul", (90, 70, 50)), ("gravel", (130, 125, 120)), ("furnace", (100, 100, 100)), ("hay", (200, 170, 60))]


def colour(name):
    for k, c in COL:
        if k in name: return c
    return (160, 160, 160)


def render(tpl, ymin=0, ymax=999, out="x.png", scale=6):
    blocks = [(p, s["Name"].split(":")[1]) for p, (s, _) in tpl.blocks.items()
              if s["Name"] != "minecraft:air" and ymin <= p[1] <= ymax]
    occ = {p for p, _ in blocks}
    a, b, c = scale, scale / 2, scale
    sx, sy, sz = tpl.size
    W = int((sx + sz) * a) + 20; H = int((sx + sz) * b + sy * c) + 20
    img = Image.new("RGB", (W, H), (30, 32, 38)); d = ImageDraw.Draw(img)
    ox, oy = sz * a + 10, sy * c + 10
    def P(x, y, z): return (ox + (x - z) * a, oy + (x + z) * b - y * c)
    for (x, y, z), n in sorted(blocks, key=lambda q: (q[0][0] + q[0][2], q[0][1])):
        col = colour(n)
        if (x, y + 1, z) not in occ:
            d.polygon([P(x, y + 1, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)], fill=col)
        if (x, y, z + 1) not in occ:
            d.polygon([P(x, y, z + 1), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)], fill=tuple(int(v * 0.62) for v in col))
        if (x + 1, y, z) not in occ:
            d.polygon([P(x + 1, y, z), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x + 1, y + 1, z)], fill=tuple(int(v * 0.8) for v in col))
    img.save(out)
    return img


if __name__ == "__main__":
    cuts = {"abandoned_observatory": 4, "forgotten_crypt": 4, "flame_forge": 3, "root_sanctum": 6}
    for name, tpl in worldgen.G["DUNGEON_TPL"].items():
        render(tpl, out=f"/tmp/dg_{name}_full.png")
        render(tpl, 0, cuts[name], out=f"/tmp/dg_{name}_cut.png")
        print(name, tpl.size, len(tpl.blocks))
