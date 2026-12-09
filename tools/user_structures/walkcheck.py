"""Rough walkability check: can a player (1x2, jump 1, fall <=3) get from outside the gate to every chest / spawner / vault?"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import observatory as O

PASS = {"air", "carpet", "candle", "cluster", "bud", "lantern", "chain", "cobweb", "vine", "grass", "fern", "lichen", "rod",
        "water", "lily", "button", "torch"}


def make(t):
    G0 = t.ground

    def name(x, y, z):
        if not t.inb(x, y, z):
            return "air" if y > G0 else "stone"
        n = t.n(x, y, z)
        if n is None: return "air" if y > G0 else "stone"
        return n

    def passable(x, y, z):
        n = name(x, y, z)
        return bool(PASS & set(n.split('_')))

    def valid(x, y, z):
        return passable(x, y, z) and passable(x, y + 1, z) and not passable(x, y - 1, z) and "water" not in name(x, y - 1, z)
    return name, passable, valid


def reach(t, start):
    name, passable, valid = make(t)
    seen = {start}
    q = collections.deque([start])
    while q:
        x, y, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            for dy in (1, 0, -1, -2, -3):
                ny = y + dy
                if not (-3 <= nx < t.size[0] + 3 and -3 <= nz < t.size[2] + 3 and -3 <= ny < t.size[1]): continue
                if (nx, ny, nz) in seen or not valid(nx, ny, nz): continue
                if dy == 1 and not passable(x, y + 2, z) and 'stairs' not in name(nx, y, nz) and 'slab' not in name(nx, y, nz): continue
                if dy < 0:
                    # must be able to walk off: cells above the drop are free
                    if not all(passable(nx, y + k, nz) for k in range(0, 2)): continue
                if dy == 0 or dy == 1:
                    pass
                seen.add((nx, ny, nz)); q.append((nx, ny, nz))
    return seen


def targets(t):
    out = []
    for (x, y, z), b in t.b.items():
        n = b.name[10:]
        if n in ("chest", "barrel", "vault", "trial_spawner"):
            out.append((n, (x, y, z), b.nbt.get("normal_config") or b.nbt.get("LootTable") if b.nbt else ""))
    return out


def check(t, verbose=True, start=None):
    name, passable, valid = make(t)
    start = start or (O.C, O.G0 + 1, O.W - 1)
    assert valid(*start), "start invalid"
    R = reach(t, start)
    bad = []
    for n, (x, y, z), info in targets(t):
        ok = any((x + dx, y, z + dz) in R for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        above = name(x, y + 1, z)
        blocked = n in ("chest", "barrel") and not passable(x, y + 1, z) and n == "chest"
        if verbose: print(f"{'OK ' if ok and not blocked else 'BAD'} {n:13s} {(x,y,z)} {info} {'BLOCKED-ABOVE ' + above if blocked else ''}")
        if not ok or blocked: bad.append((n, (x, y, z)))
    return R, bad


if __name__ == "__main__":
    t = O.build_all()
    R, bad = check(t)
    print(len(R), "reachable standing cells;", len(bad), "problems")
    ys = collections.Counter(p[1] for p in R)
    print("heights reached:", min(ys), "..", max(ys))
