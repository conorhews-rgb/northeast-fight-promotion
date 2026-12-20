#!/usr/bin/env python3
"""Render the NFP 2 announcement poster with any line on its green button.

The poster in assets/img/posters/nfp2-announcement.webp, rebuilt from its
parts so the button can change: "NFP 2", the date and the venue on top, the
hotel-and-cage art (assets/img/poster-src/nfp2-hotel-cage.jpg) set into the
dark with feathered edges, the green button under the cage, the sponsor row
along the bottom. The feed layout is measured off that poster: the art sits
at 0.717 of its size with its corner at (173, 207), the button spans y 1116
to 1179. The story layout keeps the same order inside the story safe zone,
with the art at 0.83.

"NFP 2" is Arial Black to match the logo; all other lettering is Versa Versa
(~/Library/Fonts/Versa-Versa.otf). On a machine without them pass
--font=FILE and --title-font=FILE.

Run from the repo root:
    python3 tools/make-announcement.py --story OUT.png                              1080x1920, TICKETS ON SALE NOW
    python3 tools/make-announcement.py OUT.png                                      1080x1350
    python3 tools/make-announcement.py --cta="TICKETS ON SALE SOON" OUT.png         another line on the button
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from sponsor_row import sponsor_row


def opt(name, default):
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--" + name + "=")), default)

STORY = "--story" in sys.argv
out = [a for a in sys.argv[1:] if not a.startswith("--")][0]
CTA = opt("cta", "TICKETS ON SALE NOW")
DATE, VENUE = "SATURDAY MARCH 27", "SHERATON HOTEL  |  NASHUA, NH"
art_path = "assets/img/poster-src/nfp2-hotel-cage.jpg"
W, H = 1080, 1920 if STORY else 1350
VERSA = opt("font", os.path.expanduser("~/Library/Fonts/Versa-Versa.otf"))
ARIAL_BLACK = opt("title-font", "/System/Library/Fonts/Supplemental/Arial Black.ttf")
def versa(px): return ImageFont.truetype(VERSA, int(px))

# layout
if STORY:
    TITLE_PX, TITLE_Y = 168, 413       # cap tops at y 293, under the story header
    DATE_PX, DATE_Y, VENUE_PX, VENUE_Y = 64, 497, 36, 543
    ART_S, ART_Y = 0.83, 486           # art scale and top edge; the cage ends near y 1524
    BTN_Y0, BTN_H, BTN_PX, BTN_PAD = 1540, 75, 50, 47
    LOGO_CY = 1712                     # sponsor row ends at y 1764, above the reply bar
    HAZE_CY, HAZE_RY = 410, 290
else:
    TITLE_PX, TITLE_Y = 146, 145
    DATE_PX, DATE_Y, VENUE_PX, VENUE_Y = 54, 217, 31, 256
    ART_S, ART_Y = 0.717, 207
    BTN_Y0, BTN_H, BTN_PX, BTN_PAD = 1116, 63, 42, 39
    LOGO_CY = 1264
    HAZE_CY, HAZE_RY = 130, 230
ART_END = 1250                         # in the art's own pixels: the cage ends here and the art fades out below
ART_SIDE, ART_TOP, ART_FOOT = 70, 150, 60   # feather widths in the art's own pixels


# ---------------------------------------------------------------- helpers
def arr(im): return np.asarray(im.convert("RGB"), dtype=np.float32) / 255
def img_of(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def radial(cx, cy, rx, ry, power=2.0):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    return np.clip(1 - d, 0, 1) ** power


def screen(base, color, amount):
    c = np.array(color, np.float32)[None, None, :] / 255 * amount[..., None]
    return 1 - (1 - base) * (1 - c)


def vgrad(h, top, bottom):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    g = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    return Image.fromarray(np.repeat(g, W, axis=1).astype(np.uint8))


def fill_with(mask, top, bottom):
    bb = mask.getbbox()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(vgrad(bb[3] - bb[1], top, bottom).convert("RGBA"), (0, bb[1]))
    layer.putalpha(mask)
    return layer


def shadow(mask, dx, dy, blur, opacity, color=(0, 0, 0)):
    m = ImageChops.offset(mask, dx, dy).filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", (W, H), color + (0,))
    layer.putalpha(m.point(lambda v: int(v * opacity)))
    return layer


def text_mask(runs, x, y, track=0.0):
    masks = []
    for t, f in runs:
        m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        for ch in t:
            md.text((x, y), ch, font=f, fill=255, anchor="ls")
            x += md.textlength(ch, font=f) + (track if ch != " " else -track * .5)
        masks.append(m)
    full = masks[0]
    for m in masks[1:]: full = ImageChops.lighter(full, m)
    return full, masks


def width_of(runs, track=0.0):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    return sum(d.textlength(t, font=f) for t, f in runs) + track * (sum(len(t) for t, _ in runs) - 1)


def cap(f): return -f.getbbox("H", anchor="ls")[1]

WHITE, SOFT = ((255, 255, 255), (214, 218, 216)), ((204, 211, 206), (172, 180, 174))


def put_text(img, runs, x, y, deep=True):
    """runs: [(text, font, (top, bottom))] on one baseline, centred on x."""
    plain = [(t, f) for t, f, _ in runs]
    full, masks = text_mask(plain, x - width_of(plain) / 2, y)
    img.alpha_composite(shadow(full, 0, 7 if deep else 4, 11 if deep else 6, 0.85))
    img.alpha_composite(shadow(full, 0, 3, 2, 0.9))
    for m, (_, _, (top, bottom)) in zip(masks, runs):
        img.alpha_composite(fill_with(m, top, bottom))


# ---------------------------------------------------------------- backdrop: the art blurred to near-black, green haze up top
art = Image.open(art_path).convert("RGB")
k = max(W / art.width, H / art.height)
bg = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
bx, by = (bg.width - W) // 2, (bg.height - H) // 2
bg = bg.crop((bx, by, bx + W, by + H)).filter(ImageFilter.GaussianBlur(40))
base = arr(ImageEnhance.Brightness(bg).enhance(0.30))
base = screen(base, (22, 50, 24), radial(W / 2, HAZE_CY, 620, HAZE_RY, 1.6) * 0.95)

# ---------------------------------------------------------------- the hotel and the cage, feathered into the dark
aw, ah = round(art.width * ART_S), round(art.height * ART_S)
ax = round((W - aw) / 2)
inset = art.resize((aw, ah), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=35, threshold=2))
yy, xx = np.mgrid[0:ah, 0:aw].astype(np.float32)
side, top, foot, end = ART_SIDE * ART_S, ART_TOP * ART_S, ART_FOOT * ART_S, ART_END * ART_S
m = np.clip(np.minimum(xx, aw - 1 - xx) / side, 0, 1) * np.clip(yy / top, 0, 1) * np.clip((end + foot - yy) / foot, 0, 1)
m = m * m * (3 - 2 * m)                                 # ease the feather in and out
layer = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), np.float32)
y1 = min(H, ART_Y + ah)
layer[ART_Y:y1, ax:ax + aw] = arr(inset)[:y1 - ART_Y]
alpha[ART_Y:y1, ax:ax + aw] = m[:y1 - ART_Y]
base = base * (1 - alpha[..., None]) + layer * alpha[..., None]

btn_cy = BTN_Y0 + BTN_H / 2
base = screen(base, (16, 96, 30), radial(W / 2, btn_cy, 560, 150, 1.6) * 0.24)       # green pooled behind the button
yy, xx = np.mgrid[0:H, 0:W]
vig = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
base = base * (1 - 0.62 * np.clip((vig - 0.55) / 0.55, 0, 1) ** 1.4)[..., None]
img = img_of(base).convert("RGBA")

# ---------------------------------------------------------------- top block
ft = ImageFont.truetype(ARIAL_BLACK, TITLE_PX)
track = -0.03 * TITLE_PX
runs = [("NF", ft), ("P 2", ft)]
full, (white_m, green_m) = text_mask(runs, (W - width_of(runs, track)) / 2, TITLE_Y, track)
img.alpha_composite(shadow(full, 0, 13, 19, 0.70))
img.alpha_composite(shadow(full, 0, 5, 4, 0.85))
img.alpha_composite(shadow(green_m, 0, 0, 22, 0.34, (22, 194, 22)))
img.alpha_composite(fill_with(white_m, (255, 255, 255), (206, 211, 208)))
img.alpha_composite(fill_with(green_m, (58, 222, 58), (14, 152, 14)))
edge = ImageChops.subtract(full, ImageChops.offset(full, 0, 2)).point(lambda v: int(v * 0.45))
hl = Image.new("RGBA", (W, H), (255, 255, 255, 0)); hl.putalpha(edge); img.alpha_composite(hl)
put_text(img, [(DATE, versa(DATE_PX), WHITE)], W / 2, DATE_Y)
put_text(img, [(VENUE, versa(VENUE_PX), SOFT)], W / 2, VENUE_Y, deep=False)

# ---------------------------------------------------------------- the green button
f_btn = versa(BTN_PX)
bw = width_of([(CTA, f_btn)]) + 2 * BTN_PAD
box = (round(W / 2 - bw / 2), BTN_Y0, round(W / 2 + bw / 2), BTN_Y0 + BTN_H)
pm = Image.new("L", (W, H), 0); ImageDraw.Draw(pm).rounded_rectangle(box, round(BTN_H * 0.13), fill=255)
img.alpha_composite(shadow(pm, 0, 0, 22, 0.26, (22, 194, 22)))
img.alpha_composite(shadow(pm, 0, 8, 10, 0.70))
img.alpha_composite(fill_with(pm, (52, 210, 50), (19, 151, 17)))
lit = ImageChops.subtract(pm, ImageChops.offset(pm, 0, 2)).point(lambda v: int(v * 0.40))
hl = Image.new("RGBA", (W, H), (190, 255, 190, 0)); hl.putalpha(lit); img.alpha_composite(hl)
tm, _ = text_mask([(CTA, f_btn)], W / 2 - width_of([(CTA, f_btn)]) / 2, btn_cy + cap(f_btn) / 2)
press = Image.new("RGBA", (W, H), (120, 240, 120, 0))                                 # pressed in: a light lip under each letter
press.putalpha(ImageChops.offset(tm, 0, 2).point(lambda v: int(v * 0.35))); img.alpha_composite(press)
img.alpha_composite(fill_with(tm, (6, 30, 8), (3, 22, 5)))

sponsors, top, _ = sponsor_row(W, H, LOGO_CY)
img.alpha_composite(sponsors)

g = arr(img) + np.random.default_rng(27).normal(0, 0.012, (H, W, 1)).astype(np.float32)
img_of(g).save(out, optimize=True)
print("wrote", out, "| art", ax, ART_Y, "to", round(ART_Y + (ART_END + ART_FOOT) * ART_S), "| button", box, "| sponsors top", round(top))
