import sys, math
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from models import build, faces, hexc

NAMES = sys.argv[1].split(",")


def rot(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def world(m, pname):
    p = m.index[pname]
    R = rot(*p["rot"])
    T = np.array(p["pivot"], dtype=float)
    if p["parent"]:
        PR, PT = world(m, p["parent"])
        return PR @ R, PT + PR @ T
    return R, T


fig = plt.figure(figsize=(4 * len(NAMES), 5))
for k, n in enumerate(NAMES):
    m = build(n)
    tex = m.paint()
    ax = fig.add_subplot(1, len(NAMES), k + 1, projection="3d")
    polys, cols = [], []
    for p in m.parts:
        R, T = world(m, p["name"])
        for c in p["cubes"]:
            x0, y0, z0 = c["from"]
            w, h, d = c["size"]
            corners = np.array([[x0 + dx * w, y0 + dy * h, z0 + dz * d] for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)])
            wc = (R @ corners.T).T + T
            wc = np.stack([wc[:, 0], wc[:, 2], -wc[:, 1]], axis=1)  # x, z, up
            fl = faces(c)
            fidx = {"front": [0, 2, 6, 4], "back": [1, 3, 7, 5], "top": [0, 1, 5, 4], "bottom": [2, 3, 7, 6], "right": [0, 1, 3, 2], "left": [4, 5, 7, 6]}
            for fn, ids in fidx.items():
                u, v, fw, fh = fl[fn]
                px = tex.getpixel((min(tex.width - 1, u + fw // 2), min(tex.height - 1, v + fh // 2)))
                polys.append([wc[i] for i in ids])
                cols.append(tuple(x / 255 for x in px[:3]))
    pc = Poly3DCollection(polys, facecolors=cols, edgecolors=(0, 0, 0, 0.25), linewidths=0.3)
    ax.add_collection3d(pc)
    allp = np.concatenate([np.array(pp) for pp in polys])
    mn, mx = allp.min(0), allp.max(0)
    c = (mn + mx) / 2
    r = (mx - mn).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.view_init(int(sys.argv[3]) if len(sys.argv)>3 else 18, int(sys.argv[4]) if len(sys.argv)>4 else -125)
    ax.set_title(n)
    ax.axis("off")
plt.tight_layout()
plt.savefig(sys.argv[2], dpi=70)
