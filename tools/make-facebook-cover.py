#!/usr/bin/env python3
"""Render the NFP 2 cover photo for the Facebook page, 2050x900.

Facebook shows one cover two ways. The layout is drawn on a 1640x720 grid
(times S). A computer keeps y 56 to 664, with the profile picture over the lower
left corner. A phone keeps x 281 to 1360, down to y 661, with the profile picture
dead centre: a circle at (820, 598), radius 211, so its top is y 387 (measured
off the page on an iPhone, Dec 2026). So the lockup stays above y 365, and the
sponsors split into a pair either side of the circle.

The two title fights stand either side of the lockup, red corner left and blue
right as on their flyers, over the Sheraton at night. Kim and Cetoute are cut
from their own flyer, so they come already graded. "NFP 2" is Arial Black to
match the logo; all other lettering is Versa Versa.

Run from the repo root:
    python3 tools/make-facebook-cover.py OUT.png
    python3 tools/make-facebook-cover.py --cta="LINE" --font=FILE --title-font=FILE OUT.png
    python3 tools/make-facebook-cover.py --check=CHECK.png OUT.png      also draws the computer and phone crops
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
import sponsor_row as sponsors_mod


def opt(name, default=None):
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--" + name + "=")), default)

out = [a for a in sys.argv[1:] if not a.startswith("--")][0]
CTA = opt("cta", "TICKETS ON SALE NOW")
VERSA = opt("font", os.path.expanduser("~/Library/Fonts/Versa-Versa.otf"))
ARIAL_BLACK = opt("title-font", "/System/Library/Fonts/Supplemental/Arial Black.ttf")
SRC = "assets/img/poster-src/"
S = 1.25
def u(v): return round(v * S)
W, H = u(1640), u(720)
CX = W / 2
def versa(px): return ImageFont.truetype(VERSA, u(px))

# Back pair first, so the front pair overlaps them. eye / cx / scale as in make-fight-flyer.py.
EYE_Y, SIZE = 218, 0.84
FIGHTERS = [
    dict(img="nfp2-ronald-skelli.webp", x=350, dy=-8, eye=151.3, cx=256.0, scale=0.705, k=0.95, contrast=1.16, bright=0.84, sat=0.90, tint=(1.04, 0.97, 1.0)),
    dict(img="nfp2-joe-movessian.webp", x=1290, dy=-8, eye=227.2, cx=275.9, scale=0.648, k=0.95, contrast=1.12, bright=0.86, sat=0.94, tint=(1.0, 1.0, 1.0)),
    dict(img="nfp2-armani-kim.webp", x=522, dy=6, eye=118.1, cx=236.1, scale=1.0, k=1.0, contrast=1.0, bright=1.04, sat=1.0, tint=(1.0, 1.0, 1.0)),
    dict(img="nfp2-jeff-cetoute.webp", x=1118, dy=6, eye=112.5, cx=240.2, scale=0.96, k=1.0, contrast=1.0, bright=1.08, sat=1.0, tint=(1.0, 1.0, 1.0)),
]
FADE0, FADE1 = 455, 598                 # fighters dissolve at the waist
HOTEL_S, TOWER_Y = 1.26, 156            # towers centred, tops at this y: the hotel sign shows under the lockup


# ---------------------------------------------------------------- helpers
def arr(im): return np.asarray(im.convert("RGB"), dtype=np.float32) / 255
def img_of(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def radial(cx, cy, rx, ry, power=2.0):
    return np.clip(1 - np.sqrt(((xx - cx) / u(rx)) ** 2 + ((yy - u(cy)) / u(ry)) ** 2), 0, 1) ** power


def screen(base, color, amount):
    return 1 - (1 - base) * (1 - np.array(color, np.float32)[None, None, :] / 255 * amount[..., None])


def fill_with(mask, top, bottom):
    bb = mask.getbbox(); h = bb[3] - bb[1]
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    g = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(Image.fromarray(np.repeat(g, W, axis=1).astype(np.uint8)).convert("RGBA"), (0, bb[1]))
    layer.putalpha(mask)
    return layer


def shadow(mask, dy, blur, opacity, color=(0, 0, 0)):
    m = ImageChops.offset(mask, 0, u(dy)).filter(ImageFilter.GaussianBlur(blur * S))
    layer = Image.new("RGBA", (W, H), color + (0,)); layer.putalpha(m.point(lambda v: int(v * opacity)))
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


def lit_edge(mask, color, k):
    e = ImageChops.subtract(mask, ImageChops.offset(mask, 0, 2)).point(lambda v: int(v * k))
    layer = Image.new("RGBA", (W, H), color + (0,)); layer.putalpha(e)
    return layer

WHITE, SOFT = ((255, 255, 255), (214, 218, 216)), ((214, 221, 216), (184, 192, 186))


def put_text(img, text, px, y, col):
    f = versa(px)
    m, _ = text_mask([(text, f)], CX - width_of([(text, f)]) / 2, u(y))
    img.alpha_composite(shadow(m.filter(ImageFilter.MaxFilter(9)), 0, 18, 0.75))      # dark cloud: holds over the hotel
    img.alpha_composite(shadow(m, 5, 8, 0.85)); img.alpha_composite(shadow(m, 2, 2, 0.9))
    img.alpha_composite(fill_with(m, *col))
    return m.getbbox()


# ---------------------------------------------------------------- the Sheraton at night
hotel = Image.open(SRC + "sheraton-night.webp").convert("RGB")
k = HOTEL_S * S
hotel = hotel.resize((round(hotel.width * k), round(hotel.height * k)), Image.LANCZOS)
hx, hy = round(CX - 655 * k), round(u(TOWER_Y) - 195 * k)
canvas = Image.new("RGB", (W, H)); canvas.paste(hotel, (hx, hy))
base = arr(canvas) * 1.12
base *= (1 - 0.74 * radial(CX, 200, 560, 330, 0.6))[..., None]                          # quiet behind the lockup
base *= (1 - 0.90 * radial(u(216), 306, 150, 110, 0.6))[..., None]                       # the street lamp at the left
base *= (1 - 0.97 * np.clip((yy - u(430)) / u(170), 0, 1))[..., None]            # ground sinks into black
base = screen(base, (30, 66, 38), radial(CX, 120, 760, 330, 1.6) * 0.75)               # green haze
vig = np.sqrt(((xx - CX) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .72)) ** 2)
base *= (1 - 0.45 * np.clip((vig - 0.55) / 0.6, 0, 1) ** 1.4)[..., None]
img = img_of(base).convert("RGBA")

# ---------------------------------------------------------------- fighters
fade = np.clip((u(FADE1) - np.arange(H, dtype=np.float32)) / u(FADE1 - FADE0), 0, 1) ** 1.3
for f in FIGHTERS:
    cut = Image.open(SRC + f["img"]).convert("RGBA")
    s = f["scale"] * f["k"] * SIZE * S
    cut = cut.resize((round(cut.width * s), round(cut.height * s)), Image.LANCZOS)
    rgb = ImageEnhance.Color(cut.convert("RGB")).enhance(f["sat"])
    rgb = Image.merge("RGB", [c.point(lambda v, m=m: min(255, int(v * m))) for c, m in zip(rgb.split(), f["tint"])])
    rgb = ImageEnhance.Contrast(ImageEnhance.Brightness(rgb).enhance(f["bright"])).enhance(f["contrast"])
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=2))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(Image.merge("RGBA", (*rgb.split(), cut.getchannel("A"))),
                (round(u(f["x"]) - f["cx"] * s), round(u(EYE_Y + f["dy"]) - f["eye"] * s)))
    alpha = layer.getchannel("A")                       # they darken to solid black, so the hotel never shows through
    layer = img_of(arr(layer) * fade[:, None, None]).convert("RGBA"); layer.putalpha(alpha)
    img.alpha_composite(shadow(alpha, 6, 24, 0.62))
    img.alpha_composite(layer)
img = img_of(screen(arr(img), (22, 110, 38), radial(CX, 560, 620, 190, 1.6) * 0.34)).convert("RGBA")

# ---------------------------------------------------------------- the lockup
TITLE_PX, TITLE_Y = 140, 176
ft = ImageFont.truetype(ARIAL_BLACK, u(TITLE_PX)); track = -0.03 * u(TITLE_PX)
runs = [("NF", ft), ("P 2", ft)]
full, (white_m, green_m) = text_mask(runs, CX - width_of(runs, track) / 2, u(TITLE_Y), track)
img.alpha_composite(shadow(full.filter(ImageFilter.MaxFilter(9)), 0, 26, 0.60))
img.alpha_composite(shadow(full, 11, 16, 0.70)); img.alpha_composite(shadow(full, 4, 4, 0.85))
img.alpha_composite(shadow(green_m, 0, 20, 0.34, (22, 194, 22)))
img.alpha_composite(fill_with(white_m, (255, 255, 255), (206, 211, 208)))
img.alpha_composite(fill_with(green_m, (58, 222, 58), (14, 152, 14)))
img.alpha_composite(lit_edge(full, (255, 255, 255), 0.45))
boxes = [full.getbbox(), put_text(img, "SATURDAY MARCH 27", 43, 230, WHITE),
         put_text(img, "SHERATON HOTEL  |  NASHUA, NH", 26, 263, SOFT)]

f_btn = versa(33); by0, bh = u(279), u(51)
bw = width_of([(CTA, f_btn)]) + 2 * u(24)
box = (round(CX - bw / 2), by0, round(CX + bw / 2), by0 + bh)
pm = Image.new("L", (W, H), 0); ImageDraw.Draw(pm).rounded_rectangle(box, round(bh * 0.13), fill=255)
img.alpha_composite(shadow(pm, 0, 22, 0.30, (22, 194, 22))); img.alpha_composite(shadow(pm, 7, 10, 0.75))
img.alpha_composite(fill_with(pm, (52, 210, 50), (19, 151, 17)))
img.alpha_composite(lit_edge(pm, (190, 255, 190), 0.40))
tm, _ = text_mask([(CTA, f_btn)], CX - width_of([(CTA, f_btn)]) / 2, by0 + bh / 2 + cap(f_btn) / 2)
press = Image.new("RGBA", (W, H), (120, 240, 120, 0)); press.putalpha(ImageChops.offset(tm, 0, 2).point(lambda v: int(v * 0.35)))
img.alpha_composite(press); img.alpha_composite(fill_with(tm, (6, 30, 8), (3, 22, 5)))
boxes += [box, put_text(img, "NFPFIGHTS.COM", 28, 364, WHITE)]

ALL, sponsors_mod.GAP = sponsors_mod.SPONSORS, 18
for pair, cx in ((ALL[:2], 478), (ALL[2:], 1196)):      # a pair either side of the phone's profile picture
    sponsors_mod.SPONSORS = pair
    row, _, _ = sponsors_mod.sponsor_row(W, H, u(612), 0.60 * S)
    row = ImageChops.offset(row, u(cx) - W // 2, 0)
    img.alpha_composite(row); boxes.append(row.getbbox())

final = img_of(arr(img) + np.random.default_rng(27).normal(0, 0.010, (H, W, 1)).astype(np.float32))
final.save(out, optimize=True)
def hidden(b):                          # trimmed by a computer or a phone, or under the phone's profile picture
    x0, y0, x1, y1 = (v / S for v in b)
    near = np.hypot(min(max(820, x0), x1) - 820, min(max(598, y0), y1) - 598)
    return x0 < 281 or y0 < 56 or x1 > 1360 or y1 > 661 or near < 211
print("wrote", out, final.size, "| lettering hidden on Facebook:", [b for b in boxes if hidden(b)] or "none")

if opt("check"):                        # what a computer and a phone show, with the profile picture in place
    desk = final.crop((0, u(56), W, H - u(56))).resize((940, 348), Image.LANCZOS)
    ph = final.crop((u(281), u(14), u(1360), u(661))).resize((660, 396), Image.LANCZOS); q = 660 / 1079
    sheet = Image.new("RGB", (1660, 580), (240, 242, 245)); sheet.paste(desk, (15, 15)); sheet.paste(ph, (980, 15))
    d = ImageDraw.Draw(sheet)
    d.ellipse((45, 330, 45 + 176, 330 + 176), fill=(200, 200, 205), outline=(255, 255, 255), width=5)
    cx, cy, rad = 980 + 539 * q, 15 + 584 * q, 211 * q
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(200, 200, 205), outline=(255, 255, 255), width=6)
    sheet.save(opt("check"))
