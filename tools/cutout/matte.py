"""Matte a fighter from a gym photo: python3 tools/cutout/matte.py SRC.png SUBJECT.png OUT.png

SUBJECT.png is Apple Vision's first-pass cutout (tools/cutout/subject.swift). Its shape is close but its
outline is soft and it keeps or drops slivers wherever the backdrop changes colour. Here the outline is
redrawn from colour. Around the edge, each pixel is scored against two models: the fighter's colours
right next to it (so beside a fist "him" means skin, beside the head it means hair) and the backdrop's
colours in a ring outside him. Where those differ the score sets the edge; where they do not (dark hair
on a dark pad) the Vision outline stands. A guided filter with the photo as guide snaps the edge onto
the photo's own edges, and soft edge pixels take their colour from his side so no backdrop rims him.
"""
import sys
import numpy as np, cv2
from PIL import Image

src_p, cut_p, out_p = sys.argv[1:4]
I = np.asarray(Image.open(src_p).convert("RGB")).astype(np.float32) / 255
H, W = I.shape[:2]
lab = cv2.cvtColor(I, cv2.COLOR_RGB2LAB)
M = (np.asarray(Image.open(cut_p).getchannel("A")) > 127).astype(np.uint8)
def disk(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
rng = np.random.default_rng(1)
SC = max(H, W) / 1500                                   # radii are tuned for a ~1500 px photo
def R(v): return max(1, int(round(v * SC)))

def mixture(samples, k=6):
    """Gaussian mixture from k-means clusters: means, full covariances, weights."""
    s = samples[rng.choice(len(samples), min(len(samples), 40000), replace=False)].astype(np.float32)
    _, lbl, _ = cv2.kmeans(s, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.05), 6, cv2.KMEANS_PP_CENTERS)
    lbl = lbl.ravel(); out = []
    for i in range(k):
        c = s[lbl == i].astype(np.float64)
        if len(c) >= 20: out.append((c.mean(0), np.cov(c.T) + np.eye(3) * 2.0, len(c) / len(s)))
    return out

def loglik(x, model):
    ll = []
    for m, c, w in model:
        ic, ld = np.linalg.inv(c), np.linalg.slogdet(c)[1]
        d = x - m
        ll.append(np.log(w + 1e-12) - 0.5 * (ld + np.einsum("ni,ij,nj->n", d, ic, d)))
    return np.logaddexp.reduce(np.stack(ll), axis=0)

core = cv2.erode(M, disk(R(10))).astype(bool)
ring = (cv2.dilate(M, disk(R(34))) == 1) & (cv2.dilate(M, disk(R(10))) == 0)
fg_model, bg_model = mixture(lab[core]), mixture(lab[ring])

zone = (cv2.dilate(M, disk(R(28))) == 1) & (cv2.erode(M, disk(R(14))) == 0)   # where the outline may move
zi = np.where(zone)
x = lab[zone].astype(np.float64)
lb = loglik(x, bg_model)
SIG = 9 * SC                                            # his colours, modelled locally
wloc = cv2.GaussianBlur(core.astype(np.float32), (0, 0), SIG)
mu = cv2.GaussianBlur(lab * core[..., None], (0, 0), SIG) / np.maximum(wloc, 1e-6)[..., None]
cov = np.empty((H, W, 3, 3), np.float32)
for i in range(3):
    for j in range(i, 3):
        e = cv2.GaussianBlur(lab[..., i] * lab[..., j] * core, (0, 0), SIG) / np.maximum(wloc, 1e-6) - mu[..., i] * mu[..., j]
        cov[..., i, j] = cov[..., j, i] = e
ok = wloc[zi] >= 0.02
lf = np.empty(len(x))
c = cov[zi][ok].astype(np.float64) + np.eye(3) * 6.0
d = x[ok] - mu[zi][ok]
lf[ok] = -0.5 * (np.linalg.slogdet(c)[1] + np.einsum("ni,nij,nj->n", d, np.linalg.inv(c), d))
lf[~ok] = loglik(x[~ok], fg_model)

p = np.zeros((H, W), np.float32); conf = np.zeros((H, W), np.float32)
p[zone] = 1 / (1 + np.exp(np.clip(lb - lf, -50, 50)))
conf[zone] = np.clip((np.abs(lf - lb) - 2.0) / 6.0, 0, 1)     # how separable this spot is
p = cv2.GaussianBlur(p, (0, 0), 0.7)
conf = cv2.GaussianBlur(conf, (0, 0), 3.0 * SC)                 # decided per area, not per pixel
base = cv2.GaussianBlur(M.astype(np.float32), (0, 0), 1.2)
alpha = np.where(zone, conf * p + (1 - conf) * base, M.astype(np.float32))
alpha[cv2.erode(M, disk(R(14))) == 1] = 1

# shape: one body, no specks, no pinholes of backdrop inside him
hard = cv2.morphologyEx((alpha > 0.5).astype(np.uint8), cv2.MORPH_OPEN, disk(1))
n, labs, st, _ = cv2.connectedComponentsWithStats(hard, connectivity=8)
hard = (labs == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
n, labs, st, _ = cv2.connectedComponentsWithStats(1 - hard, connectivity=4)
for i in range(1, n):
    xx, yy, w, h, area = st[i]
    if area < 120 * SC * SC and xx > 0 and yy > 0 and xx + w < W and yy + h < H:
        hard[labs == i] = 1
alpha = np.where(cv2.dilate(hard, disk(2)) == 1, alpha, 0).astype(np.float32)
alpha[cv2.erode(hard, disk(2)) == 1] = 1

def box(a, r): return cv2.boxFilter(a, -1, (2 * r + 1, 2 * r + 1), normalize=True, borderType=cv2.BORDER_REFLECT)
def guided(G, q, r, eps):
    mI, mq = box(G, r), box(q, r)
    cv = box(G * q[..., None], r) - mI * mq[..., None]
    var = np.empty((H, W, 3, 3), np.float32)
    for i in range(3):
        for j in range(3):
            var[..., i, j] = box(G[..., i] * G[..., j], r) - mI[..., i] * mI[..., j]
    var += eps * np.eye(3, dtype=np.float32)
    a = np.linalg.solve(var, cv[..., None])[..., 0]
    return (box(a, r) * G).sum(2) + box(mq - (a * mI).sum(2), r)
edge = cv2.dilate(hard, disk(3)) - cv2.erode(hard, disk(3))
alpha = np.where(edge == 1, np.clip(guided(I, alpha, 2, 1e-3), 0, 1), alpha)
alpha = np.clip((alpha - 0.18) / 0.72, 0, 1)                    # no soft skirt past the real edge
n, labs, st, _ = cv2.connectedComponentsWithStats((alpha > 0.04).astype(np.uint8), connectivity=8)
alpha *= (labs == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])))

def local_mean(weight, sigma):
    w = cv2.GaussianBlur(weight, (0, 0), sigma)
    return cv2.GaussianBlur(I * weight[..., None], (0, 0), sigma) / np.maximum(w, 1e-6)[..., None], w
solid = (alpha > 0.97).astype(np.float32)
Fc, ws = local_mean(solid, 2.5)
Fw, _ = local_mean(solid, 8)
Fc = np.where((ws < 0.05)[..., None], Fw, Fc)
t = np.clip((0.97 - alpha) / 0.5, 0, 1)[..., None]
col = I * (1 - t) + Fc * t
Image.fromarray(np.dstack([np.clip(col, 0, 1) * 255, alpha * 255]).astype(np.uint8)).convert("RGBA").save(out_p)
print("saved", out_p, "| edge px moved from the Vision outline:", int(((alpha > 0.5) != (M == 1)).sum()))
