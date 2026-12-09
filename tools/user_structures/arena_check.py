#!/usr/bin/env python3
"""Rough walkability / integration check of the Colossus arena (no Minecraft needed).

Walks a 1x2 player (jump +1, fall <=3) from outside the south gate and verifies that
  * the lodestone, the four pylon cells, the vault, every chest and barrel can be reached,
  * the cells the mod needs are free (lodestone head-room, pylon cells + 3 cells above them, chest lids),
  * nothing but air / altar clusters stands on the fight floor except the intended cover obelisks.
Usage: python3 arena_check.py
"""
import collections, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arena as A
import walkcheck as WC


def main():
    t = A.build()
    name, passable, valid = WC.make(t)
    F, C = A.F, A.C
    start = (C, F, A.W + 1)
    assert valid(*start), "start outside the gate is not a valid standing cell"
    R = WC.reach(t, start)
    problems = []

    def near(x, y, z, dy=(-1, 0, 1), dh=1):
        return any((x + a, y + d, z + b) in R for a in range(-dh, dh + 1) for b in range(-dh, dh + 1) for d in dy)

    def report(ok, what):
        print(("OK  " if ok else "BAD ") + what)
        if not ok: problems.append(what)

    # --- lodestone / altar
    report(t.n(C, F + 1, C) == "lodestone", "lodestone at centre (C, F+1, C)")
    report(all(t.n(C, F + 2 + k, C) in (None, "air") for k in range(6)), "6 free cells above the lodestone (Colossus spawn)")
    report(near(C, F + 1, C, dh=3), "altar reachable")
    # --- pylon cells
    for sx in (-6, 6):
        for sz in (-6, 6):
            x, z = C + sx, C + sz
            free = all(t.n(x, F + 1 + k, z) in (None, "air") for k in range(4))
            below = t.n(x, F, z)
            report(free and below in ("polished_tuff", "chiseled_tuff_bricks"), f"pylon cell {(x, F + 1, z)}: air above flush pad ({below})")
            report((x, F + 1, z) in R, f"pylon cell {(x, F + 1, z)} reachable")
    # --- loot
    n_chest = n_barrel = n_vault = 0
    for (x, y, z), b in sorted(t.b.items()):
        n = b.name[10:]
        if n in ("chest", "barrel", "vault"):
            ok = near(x, y, z)
            if n == "chest":
                n_chest += 1
                ok = ok and name(x, y + 1, z) == "air"
            elif n == "barrel": n_barrel += 1
            else: n_vault += 1
            nbt = b.nbt or {}
            loot = nbt.get("LootTable") or (nbt.get("config") or {}).get("loot_table")
            report(ok, f"{n:6s} {(x, y, z)} {loot}")
    report(n_vault == 1 and n_chest >= 3 and n_barrel >= 2, f"counts: vault={n_vault} chests={n_chest} barrels={n_barrel}")
    # --- fight floor must be flat, solid and clean
    bad = []
    for x in range(A.W):
        for z in range(A.W):
            d, _, dx, dz = A.polar(x, z)
            if d <= A.R_CLEAR:
                if name(x, F, z) in ("air", "water") or passable(x, F, z): bad.append(("hole", (x, F, z)))
                above = [(y, name(x, y, z)) for y in range(F + 1, F + 15) if name(x, y, z) not in ("air",)]
                for y, n in above:
                    if n in ("lodestone", "amethyst_cluster") and (x, z) == (C, C) or (n == "amethyst_cluster" and (abs(dx), abs(dz)) in ((2, 0), (0, 2))): continue
                    bad.append((n, (x, y, z)))
    cover = collections.Counter(n for n, _ in bad)
    print("fight-floor obstacles by type:", dict(cover))
    obelisk_ok = all(n in ("polished_tuff", "tuff_bricks", "chiseled_tuff_bricks", "tuff_brick_slab", "tuff_brick_stairs", "amethyst_block",
                           "budding_amethyst", "amethyst_cluster", "large_amethyst_bud", "medium_amethyst_bud", "small_amethyst_bud") for n, _ in bad)
    report(obelisk_ok and not any(n == "hole" for n, _ in bad), "fight floor: no holes, only the 8 intended cover obelisks stand on it")
    # --- every standing cell of the fight floor reachable
    unreachable = [(x, z) for x in range(A.W) for z in range(A.W)
                   if A.polar(x, z)[0] <= A.R_CLEAR and valid(x, F + 1, z) and (x, F + 1, z) not in R]
    report(not unreachable, f"all free floor cells reachable ({len(unreachable)} unreachable)")
    ys = collections.Counter(p[1] for p in R)
    print(len(R), "reachable standing cells, heights", min(ys), "..", max(ys))
    print("PROBLEMS:", len(problems))
    return problems


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
