def bbox(m):
    P = {p["name"]: p for p in m.parts}
    def absp(p):
        x, y, z = p["pivot"]
        while p["parent"]:
            p = P[p["parent"]]; x += p["pivot"][0]; y += p["pivot"][1]; z += p["pivot"][2]
        return x, y, z
    lo = [1e9] * 3; hi = [-1e9] * 3
    for p in m.parts:
        ax, ay, az = absp(p)
        for c in p["cubes"]:
            f = c["from"]; s = c["size"]
            for i, (a, b) in enumerate(((ax + f[0], ax + f[0] + s[0]), (ay + f[1], ay + f[1] + s[1]), (az + f[2], az + f[2] + s[2]))):
                lo[i] = min(lo[i], a); hi[i] = max(hi[i], b)
    return lo, hi


def dims(m):
    """width, height (blocks) at scale 1; model ground is y=24"""
    lo, hi = bbox(m)
    return max(hi[0] - lo[0], hi[2] - lo[2]) / 16, (24 - lo[1]) / 16, (hi[0] - lo[0]) / 16
