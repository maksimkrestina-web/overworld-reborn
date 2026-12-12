#!/usr/bin/env python3
"""Animations of the Colossus's newer attacks, built from poses of the hand-made ones.

Run from anywhere:  python3 tools/colossus_anims.py
Adds leap_slam, skyfall, vortex and prison to the animation file (both the resource and the copy in
tools/overrides, which worldgen.py copies over the resources). Safe to run again.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = "assets/overworld_reborn/geckolib/animations/entity/amethyst_colossus.animation.json"
FILES = [os.path.join(ROOT, "src/main/resources", PATH), os.path.join(ROOT, "tools/overrides", PATH)]
PREFIX = "animation.amethyst_colossus."
CHANNELS = ("rotation", "position", "scale")


def value(v):
    if isinstance(v, list):
        return v
    return v.get("vector", v.get("post"))


def sample(channel, t, default):
    if channel is None:
        return default
    if isinstance(channel, list):
        return channel
    if "vector" in channel:
        return channel["vector"]
    keys = sorted((float(k), value(v)) for k, v in channel.items())
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            f = (t - t0) / (t1 - t0)
            return [x + (y - x) * f for x, y in zip(a, b)]
    return keys[-1][1]


def build(anims, length, keys, tweak=None):
    """keys: (time, source animation, time in the source). Smooth in-between frames every 0.1 s."""
    poses = [(t, anims[PREFIX + name]["bones"], at) for t, name, at in keys]
    used = {(bone, ch) for _, bones, _ in poses for bone, chans in bones.items() for ch in chans
            if ch in CHANNELS and not bone.startswith(("orbit", "shard"))}

    def pose(i, bone, ch):
        default = [1.0, 1.0, 1.0] if ch == "scale" else [0.0, 0.0, 0.0]
        _, bones, at = poses[i]
        return sample(bones.get(bone, {}).get(ch), at, default)

    times = sorted({round(i * 0.1, 3) for i in range(int(round(length * 10)) + 1)} | {k[0] for k in keys})
    out = {}
    for bone, ch in sorted(used):
        frames = {}
        for t in times:
            i = max(n for n in range(len(poses)) if poses[n][0] <= t + 1e-6)
            if i == len(poses) - 1:
                v = pose(i, bone, ch)
            else:
                f = (t - poses[i][0]) / (poses[i + 1][0] - poses[i][0])
                f = f * f * (3 - 2 * f)
                a, b = pose(i, bone, ch), pose(i + 1, bone, ch)
                v = [x + (y - x) * f for x, y in zip(a, b)]
            if tweak:
                v = tweak(bone, ch, t, list(v))
            frames[f"{t:g}"] = [round(x, 3) for x in v]
        out.setdefault(bone, {})[ch] = frames
    return {"animation_length": length, "loop": False, "bones": out}


def shake(start, end, bones, amount):
    def tweak(bone, ch, t, v):
        if ch == "rotation" and bone in bones and start <= t <= end:
            v[2] += amount if int(round(t * 10)) % 2 else -amount
        return v
    return tweak


def fists_up(bone, ch, v):
    """The slam wind-up throws the arms far behind the back; held for long it reads as a tilted plank."""
    if ch == "rotation" and bone.startswith("arm_"):
        v[0] = max(v[0], -145.0)
    if ch == "rotation" and bone.startswith("forearm_"):
        v[0] = max(v[0], -12.0)
    if ch == "rotation" and bone == "chest":
        v[0] = max(v[0], -4.0)
    return v


def raised(bone, ch, t, v):
    v = fists_up(bone, ch, v)
    if ch == "rotation" and bone.startswith("shin_") and v[0] > 8:
        v[0] = 8.0       # feet stay flat on the floor
    return v


def tucked_legs(bone, ch, t, v):
    """Knees up while in the air."""
    v = fists_up(bone, ch, v)
    k = max(0.0, 1.0 - abs(t - 1.05) / 0.45)
    if ch == "rotation" and bone.startswith("leg_"):
        v[0] -= 45 * k
    if ch == "rotation" and bone.startswith("shin_"):
        v[0] += 70 * k
    return v


def chain(*tweaks):
    def tweak(bone, ch, t, v):
        for f in tweaks:
            v = f(bone, ch, t, v)
        return v
    return tweak


def main():
    with open(FILES[0], encoding="utf-8") as f:
        data = json.load(f)
    anims = data["animations"]
    idle = ("idle", 0.0)
    made = {
        # crouch, airborne with both fists overhead, crash down at 1.6 s, recover
        "leap_slam": build(anims, 2.6, [(0.0, *idle), (0.45, "dash_windup", 0.85), (0.75, "attack_slam", 0.85), (1.45, "attack_slam", 0.85),
                                        (1.6, "attack_slam", 1.2), (2.05, "attack_slam", 1.75), (2.6, *idle)], tucked_legs),
        # both arms to the sky, calling the crystals down
        "skyfall": build(anims, 3.5, [(0.0, *idle), (0.6, "attack_slam", 0.85), (2.7, "attack_slam", 0.85), (3.0, "roar", 0.8),
                                      (3.5, *idle)], chain(raised, shake(0.7, 2.7, ("arm_l", "arm_r", "chest"), 2.5))),
        # chest doors open and pull, then the arms rise and slam at 3.1 s
        "vortex": build(anims, 4.0, [(0.0, *idle), (0.7, "laser", 1.2), (2.4, "laser", 2.2), (2.85, "attack_slam", 0.85),
                                     (3.1, "attack_slam", 1.2), (3.45, "attack_slam", 1.75), (4.0, *idle)], shake(0.8, 2.4, ("chest", "waist"), 1.2)),
        # one fist raised, clenched into the floor at 2.0 s
        "prison": build(anims, 3.0, [(0.0, *idle), (0.5, "attack_melee_r", 0.45), (1.8, "attack_melee_r", 0.45), (2.0, "attack_melee_r", 0.7),
                                     (2.4, "attack_melee_r", 0.85), (3.0, *idle)], shake(0.6, 1.8, ("arm_r", "forearm_r"), 1.5)),
    }
    for name, anim in made.items():
        anims[PREFIX + name] = anim
    fists = lambda bone, ch, t, v: fists_up(bone, ch, v)
    # tear a boulder out of the floor, lift it overhead and hurl it
    made["boulder_throw"] = build(anims, 3.0, [(0.0, *idle), (0.5, "attack_slam", 1.2), (1.0, "skyfall", 1.5), (1.7, "skyfall", 1.5),
                                               (1.85, "attack_slam", 1.2), (2.4, "attack_slam", 1.75), (3.0, *idle)], fists)
    # both fists driven into the floor and held there while the crystal forest grows
    made["forest"] = build(anims, 4.5, [(0.0, *idle), (0.5, "attack_slam", 0.85), (0.8, "attack_slam", 1.2), (3.6, "attack_slam", 1.2),
                                        (4.0, "attack_slam", 1.75), (4.5, *idle)], chain(fists, shake(0.9, 3.5, ("chest", "arm_l", "arm_r"), 1.5)))
    for name, anim in made.items():
        anims[PREFIX + name] = anim
    for path in FILES:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
