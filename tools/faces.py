"""Expressive faces painted on the front of head cubes. Returns (x, y, colour, glows) pixels."""
from models import shade, hexc


def paint(kind, w, h, eye, base):
    E = hexc(eye)
    out = []

    def put(x, y, col, glow=False):
        if 0 <= x < w and 0 <= y < h:
            out.append((int(x), int(y), tuple(int(c) for c in col[:3]), glow))

    cx = w // 2
    dark = shade(base, -0.55)
    if kind in ("x_human", "x_human_scar"):
        ey = max(2, int(h * 0.42))
        for sx in (cx - 3, cx + 1):
            put(sx - 1 + 1, ey - 1, shade(base, -0.4)); put(sx + 1, ey - 1, shade(base, -0.4))    # brows
            put(sx, ey, (240, 236, 228)); put(sx + 1, ey, E)                                  # sclera + iris
            put(sx + 1, ey + 1, shade(E, -0.4))
        put(cx - 1, ey + 2, shade(base, -0.15)); put(cx, ey + 2, shade(base, -0.22))           # nose
        for x in range(cx - 2, cx + 2): put(x, ey + 4, shade(base, -0.45))                     # mouth
        put(cx - 3, ey + 2, shade(base, 0.12) if False else (214, 140, 130))                   # cheeks
        put(cx + 2, ey + 2, (214, 140, 130))
        if kind == "x_human_scar":
            for i in range(4): put(cx + 2 + (i % 2), ey - 2 + i, (150, 70, 70))
    elif kind == "x_goblin":
        ey = max(1, int(h * 0.35))
        for sx in (cx - 3, cx + 1):
            put(sx, ey - 1, dark); put(sx + 1, ey - 1, dark)
            put(sx, ey, E, True); put(sx + 1, ey, E, True); put(sx, ey + 1, shade(E, -0.3), True); put(sx + 1, ey + 1, (20, 16, 10))
        for x in range(cx - 3, cx + 3): put(x, ey + 4, (40, 20, 20))
        for x in (cx - 2, cx, cx + 2): put(x, ey + 4, (236, 228, 200))                         # teeth
        put(cx - 3, ey + 3, (40, 20, 20)); put(cx + 2, ey + 3, (40, 20, 20))
        put(cx + 3, ey + 2, shade(base, -0.25)); put(cx - 4, ey + 1, shade(base, 0.2))        # wart / shine
    elif kind == "x_brute":
        ey = max(2, int(h * 0.38))
        for x in range(1, w - 1): put(x, ey - 1, shade(base, -0.4))                           # heavy brow
        for sx in (cx - 3, cx + 2):
            put(sx, ey, E, True); put(sx + 1, ey, shade(E, 0.3), True)
        put(cx - 1, ey + 2, shade(base, -0.3)); put(cx, ey + 2, shade(base, -0.3))
        for x in range(cx - 3, cx + 3): put(x, ey + 4, (30, 20, 24))
        put(cx - 3, ey + 3, (240, 236, 220)); put(cx + 2, ey + 3, (240, 236, 220))           # tusks up
        put(cx - 3, ey + 2, (240, 236, 220)); put(cx + 2, ey + 2, (240, 236, 220))
    elif kind == "x_insect":
        ey = max(1, int(h * 0.3))
        for sx in (1, w - 4):
            for dx in range(3):
                for dy in range(3):
                    put(sx + dx, ey + dy, shade(E, -0.25 + 0.12 * (2 - dy)), True)
            put(sx, ey, (255, 255, 255), True)
        put(cx - 1, h - 2, dark); put(cx, h - 2, dark)
    elif kind == "x_reptile":
        ey = max(1, int(h * 0.3))
        for sx in (0, w - 2):
            put(sx, ey, E, True); put(sx + 1, ey, E, True); put(sx + (1 if sx == 0 else 0), ey, (20, 10, 6))
        put(cx - 1, 1, dark); put(cx + 1, 1, dark)                                             # nostrils
        for x in range(1, w - 1): put(x, h - 2, shade(base, -0.45))
    elif kind == "x_pumpkin":
        G = hexc(eye)
        ey = max(1, int(h * 0.3))
        for sx in (cx - 4, cx + 1):
            put(sx + 1, ey, G, True); put(sx, ey + 1, G, True); put(sx + 1, ey + 1, G, True); put(sx + 2, ey + 1, G, True)
        put(cx - 1, ey + 3, G, True); put(cx, ey + 3, G, True)
        for i, x in enumerate(range(cx - 4, cx + 4)):
            put(x, ey + 5 + (i % 2), G, True)
        for x in range(cx - 3, cx + 3): put(x, ey + 5, G, True)
    elif kind == "x_hollow":
        ey = max(2, int(h * 0.35))
        for sx in (cx - 3, cx + 1):
            put(sx, ey, (10, 14, 8)); put(sx + 1, ey, (10, 14, 8)); put(sx, ey + 1, (10, 14, 8))
            put(sx + 1, ey + 1, E, True)
        for y in range(ey + 3, min(h, ey + 7)): put(cx - 1, y, (10, 14, 8)); put(cx, y, (10, 14, 8))
        put(cx - 2, ey + 6, shade(base, 0.2)); put(cx + 1, ey + 7, shade(base, 0.2))           # drips
    elif kind == "x_animal":
        ey = max(1, int(h * 0.35))
        for sx in (1, w - 3):
            put(sx, ey, (24, 18, 16)); put(sx + 1, ey, (24, 18, 16)); put(sx, ey + 1, (24, 18, 16)); put(sx + 1, ey + 1, (24, 18, 16))
            put(sx + 1, ey, (250, 250, 250))                                                     # shine
        put(sx - 1 + 0, ey - 1, shade(base, 0.25))
    elif kind == "x_vanilla":
        # vanilla-animal eyes: white outside, pupil inside, symmetric about the centre
        ey = max(1, int(round(h * 0.3)))
        gap = 1 if w <= 5 else 2
        lx = max(0, cx - gap - 2)
        rx = w - lx - 2
        put(lx, ey, (240, 240, 236)); put(lx + 1, ey, E)
        put(rx, ey, E); put(rx + 1, ey, (240, 240, 236))
    elif kind == "x_snout":
        put(cx - 1, 0, (30, 22, 20)); put(cx, 0, (30, 22, 20))
        if h > 2: put(cx - 1, h - 1, shade(base, -0.4)); put(cx, h - 1, shade(base, -0.4))
    return out
