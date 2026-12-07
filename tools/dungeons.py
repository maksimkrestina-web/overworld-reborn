# ================================================================ DUNGEONS v5 — fully rebuilt multi-room dungeons
# Executed inside the worldgen namespace (Tpl, st, AIR, stairs, slab, wallb, lantern, chest, barrel, vault, trial_spawner ...).
DUNGEON_TPL = {}


class DG(Tpl):
    """Template with bounds-safe primitives; a block may be a state, (state, nbt) or a palette callable."""

    def __init__(self, sx, sy, sz, seed):
        super().__init__(sx, sy, sz)
        self.rng = random.Random(seed)

    def inb(self, x, y, z):
        return 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]

    def p(self, x, y, z, b, nbt=None, only_empty=False):
        if not self.inb(x, y, z): return
        if only_empty and (x, y, z) in self.blocks: return
        if callable(b): b = b(self.rng)
        if isinstance(b, tuple): b, nbt = b
        self.blocks[(x, y, z)] = (b, nbt)

    def box(self, x0, y0, z0, x1, y1, z1, b, only_empty=False):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.p(x, y, z, b, only_empty=only_empty)

    def room(self, x0, y0, z0, x1, y1, z1, wall, floor=None, ceil=None):
        """Closed shell: floor at y0, ceiling at y1, walls on the rim, air inside."""
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                rim = x in (x0, x1) or z in (z0, z1)
                self.p(x, y0, z, floor or wall)
                self.p(x, y1, z, ceil or wall)
                for y in range(y0 + 1, y1):
                    self.p(x, y, z, wall if rim else AIR)

    def air(self, x0, y0, z0, x1, y1, z1):
        self.box(x0, y0, z0, x1, y1, z1, AIR)

    def n(self, x, y, z):
        b = self.blocks.get((x, y, z))
        return b[0]["Name"].split(":")[1] if b else None

    def is_air(self, x, y, z):
        return self.n(x, y, z) == "air"


def P(*opts):
    """Weighted palette: P(("stone_bricks", 6), ("mossy_stone_bricks", 2), (state, 1) ...)."""
    states = [(st(o) if isinstance(o, str) else o, w) for o, w in opts]
    total = sum(w for _, w in states)

    def pick(rng):
        r = rng.random() * total
        for s_, w in states:
            r -= w
            if r <= 0: return s_
        return states[-1][0]
    return pick


def line3(a, b):
    """Integer points on a 3D segment."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))) + 1
    return [(int(round(x0 + (x1 - x0) * i / max(1, n - 1))), int(round(y0 + (y1 - y0) * i / max(1, n - 1))),
             int(round(z0 + (z1 - z0) * i / max(1, n - 1)))) for i in range(n)]


RING8 = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]


def spiral_down(t, cx, cz, y_top, y_bot, step_mat, column, wall=None):
    """5x5 shaft: wall rim (optional), 3x3 stair ring around a central column, from y_top down to y_bot."""
    for y in range(y_bot - 1, y_top + 1):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if max(abs(dx), abs(dz)) == 2:
                    if wall is not None: t.p(cx + dx, y, cz + dz, wall)
                elif (dx, dz) == (0, 0): t.p(cx, y, cz, column)
                else: t.p(cx + dx, y, cz + dz, AIR)
    for k in range(y_top - y_bot + 1):
        y = y_top - k
        px, pz = RING8[k % 8]; nx, nz = RING8[(k - 1) % 8]
        t.p(cx + px, y, cz + pz, stairs(step_mat, VDIR[(nx - px, nz - pz)]))
    for dx, dz in RING8:                                  # headroom over the top
        for y in range(y_top + 1, y_top + 4): t.p(cx + dx, y, cz + dz, AIR)


def candle(n=None, lit=True, rng=None):
    n = n or (rng.randint(1, 4) if rng else 2)
    return st("candle", candles=str(n), lit=str(lit).lower(), waterlogged="false")


def skull(rot, wither=False):
    return st("wither_skeleton_skull" if wither else "skeleton_skull", rotation=str(rot), powered="false")


def wskull(facing):
    return st("skeleton_wall_skull", facing=facing, powered="false")


def chain(): return st("iron_chain", axis="y", waterlogged="false")


def hang(t, x, y_ceil, z, length, end):
    """Chain from the ceiling down `length` blocks with `end` at the bottom."""
    for k in range(1, length):
        t.p(x, y_ceil - k, z, chain())
    t.p(x, y_ceil - length, z, end)


def foundation(t, cells, y_floor, depth, mat):
    for (x, z) in cells:
        for y in range(y_floor - depth, y_floor):
            t.p(x, y, z, mat, only_empty=True)


# ================================================================ 1. STAR OBSERVATORY (tower + courtyard + underground planetarium)
def build_observatory():
    U = 12; W = 45; C = 22; Hh = U + 36
    t = DG(W, Hh, W, 4401)
    rng = t.rng
    SB = P(("stone_bricks", 7), ("mossy_stone_bricks", 2), ("cracked_stone_bricks", 2))
    PAVE = P(("stone_bricks", 5), ("mossy_stone_bricks", 3), ("cobblestone", 1), ("moss_block", 2), ("gravel", 1), ("andesite", 1))
    DS = P(("deepslate_tiles", 6), ("deepslate_bricks", 3), ("cracked_deepslate_tiles", 1))
    G0 = U
    cells = []
    # ---- courtyard
    for x in range(W):
        for z in range(W):
            d = math.hypot(x - C, z - C); th = math.atan2(z - C, x - C)
            if d > 20.5: continue
            cells.append((x, z))
            if d <= 7.5: f = st("polished_andesite") if d > 6.4 else st("deepslate_tiles")
            elif d <= 9: f = st("polished_deepslate")
            elif z > C and abs(x - C) <= 1: f = st("polished_andesite")             # path to the gate
            else: f = PAVE
            t.p(x, G0, z, f)
            for y in range(G0 + 1, G0 + 7): t.p(x, y, z, AIR)
            if 19.5 < d <= 20.5:                                                   # ruined outer wall
                gate = z > C and abs(x - C) <= 2
                if gate: continue
                h = 2 + int(2.2 * (1 + math.sin(th * 5 + 1.3)) + rng.random())
                for y in range(G0 + 1, G0 + 1 + h): t.p(x, y, z, SB)
                if h >= 3: t.p(x, G0 + 1 + h, z, wallb("stone_brick_wall"))
    foundation(t, cells, G0, 4, P(("stone", 4), ("cobblestone", 2), ("dirt", 1)))
    # gatehouse
    gz = C + 20
    for gx in (C - 3, C + 3):
        for dz in (-1, 0, 1):
            for y in range(G0 + 1, G0 + 8): t.p(gx, y, gz + dz, st("chiseled_stone_bricks") if y in (G0 + 1, G0 + 7) else SB)
    for gx in range(C - 3, C + 4):
        for dz in (-1, 0, 1): t.p(gx, G0 + 8, gz + dz, slab("stone_brick"))
    for gx in range(C - 2, C + 3):
        t.p(gx, G0 + 7, gz, stairs("stone_brick", "east" if gx < C else "west", "top") if gx != C else st("chiseled_stone_bricks"))
    t.p(C - 2, G0 + 6, gz, st("iron_bars")); t.p(C + 2, G0 + 6, gz, st("iron_bars")); t.p(C + 1, G0 + 6, gz, st("iron_bars"))
    t.p(C, G0 + 6, gz - 1, lantern(True))
    # reflecting pool (west) and sundial (east)
    for x in range(C - 15, C - 9):
        for z in range(C - 3, C + 4):
            rim = x in (C - 15, C - 10) or z in (C - 3, C + 3)
            t.p(x, G0, z, st("polished_andesite") if rim else st("water", level="0"))
            if not rim: t.p(x, G0 - 1, z, st("mossy_cobblestone"))
            if rim and (x + z) % 3 == 0: t.p(x, G0 + 1, z, slab("stone_brick"))
    t.p(C - 12, G0 - 1, C, st("sea_lantern")); t.p(C - 13, G0, C, st("lily_pad")) if False else None
    sx_, sz_ = C + 12, C - 9
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if dx * dx + dz * dz <= 5: t.p(sx_ + dx, G0, sz_ + dz, st("smooth_quartz") if (dx + dz) % 2 else st("chiseled_quartz_block"))
    t.p(sx_, G0 + 1, sz_, wallb("andesite_wall")); t.p(sx_, G0 + 2, sz_, st("lightning_rod", facing="up", powered="false", waterlogged="false"))
    # broken colonnade along the path + lantern posts
    for k, z in enumerate(range(C + 10, C + 19, 3)):
        for xx in (C - 3, C + 3):
            h = 2 + (k + (xx > C)) % 3
            for y in range(G0 + 1, G0 + 1 + h): t.p(xx, y, z, st("quartz_pillar", axis="y") if y < G0 + h else st("chiseled_quartz_block"))
            if h == 4: t.p(xx, G0 + 5, z, slab("smooth_quartz"))
    for a in range(0, 360, 45):
        rad = math.radians(a + 22.5)
        x, z = C + int(round(15 * math.cos(rad))), C + int(round(15 * math.sin(rad)))
        if z > C + 10 and abs(x - C) < 5: continue
        if abs(x - (C + 14)) <= 3 and abs(z - (C + 4)) <= 3: continue
        t.p(x, G0 + 1, z, wallb("stone_brick_wall")); t.p(x, G0 + 2, z, wallb("stone_brick_wall")); t.p(x, G0 + 3, z, lantern(False))
    for _ in range(40):                                                              # overgrowth
        x, z = rng.randint(2, W - 3), rng.randint(2, W - 3)
        if 9.5 < math.hypot(x - C, z - C) < 19 and t.n(x, G0, z) in ("moss_block", "stone_bricks", "mossy_stone_bricks", "cobblestone"):
            t.p(x, G0 + 1, z, rng.choice([st("moss_carpet"), st("short_grass"), st("fern"), st("moss_carpet")]))
    # ---- tower (4 floors + dome)
    TOP = G0 + 18
    for x in range(C - 8, C + 9):
        for z in range(C - 8, C + 9):
            d = math.hypot(x - C, z - C)
            for y in range(G0 + 1, TOP + 1):
                if 5.2 < d <= 6.4:
                    band = (y - G0) % 6 == 0
                    t.p(x, y, z, st("chiseled_stone_bricks") if band else SB)
                elif d <= 5.2: t.p(x, y, z, AIR)
            if d <= 5.2:
                for fy in (G0 + 6, G0 + 12, TOP):
                    t.p(x, fy, z, st("spruce_planks") if fy != TOP else (st("polished_deepslate") if d > 3.5 else st("deepslate_tiles")))
            if 6.4 < d <= 7.4: t.p(x, TOP, z, stairs("stone_brick", OPP[outward(x - C, z - C)], "top"))
            for y in range(TOP + 1, TOP + 10):                                            # copper dome
                r = math.sqrt((x - C) ** 2 + (z - C) ** 2 + ((y - TOP) * 1.15) ** 2)
                if 5.3 < r <= 6.4:
                    t.p(x, y, z, st("glass") if y <= TOP + 2 and (x + z) % 2 else st("waxed_oxidized_cut_copper") if y > TOP + 5 else st("waxed_weathered_cut_copper"))
                elif r <= 5.3: t.p(x, y, z, AIR)
    for a in range(0, 360, 45):                                                         # buttresses
        rad = math.radians(a + 22.5)
        bx, bz = C + int(round(7 * math.cos(rad))), C + int(round(7 * math.sin(rad)))
        f_ = outward(bx - C, bz - C)
        for y in range(G0 + 1, G0 + 11): t.p(bx, y, bz, SB)
        t.p(bx, G0 + 11, bz, stairs("stone_brick", OPP[f_]))
        ox, oz = bx + DIRV[f_][0], bz + DIRV[f_][1]
        for y in range(G0 + 1, G0 + 6): t.p(ox, y, oz, SB)
        t.p(ox, G0 + 6, oz, stairs("stone_brick", OPP[f_]))
    for fy in (G0, G0 + 6, G0 + 12):                                                    # windows on each floor
        for (dx, dz) in ((0, -6), (6, 0), (-6, 0), (0, 6)):
            if fy == G0 and dz == 6: continue
            for y in (fy + 2, fy + 3):
                t.p(C + dx, y, C + dz, st("glass_pane"))
                if dx: t.p(C + dx, y, C + 1, st("glass_pane")) if False else None
    for y in range(G0 + 1, G0 + 4):                                                     # door
        for x in (C - 1, C, C + 1): t.p(x, y, C + 5, AIR); t.p(x, y, C + 6, AIR)
    t.p(C, G0 + 4, C + 6, st("chiseled_stone_bricks"))
    t.p(C - 1, G0 + 4, C + 6, stairs("stone_brick", "east", "top")); t.p(C + 1, G0 + 4, C + 6, stairs("stone_brick", "west", "top"))
    # spiral around the central column, through every floor up to the dome
    for y in range(G0 + 1, TOP + 1):
        t.p(C, y, C, st("polished_andesite") if y % 6 else st("chiseled_stone_bricks"))
        for dx, dz in RING8: t.p(C + dx, y, C + dz, AIR)
    for k in range(TOP - G0):
        y = G0 + 1 + k; px, pz = RING8[k % 8]; nx, nz = RING8[(k + 1) % 8]
        t.p(C + px, y, C + pz, stairs("spruce", VDIR[(nx - px, nz - pz)]))
    steps = {(RING8[k % 8], G0 + 1 + k) for k in range(TOP - G0)}
    for fy in (G0 + 6, G0 + 12):
        for c in RING8:
            if not any((c, yy) in steps for yy in (fy - 2, fy - 1, fy)): t.p(C + c[0], fy, C + c[1], st("spruce_planks"))
    t.p(C, TOP + 1, C, st("lodestone"))
    # ground floor: library
    for x in range(C - 5, C + 6):
        for z in range(C - 5, C + 6):
            d = math.hypot(x - C, z - C)
            if 4.2 < d <= 5.2 and not (z > C + 3 and abs(x - C) <= 1) and not (abs(x - C) == 0 or abs(z - C) == 0):
                for y in (G0 + 1, G0 + 2): t.p(x, y, z, st("bookshelf"))
                t.p(x, G0 + 3, z, st("chiseled_bookshelf", facing=outward(C - x, C - z), **{f"slot_{i}_occupied": "false" for i in range(6)}))
    t.p(C - 4, G0 + 1, C, *chest("east", LOOT_OBS))
    t.p(C + 4, G0 + 1, C, st("cartography_table"))
    t.p(C, G0 + 1, C - 4, st("lectern", facing="south", has_book="false", powered="false"))
    t.p(C + 3, G0 + 1, C - 3, st("red_carpet")); t.p(C - 3, G0 + 1, C + 3, st("red_carpet"))
    hang(t, C + 3, G0 + 6, C + 3, 2, lantern(True)); hang(t, C - 3, G0 + 6, C - 3, 2, lantern(True))
    # floor 1: star hall with the guardian spawner
    F1 = G0 + 6
    for (x, z) in ((C - 3, C - 1), (C + 2, C - 3), (C + 3, C + 2), (C - 2, C + 3), (C, C - 4), (C - 4, C + 1)):
        t.p(x, F1, z, st("sea_lantern"))
    t.p(C + 3, F1 + 1, C - 2, *trial_spawner("star_guardians"))
    t.p(C - 3, F1 + 1, C - 2, st("enchanting_table"))
    t.p(C - 4, F1 + 1, C + 1, *barrel(LOOT_OBS))
    t.p(C + 4, F1 + 1, C + 1, st("amethyst_cluster", facing="up", waterlogged="false"))
    hang(t, C, F1 + 6, C + 4, 2, lantern(True))
    # floor 2: astronomer's quarters
    F2 = G0 + 12
    t.p(C - 4, F2 + 1, C - 1, st("red_bed", facing="north", part="head", occupied="false"))
    t.p(C - 4, F2 + 1, C, st("red_bed", facing="north", part="foot", occupied="false"))
    t.p(C + 4, F2 + 1, C - 1, st("brewing_stand", has_bottle_0="false", has_bottle_1="false", has_bottle_2="false"))
    t.p(C + 4, F2 + 1, C, st("cauldron")); t.p(C + 4, F2 + 1, C + 1, st("crafting_table"))
    t.p(C - 3, F2 + 1, C + 3, *chest("north", LOOT_OBS))
    t.p(C + 3, F2 + 1, C + 3, st("spyglass") if False else st("cartography_table"))
    t.p(C, F2 + 1, C - 4, st("lectern", facing="south", has_book="false", powered="false"))
    for (x, y, z) in ((C - 4, F2 + 4, C + 2), (C + 4, F2 + 5, C - 2)): t.p(x, y, z, st("cobweb"))
    hang(t, C + 2, F2 + 6, C - 3, 1, lantern(True))
    # dome: telescope through the north slit
    for y in range(TOP + 3, TOP + 8):
        for x in (C - 1, C, C + 1):
            for z in range(C - 7, C - 3):
                if t.n(x, y, z) and t.n(x, y, z) != "air" and math.hypot(x - C, z - C) > 4: t.p(x, y, z, AIR)
    for i in range(8):
        t.p(C, TOP + 2 + i // 2, C - i, st("waxed_cut_copper") if i < 7 else st("tinted_glass"))
    t.p(C, TOP + 1, C - 1, st("waxed_chiseled_copper"))
    t.p(C + 3, TOP + 1, C + 2, *chest("west", LOOT_OBS))
    t.p(C - 3, TOP + 1, C + 2, st("amethyst_block")); t.p(C - 3, TOP + 2, C + 2, st("amethyst_cluster", facing="up", waterlogged="false"))
    t.p(C + 3, TOP + 1, C - 2, st("cartography_table"))
    hang(t, C, TOP + 8, C + 2, 2, lantern(True))
    # ---- underground planetarium (floor y=0, dome ceiling)
    PL = [(x, y, z) for x in range(C - 12, C + 13) for z in range(C - 12, C + 13) for y in range(0, U)]
    def inside(x, y, z):
        d = math.hypot(x - C, z - C)
        if y < 1: return False
        return (d <= 10 and y <= 5) or (y > 5 and d * d + ((y - 5) * 1.8) ** 2 <= 100)
    for (x, y, z) in PL:
        if inside(x, y, z): t.p(x, y, z, AIR)
        elif any(inside(x + a, y + b, z + c) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))):
            t.p(x, y, z, DS if y > 0 else st("polished_blackstone"))
    for x in range(C - 10, C + 11):                                                     # star map floor
        for z in range(C - 10, C + 11):
            d = math.hypot(x - C, z - C)
            if d > 10.3: continue
            t.p(x, 0, z, st("waxed_cut_copper") if 9 < d <= 10.3 else st("polished_blackstone") if d > 2 else st("chiseled_deepslate"))
            if 9 < d <= 10.3 and int(math.degrees(math.atan2(z - C, x - C)) + 360) % 30 < 4: t.p(x, 0, z, st("waxed_chiseled_copper"))
    CONST = [[(-7, -3), (-5, -5), (-2, -6), (0, -8)], [(3, 4), (5, 2), (7, 3), (8, 0), (6, -2)],
             [(-4, 3), (-6, 5), (-3, 7), (-1, 5)], [(2, -3), (4, -5), (6, -6)]]
    for poly in CONST:
        for (a, b) in zip(poly, poly[1:]):
            for (x, _, z) in line3((C + a[0], 0, C + a[1]), (C + b[0], 0, C + b[1])): t.p(x, 0, z, st("amethyst_block"))
        for (a0, b0) in poly: t.p(C + a0, 0, C + b0, st("pearlescent_froglight", axis="y"))
    for _ in range(26):
        x, z = C + rng.randint(-9, 9), C + rng.randint(-9, 9)
        if 2.5 < math.hypot(x - C, z - C) < 8.8 and t.n(x, 0, z) == "polished_blackstone": t.p(x, 0, z, st("sea_lantern"))
    # orrery: sun on the central pedestal, planets on chains
    t.box(C - 1, 1, C - 1, C + 1, 1, C + 1, st("chiseled_deepslate"))
    for y in (2, 3, 4): t.p(C, y, C, wallb("polished_deepslate_wall"))
    t.p(C, 5, C, st("shroomlight"))
    for y in range(6, 11): t.p(C, y, C, chain())
    for (r, ang, blk, yy) in ((3.2, 30, "lapis_block", 6), (5, 160, "red_terracotta", 5), (6.8, 250, "raw_copper_block", 6),
                              (8.2, 330, "ochre_froglight", 4), (4.2, 290, "amethyst_block", 7)):
        px, pz = C + int(round(r * math.cos(math.radians(ang)))), C + int(round(r * math.sin(math.radians(ang))))
        top = max(y for y in range(1, U) if inside(px, y, pz))
        for y in range(yy + 1, top + 1): t.p(px, y, pz, chain())
        t.p(px, yy, pz, st(blk, axis="y") if blk.endswith("froglight") else st(blk))
    for a in (45, 225):
        rad = math.radians(a)
        t.p(C + int(round(6 * math.cos(rad))), 1, C + int(round(6 * math.sin(rad))),
            *trial_spawner("star_warden" if a == 45 else "star_crawlers"))
    for a in range(0, 360, 60):                                                          # end-rod "stars" on the wall
        rad = math.radians(a + 15)
        t.p(C + int(round(9.6 * math.cos(rad))), 4, C + int(round(9.6 * math.sin(rad))), st("end_rod", facing="up"))
    # vault apse (north)
    t.room(C - 4, 0, 1, C + 4, 7, 9, DS, st("polished_deepslate"), DS)
    for z in range(9, 13):
        for x in (C - 1, C, C + 1):
            for y in (1, 2, 3): t.p(x, y, z, AIR)
            t.p(x, 0, z, st("polished_deepslate"))
        t.p(C - 2, 1, z, DS); t.p(C + 2, 1, z, DS)
    t.p(C - 1, 3, 9, st("iron_bars")); t.p(C + 1, 3, 9, st("iron_bars"))
    t.p(C, 1, 2, *vault("south", f"{NS}:vault/observatory"))
    t.p(C - 3, 1, 2, *chest("south", LOOT_OBS)); t.p(C + 3, 1, 2, *barrel(LOOT_OBS))
    for x in (C - 3, C + 3):
        for y in range(1, 7): t.p(x, y, 5, st("quartz_pillar", axis="y"))
    t.p(C - 1, 1, 2, st("amethyst_cluster", facing="up", waterlogged="false")); t.p(C + 1, 1, 2, st("amethyst_cluster", facing="up", waterlogged="false"))
    for x in range(C - 2, C + 3): t.p(x, 0, 4, st("amethyst_block"))
    hang(t, C, 7, 5, 2, lantern(True, True))
    # access shaft from the courtyard (east) down to the planetarium
    SXc, SZc = C + 14, C + 4
    spiral_down(t, SXc, SZc, G0, 1, "stone_brick", st("polished_andesite"), wall=SB)
    for y in range(G0 + 1, G0 + 4):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if max(abs(dx), abs(dz)) == 2 and not (dz == 2 and abs(dx) <= 1): t.p(SXc + dx, y, SZc + dz, SB)
    for dx in range(-2, 3):
        for dz in range(-2, 3): t.p(SXc + dx, G0 + 4, SZc + dz, slab("stone_brick"))
    for x in range(C + 8, SXc - 1):                                                    # corridor
        for z in range(SZc - 2, SZc + 3):
            for y in range(0, 6):
                if inside(x, y, z): continue
                edge = z in (SZc - 2, SZc + 2) or y in (0, 5)
                t.p(x, y, z, (st("polished_deepslate") if y == 0 else DS) if edge else AIR)
    for y in range(1, 4):
        for z in range(SZc - 1, SZc + 2): t.p(SXc - 2, y, z, AIR)
    hang(t, C + 11, 5, SZc, 1, lantern(True))
    t.finalize()
    return t, U


# ================================================================ 2. FORGOTTEN NECROPOLIS (graveyard + mausoleum + catacombs)
def build_crypt():
    W = 41; C = 20; F = 20
    t = DG(W, F + 16, W, 5502)
    rng = t.rng
    DB = P(("deepslate_bricks", 6), ("cracked_deepslate_bricks", 2), ("deepslate_tiles", 1))
    BONE = P(("deepslate_bricks", 8), ("cracked_deepslate_bricks", 3), ("deepslate_tiles", 2), (st("bone_block", axis="y"), 1))
    FLOOR = P(("polished_deepslate", 4), ("deepslate_tiles", 3), ("cracked_deepslate_tiles", 1))
    # ---- ossuary hall (x 13..27, z 13..27)
    t.room(13, 0, 13, 27, 9, 27, BONE, FLOOR, DB)
    for x in range(14, 27):
        for z in range(14, 27):
            if max(abs(x - C), abs(z - C)) <= 1: t.p(x, 0, z, st("soul_soil"))
    for (px, pz) in ((16, 16), (24, 16), (16, 24), (24, 24)):
        for y in range(1, 9): t.p(px, y, pz, st("chiseled_deepslate") if y in (1, 8) else st("polished_blackstone_bricks"))
        for dx, dz, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
            t.p(px + dx, 8, pz + dz, stairs("deepslate_brick", f, "top"))
        hang(t, px + (1 if px < C else -1), 9, pz + (1 if pz < C else -1), 3, lantern(True, True))
    for i in range(14, 27):                                                         # vault ribs
        for (x, z, f) in ((i, 14, "north"), (i, 26, "south"), (14, i, "west"), (26, i, "east")):
            t.p(x, 8, z, stairs("deepslate_brick", f, "top"))
    for x in (19, 20, 21):                                                            # central sarcophagus
        t.p(x, 1, C, st("polished_blackstone_bricks")); t.p(x, 1, C + 1, st("polished_blackstone_bricks"))
        t.p(x, 2, C, slab("polished_blackstone")); t.p(x, 2, C + 1, slab("polished_blackstone"))
    t.p(20, 3, C, skull(8)); t.p(19, 3, C + 1, candle(3)); t.p(21, 3, C + 1, candle(2))
    t.p(C, 1, 17, *trial_spawner("crypt_guards"))
    for z in range(14, 27, 2):                                                       # skull niches in the walls
        for (x, f) in ((13, "east"), (27, "west")):
            if 18 <= z <= 22: continue
            t.p(x, 3, z, wskull(f)); t.p(x, 2, z, st("bone_block", axis="y"))
    for x in range(14, 27, 2):
        if 18 <= x <= 22: continue
        t.p(x, 3, 27, wskull("north")); t.p(x, 3, 13, wskull("south"))
    # ---- king's hall (north, x 9..31, z 1..12)
    t.room(9, 0, 1, 31, 11, 12, DB, FLOOR, DB)
    for x in (13, 27):
        for z in (3, 6, 9):
            for y in range(1, 11): t.p(x, y, z, st("polished_basalt", axis="y") if 1 < y < 10 else st("chiseled_polished_blackstone"))
    for z in range(4, 12): t.p(C, 0, z, st("red_wool")); t.p(C - 1, 0, z, st("polished_blackstone_bricks")); t.p(C + 1, 0, z, st("polished_blackstone_bricks"))
    for x in range(15, 26):                                                          # throne dais
        t.p(x, 1, 2, st("polished_blackstone_bricks")); t.p(x, 1, 3, stairs("polished_blackstone_brick", "north"))
        if 17 <= x <= 23: t.p(x, 2, 2, st("polished_blackstone_bricks") if x not in (C,) else AIR)
    t.p(C, 2, 2, stairs("polished_blackstone", "north"))
    for y in range(3, 7): t.p(C, y, 1, st("gilded_blackstone") if y < 6 else st("gold_block"))
    t.p(C - 1, 3, 2, st("gold_block")); t.p(C + 1, 3, 2, st("gold_block"))
    t.p(C, 7, 1, skull(0, wither=True)) if False else t.p(C, 3, 2, AIR)
    t.p(C - 1, 4, 2, skull(0, True)); t.p(C + 1, 4, 2, skull(0, True))
    for x in (11, 15, 25, 29): t.p(x, 6, 2, st("black_wall_banner", facing="south"))
    for x in (11, 29):
        t.p(x, 1, 7, st("soul_soil")); t.p(x, 0, 7, st("soul_soil")); t.p(x, 1, 7, st("soul_campfire", facing="north", lit="true", signal_fire="false", waterlogged="false"))
    t.p(C, 1, 7, *trial_spawner("forgotten_king"))
    t.p(17, 2, 2, *vault("south", f"{NS}:vault/crypt"))
    t.p(23, 2, 2, *chest("south", LOOT_CRYPT))
    t.p(10, 1, 2, *chest("east", LOOT_CRYPT))
    for x in (12, 28):
        hang(t, x, 11, 5, 3, lantern(True, True)); hang(t, x, 11, 10, 3, lantern(True, True))
    for (x, z) in ((10, 11), (30, 11), (30, 2), (26, 11)):
        t.p(x, 1, z, st("bone_block", axis="y")); t.p(x, 2, z, skull(rng.randint(0, 15)))
    # great gate between ossuary and king's hall
    for x in range(18, 23):
        for y in range(1, 6): t.p(x, y, 12, AIR); t.p(x, y, 13, AIR)
    for y in range(1, 6): t.p(17, y, 12, st("chiseled_polished_blackstone")); t.p(23, y, 12, st("chiseled_polished_blackstone"))
    for x in range(18, 23): t.p(x, 5, 12, st("iron_bars")) if x != C else t.p(x, 6, 12, skull(0, True)) if False else None
    for x in (18, 22): t.p(x, 4, 13, st("iron_bars")); t.p(x, 5, 13, st("iron_bars"))
    # ---- flooded chapel (west, x 1..12, z 14..26)
    t.room(1, 0, 14, 12, 8, 26, DB, st("mud_bricks"), DB)
    for x in range(2, 12):
        for z in range(15, 26):
            walk = 19 <= z <= 21
            t.p(x, 1, z, st("mud_bricks") if walk else st("water", level="0"))
            if not walk and x % 2 == 0 and 4 <= x <= 10 and z not in (15, 25):
                t.p(x, 1, z, st("spruce_stairs", facing="east", half="bottom", shape="straight", waterlogged="true"))
    for z in (19, 20, 21):
        t.p(12, 1, z, stairs("deepslate_brick", "west"))
        for y in range(2, 5): t.p(12, y, z, AIR)
    t.p(2, 2, 20, st("lectern", facing="east", has_book="false", powered="false"))
    t.p(2, 2, 19, candle(4)); t.p(2, 2, 21, candle(3))
    for y in range(2, 7): t.p(1, y, 20, st("crying_obsidian") if y == 4 else st("polished_blackstone_bricks"))
    t.p(4, 2, 21, *chest("north", LOOT_CRYPT))
    t.p(7, 2, 20, *trial_spawner("crypt_drowned"))
    for (x, z) in ((4, 17), (9, 17), (4, 23), (9, 23)): hang(t, x, 8, z, 2, lantern(True, True))
    for (x, z) in ((3, 15), (10, 25), (6, 25)): t.p(x, 1, z, st("seagrass"))
    for (x, z) in ((11, 15), (2, 25)): t.p(x, 7, z, st("cobweb"))
    for z in (16, 18, 22, 24): t.p(1, 4, z, st("glass_pane")) if False else t.p(1, 4, z, wskull("east"))
    # ---- catacombs (east, x 28..39, z 9..31)
    t.box(28, 0, 9, 39, 6, 31, BONE)
    def carve(x0, z0, x1, z1):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                t.p(x, 0, z, FLOOR)
                for y in range(1, 5): t.p(x, y, z, AIR)
    carve(28, 19, 38, 21); carve(31, 10, 33, 30); carve(36, 10, 38, 30); carve(31, 10, 38, 12); carve(33, 28, 36, 30)
    for x in range(28, 40):                                                         # burial niches
        for z in range(9, 32):
            if not t.is_air(x, 2, z): continue
            for dx, dz, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
                nx, nz = x + dx, z + dz
                if 28 <= nx <= 39 and 9 <= nz <= 31 and not t.is_air(nx, 2, nz) and rng.random() < 0.45:
                    r = rng.random()
                    t.p(nx, 2, nz, AIR)
                    t.p(nx, 1, nz, st("bone_block", axis="y") if r < 0.5 else st("deepslate_bricks"))
                    t.p(nx, 2, nz, wskull(f) if r < 0.3 else candle(None, rng.random() < 0.4, rng) if r < 0.55 else AIR)
    t.p(37, 1, 20, *trial_spawner("crypt_archers"))
    t.p(32, 1, 10, *chest("south", LOOT_CRYPT)); t.p(37, 1, 30, *barrel(LOOT_CRYPT))
    for (x, z) in ((32, 15), (37, 25), (32, 26), (34, 20)): hang(t, x, 5, z, 1, lantern(True, True))
    for y in range(1, 5):
        for z in (19, 20, 21): t.p(27, y, z, AIR)
    for (x, y, z) in ((31, 4, 13), (38, 4, 16), (33, 4, 29), (36, 4, 11)): t.p(x, y, z, st("cobweb"))
    for y in range(1, 5):
        for z in (19, 20, 21): t.p(13, y, z, AIR)
    # ---- south corridor to the shaft
    for z in range(27, 33):
        for x in range(17, 24):
            rim = x in (17, 23)
            t.p(x, 0, z, FLOOR); t.p(x, 6, z, DB)
            for y in range(1, 6): t.p(x, y, z, DB if rim else AIR)
        if z % 2: t.p(17, 3, z, wskull("east")) if z < 31 else None; t.p(23, 3, z, wskull("west")) if z < 31 else None
    for x in (18, 22):
        for z in range(28, 32): t.p(x, 1, z, st("bone_block", axis="y")) if z % 2 == 0 else t.p(x, 1, z, candle(None, True, rng))
    hang(t, C, 6, 29, 2, lantern(True, True))
    for y in range(1, 5):
        for x in (19, 20, 21): t.p(x, y, 27, AIR)
    SZ = 35
    # ---- surface: graveyard + mausoleum (floor y = F)
    cells = []
    for x in range(4, 37):
        for z in range(24, 41):
            cells.append((x, z))
            t.p(x, F, z, P(("podzol", 3), ("coarse_dirt", 3), ("grass_block", 3), ("rooted_dirt", 1)))
            for y in range(F + 1, F + 5): t.p(x, y, z, AIR, only_empty=False)
            edge = x in (4, 36) or z in (24, 40)
            if edge and not (z == 40 and 18 <= x <= 22):
                post = (x + z) % 4 == 0
                t.p(x, F + 1, z, wallb("mossy_stone_brick_wall") if post else st("dark_oak_fence"))
                if post: t.p(x, F + 2, z, wallb("mossy_stone_brick_wall"))
    foundation(t, cells, F, 3, st("dirt"))
    for x in range(18, 23):
        for z in range(37, 41): t.p(x, F, z, st("gravel") if x in (18, 22) else st("cobblestone"))
    for gx in (17, 23):
        for y in range(F + 1, F + 4): t.p(gx, y, 40, wallb("stone_brick_wall"))
        t.p(gx, F + 4, 40, st("lantern", hanging="false", waterlogged="false"))
    # mausoleum x 14..26, z 28..39
    x0, x1, z0, z1 = 14, 26, 28, 38
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            edge = x in (x0, x1) or z in (z0, z1); corner = x in (x0, x1) and z in (z0, z1)
            if max(abs(x - C), abs(z - SZ)) > 2: t.p(x, F, z, st("polished_deepslate") if (x + z) % 2 else st("deepslate_tiles"))
            for y in range(F + 1, F + 7):
                if corner: t.p(x, y, z, st("polished_blackstone_bricks") if y < F + 6 else st("chiseled_polished_blackstone"))
                elif edge: t.p(x, y, z, DB if y != F + 6 else st("polished_deepslate"))
                elif max(abs(x - C), abs(z - SZ)) > 2: t.p(x, y, z, AIR)
    roof_y = lambda x: F + 7 + min(x - (x0 - 1), (x1 + 1) - x) // 1
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            ry = F + 7 + min(x - (x0 - 1), (x1 + 1) - x)
            t.p(x, ry, z, stairs("deepslate_tile", "east") if x < C else stairs("deepslate_tile", "west") if x > C else slab("deepslate_tile"))
        if x0 <= x <= x1:
            for y in range(F + 7, F + 7 + min(x - (x0 - 1), (x1 + 1) - x)):
                t.p(x, y, z0, DB); t.p(x, y, z1, DB)
                if x0 < x < x1:
                    for z in range(z0 + 1, z1): t.p(x, y, z, AIR)
    for y in range(F + 1, F + 4):
        for x in (19, 20, 21): t.p(x, y, z1, AIR)
    t.p(C, F + 6, z1, st("chiseled_polished_blackstone"))
    for x in (17, 23):                                                              # portico
        for y in range(F + 1, F + 5): t.p(x, y, z1 + 2, st("polished_blackstone_bricks") if y < F + 4 else st("chiseled_polished_blackstone"))
    for x in range(16, 25):
        t.p(x, F + 5, z1 + 1, slab("deepslate_tile")); t.p(x, F + 5, z1 + 2, slab("deepslate_tile"))
        t.p(x, F, z1 + 1, st("polished_deepslate")); t.p(x, F, z1 + 2, st("polished_deepslate"))
    for (x, z) in ((x0, 33), (x1, 33), (x0, 31), (x1, 31)): t.p(x, F + 3, z, st("iron_bars"))
    for (x, z) in ((16, 30), (24, 30), (16, 36), (24, 36)):
        t.p(x, F + 1, z, st("polished_blackstone_bricks")); t.p(x, F + 2, z, candle(None, True, rng))
        hang(t, x, F + 6, z, 1, lantern(True, True))
    t.p(16, F + 1, 33, st("stone_brick_wall", east="none", west="none", north="none", south="none", up="true", waterlogged="false"))
    t.p(16, F + 2, 33, skull(4))
    s_state, s_nbt = wall_sign("south", ["Здесь покоится", "Забытый Король", "", "Не тревожь сон"])
    t.p(22, F + 2, z1 + 1, s_state, s_nbt)
    # graves
    for gx in range(6, 35, 4):
        for gz in (26, 31, 36):
            if 12 <= gx <= 28 and gz >= 26: continue
            if rng.random() < 0.15: continue
            head = rng.choice([wallb("stone_brick_wall"), wallb("mossy_cobblestone_wall"), st("chiseled_stone_bricks"), st("mossy_stone_bricks")])
            t.p(gx, F + 1, gz, head)
            if head["Name"].endswith("_wall"): t.p(gx, F + 2, gz, slab("stone_brick"))
            for dz in (1, 2): t.p(gx, F, gz + dz, st("coarse_dirt") if rng.random() < 0.6 else st("rooted_dirt"))
            r = rng.random()
            if r < 0.3: t.p(gx, F + 1, gz + 1, candle(None, rng.random() < 0.5, rng))
            elif r < 0.5: t.p(gx, F + 1, gz + 2, st("wither_rose") if rng.random() < 0.2 else st("poppy"))
            elif r < 0.6: t.p(gx, F + 1, gz + 1, st("dead_bush"))
    for (tx, tz, h) in ((8, 39, 6), (33, 27, 5)):                                    # dead trees
        for y in range(F + 1, F + 1 + h): t.p(tx, y, tz, st("dark_oak_log", axis="y"))
        for (dx, dz, ax) in ((1, 0, "x"), (-1, 0, "x"), (0, 1, "z")):
            t.p(tx + dx, F + h - 1, tz + dz, st("dark_oak_log", axis=ax)); t.p(tx + 2 * dx, F + h, tz + 2 * dz, st("dark_oak_fence"))
    # ---- shaft (5x5 at C, 35) from the mausoleum down to the corridor
    SZ = 35
    spiral_down(t, C, SZ, F, 1, "deepslate_tile", st("polished_blackstone_bricks"), wall=DB)
    for y in range(1, 4):
        for x in (19, 20, 21): t.p(x, y, SZ - 2, AIR)
    for y in range(4, F, 4):
        for (dx, dz) in ((0, -2), (2, 0), (-2, 0), (0, 2)): t.p(C + dx, y, SZ + dz, st("verdant_froglight", axis="y"))
    t.finalize()
    return t, F


# ================================================================ 3. FLAME FORGE (walled foundry + great hall + forge-heart basement)
def build_forge():
    U = 9; W = 43; C = 21
    t = DG(W, U + 26, W, 6603)
    rng = t.rng
    PB = P(("polished_blackstone_bricks", 5), ("cracked_polished_blackstone_bricks", 2), ("blackstone", 1), (st(f"{NS}:volcanic_bricks"), 3))
    YARD = P(("blackstone", 3), ("basalt", 2), ("polished_blackstone", 2), ("magma_block", 1), ("smooth_basalt", 2),
             (st(f"{NS}:ash_block"), 2), (st(f"{NS}:volcanic_rock"), 2))
    G0 = U
    cells = []
    for x in range(1, 42):
        for z in range(1, 42):
            cells.append((x, z))
            t.p(x, G0, z, YARD)
            for y in range(G0 + 1, G0 + 6): t.p(x, y, z, AIR)
            edge = x in (2, 40) or z in (2, 40)
            if edge and 2 <= x <= 40 and 2 <= z <= 40:
                if z == 40 and 18 <= x <= 24: continue
                for y in range(G0 + 1, G0 + 7): t.p(x, y, z, PB)
                if (x + z) % 2 == 0: t.p(x, G0 + 7, z, wallb("polished_blackstone_brick_wall"))
    foundation(t, cells, G0, 4, P(("basalt", 3), ("blackstone", 2)))
    for (cx, cz) in ((2, 2), (40, 2), (2, 40), (40, 40)):                             # corner towers
        for x in range(cx - 2, cx + 3):
            for z in range(cz - 2, cz + 3):
                for y in range(G0 + 1, G0 + 11):
                    t.p(x, y, z, PB if max(abs(x - cx), abs(z - cz)) == 2 else st("polished_basalt", axis="y") if (x, z) == (cx, cz) else AIR)
                t.p(x, G0 + 11, z, st("polished_blackstone") if max(abs(x - cx), abs(z - cz)) < 2 else wallb("blackstone_wall"))
        t.p(cx, G0 + 12, cz, st("magma_block")); t.p(cx, G0 + 13, cz, st("campfire", facing="north", lit="true", signal_fire="true", waterlogged="false"))
    for gx in (16, 26):                                                               # gatehouse
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for y in range(G0 + 1, G0 + 10): t.p(gx + dx, y, 40 + dz, PB)
        t.p(gx, G0 + 10, 40, st("magma_block")); t.p(gx, G0 + 11, 40, st("campfire", facing="south", lit="true", signal_fire="false", waterlogged="false"))
    for x in range(17, 26):
        for y in (G0 + 7, G0 + 8): t.p(x, y, 40, PB)
        t.p(x, G0 + 6, 40, st("iron_bars") if x not in (C,) else st("chiseled_polished_blackstone"))
        t.p(x, G0, 41, stairs("polished_blackstone", "north"))
    for x in range(19, 24):
        for z in range(28, 41): t.p(x, G0, z, st("polished_blackstone_bricks") if x in (19, 23) else st("polished_blackstone"))
    # lava channel across the yard with a bridge
    for x in range(3, 40):
        for z in (26, 27):
            if 19 <= x <= 23: t.p(x, G0, z, st("polished_blackstone_bricks")); continue
            t.p(x, G0, z, st("lava", level="0")); t.p(x, G0 - 1, z, st("magma_block"))
        t.p(x, G0, 25, st("polished_basalt", axis="x")) if not 19 <= x <= 23 else None
        t.p(x, G0, 28, st("polished_basalt", axis="x")) if not 19 <= x <= 23 else None
    for x in (19, 23):
        for z in (25, 26, 27, 28): t.p(x, G0 + 1, z, wallb("polished_blackstone_brick_wall"))
    t.p(19, G0 + 2, 25, st("lantern", hanging="false", waterlogged="false")); t.p(23, G0 + 2, 28, st("lantern", hanging="false", waterlogged="false"))
    # east yard: ore store + salamander pit
    for (x, z, b) in ((34, 31, "raw_iron_block"), (35, 31, "raw_iron_block"), (34, 32, "raw_gold_block"), (36, 31, "coal_block"),
                      (35, 32, "coal_block"), (34, 31, "raw_iron_block")):
        t.p(x, G0 + 1, z, st(b))
    t.p(35, G0 + 2, 31, st("raw_copper_block"))
    for x in range(30, 39):
        for z in (36, 37, 38): t.p(x, G0 + 1, z, st("rail", shape="east_west", waterlogged="false")) if z == 37 else None
    for (x, z) in ((37, 33), (37, 34), (32, 34)): t.p(x, G0 + 1, z, *barrel(LOOT_FORGE)) if (x, z) == (37, 33) else t.p(x, G0 + 1, z, st("barrel", facing="up", open="false"))
    t.p(31, G0 + 1, 31, *trial_spawner("forge_salamanders"))
    for x in range(29, 34):
        for z in range(29, 34):
            if max(abs(x - 31), abs(z - 31)) == 2: t.p(x, G0, z, st("magma_block"))
    # west yard: quench troughs + smithing stations
    for x in range(5, 12):
        t.p(x, G0, 31, st("polished_blackstone_bricks")); t.p(x, G0, 33, st("polished_blackstone_bricks"))
        t.p(x, G0, 32, st("water", level="0") if x not in (5, 11) else st("polished_blackstone_bricks"))
    for (x, z, b) in ((6, 35, st("anvil", facing="east")), (8, 35, st("chipped_anvil", facing="north")), (10, 35, st("smithing_table")),
                      (6, 29, st("grindstone", face="floor", facing="north")), (8, 29, st("cauldron")), (10, 29, st("lava_cauldron"))):
        t.p(x, G0 + 1, z, b)
    t.p(5, G0 + 1, 37, *chest("east", LOOT_FORGE))
    for (x, z) in ((12, 30), (12, 36)):
        t.p(x, G0 + 1, z, wallb("blackstone_wall")); t.p(x, G0 + 2, z, st("campfire", facing="north", lit="true", signal_fire="false", waterlogged="false"))
    # ---- great hall (x 6..36, z 4..22)
    X0, X1, Z0, Z1 = 6, 36, 4, 22
    HH = G0 + 10
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            edge = x in (X0, X1) or z in (Z0, Z1)
            pillar = (x in (X0, X1) and (z - Z0) % 6 == 0) or (z in (Z0, Z1) and (x - X0) % 5 == 0)
            t.p(x, G0, z, st("polished_blackstone") if not edge else st("polished_blackstone_bricks"))
            for y in range(G0 + 1, HH):
                if pillar: t.p(x, y, z, st("polished_basalt", axis="y"))
                elif edge: t.p(x, y, z, st("iron_bars") if y in (G0 + 4, G0 + 5, G0 + 6) and (x + z) % 3 == 0 else PB)
                else: t.p(x, y, z, AIR)
            t.p(x, HH, z, st("chiseled_polished_blackstone") if pillar else PB if edge else AIR)
    mid = (Z0 + Z1) // 2
    for i in range(0, 11):                                                            # pitched roof, ridge along x
        for x in range(X0 - 1, X1 + 2):
            za, zb = Z0 - 1 + i, Z1 + 1 - i
            if za < mid: t.p(x, HH + i, za, stairs("blackstone", "south"))
            if zb > mid: t.p(x, HH + i, zb, stairs("blackstone", "north"))
            if za == mid: t.p(x, HH + i, mid, slab("blackstone"))
        for x in (X0, X1):
            for z in range(Z0 + i, Z1 - i + 1):
                if Z0 - 1 + i < z < Z1 + 1 - i: t.p(x, HH + i, z, PB)
    for x in range(X0 + 1, X1):                                                       # clear the roof space above the hall
        for z in range(Z0 + 1, Z1):
            for y in range(HH, HH + 11):
                if t.n(x, y, z) is None: t.p(x, y, z, AIR)
    for y in range(G0 + 1, G0 + 5):                                                   # doors
        for x in range(19, 24): t.p(x, y, Z1, AIR)
    t.p(C, G0 + 5, Z1, st("chiseled_polished_blackstone"))
    # furnace bank + hood + chimneys along the north wall
    for x in range(9, 34):
        t.p(x, G0 + 1, Z0 + 1, st("blast_furnace", facing="south", lit="false") if x % 3 else st("smoker", facing="south", lit="false"))
        t.p(x, G0 + 2, Z0 + 1, st("blast_furnace", facing="south", lit="false") if x % 2 else st("furnace", facing="south", lit="false"))
        t.p(x, G0 + 3, Z0 + 1, st("bricks")); t.p(x, G0 + 4, Z0 + 2, stairs("brick", "north", "top"))
        for y in range(G0 + 4, HH): t.p(x, y, Z0 + 1, st("bricks") if y < HH - 1 else st("nether_bricks"))
    for cx in (11, C, 31):
        for y in range(G0 + 1, HH + 14):
            for dx in (-1, 0, 1):
                for dz in (0, 1, 2):
                    rim = abs(dx) == 1 or dz in (0, 2)
                    if y >= HH - 1 or rim and y > G0 + 3:
                        t.p(cx + dx, y, Z0 + dz, st("bricks") if rim else AIR)
        t.p(cx, HH + 13, Z0 + 1, st("campfire", facing="north", lit="true", signal_fire="true", waterlogged="false"))
        t.p(cx, HH + 12, Z0 + 1, st("magma_block"))
    # great anvil monument
    for x in range(C - 3, C + 4):
        for z in range(11, 14):
            t.p(x, G0 + 1, z, st("polished_blackstone_bricks") if abs(x - C) <= 2 else stairs("polished_blackstone_brick", "east" if x < C else "west"))
    for z in range(11, 14):
        t.p(C, G0 + 2, z, st("iron_block")); t.p(C - 1, G0 + 2, z, st("iron_block")) if z == 12 else None; t.p(C + 1, G0 + 2, z, st("iron_block")) if z == 12 else None
        for x in range(C - 3, C + 4): t.p(x, G0 + 3, z, st("iron_block") if abs(x - C) < 3 or z == 12 else stairs("polished_blackstone_brick", "east" if x < C else "west", "top"))
    t.p(C, G0 + 4, 12, st("anvil", facing="east")); t.p(C - 2, G0 + 4, 12, st("heavy_core", waterlogged="false"))
    # lava basins + work stations
    for (bx, bz) in ((10, 16), (30, 16)):
        for x in range(bx - 2, bx + 3):
            for z in range(bz - 2, bz + 3):
                rim = max(abs(x - bx), abs(z - bz)) == 2
                t.p(x, G0 + 1, z, st("polished_blackstone_bricks") if rim else st("lava", level="0"))
                if not rim: t.p(x, G0, z, st("magma_block"))
        hang(t, bx, HH, bz, 4, st("iron_chain", axis="y", waterlogged="false"))
    for (x, z, b) in ((14, 18, st("anvil", facing="north")), (16, 18, st("smithing_table")), (26, 18, st("anvil", facing="south")),
                      (26, 20, st("grindstone", face="floor", facing="east")), (14, 8, st("lava_cauldron")), (28, 8, st("cauldron"))):
        t.p(x, G0 + 1, z, b)
    t.p(X0 + 1, G0 + 1, Z1 - 1, *chest("east", LOOT_FORGE)); t.p(X0 + 1, G0 + 1, Z1 - 2, *barrel(LOOT_FORGE))
    t.p(C, G0 + 1, 17, *trial_spawner("forge_spirits"))
    for (x, z) in ((12, 9), (C, 8), (30, 9), (12, 20), (30, 20)): hang(t, x, HH, z, 3, lantern(True))
    for x in (X0 + 1, X1 - 1):
        for z in (8, 14, 20): t.p(x, G0 + 5, z, st("orange_wall_banner", facing="east" if x == X0 + 1 else "west"))
    # ---- forge-heart chamber under the hall (x 8..35, z 3..22, y 0..8)
    t.room(8, 0, 3, 35, 8, 22, P(("basalt", 3), ("blackstone", 3), ("polished_blackstone_bricks", 2)), st("magma_block"), st("blackstone"))
    ICX, ICZ = 18, 11
    for x in range(10, 27):                                                           # lava moat around the island
        for z in range(5, 18):
            isl = abs(x - ICX) <= 4 and abs(z - ICZ) <= 3
            if isl:
                t.p(x, 1, z, st("polished_blackstone_bricks") if abs(x - ICX) == 4 or abs(z - ICZ) == 3 else st("polished_blackstone"))
            elif x == ICX and z > ICZ:
                t.p(x, 1, z, st("polished_blackstone_bricks")); t.p(x - 1, 2, z, wallb("polished_blackstone_brick_wall")); t.p(x + 1, 2, z, wallb("polished_blackstone_brick_wall"))
            else:
                t.p(x, 1, z, st("lava", level="0"))
    for x in range(9, 27):
        t.p(x, 1, 18, st("polished_basalt", axis="x")); t.p(x, 1, 4, st("polished_basalt", axis="x"))
    for z in range(4, 19): t.p(9, 1, z, st("polished_basalt", axis="z")); t.p(27, 1, z, st("polished_basalt", axis="z"))
    t.p(ICX, 1, 18, st("polished_blackstone_bricks"))
    for dx in (-1, 0, 1):                                                             # the heart itself
        for dz in (-1, 0, 1):
            corner = abs(dx) == 1 and abs(dz) == 1
            t.p(ICX + dx, 2, ICZ + dz, st("crying_obsidian") if corner else st("gilded_blackstone"))
            t.p(ICX + dx, 3, ICZ + dz, st("crying_obsidian") if corner else st("magma_block"))
            if corner: t.p(ICX + dx, 4, ICZ + dz, st("polished_blackstone_wall", east="none", west="none", north="none", south="none", up="true", waterlogged="false"))
    t.p(ICX, 3, ICZ, st("shroomlight")); t.p(ICX, 4, ICZ, st("respawn_anchor", charges="4"))
    for y in range(5, 8): t.p(ICX, y, ICZ, chain())
    t.p(ICX, 2, ICZ + 2, *vault("south", f"{NS}:vault/flame_forge"))
    t.p(ICX - 3, 2, ICZ, *trial_spawner("forge_heart"))
    t.p(ICX + 3, 2, ICZ - 2, *chest("west", LOOT_FORGE)); t.p(ICX + 3, 2, ICZ + 2, *chest("west", LOOT_FORGE))
    for (x, z) in ((ICX - 3, ICZ - 2), (ICX - 3, ICZ + 2)): t.p(x, 2, z, st("lava_cauldron"))
    for x in range(11, 34, 4):                                                        # lava curtains behind bars
        t.p(x, 5, 3, st("lava", level="0")); t.p(x, 5, 4, st("iron_bars")); t.p(x, 4, 3, st("magma_block"))
    for z in range(6, 18, 4): t.p(8, 5, z, st("lava", level="0")); t.p(9, 5, z, st("iron_bars"))
    for (x, z) in ((30, 8), (30, 14), (13, 20), (24, 20)): hang(t, x, 8, z, 2, lantern(True, True))
    t.p(33, 1, 5, *barrel(LOOT_FORGE)); t.p(33, 1, 6, st("barrel", facing="up", open="false")); t.p(32, 1, 5, st("raw_gold_block"))
    # stair from the hall floor down into the chamber (east side, descending westward)
    for k in range(U):
        x = 34 - k; y = G0 - k
        for z in (19, 20, 21):
            t.p(x, y, z, stairs("polished_blackstone", "east"))
            for yy in range(1, y): t.p(x, yy, z, PB)
            for h in range(1, 4): t.p(x, y + h, z, AIR)
        if y < G0:
            for yy in range(1, y + 1): t.p(x, yy, 18, PB)
            t.p(x, y + 1, 18, wallb("polished_blackstone_brick_wall"))
    for z in (19, 20, 21): t.p(25, 0, z, st("polished_blackstone_bricks"))
    for x in range(30, 35):
        if t.n(x, G0, 18) not in (None, "air"): t.p(x, G0 + 1, 18, wallb("polished_blackstone_brick_wall"))
    for z in range(18, 22): t.p(30, G0 + 1, z, wallb("polished_blackstone_brick_wall")) if t.n(30, G0, z) not in (None, "air") else None
    t.finalize()
    return t, U


# ================================================================ 4. ROOT SANCTUM (hollow stump -> root caverns under the Great Forest)
def build_sanctum():
    U = 17; W = 47; C = 23
    t = DG(W, U + 14, W, 7704)
    rng = t.rng
    ph = [rng.random() * 6.28 for _ in range(6)]
    def noise(x, y, z):
        return 0.12 * math.sin(x * 0.55 + ph[0]) * math.sin(z * 0.6 + ph[1]) + 0.08 * math.sin(y * 0.8 + ph[2] + x * 0.2) \
            + 0.06 * math.sin((x + z) * 0.9 + ph[3])
    INT = set()
    def blob(cx, fy, cz, rx, ry, rz):
        for x in range(int(cx - rx - 2), int(cx + rx + 3)):
            for z in range(int(cz - rz - 2), int(cz + rz + 3)):
                for y in range(fy + 1, int(fy + ry + 3)):
                    v = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 + ((y - fy - 1) / ry) ** 2
                    if v <= 1 + noise(x, y, z) and t.inb(x, y, z): INT.add((x, y, z))
    def tunnel(a, b, r=2.3):
        for (x, y, z) in line3(a, b):
            for dx in range(-3, 4):
                for dy in range(0, 5):
                    for dz in range(-3, 4):
                        if dx * dx + (dy - 1.5) ** 2 + dz * dz <= r * r: INT.add((x + dx, y + dy, z + dz))
    HALL = (C, 0, C - 7); DEN = (C - 14, 2, C + 6); NEST = (C + 14, 1, C + 6); BASE = (C, 4, C + 13)
    blob(HALL[0], HALL[1], HALL[2], 12, 9, 10)
    blob(DEN[0], DEN[1], DEN[2], 7, 5, 6)
    blob(NEST[0], NEST[1], NEST[2], 7, 6, 6)
    blob(BASE[0], BASE[1], BASE[2], 3.5, 3, 3.5)
    tunnel((C, 4, C + 11), (C, 1, C + 2)); tunnel((C - 2, 4, C + 12), (C - 9, 2, C + 7)); tunnel((C + 2, 4, C + 12), (C + 9, 1, C + 7))
    tunnel((C - 10, 2, C + 2), (C - 8, 1, C - 4))
    INT = {p for p in INT if t.inb(*p) and p[1] >= 1 and p[1] < U - 2}
    WALL = P(("rooted_dirt", 3), ("dirt", 2), ("moss_block", 3), ("mossy_cobblestone", 2), ("stone", 2), ("tuff", 1))
    CEIL = P(("rooted_dirt", 5), ("dirt", 2), ("moss_block", 2))
    FLR = P(("moss_block", 6), ("rooted_dirt", 1), ("grass_block", 1), ("mossy_cobblestone", 1), (st(f"{NS}:glowing_moss"), 1))
    for (x, y, z) in INT: t.p(x, y, z, AIR)
    N6 = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))
    for (x, y, z) in list(INT):
        for (a, b, c) in N6:
            q = (x + a, y + b, z + c)
            if q in INT or not t.inb(*q): continue
            t.p(*q, FLR if b == -1 else CEIL if b == 1 else WALL)
    # decorate
    for (x, y, z) in INT:
        below, above = t.n(x, y - 1, z), t.n(x, y + 1, z)
        r = rng.random()
        if below in ("moss_block", "grass_block") and above == "air" and (x, y + 1, z) in INT:
            if r < 0.28: t.p(x, y, z, st("moss_carpet"))
            elif r < 0.31: t.p(x, y, z, st("azalea") if rng.random() < 0.5 else st("flowering_azalea"))
            elif r < 0.33: t.p(x, y, z, st("short_grass"))
            elif r < 0.345: t.p(x, y, z, st(f"{NS}:glow_cap"))
        elif above in ("rooted_dirt",) and r < 0.25:
            t.p(x, y, z, st("hanging_roots", waterlogged="false"))
        elif above in ("dirt", "moss_block") and r < 0.05 and (x, y - 1, z) in INT and (x, y - 2, z) in INT:
            L_ = rng.randint(1, 3)
            ok = all((x, y - k, z) in INT for k in range(L_ + 1))
            if ok:
                for k in range(L_): t.p(x, y - k, z, st("cave_vines_plant", berries=str(rng.random() < 0.5).lower()))
                t.p(x, y - L_, z, st("cave_vines", age="25", berries="true"))
        elif above in ("rooted_dirt", "moss_block") and r < 0.015:
            t.p(x, y, z, st("spore_blossom"))
    for (x, y, z) in INT:                                                            # glow lichen on walls
        if t.n(x, y, z) != "air" or rng.random() > 0.06: continue
        for (a, c, f) in ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")):
            if (x + a, y, z + c) not in INT and t.n(x + a, y, z + c) not in (None, "air"):
                props = {k: "false" for k in ("north", "south", "east", "west", "up", "down")}; props[f] = "true"
                t.p(x, y, z, st("glow_lichen", waterlogged="false", **props)); break
    # great roots crossing the caverns
    for (a, b) in (((C - 9, 9, C - 12), (C - 4, 1, C - 3)), ((C + 10, 8, C - 10), (C + 5, 1, C - 2)), ((C - 6, 10, C - 1), (C - 11, 1, C - 9)),
                   ((C - 17, 6, C + 8), (C - 11, 3, C + 3)), ((C + 18, 7, C + 4), (C + 12, 2, C + 9))):
        for (x, y, z) in line3(a, b):
            if (x, y, z) in INT or t.n(x, y, z) is not None:
                t.p(x, y, z, st("oak_wood", axis="y") if rng.random() < 0.6 else st("mangrove_roots", waterlogged="false"))
    # heart tree in the hall
    hx, hz = HALL[0], HALL[2]
    top = max(y for (x, y, z) in INT if (x, z) == (hx, hz))
    for y in range(1, top + 2):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                r_ = 1.6 + (1.4 if y <= 2 else 0) + (1.2 if y >= top - 1 else 0)
                if dx * dx + dz * dz <= r_ * r_:
                    t.p(hx + dx, y, hz + dz, st("oak_wood", axis="y") if (dx + dz + y) % 5 else st("mangrove_roots", waterlogged="false"))
    for y in (4, 7):
        t.p(hx, y, hz + 1, st("shroomlight")); t.p(hx + 1, y + 1, hz, st("shroomlight")); t.p(hx - 1, y - 1, hz, st("ochre_froglight", axis="y"))
    for ang in range(0, 360, 45):                                                     # buttress roots on the floor
        rad = math.radians(ang)
        for k in range(2, 7):
            x, z = hx + int(round(k * math.cos(rad))), hz + int(round(k * math.sin(rad)))
            y = 1 if k < 5 else 0
            if (x, y, z) in INT or y == 0: t.p(x, max(1, y), z, st("oak_wood", axis="x" if abs(math.cos(rad)) > 0.7 else "z")) if k < 5 else None
    t.p(hx, 1, hz + 2, *vault("south", f"{NS}:vault/forest_shrine"))
    t.p(hx, 2, hz + 2, st("oak_wood", axis="y")) if (hx, 2, hz + 2) in INT else None
    for y in (1, 2): t.p(hx, y, hz + 3, AIR)
    t.p(hx, 1, hz + 7, *trial_spawner("goblin_chief"))
    t.p(hx - 7, 1, hz + 1, *chest("east", LOOT_SHRINE)) if (hx - 7, 1, hz + 1) in INT else None
    t.p(hx + 7, 1, hz - 2, *barrel(LOOT_SHRINE)) if (hx + 7, 1, hz - 2) in INT else None
    for (x, z) in ((hx - 5, hz + 5), (hx + 5, hz + 5), (hx - 6, hz - 4), (hx + 6, hz - 4)):
        if (x, 1, z) in INT: t.p(x, 1, z, st("moss_block")); t.p(x, 2, z, st("flowering_azalea"))
    # goblin den
    dx_, dz_ = DEN[0], DEN[2]; fy = DEN[1] + 1
    t.p(dx_, fy, dz_, st("campfire", facing="north", lit="true", signal_fire="false", waterlogged="false"))
    for (a, c) in ((2, 0), (-2, 0), (0, 2), (0, -2), (2, 2)):
        if (dx_ + a, fy, dz_ + c) in INT: t.p(dx_ + a, fy, dz_ + c, st("bone_block", axis="y") if (a + c) % 4 else st("hay_block", axis="y"))
    t.p(dx_ - 4, fy, dz_ + 2, *trial_spawner("root_goblins")) if (dx_ - 4, fy, dz_ + 2) in INT else t.p(dx_ - 3, fy, dz_, *trial_spawner("root_goblins"))
    t.p(dx_ + 4, fy, dz_ - 2, *barrel(LOOT_SHRINE))
    for (a, c) in ((-3, -3), (3, 3), (-4, 1)):
        if (dx_ + a, fy, dz_ + c) in INT:
            t.p(dx_ + a, fy, dz_ + c, st("oak_fence")); t.p(dx_ + a, fy + 1, dz_ + c, skull(rng.randint(0, 15)))
    for (a, c) in ((1, -3), (-1, 3)):
        if (dx_ + a, fy, dz_ + c) in INT: t.p(dx_ + a, fy, dz_ + c, st("brown_carpet"))
    # spider nest
    nx_, nz_ = NEST[0], NEST[2]; fy = NEST[1] + 1
    for (x, y, z) in INT:
        if math.hypot(x - nx_, z - nz_) < 7.5 and y >= fy and t.n(x, y, z) == "air" and rng.random() < 0.12: t.p(x, y, z, st("cobweb"))
    t.p(nx_, fy, nz_, *trial_spawner("forest_beasts"))
    t.p(nx_ + 3, fy, nz_ + 2, *chest("west", LOOT_SHRINE)) if (nx_ + 3, fy, nz_ + 2) in INT else None
    for (a, c) in ((-3, 2), (2, -3)):
        if (nx_ + a, fy, nz_ + c) in INT: t.p(nx_ + a, fy, nz_ + c, st("cobweb")); t.p(nx_ + a, fy + 1, nz_ + c, st("cobweb"))
    if (nx_ - 2, fy, nz_ - 1) in INT: t.p(nx_ - 2, fy, nz_ - 1, skull(5))
    # ---- shaft inside the hollow stump
    sx, sz = BASE[0], BASE[2]
    spiral_down(t, sx, sz, U, BASE[1] + 1, "mossy_stone_brick", st("oak_log", axis="y"),
                wall=P(("rooted_dirt", 3), ("moss_block", 2), ("oak_wood", 2), ("mossy_cobblestone", 1)))
    for y in range(BASE[1] + 1, BASE[1] + 4):
        for (dx, dz) in ((0, -2), (-1, -2), (1, -2), (2, 0), (-2, 0)): t.p(sx + dx, y, sz + dz, AIR)
    for y in range(BASE[1] + 6, U, 4): t.p(sx + 2, y, sz, st("shroomlight")); t.p(sx - 2, y, sz + 1, st("shroomlight"))
    # ---- surface (floor y = U): stump + ring of ruined pillars
    cells = []
    for x in range(W):
        for z in range(W):
            d = math.hypot(x - sx, z - (sz - 4))
            if d > 15: continue
            cells.append((x, z))
            if max(abs(x - sx), abs(z - sz)) > 2: t.p(x, U, z, P(("grass_block", 5), ("moss_block", 3), ("podzol", 2), ("rooted_dirt", 1), ("mossy_cobblestone", 1)))
            for y in range(U + 1, U + 4):
                if max(abs(x - sx), abs(z - sz)) > 2: t.p(x, y, z, AIR)
    foundation(t, cells, U, 3, st("dirt"))
    for x in range(sx - 6, sx + 7):                                                   # hollow stump
        for z in range(sz - 6, sz + 7):
            d = math.hypot(x - sx, z - sz)
            if 3.3 < d <= 5.2:
                h = 5 + int(3 * (1 + math.sin(math.atan2(z - sz, x - sx) * 3 + 1))) + rng.randint(0, 1)
                for y in range(U - 1, U + h): t.p(x, y, z, st("oak_wood", axis="y") if (x * 3 + z + y) % 7 else st("moss_block"))
                if rng.random() < 0.4: t.p(x, U + h, z, st("moss_carpet"))
            elif 2.5 < d <= 3.3:
                for y in range(U + 1, U + 9): t.p(x, y, z, AIR)
                t.p(x, U, z, st("moss_block"))
    for y in range(U + 1, U + 4):                                                     # doorway into the stump (south)
        for x in (sx - 1, sx, sx + 1):
            for z in range(sz + 3, sz + 6): t.p(x, y, z, AIR)
    for ang in range(0, 360, 45):                                                     # surface roots
        rad = math.radians(ang + 20)
        for k in range(5, 10):
            x, z = sx + int(round(k * math.cos(rad))), sz + int(round(k * math.sin(rad)))
            if 85 <= ang + 20 <= 110: continue
            t.p(x, U + (1 if k < 8 else 0), z, st("oak_wood", axis="x" if abs(math.cos(rad)) > 0.7 else "z"))
    for a in range(0, 360, 40):                                                       # ruined pillars
        rad = math.radians(a)
        x, z = sx + int(round(12 * math.cos(rad))), (sz - 4) + int(round(11 * math.sin(rad)))
        if not t.inb(x, U, z): continue
        h = rng.randint(2, 6)
        for y in range(U + 1, U + 1 + h): t.p(x, y, z, st("mossy_stone_bricks") if rng.random() < 0.6 else st("stone_bricks"))
        if h >= 5: t.p(x, U + h + 1, z, slab("mossy_stone_brick"))
        t.p(x, U + 1 + h - 1, z + 1, st("vine", east="false", north="true", south="false", west="false", up="false")) if t.inb(x, U + h, z + 1) else None
    for (x, z) in ((sx - 8, sz - 9), (sx + 8, sz - 10)):                                # fallen column
        for k in range(4): t.p(x + k, U + 1, z, st("mossy_stone_bricks") if k % 2 else st("stone_bricks"))
    t.p(sx, U + 1, sz - 10, st("lectern", facing="south", has_book="false", powered="false"))
    t.finalize()
    return t, U


# ================================================================ register
for (name, fn, proc, biomes, spacing, sep, salt) in (
        ("abandoned_observatory", build_observatory, f"{NS}:observatory_decay",
         [B["crystal"], B["jade"], B["frost"], "minecraft:meadow", "minecraft:windswept_hills", "minecraft:grove", "minecraft:snowy_slopes",
          "minecraft:stony_peaks", "minecraft:windswept_gravelly_hills", "minecraft:cherry_grove", "minecraft:windswept_forest",
          "minecraft:savanna_plateau", "minecraft:snowy_plains"], 13, 5, 1709425613),
        ("forgotten_crypt", build_crypt, f"{NS}:crypt_decay",
         [B["marsh"], B["crimson"], "minecraft:dark_forest", "minecraft:taiga", "minecraft:snowy_taiga", "minecraft:old_growth_pine_taiga",
          "minecraft:old_growth_spruce_taiga", "minecraft:swamp", "minecraft:pale_garden", "minecraft:birch_forest", "minecraft:plains"], 20, 8, 1306784521),
        ("flame_forge", build_forge, f"{NS}:forge_decay", [B["volcano"]], 9, 3, 66120931),
        ("root_sanctum", build_sanctum, f"{NS}:sanctum_decay",
         [B["forest"], "minecraft:forest", "minecraft:flower_forest", "minecraft:old_growth_birch_forest", "minecraft:dark_forest"], 18, 7, 88130457)):
    tpl, depth = fn()
    DUNGEON_TPL[name] = tpl
    sub_ = {"abandoned_observatory": "tower", "forgotten_crypt": "crypt", "flame_forge": "forge", "root_sanctum": "sanctum"}[name]
    put(f"data/{NS}/structure/{name}/{sub_}.nbt", tpl.to_nbt())
    STRUCT[name] = ([f"{name}/{sub_}"], proc, biomes, "surface_structures", "none", -(depth + 1), spacing, sep, salt)
put(f"data/{NS}/worldgen/processor_list/sanctum_decay.json", {"processors": [{"processor_type": "minecraft:rule", "rules": [
    {"input_predicate": {"predicate_type": "minecraft:random_block_match", "block": "minecraft:stone_bricks", "probability": 0.35},
     "location_predicate": {"predicate_type": "minecraft:always_true"}, "output_state": st("mossy_stone_bricks")},
    {"input_predicate": {"predicate_type": "minecraft:random_block_match", "block": "minecraft:mossy_stone_bricks", "probability": 0.2},
     "location_predicate": {"predicate_type": "minecraft:always_true"}, "output_state": st("cracked_stone_bricks")}]}]})
