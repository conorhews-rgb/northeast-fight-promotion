"""Refine a cutout shot against saturated red pads: python3 tools/cutout/key_red_pad.py SRC BASE.png OUT.png

The pad is red with almost no green in it, while skin, beards, stubble and tattoos all keep plenty of
green. Measured on Skelli, green / red was above 0.44 for 99% of his edge pixels and below 0.40 for 99%
of the pad next to him, including the pad in his own shadow, at any brightness.
1. Remove every sizeable patch of pad, even where it is boxed in by arms and fists and the subject
   mask took it as part of him.
2. Along his outline, alpha comes from padness, then a guided filter on brightness puts the edge
   back on the photo's full-resolution detail (JPEG stores colour at half resolution).
3. Edge pixels take their colour from his side, so no red rims him.
"""
import sys
import numpy as np, cv2
from PIL import Image
src_p, base_p, out_p = sys.argv[1:4]
I = np.asarray(Image.open(src_p).convert("RGB"), dtype=np.float32)
base = np.asarray(Image.open(base_p).convert("RGBA"), dtype=np.float32)
A0 = base[..., 3] / 255
H, W = A0.shape
def disk(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
r, g = I[..., 0], I[..., 1]
gr = (g + 1) / (r + 1)
G_PAD, G_HIM = 0.38, 0.46
key = np.clip((gr - G_PAD) / (G_HIM - G_PAD), 0, 1)
key[r < 45] = np.nan                                    # too dark to judge colour: leave to the base matte

# 1. sizeable pad patches anywhere, including enclosed ones
P = ((gr < 0.40) & (r > 50)).astype(np.uint8)
P = cv2.morphologyEx(P, cv2.MORPH_OPEN, disk(2))
n, lab, st, _ = cv2.connectedComponentsWithStats(P, connectivity=8)
big = np.isin(lab, 1 + np.where(st[1:, cv2.CC_STAT_AREA] >= 250)[0])
hard = ((A0 > 0.5) & ~cv2.dilate(big.astype(np.uint8), disk(1)).astype(bool)).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(hard, connectivity=8)
hard = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
print("pad px removed from inside the base matte:", int(((A0 > 0.5) & (hard == 0)).sum()))

# 2. soft edge: each edge pixel is a blend of his colour just inside and the pad's just outside;
#    its alpha is where its green/red falls between the two local values
din = cv2.distanceTransform(hard, cv2.DIST_L2, 5)
dout = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)
def lmean(v, w, sig):
    ww = cv2.GaussianBlur(w, (0, 0), sig)
    return cv2.GaussianBlur(v * w, (0, 0), sig) / np.maximum(ww, 1e-6), ww
himw = ((hard == 1) & (din > 6) & (gr > G_HIM)).astype(np.float32)
padw = ((hard == 0) & (dout > 3) & (gr < 0.42) & (r > 45)).astype(np.float32)
gF, w1 = lmean(gr, himw, 5); gF2, _ = lmean(gr, himw, 18); gF = np.where(w1 < 0.03, gF2, gF)
gB, w2 = lmean(gr, padw, 5); gB2, _ = lmean(gr, padw, 18); gB = np.where(w2 < 0.03, gB2, gB)
gF = np.maximum(gF, gB + 0.15)                                   # keep the split well posed
a_k = np.clip((gr - gB - 0.02) / (gF - gB - 0.06), 0, 1)
band = (din < 10) | ((dout > 0) & (dout < 5))                    # inner 10 px: the base matte's rim of shadowed pad
# dark pixels (a knuckle crease, the banner's shadow above his head) carry too little colour to judge:
# they follow his outline shape, anti-aliased, and any that are wrong get traced by hand (hand_mask.py)
a_dark = np.clip(0.5 + (din - dout) / 1.5, 0, 1)
dark = r < 45
alpha = np.where(band, np.where(dark, a_dark, a_k), hard.astype(np.float32))
alpha[(dout >= 5) & (hard == 0)] = 0
alpha = cv2.GaussianBlur(alpha, (0, 0), 0.5)
n, lab, st, _ = cv2.connectedComponentsWithStats((alpha > 0.04).astype(np.uint8), connectivity=8)
alpha *= (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])))

# 3. colour: take the pad's share back out of each edge pixel, steadied by his colour just inside
Bc = np.dstack([lmean(I[..., c], padw, 6)[0] for c in range(3)])
Fc = np.dstack([lmean(I[..., c], himw, 3)[0] for c in range(3)])
Fw = np.dstack([lmean(I[..., c], himw, 10)[0] for c in range(3)])
Fc = np.where((lmean(I[..., 0], himw, 3)[1] < 0.05)[..., None], Fw, Fc)
a3 = np.clip(alpha, 0.3, 1)[..., None]
Fu = np.clip((I - (1 - a3) * Bc) / a3, 0, 255)
soft = (alpha < 0.985)[..., None]
w_un = np.clip((alpha - 0.3) / 0.4, 0, 1)[..., None]            # trust the un-mix only where there is enough of him
col = np.where(soft, w_un * Fu + (1 - w_un) * Fc, I)
Image.fromarray(np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)).convert("RGBA").save(out_p)
print("saved", out_p)
