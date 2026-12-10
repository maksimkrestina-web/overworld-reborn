"""Where the generators read and write. Everything is relative to the repository, so the scripts work from any clone.

External inputs that are not in the repository (Minecraft's own files, the old data-pack builder) are looked up
through environment variables with repo-local defaults; see tools/README.md.
"""
import os
import shutil
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)

RES = os.path.join(REPO, "src", "main", "resources")
ASSETS = os.path.join(RES, "assets", "overworld_reborn")
DATA = os.path.join(RES, "data")
JAVA = os.path.join(REPO, "src", "main", "java", "com", "overworldreborn")
CJAVA = os.path.join(REPO, "src", "client", "java", "com", "overworldreborn", "client")

# Hand-made files. They are copied over the generated output at the end of every generator run.
OVERRIDES = os.path.join(TOOLS, "overrides")

# Unpacked Minecraft 1.21.11 client jar (it holds both assets/ and data/). tools/fetch_vanilla.py fills the default.
MC_VERSION = "1.21.11"
VANILLA = os.environ.get("OWR_VANILLA") or os.path.join(TOOLS, ".cache", "vanilla", MC_VERSION)
VANILLA_TEXTURES = os.path.join(VANILLA, "assets", "minecraft", "textures")
VANILLA_DATA = os.path.join(VANILLA, "data", "minecraft")

# The v3 data-pack builder (part_*.py) that worldgen.py patches. Not in the repository yet.
BUILDER = os.environ.get("OWR_BUILDER") or os.path.join(TOOLS, "builder")


def need(path, what, hint):
    """Stops with a readable message when an external input is missing."""
    if not os.path.exists(path):
        sys.exit(f"error: {what} not found at {path}\n  {hint}")
    return path


def need_vanilla():
    need(VANILLA_TEXTURES, "vanilla Minecraft textures",
         f"run `python3 tools/fetch_vanilla.py` or set OWR_VANILLA to an unpacked {MC_VERSION} client jar")


def _git_dirty(paths):
    """Files under `paths` that differ from the last commit (modified or untracked). None if git is unavailable."""
    try:
        r = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all", "--"] + paths,
                           capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return [line[3:] for line in r.stdout.splitlines() if line.strip()]


def clean_generated(dirs):
    """Empties directories that a generator rebuilds from scratch.

    Refuses to do so when they hold uncommitted changes: those are usually hand edits that belong in tools/overrides.
    Set OWR_FORCE=1 to delete anyway (committed files can always be restored with git).
    """
    existing = [d for d in dirs if os.path.exists(d)]
    dirty = _git_dirty(existing) if existing else []
    if dirty and os.environ.get("OWR_FORCE") != "1":
        shown = "\n  ".join(dirty[:30]) + ("\n  ..." if len(dirty) > 30 else "")
        sys.exit("error: these files have uncommitted changes and would be overwritten by the generator:\n  " + shown +
                 "\n  Move hand-made files to tools/overrides/ (same path below src/main/resources/), commit or stash them,"
                 "\n  or rerun with OWR_FORCE=1 to discard them.")
    for d in dirs:
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d)


def apply_overrides():
    """Copies tools/overrides/** over src/main/resources/** so user-made files always win over generated ones."""
    n = 0
    for root, _dirs, files in os.walk(OVERRIDES):
        for f in files:
            src = os.path.join(root, f)
            dst = os.path.join(RES, os.path.relpath(src, OVERRIDES))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(src, dst)
            n += 1
    print("user overrides:", n)
    return n
