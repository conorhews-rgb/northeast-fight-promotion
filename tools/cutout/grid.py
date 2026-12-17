"""Gridded close-up of a source photo for hand-tracing an outline: grid.py SRC OUT.jpg x0 y0 x1 y1 [zoom] [step]"""
import sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1:3]; x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
k = int(sys.argv[7]) if len(sys.argv) > 7 else 5; step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
im = Image.open(src).convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.LANCZOS)
d = ImageDraw.Draw(im); f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 13)
for x in range((x0 // step + 1) * step, x1, step):
    X = (x - x0) * k; d.line((X, 0, X, im.height), fill=(0, 255, 255) if x % 50 else (255, 255, 0), width=1)
    if x % 20 == 0: d.text((X + 2, 2), str(x), font=f, fill=(0, 255, 255))
for y in range((y0 // step + 1) * step, y1, step):
    Y = (y - y0) * k; d.line((0, Y, im.width, Y), fill=(0, 255, 255) if y % 50 else (255, 255, 0), width=1)
    if y % 20 == 0: d.text((2, Y + 2), str(y), font=f, fill=(255, 255, 0))
im.save(out, quality=92)
