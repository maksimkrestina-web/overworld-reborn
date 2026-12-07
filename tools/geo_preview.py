import sys, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import geo_mobs
from models import hexc

def rot(rx, ry, rz):
    rx, ry, rz = [math.radians(a) for a in (rx, ry, rz)]
    X = np.array([[1,0,0],[0,math.cos(rx),-math.sin(rx)],[0,math.sin(rx),math.cos(rx)]])
    Y = np.array([[math.cos(ry),0,math.sin(ry)],[0,1,0],[-math.sin(ry),0,math.cos(ry)]])
    Z = np.array([[math.cos(rz),-math.sin(rz),0],[math.sin(rz),math.cos(rz),0],[0,0,1]])
    return Z @ Y @ X

def draw(ax, g):
    parts = {p["name"]: p for p in g.m.parts}
    def world(name, pt):
        p = parts[name]; piv = np.array(p["pivot"], float)
        rx, ry, rz = g.rot[name]; pt = rot(-rx, ry, -rz) @ (np.array(pt, float) - piv) + piv
        return world(p["parent"], pt) if p["parent"] else pt
    for p in g.m.parts:
        for c in p["cubes"]:
            o = np.array(c["from"], float); s = np.array(c["size"], float)
            corners = [o + s * np.array(b) for b in [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]
            w = [world(p["name"], v) for v in corners]
            faces = [[w[i] for i in f] for f in [(0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,3,7,4)]]
            col = np.array(hexc(c["col"])) / 255
            faces = [[(v[0], v[2], v[1]) for v in f] for f in faces]
            ax.add_collection3d(Poly3DCollection(faces, facecolor=col, edgecolor=(0,0,0,0.3), linewidths=0.3))

names = sys.argv[1].split(",")
fig = plt.figure(figsize=(3.2 * len(names), 3.6))
for i, n in enumerate(names):
    g = geo_mobs.BUILDERS[n]()
    ax = fig.add_subplot(1, len(names), i + 1, projection="3d")
    draw(ax, g)
    R = 24 if n not in ("snow_troll", "beastfolk", "beastfolk_warrior", "scarecrow", "bog_lurker") else 26
    R = 36 if n in ("forgotten_king", "goblin_chieftain", "forge_keeper", "star_warden") else R
    ax.set_xlim(-R/1.5, R/1.5); ax.set_ylim(-R/1.5, R/1.5); ax.set_zlim(0, R * 1.4)
    ax.view_init(elev=12, azim=-120); ax.set_axis_off(); ax.set_title(n, fontsize=8)
    ax.set_box_aspect((1, 1, 1.4))
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=90)
