"""Paints worn-armor textures (64x32 humanoid / humanoid_leggings layers) for each armor item."""
import random
from PIL import Image
from models import shade, hexc, Noise


def box(u, v, w, h, d):
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


HEAD = box(0, 0, 8, 8, 8)
BODY = box(16, 16, 8, 12, 4)
ARM = box(40, 16, 4, 12, 4)
LEG = box(0, 16, 4, 12, 4)


class Painter:
    def __init__(self, main, trim, gem, mat, seed):
        self.img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
        self.main, self.trim, self.gem, self.mat = hexc(main), hexc(trim), hexc(gem), mat
        self.rnd = random.Random(seed)
        self.n = Noise(self.rnd, 64, 32, 2)

    def px(self, x, y, col):
        self.img.putpixel((x, y), col + (255,))

    def region(self, faces, which, rows=None, cols=None, color=None, k0=0.0, rim=True):
        """paint faces (subset `which`) limited to row range / column predicate"""
        for name in which:
            u, v, w, h = faces[name]
            r0, r1 = rows if rows and name not in ("top", "bottom") else (0, h)
            for y in range(r0, r1):
                for x in range(w):
                    if cols and not cols(name, x, y, w, h): continue
                    base = color or self.main
                    k = k0 + (self.n(u + x, v + y) - 0.5) * (0.22 if self.mat in ("fur", "cloth", "bark") else 0.12)
                    if name not in ("top", "bottom"):
                        k += 0.12 - 0.24 * ((y - r0) / max(1, r1 - r0 - 1))
                    if self.mat == "metal":
                        if (x + y) % 7 == 3: k += 0.10
                    elif self.mat == "fur":
                        if (x + y // 2) % 3 == 0: k += 0.12
                    elif self.mat == "bark":
                        if x % 3 == 0: k -= 0.22
                    elif self.mat == "cloth":
                        if (x + y) % 2: k -= 0.05
                    col = shade(base, k)
                    edge_y = name not in ("top", "bottom") and (y == r0 or y == r1 - 1)
                    if rim and edge_y:
                        col = shade(self.trim, 0.1 if y == r0 else -0.15)
                    self.px(u + x, v + y, col)

    def dot(self, faces, name, x, y, col=None, k=0.0):
        u, v, w, h = faces[name]
        self.px(u + x, v + y, shade(col or self.gem, k))


def helmet(p, style):
    if style == "crown":
        p.region(HEAD, ("front", "back", "left", "right"), rows=(0, 3), color=p.main, k0=0.1)
        for f in ("front", "back", "left", "right"):
            u, v, w, h = HEAD[f]
            for x in range(0, w, 2):
                p.px(u + x, v, shade(p.main, 0.3))
        p.dot(HEAD, "front", 3, 1); p.dot(HEAD, "front", 4, 1, k=0.25)
        p.dot(HEAD, "left", 3, 1, p.gem); p.dot(HEAD, "right", 4, 1, p.gem)
        return
    p.region(HEAD, ("top",), rim=False, k0=0.1)
    p.region(HEAD, ("back", "left", "right"), rows=(0, 8))
    if style == "mask":
        p.region(HEAD, ("front",), rows=(0, 8), rim=False)
        u, v, w, h = HEAD["front"]
        for x in (1, 2, 5, 6):
            p.px(u + x, v + 3, (16, 14, 18))
        p.px(u + 2, v + 3, shade(p.gem, 0.2)); p.px(u + 5, v + 3, shade(p.gem, 0.2))
        for x in range(2, 6): p.px(u + x, v + 6, shade(p.main, -0.35))
    else:
        p.region(HEAD, ("front",), rows=(0, 3))
        p.region(HEAD, ("front",), rows=(3, 8), cols=lambda n, x, y, w, h: x in (0, 7) or (x in (3, 4) and y < 6), rim=False)
        p.dot(HEAD, "front", 3, 1); p.dot(HEAD, "front", 4, 1, k=0.2)
    for f in ("left", "right"):
        p.dot(HEAD, f, 4, 3, k=0.1)


def chest(p, style):
    if style == "apron":
        p.region(BODY, ("front",), rows=(2, 12))
        p.region(BODY, ("back",), rows=(0, 2), cols=lambda n, x, y, w, h: x in (1, 2, 5, 6), rim=False)
        p.region(BODY, ("left", "right"), rows=(7, 9), rim=False, color=p.trim)
        u, v, w, h = BODY["front"]
        for x in range(2, 6): p.px(u + x, v + 7, shade(p.trim, -0.1))
        p.dot(BODY, "front", 3, 5); p.dot(BODY, "front", 4, 5)
        return
    p.region(BODY, ("front", "back", "left", "right"), rows=(0, 12))
    p.region(BODY, ("top", "bottom"), rim=False, k0=0.05)
    p.region(ARM, ("front", "back", "left", "right"), rows=(0, 5 if style != "cloak" else 9))
    p.region(ARM, ("top",), rim=False, k0=0.1)
    u, v, w, h = BODY["front"]
    if style == "cloak":
        for y in range(0, 12):
            p.px(u + 3, v + y, shade(p.main, -0.25)); p.px(u + 4, v + y, shade(p.main, -0.25))
        p.px(u + 3, v + 1, shade(p.gem, 0.1)); p.px(u + 4, v + 1, shade(p.gem, 0.1))
    else:
        for y in range(2, 10):
            p.px(u + 3, v + y, shade(p.trim, 0.05)); p.px(u + 4, v + y, shade(p.trim, -0.1))
        for x in range(1, 7): p.px(u + x, v + 8, shade(p.trim, -0.05))
        p.px(u + 3, v + 4, shade(p.gem, 0.25)); p.px(u + 4, v + 4, shade(p.gem, 0.0))
        p.px(u + 3, v + 5, shade(p.gem, -0.1)); p.px(u + 4, v + 5, shade(p.gem, -0.25))
    au, av, aw, ah = ARM["left"]
    p.px(au + 1, av + 2, shade(p.gem, 0.1)); p.px(au + 2, av + 2, shade(p.gem, -0.1))


def leggings(p, style):
    p.region(BODY, ("front", "back", "left", "right"), rows=(8, 12))
    p.region(LEG, ("front", "back", "left", "right"), rows=(0, 9))
    p.region(LEG, ("top",), rim=False)
    u, v, w, h = BODY["front"]
    p.px(u + 3, v + 9, shade(p.gem, 0.2)); p.px(u + 4, v + 9, shade(p.gem, -0.1))
    lu, lv, lw, lh = LEG["front"]
    for x in range(lw): p.px(lu + x, lv + 4, shade(p.trim, 0.0))


def boots(p, style):
    p.region(LEG, ("front", "back", "left", "right"), rows=(7, 12))
    p.region(LEG, ("bottom",), rim=False, k0=-0.25)
    lu, lv, lw, lh = LEG["front"]
    p.px(lu + 1, lv + 8, shade(p.gem, 0.15)); p.px(lu + 2, lv + 8, shade(p.gem, -0.05))
    if style == "fur":
        for f in ("front", "back", "left", "right"):
            u, v, w, h = LEG[f]
            for x in range(w): p.px(u + x, v + 7, shade(p.main, 0.35))


def paint_armor(piece, main, trim, gem, mat, style, seed):
    p = Painter(main, trim, gem, mat, seed)
    {"HELMET": helmet, "CHESTPLATE": chest, "LEGGINGS": leggings, "BOOTS": boots}[piece](p, style)
    return p.img
