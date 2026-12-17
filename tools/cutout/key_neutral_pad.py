"""Refine a cutout shot against neutral grey pads: python3 tools/cutout/key_neutral_pad.py SRC BASE.png OUT.png HAIR_Y

The backdrop here runs in horizontal bands (cream wall, a wood strip, grey pad), so its colour is
measured row by row: the median of that row's background pixels. A pixel is him by how much darker
than its row's backdrop it is (hair, shorts, tattoos) or how much warmer (skin, beard), each scaled
between the backdrop and his own nearby colour, so an edge pixel's alpha is its true share of him.
Above HAIR_Y the key also applies inside the outline, which drops the pad seen between curls. Below
HAIR_Y the darkness test would catch the shadow his body throws on the pad, so from HAIR_Y + 50 down the
base matte (tools/cutout/matte.py, already clean on skin and beard) is used as it is, blended in over
those 50 px. Edge colours are un-mixed from the row's backdrop so no grey rims him.
"""
import sys
import numpy as np, cv2
from PIL import Image
src_p, base_p, out_p, HAIR_Y = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
I = np.asarray(Image.open(src_p).convert("RGB"), dtype=np.float32)
base = np.asarray(Image.open(base_p).convert("RGBA"), dtype=np.float32)
A0 = base[..., 3] / 255
H, W = A0.shape
def disk(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
hard = (A0 > 0.5).astype(np.uint8)
din = cv2.distanceTransform(hard, cv2.DIST_L2, 5); dout = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)
L = I.mean(2); Wm = I[..., 0] - I[..., 2]
ys = np.arange(H)[:, None] * np.ones((1, W))

# backdrop per row: median of pixels well clear of him
bgm = (dout > 25)
Lb = np.zeros(H, np.float32); Wb = np.zeros(H, np.float32); Bc = np.zeros((H, 3), np.float32)
for y in range(H):
    m = bgm[y]
    if m.sum() < 20: m = np.ones(W, bool)
    Lb[y] = np.median(L[y][m]); Wb[y] = np.median(Wm[y][m]); Bc[y] = np.median(I[y][m], 0)
Lb = np.repeat(Lb[:, None], W, 1); Wb = np.repeat(Wb[:, None], W, 1); Bc = np.repeat(Bc[:, None, :], W, 1)

# his own colour nearby, from solid interior pixels
def lmean(v, w, sig):
    ww = cv2.GaussianBlur(w, (0, 0), sig)
    return cv2.GaussianBlur(v * w, (0, 0), sig) / np.maximum(ww, 1e-6), ww
solid = ((hard == 1) & (din > 6)).astype(np.float32)
darkw = solid * (L < Lb - 60)                            # his dark parts: hair, shorts
warmw = solid * (Wm > Wb + 45)                           # his warm parts: skin, beard
Lf, w1 = lmean(L, darkw, 6); Lf2, _ = lmean(L, darkw, 25); Lf = np.where(w1 < 0.03, Lf2, Lf)
Wf, w2 = lmean(Wm, warmw, 6); Wf2, _ = lmean(Wm, warmw, 25); Wf = np.where(w2 < 0.03, Wf2, Wf)
Lf = np.minimum(Lf, Lb - 40); Wf = np.maximum(Wf, Wb + 55)
a_dark = np.clip((Lb - L - 14) / (Lb - Lf - 22), 0, 1)        # 14: the pad's own texture
a_warm = np.clip((Wm - Wb - 24) / (Wf - Wb - 32), 0, 1)        # 24: dark hair bleeds ~20 of warmth onto the pad (JPEG colour)
key = np.maximum(a_dark, a_warm)

hair = ys < HAIR_Y
band = (din < 8) | ((dout > 0) & (dout < np.where(hair, 25, 4)))
zone = band | (hair & (hard == 1))
alpha = np.where(zone, key, hard.astype(np.float32))
alpha[(~zone) & (hard == 0)] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats((alpha > 0.12).astype(np.uint8), connectivity=8)
keep = cv2.dilate((lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8), disk(1))
alpha = alpha * keep

# colour: take the row's backdrop share back out of each edge pixel
a3 = np.clip(alpha, 0.3, 1)[..., None]
Fu = np.clip((I - (1 - a3) * Bc) / a3, 0, 255)
Fu = np.minimum(Fu, I + 8)                              # un-mixing only ever darkens a strand that sits on light pad
sw = ((alpha > 0.9) & (hard == 1)).astype(np.float32)
Fc = np.dstack([lmean(I[..., c], sw, 3)[0] for c in range(3)])
Fw = np.dstack([lmean(I[..., c], sw, 10)[0] for c in range(3)])
Fc = np.where((lmean(I[..., 0], sw, 3)[1] < 0.05)[..., None], Fw, Fc)
w_un = np.clip((alpha - 0.3) / 0.4, 0, 1)[..., None]   # faint strands take his nearby hair colour, not the pad's grey
col = np.where((alpha < 0.985)[..., None], w_un * Fu + (1 - w_un) * np.minimum(Fc, Fu + 30), I)
t = np.clip((ys - HAIR_Y) / 50, 0, 1)                  # hair key above, base matte below
alpha = alpha * (1 - t) + A0 * t
col = col * (1 - t[..., None]) + base[..., :3] * t[..., None]
Image.fromarray(np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)).convert("RGBA").save(out_p)
print("saved", out_p)
