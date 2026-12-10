"""Tiny re-implementation of the jigsaw assembler (just enough to preview a village layout and to verify that the connectors fit)."""
import random, sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import observatory as O
import village_pieces as VP, village_streets as VS
from village_pools import *
from village_pools import projection_of
from village_lib import DIRV, OPP, st, Blk

CW = {"north": "east", "east": "south", "south": "west", "west": "north"}


def rot_dir(d, r):
    for _ in range(r % 4): d = CW[d]
    return d


def rot_xz(x, z, sx, sz, r):
    for _ in range(r % 4):
        x, z = sz - 1 - z, x
        sx, sz = sz, sx
    return x, z, sx, sz


class Placed:
    def __init__(self, name, tpl, rot, ox, oy, oz, depth, parent, used=None):
        self.name, self.tpl, self.rot, self.o, self.depth, self.parent = name, tpl, rot, (ox, oy, oz), depth, parent
        self.used = used
        sx, sy, sz = tpl.size
        _, _, rsx, rsz = rot_xz(0, 0, sx, sz, rot)
        self.box = (ox, oz, ox + rsx - 1, oz + rsz - 1)
        self.rsize = (rsx, sy, rsz)

    def jigs(self):
        sx, sy, sz = self.tpl.size
        out = []
        for (x, y, z, f, name, target, pool) in self.tpl.jigsaws:
            if self.used == (x, y, z): continue
            rx, rz, _, _ = rot_xz(x, z, sx, sz, self.rot)
            out.append(((self.o[0] + rx, self.o[1] + y, self.o[2] + rz), rot_dir(f, self.rot), name, target, pool, (x, y, z)))
        return out


def overlap(a, b):
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


def assemble(seed, templates, size=SIZE, maxd=MAX_DIST, hm=12):
    rng = random.Random(seed)
    placed, log = [], []
    # start piece
    name = rng.choice([e[0] for e in POOLS[START_POOL][1]])
    tpl = templates[name]
    rot = rng.randrange(4)
    sx, sy, sz = tpl.size
    start = Placed(name, tpl, rot, 0, 0, 0, 0, None)
    # centre the start piece on (0, 0)
    ox = -start.rsize[0] // 2; oz = -start.rsize[2] // 2
    start = Placed(name, tpl, rot, ox, 0, oz, 0, None)
    placed.append(start)
    cx0, cz0 = ox + start.rsize[0] // 2, oz + start.rsize[2] // 2
    queue = [start]
    failures = []
    while queue:
        p = queue.pop(0)
        if p.depth >= size: continue
        jl = p.jigs(); rng.shuffle(jl)
        for (wpos, f, jname, jtarget, jpool, lpos) in jl:
            pool_name = jpool.split("/")[-1]
            if jpool == "minecraft:empty": continue
            if pool_name not in POOLS:
                failures.append((p.name, lpos, f"unknown pool {jpool}")); continue
            fb = POOLS[pool_name][0]
            def expand(pn):
                lst = [e[0] for e in POOLS[pn][1] for _ in range(e[1])]
                rng.shuffle(lst)
                out = []
                for n in lst:
                    if n not in out: out.append(n)
                return out
            cands = []
            if p.depth + 1 <= size:
                if p.depth + 1 < size: cands += expand(pool_name)
                if fb: cands += expand(fb)
            else:
                if fb: cands += expand(fb)
            dx, _, dz = DIRV[f]
            target = (wpos[0] + dx, wpos[1], wpos[2] + dz)
            done = False
            for cn in cands:
                ct = templates[cn]
                rots = list(range(4)); rng.shuffle(rots)
                for r in rots:
                    sx2, sy2, sz2 = ct.size
                    for (x, y, z, cf, cname, ctarget, cpool) in ct.jigsaws:
                        if cname != jtarget: continue
                        if rot_dir(cf, r) != OPP[f]: continue
                        rx, rz, rsx, rsz = rot_xz(x, z, sx2, sz2, r)
                        ox, oz = target[0] - rx, target[2] - rz
                        box = (ox, oz, ox + rsx - 1, oz + rsz - 1)
                        if any(overlap(box, q.box) for q in placed): continue
                        if box[0] < cx0 - maxd or box[2] > cx0 + maxd or box[1] < cz0 - maxd or box[3] > cz0 + maxd: continue
                        np_ = Placed(cn, ct, r, ox, 0, oz, p.depth + 1, p, used=(x, y, z))
                        placed.append(np_); queue.append(np_); done = True; break
                    if done: break
                if done: break
            if not done: failures.append((p.name, lpos, "no piece fits"))
    return placed, failures


def compose(placed, hm=10):
    minx = min(p.box[0] for p in placed) - 2; minz = min(p.box[1] for p in placed) - 2
    maxx = max(p.box[2] for p in placed) + 2; maxz = max(p.box[3] for p in placed) + 2
    sx, sz = maxx - minx + 1, maxz - minz + 1
    t = O.T(sx, 40, sz, 1, ground=hm - 1)
    for x in range(sx):
        for z in range(sz):
            t.p(x, hm - 2, z, st("dirt")); t.p(x, hm - 1, z, st("grass_block", snowy=False))
    for p in placed:
        tpl = p.tpl
        yo = {"plaza": VS.GC, "street": 0}.get(p.name, None)
        proj = projection_of(p.name)
        base = (VS.GC if p.name == "plaza" else 0 if proj == "terrain_matching" else VP.G)
        oy = hm - 1 - base
        sx0, sy0, sz0 = tpl.size
        for (x, y, z), b in tpl.b.items():
            rx, rz, _, _ = rot_xz(x, z, sx0, sz0, p.rot)
            if b.name == "minecraft:jigsaw": continue
            t.p(p.box[0] - minx + rx - (0), oy + y, p.box[1] - minz + rz, b)
    return t, (minx, minz)
