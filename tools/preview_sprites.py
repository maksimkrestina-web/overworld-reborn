import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sprites import SHAPES, egg
from PIL import Image

pal = {"blade": "#9fd8ff", "guard": "#d8b040", "grip": "#5a3a20", "gem": "#b37bff"}
names = list(SHAPES)
cols = 8
rows = (len(names) + 1 + cols - 1) // cols
sheet = Image.new("RGBA", (cols * 18 * 6, rows * 18 * 6), (60, 60, 70, 255))
for i, n in enumerate(names + ["egg"]):
    img = egg("#6a8a3a", "#2a3a1a").image() if n == "egg" else SHAPES[n](pal).image()
    img = img.resize((96, 96), Image.NEAREST)
    sheet.alpha_composite(img, ((i % cols) * 108 + 6, (i // cols) * 108 + 6))
sheet.save("/tmp/sprites.png")
print(names)
