"""Downloads the Minecraft client jar named in paths.MC_VERSION from Mojang and unpacks the parts the generators read
(assets/minecraft/textures and data/minecraft) into tools/.cache/vanilla/<version>/ (git-ignored).

Usage: python3 tools/fetch_vanilla.py
"""
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import MC_VERSION, VANILLA

MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
KEEP = ("assets/minecraft/textures/", "data/minecraft/")


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def main():
    if os.path.isdir(os.path.join(VANILLA, "assets")) and os.path.isdir(os.path.join(VANILLA, "data")):
        print("already unpacked:", VANILLA)
        return
    versions = json.loads(get(MANIFEST))["versions"]
    entry = next((v for v in versions if v["id"] == MC_VERSION), None)
    if entry is None:
        sys.exit(f"error: Minecraft {MC_VERSION} is not in Mojang's version manifest")
    client = json.loads(get(entry["url"]))["downloads"]["client"]
    print(f"downloading client {MC_VERSION} ({client['size'] // 1_000_000} MB)...")
    jar = get(client["url"])
    if hashlib.sha1(jar).hexdigest() != client["sha1"]:
        sys.exit("error: SHA-1 of the downloaded jar does not match Mojang's manifest")
    n = 0
    with zipfile.ZipFile(io.BytesIO(jar)) as z:
        for name in z.namelist():
            if name.startswith(KEEP) and not name.endswith("/"):
                z.extract(name, VANILLA)
                n += 1
    print(f"unpacked {n} files into {VANILLA}")


if __name__ == "__main__":
    main()
