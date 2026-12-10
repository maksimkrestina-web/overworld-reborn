"""Procedural 16x16 pixel-art item sprites with outlines and shading."""
from PIL import Image
import math, random, zlib


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def shades(base):
    c = hexc(base) if isinstance(base, str) else base
    return {"hi": mix(c, (255, 255, 255), 0.45), "lt": mix(c, (255, 255, 255), 0.2), "md": c,
            "dk": mix(c, (0, 0, 0), 0.3), "dd": mix(c, (0, 0, 0), 0.55), "ol": mix(c, (0, 0, 0), 0.75)}


class Canvas:
    def __init__(self, n=16):
        self.n = n
        self.px = {}      # (x,y) -> (rgb, role)

    def put(self, x, y, rgb, role="body"):
        if 0 <= x < self.n and 0 <= y < self.n:
            self.px[(x, y)] = (tuple(rgb), role)

    def get(self, x, y):
        return self.px.get((x, y))

    def outline(self, color=None, darken=0.7):
        new = {}
        for (x, y), (c, r) in self.px.items():
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = (x + dx, y + dy)
                if 0 <= p[0] < self.n and 0 <= p[1] < self.n and p not in self.px and p not in new:
                    new[p] = (color or mix(c, (0, 0, 0), darken), "outline")
        self.px.update(new)

    def image(self, scale=1):
        img = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        for (x, y), (c, r) in self.px.items():
            img.putpixel((x, y), c + (255,))
        return img


def diag_line(c, x0, y0, x1, y1, pal, width=1, roles=("lt", "md", "dk"), tag="body"):
    """Draw a thick line; pixels left/up of the centre line are lighter."""
    steps = max(abs(x1 - x0), abs(y1 - y0)) * 2 + 1
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        for w in range(width):
            ox, oy = (w, 0) if abs(x1 - x0) >= abs(y1 - y0) else (0, w)
            if width > 1 and abs(x1 - x0) == abs(y1 - y0):
                ox, oy = (w, 0)
            role = roles[min(len(roles) - 1, w)] if width > 1 else roles[1]
            c.put(int(round(x)) + ox, int(round(y)) + oy, pal[role], tag)


def disk(c, cx, cy, r, pal, tag="body", ring=None):
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                lt = (x - cx) + (y - cy) < -r * 0.4
                dk = (x - cx) + (y - cy) > r * 0.5
                col = pal["lt"] if lt else pal["dk"] if dk else pal["md"]
                if ring and d > r - 1:
                    col = ring
                c.put(x, y, col, tag)


def sparkle(c, x, y, col=(255, 255, 255)):
    c.put(x, y, col, "fx")


# ---------------------------------------------------------------- shapes
def sword(p, length=10, width=2, guard=True, curve=0.0, pommel=True, wide=False):
    c = Canvas()
    blade, hilt, grip, gem = shades(p["blade"]), shades(p.get("guard", "#8a6a2a")), shades(p.get("grip", "#4a3020")), shades(p.get("gem", "#e04040"))
    bx, by = 5, 10
    for t in range(length):
        x, y = bx + t, by - t
        bend = int(round(curve * math.sin(math.pi * t / max(1, length))))
        c.put(x, y - bend, blade["lt"])
        c.put(x + 1, y - bend, blade["md"])
        c.put(x + 1, y + 1 - bend, blade["dk"])
        if wide:
            c.put(x + 2, y + 1 - bend, blade["dk"])
            c.put(x, y - 1 - bend, blade["hi"])
        if t == length - 1:
            c.put(x + 1, y - 1 - bend, blade["hi"])
    c.put(bx + 1, by - 1, blade["hi"])
    if guard:
        for g in range(-2, 3):
            c.put(4 + g, 11 + g, hilt["md"] if g else hilt["lt"])
        c.put(2, 9, hilt["dk"]); c.put(6, 13, hilt["dk"])
    c.put(3, 12, grip["md"]); c.put(2, 13, grip["dk"])
    if pommel:
        c.put(1, 14, gem["lt"])
    c.outline()
    sparkle(c, bx + length - 1, by - length + 1)
    return c


def axe(p, big=False):
    c = Canvas()
    head, grip, gem = shades(p["blade"]), shades(p.get("grip", "#5a3a20")), shades(p.get("gem", "#e04040"))
    diag_line(c, 3, 13, 11, 5, grip, 1)
    pts = [(9, 2), (10, 2), (11, 2), (12, 3), (13, 4), (13, 5), (13, 6), (12, 7), (11, 7), (10, 6), (9, 5), (9, 4), (9, 3), (10, 3),
           (11, 3), (12, 4), (12, 5), (12, 6), (11, 6), (10, 4), (10, 5), (11, 4), (11, 5)]
    if big:
        pts += [(13, 3), (14, 4), (14, 5), (14, 6), (13, 7), (12, 8), (8, 3), (8, 4)]
    for x, y in pts:
        col = head["lt"] if x + y < 14 else head["dk"] if x + y > 17 else head["md"]
        c.put(x, y, col)
    c.put(10, 6, gem["md"])
    c.outline()
    sparkle(c, 13, 4)
    return c


def pickaxe(p):
    c = Canvas()
    head, grip = shades(p["blade"]), shades(p.get("grip", "#5a3a20"))
    diag_line(c, 3, 13, 10, 6, grip, 1)
    arc = [(4, 3), (5, 2), (6, 2), (7, 2), (8, 2), (9, 3), (10, 3), (11, 4), (12, 5), (12, 6), (13, 7), (13, 8), (13, 9), (13, 10),
           (5, 3), (6, 3), (7, 3), (8, 3), (10, 4), (11, 5), (12, 7), (12, 8)]
    for x, y in arc:
        c.put(x, y, head["lt"] if y <= 3 or x >= 13 else head["md"])
    c.put(10, 5, head["dk"]); c.put(9, 4, head["dk"])
    c.outline()
    sparkle(c, 5, 2)
    return c


def scythe(p):
    c = Canvas()
    blade, grip = shades(p["blade"]), shades(p.get("grip", "#3a2a2a"))
    diag_line(c, 3, 14, 11, 3, grip, 1)
    for i, (x, y) in enumerate([(11, 2), (10, 2), (9, 2), (8, 2), (7, 3), (6, 3), (5, 4), (4, 5), (3, 6), (2, 8)]):
        c.put(x, y, blade["lt"])
        c.put(x, y + 1, blade["md"] if i < 8 else blade["dk"])
    c.put(12, 2, blade["dk"]); c.put(12, 3, blade["dk"])
    c.outline()
    sparkle(c, 3, 6)
    return c


def bow(p):
    c = Canvas()
    wood, string, tip = shades(p["blade"]), shades(p.get("string", "#e0e0e0")), shades(p.get("gem", "#40c0ff"))
    arc = [(3, 2), (4, 2), (5, 2), (6, 3), (7, 3), (8, 4), (9, 5), (10, 6), (11, 7), (12, 8), (12, 9), (13, 10), (13, 11), (13, 12), (13, 13)]
    for x, y in arc:
        c.put(x, y, wood["md"])
        c.put(x - 1 if y > 4 else x, y + 1 if y <= 4 else y, wood["dk"])
    for i in range(3, 14):
        c.put(3, i, string["md"]) if i < 4 else None
    for t in range(11):
        c.put(2 + t // 11, 3 + t, string["lt"])
    c.put(3, 13, string["lt"]); c.put(4, 14, wood["md"]); c.put(5, 14, wood["md"]); c.put(6, 14, wood["md"])
    c.put(2, 2, tip["lt"]); c.put(14, 14, tip["lt"])
    c.outline()
    return c


def staff(p):
    c = Canvas()
    rod, orb = shades(p.get("grip", "#6a4a2a")), shades(p["gem"])
    diag_line(c, 2, 14, 10, 6, rod, 1)
    for x, y in ((9, 7), (8, 8)):
        c.put(x, y, shades(p.get("guard", "#c0a040"))["md"])
    disk(c, 11.5, 4.5, 2.6, orb)
    c.outline()
    sparkle(c, 10, 3); sparkle(c, 14, 1, orb["hi"]); sparkle(c, 8, 2, orb["hi"])
    return c


def helmet(p, mask=False, crown=False):
    c = Canvas()
    m = shades(p["blade"])
    acc = shades(p.get("gem", "#40c0ff"))
    for y in range(3, 12):
        for x in range(3, 13):
            top = y < 5 and (x < 4 + (5 - y) or x > 11 - (5 - y))
            if top:
                continue
            if y >= 8 and 5 <= x <= 10 and not mask:
                continue
            col = m["lt"] if x < 6 or y < 5 else m["dk"] if x > 10 else m["md"]
            c.put(x, y, col)
    if mask:
        for x in (5, 6, 9, 10):
            c.put(x, 8, (20, 20, 20))
        c.put(7, 10, m["dk"]); c.put(8, 10, m["dk"])
    if crown:
        for x in (3, 6, 9, 12):
            c.put(x, 2, m["hi"]); c.put(x, 1, m["lt"])
        c.put(7, 5, acc["md"]); c.put(8, 5, acc["md"])
    else:
        for x in range(4, 12):
            c.put(x, 6, acc["md"] if x % 3 == 0 else m["md"])
    c.outline()
    return c


def chestplate(p):
    c = Canvas()
    m, acc = shades(p["blade"]), shades(p.get("gem", "#40c0ff"))
    for y in range(2, 15):
        for x in range(1, 15):
            if y < 6 and (x in (1, 14) or (5 <= x <= 10 and y < 4)):
                continue
            if y >= 6 and (x < 3 or x > 12):
                continue
            if y < 4 and (x < 2 or x > 13):
                continue
            col = m["lt"] if x < 5 else m["dk"] if x > 11 else m["md"]
            c.put(x, y, col)
    for y in range(6, 13):
        c.put(7, y, m["dk"]); c.put(8, y, m["lt"])
    c.put(7, 7, acc["lt"]); c.put(8, 7, acc["md"]); c.put(7, 8, acc["md"]); c.put(8, 8, acc["dk"])
    c.outline()
    return c


def leggings(p):
    c = Canvas()
    m = shades(p["blade"])
    for y in range(2, 15):
        for x in range(3, 13):
            if y > 5 and 7 <= x <= 8:
                continue
            col = m["lt"] if x < 5 else m["dk"] if x > 10 else m["md"]
            c.put(x, y, col)
    for x in range(3, 13):
        c.put(x, 2, shades(p.get("gem", "#806040"))["md"])
    c.outline()
    return c


def boots(p):
    c = Canvas()
    m, acc = shades(p["blade"]), shades(p.get("gem", "#ffffff"))
    for (x0, x1) in ((2, 6), (9, 13)):
        for y in range(5, 14):
            for x in range(x0, x1 + 1):
                if y < 10 and x > x0 + 3:
                    continue
                col = m["lt"] if x == x0 else m["dk"] if y == 13 else m["md"]
                c.put(x, y, col)
        c.put(x0, 5, acc["lt"]); c.put(x0 + 1, 5, acc["lt"]); c.put(x0 + 2, 5, acc["md"])
    c.outline()
    return c


def amulet(p):
    c = Canvas()
    chain, gem, frame = shades(p.get("guard", "#d8c070")), shades(p["gem"]), shades(p.get("blade", "#d8c070"))
    for t in range(6):
        c.put(3 + t, 2 + t, chain["md"] if t % 2 else chain["lt"])
        c.put(12 - t, 2 + t, chain["md"] if t % 2 else chain["lt"])
    disk(c, 7.5, 10.5, 3.2, frame)
    disk(c, 7.5, 10.5, 1.9, gem)
    c.outline()
    sparkle(c, 6, 9)
    return c


def orb(p, r=5.0):
    c = Canvas()
    g = shades(p["gem"])
    disk(c, 7.5, 7.5, r, g, ring=g["dk"])
    for i in range(3):
        c.put(5 + i, 4, g["hi"])
    c.put(5, 5, g["hi"])
    c.outline()
    sparkle(c, 5, 4)
    return c


HEART = [
    "..XXX....XXX....",
    ".XXXXX..XXXXX...",
    "XXXXXXXXXXXXXX..",
    "XXXXXXXXXXXXXX..",
    "XXXXXXXXXXXXXX..",
    ".XXXXXXXXXXXX...",
    "..XXXXXXXXXX....",
    "...XXXXXXXX.....",
    "....XXXXXX......",
    ".....XXXX.......",
    "......XX........",
]


def heart(p):
    c = Canvas()
    g = shades(p["gem"])
    for y, row in enumerate(HEART):
        for x, ch in enumerate(row):
            if ch == "X":
                col = g["lt"] if x < 5 and y < 4 else g["dk"] if x > 10 or y > 7 else g["md"]
                c.put(x + 1, y + 3, col)
    c.put(3, 4, g["hi"]); c.put(4, 4, g["hi"]); c.put(3, 5, g["hi"])
    c.outline()
    return c


def fang(p):
    c = Canvas()
    b = shades(p["blade"])
    pts = []
    for t in range(12):
        x = 3 + t
        y = 13 - int(t * 0.9) - int(2.5 * math.sin(math.pi * t / 12))
        w = max(2, 4 - t // 3)
        for k in range(w):
            pts.append((x, y + k))
    for x, y in pts:
        c.put(x, y, b["lt"] if (x + y) % 3 == 0 else b["md"])
    c.put(3, 14, shades(p.get("gem", "#806040"))["md"]); c.put(4, 14, shades(p.get("gem", "#806040"))["md"])
    c.outline()
    return c


def seed(p):
    c = Canvas()
    s, leaf = shades(p["blade"]), shades(p.get("gem", "#60c040"))
    for y in range(6, 14):
        for x in range(4, 12):
            if ((x - 7.5) / 3.6) ** 2 + ((y - 9.5) / 3.8) ** 2 <= 1:
                c.put(x, y, s["lt"] if x < 7 and y < 9 else s["md"] if x < 10 else s["dk"])
    for x, y in ((8, 5), (9, 4), (10, 3), (11, 3), (9, 3), (10, 2), (7, 5), (6, 4)):
        c.put(x, y, leaf["md"] if y > 3 else leaf["lt"])
    c.outline()
    sparkle(c, 6, 7)
    return c


def eye(p):
    c = Canvas()
    w, iris = shades(p["blade"]), shades(p["gem"])
    for y in range(4, 12):
        for x in range(1, 15):
            if ((x - 7.5) / 6.8) ** 2 + ((y - 7.5) / 3.6) ** 2 <= 1:
                c.put(x, y, w["md"] if y > 5 else w["lt"])
    disk(c, 7.5, 7.5, 2.6, iris)
    c.put(7, 7, (10, 10, 10)); c.put(8, 7, (10, 10, 10)); c.put(7, 8, (10, 10, 10)); c.put(8, 8, (10, 10, 10))
    c.outline()
    sparkle(c, 6, 6)
    return c


def lantern(p):
    c = Canvas()
    frame, glow = shades(p["blade"]), shades(p["gem"])
    for y in range(4, 14):
        for x in range(4, 12):
            edge = x in (4, 11) or y in (4, 13)
            c.put(x, y, frame["md"] if edge else glow["lt"] if (x + y) % 4 else glow["hi"])
    for x in range(5, 11):
        c.put(x, 3, frame["dk"])
    c.put(7, 2, frame["md"]); c.put(8, 2, frame["md"]); c.put(7, 1, frame["dk"]); c.put(8, 1, frame["dk"])
    c.outline()
    return c


def crystal(p):
    c = Canvas()
    g = shades(p["gem"])
    shape = [(7, 1), (8, 1), (6, 2), (9, 2)]
    for y in range(2, 14):
        half = min(y - 1, 4) if y < 9 else max(1, 4 - (y - 9))
        for x in range(8 - half, 8 + half):
            col = g["hi"] if x == 8 - half else g["lt"] if x < 8 else g["md"] if x < 8 + half - 1 else g["dk"]
            c.put(x, y, col)
    for x, y in shape:
        c.put(x, y, g["hi"])
    c.outline()
    sparkle(c, 6, 4)
    return c


def scale_item(p):
    c = Canvas()
    s = shades(p["blade"])
    for y in range(3, 13):
        for x in range(3, 13):
            if ((x - 7.5) / 5) ** 2 + ((y - 7.5) / 5) ** 2 <= 1:
                c.put(x, y, s["lt"] if (x + 2 * y) % 5 == 0 else s["md"] if (x + y) % 2 else s["dk"])
    c.outline()
    return c


def ear(p):
    c = Canvas()
    s, inner = shades(p["blade"]), shades(p.get("gem", "#e09090"))
    for y in range(2, 14):
        w = int(1 + (y - 2) * 0.45)
        for x in range(8 - w, 8 + w):
            c.put(x + (14 - y) // 3 - 2, y, s["md"] if abs(x - 8) >= w - 1 else inner["md"])
    c.outline()
    return c


def moss(p):
    c = Canvas()
    s = shades(p["blade"])
    rnd = random.Random(3)
    for y in range(4, 13):
        for x in range(2, 14):
            if ((x - 7.5) / 6) ** 2 + ((y - 8.5) / 4.5) ** 2 <= 1 + rnd.uniform(-0.2, 0.1):
                c.put(x, y, [s["lt"], s["md"], s["dk"]][rnd.randrange(3)])
    c.outline()
    return c


def egg(primary, secondary):
    c = Canvas()
    a, b = shades(primary), shades(secondary)
    rnd = random.Random(zlib.crc32((primary + secondary).encode()) & 0xffff)  # not hash(): str hashes change every run
    for y in range(2, 15):
        for x in range(3, 13):
            if ((x - 7.5) / 4.6) ** 2 + ((y - 8.8) / 6.0) ** 2 <= 1 - (0.15 if y < 5 else 0):
                c.put(x, y, a["lt"] if x < 6 else a["dk"] if x > 10 else a["md"])
    for _ in range(9):
        x, y = rnd.randint(4, 11), rnd.randint(4, 13)
        if c.get(x, y):
            c.put(x, y, b["md"]); c.put(x + 1, y, b["dk"]) if c.get(x + 1, y) else None
    c.outline()
    return c


SHAPES = {
    "sword": lambda p: sword(p), "greatsword": lambda p: sword(p, length=10, wide=True), "dagger": lambda p: sword(p, length=6),
    "katana": lambda p: sword(p, length=11, curve=1.0), "axe": lambda p: axe(p), "big_axe": lambda p: axe(p, True),
    "pickaxe": pickaxe, "scythe": scythe, "bow": bow, "staff": staff, "rod": lambda p: staff(dict(p, gem=p.get("gem", "#ff8a1a"))),
    "helmet": helmet, "mask": lambda p: helmet(p, mask=True), "crown": lambda p: helmet(p, crown=True),
    "chestplate": chestplate, "leggings": leggings, "boots": boots, "amulet": amulet, "orb": orb, "heart": heart,
    "fang": fang, "seed": seed, "eye": eye, "lantern": lantern, "crystal": crystal, "scale": scale_item, "ear": ear, "moss": moss,
}


def render(shape, palette, path, scale=1):
    c = SHAPES[shape](palette)
    c.image().save(path)
