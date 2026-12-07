"""32x32 item icons: vector shapes -> pixel masks -> material shading (5-tone hue-shifted ramps),
bevel lighting from the top-left, ambient occlusion between parts, glints and selective outlines."""
import math, random
from PIL import Image, ImageDraw
from models import shade, hexc

N = 16
SS = 8
U = N * SS / 32          # drawing coordinates stay in a 32-unit space
RAMP = (-0.42, -0.18, 0.06, 0.3)


def jappa(c):
    """Pull colours toward the muted vanilla (Jappa) palette: less saturation, no pure extremes."""
    import colorsys
    h, l, sat = colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))
    sat *= 0.78
    l = 0.12 + l * 0.8
    r, g, b = colorsys.hls_to_rgb(h, l, sat)
    return (int(r * 255), int(g * 255), int(b * 255))


def q(k):
    return min(RAMP, key=lambda r: abs(r - k))


class Icon:
    def __init__(self, seed=0):
        self.layers = []          # (mask set, colour, kind, extra)
        self.rnd = random.Random(seed)

    # ------------------------------------------------------------ primitives -> masks
    def _mask(self, draw_fn):
        im = Image.new("L", (N * SS, N * SS), 0)
        draw_fn(ImageDraw.Draw(im), SS)
        px = im.load()
        out = set()
        for y in range(N):
            for x in range(N):
                tot = 0
                for yy in range(SS):
                    for xx in range(SS):
                        tot += px[x * SS + xx, y * SS + yy] > 0
                if tot >= SS * SS * 0.45:
                    out.add((x, y))
        return out

    def add(self, mask, col, kind="metal", **kw):
        if isinstance(col, str): col = hexc(col)
        col = jappa(col)
        if "center" in kw: kw["center"] = (kw["center"][0] / 2, kw["center"][1] / 2)
        kw["glint"] = [(int(x / 2), int(y / 2)) for x, y in kw.get("glint", [])]
        self.layers.append((mask, col, kind, kw))
        return mask

    def poly(self, pts, col, kind="metal", **kw):
        return self.add(self._mask(lambda d, s: d.polygon([(x * U, y * U) for x, y in pts], fill=255)), col, kind, **kw)

    def line(self, pts, width, col, kind="metal", **kw):
        def f(d, s):
            wpx = max(width * U, SS * 1.05)
            d.line([(x * U, y * U) for x, y in pts], fill=255, width=int(wpx), joint="curve")
            for x, y in (pts[0], pts[-1]):
                r = wpx / 2
                d.ellipse((x * U - r, y * U - r, x * U + r, y * U + r), fill=255)
        return self.add(self._mask(f), col, kind, **kw)

    def ellipse(self, cx, cy, rx, ry, col, kind="metal", **kw):
        return self.add(self._mask(lambda d, s: d.ellipse(((cx - max(rx, 1.1)) * U, (cy - max(ry, 1.1)) * U, (cx + max(rx, 1.1)) * U, (cy + max(ry, 1.1)) * U), fill=255)), col, kind, **kw)

    def arc(self, cx, cy, r, a0, a1, width, col, kind="metal", steps=24, **kw):
        pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
               for i in range(steps + 1)]
        return self.line(pts, width, col, kind, **kw)

    def pixels(self, pts, col, kind="flat", **kw):
        return self.add({(int(x / 2), int(y / 2)) for x, y in pts}, col, kind, **kw)

    # ------------------------------------------------------------ shading
    def render(self):
        img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        owner = {}
        for li, (mask, col, kind, kw) in enumerate(self.layers):
            for p in mask:
                owner[p] = li
        for li, (mask, col, kind, kw) in enumerate(self.layers):
            mine = {p for p in mask if owner.get(p) == li}
            if not mine: continue
            axis = kw.get("axis")          # (dx, dy) direction along which the part runs (for ridges/grain)
            for (x, y) in mine:
                inside = lambda a, b: (a, b) in mask
                lit = (not inside(x - 1, y)) + (not inside(x, y - 1)) + 0.5 * (not inside(x - 1, y - 1))
                dark = (not inside(x + 1, y)) + (not inside(x, y + 1)) + 0.5 * (not inside(x + 1, y + 1))
                k = 0.17 * lit - 0.2 * dark + kw.get("k", 0.0)
                k += 0.08 - 0.18 * (x + y) / (2 * N)          # global top-left light
                if kind in ("metal", "gold"):
                    if axis:
                        ax, ay = axis
                        # perpendicular offset from the part's centre line -> sharp ridge (fuller)
                        cx, cy = kw.get("center", (16, 16))
                        perp = (x - cx) * -ay + (y - cy) * ax
                        k += 0.2 if abs(perp) < 0.5 else (0.06 if perp < 0 else -0.14)
                elif kind == "gem":
                    cx, cy = kw.get("center", (x, y))
                    k += 0.3 if (x - cx) + (y - cy) < -1 else (-0.25 if (x - cx) + (y - cy) > 1 else 0.05)
                elif kind == "wood":
                    if axis:
                        ax, ay = axis
                        k += -0.18 if int((x * -ay + y * ax) * 1.0) % 3 == 0 else 0.03
                    else:
                        k += -0.18 if y % 3 == 0 else 0
                elif kind == "leather":
                    if axis:
                        ax, ay = axis
                        k += -0.22 if int(x * ax + y * ay) % 3 == 0 else 0.05
                elif kind == "cloth":
                    k += -0.08 if (x + y) % 2 else 0.04
                elif kind == "glow":
                    cx, cy = kw.get("center", (x, y))
                    k += 0.35 - 0.22 * math.hypot(x - cx, y - cy)
                elif kind == "organic":
                    k += (self.rnd.random() - 0.5) * 0.12
                elif kind == "crystal":
                    k += 0.28 if (x - y) % 4 == 0 else (-0.12 if (x - y) % 4 == 2 else 0.04)
                elif kind == "fur":
                    k += 0.14 if (x * 2 + y) % 5 == 0 else -0.04
                elif kind == "flat":
                    k = kw.get("k", 0.0)
                tone = shade(col, q(k)) if kind != "flat" else shade(col, k)
                img.putpixel((x, y), tone + (255,))
            # ambient occlusion where this part touches a part drawn above it
            for (x, y) in mine:
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    o = owner.get((x + dx, y + dy))
                    if o is not None and o > li and self.layers[o][2] != "flat":
                        r, g, b, a = img.getpixel((x, y))
                        img.putpixel((x, y), shade((r, g, b), -0.22) + (255,))
                        break
        # glints
        for li, (mask, col, kind, kw) in enumerate(self.layers):
            for gx, gy in kw.get("glint", []):
                if (gx, gy) in mask and owner.get((gx, gy)) == li: img.putpixel((gx, gy), shade(col, 0.5) + (255,))
        # selective outline: darker, hue-shifted version of the neighbour, lighter on the lit side
        out = img.copy()
        for y in range(N):
            for x in range(N):
                if img.getpixel((x, y))[3]: continue
                nb = []
                for dx, dy, lit in ((1, 0, 1), (0, 1, 1), (-1, 0, 0), (0, -1, 0)):
                    if 0 <= x + dx < N and 0 <= y + dy < N:
                        p = img.getpixel((x + dx, y + dy))
                        if p[3]: nb.append((p, lit))
                if nb:
                    (p, lit) = nb[0]
                    out.putpixel((x, y), shade(p[:3], -0.55 if lit else -0.62) + (255,))
        return out


# ================================================================ item drawings
def C(pal, key, default):
    v = pal.get(key) or default
    return v


def blade_item(ic, pal, length=1.0, width=3.0, guard=7.0, curve=0.0, tip=True, wide=False, gem=True):
    m, g, h, j = C(pal, "blade", "#d8d8e0"), C(pal, "guard", "#c0a040"), C(pal, "grip", "#4a3020"), C(pal, "gem", "#ff3040")
    gx, gy = 9.5, 22.5                                   # guard centre
    tx, ty = gx + 19 * length, gy - 19 * length          # tip
    ax, ay = (tx - gx) / math.hypot(tx - gx, ty - gy), (ty - gy) / math.hypot(tx - gx, ty - gy)
    px, py = -ay, ax
    w = width / 2
    pts = []
    steps = 10
    for i in range(steps + 1):
        t = i / steps
        bend = curve * math.sin(t * math.pi * 0.9)
        cx, cy = gx + (tx - gx) * t + px * bend, gy + (ty - gy) * t + py * bend
        ww = w * (1.0 if t < 0.72 or not tip else max(0.15, (1 - t) / 0.28))
        if wide: ww *= 1.0 + 0.25 * math.sin(t * math.pi)
        pts.append((cx + px * ww, cy + py * ww))
    back = []
    for i in range(steps, -1, -1):
        t = i / steps
        bend = curve * math.sin(t * math.pi * 0.9)
        cx, cy = gx + (tx - gx) * t + px * bend, gy + (ty - gy) * t + py * bend
        ww = w * (1.0 if t < 0.72 or not tip else max(0.15, (1 - t) / 0.28))
        if wide: ww *= 1.0 + 0.25 * math.sin(t * math.pi)
        back.append((cx - px * ww, cy - py * ww))
    ic.line([(gx - ax * 7.5, gy - ay * 7.5), (gx, gy)], 2.6, h, "leather", axis=(ax, ay))
    ic.poly(pts + back, m, "metal", axis=(ax, ay), center=(gx + (tx - gx) * 0.5, gy + (ty - gy) * 0.5),
            glint=[(int(gx + (tx - gx) * 0.8), int(gy + (ty - gy) * 0.8))])
    ic.line([(gx - px * guard / 2, gy - py * guard / 2), (gx + px * guard / 2, gy + py * guard / 2)], 2.6, g, "gold")
    if gem:
        ic.ellipse(gx, gy, 1.3, 1.3, j, "gem", center=(gx, gy))
    ic.ellipse(gx - ax * 8.6, gy - ay * 8.6, 1.8, 1.8, g, "gold")


def draw_sword(ic, pal): blade_item(ic, pal, 1.0, 3.6)
def draw_greatsword(ic, pal): blade_item(ic, pal, 1.08, 5.4, 10, wide=True)
def draw_dagger(ic, pal): blade_item(ic, pal, 0.62, 3.4, 6)
def draw_katana(ic, pal): blade_item(ic, pal, 1.1, 2.6, 4.5, curve=-1.6, gem=False)


def draw_axe(ic, pal, big=False):
    h, m, j = C(pal, "grip", "#5a3a20"), C(pal, "blade", "#c8c8d0"), C(pal, "gem", "#ff3040")
    ic.line([(6, 28), (23, 8)], 2.6, "#896727", "wood", axis=(0.65, -0.76))
    s = 1.25 if big else 1.0
    ic.poly([(19, 9), (19 + 5 * s, 2), (28 + 2 * s, 7 - s), (30, 14 + 2 * s), (24 + s, 17 + 2 * s), (21, 13)], m, "metal",
            axis=(0.6, 0.8), center=(25, 10), glint=[(27, 8)])
    ic.ellipse(21, 11, 1.4, 1.4, j, "gem", center=(21, 11))


def draw_big_axe(ic, pal): draw_axe(ic, pal, True)


def draw_pickaxe(ic, pal):
    h, m, j = C(pal, "grip", "#5a3a20"), C(pal, "blade", "#c8c8d0"), C(pal, "gem", "#b37bff")
    ic.line([(6, 28), (22, 8)], 2.6, "#896727", "wood", axis=(0.62, -0.78))
    ic.arc(30, 30, 25, 196, 254, 3.2, m, "metal", axis=(0.7, -0.7), center=(13, 7), glint=[(14, 5)])
    ic.ellipse(21.5, 8.5, 1.6, 1.6, j, "gem", center=(21.5, 8.5))


def draw_scythe(ic, pal):
    h, m, j = C(pal, "grip", "#2a1a1a"), C(pal, "blade", "#7a5aa0"), C(pal, "gem", "#c060ff")
    ic.line([(5, 29), (24, 5)], 2.4, "#3a2a2a", "wood", axis=(0.62, -0.78))
    ic.poly([(23, 5), (16, 3), (8, 5), (3, 10), (2, 15), (6, 11), (12, 8), (19, 8), (24, 8)], m, "metal", axis=(1, 0), center=(13, 7),
            glint=[(9, 6)])
    ic.ellipse(23.5, 6, 1.6, 1.6, j, "gem", center=(23.5, 6))
    ic.line([(13, 17), (16, 13)], 2.6, "#6a4a6a", "leather", axis=(0.6, -0.8))


def draw_bow(ic, pal):
    w, j = C(pal, "blade", "#8a5a30"), C(pal, "gem", "#60d040")
    ic.line([(4.5, 25.5), (25.5, 4.5)], 1.0, "#ece6d6", "flat", k=0.1)
    ic.arc(26, 26, 21, 182, 268, 2.8, w, "wood", axis=(0.7, -0.7))
    ic.line([(9.5, 13), (13, 9.5)], 3.4, "#5a3a20", "leather", axis=(0.7, -0.7))
    ic.ellipse(11.2, 11.2, 1.5, 1.5, j, "gem", center=(11.2, 11.2))
    for x, y in ((4, 26), (26, 4)):
        ic.ellipse(x, y, 1.4, 1.4, j, "gem", center=(x, y))


def draw_staff(ic, pal):
    m, g, j = C(pal, "blade", "#a8c8ff"), C(pal, "guard", "#d8b040"), C(pal, "gem", "#b37bff")
    ic.line([(4, 29), (21, 11)], 2.4, "#4a3a5a", "wood", axis=(0.68, -0.73))
    ic.arc(24, 8, 5, 100, 350, 1.8, g, "gold")
    ic.ellipse(24, 8, 3.6, 3.6, j, "gem", center=(24, 8), glint=[(23, 6)])
    for a in range(0, 360, 90):
        x, y = 24 + 7.5 * math.cos(math.radians(a + 45)), 8 + 7.5 * math.sin(math.radians(a + 45))
        if 0 <= x < 31 and 0 <= y < 31: ic.pixels([(int(x), int(y))], "#ffffff", "flat", k=0.0)
    ic.line([(9, 24), (12, 21)], 3.0, g, "gold")


def draw_helmet(ic, pal):
    m, j = C(pal, "blade", "#a8c8ff"), C(pal, "gem", "#b37bff")
    ic.poly([(6, 22), (6, 13), (9, 7), (16, 4), (23, 7), (26, 13), (26, 22), (21, 22), (21, 16), (11, 16), (11, 22)], m, "metal",
            axis=(0, 1), center=(16, 10), glint=[(11, 9)])
    ic.line([(16, 4), (16, 15)], 1.6, C(pal, "guard", "#d8b040"), "gold")
    ic.ellipse(16, 8.5, 1.5, 1.5, j, "gem", center=(16, 8.5))
    ic.line([(7, 22), (11, 22)], 2, C(pal, "guard", "#d8b040"), "gold"); ic.line([(21, 22), (25, 22)], 2, C(pal, "guard", "#d8b040"), "gold")


def draw_mask(ic, pal):
    m, j = C(pal, "blade", "#4a2a20"), C(pal, "gem", "#ffb020")
    ic.poly([(6, 8), (16, 4), (26, 8), (26, 18), (21, 26), (11, 26), (6, 18)], m, "metal", axis=(0, 1), center=(16, 14), glint=[(10, 9)])
    for x0 in (9, 18):
        ic.poly([(x0, 13), (x0 + 5, 12), (x0 + 5, 15), (x0, 15)], "#120e10", "flat", k=0.0)
        ic.pixels([(x0 + 2, 13)], j, "flat", k=0.25)
    ic.line([(12, 21), (20, 21)], 1.2, C(pal, "guard", "#ff7a1a"), "flat", k=-0.1)
    ic.line([(16, 4), (16, 10)], 1.4, C(pal, "guard", "#ff7a1a"), "gold")


def draw_crown(ic, pal):
    g, j = C(pal, "blade", "#ffd84a"), C(pal, "gem", "#ff3040")
    ic.poly([(4, 24), (4, 10), (9, 16), (12, 7), (16, 14), (20, 7), (23, 16), (28, 10), (28, 24)], g, "gold", axis=(1, 0), center=(16, 20),
            glint=[(7, 20), (16, 19)])
    ic.line([(5, 21), (27, 21)], 2.2, shade(hexc(g), -0.15), "gold")
    for x, c in ((10, j), (16, "#40a0ff"), (22, j)):
        ic.ellipse(x, 20.5, 1.6, 1.6, c, "gem", center=(x, 20.5))
    for x, y in ((4, 9), (12, 6), (20, 6), (28, 9)):
        ic.ellipse(x, y, 1.2, 1.2, "#fff4c0", "gem", center=(x, y))


def draw_chestplate(ic, pal):
    m, g, j = C(pal, "blade", "#a8c8ff"), C(pal, "guard", None) or shade(hexc(C(pal, "blade", "#a8c8ff")), -0.3), C(pal, "gem", "#b37bff")
    ic.poly([(4, 6), (11, 4), (13, 8), (19, 8), (21, 4), (28, 6), (29, 15), (25, 15), (25, 28), (7, 28), (7, 15), (3, 15)], m, "metal",
            axis=(0, 1), center=(16, 16), glint=[(9, 7), (23, 7)])
    ic.line([(16, 10), (16, 26)], 1.6, g, "gold")
    ic.line([(8, 22), (24, 22)], 1.8, g, "gold")
    ic.ellipse(16, 14, 2.0, 2.0, j, "gem", center=(16, 14))


def draw_leggings(ic, pal):
    m, g, j = C(pal, "blade", "#e0b060"), C(pal, "guard", "#c87a2a"), C(pal, "gem", "#ff4020")
    ic.poly([(7, 5), (25, 5), (26, 28), (19, 28), (17, 13), (15, 13), (13, 28), (6, 28)], m, "metal", axis=(0, 1), center=(16, 16),
            glint=[(9, 9)])
    ic.line([(7, 6), (25, 6)], 2.4, g, "gold")
    ic.ellipse(16, 6, 1.6, 1.4, j, "gem", center=(16, 6))
    ic.line([(8, 19), (12, 19)], 1.4, g, "gold"); ic.line([(20, 19), (24, 19)], 1.4, g, "gold")


def draw_boots(ic, pal):
    m, j = C(pal, "blade", "#a8c8ff"), C(pal, "gem", "#b37bff")
    for x0 in (3, 17):
        ic.poly([(x0 + 2, 6), (x0 + 9, 6), (x0 + 9, 20), (x0 + 12, 23), (x0 + 12, 27), (x0, 27), (x0, 22), (x0 + 2, 19)], m, "metal",
                axis=(0, 1), center=(x0 + 5, 16), glint=[(x0 + 3, 9)])
        ic.line([(x0 + 2, 8), (x0 + 9, 8)], 2, shade(hexc(m), 0.25), "metal")
        ic.ellipse(x0 + 6, 18, 1.2, 1.2, j, "gem", center=(x0 + 6, 18))


def draw_amulet(ic, pal):
    g, j = C(pal, "blade", "#ffd84a"), C(pal, "gem", "#ff3040")
    ic.arc(16, 8, 11, 20, 160, 1.2, "#c8c8d0", "metal")
    ic.poly([(16, 12), (23, 19), (16, 29), (9, 19)], g, "gold", center=(16, 20))
    ic.poly([(16, 15), (20.5, 19.5), (16, 26), (11.5, 19.5)], j, "gem", center=(16, 20), glint=[(14, 18)])


def draw_orb(ic, pal):
    j = C(pal, "gem", "#4a2a7a")
    ic.ellipse(16, 16, 11.5, 11.5, j, "gem", center=(12, 12), glint=[(11, 10), (12, 10), (11, 11)])
    ic.arc(16, 16, 8, 200, 260, 1.4, shade(hexc(j), 0.4), "flat", k=0.0)


def draw_heart(ic, pal):
    j = C(pal, "gem", "#3fd0c9")
    pts = []
    for i in range(60):
        t = i / 60 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((16 + x * 0.78, 15 + y * 0.78))
    ic.poly(pts, j, "gem", center=(11, 11), glint=[(9, 9), (10, 9)])
    ic.line([(16, 10), (16, 22)], 1.0, shade(hexc(j), -0.3), "flat", k=0.0)


def draw_fang(ic, pal):
    b, c = C(pal, "blade", "#f0ead8"), C(pal, "gem", "#8a5a30")
    ic.poly([(9, 5), (19, 5), (20, 12), (17, 21), (12, 29), (11, 20), (9, 12)], b, "metal", axis=(0, 1), center=(14, 14), glint=[(12, 8)])
    ic.line([(8, 6), (20, 6)], 3, c, "leather", axis=(1, 0))
    ic.arc(14, 4, 5, 190, 350, 1.2, "#8a7a60", "flat", k=0.0)


def draw_seed(ic, pal):
    b, l = C(pal, "blade", "#a87a40"), C(pal, "gem", "#60d040")
    ic.poly([(16, 9), (23, 15), (24, 22), (16, 29), (8, 22), (9, 15)], b, "wood", center=(13, 16))
    ic.poly([(16, 10), (12, 3), (7, 3), (10, 7)], l, "organic")
    ic.poly([(16, 10), (21, 2), (26, 4), (22, 8)], l, "organic", k=0.1)
    ic.line([(16, 12), (16, 25)], 1.0, shade(hexc(b), -0.35), "flat", k=0.0)


def draw_eye(ic, pal):
    w, i_ = C(pal, "blade", "#e8f0d8"), C(pal, "gem", "#80c030")
    ic.poly([(2, 16), (9, 9), (16, 7), (23, 9), (30, 16), (23, 23), (16, 25), (9, 23)], w, "organic", k=0.15)
    ic.ellipse(16, 16, 6.5, 6.5, i_, "gem", center=(14, 14))
    ic.ellipse(16, 16, 2.4, 3.6, "#101010", "flat", k=0.0)
    ic.pixels([(13, 13), (14, 13)], "#ffffff", "flat", k=0.0)
    for x in range(6, 27, 4): ic.pixels([(x, 11 - (x in (14, 18)))], "#b05050", "flat", k=0.0)


def draw_lantern(ic, pal):
    f, gl = C(pal, "blade", "#3a2244"), C(pal, "gem", "#ffa020")
    ic.arc(16, 6, 4, 180, 360, 1.4, "#8a8a90", "metal")
    ic.poly([(9, 7), (23, 7), (24, 10), (8, 10)], f, "metal", axis=(1, 0), center=(16, 8))
    ic.poly([(10, 10), (22, 10), (22, 25), (10, 25)], gl, "glow", center=(16, 17))
    ic.line([(16, 10), (16, 25)], 1.2, f, "metal"); ic.line([(10, 17), (22, 17)], 1.2, f, "metal")
    ic.poly([(8, 25), (24, 25), (23, 29), (9, 29)], f, "metal", axis=(1, 0), center=(16, 27))


def draw_crystal(ic, pal):
    j = C(pal, "gem", "#c88bff")
    ic.poly([(14, 3), (19, 7), (19, 26), (14, 29), (10, 26), (10, 7)], j, "crystal", k=0.05, glint=[(12, 7)])
    ic.poly([(22, 10), (26, 13), (26, 26), (22, 29), (19, 26), (19, 13)], shade(hexc(j), -0.1), "crystal")
    ic.poly([(7, 13), (10, 15), (10, 27), (7, 29), (4, 27), (4, 15)], shade(hexc(j), -0.18), "crystal")


def draw_scale(ic, pal):
    b = C(pal, "blade", "#ff6a2a")
    ic.poly([(16, 3), (25, 9), (27, 19), (22, 27), (16, 30), (10, 27), (5, 19), (7, 9)], b, "metal", axis=(0, 1), center=(16, 16),
            glint=[(12, 8)])
    for r in (6, 11):
        ic.arc(16, 30, 26 - r, 235, 305, 1.0, shade(hexc(b), -0.35), "flat", k=0.0)


def draw_ear(ic, pal):
    s, i_ = C(pal, "blade", "#6aa84f"), C(pal, "gem", "#d08080")
    ic.poly([(4, 4), (16, 10), (27, 18), (25, 27), (17, 28), (10, 20)], s, "organic", k=0.05)
    ic.poly([(9, 9), (17, 14), (22, 20), (20, 24), (14, 21)], i_, "organic", k=-0.1)


def draw_moss(ic, pal):
    g = C(pal, "blade", "#5a8a3a")
    ic.ellipse(16, 20, 12, 8, g, "organic")
    for (x, y, r) in ((10, 14, 5), (20, 13, 6), (15, 10, 4)):
        ic.ellipse(x, y, r, r, shade(hexc(g), 0.1), "organic")
    ic.pixels([(9, 12), (19, 10), (23, 17), (13, 20)], "#c8ff60", "flat", k=0.0)


DRAW = {"sword": draw_sword, "greatsword": draw_greatsword, "dagger": draw_dagger, "katana": draw_katana, "axe": draw_axe,
        "big_axe": draw_big_axe, "pickaxe": draw_pickaxe, "scythe": draw_scythe, "bow": draw_bow, "staff": draw_staff,
        "helmet": draw_helmet, "mask": draw_mask, "crown": draw_crown, "chestplate": draw_chestplate, "leggings": draw_leggings,
        "boots": draw_boots, "amulet": draw_amulet, "orb": draw_orb, "heart": draw_heart, "fang": draw_fang, "seed": draw_seed,
        "eye": draw_eye, "lantern": draw_lantern, "crystal": draw_crystal, "scale": draw_scale, "ear": draw_ear, "moss": draw_moss}


def render(shape, pal, path, seed=0):
    ic = Icon(seed)
    DRAW[shape](ic, pal)
    ic.render().save(path)


def egg(primary, secondary, path, seed=0):
    ic = Icon(seed)
    ic.ellipse(16, 17.5, 9.5, 12.5, primary, "organic", k=0.05)
    rnd = random.Random(seed)
    spots = set()
    for _ in range(7):
        cx, cy, r = rnd.uniform(9, 23), rnd.uniform(8, 27), rnd.uniform(1.2, 2.6)
        for y in range(32):
            for x in range(32):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r and ((x - 16) / 9.5) ** 2 + ((y - 17.5) / 12.5) ** 2 < 0.8:
                    spots.add((x, y))
    ic.pixels(spots, secondary, "organic", k=0.0)
    ic.render().save(path)
