"""Side by side at zoom: source | cutout on yellow | cutout on the poster's navy.
python3 tools/cutout/compare.py SRC CUTOUT OUT.jpg x0 y0 x1 y1 [zoom]"""
import sys
from PIL import Image
src, cut, out = sys.argv[1:4]; box = tuple(int(v) for v in sys.argv[4:8]); k = int(sys.argv[8]) if len(sys.argv) > 8 else 3
s = Image.open(src).convert("RGB").crop(box); m = Image.open(cut).convert("RGBA").crop(box)
tiles = [s]
for c in ((235, 225, 60), (22, 30, 48)):
    bg = Image.new("RGBA", m.size, c + (255,)); bg.alpha_composite(m); tiles.append(bg.convert("RGB"))
w, h = s.size
o = Image.new("RGB", (w * k * 3 + 16, h * k), (0, 0, 0))
for i, t in enumerate(tiles): o.paste(t.resize((w * k, h * k), Image.LANCZOS), (i * (w * k + 8), 0))
o.save(out, quality=92)
