"""Item sprites in the style of the user's star_sword.png:
16x16, one navy outline colour (#0a0e30) around every part, saturated 5-tone hue-shifted ramps,
light from the upper left, diagonal blades with a lit edge + highlight + shadow edge,
and for magical items a 14-frame animation (glint sweeping along the item + 4-point sparkles), frametime 2."""
import colorsys, json, math, os, random
from PIL import Image

OUT_C = (10, 14, 48, 255)
USER_STAR = "/mnt/user-data/uploads/5dbe749f-image.png"


def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def auto_ramp(c):
    """5 tones dark->light, shadows shift toward blue/purple, highlights toward warm white (like the star sword ramp)."""
    r, g, b = [v / 255 for v in hx(c)]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    def toward(h0, target, k):
        d = (target - h0 + 0.5) % 1 - 0.5
        return (h0 + d * k) % 1
    tones = [(toward(h, 0.68, 0.10), min(1, s * 1.05 + 0.1), v * 0.34),
             (toward(h, 0.68, 0.05), min(1, s * 1.02 + 0.05), v * 0.62),
             (h, s, v),
             (toward(h, 0.14, 0.06), s * 0.55, min(1, v * 1.08 + 0.12)),
             (toward(h, 0.14, 0.10), s * 0.16, 1.0)]
    return [tuple(int(round(x * 255)) for x in colorsys.hsv_to_rgb(*t)) for t in tones]


R = lambda *cs: [hx(c) for c in cs]
RAMPS = {
    "star": R("#183296", "#2f6df0", "#6fb4ff", "#aad7ff", "#e8f6ff"),
    "gold": R("#5a3408", "#966010", "#d8a020", "#f5c542", "#fff1a0"),
    "purple": R("#1e0e3a", "#341e5c", "#603ca0", "#9a74d8", "#d8c4ff"),
    "steel": R("#22283e", "#4c5672", "#8a96b0", "#c6cede", "#f2f6fc"),
    "king": R("#3e3428", "#7e705c", "#bcae90", "#e4dcc4", "#fffaf0"),
    "shadow": R("#160a26", "#33205a", "#6040a0", "#9a74d0", "#d6c2ff"),
    "flame": R("#5a0e06", "#b42a0a", "#ff6a1a", "#ffb040", "#fff0a0"),
    "wood": R("#2e1a0c", "#5a3418", "#8a5a2c", "#b88448", "#e4b47a"),
    "jade": R("#06301f", "#126a48", "#2fb07a", "#7ae8b8", "#dcfff0"),
    "amethyst": R("#22104a", "#52289a", "#9458e0", "#c89aff", "#f2e2ff"),
    "magma": R("#1e0c0a", "#4a1a12", "#a8341a", "#ff7a1a", "#ffd060"),
    "ice": R("#183e74", "#3480cc", "#78c4f0", "#c0eeff", "#ffffff"),
    "sand": R("#5e3010", "#a0602a", "#dc9c4c", "#f6cc86", "#fff2c4"),
    "bone": R("#4a4232", "#8c826a", "#cac0a4", "#ece4ce", "#ffffff"),
    "leather_brown": R("#341a0a", "#643616", "#985a28", "#c88a48", "#ecc086"),
    "leather_green": R("#0c260e", "#1c4c1e", "#367e30", "#64b452", "#b2e88e"),
    "bog": R("#1a2a0c", "#36521a", "#628634", "#a4c05c", "#e2f29c"),
    "obsidian": R("#0c0618", "#22123e", "#40246a", "#6a44a8", "#a888e8"),
    "night": R("#0c1238", "#1c2a6a", "#2e4ca8", "#5a82dc", "#b4d0ff"),
    "pumpkin": R("#4a1404", "#a03c08", "#ec7a14", "#ffb04a", "#fff0b0"),
    "red": R("#3e0610", "#8a1020", "#d82a36", "#ff7a6a", "#ffd8c8"),
    "white": R("#3a4660", "#7a8aa8", "#c0cce0", "#e8f0fa", "#ffffff"),
}
PAL_MAIN = {"star": "star", "king": "king", "shadow": "shadow", "flame": "flame", "jade": "jade", "amethyst": "amethyst",
            "magma": "magma", "ice": "ice", "sand": "sand", "bog": "bog", "bone": "bone", "pumpkin": "pumpkin",
            "leather_brown": "leather_brown", "leather_green": "leather_green", "gold": "gold", "gem_gold": "gold"}


class Canvas:
    def __init__(self):
        self.px = {}          # (x,y) -> (ramp_name, tone) | "A"

    def put(self, x, y, ramp, tone):
        if 0 <= x < 16 and 0 <= y < 16: self.px[(x, y)] = (ramp, max(0, min(4, tone)))

    def outline_px(self, x, y):
        if 0 <= x < 16 and 0 <= y < 16: self.px[(x, y)] = "A"

    def blade(self, base, tip, hw, ramp, taper=3.0, cross=None):
        """Diagonal (or any direction) blade between two points; cross-section tones like the star sword: 4 5 3 3 2."""
        bx, by = base; tx, ty = tip
        L = math.hypot(tx - bx, ty - by); ux, uy = (tx - bx) / L, (ty - by) / L
        nx, ny = uy, -ux                       # normal: rotate so that +v points up-left for a / blade
        if nx + ny > 0: nx, ny = -nx, -ny
        for x in range(16):
            for y in range(16):
                px, py = x + 0.5 - bx, y + 0.5 - by
                u = px * ux + py * uy; v = px * nx + py * ny
                if u < -0.2 or u > L + 0.2: continue
                w = hw if L - u > taper else hw * max(0.0, (L - u) / taper) + 0.35
                if abs(v) > w: continue
                f = v / max(w, 0.01)
                t = (cross or default_cross)(f)
                self.put(x, y, ramp, t)

    def rod(self, a, b, ramp, light=(3, 2)):
        """1-px shaft (handles, staves) with alternating light/dark for a turned look."""
        for i, (x, y) in enumerate(raster(a, b)):
            self.put(x, y, ramp, light[i % 2] if len(light) > 1 else light[0])

    def template(self, rows, legend):
        rows = [r for r in rows.strip("\n").split("\n")]
        regions = {}
        for y, r in enumerate(rows[:16]):
            for x, ch in enumerate(r[:16]):
                if ch == "A": self.outline_px(x, y)
                elif ch in legend: regions[(x, y)] = ch
        for (x, y), ch in regions.items():
            spec = legend[ch]
            ramp, mode = spec[0], spec[1]
            if isinstance(mode, int):
                self.put(x, y, ramp, mode); continue
            same = lambda q: regions.get(q) == ch or (q in regions and legend[regions[q]][0] == ramp and not isinstance(legend[regions[q]][1], int))
            up, left = not same((x, y - 1)), not same((x - 1, y))
            down, right = not same((x, y + 1)), not same((x + 1, y))
            t = 2
            if up or left: t = 3
            if up and left: t = 4
            if down or right: t -= 1
            if down and right: t -= 1
            if mode == "flat": t = 2 + (1 if up or left else 0) - (1 if down or right else 0)
            self.put(x, y, ramp, t)

    def outline(self):
        filled = {p for p, v in self.px.items() if v != "A"}
        for (x, y) in list(filled):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in self.px and 0 <= q[0] < 16 and 0 <= q[1] < 16: self.px[q] = "A"

    def image(self, ramps):
        im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for (x, y), v in self.px.items():
            if v == "A":
                im.putpixel((x, y), self.edge_colour(x, y, ramps))
            else:
                im.putpixel((x, y), ramps[v[0]][v[1]] + (255,))
        return im

    def edge_colour(self, x, y, ramps):
        """Vanilla items outline each material with its own darkest shade (not one black line)."""
        votes = {}
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            v = self.px.get((x + dx, y + dy))
            if v and v != "A": votes[v[0]] = votes.get(v[0], 0) + (2 if dx == 0 or dy == 0 else 1)
        if not votes: return OUT_C
        r = max(votes, key=votes.get)
        d = ramps[r][0]
        return tuple(int(c * 0.62) for c in d) + (255,)


def default_cross(f):            # f: +1 lit edge (upper-left) .. -1 shadow edge
    if f > 0.62: return 3
    if f > 0.18: return 4
    if f > -0.6: return 2
    return 1


def raster(a, b):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0))
    return [(int(round(x0 + (x1 - x0) * i / max(1, n))), int(round(y0 + (y1 - y0) * i / max(1, n)))) for i in range(n + 1)]


# ================================================================ shapes
def sword(c, main, guard="gold", grip="purple", gem="red", style="broad"):
    if style == "broad":
        c.blade((5.0, 11.0), (15.2, 0.8), 1.45, main)
    elif style == "flame":
        c.blade((5.0, 11.0), (15.2, 0.8), 1.4, main)
        for (x, y) in ((8, 5), (10, 3), (12, 1)): c.put(x, y, main, 3)          # flame tongues on the lit edge
        for (x, y) in ((7, 5), (9, 3), (11, 1)): c.put(x, y, main, 4)
    elif style == "king":
        c.blade((5.0, 11.0), (15.2, 0.8), 1.75, main)
        for (x, y) in raster((7, 8), (13, 2)): c.put(x, y, main, 1)            # fuller groove
    for (x, y, t) in ((2, 6, 2), (3, 7, 2), (4, 8, 3), (5, 9, 3), (7, 11, 3), (8, 12, 2), (9, 13, 1), (2, 5, 3), (9, 12, 2)):
        c.put(x, y, guard, t)
    for (x, y) in ((1, 6), (8, 13)): c.put(x, y, guard, 4)
    c.put(6, 10, gem, 3); c.put(5, 10, gem, 4) if False else None
    for (x, y, t) in ((4, 11, 2), (3, 12, 1), (2, 13, 2)): c.put(x, y, grip, t)
    c.put(1, 14, guard, 3); c.put(0, 14, guard, 4); c.put(1, 15, guard, 1); c.put(0, 15, guard, 2)


def dagger(c, main, guard, grip):
    c.blade((6.0, 10.0), (13.6, 2.4), 1.45, main, taper=2.4)
    for (x, y, t) in ((4, 7, 3), (5, 8, 2), (6, 9, 2), (8, 11, 2), (9, 12, 1)): c.put(x, y, guard, t)
    for (x, y, t) in ((5, 11, 2), (4, 12, 3), (3, 13, 2)): c.put(x, y, grip, t)
    c.put(2, 14, guard, 3); c.put(2, 13, guard, 4) if False else None


def katana(c, main, guard, grip):
    for (x, y), t in zip(raster((6, 9), (14, 1)), [2] * 9):
        pass
    c.blade((6.0, 10.0), (15.2, 0.5), 1.25, main, taper=1.6,
            cross=lambda f: 4 if f > 0.45 else 3 if f > -0.1 else 1)
    for (x, y) in ((4, 9), (5, 10), (6, 11), (5, 8), (7, 10)): c.put(x, y, guard, 3 if (x + y) % 2 else 2)
    for i, (x, y) in enumerate(raster((4, 11), (1, 14))): c.put(x, y, grip, 3 if i % 2 else 1)
    c.put(0, 15, guard, 2)


def greatsword(c, main, guard, grip, gem):
    c.blade((4.5, 11.5), (15.4, 0.6), 2.15, main, taper=2.5)
    for (x, y) in raster((7, 9), (13, 3)): c.put(x, y, gem, 3)                # rune line in the fuller
    for (x, y, t) in ((1, 7, 2), (2, 7, 3), (2, 8, 3), (3, 9, 2), (4, 10, 2), (5, 11, 2), (6, 12, 2), (7, 13, 1), (7, 14, 2), (8, 14, 1)):
        c.put(x, y, guard, t)
    c.put(4, 11, gem, 4)
    for (x, y, t) in ((3, 12, 2), (2, 13, 1)): c.put(x, y, grip, t)
    c.put(1, 14, gem, 3); c.put(0, 15, gem, 1); c.put(1, 15, gem, 2); c.put(0, 14, gem, 4)


def staff(c, shaft, head, gem):
    c.rod((1, 15), (10, 6), shaft, (3, 1))
    for (x, y, t) in ((11, 1, 2), (12, 2, 1), (10, 3, 3), (9, 4, 3), (13, 3, 1), (13, 6, 1), (12, 7, 2), (10, 6, 2), (9, 5, 3), (14, 4, 1),
                      (14, 5, 1), (11, 7, 1)):
        c.put(x, y, head, t)
    for (x, y, t) in ((11, 3, 3), (12, 3, 2), (11, 4, 4), (12, 4, 3), (13, 4, 2), (11, 5, 3), (12, 5, 2), (12, 6, 1), (11, 6, 2), (10, 4, 3),
                      (10, 5, 2), (11, 2, 2), (12, 1, 3), (13, 2, 2), (14, 2, 3), (15, 1, 4), (13, 1, 2)):
        c.put(x, y, gem, t)
    c.put(11, 4, gem, 4); c.put(15, 0, gem, 3)


def arc_band(c, cx, cy, r, a0, a1, ramp, thick=(1.0, 2.2), steps=200):
    """Thick circular arc (pickaxe heads, bows): thickness peaks in the middle; bevel-like shading by angle."""
    cells = {}
    for i in range(steps + 1):
        t = i / steps
        a = math.radians(a0 + (a1 - a0) * t)
        th = thick[0] + (thick[1] - thick[0]) * math.sin(math.pi * t)
        for k in range(0, int(th * 4) + 1):
            rr = r - k * 0.25
            x, y = int(math.floor(cx + rr * math.cos(a))), int(math.floor(cy - rr * math.sin(a)))
            outer = k < 2
            cells[(x, y)] = max(cells.get((x, y), 0), 3 if outer else 2)
    for (x, y), t in cells.items():
        c.put(x, y, ramp, t)
    return cells


def pickaxe(c, head, handle, gem=None):
    c.rod((1, 15), (9, 7), handle, (3, 1))
    cells = arc_band(c, 2.5, 13.5, 12.2, 100, -12, head, (1.0, 2.4))
    for (x, y) in cells:                                # lower/right side of the band in shadow
        if (x + 1, y + 1) not in cells: c.put(x, y, head, 1)
    for (x, y) in ((3, 1), (4, 1), (5, 1)): c.put(x, y, head, 4)
    c.put(10, 6, handle, 2); c.put(9, 6, head, 2)
    if gem: c.put(10, 5, gem, 4); c.put(11, 5, gem, 2); c.put(10, 4, gem, 3)

def axe(c, head, handle, gem=None):
    c.template("""
................
....HH..........
...HHHH.........
..HHHHHH........
..HHHHHHH.......
..HHHHHHHH......
..HHHHHHHH......
...HHHHHH.......
....HHHH........
.....HH.........
""", {"H": (head, "bevel")})
    for (x, y) in ((2, 3), (2, 4), (2, 5), (2, 6), (3, 2), (3, 7)): c.put(x, y, head, 4)      # bright cutting edge
    c.rod((2, 15), (11, 2), handle, (3, 1))
    c.put(12, 1, handle, 3)
    if gem: c.put(6, 5, gem, 4); c.put(6, 6, gem, 2); c.put(5, 5, gem, 3)

def scythe(c, blade_r, handle):
    c.rod((3, 15), (11, 2), handle, (3, 1))
    c.template("""
.......BBBBB....
...BBBBBBBBBB...
..BBBB.....BB...
.BBB............
.BB.............
.B..............
""", {"B": (blade_r, "bevel")})
    for x in range(3, 10): c.put(x, 1, blade_r, 4)
    c.put(2, 2, blade_r, 4)


def bow(c, wood, string_r, gem):
    cells = arc_band(c, 13.6, 13.6, 12.6, 95, 175, wood, (1.0, 2.0))
    for (x, y) in raster((13, 2), (2, 13)):
        if (x, y) not in c.px: c.put(x, y, string_r, 3)
    for (x, y) in ((4, 4), (5, 4), (4, 5), (5, 5), (3, 5), (5, 3)):
        if (x, y) in c.px: c.put(x, y, gem, 2 if (x + y) % 2 else 3)

def plate(c, rows, legend):
    c.template(rows, legend)


HELMET = """
................
................
......GGGG......
...MMMMMMMMMM...
..MLLMMMMMMMMM..
..MLMMMMMMMMMM..
..MLMMMJJMMMMM..
..GGGGGGGGGGGG..
..MMMm....mMMM..
..MMM......MMM..
..MMM......MMM..
...MM......MM...
................
................
................
................
"""
CROWN = """
................
................
.......JJ.......
..G....GG....G..
.GJG..GGGG..GJG.
.GGG.GGGGGG.GGG.
.GGGGGGGGGGGGGG.
.GLGGGGGGGGGGMG.
.GJGGGJGGJGGGJG.
.GGGGGGGGGGGGGG.
.gggggggggggggg.
................
................
................
................
................
"""
MASK = """
................
................
....MMMMMMMM....
...MMMMMMMMMM...
..MLMMMMMMMMMM..
..ML..MMMM..MM..
..MM..MMMM..MM..
..MMMMMMMMMMMM..
..MMMMMJJMMMMM..
...MMMMMMMMMM...
...GMMMMMMMMG...
....MmmmmmmM....
.....MMMMMM.....
................
................
................
"""
CHEST = """
................
.MMMM......MMMM.
MMMMMMGGGGMMMMMM
MLMMMMMMMMMMMMMM
ML.MMMMMMMMMM.MM
MM.MMMMJJMMMM.MM
...MMMMMMMMMM...
...MMMMMMMMMM...
...GGGGGGGGGG...
...MMMMMMMMMM...
...MMMMMMMMMM...
....MMMMMMMM....
................
................
................
................
"""
CLOAK = """
................
......GGGG......
....MMMJJMMM....
...MMMMMMMMMM...
...MLMMMMMMMM...
..MMLMMMMMMMMM..
..MMMMMMMMMMMM..
..MMMMMMMMMMMM..
.MMMMMMMMMMMMMM.
.MMMMMMMMMMMMMM.
.MMmMMMmmMMMmMM.
.MM.MMM..MMM.MM.
................
................
................
................
"""
APRON = """
................
.....H....H.....
.....H....H.....
....MMMMMMMM....
....MLMMMMMM....
...GGGGGGGGGG...
...MMMMMMMMMM...
...MMMMJJMMMM...
...MMMMMMMMMM...
...MMMMMMMMMM...
...MMMMMMMMMM...
....MMMMMMMM....
................
................
................
................
"""
LEGS = """
................
................
..GGGGGGGGGGGG..
..MMMMMJJMMMMM..
..MLMMMMMMMMMM..
..MLMMMMMMMMMM..
..MLMM....MMMM..
..MMMM....MMMM..
..MMMM....MMMM..
..MMMM....MMMM..
..MMMM....MMMM..
..MMMM....MMMM..
..mmmm....mmmm..
................
................
................
"""
BOOTS = """
................
................
................
................
................
..MMM......MMM..
..MLM......MMM..
..MLM......MMM..
..GGG......GGG..
..MMM......MMM..
.MMMM......MMMM.
MMMMM......MMMMM
mmmmm......mmmmm
................
................
................
"""
WINGBOOTS = """
................
................
................
W..............W
WW............WW
WWMMM......MMMWW
.WMLM......MMMW.
..MLM......MMM..
..GGG......GGG..
..MMM......MMM..
.MMMM......MMMM.
MMMMM......MMMMM
mmmmm......mmmmm
................
................
................
"""
AMULET = """
................
..G..........G..
..G..........G..
...G........G...
....G......G....
.....G....G.....
.....GGGGGG.....
....GJJJJJJG....
...GJLJJJJMJG...
...GJLJJJJMJG...
...GJJJJJJJJG...
....GJJJJJJG....
.....GGGGGG.....
................
................
................
"""
ORB = """
................
................
......JJJJ......
....JJJJJJJJ....
...JJLLJJJJJJ...
...JLLJJJJJJJ...
..JJLJJJJJJJJJ..
..JJJJJJJJJJJJ..
..JJJJJJJJJJJJ..
..JJJJJJJJJJJJ..
...JJJJJJJJJJ...
...JJJJJJJJJJ...
....JJJJJJJJ....
......JJJJ......
....GGGGGGGG....
.....gggggg.....
"""
HEART = """
................
................
...JJJ....JJJ...
..JJJJJ..JJJJJ..
.JJLLJJJJJJJJJJ.
.JLLJJJJJJJJJJJ.
.JJLJJJJJJJJJJJ.
.JJJJJJJJJJJJJJ.
..JJJJJJJJJJJJ..
...JJJJJJJJJJ...
....JJJJJJJJ....
.....JJJJJJ.....
......JJJJ......
.......JJ.......
................
"""
SEED = """
................
........WW......
.......W..W.....
......W.........
.....MMMM.......
....MMMMMM......
...MMLMMMMM.....
...MLMMMMMMM....
...MMMMJJMMM....
...MMMMJJMMM....
....MMMMMMMM....
.....MMMMMM.....
......MMMM......
................
"""
EYE = """
................
................
................
.....MMMMMM.....
...MMMMMMMMMM...
..MMMJJJJJJMMM..
.MMMJJJJJJJJMMM.
.MMJJJmmmJJJJMM.
.MMJJLmmmJJJJMM.
.MMMJJmmmJJJMMM.
..MMMJJJJJJMMM..
...MMMMMMMMMM...
.....MMMMMM.....
................
"""
LANTERN = """
................
.......GG.......
......G..G......
.....GGGGGG.....
....MMMMMMMM....
....MJJJJJJM....
....MJJLJJJM....
....MJJJJJJM....
....MJJJJJJM....
....MJJJJJJM....
....MMMMMMMM....
.....GGGGGG.....
......GGGG......
................
"""
FANG = """
................
..GG.J..........
...GGJJ.........
....GMMMMM......
....MLMMMMM.....
....MLMMMMMM....
.....MLMMMMM....
......MMMMMM....
.......MMMMM....
........MMMM....
.........MMM....
..........MM....
...........M....
................
"""
CRYSTAL = """
................
........J.......
.......JJ.......
.......JLJ......
...J...JLJJ.....
...JJ..JLJJ.....
...JLJ.JJJJ..J..
...JLJJJJJJ.JJ..
....JJJJJJJJJJ..
....JJJJJJJJJ...
.....JJJJJJJ....
.....GGGGGGG....
......gggg......
................
"""
SEAL = """
................
.....GGGGGG.....
....GMMMMMMG....
...GMMMMMMMMG...
..GMMLMJJMMMMG..
..GMLMJJJJMMMG..
..GMMJJLJJJMMG..
..GMMJJJJJJMMG..
..GMMMJJJJMMMG..
..GMMMMJJMMMMG..
...GMMMMMMMMG...
....GMMMMMMG....
.....GGGGGG.....
................
"""
PRISM = """
................
.......JK.......
......JJKK......
......JLKK......
.....JLJKKK.....
.....JLJKKK.....
....JLJJKKKK....
....JJJJKKKK....
...JJJJJKKKKK...
...JJJJJKKKKK...
..GGGGGGGGGGGG..
...gggggggggg...
................
"""
SCALE = """
................
................
......MMMM......
....MMMMMMMM....
...MMLLMMMMMM...
...MLLMMMMMMM...
..MMLMMMMMMMMM..
..MMMMMMMMMMMM..
..MMMMMmMMMMMM..
...MMMMmMMMMM...
...MMMMmMMMMM...
....MMMMMMMM....
......MMMM......
................
"""

TEMPLATES = {"helmet": HELMET, "crown": CROWN, "mask": MASK, "chestplate": CHEST, "cloak": CLOAK, "apron": APRON,
             "leggings": LEGS, "boots": BOOTS, "boots_winged": WINGBOOTS, "amulet": AMULET, "orb": ORB, "heart": HEART,
             "seed": SEED, "eye": EYE, "lantern": LANTERN, "fang": FANG, "crystal": CRYSTAL, "seal": SEAL, "prism": PRISM,
             "scale": SCALE}


def ramp_for(spec):
    if spec in RAMPS: return RAMPS[spec]
    return auto_ramp(spec)


def build(item):
    """Returns (Canvas, ramps dict, animated?)."""
    iid, shape, pal = item["id"], item["shape"], item.get("pal")
    pd = pal if isinstance(pal, dict) else {}
    main_key = PAL_MAIN.get(pal) if isinstance(pal, str) else None
    ramps = {
        "main": ramp_for(main_key or pd.get("blade") or pd.get("gem") or "steel"),
        "gold": ramp_for("gold" if not pd.get("guard") else pd["guard"]),
        "gem": ramp_for(pd.get("gem") or {"star": "#b37bff", "king": "#e02a40", "shadow": "#c060ff", "flame": "#ffe040",
                                           "jade": "#2fd08a", "amethyst": "#ff80ff", "magma": "#ffb020", "sand": "#ff4020",
                                           "gem_gold": "#e02a40", "gold": "#e02a40", "ice": "#40c0ff", "bone": "#c8a060",
                                           "leather_brown": "#d8b060", "leather_green": "#a08050"}.get(pal if isinstance(pal, str) else "", "#b37bff")),
        "wood": RAMPS["wood"], "purple": RAMPS["purple"], "white": RAMPS["white"],
    }
    c = Canvas()
    if item.get("id") == "forest_hunter_bow" or shape == "bow":
        ramps["main"] = RAMPS["wood"]; bow(c, "main", "white", "gem")
    elif shape == "sword":
        style = {"forgotten_king_blade": "king", "flame_blade": "flame"}.get(iid, "broad")
        sword(c, "main", "gold", "purple" if style != "flame" else "wood", "gem", style)
    elif shape == "dagger":
        dagger(c, "main", "gold" if pal != "bone" else "wood", "purple" if pal == "shadow" else "wood")
        if pal == "bone": ramps["gold"] = RAMPS["leather_brown"]
    elif shape == "katana":
        ramps["main"] = RAMPS["white"]; katana(c, "main", "gem", "purple")
    elif shape == "greatsword":
        greatsword(c, "main", "steel", "purple", "gem"); ramps["steel"] = RAMPS["steel"]
    elif shape == "staff":
        staff(c, "wood", "gold", "main")
    elif shape == "pickaxe":
        pickaxe(c, "main", "wood", "gem")
    elif shape in ("axe", "big_axe"):
        axe(c, "main", "wood", "gem")
    elif shape == "scythe":
        ramps["main"] = RAMPS["shadow"]; scythe(c, "main", "wood")
    else:
        rows = TEMPLATES[{"boots": "boots_winged" if iid == "falling_star_boots" else "boots",
                          "chestplate": {"beastfolk_cloak": "cloak", "smith_apron": "apron"}.get(iid, "chestplate")}.get(shape, shape)]
        legend = {"M": ("main", "bevel"), "m": ("main", 0), "L": ("main", 4), "G": ("gold", "bevel"), "g": ("gold", 1),
                  "J": ("gem", "bevel"), "W": ("white", "bevel"), "H": ("wood", "bevel"),
                  "K": ("gemd", "bevel")}
        ramps["gemd"] = [ramps["gem"][0], ramps["gem"][0], ramps["gem"][1], ramps["gem"][2], ramps["gem"][3]]
        if shape in ("orb", "heart", "crystal", "prism"):
            legend["L"] = ("gem", 4)
        if shape == "seal":
            ramps["main"] = ramp_for(pd.get("blade", "#d8b040")); ramps["gold"] = ramp_for(pd.get("guard", "#d8b040"))
            ramps["gold"] = [tuple(max(0, int(v * 0.8)) for v in t) for t in ramps["gold"]]
        if shape == "seed": legend["W"] = ("gem", "bevel")
        if shape in ("fang",) and pd.get("blade"): ramps["main"] = ramp_for(pd["blade"])
        c.template(rows, legend)
    c.outline()
    magic = item["kind"] in ("relic", "relic_sword", "charm", "totem", "seal", "summon") or item.get("rarity") == "EPIC" \
        or iid in ("crystal_shard", "colossus_core")
    return c, ramps, magic


# ================================================================ animation (glint + sparkles), modelled on the star sword frames
def animate(c, ramps, frames=14, seed=0):
    base = c.image(ramps)
    rng = random.Random(seed)
    filled = [(x, y) for (x, y), v in c.px.items() if v != "A"]
    if not filled: return [base]
    ks = [x - y for x, y in filled]
    kmin, kmax = min(ks), max(ks)
    spark_ramp = ramps["gem"] if "gem" in ramps else ramps["main"]
    empty = [(x, y) for x in range(1, 15) for y in range(1, 15)
             if all((x + dx, y + dy) not in c.px for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2) if abs(dx) + abs(dy) <= 2)]
    rng.shuffle(empty)
    sparks = []
    for p in empty:
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 5 for q, _ in sparks): sparks.append((p, rng.randint(0, frames - 1)))
        if len(sparks) == 3: break
    out = []
    sweep = 9                                    # glint travels during the first frames, then rests
    for f in range(frames):
        im = base.copy()
        if f < sweep:
            k = kmin + (kmax - kmin + 2) * f / (sweep - 1) - 1
            for (x, y) in filled:
                v = c.px[(x, y)]
                d = abs((x - y) - k)
                if d < 0.75: im.putpixel((x, y), ramps[v[0]][min(4, v[1] + 2)] + (255,))
                elif d < 1.6 and v[1] < 4: im.putpixel((x, y), ramps[v[0]][min(4, v[1] + 1)] + (255,))
        for (sx, sy), t0 in sparks:
            ph = (f - t0) % frames
            if ph in (0, 2):
                im.putpixel((sx, sy), spark_ramp[3] + (255,))
            elif ph == 1:
                im.putpixel((sx, sy), spark_ramp[4] + (255,))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): im.putpixel((sx + dx, sy + dy), spark_ramp[3] + (255,))
        out.append(im)
    return out


def render(item, path):
    """Writes the PNG (and .mcmeta for animated ones). The star blade is the user's own hand-made texture."""
    for p in (path + ".mcmeta",):
        if os.path.exists(p): os.remove(p)
    if item["id"] == "star_blade" and os.path.exists(USER_STAR):
        Image.open(USER_STAR).convert("RGBA").save(path)
        json.dump({"animation": {"frametime": 2, "interpolate": False}}, open(path + ".mcmeta", "w"), indent=2)
        return True
    c, ramps, magic = build(item)
    if not magic:
        c.image(ramps).save(path); return True
    frames = animate(c, ramps, seed=sum(map(ord, item["id"])))
    strip = Image.new("RGBA", (16, 16 * len(frames)))
    for i, fr in enumerate(frames): strip.paste(fr, (0, 16 * i))
    strip.save(path)
    json.dump({"animation": {"frametime": 2, "interpolate": False}}, open(path + ".mcmeta", "w"), indent=2)
    return True


def sheet(items, path, scale=6):
    n = len(items); cols = 10; rows = (n + cols - 1) // cols
    im = Image.new("RGBA", (cols * 18 * scale, rows * 18 * scale), (36, 38, 48, 255))
    for i, it in enumerate(items):
        tmp = f"/tmp/_s_{it['id']}.png"
        render(it, tmp)
        fr = Image.open(tmp).crop((0, 0, 16, 16)).resize((16 * scale, 16 * scale), Image.NEAREST)
        im.alpha_composite(fr, ((i % cols) * 18 * scale + scale, (i // cols) * 18 * scale + scale))
    im.save(path)
