"""Hand-traced fixes on top of a matte, for the few spots no colour rule can settle.
python3 tools/cutout/hand_mask.py SRC MATTE OUT FIXES.json

FIXES.json: {"remove": [[[x, y], ...], ...], "keep": [[[x, y], ...], ...]}, polygons in source-photo pixels.
"remove" areas become fully transparent; "keep" areas fully solid with the photo's own colour. Both are
feathered by about a pixel so the traced line reads as a natural edge, not a cut.
"""
import sys, json
import numpy as np, cv2
from PIL import Image
src_p, m_p, out_p, fx_p = sys.argv[1:5]
I = np.asarray(Image.open(src_p).convert("RGB"), dtype=np.float32)
m = np.asarray(Image.open(m_p).convert("RGBA"), dtype=np.float32).copy()
fx = json.load(open(fx_p))
H, W = m.shape[:2]
SS = 4                                                   # rasterise at 4x for sub-pixel accuracy, then average
def raster(polys):
    big = np.zeros((H * SS, W * SS), np.uint8)
    for p in polys:
        cv2.fillPoly(big, [np.round((np.array(p, np.float64) + 0.5) * SS - 0.5).astype(np.int32)], 255)
    return cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
rem = cv2.GaussianBlur(raster(fx.get("remove", [])), (0, 0), 0.6)
keep = cv2.GaussianBlur(raster(fx.get("keep", [])), (0, 0), 0.6)
a = m[..., 3] / 255
a = np.maximum(a, keep) * (1 - rem)
k3 = keep[..., None]
m[..., :3] = m[..., :3] * (1 - k3) + I * k3
m[..., 3] = np.clip(a, 0, 1) * 255
n, lab, st, _ = cv2.connectedComponentsWithStats((m[..., 3] > 10).astype(np.uint8), connectivity=8)
m[..., 3] *= (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])))
Image.fromarray(m.astype(np.uint8)).convert("RGBA").save(out_p)
print("saved", out_p, "| removed px", int((rem > 0.5).sum()), "kept px", int((keep > 0.5).sum()))
