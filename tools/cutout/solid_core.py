"""Make a matte solid away from its edge: python3 tools/cutout/solid_core.py SRC MATTE OUT DEPTH

key_neutral_pad.py keys hair inside the outline too, to drop backdrop seen between curls. On straight,
dense hair (and on the face beside it) that turns light strands, eye whites and brows partly clear.
Here every pixel more than DEPTH px inside the outline is set solid with the photo's own colour, so the
key only shapes the outer band where backdrop really shows through.
"""
import sys
import numpy as np, cv2
from PIL import Image
src_p, m_p, out_p, depth = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
I = np.asarray(Image.open(src_p).convert("RGB"), dtype=np.float32)
m = np.asarray(Image.open(m_p).convert("RGBA"), dtype=np.float32).copy()
hard = (m[..., 3] > 127).astype(np.uint8)
hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))  # bridge strand gaps
din = cv2.distanceTransform(hard, cv2.DIST_L2, 5)
core = np.clip((din - depth) / 4, 0, 1)                 # ramps to solid over 4 px past DEPTH
m[..., 3] = np.maximum(m[..., 3], core * 255)
m[..., :3] = m[..., :3] * (1 - core[..., None]) + I * core[..., None]
Image.fromarray(m.round().astype(np.uint8)).save(out_p)
print("saved", out_p, "| px made solid", int((core > 0.5).sum() - (m[..., 3] > 254).sum() * 0))
