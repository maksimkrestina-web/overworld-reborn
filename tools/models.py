"""Entity model specs (cubes + animations) and procedural textures painted onto their UV layout."""
import json, math, random, zlib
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
        self.index[part]["cubes"].append({"from": list(frm), "size": [int(s) for s in size],
                                          "fsize": [round(float(s), 3) for s in size], "pat": pat, "col": col,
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
        rnd = random.Random(zlib.crc32(self.name.encode()) % 10000 + seed)  # not hash(): str hashes change every run
        for p in self.parts:
            for c in p["cubes"]:
                paint_cube(img, c, rnd, recolor)
        return img


def faces(c):
    u, v = c["uv"]
    w, h, d = c["size"]
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


FACE_K = {"top": 0.10, "bottom": -0.22, "right": -0.04, "front": 0.0, "left": -0.04, "back": -0.08}
import colorsys


def shade(c, k):
    """Hue-shifted shading: highlights drift warm, shadows drift cool and more saturated."""
    r, g, b = [v / 255 for v in c[:3]]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if k >= 0:
        l = l + (1 - l) * min(1.0, k * 1.1)
        tgt = 0.14
        s = s * (1 - 0.15 * k)
    else:
        l = l * max(0.0, 1 + k * 1.15)
        tgt = 0.68
        s = min(1.0, s * (1 - 0.35 * k) + 0.03 * -k)
    d = ((tgt - h + 0.5) % 1.0) - 0.5
    h = (h + d * min(0.18, abs(k) * 0.35)) % 1.0
    rr, gg, bb = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return (clamp(rr * 255), clamp(gg * 255), clamp(bb * 255))


class Noise:
    def __init__(self, rnd, w, h, cell=2):
        self.cell = cell
        self.g = [[rnd.random() for _ in range(w // cell + 3)] for _ in range(h // cell + 3)]

    def __call__(self, x, y):
        c = self.cell
        gx, gy = x / c, y / c
        x0, y0 = int(gx), int(gy)
        fx, fy = gx - x0, gy - y0
        g = self.g
        a = g[y0][x0] * (1 - fx) + g[y0][x0 + 1] * fx
        b = g[y0 + 1][x0] * (1 - fx) + g[y0 + 1][x0 + 1] * fx
        return a * (1 - fy) + b * fy


def pattern(pat, x, y, w, h, face, n, n2, rnd, col2):
    """returns (k offset, override colour or None)"""
    k, over = (n - 0.5) * 0.16, None
    side = face not in ("top", "bottom")
    if pat == "fur":
        k += 0.10 if (x + int(n2 * 3)) % 3 == 0 else -0.03
        if side and (y + x // 2) % 4 == 3: k -= 0.07
    elif pat == "stone":
        k += (n2 - 0.5) * 0.22
        if abs(n2 - 0.5) < 0.035: k -= 0.28
        if rnd.random() < 0.05: k += 0.14
    elif pat == "crystal":
        band = (x + y) % 5
        k += 0.24 if band == 0 else 0.10 if band == 1 else -0.08
        if (x - y) % 7 == 0: k -= 0.15
        if rnd.random() < 0.025: over = (255, 255, 255)
    elif pat == "bark":
        groove = (x + int(n2 * 2.5)) % 3 == 0
        k += -0.24 if groove else 0.05
        if rnd.random() < 0.04: k -= 0.2
        if col2 and n2 > 0.82: over = hexc(col2)
    elif pat == "leaf":
        k += (n2 - 0.5) * 0.45
        if rnd.random() < 0.06: k += 0.22
        if col2 and rnd.random() < 0.05: over = hexc(col2)
    elif pat == "cloth":
        if (x + y) % 2 == 0: k -= 0.04
        if side and y % 5 == 4: k -= 0.08
        if col2 and side and (y >= h - 2 or y == 0): over = hexc(col2)
    elif pat == "metal":
        k += 0.08 - 0.1 * (y / max(1, h - 1))
        if x == 0 or y == 0: k += 0.22
        if x == w - 1 or y == h - 1: k -= 0.22
        if (x + y) % 6 == 2 and 0 < x < w - 1: k += 0.12
        if col2 and w > 3 and h > 3 and (x, y) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)): over = hexc(col2)
    elif pat == "scale":
        r = (x + (y // 2 % 2) * 2) % 4
        k += 0.16 if (y % 2 == 0 and r in (1, 2)) else -0.12 if r == 0 else 0.0
    elif pat == "bone":
        k += 0.06 - 0.06 * (y % 3)
        if abs(n2 - 0.5) < 0.03: k -= 0.25
    elif pat == "magma":
        k = -0.30 + (n - 0.5) * 0.2
        if col2 and (abs(n2 - 0.5) < 0.035 or rnd.random() < 0.01):
            over = shade(hexc(col2), 0.15 if abs(n2 - 0.5) < 0.03 else 0)
    elif pat == "ice":
        k += 0.08
        if (x - y) % 6 == 0: k += 0.3
        if (x - y) % 6 == 1: k += 0.12
    elif pat == "pumpkin":
        k += -0.22 if x % 4 == 0 else 0.08 if x % 4 == 2 else 0
    elif pat == "chitin":
        k += [0.18, 0.06, -0.02, -0.22][y % 4]
        if x == 0 or x == w - 1: k -= 0.08
    elif pat == "mud":
        k += (n2 - 0.5) * 0.4
        if col2 and n2 > 0.72: over = shade(hexc(col2), (n - 0.5) * 0.3)
    elif pat == "skin":
        k += (n - 0.5) * 0.06
    elif pat == "wood":
        k += -0.2 if y % 4 == 3 else 0.05
        if x % 7 == (y // 4) % 7 and y % 4 == 1: k -= 0.25
    elif pat == "glow":
        k += 0.18 if (x + y) % 3 == 0 else 0.05
    return k, over


def paint_cube(img, c, rnd, recolor):
    base = hexc((recolor or {}).get(c["col"], c["col"]))
    col2 = (recolor or {}).get(c["col2"], c["col2"]) if c["col2"] else None
    for name, (u, v, w, h) in faces(c).items():
        if w <= 0 or h <= 0: continue
        n1 = Noise(rnd, w, h, 2)
        n2 = Noise(rnd, w, h, 3)
        side = name not in ("top", "bottom")
        for y in range(h):
            for x in range(w):
                k, over = pattern(c["pat"], x, y, w, h, name, n1(x, y), n2(x, y), rnd, col2)
                k += FACE_K[name]
                if side:
                    k += 0.10 - 0.26 * (y / max(1, h - 1))        # top-lit gradient
                    if y == 0: k += 0.06
                    if y == h - 1: k -= 0.10                      # contact shadow
                    if (x == 0 or x == w - 1) and w > 2: k -= 0.06  # edge bevel
                col = over if over else shade(base, k)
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


# ================================================================ peaceful creatures
def critter(m, body, bcol, head, hcol, leg, lcol, pat="fur", col2=None, neck_up=2, face="eyes", eye="#16121a", hpat=None):
    bw, bh, bl = body
    lw, ll, ld = leg
    by = 24 - ll - bh / 2
    m.part("body", "", (0, by, 0), (0, 0, 0), [{"t": "sway", "axis": "z", "speed": 0.07, "amp": 0.025}])
    m.cube("body", (-bw / 2, -bh / 2, -bl / 2), body, pat, bcol, col2)
    hw, hh, hl = head
    m.part("head", "body", (0, -bh / 2 + 1 - neck_up, -bl / 2 + 1), (0, 0, 0), [{"t": "head"}])
    m.cube("head", (-hw / 2, -hh / 2, -hl + 1), head, hpat or pat, hcol, None, face, eye=eye)
    quad_legs(m, bw / 2 - lw / 2, -bl / 2 + ld / 2 + 1, bl / 2 - ld / 2 - 1, 24 - ll, (lw, ll, ld), pat, lcol)
    return by


def ears(m, size, x, y, z, col, pat="fur", tilt=0.25):
    for side in (-1, 1):
        n = f"ear_{side}"
        m.part(n, "head", (side * x, y, z), (0, 0, side * tilt))
        m.cube(n, (-size[0] / 2, -size[1], -size[2] / 2), size, pat, col)


def tail(m, size, y, z, col, col2=None, pat="fur", up=0.5):
    m.part("tail", "body", (0, y, z), (up, 0, 0), [{"t": "tail", "speed": 0.15, "amp": 0.25}])
    m.cube("tail", (-size[0] / 2, -size[1] / 2, 0), size, pat, col, col2)


def build_creature(name):
    m = Model(name)
    if name == "forest_deer":
        critter(m, (6, 6, 12), "#8a5a34", (4, 4, 6), "#946038", (2, 11, 2), "#6e4628", neck_up=5, col2="#e8d8b8")
        m.part("neck", "body", (0, -3, -5), (0.5, 0, 0))
        m.cube("neck", (-1.5, -5, -1.5), (3, 6, 3), "fur", "#8a5a34")
        m.cube("head", (-1, 0, -7), (2, 2, 2), "skin", "#2a1a14")
        for side in (-1, 1):
            n = f"antler_{side}"
            m.part(n, "head", (side * 1.5, -2, -2), (0.2, 0, side * 0.45))
            m.cube(n, (-0.5, -7, -0.5), (1, 7, 1), "bone", "#e8dcc0")
            m.cube(n, (-0.5, -5, -3), (1, 1, 3), "bone", "#e8dcc0")
            m.cube(n, (side * 0.5 - 0.5, -8, 0), (1, 1, 2), "bone", "#f0e6cc")
        ears(m, (1, 3, 2), 2.5, -1, -1, "#7a4e2c", tilt=0.9)
        tail(m, (2, 3, 1), -2, 6, "#f4ecdc", up=0.3)
    elif name == "crystal_beetle":
        m.part("body", "", (0, 19, 0), (0, 0, 0), [{"t": "sway", "axis": "y", "speed": 0.06, "amp": 0.04}])
        m.cube("body", (-4, -3, -4), (8, 5, 10), "chitin", "#4a3a7a")
        m.part("head", "body", (0, 0, -4), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-3, -2, -4), (6, 4, 4), "chitin", "#3a2e60", None, "glow_eyes", eye="#e0b0ff")
        spikes(m, "body", None, [(-2, -3, 0, -0.2, -0.3), (2, -3, 2, -0.3, 0.3), (0, -3, 4, -0.4, 0)], "crystal", "#c88bff", (2, 4, 2))
        legs6(m, "body", 1, 4, 5, "chitin", "#2e2450", count=3, z_spread=3, thick=1)
    elif name == "ash_boar":
        critter(m, (9, 8, 13), "#4a4040", (7, 6, 6), "#524646", (3, 6, 3), "#3a3232", neck_up=0, col2="#ff7a1a", pat="fur")
        m.cube("head", (-2, 0, -7), (4, 3, 2), "skin", "#6a5050")
        for side in (-1, 1):
            n = f"tusk_{side}"
            m.part(n, "head", (side * 2.5, 2, -5), (0.4, 0, 0))
            m.cube(n, (-0.5, -3, -0.5), (1, 3, 1), "bone", "#f0e8d0")
        m.part("mane", "body", (0, -4, -2), (0, 0, 0))
        m.cube("mane", (-1.5, -2, -5), (3, 2, 10), "magma", "#2a2020", "#ff8a2a")
        ears(m, (2, 2, 1), 3, -3, -1, "#3e3434")
        tail(m, (1, 4, 1), -3, 6.5, "#3a3232", up=0.8)
    elif name == "snow_hare":
        critter(m, (5, 5, 7), "#f0f4f8", (4, 4, 4), "#f4f8fc", (2, 3, 2), "#e0e8f0", neck_up=1)
        ears(m, (1, 6, 2), 1, -2, -1, "#f4f8fc", tilt=0.12)
        tail(m, (3, 3, 2), -1, 3.5, "#ffffff", up=0.0)
        m.cube("head", (-0.5, 0, -4), (1, 1, 1), "skin", "#e8a0a8")
    elif name == "sand_fennec":
        critter(m, (5, 5, 9), "#e8c088", (5, 4, 5), "#ecc690", (2, 5, 2), "#d8a868", neck_up=1)
        m.cube("head", (-1.5, 0, -6), (3, 2, 2), "skin", "#f4dcb0")
        m.cube("head", (-0.5, 0, -7), (1, 1, 1), "skin", "#221814")
        ears(m, (3, 5, 1), 2, -2, 0, "#e0b478", tilt=0.35)
        tail(m, (3, 3, 8), -1, 4.5, "#e8c088", "#fff4e0", up=0.6)
    elif name == "bog_capybara":
        critter(m, (9, 8, 13), "#8a6a48", (6, 6, 7), "#7e6042", (3, 4, 3), "#6a5038", neck_up=0, hpat="fur")
        m.cube("head", (-2.5, 0, -8), (5, 3, 2), "skin", "#6a4e36")
        ears(m, (1, 1, 1), 2.5, -3, -1, "#5a4030")
        m.part("lily", "head", (0, -3, -3), (0, 0.3, 0))
        m.cube("lily", (-2, -1, -2), (4, 1, 4), "leaf", "#4f8a3a", "#ffb0d0")
    elif name == "jade_red_panda":
        critter(m, (6, 6, 10), "#c8502a", (6, 5, 5), "#d05a30", (2, 5, 2), "#2e221e", neck_up=1, face="beast", eye="#1a1410")
        m.cube("head", (-2, 0, -5), (4, 2, 2), "skin", "#f4ece0")
        ears(m, (2, 2, 1), 2.5, -2.5, -1, "#f0e8dc", tilt=0.3)
        tail(m, (3, 3, 9), -2, 5, "#c8502a", "#5a2a18", pat="cloth", up=0.4)
    m.pack()
    return m


CREATURE_IDS = ("forest_deer", "crystal_beetle", "ash_boar", "snow_hare", "sand_fennec", "bog_capybara", "jade_red_panda")
_build_monster = build


def build(name):
    return build_creature(name) if name in CREATURE_IDS else _build_monster(name)


# ================================================================ bosses v2 (native scale, detailed)
def _arm(m, name, pivot, phase, rot=(0, 0, 0), amp=1.0):
    m.part(name, "", pivot, rot, [{"t": "arm", "phase": phase, "amp": amp}])


def _leg(m, name, pivot, phase, amp=1.0):
    m.part(name, "", pivot, (0, 0, 0), [{"t": "leg", "phase": phase, "amp": amp}])


def _spike(m, parent, name, pivot, rot, size, pat, col, col2=None):
    m.part(name, parent, pivot, rot)
    m.cube(name, (-size[0] / 2, -size[1], -size[2] / 2), size, pat, col, col2)


def build_boss(name):
    m = Model(name)
    if name == "amethyst_colossus":
        S, S2, CR = "#7d7196", "#5f5578", "#b37bff"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 9, 0, 2), ph, 0.6)
            m.cube(n, (-6, 0, -6), (12, 20, 12), "stone", S2, CR)
            m.cube(n, (-7, 18, -8), (14, 6, 15), "stone", S)
        m.part("body", "", (0, 0, 2), (0, 0, 0), [{"t": "breathe", "amp": 1.5}, {"t": "pose", "action": 2, "rx": -0.25}])
        m.cube("body", (-12, -8, -9), (24, 10, 18), "stone", S2, CR)
        m.cube("body", (-18, -32, -11), (36, 25, 22), "stone", S, CR)
        m.cube("body", (-8, -28, -12), (16, 14, 1), "crystal", "#d9a8ff")
        for i, (x, y, z, rx, rz, h) in enumerate(((-12, -32, -2, -0.2, -0.5, 16), (-7, -32, 4, -0.5, -0.25, 12), (11, -32, -1, -0.15, 0.55, 18),
                                                  (5, -32, 5, -0.45, 0.3, 11), (0, -30, 9, -0.8, 0.0, 14), (-15, -26, 8, -0.7, -0.4, 10))):
            _spike(m, "body", f"cr{i}", (x, y, z), (rx, 0, rz), (5, h, 5), "crystal", CR)
        m.part("head", "body", (0, -30, -6), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.45}])
        m.cube("head", (-7, -11, -8), (14, 12, 13), "stone", S, None, "cyclops", eye="#ff70ff")
        m.cube("head", (-8, -12, -6), (16, 3, 10), "stone", S2)
        for side in (-1, 1):
            _spike(m, "head", f"hc{side}", (side * 5, -11, -2), (-0.2, 0, side * 0.35), (3, 7, 3), "crystal", "#d9a8ff")
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 24, -28, 1), 0 if side < 0 else 1, (0, 0, side * -0.08), 0.7)
            m.cube(n, (-7, -4, -7), (14, 10, 14), "stone", S, CR)
            m.cube(n, (-5, 6, -5), (10, 18, 10), "stone", S2)
            m.cube(n, (-8, 22, -8), (16, 14, 16), "crystal", "#9a62e8")
            _spike(m, n, f"sh{side}", (side * 3, -4, 0), (0, 0, side * 0.45), (4, 12, 4), "crystal", CR)
    elif name == "elder_treant":
        BK, BK2, LF, MS = "#5a4028", "#4a3420", "#3f8a2e", "#6a9a3a"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 6, 4, 0), ph, 0.5)
            m.cube(n, (-5, 0, -5), (10, 16, 10), "bark", BK2, MS)
            m.cube(n, (-8, 15, -8), (16, 5, 16), "bark", BK)
            m.cube(n, (side * 6 - 2, 16, 3), (4, 4, 8), "bark", BK2)
        m.part("body", "", (0, 4, 0), (0, 0, 0), [{"t": "breathe", "amp": 1.2}, {"t": "pose", "action": 2, "rx": -0.2}])
        m.cube("body", (-11, -34, -9), (22, 36, 18), "bark", BK, MS)
        m.cube("body", (-9, -44, -8), (18, 10, 16), "bark", BK2, MS)
        m.cube("body", (-12, -4, -10), (24, 4, 20), "mud", "#4a5a2a", MS)
        for i, (x, y, z) in enumerate(((10, -18, 2), (-11, -10, 5), (9, -6, -6))):
            m.part(f"mush{i}", "body", (x, y, z), (0, 0, 0))
            m.cube(f"mush{i}", (-2, -3, -2), (4, 2, 4), "skin", "#c83a2a")
            m.cube(f"mush{i}", (-0.5, -1, -0.5), (1, 2, 1), "skin", "#e8dcc0")
        m.part("head", "body", (0, -26, -9), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.3}])
        m.cube("head", (-8, -8, -2), (16, 12, 3), "bark", "#6a4c30", None, "glow_eyes", eye="#a8ff60")
        m.cube("head", (-6, 4, -1), (12, 9, 1), "leaf", MS, "#8ac04a")
        m.part("crown", "body", (0, -44, 0), (0, 0, 0), [{"t": "sway", "axis": "z", "speed": 0.05, "amp": 0.04}])
        m.cube("crown", (-17, -14, -14), (34, 14, 28), "leaf", LF, "#e8a0c8")
        m.cube("crown", (-12, -22, -10), (24, 8, 20), "leaf", "#4a9a36")
        for i, (x, z) in enumerate(((-15, -12), (13, 10), (-14, 11), (14, -11), (0, 13))):
            m.part(f"vine{i}", "crown", (x, 0, z), (0, 0, 0), [{"t": "sway", "axis": "x", "speed": 0.06 + i * 0.01, "amp": 0.08}])
            m.cube(f"vine{i}", (-1, 0, 0), (2, 10 + i * 2, 1), "leaf", "#2f6a24")
        for side in (-1, 1):
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 14, -26, 0), 0 if side < 0 else 1, (0, 0, side * -0.15), 0.8)
            m.cube(n, (-4, -3, -4), (8, 10, 8), "bark", BK, MS)
            m.cube(n, (-3, 6, -3), (6, 20, 6), "bark", BK2)
            for j, (dx, dz, r) in enumerate(((-2, -2, -0.3), (2, -2, 0.3), (0, 2, 0))):
                _spike(m, n, f"tw{side}{j}", (dx, 26, dz), (3.14 + r, 0, r), (2, 8, 2), "bark", BK)
            m.cube(n, (-5, -9, -5), (10, 6, 10), "leaf", LF)
    elif name == "magma_tyrant":
        CRUST, CR2, GLOW, OBS = "#3a2420", "#2a1a18", "#ff7a1a", "#2a2236"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 8, 2, 1), ph, 0.7)
            m.cube(n, (-5, 0, -5), (10, 14, 10), "magma", CRUST, GLOW)
            m.cube(n, (-4, 12, -4), (8, 8, 8), "magma", CR2, GLOW)
            m.cube(n, (-5, 19, -7), (10, 3, 12), "metal", OBS, GLOW)
        m.part("body", "", (0, 2, 1), (0, 0, 0), [{"t": "breathe", "amp": 1.5}, {"t": "pose", "action": 1, "rx": -0.2}])
        m.cube("body", (-11, -10, -7), (22, 12, 14), "magma", CR2, GLOW)
        m.cube("body", (-17, -32, -11), (34, 23, 21), "magma", CRUST, GLOW)
        m.cube("body", (-7, -27, -12), (14, 13, 1), "glow", "#ffb030")
        m.cube("body", (-12, -12, -9), (24, 4, 18), "metal", OBS, "#ffb030")
        for i in range(4):
            _spike(m, "body", f"bs{i}", (-9 + i * 6, -31, 8), (-0.6, 0, 0), (3, 8, 3), "metal", OBS)
        tail_chain(m, "body", (0, -6, 9), (8, 7, 8), 4, 0.2, "magma", CRUST, None, (3, 3, 8))
        m.part("head", "body", (0, -31, -4), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.5}])
        m.cube("head", (-7, -11, -9), (14, 12, 13), "magma", CRUST, GLOW, "glow_eyes", eye="#ffe040")
        m.cube("head", (-6, 0, -9), (12, 3, 10), "magma", CR2, GLOW)
        for side in (-1, 1):
            h1 = f"horn{side}"
            m.part(h1, "head", (side * 7, -9, -3), (-0.2, 0, side * 0.9))
            m.cube(h1, (-2, -8, -2), (4, 8, 4), "bone", "#2a2026")
            m.part(h1 + "b", h1, (0, -8, 0), (-0.5, 0, side * -0.7))
            m.cube(h1 + "b", (-1.5, -7, -1.5), (3, 7, 3), "bone", "#3a2e34")
            m.part(h1 + "c", h1 + "b", (0, -7, 0), (-0.4, 0, side * -0.5))
            m.cube(h1 + "c", (-1, -5, -1), (2, 5, 2), "glow", "#ffb030")
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 21, -28, 1), 0 if side < 0 else 1, (0, 0, side * -0.1), 0.8)
            m.cube(n, (-8, -5, -8), (16, 9, 16), "metal", OBS, GLOW)
            m.cube(n, (-5, 4, -5), (10, 16, 10), "magma", CRUST, GLOW)
            m.cube(n, (-6, 18, -6), (12, 11, 12), "metal", OBS, "#ffb030")
            for j in range(3):
                _spike(m, n, f"pd{side}{j}", (-4 + j * 4, -5, 0), (0, 0, side * 0.3), (2, 6, 2), "metal", "#3a3046")
    elif name == "yeti_king":
        FUR, FUR2, SKIN, ICE = "#eef4fa", "#d4e0ec", "#7a9ab8", "#9fe8ff"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 9, 6, 4), ph, 0.6)
            m.cube(n, (-6, 0, -6), (12, 14, 12), "fur", FUR2)
            m.cube(n, (-6, 14, -8), (12, 4, 14), "skin", SKIN)
        m.part("body", "", (0, 6, 4), (0.4, 0, 0), [{"t": "breathe", "amp": 2}, {"t": "pose", "action": 4, "rx": -0.35}])
        m.cube("body", (-17, -30, -12), (34, 32, 24), "fur", FUR)
        m.cube("body", (-12, -26, -13), (24, 22, 1), "fur", FUR2)
        for i, (x, z, r) in enumerate(((-10, 4, -0.4), (-3, 8, -0.1), (5, 6, 0.2), (12, 2, 0.45), (0, 0, 0))):
            _spike(m, "body", f"ice{i}", (x, -30, z), (-0.3, 0, r), (4, 9 + (i % 3) * 3, 4), "ice", ICE)
        m.part("head", "", (0, -18, -12), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.5}])
        m.cube("head", (-8, -14, -10), (16, 15, 14), "fur", FUR, None, "glow_eyes", eye="#40c0ff")
        m.cube("head", (-5, -7, -13), (10, 7, 4), "skin", SKIN)
        m.cube("head", (-9, -3, -8), (18, 6, 10), "fur", FUR2)
        for side in (-1, 1):
            _spike(m, "head", f"tusk{side}", (side * 4, -1, -12), (0.3, 0, side * -0.3), (2, 6, 2), "bone", "#f4f0e0")
        for i, x in enumerate((-6, -2, 2, 6)):
            _spike(m, "head", f"crown{i}", (x, -14, -2), (-0.1, 0, x * 0.05), (2, 6 + (i in (1, 2)) * 4, 2), "ice", "#c8f4ff")
        for side in (-1, 1):
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 21, -16, -4), 0 if side < 0 else 1, (-0.1, 0, side * -0.12), 0.8)
            m.cube(n, (-7, -4, -7), (14, 14, 14), "fur", FUR)
            m.cube(n, (-6, 10, -6), (12, 22, 12), "fur", FUR2)
            m.cube(n, (-7, 30, -7), (14, 8, 14), "ice", ICE)
    elif name == "scorpion_queen":
        GOLD, DK, GL = "#d8a848", "#a87a2a", "#ff4020"
        m.part("body", "", (0, 12, 0), (0, 0, 0), [{"t": "breathe", "amp": 1}])
        m.cube("body", (-12, -7, -14), (24, 11, 22), "chitin", GOLD)
        for i, (w, h, l, z) in enumerate(((20, 9, 8, 8), (17, 8, 8, 16), (14, 7, 7, 24))):
            m.cube("body", (-w / 2, -6 + i, z), (w, h, l), "chitin", DK if i % 2 else GOLD)
        m.part("head", "body", (0, -2, -14), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-8, -5, -7), (16, 9, 7), "chitin", GOLD, None, "glow_eyes", eye="#ff3020")
        for i, x in enumerate((-5, -2, 2, 5)):
            _spike(m, "head", f"crown{i}", (x, -5, -3), (-0.2, 0, x * 0.06), (2, 5 + (i in (1, 2)) * 3, 2), "metal", "#ffd060", GL)
        for side in (-1, 1):
            n = f"claw_arm{side}"
            m.part(n, "body", (side * 11, -1, -12), (0, side * -0.5, 0), [{"t": "swing", "ry": side * 0.6, "rx": -0.3},
                                                                           {"t": "pose", "action": 9, "rx": -0.4}])
            m.cube(n, (-2.5, -2.5, -14), (5, 5, 14), "chitin", DK)
            c = f"claw{side}"
            m.part(c, n, (0, 0, -14), (0, side * 0.4, 0), [{"t": "sway", "axis": "y", "speed": 0.1, "amp": 0.05}])
            m.cube(c, (-5, -4, -11), (10, 7, 11), "chitin", GOLD)
            f = f"finger{side}"
            m.part(f, c, (side * -3, 0, -11), (0, side * -0.25, 0), [{"t": "swing", "ry": side * -0.5}])
            m.cube(f, (-1.5, -2, -8), (3, 4, 8), "chitin", DK)
        legs6(m, "body", 2, 11, 12, "chitin", DK, count=4, z_spread=6, thick=3)
        tail_chain(m, "body", (0, -3, 30), (8, 7, 8), 6, 0.5, "chitin", GOLD, None, (5, 5, 8))
        last = [p["name"] for p in m.parts if p["name"].startswith("tail")][-1] if any(p["name"].startswith("tail") for p in m.parts) else "body"
        _spike(m, last, "stinger", (0, 0, 8), (1.2, 0, 0), (3, 7, 3), "glow", GL)
    elif name == "bog_mother":
        MUD, MUD2, MS, GL = "#3f5a2c", "#34482a", "#6a9a3a", "#c8ff60"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 10, 10, 3), ph, 0.6)
            m.cube(n, (-5, 0, -5), (10, 10, 10), "mud", MUD2, MS)
            m.cube(n, (-7, 10, -9), (14, 4, 14), "skin", "#4a6a34")
        m.part("body", "", (0, 10, 2), (0.15, 0, 0), [{"t": "breathe", "amp": 2.5}])
        m.cube("body", (-17, -30, -14), (34, 30, 28), "mud", MUD, MS)
        m.cube("body", (-13, -24, -15), (26, 20, 1), "skin", "#8aa860")
        for i, (x, z) in enumerate(((-10, 6), (6, 10), (12, -2), (-4, 12))):
            m.part(f"lily{i}", "body", (x, -30, z), (0.1 * i, i * 0.7, 0))
            m.cube(f"lily{i}", (-3, -1, -3), (6, 1, 6), "leaf", "#4f8a3a", "#ffb0d0")
            _spike(m, "body", f"reed{i}", (x + 2, -30, z - 2), (0.1, 0, 0.15 * (i - 1.5)), (1, 10 + i * 2, 1), "leaf", "#7a8a3a")
        m.part("head", "body", (0, -28, -12), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.35}])
        m.cube("head", (-12, -10, -12), (24, 10, 14), "mud", MUD, MS, "glow_eyes", eye="#f0e040")
        m.part("jaw", "head", (0, 0, 0), (0, 0, 0), [{"t": "swing", "rx": 0.6}, {"t": "pose", "action": 9, "rx": 0.5}])
        m.cube("jaw", (-11, 0, -12), (22, 4, 13), "skin", "#6a8a4a")
        m.part("lure", "head", (0, -10, -6), (-0.5, 0, 0), [{"t": "sway", "axis": "x", "speed": 0.08, "amp": 0.15}])
        m.cube("lure", (-1, -12, -1), (2, 12, 2), "skin", "#4a6a34")
        m.part("lure2", "lure", (0, -12, 0), (1.1, 0, 0), [{"t": "sway", "axis": "z", "speed": 0.11, "amp": 0.2}])
        m.cube("lure2", (-1, -8, -1), (2, 8, 2), "skin", "#4a6a34")
        m.cube("lure2", (-2.5, -13, -2.5), (5, 5, 5), "glow", GL)
        for side in (-1, 1):
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 19, -14, -2), 0 if side < 0 else 1, (0, 0, side * -0.15), 0.7)
            m.cube(n, (-4, -3, -4), (8, 26, 8), "mud", MUD2, MS)
            m.cube(n, (-6, 22, -7), (12, 4, 11), "skin", "#6a8a4a")
    elif name == "pumpkin_king":
        WD, CL, TR = "#3a2a20", "#3a2244", "#d8a040"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 3, 0, 0), ph, 0.8)
            m.cube(n, (-2, 0, -2), (4, 24, 4), "wood", WD)
            m.cube(n, (-3, -2, -3), (6, 8, 6), "cloth", "#2a1a30", "#5a2a20")
        m.part("body", "", (0, 0, 0), (0, 0, 0), [{"t": "breathe", "amp": 1}])
        m.cube("body", (-7, -20, -4), (14, 20, 8), "cloth", CL, TR)
        m.cube("body", (-8, -4, -5), (16, 3, 10), "metal", "#5a3a20", TR)
        for i, x in enumerate((-6, -2, 3, 6)):
            _spike(m, "body", f"straw{i}", (x, -20, -3), (0.3, 0, (x) * 0.08), (2, 5, 1), "wood", "#d8b850")
        m.part("cape", "body", (0, -20, 4), (0.12, 0, 0), [{"t": "sway", "axis": "x", "speed": 0.07, "amp": 0.06}])
        m.cube("cape", (-9, 0, 0), (18, 34, 1), "cloth", "#24142c", "#8a1a1a")
        m.part("head", "body", (0, -20, 0), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.4}])
        m.cube("head", (-1.5, -3, -1.5), (3, 3, 3), "wood", WD)
        m.cube("head", (-8, -17, -8), (16, 14, 16), "pumpkin", "#e87a1a", None, "pumpkin", eye="#ffd040")
        m.cube("head", (-1, -20, -1), (2, 3, 2), "leaf", "#4a6a2a")
        for i, (x, z) in enumerate(((-6, -6), (6, -6), (-6, 6), (6, 6), (0, -6), (0, 6), (-6, 0), (6, 0))):
            _spike(m, "head", f"cr{i}", (x, -17, z), (0, 0, 0), (2, 4 if i < 4 else 3, 2), "metal", "#ffcc33", "#ff3040")
        for side in (-1, 1):
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 9, -18, 0), 0 if side < 0 else 1, (0, 0, side * -0.1), 0.9)
            m.cube(n, (-2, -2, -2), (4, 22, 4), "wood", WD)
            m.cube(n, (-3, -3, -3), (6, 6, 6), "cloth", CL, TR)
        m.part("scythe", "right_arm", (0, 19, 0), (-0.15, 0, 0))
        m.cube("scythe", (-1, -16, -1), (2, 34, 2), "wood", "#2a1a14")
        m.cube("scythe", (-0.5, -17, -16), (1, 4, 16), "metal", "#c8c8d8", "#ff9a1a")
        m.cube("scythe", (-0.5, -14, -18), (1, 6, 3), "metal", "#b8b8c8")
    elif name == "jade_ronin":
        JD, JD2, CL, GD = "#2fa87a", "#1f7a5a", "#1a3a2a", "#c8b070"
        for side, ph in ((-1, 1), (1, 0)):
            n = f"leg_{side}"
            _leg(m, n, (side * 2.6, 12, 0), ph, 0.9)
            m.cube(n, (-3, 0, -3), (6, 10, 6), "cloth", CL, GD)
            m.cube(n, (-2.5, 9, -3), (5, 3, 6), "metal", "#2a2a30")
        m.part("body", "", (0, 12, 0), (0, 0, 0), [{"t": "breathe", "amp": 1}])
        m.cube("body", (-5, -14, -3), (10, 14, 6), "metal", JD, GD)
        m.cube("body", (-6, -3, -4), (12, 5, 8), "metal", JD2, GD)
        m.part("sheath", "body", (5, -2, 0), (0.9, 0, -0.2))
        m.cube("sheath", (-0.5, -1, -2), (1, 2, 16), "wood", "#2a1414", GD)
        m.part("head", "", (0, -2, 0), (0, 0, 0), [{"t": "head"}])
        m.cube("head", (-4, -8, -4), (8, 8, 8), "metal", "#2a2a30", None, "glow_eyes", eye="#6affc8")
        m.cube("head", (-5, -10, -5), (10, 4, 10), "metal", JD, GD)
        m.cube("head", (-6, -6, -1), (12, 4, 6), "metal", JD2)
        for side in (-1, 1):
            _spike(m, "head", f"crest{side}", (side * 1.5, -10, -5), (-0.2, 0, side * 0.6), (1, 8, 1), "metal", "#ffd060")
            n = "right_arm" if side < 0 else "left_arm"
            _arm(m, n, (side * 6.5, 1, 0), 0 if side < 0 else 1, (0, 0, 0), 1.0)
            m.cube(n, (-2, -2, -2), (4, 13, 4), "cloth", CL)
            m.cube(n, (-3.5, -3, -3), (7, 6, 6), "metal", JD, GD)
            m.cube(n, (-2.5, 8, -2.5), (5, 4, 5), "metal", "#2a2a30")
        m.part("katana", "right_arm", (0, 11, -1), (0.25, 0, 0))
        m.cube("katana", (-0.5, -1, -4), (1, 2, 5), "wood", "#1a1414")
        m.cube("katana", (-1.5, -1.5, -5), (3, 3, 1), "metal", GD)
        m.cube("katana", (-0.5, -1, -21), (1, 2, 16), "metal", "#e8fff4", "#ffffff")
    m.pack()
    return m


BOSS_IDS = ("amethyst_colossus", "elder_treant", "magma_tyrant", "yeti_king", "scorpion_queen", "bog_mother", "pumpkin_king", "jade_ronin")
_build_prev = build


def build(name):
    return build_boss(name) if name in BOSS_IDS else _build_prev(name)


# ================================================================ Amethyst Colossus v3 — crystal sovereign
def build_colossus():
    """Sinister crystal tyrant: obsidian-dark body split by glowing amethyst veins, jagged crystal growths everywhere."""
    m = Model("amethyst_colossus")
    ST, ST2, VEIN, CR, CRL, EYE = "#2c2440", "#1c1830", "#c060ff", "#9a4ae8", "#e0a8ff", "#ff60e0"
    for side, ph in ((-1, 1), (1, 0)):
        n = f"leg_{side}"
        _leg(m, n, (side * 7, 0, 1), ph, 0.5)
        m.cube(n, (-5, 0, -5), (10, 12, 10), "magma", ST2, VEIN)
        m.cube(n, (-6, 11, -6), (12, 11, 12), "magma", ST, VEIN)
        m.cube(n, (-6.5, 21, -9), (13, 3, 15), "stone", ST2)
        for j, (dx, dz, rx, rz, h) in enumerate(((0, -6, -1.2, 0, 8), (side * 6, 0, 0, side * 1.0, 6), (side * 3, 5, 0.9, side * 0.3, 5))):
            _spike(m, n, f"lc{side}{j}", (dx, 12 + j * 3, dz), (rx, 0, rz), (3, h, 3), "crystal", CR if j else CRL)
    m.part("body", "", (0, 0, 1), (0.14, 0, 0), [{"t": "breathe", "amp": 1.2}, {"t": "stride", "amp": 1.0},
                                                  {"t": "flinch", "rx": 0.35, "rz": 0.06},
                                                  {"t": "pose", "action": 2, "rx": -0.35}, {"t": "pose", "action": 4, "rx": -0.3},
                                                  {"t": "swing", "ry": -0.45}])
    m.cube("body", (-12, -6, -8), (24, 10, 16), "magma", ST2, VEIN)
    m.cube("body", (-9, -15, -6), (18, 10, 12), "magma", ST, VEIN)
    m.cube("body", (-16, -35, -10), (32, 21, 20), "magma", ST, VEIN)
    m.cube("body", (-6, -32, -12), (12, 14, 3), "glow", "#e070ff")
    m.cube("body", (-3, -29, -13), (6, 8, 1), "glow", "#ffd0ff")
    for i in range(7):                                       # jagged crystal spine
        x = (-1) ** i * (2 + i % 3 * 3)
        _spike(m, "body", f"spine{i}", (x, -35 + i * 3, 9), (-0.5 - i * 0.08, 0, x * 0.04), (3 + (i < 3), 9 + (6 - i) * 2, 3 + (i < 3)), "crystal",
               CRL if i % 3 == 0 else CR)
    for i, (x, y, rz) in enumerate(((-16, -30, -0.9), (16, -26, 1.0), (-14, -18, -1.2), (15, -12, 1.1))):
        _spike(m, "body", f"side{i}", (x, y, 0), (0, 0, rz), (3, 6 + i % 2 * 3, 3), "crystal", CR)
    m.part("orbit", "body", (0, -20, 0), (0, 0, 0), [{"t": "spin", "axis": "y", "speed": 0.05}])
    for i in range(8):
        ang = i * math.pi / 4
        m.cube("orbit", (math.cos(ang) * 24 - 1.5, -6 + (i % 4) * 4, math.sin(ang) * 24 - 1.5), (3, 8 if i % 2 else 5, 3), "crystal", CRL)
    m.part("head", "body", (0, -36, -4), (0, 0, 0), [{"t": "head"}, {"t": "pose", "action": 4, "rx": -0.55},
                                                    {"t": "flinch", "rx": -0.4}])
    m.cube("head", (-6, -11, -8), (12, 11, 12), "magma", ST, VEIN, "glow_eyes", eye=EYE)
    m.cube("head", (-7, -7, -9), (14, 3, 1), "stone", ST2)
    m.part("jaw", "head", (0, 0, -2), (0, 0, 0), [{"t": "swing", "rx": 0.5}, {"t": "pose", "action": 4, "rx": 0.6},
                                                  {"t": "pose", "action": 1, "rx": 0.35}])
    m.cube("jaw", (-5, -1, -6), (10, 4, 8), "magma", ST2, VEIN)
    for side in (-1, 1):                                     # great curved crystal horns
        h = f"horn{side}"
        m.part(h, "head", (side * 6, -8, -2), (-0.3, 0, side * 1.0))
        m.cube(h, (-2, -9, -2), (4, 9, 4), "crystal", CR)
        m.part(h + "b", h, (0, -9, 0), (-0.6, 0, side * -0.8))
        m.cube(h + "b", (-1.5, -8, -1.5), (3, 8, 3), "crystal", CRL)
        m.part(h + "c", h + "b", (0, -8, 0), (-0.5, 0, side * -0.5))
        m.cube(h + "c", (-1, -6, -1), (2, 6, 2), "glow", "#ffd0ff")
    for i, (x, hh, rz) in enumerate(((-3, 10, -0.2), (0, 15, 0), (3, 10, 0.2))):
        _spike(m, "head", f"crown{i}", (x, -11, 0), (0.15, 0, rz), (2 + (i == 1), hh, 2 + (i == 1)), "crystal", CRL if i == 1 else CR)
    m.part("halo", "head", (0, -9, 8), (0, 0, 0), [{"t": "spin", "axis": "z", "speed": -0.07}])
    for i in range(12):
        ang = i * math.pi / 6
        ln = 4 if i % 2 else 2
        m.cube("halo", (math.cos(ang) * 12 - 1, math.sin(ang) * 12 - ln / 2, -1), (2, ln, 2), "glow", "#f0c0ff")
    for side in (-1, 1):
        n = "right_arm" if side < 0 else "left_arm"
        _arm(m, n, (side * 21, -32, -1), 0 if side < 0 else 1, (0, 0, side * -0.08), 0.6)
        m.part(n + "_fx", n, (0, 0, 0), (0, 0, 0), [{"t": "pose", "action": 1, "rx": -1.3 if side > 0 else 0.0}])
        m.cube(n, (-8, -6, -8), (16, 9, 16), "magma", ST, VEIN)
        for j, (dx, hh, rx) in enumerate(((-5, 8, -0.3), (-1, 14, 0.0), (3, 10, 0.3), (6, 6, 0.1))):
            _spike(m, n, f"pd{side}{j}", (dx * side, -6, 0), (rx, 0, side * 0.45), (3, hh, 3), "crystal", CRL if j == 1 else CR)
        m.cube(n, (-5, 3, -5), (10, 13, 10), "magma", ST2, VEIN)
        m.cube(n, (-6, 15, -6), (12, 12, 12), "magma", ST, VEIN)
        if side < 0:                                          # crystal talons
            for j, dx in enumerate((-4, 0, 4)):
                _spike(m, n, f"claw{j}", (dx, 26, -3), (3.0 - 0.35, 0, dx * 0.05), (2, 9, 3), "crystal", CRL)
        else:                                                 # prism cannon
            m.cube(n, (-4.5, 26, -4.5), (9, 12, 9), "glow", "#e070ff")
            for j, (dx, dz) in enumerate(((-4, -4), (4, -4), (-4, 4), (4, 4))):
                _spike(m, n, f"prism{j}", (dx, 30, dz), (3.14 + dz * 0.12, 0, dx * 0.12), (2, 8, 2), "crystal", CRL)
    m.pack()
    return m


def build_pylon():
    m = Model("crystal_pylon")
    m.part("base", "", (0, 24, 0), (0, 0, 0))
    m.cube("base", (-7, -4, -7), (14, 4, 14), "stone", "#d8d4e0")
    m.cube("base", (-5, -6, -5), (10, 2, 10), "metal", "#8a86a0")
    m.part("crystal", "base", (0, -6, 0), (0, 0, 0), [{"t": "spin", "axis": "y", "speed": 0.03}])
    m.cube("crystal", (-3, -34, -3), (6, 34, 6), "crystal", "#c88bff")
    for i, (x, z, rx, rz, h) in enumerate(((-4, 0, 0, -0.4, 16), (4, 1, 0, 0.45, 13), (0, -4, 0.4, 0, 12), (1, 4, -0.4, 0, 18))):
        _spike(m, "crystal", f"c{i}", (x, 0, z), (rx, 0, rz), (4, h, 4), "crystal", "#e0b8ff")
    m.pack()
    return m


_build_prev2 = build


def build(name):
    if name == "amethyst_colossus": return build_colossus()
    if name == "crystal_pylon": return build_pylon()
    return _build_prev2(name)
