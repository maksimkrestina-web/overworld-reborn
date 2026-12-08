"""Hand-designed worn-armour textures (64x32 humanoid / humanoid_leggings layers), one design per item.
Every face is painted as a plate: dark outline, lit top-left edge, shaded bottom-right edge, textured fill,
then each set adds its own motifs (stars, cracks, fur, bark, crystal facets, trims, gems)."""
import random
from PIL import Image
from sprites_hd import RAMPS, auto_ramp, hx

# box-UV faces of the humanoid layout: name -> (x, y, w, h)
HEAD = {"top": (8, 0, 8, 8), "bottom": (16, 0, 8, 8), "right": (0, 8, 8, 8), "front": (8, 8, 8, 8), "left": (16, 8, 8, 8), "back": (24, 8, 8, 8)}
BODY = {"top": (20, 16, 8, 4), "bottom": (28, 16, 8, 4), "right": (16, 20, 4, 12), "front": (20, 20, 8, 12), "left": (28, 20, 4, 12), "back": (32, 20, 8, 12)}
ARM = {"top": (44, 16, 4, 4), "bottom": (48, 16, 4, 4), "right": (40, 20, 4, 12), "front": (44, 20, 4, 12), "left": (48, 20, 4, 12), "back": (52, 20, 4, 12)}
LEG = {"top": (4, 16, 4, 4), "bottom": (8, 16, 4, 4), "right": (0, 20, 4, 12), "front": (4, 20, 4, 12), "left": (8, 20, 4, 12), "back": (12, 20, 4, 12)}
SIDES = ("right", "front", "left", "back")


class Painter:
    def __init__(self, ramp, trim, gem, seed, texture="plate"):
        self.img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
        self.r, self.t, self.g = ramp, trim, gem
        self.rng = random.Random(seed)
        self.texture = texture

    def px(self, x, y, c):
        if 0 <= x < 64 and 0 <= y < 32 and c is not None:
            self.img.putpixel((x, y), (tuple(c[:3]) + (255,)) if len(c) == 3 or c[3] else (0, 0, 0, 0))

    def clear(self, x, y):
        if 0 <= x < 64 and 0 <= y < 32:
            self.img.putpixel((x, y), (0, 0, 0, 0))

    def fill_tone(self, lx, ly, w, h):
        """Interior texture by material."""
        r = self.rng.random()
        if self.texture == "plate":
            return 2 if r > 0.12 else 3
        if self.texture == "crystal":
            return 3 if (lx + ly) % 4 == 0 else (2 if (lx - ly) % 5 else 1)
        if self.texture == "leather":
            return 2 if r > 0.25 else (1 if r < 0.1 else 3)
        if self.texture == "cloth":
            return 2 if (lx + ly * 2) % 5 else 1
        if self.texture == "fur":
            return 3 if (lx * 3 + ly) % 4 == 0 else (2 if r > 0.25 else 4)
        if self.texture == "bark":
            return 1 if lx % 3 == 0 else (2 if r > 0.3 else 3)
        if self.texture == "rock":
            return 1 if r < 0.2 else 2
        return 2

    def face(self, rect, rows=None, ramp=None, texture=None):
        """Paint a plate over a face; rows=(first,last) limits it to a horizontal band (for boots, bands)."""
        x0, y0, w, h = rect
        ramp = ramp or self.r
        old = self.texture
        if texture: self.texture = texture
        r0, r1 = rows if rows else (0, h - 1)
        for ly in range(r0, r1 + 1):
            for lx in range(w):
                edge_t, edge_l = ly == r0, lx == 0
                edge_b, edge_r = ly == r1, lx == w - 1
                if edge_b or (edge_r and w > 2):
                    t = 0 if edge_b else 1
                elif edge_t:
                    t = 4 if lx < w - 1 else 3
                elif edge_l:
                    t = 3
                else:
                    t = self.fill_tone(lx, ly, w, h)
                self.px(x0 + lx, y0 + ly, ramp[t])
        self.texture = old

    def band(self, rect, ly, ramp=None, studs=0):
        """Trim band across a face (gold rim, belt...)."""
        x0, y0, w, h = rect
        ramp = ramp or self.t
        for lx in range(w):
            self.px(x0 + lx, y0 + ly, ramp[3] if lx % 3 else ramp[2])
        if studs:
            for lx in range(1, w - 1, studs):
                self.px(x0 + lx, y0 + ly, ramp[4])

    def gem(self, x, y, big=False):
        g = self.g
        self.px(x, y, g[3]); self.px(x + 1, y, g[2])
        if big:
            self.px(x, y + 1, g[2]); self.px(x + 1, y + 1, g[1]); self.px(x, y - 1, self.t[1]); self.px(x + 1, y - 1, self.t[1])
            self.px(x - 1, y, self.t[2]); self.px(x + 2, y, self.t[2]); self.px(x - 1, y + 1, self.t[1]); self.px(x + 2, y + 1, self.t[1])
            self.px(x, y + 2, self.t[1]); self.px(x + 1, y + 2, self.t[1])
            self.px(x, y, g[4])

    def star(self, x, y, col):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            self.px(x + dx, y + dy, col if (dx, dy) != (0, 0) else (255, 255, 240))

    def save(self, path):
        self.img.save(path)


def ramp_of(spec):
    return RAMPS[spec] if spec in RAMPS else auto_ramp(spec)


# ================================================================ piece painters
def helmet(p, style):
    for n in ("top", "right", "left", "back"):
        p.face(HEAD[n])
    p.face(HEAD["front"])
    fx, fy, w, h = HEAD["front"]
    if style in ("helmet", "star_helm", "crystal_helm"):
        for ly in range(3, 8):                                   # open face
            for lx in range(1, 7):
                p.clear(fx + lx, fy + ly)
        for lx in range(8):
            p.px(fx + lx, fy + 2, p.t[3] if lx % 2 else p.t[2])     # brow rim
        p.gem(fx + 3, fy + 0)
        for n in ("right", "left"):
            x0, y0, _, _ = HEAD[n]
            for ly in range(5, 8):
                for lx in (3, 4, 5, 6):
                    p.clear(x0 + lx, y0 + ly)                     # jaw opening on the sides
            p.band(HEAD[n], 2)
        p.band(HEAD["back"], 2)
        if style == "star_helm":
            p.star(HEAD["top"][0] + 3, HEAD["top"][1] + 3, (255, 236, 140))
            p.star(HEAD["back"][0] + 4, HEAD["back"][1] + 5, (255, 236, 140))
        if style == "crystal_helm":
            for (x, y) in ((1, 1), (5, 0), (2, 5)):
                p.px(HEAD["top"][0] + x, HEAD["top"][1] + y, p.r[4]); p.px(HEAD["top"][0] + x + 1, HEAD["top"][1] + y + 1, p.r[3])
    elif style == "crown":                                       # only a band with spikes, the head stays visible
        for n in ("top", "front", "right", "left", "back"):
            x0, y0, w, h = HEAD[n]
            for ly in range(h):
                for lx in range(w):
                    p.clear(x0 + lx, y0 + ly)
        for n in SIDES:
            x0, y0, w, h = HEAD[n]
            for lx in range(w):
                p.px(x0 + lx, y0 + 2, p.r[2]); p.px(x0 + lx, y0 + 3, p.r[1])
                if lx % 2 == 0: p.px(x0 + lx, y0 + 1, p.r[3])
                if lx % 4 == 0: p.px(x0 + lx, y0 + 0, p.r[4])
        fx, fy = HEAD["front"][:2]
        p.gem(fx + 3, fy + 2); p.px(fx + 1, fy + 2, p.g[3]); p.px(fx + 6, fy + 2, p.g[3])
    elif style in ("mask_magma", "mask_jade"):
        fx, fy, w, h = HEAD["front"]
        for lx in (1, 2, 5, 6):
            p.px(fx + lx, fy + 3, (255, 200, 80) if style == "mask_magma" else (20, 20, 20))   # eye slits
        if style == "mask_magma":
            for n in ("front", "right", "left", "back", "top"):     # glowing cracks
                x0, y0, w, h = HEAD[n]
                x, y = x0 + p.rng.randint(1, w - 2), y0
                for _ in range(h + 2):
                    p.px(x, y, (255, 140, 30) if p.rng.random() < 0.7 else (255, 220, 90))
                    y += 1; x += p.rng.choice((-1, 0, 1)); x = max(x0, min(x0 + w - 1, x))
                    if y >= y0 + h: break
        else:
            for lx in range(1, 7): p.px(fx + lx, fy + 6, (180, 30, 40))   # red menpo grin
            for lx in (2, 4, 6): p.px(fx + lx - 1, fy + 7, (240, 240, 230))
            p.px(fx + 3, fy + 1, (180, 30, 40)); p.px(fx + 4, fy + 1, (180, 30, 40))
            p.band(HEAD["right"], 1); p.band(HEAD["left"], 1); p.band(HEAD["back"], 1)


def chest(p, style):
    for n in ("top", "front", "back", "right", "left"):
        p.face(BODY[n])
    for n in ("top", "front", "back", "right", "left"):
        p.face(ARM[n], rows=(0, 5) if n != "top" else None)       # pauldrons cover the upper arm
    fx, fy, w, h = BODY["front"]
    if style in ("plate", "star_plate", "crystal_plate", "bark"):
        p.band(BODY["front"], 0, studs=2)
        p.band(BODY["front"], 8, studs=3)
        p.band(BODY["back"], 8)
        for n in SIDES: p.band(BODY[n], 8)
        for ly in range(1, 8): p.px(fx + 3, fy + ly, p.r[1]); p.px(fx + 4, fy + ly, p.r[3])   # centre ridge
        p.gem(fx + 3, fy + 3, big=True)
        for n in ("right", "front", "left", "back"):
            p.band(ARM[n], 4)
        if style == "star_plate":
            for (x, y) in ((1, 2), (6, 6), (2, 10), (6, 1)):
                p.star(fx + x, fy + y, (255, 236, 140))
            bx, by = BODY["back"][:2]
            for (x, y) in ((2, 3), (5, 6), (3, 10)):
                p.star(bx + x, by + y, (255, 236, 140))
        if style == "crystal_plate":
            for n in ("front", "back"):
                x0, y0 = BODY[n][:2]
                for (x, y) in ((1, 1), (6, 2), (1, 9), (6, 10)):
                    p.px(x0 + x, y0 + y, p.r[4]); p.px(x0 + x + 1, y0 + y + 1, p.r[3]); p.px(x0 + x, y0 + y + 1, p.r[1])
            for n in ("right", "left", "front", "back"):
                x0, y0 = ARM[n][:2]
                p.px(x0 + 1, y0 + 1, p.r[4]); p.px(x0 + 2, y0 + 0, (255, 255, 255))
        if style == "bark":
            for n in ("front", "back", "right", "left"):
                x0, y0, w2, h2 = BODY[n]
                for _ in range(5):
                    x, y = x0 + p.rng.randint(0, w2 - 1), y0 + p.rng.randint(1, h2 - 2)
                    p.px(x, y, (88, 150, 60)); p.px(x, y + 1, (60, 118, 44))      # moss patches
            for n in ("front", "back", "right", "left"):
                x0, y0 = ARM[n][:2]
                p.px(x0 + 1, y0 + 1, (110, 180, 70)); p.px(x0 + 2, y0 + 1, (80, 150, 56))   # leaf buds
    elif style == "apron":
        for n in ("back", "right", "left", "top"):                   # only straps behind
            x0, y0, w2, h2 = BODY[n]
            for ly in range(h2):
                for lx in range(w2):
                    p.clear(x0 + lx, y0 + ly)
        bx, by = BODY["back"][:2]
        for ly in range(12):
            p.px(bx + 1, by + ly, p.r[1]); p.px(bx + 6, by + ly, p.r[1])
        for lx in range(8): p.px(bx + lx, by + 8, p.r[2])
        for ly in range(1, 6): p.clear(fx + 0, fy + ly); p.clear(fx + 7, fy + ly)   # bib shape
        p.band(BODY["front"], 8, ramp=RAMPS["steel"])
        for (x, y) in ((2, 9), (5, 9), (2, 10), (5, 10)): p.px(fx + x, fy + y, RAMPS["steel"][1])   # pocket
        p.px(fx + 1, fy + 0, RAMPS["steel"][4]); p.px(fx + 6, fy + 0, RAMPS["steel"][4])          # rivets
        for n in ("top", "front", "back", "right", "left"):          # no sleeves
            x0, y0, w2, h2 = ARM[n]
            for ly in range(h2):
                for lx in range(w2):
                    p.clear(x0 + lx, y0 + ly)
    elif style == "cloak":
        for ly in range(1, 12):                                     # open front
            for lx in range(2, 6):
                p.clear(fx + lx, fy + ly)
        fur = RAMPS["white"]
        for n in SIDES:
            x0, y0, w2, h2 = BODY[n]
            for lx in range(w2):
                p.px(x0 + lx, y0 + 0, fur[3] if lx % 2 else fur[4]); p.px(x0 + lx, y0 + 1, fur[2] if lx % 3 else fur[3])
            for lx in range(0, w2, 2): p.clear(x0 + lx, y0 + h2 - 1)                 # tattered hem
        for n in ("top", "front", "back", "right", "left"):
            x0, y0, w2, h2 = ARM[n]
            for lx in range(w2): p.px(x0 + lx, y0 + 0, fur[3])
        p.gem(fx + 3, fy + 0)


def leggings(p, style):
    for n in ("front", "back", "right", "left"):
        p.face(BODY[n], rows=(7, 11))                                  # waist part on the body
    for n in ("top", "front", "back", "right", "left"):
        p.face(LEG[n], rows=(0, 9) if n != "top" else None)
    for n in SIDES:
        p.band(BODY[n], 7, studs=3)
    fx, fy = BODY["front"][:2]
    p.gem(fx + 3, fy + 7)
    for n in SIDES:
        p.band(LEG[n], 6)
    if style == "wraps":
        for n in SIDES:
            x0, y0 = LEG[n][:2]
            for ly in range(1, 9, 3):
                for lx in range(4): p.px(x0 + lx, y0 + ly, (210, 120, 50) if (lx + ly) % 2 else (240, 170, 80))
    if style == "crystal":
        for n in ("front", "back"):
            x0, y0 = LEG[n][:2]
            p.px(x0 + 1, y0 + 2, p.r[4]); p.px(x0 + 2, y0 + 3, p.r[3])


def boots(p, style):
    for n in SIDES:
        p.face(LEG[n], rows=(7, 11))
    p.face(LEG["bottom"])
    for n in SIDES:
        p.band(LEG[n], 7)
    if style == "winged":
        for n in ("right", "left"):
            x0, y0 = LEG[n][:2]
            for (x, y, c) in ((0, 6, 4), (1, 5, 4), (2, 6, 3), (0, 5, 3), (3, 7, 3)):
                p.px(x0 + x, y0 + y, RAMPS["white"][c])                 # little wings at the ankles
    if style == "fur":
        for n in SIDES:
            x0, y0 = LEG[n][:2]
            for lx in range(4):
                p.px(x0 + lx, y0 + 6, RAMPS["white"][4] if lx % 2 else RAMPS["white"][3])
            p.px(x0 + 1, y0 + 9, p.g[3])                                   # ice stud
    if style == "laced":
        x0, y0 = LEG["front"][:2]
        for ly in (8, 9, 10):
            p.px(x0 + 1, y0 + ly, (230, 210, 170)); p.px(x0 + 2, y0 + ly, (230, 210, 170) if ly % 2 else p.r[1])
    if style == "crystal":
        for n in ("right", "left"):
            x0, y0 = LEG[n][:2]
            p.px(x0 + 1, y0 + 8, p.r[4]); p.px(x0 + 2, y0 + 9, p.r[3])


DESIGNS = {
    # id: (ramp, trim, gem, texture, painter, style)
    "constellation_helm": ("night", "gold", "#ffe880", "plate", helmet, "star_helm"),
    "polar_night_chestplate": ("night", "gold", "#a8d8ff", "plate", chest, "star_plate"),
    "falling_star_boots": ("night", "gold", "#ffe880", "plate", boots, "winged"),
    "forgotten_king_crown": ("gold", "gold", "#e02a40", "plate", helmet, "crown"),
    "smith_apron": ("leather_brown", "steel", "#ffb030", "leather", chest, "apron"),
    "volcano_helm": ("magma", "steel", "#ffb030", "rock", helmet, "mask_magma"),
    "beastfolk_cloak": ("leather_green", "leather_brown", "#d8b060", "cloth", chest, "cloak"),
    "tracker_boots": ("leather_brown", "leather_brown", "#d8b060", "leather", boots, "laced"),
    "elder_bark_chestplate": ("wood", "leather_green", "#60d040", "bark", chest, "bark"),
    "yeti_fur_boots": ("white", "white", "#40c0ff", "fur", boots, "fur"),
    "sandstrider_leggings": ("sand", "leather_brown", "#ff4020", "cloth", leggings, "wraps"),
    "ronin_mask": ("jade", "gold", "#e02a40", "plate", helmet, "mask_jade"),
    "colossus_helmet": ("amethyst", "gold", "#ff80ff", "crystal", helmet, "crystal_helm"),
    "colossus_chestplate": ("amethyst", "gold", "#ff80ff", "crystal", chest, "crystal_plate"),
    "colossus_leggings": ("amethyst", "gold", "#ff80ff", "crystal", leggings, "crystal"),
    "colossus_boots": ("amethyst", "gold", "#ff80ff", "crystal", boots, "crystal"),
}


def paint(item_id, path):
    if item_id not in DESIGNS: return False
    ramp, trim, gem, tex, fn, style = DESIGNS[item_id]
    p = Painter(ramp_of(ramp), ramp_of(trim), ramp_of(gem), sum(map(ord, item_id)), tex)
    fn(p, style)
    p.save(path)
    return True


if __name__ == "__main__":
    import sys
    out = Image.new("RGBA", (64 * 4 * 4, 32 * 4 * 4), (40, 42, 52, 255))
    for i, iid in enumerate(DESIGNS):
        paint(iid, "/tmp/_a.png")
        out.alpha_composite(Image.open("/tmp/_a.png").resize((256, 128), Image.NEAREST), ((i % 4) * 256, (i // 4) * 128))
    out.save(sys.argv[1] if len(sys.argv) > 1 else "/tmp/armor_sheet.png")
