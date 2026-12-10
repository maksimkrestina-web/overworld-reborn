"""Textured preview of exported GeckoLib models (reads geo.json + png, box UV, GeckoLib rotation convention).
Usage: python3 geo_render.py name1,name2 out.png [yaw]"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ASSETS as ROOT


def rmat(rx, ry, rz):
    """GeckoLib: baked (-rx,-ry,rz) in x-mirrored space, applied Z*Y*X  ==  Z(-rz) Y(ry) X(-rx) in Bedrock space."""
    a, b, c = math.radians(-rx), math.radians(ry), math.radians(-rz)
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def faces_of(cube):
    (x0, y0, z0), (w, h, d) = cube["origin"], cube["size"]
    u, v = cube.get("uv", [0, 0])
    x1, y1, z1 = x0 + w, y0 + h, z0 + d
    P = lambda x, y, z: np.array([x, y, z], float)
    # corners listed top-left, top-right, bottom-right, bottom-left as seen from outside; uv rect (u0,v0,w,h)
    return [
        ([P(x1, y1, z0), P(x0, y1, z0), P(x0, y0, z0), P(x1, y0, z0)], (u + d, v + d, w, h)),            # north (front, -z)
        ([P(x0, y1, z1), P(x1, y1, z1), P(x1, y0, z1), P(x0, y0, z1)], (u + 2 * d + w, v + d, w, h)),    # south
        ([P(x1, y1, z1), P(x1, y1, z0), P(x1, y0, z0), P(x1, y0, z1)], (u, v + d, d, h)),                # +x side
        ([P(x0, y1, z0), P(x0, y1, z1), P(x0, y0, z1), P(x0, y0, z0)], (u + d + w, v + d, d, h)),        # -x side
        ([P(x1, y1, z1), P(x0, y1, z1), P(x0, y1, z0), P(x1, y1, z0)], (u + d, v, w, d)),                # up
        ([P(x1, y0, z0), P(x0, y0, z0), P(x0, y0, z1), P(x1, y0, z1)], (u + d + w, v, w, d)),            # down
    ]


def load(name):
    g = json.load(open(f"{ROOT}/geckolib/models/entity/{name}.geo.json"))["minecraft:geometry"][0]
    tex = Image.open(f"{ROOT}/textures/entity/{name}.png").convert("RGBA")
    return g, tex


def world_faces(g):
    bones = {b["name"]: b for b in g["bones"]}

    def chain(p, bname):
        while bname:
            b = bones[bname]
            piv = np.array(b.get("pivot", [0, 0, 0]), float)
            r = b.get("rotation")
            if r: p = piv + rmat(*r) @ (p - piv)
            bname = b.get("parent")
        return p
    out = []
    for b in g["bones"]:
        for c in b.get("cubes", []):
            for corners, uvr in faces_of(c):
                if c.get("rotation"):
                    cp = np.array(c.get("pivot", [0, 0, 0]), float)
                    corners = [cp + rmat(*c["rotation"]) @ (q - cp) for q in corners]
                out.append(([chain(q, b["name"]) for q in corners], uvr))
    return out


def render(name, size=360, yaw=-30, pitch=12, img=None, ox=0):
    g, tex = load(name)
    fs = world_faces(g)
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    def cam(p):   # camera in front (-z side), rotated by yaw then pitched down
        x, y, z = p
        x, z = x * cy - z * sy, x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        return np.array([x, y, z])
    allp = np.array([cam(q) for f, _ in fs for q in f])
    lo, hi = allp.min(0), allp.max(0)
    scale = (size - 40) / max(hi[0] - lo[0], hi[1] - lo[1], 1)
    cx = (lo[0] + hi[0]) / 2
    W = size
    if img is None:
        img = Image.new("RGBA", (W, W), (40, 42, 52, 255))
    d = ImageDraw.Draw(img)
    S = lambda q: (ox + W / 2 - (q[0] - cx) * scale, W - 20 - (q[1] - lo[1]) * scale)
    polys = []
    tw, th = tex.size
    tsx, tsy = tw / g["description"]["texture_width"], th / g["description"]["texture_height"]
    for corners, (u0, v0, uw, vh) in fs:
        c = [cam(q) for q in corners]
        n = np.cross(c[1] - c[0], c[3] - c[0])
        if n[2] < 1e-6: continue                                    # back face (camera looks toward +z)
        depth = sum(q[2] for q in c) / 4
        polys.append((depth, c, (u0, v0, uw, vh)))
    quads = []
    for depth, c, (u0, v0, uw, vh) in polys:
        nu, nv = max(1, int(abs(uw))), max(1, int(abs(vh)))
        for i in range(nu):
            for j in range(nv):
                def at(a, b):
                    top = c[0] + (c[1] - c[0]) * a
                    bot = c[3] + (c[2] - c[3]) * a
                    return top + (bot - top) * b
                q = [at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)]
                tx, ty = int((u0 + (i + 0.5) * int(uw) / nu) * tsx), int((v0 + (j + 0.5) * int(vh) / nv) * tsy)
                if not (0 <= tx < tw and 0 <= ty < th): continue
                col = tex.getpixel((tx, ty))
                if col[3] < 10: continue
                quads.append((sum(p[2] for p in q) / 4, q, col))
    quads.sort(key=lambda t: -t[0])
    for _, q, col in quads:
        d.polygon([S(p) for p in q], fill=col[:3] + (255,))
    return img


if __name__ == "__main__":
    names = sys.argv[1].split(",")
    yaw = float(sys.argv[3]) if len(sys.argv) > 3 else -30
    size = 300
    out = Image.new("RGBA", (size * len(names), size * 2), (40, 42, 52, 255))
    for i, n in enumerate(names):
        render(n, size, yaw, 10, out, i * size)
        tmp = Image.new("RGBA", (size, size), (34, 36, 46, 255))
        render(n, size, yaw + 180, 10, tmp)
        out.paste(tmp, (i * size, size))
    out.save(sys.argv[2])
