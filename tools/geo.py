"""GeckoLib (Bedrock) models + animations for the Amethyst Colossus and its crystal shard projectile.
Coordinates are Bedrock: y up, feet at 0, the front faces -z. Pivots/origins are absolute."""
import json, math, os
from PIL import Image
import models
from models import Model, faces, hexc

OUT = "/home/claude/mod/src/main/resources/assets/overworld_reborn"


class Geo:
    def __init__(self, name):
        self.m = Model(name)
        self.rot = {}
        self.glow = set()     # ids of cubes that glow fully
        self.veins = set()    # ids of cubes whose vein pixels glow

    def bone(self, name, parent, pivot, rot=(0, 0, 0)):
        self.m.part(name, parent or "", pivot, (0, 0, 0))
        self.rot[name] = list(rot)
        return name

    def cube(self, bone, origin, size, pat, col, col2=None, face=None, eye=None, glow=False, inflate=0.0):
        self.m.cube(bone, origin, size, pat, col, col2, face, inflate, eye)
        c = self.m.index[bone]["cubes"][-1]
        if glow or pat in ("glow", "crystal"): self.glow.add(id(c))
        if pat == "magma" and col2: self.veins.add(id(c))

    def spike(self, name, parent, base, rot, w, h, col, pat="crystal"):
        self.bone(name, parent, base, rot)
        self.cube(name, (base[0] - w / 2, base[1], base[2] - w / 2), (w, h, w), pat, col)

    def export(self, folder="entity"):
        m = self.m
        m.pack()
        tex = m.paint(seed=3)
        tex.save(f"{OUT}/textures/{folder}/{m.name}.png")
        gm = Image.new("RGBA", tex.size, (0, 0, 0, 0))
        for p in m.parts:
            for c in p["cubes"]:
                if id(c) not in self.glow and id(c) not in self.veins: continue
                vein = hexc(c["col2"]) if c["col2"] else None
                for (u, v, w, h) in faces(c).values():
                    for y in range(v, v + h):
                        for x in range(u, u + w):
                            px = tex.getpixel((x, y))
                            if not px[3]: continue
                            if id(c) in self.glow:
                                gm.putpixel((x, y), px)
                            elif vein and sum(abs(a - b) for a, b in zip(px[:3], vein)) < 140:
                                gm.putpixel((x, y), px)
        gm.save(f"{OUT}/textures/{folder}/{m.name}_glowmask.png")
        bones = []
        for p in m.parts:
            b = {"name": p["name"], "pivot": [round(v, 3) for v in p["pivot"]]}
            if p["parent"]: b["parent"] = p["parent"]
            if any(self.rot[p["name"]]): b["rotation"] = self.rot[p["name"]]
            if p["cubes"]:
                b["cubes"] = [{"origin": [round(v, 3) for v in c["from"]], "size": c["size"], "uv": list(c["uv"]),
                               **({"inflate": c["inflate"]} if c["inflate"] else {})} for c in p["cubes"]]
            bones.append(b)
        geo = {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{m.name}", "texture_width": m.tex[0], "texture_height": m.tex[1],
                            "visible_bounds_width": 8, "visible_bounds_height": 7, "visible_bounds_offset": [0, 2.5, 0]},
            "bones": bones}]}
        os.makedirs(f"{OUT}/geckolib/models/{folder}", exist_ok=True)
        json.dump(geo, open(f"{OUT}/geckolib/models/{folder}/{m.name}.geo.json", "w"), indent=1)


# ================================================================ the Colossus
def colossus():
    g = Geo("amethyst_colossus")
    ST, ST2, VEIN, CR, CRL = "#2c2440", "#1c1830", "#c060ff", "#9a4ae8", "#e0a8ff"
    g.bone("root", None, (0, 0, 0))
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"leg_{n}", "root", (7 * s, 24, 1))
        g.cube(f"leg_{n}", (7 * s - 5, 12, -4), (10, 12, 10), "magma", ST2, VEIN)
        g.bone(f"shin_{n}", f"leg_{n}", (7 * s, 13, 1))
        g.cube(f"shin_{n}", (7 * s - 5.5, 2, -4.5), (11, 11, 11), "magma", ST, VEIN)
        g.cube(f"shin_{n}", (7 * s - 6.5, 0, -7), (13, 3, 14), "stone", ST2)
        g.spike(f"knee_{n}", f"shin_{n}", (7 * s, 9, -5), (-60, 0, 0), 3, 8, CRL)
        g.spike(f"calf_{n}", f"shin_{n}", (7 * s + 5 * s, 6, 1), (0, 0, -50 * s), 3, 6, CR)
    g.bone("hurt_root", "root", (0, 24, 0))
    g.bone("torso", "hurt_root", (0, 24, 0))
    g.cube("torso", (-12, 22, -8), (24, 8, 16), "magma", ST2, VEIN)
    g.cube("torso", (-9, 30, -6), (18, 8, 12), "magma", ST, VEIN)
    g.bone("chest", "torso", (0, 36, 0))
    g.cube("chest", (-16, 38, -10), (32, 20, 20), "magma", ST, VEIN)
    g.cube("chest", (-11, 57, -8), (22, 3, 16), "stone", ST2)
    g.bone("core", "chest", (0, 48, -11))
    g.cube("core", (-6, 41, -12), (12, 14, 3), "glow", "#e070ff")
    g.cube("core", (-3, 44, -13), (6, 8, 1), "glow", "#ffd0ff")
    for i in range(7):
        x = (-1) ** i * (2 + i % 3 * 3)
        g.spike(f"spine{i}", "chest", (x, 57 - i * 3, 9), (-35 - i * 5, 0, x * 2.5), 3 + (i < 3), 9 + (6 - i) * 2, CRL if i % 3 == 0 else CR)
    for i, (x, y, rz) in enumerate(((-16, 52, 55), (16, 48, -60), (-15, 42, 70), (16, 40, -65))):
        g.spike(f"side{i}", "chest", (x, y, 0), (0, 0, rz), 3, 6 + i % 2 * 3, CR)
    # crystal mantle (three swinging plates)
    g.bone("cape1", "chest", (0, 57, 10))
    g.cube("cape1", (-12, 44, 10), (24, 13, 2), "magma", ST, VEIN)
    g.bone("cape2", "cape1", (0, 44, 10))
    g.cube("cape2", (-11, 32, 10), (22, 12, 2), "magma", ST2, VEIN)
    g.bone("cape3", "cape2", (0, 32, 10))
    g.cube("cape3", (-10, 22, 10), (20, 10, 2), "magma", ST, VEIN)
    for i, x in enumerate((-7, 0, 7)):
        g.spike(f"capeshard{i}", "cape3", (x, 22, 11), (180, 0, 0), 2, 6 + (i == 1) * 4, CRL)
    # head
    g.bone("head", "chest", (0, 58, -3))
    g.cube("head", (-6, 58, -9), (12, 11, 12), "magma", ST, VEIN, "glow_eyes", eye="#ff60e0")
    g.cube("head", (-7, 63, -10), (14, 3, 1), "stone", ST2)
    g.bone("jaw", "head", (0, 60, -3))
    g.cube("jaw", (-5, 56, -9), (10, 4, 8), "magma", ST2, VEIN)
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"horn_{n}", "head", (6 * s, 66, -3), (20, 0, -55 * s))
        g.cube(f"horn_{n}", (6 * s - 2, 66, -5), (4, 9, 4), "crystal", CR)
        g.bone(f"horn2_{n}", f"horn_{n}", (6 * s, 75, -3), (35, 0, 45 * s))
        g.cube(f"horn2_{n}", (6 * s - 1.5, 75, -4.5), (3, 8, 3), "crystal", CRL)
        g.bone(f"horn3_{n}", f"horn2_{n}", (6 * s, 83, -3), (30, 0, 30 * s))
        g.cube(f"horn3_{n}", (6 * s - 1, 83, -4), (2, 6, 2), "glow", "#ffd0ff")
    for i, (x, h, rz) in enumerate(((-3, 10, 12), (0, 15, 0), (3, 10, -12))):
        g.spike(f"crown{i}", "head", (x, 69, -2), (-8, 0, rz), 2 + (i == 1), h, CRL if i == 1 else CR)
    g.bone("halo", "head", (0, 65, 8))
    for i in range(12):
        a = i * math.pi / 6
        ln = 4 if i % 2 else 2
        g.cube("halo", (math.cos(a) * 12 - 1, 65 + math.sin(a) * 12 - ln / 2, 7), (2, ln, 2), "glow", "#f0c0ff")
    # arms: left = prism cannon (beam), right = crystal talons
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"shoulder_{n}", "chest", (21 * s, 54, 0))
        g.cube(f"shoulder_{n}", (21 * s - 8, 51, -8), (16, 9, 16), "magma", ST, VEIN)
        for j, (dx, h, rx) in enumerate(((-5, 8, -15), (-1, 14, 0), (3, 10, 15), (6, 6, 5))):
            g.spike(f"pd{n}{j}", f"shoulder_{n}", (21 * s + dx * s, 60, 0), (rx, 0, -25 * s), 3, h, CRL if j == 1 else CR)
        g.bone(f"arm_{n}", f"shoulder_{n}", (21 * s, 53, 0))
        g.cube(f"arm_{n}", (21 * s - 5, 40, -5), (10, 13, 10), "magma", ST2, VEIN)
        g.bone(f"forearm_{n}", f"arm_{n}", (21 * s, 41, 0))
        g.cube(f"forearm_{n}", (21 * s - 6, 29, -6), (12, 12, 12), "magma", ST, VEIN)
        g.bone(f"hand_{n}", f"forearm_{n}", (21 * s, 29, 0))
        if n == "l":
            g.cube("hand_l", (21 - 4.5, 17, -4.5), (9, 12, 9), "glow", "#e070ff")
            for j, (dx, dz) in enumerate(((-4, -4), (4, -4), (-4, 4), (4, 4))):
                g.spike(f"prism{j}", "hand_l", (21 + dx, 21, dz), (180 + dz * 7, 0, dx * 7), 2, 8, CRL)
            g.bone("beam_origin", "hand_l", (21, 14, 0))
        else:
            g.cube("hand_r", (-21 - 5.5, 21, -5.5), (11, 8, 11), "magma", ST2, VEIN)
            for j, dx in enumerate((-4, 0, 4)):
                g.spike(f"claw{j}", "hand_r", (-21 + dx, 22, -3), (160, 0, dx * 3), 2, 9, CRL)
    g.bone("orbit", "root", (0, 40, 0))
    for i in range(8):
        a = i * math.pi / 4
        g.cube("orbit", (math.cos(a) * 25 - 1.5, 34 + (i % 4) * 4, math.sin(a) * 25 - 1.5), (3, 8 if i % 2 else 5, 3), "crystal", CRL)
    g.export()


def shard():
    g = Geo("crystal_shard")
    g.bone("shard", None, (0, 4, 0))
    g.cube("shard", (-1.5, 0, -1.5), (3, 8, 3), "crystal", "#e0a8ff")
    for i, (rx, rz) in enumerate(((0, 45), (0, -45), (45, 0), (-45, 0))):
        g.spike(f"s{i}", "shard", (0, 3, 0), (rx, 0, rz), 2, 5, "#c88bff")
    g.export()


# ================================================================ animations
def kf(points, lerp="catmullrom"):
    return {f"{t:.2f}": {"post": v, "lerp_mode": lerp} for t, v in points}


def write_animations():
    sin = lambda speed, amp, phase=0: f"math.sin(query.anim_time*{speed}+{phase})*{amp}"
    A = {}
    idle = {"chest": {"rotation": [sin(90, 2), 0, 0]}, "head": {"rotation": [sin(90, 2.5, 60), sin(45, 4), 0]},
            "shoulder_l": {"rotation": [0, 0, sin(90, 3)]}, "shoulder_r": {"rotation": [0, 0, sin(90, -3)]},
            "cape1": {"rotation": [sin(90, 3, 30), 0, 0]}, "cape2": {"rotation": [sin(90, 4, 60), 0, 0]}, "cape3": {"rotation": [sin(90, 5, 90), 0, 0]},
            "halo": {"rotation": [0, 0, "query.anim_time*-60"]}, "orbit": {"rotation": [0, "query.anim_time*40", 0],
                                                                         "position": [0, sin(120, 1.5), 0]},
            "core": {"scale": [f"1+{sin(180, 0.06)}", f"1+{sin(180, 0.06)}", 1]}, "jaw": {"rotation": [f"2+{sin(60, 2)}", 0, 0]}}
    A["misc.idle"] = {"loop": True, "animation_length": 4.0, "bones": idle}
    walk = dict(idle)
    walk.update({"leg_l": {"rotation": [sin(225, 24), 0, 0]}, "leg_r": {"rotation": [sin(225, -24), 0, 0]},
                 "shin_l": {"rotation": [f"math.max(0,{sin(225, -28, -90)})", 0, 0]}, "shin_r": {"rotation": [f"math.max(0,{sin(225, 28, -90)})", 0, 0]},
                 "torso": {"rotation": [6, sin(225, 5), sin(225, 3)], "position": [0, f"math.abs({sin(225, 1.5)})*-1", 0]},
                 "shoulder_l": {"rotation": [sin(225, -16), 0, 0]}, "shoulder_r": {"rotation": [sin(225, 16), 0, 0]},
                 "head": {"rotation": [-4, sin(225, -4), 0]}})
    A["move.walk"] = {"loop": True, "animation_length": 1.6, "bones": walk}
    A["attack.sweep"] = {"animation_length": 1.25, "bones": {
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-60, -35, -50]), (0.62, [-95, 55, -10]), (0.9, [-40, 30, 0]), (1.25, [0, 0, 0])])},
        "forearm_r": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-50, 0, 0]), (0.62, [-10, 0, 0]), (1.25, [0, 0, 0])])},
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-5, 35, 0]), (0.62, [12, -40, 0]), (0.9, [8, -20, 0]), (1.25, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.45, [0, -20, 0]), (0.62, [10, 25, 0]), (1.25, [0, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.55, [25, 0, 0]), (0.8, [0, 0, 0])])}}}
    A["attack.stomp"] = {"animation_length": 1.5, "bones": {
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.65, [-165, 0, 25]), (0.85, [-20, 0, 10]), (1.5, [0, 0, 0])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.65, [-165, 0, -25]), (0.85, [-20, 0, -10]), (1.5, [0, 0, 0])])},
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.65, [-18, 0, 0]), (0.85, [28, 0, 0]), (1.5, [0, 0, 0])]),
                  "position": kf([(0, [0, 0, 0]), (0.65, [0, 2, 0]), (0.85, [0, -5, 0]), (1.5, [0, 0, 0])])},
        "leg_l": {"rotation": kf([(0, [0, 0, 0]), (0.85, [-25, 0, 0]), (1.5, [0, 0, 0])])},
        "leg_r": {"rotation": kf([(0, [0, 0, 0]), (0.85, [-25, 0, 0]), (1.5, [0, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [0, 0, 0]), (0.85, [40, 0, 0]), (1.5, [0, 0, 0])])},
        "shin_r": {"rotation": kf([(0, [0, 0, 0]), (0.85, [40, 0, 0]), (1.5, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.65, [-25, 0, 0]), (0.85, [20, 0, 0]), (1.5, [0, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.6, [35, 0, 0]), (1.0, [0, 0, 0])])}}}
    A["attack.slam"] = A["attack.stomp"]
    A["attack.barrage"] = {"animation_length": 2.0, "bones": {
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-88, 0, -10]), (1.7, [-88, 0, -10]), (2.0, [0, 0, 0])])},
        "forearm_l": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-8, 0, 0]), (1.7, [-8, 0, 0]), (2.0, [0, 0, 0])])},
        "hand_l": {"rotation": [f"{sin(2400, 4)}", 0, 0]},
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-6, -15, 0]), (1.7, [-6, -15, 0]), (2.0, [0, 0, 0])])},
        "core": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.25, 1.25, 1]), (1.7, [1.25, 1.25, 1]), (2.0, [1, 1, 1])])}}}
    A["attack.fan"] = {"animation_length": 1.5, "bones": {
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-85, -45, 0]), (0.8, [-85, 45, 0]), (1.5, [0, 0, 0])])},
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.45, [0, 25, 0]), (0.8, [0, -25, 0]), (1.5, [0, 0, 0])])}}}
    A["attack.beam_charge"] = {"animation_length": 1.5, "bones": {
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-70, 0, -15]), (1.5, [-88, 0, -8])])},
        "forearm_l": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-6, 0, 0])])},
        "hand_l": {"rotation": [sin(3000, 3), sin(2700, 3), 0]},
        "torso": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-10, -12, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-20, 0, 0]), (1.5, [-5, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.8, [30, 0, 0]), (1.5, [10, 0, 0])])},
        "core": {"scale": kf([(0, [1, 1, 1]), (1.5, [1.5, 1.5, 1.2])])},
        "halo": {"rotation": [0, 0, "query.anim_time*-400"]}}}
    A["attack.beam_loop"] = {"loop": True, "animation_length": 0.5, "bones": {
        "shoulder_l": {"rotation": [f"-88+{sin(1440, 2)}", sin(1080, 2), -8]},
        "forearm_l": {"rotation": [-6, 0, 0]}, "hand_l": {"rotation": [sin(2880, 3), 0, 0]},
        "torso": {"rotation": [f"-10+{sin(1440, 1)}", -12, sin(2160, 1)]},
        "jaw": {"rotation": [12, 0, 0]}, "core": {"scale": [f"1.5+{sin(1440, 0.1)}", f"1.5+{sin(1440, 0.1)}", 1.2]},
        "halo": {"rotation": [0, 0, "query.anim_time*-720"]}}}
    A["move.dash"] = {"animation_length": 0.75, "bones": {
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.2, [-10, 0, 0]), (0.45, [32, 0, 0]), (0.75, [0, 0, 0])]),
                  "position": kf([(0, [0, 0, 0]), (0.2, [0, -4, 0]), (0.45, [0, 0, 0])])},
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.45, [50, 0, 20]), (0.75, [0, 0, 0])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.45, [50, 0, -20]), (0.75, [0, 0, 0])])},
        "cape1": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-45, 0, 0]), (0.75, [0, 0, 0])])},
        "cape2": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-25, 0, 0]), (0.75, [0, 0, 0])])}}}
    A["misc.roar"] = {"animation_length": 2.5, "bones": {
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.6, [-25, 0, 0]), (2.0, [-25, 0, 0]), (2.5, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.6, [-35, 0, 0]), (2.0, [-30, 0, 0]), (2.5, [0, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.6, [40, 0, 0]), (2.0, [40, 0, 0]), (2.5, [0, 0, 0])])},
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.6, [-40, 0, -70]), (2.0, [-40, 0, -70]), (2.5, [0, 0, 0])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.6, [-40, 0, 70]), (2.0, [-40, 0, 70]), (2.5, [0, 0, 0])])},
        "core": {"scale": kf([(0, [1, 1, 1]), (0.6, [1.7, 1.7, 1.3]), (2.0, [1.6, 1.6, 1.3]), (2.5, [1, 1, 1])])},
        "orbit": {"scale": kf([(0, [1, 1, 1]), (0.6, [1.4, 1.4, 1.4]), (2.5, [1, 1, 1])])}}}
    A["misc.hurt"] = {"animation_length": 0.45, "bones": {
        "hurt_root": {"rotation": kf([(0, [0, 0, 0]), (0.1, [-9, 0, 4]), (0.25, [3, 0, -2]), (0.45, [0, 0, 0])])}}}
    A["misc.stagger"] = {"animation_length": 3.0, "bones": {
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.3, [25, 0, 8]), (2.6, [22, 0, -6]), (3.0, [0, 0, 0])])},
        "head": {"rotation": [f"20+{sin(200, 6)}", sin(150, 12), 0]},
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.3, [20, 0, 15]), (2.6, [20, 0, 15]), (3.0, [0, 0, 0])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.3, [20, 0, -15]), (2.6, [20, 0, -15]), (3.0, [0, 0, 0])])},
        "leg_l": {"rotation": kf([(0, [0, 0, 0]), (0.3, [-20, 0, 0]), (2.6, [-20, 0, 0]), (3.0, [0, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [0, 0, 0]), (0.3, [35, 0, 0]), (2.6, [35, 0, 0]), (3.0, [0, 0, 0])])}}}
    A["misc.death"] = {"animation_length": 3.0, "loop": "hold_on_last_frame", "bones": {
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-20, 0, 0]), (1.6, [30, 0, 10]), (2.4, [55, 0, 12]), (3.0, [60, 0, 12])]),
                  "position": kf([(0, [0, 0, 0]), (1.6, [0, -6, 0]), (2.4, [0, -14, -4]), (3.0, [0, -15, -5])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-40, 0, 0]), (2.4, [40, 15, 0]), (3.0, [45, 15, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.5, [45, 0, 0]), (3.0, [30, 0, 0])])},
        "leg_l": {"rotation": kf([(0, [0, 0, 0]), (1.6, [-40, 0, 0]), (2.4, [-80, 0, 0]), (3.0, [-85, 0, 0])])},
        "leg_r": {"rotation": kf([(0, [0, 0, 0]), (1.6, [-30, 0, 0]), (2.4, [-80, 0, 0]), (3.0, [-85, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [0, 0, 0]), (1.6, [60, 0, 0]), (2.4, [90, 0, 0]), (3.0, [90, 0, 0])])},
        "shin_r": {"rotation": kf([(0, [0, 0, 0]), (1.6, [55, 0, 0]), (2.4, [90, 0, 0]), (3.0, [90, 0, 0])])},
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-60, 0, -60]), (2.4, [30, 0, 20]), (3.0, [35, 0, 20])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-60, 0, 60]), (2.4, [30, 0, -20]), (3.0, [35, 0, -20])])},
        "core": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.8, 1.8, 1.4]), (2.4, [0.4, 0.4, 0.4]), (3.0, [0.01, 0.01, 0.01])])},
        "halo": {"scale": kf([(0, [1, 1, 1]), (1.6, [1.3, 1.3, 1.3]), (2.6, [0.01, 0.01, 0.01])])},
        "orbit": {"position": kf([(0, [0, 0, 0]), (2.0, [0, -38, 0])], "linear"),
                  "scale": kf([(0, [1, 1, 1]), (2.4, [0.6, 0.6, 0.6]), (3.0, [0.01, 0.01, 0.01])])}}}
    os.makedirs(f"{OUT}/geckolib/animations/entity", exist_ok=True)
    json.dump({"format_version": "1.8.0", "animations": A}, open(f"{OUT}/geckolib/animations/entity/amethyst_colossus.animation.json", "w"), indent=1)
    json.dump({"format_version": "1.8.0", "animations": {"misc.idle": {"loop": True, "animation_length": 1.0, "bones": {
        "shard": {"rotation": ["query.anim_time*300", "query.anim_time*540", 0]}}}}},
        open(f"{OUT}/geckolib/animations/entity/crystal_shard.animation.json", "w"), indent=1)


if __name__ == "__main__":
    colossus()
    shard()
    write_animations()
    print("geo ok")
