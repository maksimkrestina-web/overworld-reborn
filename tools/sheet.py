import os, sys
from PIL import Image
d = sys.argv[1]
out = sys.argv[2]
scale = int(sys.argv[3]) if len(sys.argv) > 3 else 4
files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
imgs = [Image.open(os.path.join(d, f)).convert("RGBA") for f in files]
cell = max(max(i.width, i.height) for i in imgs) * scale + 8
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8
rows = (len(imgs) + cols - 1) // cols
sheet = Image.new("RGBA", (cols * cell, rows * cell), (70, 70, 80, 255))
for k, im in enumerate(imgs):
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    sheet.alpha_composite(im, ((k % cols) * cell + 4, (k // cols) * cell + 4))
sheet.save(out)
print(len(files))
