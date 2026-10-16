# Mean brightness of plain-plate patches in two stills at the app framing.
import sys
from PIL import Image
PATCHES = [(0.66, 0.50), (0.14, 0.12), (0.30, 0.86), (0.80, 0.80)]
def stats(p):
    im = Image.open(p).convert("L")
    w, h = im.size
    out = []
    for fx, fy in PATCHES:
        box = (int(fx * w) - w // 100, int(fy * h) - w // 100, int(fx * w) + w // 100, int(fy * h) + w // 100)
        px = list(im.crop(box).getdata())
        out.append(round(sum(px) / len(px)))
    return out
for p in sys.argv[1:]:
    print(stats(p), p)
