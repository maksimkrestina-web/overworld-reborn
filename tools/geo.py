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
        gm = Image.new("RGBA", tex.size, (0, 0, 0, 0))
        for p in m.parts:
            for c in p["cubes"]:
                if c["face"] and str(c["face"]).startswith("x_"):
                    import faces as F
                    u, v, w, h = faces(c)["front"]
                    for (x, y, col, glow) in F.paint(c["face"], w, h, c.get("eye") or "#ffffff", hexc(c["col"])):
                        tex.putpixel((u + x, v + y), col + (255,))
                        if glow: gm.putpixel((u + x, v + y), col + (255,))
        tex.save(f"{OUT}/textures/{folder}/{m.name}.png")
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
                b["cubes"] = [{"origin": [round(v, 3) for v in c["from"]], "size": c.get("fsize", c["size"]), "uv": list(c["uv"]),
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
    """Humanoid crystal knight-tyrant, ~78px tall. Legs ~45% of the height, joints pivoted at hips/knees/shoulders/elbows/neck."""
    g = Geo("amethyst_colossus")
    ST, ST2, VEIN, CR, CRL = "#2c2440", "#1c1830", "#c060ff", "#9a4ae8", "#e0a8ff"
    g.bone("root", None, (0, 0, 0))
    for s, n in ((1, "l"), (-1, "r")):
        hx = 6 * s
        g.bone(f"leg_{n}", "root", (hx, 34, 0))                       # hip joint
        g.cube(f"leg_{n}", (hx - 4.5, 18, -4.5), (9, 16, 9), "magma", ST2, VEIN)
        g.cube(f"leg_{n}", (hx - 5, 25, -5.5), (10, 6, 2), "stone", ST)         # thigh plate
        g.bone(f"shin_{n}", f"leg_{n}", (hx, 18, 0))                  # knee joint
        g.cube(f"shin_{n}", (hx - 4, 3, -4), (8, 15, 8), "magma", ST, VEIN)
        g.cube(f"shin_{n}", (hx - 4.5, 10, -5), (9, 8, 2), "stone", ST2)        # greave
        g.spike(f"knee_{n}", f"shin_{n}", (hx, 16, -4.5), (-70, 0, 0), 3, 6, CRL)
        g.bone(f"foot_{n}", f"shin_{n}", (hx, 3, 0))                  # ankle
        g.cube(f"foot_{n}", (hx - 5, 0, -7), (10, 3, 12), "stone", ST2)
    g.bone("hurt_root", "root", (0, 34, 0))
    g.bone("torso", "hurt_root", (0, 34, 0))                           # waist joint
    g.cube("torso", (-11, 32, -6), (22, 7, 12), "magma", ST2, VEIN)            # pelvis / belt
    g.cube("torso", (-12, 26, -6.5), (8, 7, 1), "stone", ST)                   # tassets
    g.cube("torso", (4, 26, -6.5), (8, 7, 1), "stone", ST)
    g.cube("torso", (-8, 39, -5), (16, 6, 10), "magma", ST, VEIN)              # waist
    g.bone("chest", "torso", (0, 44, 0))
    g.cube("chest", (-14, 45, -8), (28, 19, 16), "magma", ST, VEIN)
    g.cube("chest", (-10, 63, -6), (20, 2, 12), "stone", ST2)                  # collar
    g.bone("core", "chest", (0, 54, -9))
    g.cube("core", (-5, 48, -10), (10, 12, 3), "glow", "#e070ff")
    g.cube("core", (-2.5, 51, -11), (5, 6, 1), "glow", "#ffd0ff")
    for i in range(6):
        x = (-1) ** i * (2 + i % 3 * 3)
        g.spike(f"spine{i}", "chest", (x, 63 - i * 3, 7), (-40 - i * 5, 0, 0), 3, 8 + (5 - i) * 2, CRL if i % 3 == 0 else CR)
    g.bone("cape1", "chest", (0, 63, 8))
    g.cube("cape1", (-11, 50, 8), (22, 13, 2), "magma", ST, VEIN)
    g.bone("cape2", "cape1", (0, 50, 8))
    g.cube("cape2", (-10, 38, 8), (20, 12, 2), "magma", ST2, VEIN)
    g.bone("cape3", "cape2", (0, 38, 8))
    g.cube("cape3", (-9, 27, 8), (18, 11, 2), "magma", ST, VEIN)
    g.bone("neck", "chest", (0, 64, -1))                               # neck joint
    g.cube("neck", (-3, 64, -4), (6, 3, 6), "magma", ST2, VEIN)
    g.bone("head", "neck", (0, 66, -1))
    g.cube("head", (-5, 66, -6), (10, 10, 10), "magma", ST, VEIN, "glow_eyes", eye="#ff60e0")
    g.cube("head", (-5.5, 70, -7), (11, 2, 1), "stone", ST2)                   # brow
    g.bone("jaw", "head", (0, 68, 2))
    g.cube("jaw", (-4, 64, -6), (8, 3, 7), "magma", ST2, VEIN)
    for s, n in ((1, "l"), (-1, "r")):
        g.bone(f"horn_{n}", "head", (4.5 * s, 75, -1), (-25, 0, 0))
        g.cube(f"horn_{n}", (4.5 * s - 1.5, 75, -2.5), (3, 7, 3), "crystal", CR)
        g.bone(f"horn2_{n}", f"horn_{n}", (4.5 * s, 82, -1), (-35, 0, 0))
        g.cube(f"horn2_{n}", (4.5 * s - 1, 82, -2), (2, 6, 2), "crystal", CRL)
        g.bone(f"horn3_{n}", f"horn2_{n}", (4.5 * s, 88, -1), (-30, 0, 0))
        g.cube(f"horn3_{n}", (4.5 * s - 0.5, 88, -1.5), (1, 4, 1), "glow", "#ffd0ff")
    g.spike("crown", "head", (0, 76, -2), (-10, 0, 0), 2, 9, CRL)
    g.bone("halo", "head", (0, 73, 7))
    for i in range(12):
        a = i * math.pi / 6
        ln = 4 if i % 2 else 2
        g.cube("halo", (math.cos(a) * 10 - 1, 73 + math.sin(a) * 10 - ln / 2, 6), (2, ln, 2), "glow", "#f0c0ff")
    for s, n in ((1, "l"), (-1, "r")):
        sx = 18 * s
        g.bone(f"shoulder_{n}", "chest", (sx, 61, 0))                 # shoulder joint
        g.cube(f"shoulder_{n}", (sx - 6.5, 58, -6.5), (13, 8, 13), "magma", ST, VEIN)     # pauldron
        for j, (dz, h) in enumerate(((-3, 7), (0, 11), (3, 7))):
            g.spike(f"pd{n}{j}", f"shoulder_{n}", (sx + 2 * s, 66, dz), (dz * -6, 0, 0), 3, h, CRL if j == 1 else CR)
        g.bone(f"arm_{n}", f"shoulder_{n}", (sx, 61, 0))
        g.cube(f"arm_{n}", (sx - 4, 47, -4), (8, 13, 8), "magma", ST2, VEIN)
        g.bone(f"forearm_{n}", f"arm_{n}", (sx, 47, 0))              # elbow joint
        g.cube(f"forearm_{n}", (sx - 4.5, 34, -4.5), (9, 13, 9), "magma", ST, VEIN)
        g.bone(f"hand_{n}", f"forearm_{n}", (sx, 34, 0))             # wrist
        if n == "l":
            g.cube("hand_l", (sx - 3.5, 25, -3.5), (7, 9, 7), "glow", "#e070ff")
            for j, (dx, dz) in enumerate(((-3, -3), (3, -3), (-3, 3), (3, 3))):
                g.spike(f"prism{j}", "hand_l", (sx + dx, 30, dz), (180, 0, 0), 2, 6, CRL)
            g.bone("beam_origin", "hand_l", (sx, 24, 0))
        else:
            g.cube("hand_r", (sx - 4, 27, -4), (8, 7, 8), "magma", ST2, VEIN)
            for j, dx in enumerate((-3, 0, 3)):
                g.spike(f"claw{j}", "hand_r", (sx + dx, 28, -2), (180, 0, 0), 2, 7, CRL)
    g.bone("orbit", "root", (0, 48, 0))
    for i in range(8):
        a = i * math.pi / 4
        g.cube("orbit", (math.cos(a) * 24 - 1.5, 42 + (i % 4) * 4, math.sin(a) * 24 - 1.5), (3, 8 if i % 2 else 5, 3), "crystal", CRL)
    g.export()


def shard():
    g = Geo("crystal_shard")
    g.bone("shard", None, (0, 4, 0))
    g.cube("shard", (-1.5, 0, -1.5), (3, 8, 3), "crystal", "#e0a8ff")
    for i, (rx, rz) in enumerate(((0, 45), (0, -45), (45, 0), (-45, 0))):
        g.spike(f"s{i}", "shard", (0, 3, 0), (rx, 0, rz), 2, 5, "#c88bff")
    g.export()
    bolts()


def bolts():
    """Other projectile looks; root bone is called "shard" so they share the spin animation."""
    g = Geo("bolt_soul")                                   # ghostly skull wrapped in soul flame
    g.bone("shard", None, (0, 4, 0))
    g.cube("shard", (-2.5, 1.5, -2.5), (5, 5, 5), "bone", "#d8e8e0", None, "x_hollow", "#40f0ff")
    g.cube("shard", (-1.5, 0.5, -2.6), (3, 1, 1), "bone", "#b8c8c0")
    for i, (x, z) in enumerate(((0, 3), (-2, 2.5), (2, 2.5))):
        g.spike(f"f{i}", "shard", (x, 4, z), (-70, 0, x * 8), 2, 5, "#30d8ff", "glow")
    g.export()
    g = Geo("bolt_fire")                                   # molten ingot
    g.bone("shard", None, (0, 2, 0))
    g.cube("shard", (-3, 0, -1.5), (6, 2, 3), "magma", "#5a1a0a", "#ffb030")
    g.cube("shard", (-2.5, 2, -1), (5, 1, 2), "glow", "#ff8a1a", glow=True)
    g.export()
    g = Geo("bolt_star")                                   # four-pointed star
    g.bone("shard", None, (0, 4, 0))
    g.cube("shard", (-1.5, 2.5, -1.5), (3, 3, 3), "glow", "#fff4c0", glow=True)
    for i, rot in enumerate(((0, 0, 0), (0, 0, 90), (0, 0, 180), (0, 0, 270), (90, 0, 0), (-90, 0, 0))):
        g.spike(f"p{i}", "shard", (0, 4, 0), rot, 2, 5, "#ffe880", "glow")
    g.export()
    g = Geo("bolt_poison")                                 # clay bomb with a lit fuse
    g.bone("shard", None, (0, 3, 0))
    g.cube("shard", (-2.5, 0, -2.5), (5, 5, 5), "wood", "#6a4a2a", "#4a3018")
    g.cube("shard", (-2.6, 2, -2.6), (5.2, 1, 5.2), "cloth", "#5a8a2a")
    g.cube("shard", (-0.5, 5, -0.5), (1, 2, 1), "wood", "#c8b080")
    g.cube("shard", (-0.5, 7, -0.5), (1, 1, 1), "glow", "#ffd040", glow=True)
    g.export()
    g = Geo("bolt_frost")                                  # ice shard
    g.bone("shard", None, (0, 4, 0))
    g.cube("shard", (-1, 0, -1), (2, 8, 2), "ice", "#c8f0ff")
    for i, (rx, rz) in enumerate(((0, 40), (0, -40), (40, 0))):
        g.spike(f"s{i}", "shard", (0, 2, 0), (rx, 0, rz), 2, 4, "#9fe0ff", "ice")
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
    walk = {k: v for k, v in idle.items() if k not in ("shoulder_l", "shoulder_r", "head")}
    W = 360
    walk.update({
        "leg_l": {"rotation": [sin(W, -32), 0, 0]}, "leg_r": {"rotation": [sin(W, 32), 0, 0]},
        "shin_l": {"rotation": [f"math.max(0,{sin(W, 45, 90)})", 0, 0]}, "shin_r": {"rotation": [f"math.max(0,{sin(W, -45, 90)})", 0, 0]},
        "foot_l": {"rotation": [sin(W, 10, 30), 0, 0]}, "foot_r": {"rotation": [sin(W, -10, 30), 0, 0]},
        "torso": {"rotation": [8, sin(W, 7), sin(W, -3)], "position": [0, f"math.abs({sin(W, 2)})*-1", 0]},
        "chest": {"rotation": [sin(2 * W, 2), sin(W, -5), 0]},
        "shoulder_l": {"rotation": [sin(W, 26), 0, -4]}, "shoulder_r": {"rotation": [sin(W, -26), 0, 4]},
        "forearm_l": {"rotation": [f"-12+{sin(W, -10)}", 0, 0]}, "forearm_r": {"rotation": [f"-12+{sin(W, 10)}", 0, 0]},
        "head": {"rotation": [-6, sin(W, -4), 0]},
        "cape1": {"rotation": [f"12+{sin(2 * W, 4)}", 0, 0]}, "cape2": {"rotation": [f"8+{sin(2 * W, 5, 40)}", 0, 0]},
        "cape3": {"rotation": [f"6+{sin(2 * W, 6, 80)}", 0, 0]}})
    legs = {k: walk.pop(k) for k in ("leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r")}
    A["move.walk"] = {"loop": True, "animation_length": 1.0, "bones": walk}
    A["legs.walk"] = {"loop": True, "animation_length": 1.0, "bones": legs}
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
    A["misc.phase_transition"] = {"animation_length": 2.5, "bones": {
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.8, [35, 0, 0]), (1.4, [35, 0, 0]), (1.7, [-30, 0, 0]), (2.2, [-25, 0, 0]), (2.5, [0, 0, 0])]),
                  "position": kf([(0, [0, 0, 0]), (0.8, [0, -6, 0]), (1.4, [0, -6, 0]), (1.7, [0, 3, 0]), (2.5, [0, 0, 0])])},
        "leg_l": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-35, 0, 0]), (1.4, [-35, 0, 0]), (1.7, [0, 0, 0])])},
        "leg_r": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-35, 0, 0]), (1.4, [-35, 0, 0]), (1.7, [0, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [0, 0, 0]), (0.8, [60, 0, 0]), (1.4, [60, 0, 0]), (1.7, [0, 0, 0])])},
        "shin_r": {"rotation": kf([(0, [0, 0, 0]), (0.8, [60, 0, 0]), (1.4, [60, 0, 0]), (1.7, [0, 0, 0])])},
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-70, -40, 0]), (1.4, [-70, -40, 0]), (1.7, [-60, 0, -80]), (2.2, [-60, 0, -80]), (2.5, [0, 0, 0])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-70, 40, 0]), (1.4, [-70, 40, 0]), (1.7, [-60, 0, 80]), (2.2, [-60, 0, 80]), (2.5, [0, 0, 0])])},
        "forearm_l": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-80, 0, 0]), (1.4, [-80, 0, 0]), (1.7, [0, 0, 0])])},
        "forearm_r": {"rotation": kf([(0, [0, 0, 0]), (0.8, [-80, 0, 0]), (1.4, [-80, 0, 0]), (1.7, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.8, [30, 0, 0]), (1.7, [-40, 0, 0]), (2.2, [-35, 0, 0]), (2.5, [0, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (1.7, [45, 0, 0]), (2.2, [45, 0, 0]), (2.5, [0, 0, 0])])},
        "core": {"scale": kf([(0, [1, 1, 1]), (1.4, [0.6, 0.6, 0.6]), (1.7, [2.2, 2.2, 1.5]), (2.5, [1.3, 1.3, 1.1])])},
        "halo": {"scale": kf([(0, [1, 1, 1]), (1.4, [0.5, 0.5, 0.5]), (1.7, [1.6, 1.6, 1.6]), (2.5, [1.2, 1.2, 1.2])]),
                 "rotation": [0, 0, "query.anim_time*-500"]},
        "orbit": {"scale": kf([(0, [1, 1, 1]), (1.4, [0.4, 1, 0.4]), (1.7, [1.8, 1, 1.8]), (2.5, [1, 1, 1])])}}}
    A["attack.charge"] = {"animation_length": 1.6, "bones": {
        "torso": {"rotation": kf([(0, [0, 0, 0]), (0.5, [30, 0, 0]), (1.4, [38, 0, 0]), (1.6, [0, 0, 0])]),
                  "position": kf([(0, [0, 0, 0]), (0.5, [0, -4, 0]), (0.6, [0, 0, 0])])},
        "shoulder_l": {"rotation": kf([(0, [0, 0, 0]), (0.5, [55, 0, -25]), (1.4, [40, 0, -25]), (1.6, [0, 0, 0])])},
        "shoulder_r": {"rotation": kf([(0, [0, 0, 0]), (0.5, [55, 0, 25]), (1.4, [40, 0, 25]), (1.6, [0, 0, 0])])},
        "leg_l": {"rotation": [sin(900, -42), 0, 0]},
        "leg_r": {"rotation": [sin(900, 42), 0, 0]},
        "shin_l": {"rotation": [f"math.max(0,{sin(900, 60, 90)})", 0, 0]},
        "shin_r": {"rotation": [f"math.max(0,{sin(900, -60, 90)})", 0, 0]},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-30, 0, 0]), (1.6, [0, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.5, [40, 0, 0]), (1.4, [35, 0, 0]), (1.6, [0, 0, 0])])},
        "cape1": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-55, 0, 0]), (1.4, [-55, 0, 0]), (1.6, [0, 0, 0])])},
        "cape2": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-25, 0, 0]), (1.6, [0, 0, 0])])}}}
    A["attack.shatter"] = A["attack.stomp"]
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
