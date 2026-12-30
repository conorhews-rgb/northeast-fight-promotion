#!/usr/bin/env python3
"""Render the NFP 2 cover photo for the Facebook page, 2050x900.

Facebook shows one cover two ways: a computer trims the top and bottom, a
phone trims the sides. The layout is drawn on a 1640x720 grid (times S) and
everything that matters sits in the middle 1280x608, which both keep. The
page's profile picture covers the lower left corner, so no lettering goes there.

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
EYE_Y, SIZE = 214, 0.90
FIGHTERS = [
    dict(img="nfp2-ronald-skelli.webp", x=260, dy=-6, eye=151.3, cx=256.0, scale=0.705, k=0.95, contrast=1.16, bright=0.84, sat=0.90, tint=(1.04, 0.97, 1.0)),
    dict(img="nfp2-joe-movessian.webp", x=1356, dy=-6, eye=227.2, cx=275.9, scale=0.648, k=0.95, contrast=1.12, bright=0.86, sat=0.94, tint=(1.0, 1.0, 1.0)),
    dict(img="nfp2-armani-kim.webp", x=450, dy=6, eye=118.1, cx=236.1, scale=1.0, k=1.0, contrast=1.0, bright=1.04, sat=1.0, tint=(1.0, 1.0, 1.0)),
    dict(img="nfp2-jeff-cetoute.webp", x=1190, dy=6, eye=112.5, cx=240.2, scale=0.96, k=1.0, contrast=1.0, bright=1.08, sat=1.0, tint=(1.0, 1.0, 1.0)),
]
FADE0, FADE1 = 455, 598                 # fighters dissolve at the waist
HOTEL_S, TOWER_Y = 1.26, 128            # towers centred, tops at this y: the hotel sign falls behind the button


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
base *= (1 - 0.74 * radial(CX, 270, 560, 420, 0.6))[..., None]                          # quiet behind the lockup
base *= (1 - 0.90 * radial(u(216), 306, 120, 90, 0.8))[..., None]                       # the street lamp beside Skelli
base *= (1 - 0.97 * np.clip((yy - u(390)) / u(200), 0, 1))[..., None]            # ground sinks into black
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
TITLE_PX, TITLE_Y = 158, 226
ft = ImageFont.truetype(ARIAL_BLACK, u(TITLE_PX)); track = -0.03 * u(TITLE_PX)
runs = [("NF", ft), ("P 2", ft)]
full, (white_m, green_m) = text_mask(runs, CX - width_of(runs, track) / 2, u(TITLE_Y), track)
img.alpha_composite(shadow(full.filter(ImageFilter.MaxFilter(9)), 0, 26, 0.60))
img.alpha_composite(shadow(full, 11, 16, 0.70)); img.alpha_composite(shadow(full, 4, 4, 0.85))
img.alpha_composite(shadow(green_m, 0, 20, 0.34, (22, 194, 22)))
img.alpha_composite(fill_with(white_m, (255, 255, 255), (206, 211, 208)))
img.alpha_composite(fill_with(green_m, (58, 222, 58), (14, 152, 14)))
img.alpha_composite(lit_edge(full, (255, 255, 255), 0.45))
boxes = [full.getbbox(), put_text(img, "SATURDAY MARCH 27", 47, 292, WHITE),
         put_text(img, "SHERATON HOTEL  |  NASHUA, NH", 28, 332, SOFT)]

f_btn = versa(36); by0, bh = u(366), u(60)
bw = width_of([(CTA, f_btn)]) + 2 * u(30)
box = (round(CX - bw / 2), by0, round(CX + bw / 2), by0 + bh)
pm = Image.new("L", (W, H), 0); ImageDraw.Draw(pm).rounded_rectangle(box, round(bh * 0.13), fill=255)
img.alpha_composite(shadow(pm, 0, 22, 0.30, (22, 194, 22))); img.alpha_composite(shadow(pm, 7, 10, 0.75))
img.alpha_composite(fill_with(pm, (52, 210, 50), (19, 151, 17)))
img.alpha_composite(lit_edge(pm, (190, 255, 190), 0.40))
tm, _ = text_mask([(CTA, f_btn)], CX - width_of([(CTA, f_btn)]) / 2, by0 + bh / 2 + cap(f_btn) / 2)
press = Image.new("RGBA", (W, H), (120, 240, 120, 0)); press.putalpha(ImageChops.offset(tm, 0, 2).point(lambda v: int(v * 0.35)))
img.alpha_composite(press); img.alpha_composite(fill_with(tm, (6, 30, 8), (3, 22, 5)))
boxes += [box, put_text(img, "NFPFIGHTS.COM", 30, 470, WHITE)]

sponsors_mod.GAP = 18                   # tighter than on a poster: the row stays clear of the phone's profile picture
sponsors, _, _ = sponsors_mod.sponsor_row(W, H, u(612), 0.60 * S)
img.alpha_composite(sponsors); boxes.append(sponsors.getbbox())

final = img_of(arr(img) + np.random.default_rng(27).normal(0, 0.010, (H, W, 1)).astype(np.float32))
final.save(out, optimize=True)
safe = (u(180), u(56), W - u(180), H - u(56))
over = [b for b in boxes if b[0] < safe[0] or b[1] < safe[1] or b[2] > safe[2] or b[3] > safe[3]]
print("wrote", out, final.size, "| lettering outside the safe area:", over or "none")

if opt("check"):                        # what a computer and a phone show, with the profile picture's corner
    desk = final.crop((0, u(56), W, H - u(56))).resize((940, 348), Image.LANCZOS)
    ph = final.crop((u(180), 0, W - u(180), H)).resize((390, 219), Image.LANCZOS)
    sheet = Image.new("RGB", (1390, 440), (240, 242, 245)); sheet.paste(desk, (15, 15)); sheet.paste(ph, (980, 15))
    d = ImageDraw.Draw(sheet)
    d.ellipse((45, 330, 45 + 176, 330 + 176), fill=(200, 200, 205), outline=(255, 255, 255), width=5)
    d.ellipse((995, 175, 995 + 104, 175 + 104), fill=(200, 200, 205), outline=(255, 255, 255), width=4)
    sheet.save(opt("check"))
