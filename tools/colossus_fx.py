#!/usr/bin/env python3
"""Models, textures and animations of the Amethyst Colossus's 3D effects (ColossusFx entity).

Run from anywhere:  python3 tools/colossus_fx.py

  fx_spike    a crystal formation that bursts out of the floor (rubble ring, main crystal, side crystals)
  fx_meteor   a huge spiky crystal mass that falls from the sky or is thrown
  fx_chunk    a single tumbling crystal fragment (debris)
  fx_vortex   two counter-rotating rings of crystals
  fx_orb      the glowing charge at the chest core
  fx_rune     a flat glowing rune circle on the floor, with an inner disc that fills up as a timer
  fx_line     a flat glowing strip on the floor, with a fill along its length
  fx_ring     a translucent shockwave wall that expands outward

Crystal models are painted with the mod's own pixel painter (tools/models.py); the flat and translucent
effects get hand-drawn high resolution textures (declared texture size is smaller than the image, so the
UVs stay in model pixels while the art is sharp).
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src/main/resources/assets/overworld_reborn")
geo.OUT = OUT
CR, CRL, CRD, STONE, STONE2 = "#9a4ae8", "#e0a8ff", "#6a2ab8", "#6e6b62", "#55534c"


def rune_text(g, name, parent, pivot, rot=(0, 0, 0)):
    return g.bone(name, parent, pivot, rot)


# ------------------------------------------------------------------------------------------------ crystals
def crystal(g, name, parent, base, rot, w, h, col=CR, tip=CRL):
    """A crystal with a faceted tip: a prism, a narrower cap turned 45 degrees and a point."""
    g.bone(name, parent, base, rot)
    x, y, z = base
    g.cube(name, (x - w / 2, y, z - w / 2), (w, h, w), "crystal", col)
    cap = max(1, round(w * 0.66))
    g.bone(name + "_cap", name, (x, y + h, z), (0, 45, 0))
    g.cube(name + "_cap", (x - cap / 2, y + h, z - cap / 2), (cap, max(2, round(h * 0.22)), cap), "crystal", tip)
    pt = max(1, round(w * 0.3))
    g.bone(name + "_pt", name + "_cap", (x, y + h + round(h * 0.22), z), (0, 0, 0))
    g.cube(name + "_pt", (x - pt / 2, y + h + max(2, round(h * 0.22)), z - pt / 2), (pt, max(2, round(h * 0.16)), pt), "crystal", tip)


def spike():
    g = geo.Geo("fx_spike")
    g.bone("rubble", None, (0, 0, 0))
    rnd = random.Random(7)
    for i in range(7):
        a = i * math.tau / 7 + rnd.uniform(-0.2, 0.2)
        r = rnd.uniform(6.5, 9.0)
        s = rnd.choice((3, 4, 4, 5))
        g.bone(f"rock{i}", "rubble", (math.cos(a) * r, 0, math.sin(a) * r), (rnd.uniform(-25, 25), rnd.uniform(0, 90), rnd.uniform(-25, 25)))
        g.cube(f"rock{i}", (math.cos(a) * r - s / 2, -1, math.sin(a) * r - s / 2), (s, s - 1, s), "stone", STONE if i % 2 else STONE2)
    g.bone("root", None, (0, 0, 0))
    crystal(g, "main", "root", (0, 0, 0), (0, 12, 0), 8, 26)
    crystal(g, "c1", "root", (3, 0, 2), (-22, 0, -30), 5, 17)
    crystal(g, "c2", "root", (-3, 0, 1), (-12, 0, 34), 5, 19, CRD)
    crystal(g, "c3", "root", (0, 0, -3), (32, 0, 6), 4, 13)
    crystal(g, "c4", "root", (-2, 0, -2), (22, 0, -26), 3, 10, CRD)
    crystal(g, "c5", "root", (2, 0, -1), (18, 0, 28), 3, 9)
    g.export()


def meteor():
    g = geo.Geo("fx_meteor")
    g.bone("root", None, (0, 0, 0))
    g.bone("core", "root", (0, 0, 0), (45, 45, 0))
    g.cube("core", (-7, -7, -7), (14, 14, 14), "crystal", CRD)
    dirs = [(0, 0, 0), (180, 0, 0), (90, 0, 0), (-90, 0, 0), (0, 0, 90), (0, 0, -90), (50, 45, 30), (-130, 20, -40),
            (60, -120, 10), (-50, 150, 70), (120, 80, -30), (-110, -60, 50)]
    for i, (rx, ry, rz) in enumerate(dirs):
        w = 6 if i < 6 else 5
        h = 14 if i < 6 else 11
        crystal(g, f"s{i}", "root", (0, 0, 0), (rx, ry, rz), w, h, CR if i % 3 else CRL)
    g.export()


def chunk():
    g = geo.Geo("fx_chunk")
    g.bone("root", None, (0, 0, 0))
    crystal(g, "a", "root", (0, -5, 0), (0, 0, 0), 4, 8)
    crystal(g, "b", "root", (0, -2, 0), (40, 0, 30), 3, 6, CRD)
    g.export()


def vortex():
    g = geo.Geo("fx_vortex")
    g.bone("outer", None, (0, 0, 0))
    for i in range(8):
        a = i * math.tau / 8
        x, z = math.cos(a) * 64, math.sin(a) * 64
        yaw = -math.degrees(a) - 90
        g.bone(f"o{i}", "outer", (x, 4, z), (0, yaw, 0))
        crystal(g, f"o{i}c", f"o{i}", (x, 4, z), (-28, 0, 0), 7, 22, CR if i % 2 else CRL)
    g.bone("inner", None, (0, 0, 0))
    for i in range(6):
        a = i * math.tau / 6 + 0.4
        x, z = math.cos(a) * 38, math.sin(a) * 38
        yaw = -math.degrees(a) - 90
        g.bone(f"i{i}", "inner", (x, 18, z), (0, yaw, 0))
        crystal(g, f"i{i}c", f"i{i}", (x, 18, z), (-38, 0, 0), 5, 15, CRD if i % 2 else CR)
    g.export()


# ------------------------------------------------------------------------------------------------ flat / translucent
def write_geo(name, tex, bones):
    data = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{name}", "texture_width": tex[0], "texture_height": tex[1],
                        "visible_bounds_width": 16, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    with open(f"{OUT}/geckolib/models/entity/{name}.geo.json", "w") as f:
        json.dump(data, f, indent=1)


def up_face(u, v, w, h):
    return {"up": {"uv": [u, v], "uv_size": [w, h]}}


def rune_art(size):
    """White rune circle on transparent; tinted by the renderer."""
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    def circle(r, w, a):
        d.ellipse((c - r, c - r, c + r, c + r), outline=(255, 255, 255, a), width=w)
    circle(S * 0.49, max(2, S // 64), 255)
    circle(S * 0.455, max(1, S // 160), 200)
    circle(S * 0.33, max(2, S // 96), 230)
    circle(S * 0.30, max(1, S // 200), 170)
    rnd = random.Random(3)
    # runes between the two outer circles
    n = 22
    for i in range(n):
        a = i * math.tau / n
        r0, r1 = S * 0.345, S * 0.44
        mid = (r0 + r1) / 2
        cx, cy = c + math.cos(a) * mid, c + math.sin(a) * mid
        t = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
        n_ = (math.cos(a), math.sin(a))
        hgt = (r1 - r0) * 0.38
        wid = hgt * 0.55
        strokes = rnd.sample([(-1, -1, -1, 1), (1, -1, 1, 1), (-1, -1, 1, 1), (-1, 1, 1, -1), (-1, 0, 1, 0), (0, -1, 0, 1),
                              (-1, -1, 1, -1), (-1, 1, 1, 1), (0, -1, 1, 0), (0, 1, -1, 0)], 3)
        for (x0, y0, x1, y1) in strokes:
            p0 = (cx + t[0] * x0 * wid + n_[0] * y0 * hgt, cy + t[1] * x0 * wid + n_[1] * y0 * hgt)
            p1 = (cx + t[0] * x1 * wid + n_[0] * y1 * hgt, cy + t[1] * x1 * wid + n_[1] * y1 * hgt)
            d.line((p0, p1), fill=(255, 255, 255, 235), width=max(2, S // 110))
    # radial ticks on the outer band
    for i in range(72):
        a = i * math.tau / 72
        r0, r1 = S * 0.455, S * (0.475 if i % 3 else 0.488)
        d.line((c + math.cos(a) * r0, c + math.sin(a) * r0, c + math.cos(a) * r1, c + math.sin(a) * r1), fill=(255, 255, 255, 190), width=max(1, S // 256))
    # hexagram in the middle
    for k in range(2):
        pts = [(c + math.cos(k * math.pi / 3 + j * math.tau / 3 - math.pi / 2) * S * 0.29,
                c + math.sin(k * math.pi / 3 + j * math.tau / 3 - math.pi / 2) * S * 0.29) for j in range(3)]
        d.polygon(pts, outline=(255, 255, 255, 210), width=max(2, S // 150))
    circle(S * 0.12, max(2, S // 140), 220)
    d.ellipse((c - S * 0.03, c - S * 0.03, c + S * 0.03, c + S * 0.03), fill=(255, 255, 255, 200))
    glow = img.filter(ImageFilter.GaussianBlur(S / 90))
    out = Image.alpha_composite(glow, img)
    return out


def fill_art(size):
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = img.load()
    c = (S - 1) / 2
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - c, y - c) / (S / 2)
            if r > 1:
                continue
            a = 70 + 90 * r ** 2.2
            if r > 0.93:
                a = 255 * (1 - (r - 0.93) / 0.07) ** 0.5
            px[x, y] = (255, 255, 255, int(min(255, a)))
    return img.filter(ImageFilter.GaussianBlur(S / 200))


def rune():
    k = 4
    img = Image.new("RGBA", (256 * k, 128 * k), (0, 0, 0, 0))
    img.paste(rune_art(128 * k), (0, 0))
    img.paste(fill_art(128 * k), (128 * k, 0))
    img.save(f"{OUT}/textures/entity/fx_rune.png")
    write_geo("fx_rune", (256, 128), [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "disc", "parent": "root", "pivot": [0, 0, 0],
         "cubes": [{"origin": [-16, 0.06, -16], "size": [32, 0, 32], "uv": up_face(0, 0, 128, 128)}]},
        {"name": "fill", "parent": "root", "pivot": [0, 0, 0],
         "cubes": [{"origin": [-16, 0.12, -16], "size": [32, 0, 32], "uv": up_face(128, 0, 128, 128)}]},
    ])


def line():
    k = 16
    W, H = 32 * k, 64 * k
    strip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = strip.load()
    for y in range(H):
        for x in range(W):
            e = abs(x - (W - 1) / 2) / (W / 2)
            a = 40 + 60 * e ** 3
            if e > 0.86:
                a = 255 * max(0.0, 1 - (e - 0.86) / 0.14) ** 0.6
            if e < 0.06 and (y // (H // 8)) % 2 == 0:
                a = 220
            px[x, y] = (255, 255, 255, int(a))
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pf = fill.load()
    for y in range(H):
        for x in range(W):
            e = abs(x - (W - 1) / 2) / (W / 2)
            pf[x, y] = (255, 255, 255, int(150 + 80 * (1 - e) if e < 0.9 else 255 * (1 - (e - 0.9) / 0.1)))
    img = Image.new("RGBA", (64 * k, 64 * k), (0, 0, 0, 0))
    img.paste(strip, (0, 0))
    img.paste(fill, (32 * k, 0))
    img.save(f"{OUT}/textures/entity/fx_line.png")
    write_geo("fx_line", (64, 64), [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "strip", "parent": "root", "pivot": [0, 0, 0],
         "cubes": [{"origin": [-8, 0.06, -16], "size": [16, 0, 16], "uv": up_face(0, 0, 32, 64)}]},
        {"name": "fill", "parent": "root", "pivot": [0, 0, 0],
         "cubes": [{"origin": [-8, 0.12, -16], "size": [16, 0, 16], "uv": up_face(32, 0, 32, 64)}]},
    ])


def ring():
    k = 16
    W, H = 16 * k, 16 * k
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        t = y / (H - 1)                       # 0 top .. 1 bottom
        for x in range(W):
            a = 255 * (t ** 1.6)
            if t > 0.92:
                a = 255
            wav = 0.5 + 0.5 * math.sin(x / W * math.tau * 2 + t * 6)
            px[x, y] = (255, 255, 255, int(a * (0.75 + 0.25 * wav)))
    img.save(f"{OUT}/textures/entity/fx_ring.png")
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    n = 32
    seg = 2 * math.pi * 16 / n + 0.35
    for i in range(n):
        side = {"uv": [0, 0], "uv_size": [16, 16]}
        bones.append({"name": f"w{i}", "parent": "root", "pivot": [0, 0, 0], "rotation": [0, round(i * 360 / n, 3), 0],
                      "cubes": [{"origin": [round(-seg / 2, 3), 0, -16.5], "size": [round(seg, 3), 8, 1],
                                 "uv": {"north": side, "south": side}}]})
    write_geo("fx_ring", (16, 16), bones)


def orb():
    k = 16
    W, H = 32 * k, 32 * k
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    c = (W - 1) / 2
    for y in range(H):
        for x in range(W):
            r = math.hypot(x - c, y - c) / (W / 2)
            a = max(0.0, 1 - r) ** 0.7
            col = (255, int(200 + 55 * a), 255)
            px[x, y] = col + (int(60 + 195 * a),)
    img.save(f"{OUT}/textures/entity/fx_orb.png")
    face = {"uv": [0, 0], "uv_size": [32, 32]}
    all_faces = {f: face for f in ("north", "south", "east", "west", "up", "down")}
    bones = [{"name": "root", "pivot": [0, 0, 0]},
             {"name": "core", "parent": "root", "pivot": [0, 0, 0], "rotation": [45, 45, 0],
              "cubes": [{"origin": [-4, -4, -4], "size": [8, 8, 8], "uv": all_faces}]},
             {"name": "shell", "parent": "root", "pivot": [0, 0, 0], "rotation": [0, 45, 45],
              "cubes": [{"origin": [-6, -6, -6], "size": [12, 12, 12], "uv": all_faces}]},
             {"name": "halo", "parent": "root", "pivot": [0, 0, 0]}]
    for i in range(6):
        a = i * math.tau / 6
        bones.append({"name": f"m{i}", "parent": "halo", "pivot": [0, 0, 0],
                      "cubes": [{"origin": [round(math.cos(a) * 11 - 1, 3), -1, round(math.sin(a) * 11 - 1, 3)], "size": [2, 2, 2], "uv": all_faces}]})
    write_geo("fx_orb", (32, 32), bones)


# ------------------------------------------------------------------------------------------------ animations
def kf(points, lerp="catmullrom"):
    return {f"{t:g}": {"vector": v, "lerp_mode": lerp} if lerp != "linear" else v for t, v in points}


def animations():
    A = {}
    rocks = {f"rock{i}": {"rotation": kf([(0, [0, 0, 0]), (0.12, [(-1) ** i * 18, 0, (-1) ** i * -12]), (0.3, [0, 0, 0])])} for i in range(7)}
    A["fx.erupt"] = {"animation_length": 0.3, "loop": "hold_on_last_frame", "bones": {
        "root": {"position": kf([(0, [0, -30, 0]), (0.14, [0, 2.5, 0]), (0.3, [0, 0, 0])]),
                 "scale": kf([(0, [0.55, 0.35, 0.55]), (0.14, [1.08, 1.18, 1.08]), (0.3, [1, 1, 1])])},
        "rubble": {"position": kf([(0, [0, -4, 0]), (0.12, [0, 1.5, 0]), (0.3, [0, 0, 0])]),
                   "scale": kf([(0, [0.2, 0.2, 0.2]), (0.12, [1.25, 1.25, 1.25]), (0.3, [1, 1, 1])])},
        **rocks}}
    A["fx.shatter"] = {"animation_length": 0.5, "loop": "hold_on_last_frame", "bones": {
        "root": {"position": kf([(0, [0, 0, 0]), (0.1, [0, 1, 0]), (0.5, [0, -14, 0])]),
                 "scale": kf([(0, [1, 1, 1]), (0.08, [1.12, 0.92, 1.12]), (0.5, [0.25, 0.05, 0.25])])},
        "c1": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-25, 0, -35])])},
        "c2": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-15, 0, 40])])},
        "c3": {"rotation": kf([(0, [0, 0, 0]), (0.5, [35, 0, 10])])},
        "rubble": {"position": kf([(0, [0, 0, 0]), (0.5, [0, -5, 0])]), "scale": kf([(0, [1, 1, 1]), (0.5, [0.3, 0.3, 0.3])])}}}
    A["fx.spin"] = {"animation_length": 1.0, "loop": True, "bones": {
        "root": {"rotation": ["query.anim_time*130", "query.anim_time*210", "query.anim_time*40"]}}}
    A["fx.vortex"] = {"animation_length": 1.0, "loop": True, "bones": {
        "outer": {"rotation": [0, "query.anim_time*150", 0]},
        "inner": {"rotation": [0, "query.anim_time*-230", 0]}}}
    A["fx.orb"] = {"animation_length": 1.0, "loop": True, "bones": {
        "core": {"rotation": ["45+query.anim_time*90", "45+query.anim_time*160", 0]},
        "shell": {"rotation": ["query.anim_time*-70", "45+query.anim_time*-120", 45],
                  "scale": ["1+math.sin(query.anim_time*720)*0.08", "1+math.sin(query.anim_time*720)*0.08", "1+math.sin(query.anim_time*720)*0.08"]},
        "halo": {"rotation": ["math.sin(query.anim_time*90)*25", "query.anim_time*300", 0]}}}
    A["fx.appear"] = {"animation_length": 0.3, "loop": "hold_on_last_frame", "bones": {
        "root": {"scale": kf([(0, [0.2, 1, 0.2]), (0.18, [1.08, 1, 1.08]), (0.3, [1, 1, 1])])}}}
    A["fx.disc_spin"] = {"animation_length": 1.0, "loop": True, "bones": {
        "disc": {"rotation": [0, "query.anim_time*35", 0]}}}
    A["fx.fill"] = {"animation_length": 1.0, "loop": "hold_on_last_frame", "bones": {
        "fill": {"scale": kf([(0, [0.02, 1, 0.02]), (1.0, [1, 1, 1])], "linear")}}}
    A["fx.fill_line"] = {"animation_length": 1.0, "loop": "hold_on_last_frame", "bones": {
        "fill": {"scale": kf([(0, [1, 1, 0.02]), (1.0, [1, 1, 1])], "linear")}}}
    with open(f"{OUT}/geckolib/animations/entity/colossus_fx.animation.json", "w") as f:
        json.dump({"format_version": "1.8.0", "animations": A}, f, indent=1)


def main():
    os.makedirs(f"{OUT}/geckolib/models/entity", exist_ok=True)
    spike()
    meteor()
    chunk()
    vortex()
    rune()
    line()
    ring()
    orb()
    animations()
    print("colossus fx ok")


if __name__ == "__main__":
    main()
