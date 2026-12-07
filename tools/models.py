"""Entity model specs (cubes + animations) and procedural textures painted onto their UV layout."""
import json, math, random
from PIL import Image

PI = math.pi


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def clamp(v):
    return max(0, min(255, int(v)))


def mul(c, f, add=0):
    return tuple(clamp(x * f + add) for x in c)


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Model:
    def __init__(self, name):
        self.name = name
        self.parts = []
        self.index = {}

    def part(self, name, parent="", pivot=(0, 0, 0), rot=(0, 0, 0), anim=None):
        p = {"name": name, "parent": parent, "pivot": list(pivot), "rot": list(rot), "cubes": [], "anim": anim or []}
        self.parts.append(p)
        self.index[name] = p
        return p

    def cube(self, part, frm, size, pat, col, col2=None, face=None, inflate=0.0, eye=None, mirror=False):
        self.index[part]["cubes"].append({"from": list(frm), "size": [int(s) for s in size], "pat": pat, "col": col,
                                          "col2": col2, "face": face, "inflate": inflate, "eye": eye, "mirror": mirror})

    # ------------------------------------------------------------ texture layout
    def pack(self):
        cubes = [c for p in self.parts for c in p["cubes"]]
        order = sorted(cubes, key=lambda c: -(c["size"][2] + c["size"][1]))
        for W in (64, 128, 256):
            x = y = shelf = 0
            ok = True
            for c in order:
                w, h, d = c["size"]
                cw, ch = 2 * d + 2 * w, d + h
                if cw > W:
                    ok = False
                    break
                if x + cw > W:
                    x, y, shelf = 0, y + shelf, 0
                c["uv"] = [x, y]
                x += cw
                shelf = max(shelf, ch)
            if ok and y + shelf <= W:
                self.tex = (W, W if y + shelf > W // 2 else W // 2)
                return
        raise ValueError("model too big: " + self.name)

    def spec(self):
        return {"tex": list(self.tex), "parts": [
            {"name": p["name"], "parent": p["parent"], "pivot": p["pivot"], "rot": p["rot"], "anim": p["anim"],
             "cubes": [{"uv": c["uv"], "from": c["from"], "size": c["size"], "inflate": c["inflate"], "mirror": c["mirror"]}
                       for c in p["cubes"]]} for p in self.parts]}

    # ------------------------------------------------------------ painting
    def paint(self, seed=0, recolor=None):
        W, H = self.tex
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rnd = random.Random(hash(self.name) % 10000 + seed)
        for p in self.parts:
            for c in p["cubes"]:
                paint_cube(img, c, rnd, recolor)
        return img


FACE_LIGHT = {"top": 1.12, "bottom": 0.72, "right": 0.9, "front": 1.0, "left": 0.9, "back": 0.82}


def faces(c):
    u, v = c["uv"]
    w, h, d = c["size"]
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


def pattern(pat, x, y, w, h, base, col2, rnd, face):
    n = rnd.uniform(-9, 9)
    c = mul(base, 1.0, n)
    if pat == "fur":
        if (x * 7 + y * 3 + rnd.randint(0, 2)) % 5 == 0: c = mul(c, 0.82)
        if y == 0 and face not in ("top", "bottom"): c = mul(c, 1.12)
    elif pat == "stone":
        r = rnd.random()
        if r < 0.1: c = mul(c, 0.75)
        elif r < 0.16: c = mul(c, 1.18)
    elif pat == "crystal":
        if (x + y) % 6 == 0: c = mix(c, (255, 255, 255), 0.35)
        elif (x - y) % 7 == 0: c = mul(c, 0.78)
        if rnd.random() < 0.03: c = (255, 255, 255)
    elif pat == "bark":
        if x % 3 == 0: c = mul(c, 0.72)
        if rnd.random() < 0.04: c = mul(c, 0.6)
    elif pat == "leaf":
        r = rnd.random()
        c = mul(c, 0.75) if r < 0.25 else mul(c, 1.15) if r < 0.4 else c
    elif pat == "cloth":
        if (x + y) % 2 == 0: c = mul(c, 0.94)
        if col2 and y >= h - 2: c = hexc(col2)
    elif pat == "metal":
        if y == 0 or x == 0: c = mul(c, 1.25)
        if y == h - 1 or x == w - 1: c = mul(c, 0.7)
        if col2 and (x, y) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)): c = hexc(col2)
    elif pat == "scale":
        if (x + (y % 2)) % 3 == 0: c = mul(c, 0.8)
        if (x + y) % 5 == 0: c = mul(c, 1.15)
    elif pat == "bone":
        if rnd.random() < 0.05: c = mul(c, 0.7)
    elif pat == "magma":
        c = mul(c, 0.9)
        if col2 and ((x * 3 + y * 5) % 11 == 0 or (x * 5 - y * 2) % 13 == 0 or rnd.random() < 0.05):
            c = hexc(col2)
    elif pat == "ice":
        if (x - y) % 5 == 0: c = mix(c, (255, 255, 255), 0.4)
    elif pat == "pumpkin":
        if x % 3 == 0: c = mul(c, 0.8)
        if y == 0: c = mul(c, 0.9)
    elif pat == "chitin":
        if y % 4 == 3: c = mul(c, 0.7)
        if y % 4 == 0: c = mul(c, 1.15)
    elif pat == "mud":
        r = rnd.random()
        c = mul(c, 0.75) if r < 0.3 else c
        if col2 and rnd.random() < 0.12: c = hexc(col2)
    elif pat == "skin":
        pass
    elif pat == "wood":
        if y % 4 == 0: c = mul(c, 0.85)
    elif pat == "glow":
        c = mix(c, (255, 255, 255), 0.15 if (x + y) % 3 == 0 else 0)
    return c


def paint_cube(img, c, rnd, recolor):
    base = hexc((recolor or {}).get(c["col"], c["col"]))
    col2 = (recolor or {}).get(c["col2"], c["col2"]) if c["col2"] else None
    for name, (u, v, w, h) in faces(c).items():
        f = FACE_LIGHT[name]
        for y in range(h):
            for x in range(w):
                col = pattern(c["pat"], x, y, w, h, mul(base, f), col2, rnd, name)
                # soft edge shading
                if name not in ("top", "bottom") and y == h - 1:
                    col = mul(col, 0.85)
                if 0 <= u + x < img.width and 0 <= v + y < img.height:
                    img.putpixel((u + x, v + y), col + (255,))
        if name == "front" and c["face"]:
            draw_face(img, c["face"], u, v, w, h, c.get("eye") or "#ffffff", base)


def draw_face(img, kind, u, v, w, h, eye, base):
    E = hexc(eye)
    dark = (20, 16, 18)
    def put(x, y, col):
        if 0 <= x < w and 0 <= y < h:
            img.putpixel((u + x, v + y), col + (255,))
    ey = max(1, int(h * 0.42))
    lx, rx = max(1, int(w * 0.25)), min(w - 2, int(w * 0.75) - 1)
    if kind in ("eyes", "beast", "goblin"):
        for x in (lx, rx):
            put(x, ey, E); put(x + 1, ey, dark if kind != "goblin" else E)
            put(x, ey - 1, mul(base, 0.7))
            put(x + 1, ey - 1, mul(base, 0.7))
        if kind == "beast":
            for x in range(w // 2 - 1, w // 2 + 1):
                put(x, h - 2, dark)
        if kind == "goblin":
            for x in range(w // 2 - 2, w // 2 + 2):
                put(x, h - 2, dark)
            put(w // 2 - 2, h - 3, (240, 240, 220)); put(w // 2 + 1, h - 3, (240, 240, 220))
    elif kind == "glow_eyes":
        for x in (lx, rx):
            put(x, ey, E); put(x + 1, ey, E)
            put(x, ey + 1, mul(E, 0.6)); put(x + 1, ey + 1, mul(E, 0.6))
    elif kind == "cyclops":
        cx = w // 2 - 1
        for dx in range(3):
            for dy in range(2):
                put(cx + dx - 0, ey + dy, E)
        put(cx + 1, ey, (255, 255, 255))
    elif kind == "pumpkin":
        for i in range(3):
            put(lx + i - 1, ey - i + 1, E); put(lx + 1, ey - 1, E)
            put(rx - i + 2, ey - i + 1, E); put(rx, ey - 1, E)
        for x in range(lx - 1, rx + 3):
            put(x, h - 3, E if x % 2 else dark)
            put(x, h - 4, E if x % 2 == 0 else mul(base, 0.8))
    elif kind == "skull":
        for x in (lx, rx):
            for dy in range(2):
                put(x, ey + dy, dark); put(x + 1, ey + dy, dark)
        put(w // 2, ey + 3, dark)


# ================================================================ builders
def humanoid(m, pal, head=(8, 8, 8), body=(8, 12, 4), arm=(4, 12, 4), leg=(4, 12, 4), face="eyes", eye="#ffffff",
             mats=None, hunch=0.0, arm_gap=0.0):
    mats = mats or {}
    hp, hc = mats.get("head", ("skin", pal["skin"]))
    bp, bc = mats.get("body", ("cloth", pal.get("cloth", pal["skin"])))
    ap, ac = mats.get("arm", ("skin", pal["skin"]))
    lp, lc = mats.get("leg", ("cloth", pal.get("legs", pal.get("cloth", pal["skin"]))))
    ly = 24 - leg[1]
    by = ly - body[1]
    m.part("body", "", (0, by, 0), (hunch, 0, 0), [{"t": "sway", "axis": "x", "speed": 0.08, "amp": 0.03}])
    m.cube("body", (-body[0] / 2, 0, -body[2] / 2), body, bp, bc, pal.get("trim"))
    hy = by + (body[1] * math.sin(hunch) * 0 if hunch else 0)
    m.part("head", "", (0, by + hunch * 4, -hunch * 6), (0, 0, 0), [{"t": "head"}])
    m.cube("head", (-head[0] / 2, -head[1], -head[2] / 2), head, hp, hc, None, face, eye=eye)
    ax = body[0] / 2 + arm[0] / 2 + arm_gap
    m.part("right_arm", "", (-ax, by + 2 + hunch * 3, -hunch * 4), (0, 0, 0), [{"t": "arm", "phase": 0, "amp": 1}])
    m.cube("right_arm", (-arm[0] / 2, -2, -arm[2] / 2), arm, ap, ac)
    m.part("left_arm", "", (ax, by + 2 + hunch * 3, -hunch * 4), (0, 0, 0), [{"t": "arm", "phase": 1, "amp": 1}])
    m.cube("left_arm", (-arm[0] / 2, -2, -arm[2] / 2), arm, ap, ac, mirror=True)
    lx = leg[0] / 2 + 0.1
    m.part("right_leg", "", (-lx, ly, 0), (0, 0, 0), [{"t": "leg", "phase": 1, "amp": 1}])
    m.cube("right_leg", (-leg[0] / 2, 0, -leg[2] / 2), leg, lp, lc)
    m.part("left_leg", "", (lx, ly, 0), (0, 0, 0), [{"t": "leg", "phase": 0, "amp": 1}])
    m.cube("left_leg", (-leg[0] / 2, 0, -leg[2] / 2), leg, lp, lc, mirror=True)
    return {"by": by, "ly": ly}


def spikes(m, part, base, positions, pat, col, size=(2, 5, 2)):
    for i, (x, y, z, rx, rz) in enumerate(positions):
        n = f"{part}_spike{i}"
        m.part(n, part, (x, y, z), (rx, 0, rz))
        m.cube(n, (-size[0] / 2, -size[1], -size[2] / 2), size, pat, col)


def legs6(m, parent, y, xs, length, pat, col, thick=2, z_spread=4, count=3):
    i = 0
    for side in (-1, 1):
        for k in range(count):
            n = f"leg_{'l' if side > 0 else 'r'}{k}"
            z = (k - (count - 1) / 2) * z_spread
            m.part(n, parent, (side * xs, y, z), (0, -side * (k - 1) * 0.35, side * 0.6),
                   [{"t": "spider", "phase": (k + (0 if side > 0 else 1)) % 2, "amp": 1, "side": side}])
            m.cube(n, (0 if side > 0 else -length, -thick / 2, -thick / 2), (length, thick, thick), pat, col, mirror=side < 0)
            i += 1


def quad_legs(m, w, z_front, z_back, y, size, pat, col):
    for n, x, z, ph in (("leg_fr", -w, z_front, 0), ("leg_fl", w, z_front, 1), ("leg_br", -w, z_back, 1), ("leg_bl", w, z_back, 0)):
        m.part(n, "", (x, y, z), (0, 0, 0), [{"t": "leg", "phase": ph, "amp": 0.8}])
        m.cube(n, (-size[0] / 2, 0, -size[2] / 2), size, pat, col)


def tail_chain(m, parent, start, seg, n, rot_step, pat, col, col_end=None, end_size=None, anim=True):
    prev = parent
    for i in range(n):
        name = f"tail{i}"
        piv = start if i == 0 else (0, 0, seg[2] - 0.5)
        m.part(name, prev, piv, (rot_step, 0, 0), [{"t": "tail", "amp": 0.6 / (i + 1)}] if anim else [])
        s = end_size if (i == n - 1 and end_size) else seg
        m.cube(name, (-s[0] / 2, -s[1] / 2, 0), s, pat, col_end if (i == n - 1 and col_end) else col)
        prev = name


# ================================================================ entity definitions
def build(name):
    m = Model(name)
    if name == "crystal_crawler":
        m.part("body", "", (0, 18, 0), (0, 0, 0), [{"t": "sway", "axis": "y", "speed": 0.05, "amp": 0.04}])
        m.cube("body", (-5, -4, -2), (10, 7, 12), "stone", "#c8bde0", "#b37bff")
        m.part("head", "body", (0, -1, -2), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-4, -3, -6), (8, 6, 6), "stone", "#d8d0ec", None, "glow_eyes", eye="#e0b0ff")
        spikes(m, "body", None, [(-3, -4, 3, -0.3, -0.3), (2, -4, 5, -0.4, 0.3), (0, -4, 8, -0.6, 0), (-2, -3, 7, -0.2, -0.4), (3, -3, 2, 0, 0.5)],
               "crystal", "#b37bff", (2, 6, 2))
        legs6(m, "body", 0, 5, 9, "stone", "#a89cc8", count=4, z_spread=3)
    elif name == "forest_goblin":
        humanoid(m, {"skin": "#6aa84f", "cloth": "#7a5a34", "legs": "#5a4024"}, head=(8, 7, 7), body=(6, 7, 3), arm=(2, 7, 2), leg=(2, 6, 2),
                 face="goblin", eye="#ffe040", mats={"body": ("cloth", "#7a5a34")})
        for side in (-1, 1):
            n = f"ear_{side}"
            m.part(n, "head", (side * 4, -4, 0), (0, side * -0.3, side * 0.5))
            m.cube(n, (0 if side > 0 else -5, -1, 0), (5, 2, 1), "skin", "#5f9a46")
    elif name == "magma_salamander":
        m.part("body", "", (0, 17, 0), (0, 0, 0))
        m.cube("body", (-4, -3, -8), (8, 5, 16), "magma", "#3a2420", "#ff7a1a")
        m.part("head", "body", (0, -1, -8), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-3, -3, -7), (6, 4, 7), "magma", "#3f2620", "#ffaa30", "glow_eyes", eye="#ffcc40")
        tail_chain(m, "body", (0, -1, 8), (4, 3, 6), 3, 0.15, "magma", "#3a2420", None, (2, 2, 6))
        for n, x, z, ph in (("leg_fr", -4, -5, 0), ("leg_fl", 4, -5, 1), ("leg_br", -4, 5, 1), ("leg_bl", 4, 5, 0)):
            m.part(n, "", (x, 19, z), (0, 0, x / abs(x) * -0.4), [{"t": "leg", "phase": ph, "amp": 0.7}])
            m.cube(n, (-1.5, 0, -1.5), (3, 5, 3), "magma", "#2e1e1a", "#ff7a1a")
    elif name in ("snow_troll", "yeti_king"):
        big = name == "yeti_king"
        humanoid(m, {"skin": "#e8f0f8", "cloth": "#d8e4f0"}, head=(10, 9, 9), body=(16, 14, 9), arm=(6, 18, 6), leg=(6, 9, 6),
                 face="glow_eyes" if big else "eyes", eye="#40c0ff", hunch=0.35,
                 mats={"head": ("fur", "#eef4fa"), "body": ("fur", "#dce8f4"), "arm": ("fur", "#e4eef8"), "leg": ("fur", "#d0dcea")})
        for side in (-1, 1):
            n = f"tusk_{side}"
            m.part(n, "head", (side * 3, -1, -5), (-0.4, 0, side * 0.2))
            m.cube(n, (-0.5, -3, -0.5), (1, 4, 1), "bone", "#f8f0e0")
        if big:
            spikes(m, "head", None, [(x, -9, z, rx, rz) for x, z, rx, rz in ((-4, -2, -0.2, -0.3), (0, -3, -0.2, 0), (4, -2, -0.2, 0.3), (-2, 2, 0.3, -0.2), (2, 2, 0.3, 0.2))],
                   "ice", "#9fe0ff", (2, 6, 2))
            spikes(m, "body", None, [(-6, 1, 2, 0.4, -0.5), (6, 1, 2, 0.4, 0.5), (0, 2, 4, 0.6, 0)], "ice", "#bfefff", (3, 7, 3))
    elif name in ("desert_scorpion", "scorpion_queen"):
        queen = name == "scorpion_queen"
        col, col2 = ("#c8963c", "#7a5520") if not queen else ("#d8a848", "#ffd060")
        m.part("body", "", (0, 18, 0), (0, 0, 0))
        m.cube("body", (-5, -3, -6), (10, 5, 12), "chitin", col)
        m.part("head", "body", (0, -1, -6), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-4, -2, -4), (8, 4, 4), "chitin", col, None, "glow_eyes", eye="#ff3020")
        for side in (-1, 1):
            n = f"claw_{side}"
            m.part(n, "head", (side * 4, 0, -2), (0, side * 0.5, 0), [{"t": "sway", "axis": "y", "speed": 0.2, "amp": 0.15, "phase": side}])
            m.cube(n, (-1.5 if side < 0 else -1.5, -1, -7), (3, 3, 7), "chitin", col)
            m.part(n + "_pincer", n, (0, 0, -7), (0, 0, 0), [{"t": "sway", "axis": "y", "speed": 0.4, "amp": 0.2}])
            m.cube(n + "_pincer", (-2, -1.5, -4), (4, 3, 4), "chitin", col2)
        tail_chain(m, "body", (0, -2, 6), (4, 3, 5), 5, 0.55, "chitin", col, col2 if not queen else "#ff5030", (3, 3, 4))
        legs6(m, "body", 1, 5, 8, "chitin", col2, count=3, z_spread=4)
        if queen:
            spikes(m, "head", None, [(-3, -2, -2, -0.2, -0.3), (0, -2, -2, -0.2, 0), (3, -2, -2, -0.2, 0.3)], "metal", "#ffd060", (1, 3, 1))
    elif name in ("bog_lurker", "bog_mother"):
        mother = name == "bog_mother"
        if mother:
            humanoid(m, {"skin": "#4a6a34"}, head=(8, 8, 8), body=(18, 16, 14), arm=(5, 18, 5), leg=(6, 8, 6), face="glow_eyes", eye="#c8ff60",
                     hunch=0.25, mats={"head": ("mud", "#4a6034"), "body": ("mud", "#3f5a2c"), "arm": ("mud", "#46623a"), "leg": ("mud", "#3a4a2a")})
            spikes(m, "body", None, [(-5, 0, 6, 0.6, -0.3), (4, 1, 7, 0.7, 0.3), (0, 2, 7, 0.9, 0), (-6, 4, 6, 0.5, -0.6)],
                   "pumpkin", "#c04030", (4, 3, 4))
        else:
            humanoid(m, {"skin": "#5a7a3a"}, head=(8, 8, 8), body=(8, 12, 5), arm=(3, 15, 3), leg=(4, 10, 4), face="glow_eyes", eye="#c8ff60",
                     hunch=0.4, mats={"head": ("mud", "#4f6e36"), "body": ("mud", "#46602e"), "arm": ("mud", "#4f6e36"), "leg": ("mud", "#3e5228")})
        for i, (x, z) in enumerate(((-3, -4), (2, -4), (0, 4))):
            n = f"moss{i}"
            m.part(n, "head", (x, -1, z), (0, 0, 0), [{"t": "sway", "axis": "z", "speed": 0.1, "amp": 0.1, "phase": i}])
            m.cube(n, (-1, 0, -0.5), (2, 6, 1), "leaf", "#6a8a3a")
    elif name in ("scarecrow", "pumpkin_king"):
        king = name == "pumpkin_king"
        humanoid(m, {"skin": "#c8a060", "cloth": "#5a3a6a" if king else "#8a7040"}, head=(10, 10, 10), body=(8, 13, 4), arm=(3, 13, 3),
                 leg=(3, 13, 3), face="pumpkin", eye="#ffd040",
                 mats={"head": ("pumpkin", "#e87a1a"), "body": ("cloth", "#3a2244" if king else "#8a7040"),
                       "arm": ("cloth", "#3a2244" if king else "#c8a060"), "leg": ("cloth", "#2a1a30" if king else "#6a5030")})
        m.index["right_arm"]["rot"] = [0, 0, 1.2] if not king else [0, 0, 0]
        m.index["left_arm"]["rot"] = [0, 0, -1.2] if not king else [0, 0, 0]
        m.part("stem", "head", (0, -10, 0), (0.2, 0, 0.1))
        m.cube("stem", (-1, -3, -1), (2, 3, 2), "wood", "#4a6a2a")
        if king:
            spikes(m, "head", None, [(-4, -10, -4, -0.1, -0.2), (0, -10, -5, -0.2, 0), (4, -10, -4, -0.1, 0.2), (-4, -10, 4, 0.1, -0.2), (4, -10, 4, 0.1, 0.2)],
                   "metal", "#ffcc33", (2, 4, 2))
            m.part("cape", "body", (0, 0, 2), (0.15, 0, 0), [{"t": "sway", "axis": "x", "speed": 0.1, "amp": 0.08}])
            m.cube("cape", (-5, 0, 0), (10, 22, 1), "cloth", "#6a1a2a", "#ffcc33")
            m.part("scythe", "right_arm", (0, 10, 0), (1.4, 0, 0))
            m.cube("scythe", (-0.5, -16, -0.5), (1, 24, 1), "wood", "#3a2a1a")
            m.part("scythe_blade", "scythe", (0, -16, 0), (0, 0, 0))
            m.cube("scythe_blade", (-0.5, -1, -10), (1, 3, 10), "metal", "#c8c8d0")
    elif name == "jade_mantis":
        m.part("body", "", (0, 14, 0), (-0.25, 0, 0), [{"t": "sway", "axis": "x", "speed": 0.06, "amp": 0.04}])
        m.cube("body", (-3, -10, -2), (6, 10, 4), "chitin", "#2fb07a")
        m.part("abdomen", "", (0, 14, 1), (0.2, 0, 0))
        m.cube("abdomen", (-3, -2, 0), (6, 5, 10), "chitin", "#28a06c")
        m.part("head", "", (0, 4, -3), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-3, -4, -3), (6, 4, 4), "chitin", "#3fd08a", None, "glow_eyes", eye="#f0ff60")
        for side in (-1, 1):
            n = f"antenna_{side}"
            m.part(n, "head", (side * 1.5, -4, -2), (-0.6, 0, side * 0.3), [{"t": "sway", "axis": "x", "speed": 0.15, "amp": 0.15}])
            m.cube(n, (-0.5, -6, -0.5), (1, 6, 1), "chitin", "#1e8a5a")
            a = "right_arm" if side < 0 else "left_arm"
            m.part(a, "", (side * 3.5, 6, -3), (-0.8, 0, 0), [{"t": "arm", "phase": 0 if side < 0 else 1, "amp": 0.6}])
            m.cube(a, (-1, -1, -1), (2, 8, 2), "chitin", "#2fb07a")
            m.part(a + "_blade", a, (0, 7, 0), (-2.2, 0, 0))
            m.cube(a + "_blade", (-0.5, -1, -1), (1, 9, 3), "chitin", "#b8ffd8")
        for n, x, z, ph in (("leg_fr", -3, 1, 0), ("leg_fl", 3, 1, 1), ("leg_br", -3, 7, 1), ("leg_bl", 3, 7, 0)):
            m.part(n, "", (x, 14, z), (0, 0, (1 if x > 0 else -1) * -0.5), [{"t": "leg", "phase": ph, "amp": 0.7}])
            m.cube(n, (-1, 0, -1), (2, 10, 2), "chitin", "#1e8a5a")
    elif name in ("beastfolk", "beastfolk_warrior"):
        warrior = name == "beastfolk_warrior"
        humanoid(m, {"skin": "#9a8a7a", "cloth": "#4a7a3a" if not warrior else "#6a4a2a"}, face="beast", eye="#ffd040",
                 mats={"head": ("fur", "#8a7a6a"), "arm": ("fur", "#8a7a6a"), "leg": ("cloth", "#5a4030"),
                       "body": ("cloth", "#3f6a34" if not warrior else "#5a3a24")})
        m.part("muzzle", "head", (0, -2, -4), (0, 0, 0))
        m.cube("muzzle", (-2, -1, -3), (4, 3, 3), "fur", "#c8baa8", None, "beast", eye="#202020")
        for side in (-1, 1):
            n = f"ear_{side}"
            m.part(n, "head", (side * 2.5, -8, 0), (0, 0, side * 0.2), [{"t": "sway", "axis": "z", "speed": 0.07, "amp": 0.06, "phase": side}])
            m.cube(n, (-1.5, -3, -0.5), (3, 3, 1), "fur", "#7a6a5a")
        m.part("tail", "body", (0, 10, 2), (0.6, 0, 0), [{"t": "tail", "amp": 1.0}])
        m.cube("tail", (-1.5, -1.5, 0), (3, 3, 8), "fur", "#8a7a6a")
        if warrior:
            for side in (-1, 1):
                n = f"pauldron_{side}"
                m.part(n, "right_arm" if side < 0 else "left_arm", (0, -2, 0), (0, 0, 0))
                m.cube(n, (-2.5, -1, -2.5), (5, 3, 5), "metal", "#8a8a90", "#d8c060")
            m.part("spear", "right_arm", (0, 9, -1), (1.57, 0, 0))
            m.cube("spear", (-0.5, -14, -0.5), (1, 24, 1), "wood", "#6a4a2a")
            m.part("spear_tip", "spear", (0, -14, 0), (0, 0, 0))
            m.cube("spear_tip", (-1, -4, -0.5), (2, 4, 1), "metal", "#d0d0d8")
    elif name == "amethyst_colossus":
        humanoid(m, {"skin": "#8a7aa8"}, head=(10, 10, 10), body=(20, 16, 12), arm=(8, 22, 8), leg=(8, 14, 8), face="cyclops", eye="#ff60ff",
                 mats={"head": ("stone", "#9a8ab8"), "body": ("stone", "#8a7aa8"), "arm": ("stone", "#9484b4"), "leg": ("stone", "#7a6a98")})
        spikes(m, "body", None, [(-9, 0, 0, 0, -0.5), (9, 0, 0, 0, 0.5), (-5, 2, 6, 0.6, -0.2), (5, 2, 6, 0.6, 0.2), (0, 4, 6, 0.8, 0), (0, 0, 3, 0.3, 0)],
               "crystal", "#c88bff", (4, 9, 4))
        spikes(m, "head", None, [(-3, -10, 0, -0.2, -0.3), (3, -10, 0, -0.2, 0.3)], "crystal", "#e0b0ff", (2, 5, 2))
    elif name == "elder_treant":
        humanoid(m, {"skin": "#5a4028"}, head=(10, 12, 10), body=(14, 20, 10), arm=(5, 22, 5), leg=(6, 16, 6), face="glow_eyes", eye="#a0ff60",
                 mats={"head": ("bark", "#5a4028"), "body": ("bark", "#4e3824"), "arm": ("bark", "#5a4028"), "leg": ("bark", "#46321e")})
        for i, (x, y, z, s) in enumerate(((-4, -12, 0, (10, 6, 10)), (3, -14, -2, (9, 5, 9)), (0, -16, 2, (8, 5, 8)), (-9, 0, 0, (8, 6, 8)), (9, -1, 0, (8, 6, 8)))):
            n = f"leaves{i}"
            parent = "head" if i < 3 else "body"
            m.part(n, parent, (x, y, z), (0, 0, 0), [{"t": "sway", "axis": "z", "speed": 0.05, "amp": 0.05, "phase": i}])
            m.cube(n, (-s[0] / 2, -s[1] / 2, -s[2] / 2), s, "leaf", "#3f8a2e")
        for side in (-1, 1):
            n = f"twig_{side}"
            m.part(n, "right_arm" if side < 0 else "left_arm", (side * 2, 14, 0), (0, 0, side * 0.8))
            m.cube(n, (-1, -6, -1), (2, 6, 2), "bark", "#5a4028")
    elif name == "magma_tyrant":
        humanoid(m, {"skin": "#3a2420"}, head=(10, 9, 9), body=(18, 16, 10), arm=(7, 18, 7), leg=(7, 14, 7), face="glow_eyes", eye="#ffe040",
                 hunch=0.2, mats={"head": ("magma", "#3a2420"), "body": ("magma", "#34201c"), "arm": ("magma", "#3a2420"), "leg": ("magma", "#2e1c18")})
        for c in m.index.values():
            for cb in c["cubes"]:
                cb["col2"] = "#ff7a1a"
        for side in (-1, 1):
            n = f"horn_{side}"
            m.part(n, "head", (side * 4, -8, -1), (-0.3, 0, side * 0.6))
            m.cube(n, (-1, -6, -1), (2, 6, 2), "bone", "#2a2020")
            m.part(n + "b", n, (0, -6, 0), (-0.6, 0, 0))
            m.cube(n + "b", (-0.5, -4, -0.5), (1, 4, 1), "bone", "#ffb040")
        tail_chain(m, "body", (0, 13, 4), (5, 4, 7), 3, 0.5, "magma", "#34201c", None, (3, 3, 7))
        for c in m.parts:
            for cb in c["cubes"]:
                if cb["pat"] == "magma":
                    cb["col2"] = "#ff7a1a"
    elif name == "jade_ronin":
        humanoid(m, {"skin": "#d8b890", "cloth": "#1e6a4a"}, face="glow_eyes", eye="#60ffb0",
                 mats={"head": ("skin", "#3a3a40"), "body": ("metal", "#2fa87a"), "arm": ("cloth", "#1e6a4a"), "leg": ("cloth", "#16523a")})
        m.part("hat", "head", (0, -8, 0), (0, 0, 0))
        m.cube("hat", (-8, -1, -8), (16, 1, 16), "wood", "#c8b070")
        m.part("hat_top", "hat", (0, -1, 0), (0, 0, 0))
        m.cube("hat_top", (-3, -2, -3), (6, 2, 6), "wood", "#b8a060")
        m.part("katana", "right_arm", (0, 9, -1), (1.57, 0, 0))
        m.cube("katana", (-0.5, -16, -0.5), (1, 16, 1), "metal", "#e0f0e8")
        m.cube("katana", (-1, 0, -1), (2, 1, 2), "metal", "#d8c060")
        m.cube("katana", (-0.5, 1, -0.5), (1, 4, 1), "cloth", "#202020")
        for side in (-1, 1):
            n = f"plate_{side}"
            m.part(n, "right_arm" if side < 0 else "left_arm", (0, -2, 0), (0, 0, side * 0.2))
            m.cube(n, (-3, -1, -3), (6, 4, 6), "metal", "#2fd08a", "#d8c060")
    else:
        raise KeyError(name)
    m.pack()
    return m


# body colour variants (beastfolk fur)
VARIANTS = {
    "beastfolk": [None, {"#8a7a6a": "#5a4a3a", "#7a6a5a": "#4a3a2a", "#c8baa8": "#a89070"},
                  {"#8a7a6a": "#d8d4cc", "#7a6a5a": "#c8c4bc", "#c8baa8": "#f0ece4"}],
    "beastfolk_warrior": [None, {"#8a7a6a": "#6a5a4a", "#7a6a5a": "#5a4a3a"}],
}
