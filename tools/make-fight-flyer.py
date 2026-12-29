#!/usr/bin/env python3
"""Render an NFP 2 fight flyer: two fighters over the Sheraton at night.

The house layout from the Kim vs Cetoute flyer. Top: NFP 2, date, venue, with
the hotel's towers between the fighters. Fighters stand either side of a green
VS and fade out at the waist. Under them one bout section, the bout line with
the weight and glove size beneath it, then each fighter's name, gym and ticket
code side by side near the middle. A title fight (title=True) drops the detail
line, puts the NFP belt in the middle of that block and moves the names out to
the sides, as on the Kim vs Cetoute flyer. The sponsor row closes it, as on every NFP poster. "NFP 2" is
Arial Black to match the logo; all other lettering is Versa Versa
(~/Library/Fonts/Versa-Versa.otf).

Fighter cutouts are transparent WebPs in assets/img/poster-src/. Each entry
gives the eye line and face centre in the cutout's own pixels and a scale, so
both faces land the same size on the same line.

A surname in two parts can be given as "FIRST\nSECOND" to stack it on two lines at one size.

Run from the repo root, naming the fight from FIGHTS:
    python3 tools/make-fight-flyer.py --fight=macneil-villeges OUT.png            1080x1350 feed
    python3 tools/make-fight-flyer.py --fight=macneil-villeges --story OUT.png    1080x1920 story
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from sponsor_row import sponsor_row

STORY = "--story" in sys.argv
FIGHT = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fight=")), "macneil-villeges")
out = [a for a in sys.argv[1:] if not a.startswith("--")][0]
SRC = "assets/img/poster-src/"
W, H = 1080, 1920 if STORY else 1350
VERSA = os.path.expanduser("~/Library/Fonts/Versa-Versa.otf")
ARIAL_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
def versa(px): return ImageFont.truetype(VERSA, int(px))

# ---------------------------------------------------------------- the fights
# bout: white run, green run. detail: second line of the bout section, split by a green bar.
# Fighters left, right. eye / cx are the eye line and face centre in the cutout's pixels (Vision face
# landmarks); scale puts sqrt(eye-to-mouth x pupil distance) near 56 px on the feed, so faces match.
# Optional: dx = (feed, story) nudge, story_k = story enlargement instead of K, for wide stances.
# Left is the red corner, right the blue, as on the NFP 2 fight sheet.
FIGHTS = {
    "macneil-villeges": dict(bout=("PROFESSIONAL ", "KICKBOXING"), detail=("135 LBS", "4 OZ GLOVES"), fighters=[
        dict(first="LIAM", last="MACNEIL", gym="KTA NASHUA", code="MACNEIL", img="nfp2-liam-macneil.webp",
             eye=261.5, cx=458, scale=0.52, contrast=1.06, bright=0.97, sat=0.96, tint=(1.0, 1.0, 1.0)),
        dict(first="JOSH", last="VILLEGES", gym="RECON MMA", code="VILLEGES", img="nfp2-josh-villeges.webp",
             eye=336, cx=464, scale=0.44, contrast=1.10, bright=0.92, sat=0.84, tint=(0.97, 1.0, 1.05)),   # phone flash, cooled to match
    ]),
    "graves-bourque": dict(bout=("AMATEUR ", "MMA"), detail=("145 LBS",), fighters=[
        dict(first="JUSTIN", last="GRAVES", gym="MONGOOSE TRAINING ACADEMY", code="GRAVES", img="nfp2-justin-graves.webp",
             eye=115.0, cx=305.6, scale=0.82, contrast=1.04, bright=0.94, sat=0.86, tint=(0.98, 1.0, 1.03),
             dx=(-4, -4), story_k=1.0),          # fists out wide: kept clear of the frame edge and the VS
        dict(first="TYLER", last="BOURQUE", gym="GATE CITY MMA", code="BOURQUE", img="nfp2-tyler-bourque.webp",
             eye=147.0, cx=245.5, scale=0.76, contrast=1.08, bright=0.95, sat=0.90, tint=(1.0, 1.0, 1.02),
             story_k=1.0),                      # matches Graves in the story
    ]),
    "skelli-movessian": dict(title=True, bout=("NFP 155 LB MMA ", "CHAMPIONSHIP"), detail=(), fighters=[
        dict(first="RONALD", last="SKELLI", gym="TEAM LINK HOOKSETT", code="SKELLI", img="nfp2-ronald-skelli.webp",
             eye=151.3, cx=256.0, scale=0.705, contrast=1.04, bright=0.95, sat=0.88, tint=(0.97, 1.0, 1.04)),   # red pads warm him: cooled
        dict(first="JOE", last="MOVESSIAN", gym="ZICHELLE MMA", code="MOVESSIAN", img="nfp2-joe-movessian.webp",
             eye=227.2, cx=275.9, scale=0.648, contrast=1.06, bright=0.95, sat=0.92, tint=(1.0, 1.0, 1.0)),
    ]),
    "grondin-coreas-landaverde": dict(bout=("AMATEUR ", "KICKBOXING"), detail=("150 LBS",), fighters=[
        dict(first="NELSON “NELLY”", last="GRONDIN", gym="TEAM LINK HOOKSETT", code="GRONDIN", img="nfp2-nelson-grondin.webp",
             eye=163.4, cx=227.3, scale=0.609, contrast=1.04, bright=0.95, sat=0.88, tint=(0.97, 1.0, 1.04)),   # red pads warm him: cooled
        dict(first="JHOSTIN", last="COREAS\nLANDAVERDE", gym="ZICHELLE MMA", code="COREAS", img="nfp2-jhostin-coreas-landaverde.webp",
             eye=228.5, cx=411.1, scale=0.472, contrast=1.06, bright=0.93, sat=0.86, tint=(1.0, 1.0, 1.0)),   # phone flash: toned down to sit with Grondin
    ]),
    "freni-lefsyk": dict(bout=("AMATEUR ", "MMA"), detail=("175 LBS",), fighters=[
        dict(first="CRAIG", last="FRENI", gym="GATE CITY MMA", code="FRENI", img="nfp2-craig-freni.webp",
             eye=118.7, cx=209.5, scale=0.97, contrast=1.06, bright=0.92, sat=0.88, tint=(0.98, 1.0, 1.03)),   # phone flash: toned down and cooled to sit with Lefsyk
        dict(first="SAWYER", last="LEFSYK", gym="ZICHELLE MMA", code="LEFSYK", img="nfp2-sawyer-lefsyk.webp",
             eye=254.0, cx=414.2, scale=0.525, contrast=1.04, bright=0.95, sat=0.90, tint=(1.0, 1.0, 1.0)),
    ]),
}
BOUT, DETAIL, FIGHTERS = FIGHTS[FIGHT]["bout"], FIGHTS[FIGHT]["detail"], FIGHTS[FIGHT]["fighters"]
TITLE = FIGHTS[FIGHT].get("title", False)

# ---------------------------------------------------------------- layout
if STORY:
    TITLE_PX, TITLE_Y = 150, 400       # cap tops at y 293, under the story header
    DATE_Y, VENUE_Y, T = 470, 512, 1.1 # T scales the lettering
    EYE_Y, K, FIGHTER_CX = 716, 1.06, (256, 810)
    FADE0, FADE1 = 1160, 1286          # fighters dissolve at the waist
    VS_Y, BOUT_Y, DETAIL_Y, NAMES_CY, NAME_CX = 1118, 1338, 1394, 1524, 296
    HOTEL_S, HOTEL_TOWER_Y, HOTEL_FADE0, HOTEL_FADE1 = 0.95, 520, 860, 1160
    LOGO_CY = 1712                     # sponsor row ends at y 1764, above the reply bar
    HAZE_CY, GLOW_CY, DARK_Y, BEAM_H = 420, 1520, 1300, 1300
else:
    TITLE_PX, TITLE_Y = 130, 134
    DATE_Y, VENUE_Y, T = 196, 232, 1.0
    EYE_Y, K, FIGHTER_CX = 370, 1.0, (262, 800)
    FADE0, FADE1 = 805, 925
    VS_Y, BOUT_Y, DETAIL_Y, NAMES_CY, NAME_CX = 712, 924, 974, 1092, 300
    HOTEL_S, HOTEL_TOWER_Y, HOTEL_FADE0, HOTEL_FADE1 = 0.85, 236, 500, 740
    LOGO_CY = 1264
    HAZE_CY, GLOW_CY, DARK_Y, BEAM_H = 130, 1090, 900, 900
NAME_W = 330                           # last names shrink to fit this
if TITLE:                              # Kim vs Cetoute values: names out wide, belt centred between them
    if STORY: BOUT_Y, BELT_W, BELT_CY, NAMES_CY, NAME_CX = 1334, 520, 1490, 1490, 156
    else:     BOUT_Y, BELT_W, BELT_CY, NAMES_CY, NAME_CX = 920, 500, 1062, 1062, 160
    NAME_W = 236                       # longest line of each name block; with the belt above it clears by ~10 px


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

WHITE, SOFT, GREEN = ((255, 255, 255), (214, 218, 216)), ((204, 211, 206), (172, 180, 174)), ((70, 230, 70), (16, 156, 16))


def put_text(img, runs, x, y, align="c", deep=True, halo=False):
    """runs: [(text, font, (top, bottom))] on one baseline; align l / c / r about x."""
    plain = [(t, f) for t, f, _ in runs]
    w = width_of(plain)
    x = x - w / 2 if align == "c" else x - w if align == "r" else x
    full, masks = text_mask(plain, x, y)
    if halo:                                            # dark cloud so lettering holds over a photo
        img.alpha_composite(shadow(full.filter(ImageFilter.MaxFilter(9)), 0, 0, 20, 0.8))
    img.alpha_composite(shadow(full, 0, 7 if deep else 4, 11 if deep else 6, 0.85))
    img.alpha_composite(shadow(full, 0, 3, 2, 0.9))
    for m, (_, _, (top, bottom)) in zip(masks, runs):
        img.alpha_composite(fill_with(m, top, bottom))
    return full


def fit(text, px, max_w):
    while width_of([(text, versa(px))]) > max_w: px -= 1
    return versa(px)


# ---------------------------------------------------------------- background
art = Image.open(SRC + "nfp2-hotel-cage.jpg").convert("RGB")
k = max(W / art.width, H / art.height)
bg = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
bx, by = (bg.width - W) // 2, (bg.height - H) // 2
bg = bg.crop((bx, by, bx + W, by + H)).filter(ImageFilter.GaussianBlur(40))
base = arr(ImageEnhance.Brightness(bg).enhance(0.30))

hotel = Image.open(SRC + "sheraton-night.webp").convert("RGB")
hotel = hotel.resize((round(hotel.width * HOTEL_S), round(hotel.height * HOTEL_S)), Image.LANCZOS)
hotel = hotel.filter(ImageFilter.UnsharpMask(radius=1.2, percent=50, threshold=2))
hotel = ImageEnhance.Brightness(hotel).enhance(0.84)
hx = round(W / 2 - 655 * HOTEL_S)                      # tower centre is source x=655
hy = round(HOTEL_TOWER_Y - 195 * HOTEL_S)              # tower tops are source y=195
canvas = Image.new("RGB", (W, H)); canvas.paste(hotel, (hx, hy))
ys = np.arange(H, dtype=np.float32)
ha = np.clip((ys - hy) / 130, 0, 1) * np.clip((HOTEL_FADE1 - ys) / (HOTEL_FADE1 - HOTEL_FADE0), 0, 1) ** 1.2
ha[(ys < hy) | (ys >= hy + hotel.height)] = 0
base = base * (1 - ha[:, None, None]) + arr(canvas) * ha[:, None, None]

beams = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(beams)
for x0, x1, spread in ((-40, 250, 120), (200, 330, 150), (880, 750, 150), (1120, 830, 120), (540, 540, 210)):
    bd.polygon([(x0 - 14, -60), (x0 + 14, -60), (x1 + spread, BEAM_H), (x1 - spread, BEAM_H)], fill=70)
beams = np.asarray(beams.filter(ImageFilter.GaussianBlur(38)), dtype=np.float32) / 255
beams *= np.clip(1 - ys / BEAM_H, 0, 1)[:, None] ** 1.2
base = screen(base, (150, 205, 165), beams * 0.55)
base = screen(base, (34, 62, 40), radial(W / 2, HAZE_CY, 620, 230, 1.6) * 0.95)   # haze behind the top block
yy, xx = np.mgrid[0:H, 0:W]
vig = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
base = base * (1 - 0.38 * np.clip((vig - 0.6) / 0.6, 0, 1) ** 1.5)[..., None]
img = img_of(base).convert("RGBA")

# ---------------------------------------------------------------- fighters
fade = np.clip((FADE1 - ys) / (FADE1 - FADE0), 0, 1) ** 1.3
for f, cx in zip(FIGHTERS, FIGHTER_CX):
    cut = Image.open(SRC + f["img"]).convert("RGBA")
    s = f["scale"] * (f.get("story_k", K) if STORY else K)
    cx += f.get("dx", (0, 0))[1 if STORY else 0]
    cut = cut.resize((round(cut.width * s), round(cut.height * s)), Image.LANCZOS)
    rgb = ImageEnhance.Color(cut.convert("RGB")).enhance(f["sat"])
    rgb = Image.merge("RGB", [c.point(lambda v, m=m: min(255, int(v * m))) for c, m in zip(rgb.split(), f["tint"])])
    rgb = ImageEnhance.Contrast(ImageEnhance.Brightness(rgb).enhance(f["bright"])).enhance(f["contrast"])
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.0, percent=40, threshold=2))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x, y = round(cx - f["cx"] * s), round(EYE_Y - f["eye"] * s)
    layer.paste(Image.merge("RGBA", (*rgb.split(), cut.getchannel("A"))), (x, y))
    a = np.asarray(layer.getchannel("A"), dtype=np.float32) * fade[:, None]
    alpha = Image.fromarray(a.astype(np.uint8))
    layer.putalpha(alpha)
    img.alpha_composite(shadow(alpha, 0, 10, 34, 0.42)) # soft dark halo lifts them off the hotel
    img.alpha_composite(layer)

# floor: the fighters and the hotel sink into near-black, with green pooled behind the lower block
a = arr(img)
a = a * (1 - 0.90 * np.clip((ys - DARK_Y) / 130, 0, 1) * np.clip(1 - (ys - DARK_Y - 130) / 2000, 0, 1))[:, None, None]
a = screen(a, (22, 110, 38), radial(W / 2, GLOW_CY, 560, 190, 1.6) * 0.42)
img = img_of(a).convert("RGBA")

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
put_text(img, [("SATURDAY MARCH 27", versa(50 * T), WHITE)], W / 2, DATE_Y)
put_text(img, [("SHERATON HOTEL  |  NASHUA, NH", versa(28 * T), SOFT)], W / 2, VENUE_Y, deep=False)

# ---------------------------------------------------------------- VS, bout line, names
put_text(img, [("VS", versa(64 * T), GREEN)], W / 2, VS_Y, halo=True)
f_bout = fit("".join(BOUT), round(56 * T), W - 160)     # long bout lines, like a title fight's, shrink to fit
put_text(img, [(BOUT[0], f_bout, WHITE), (BOUT[1], f_bout, GREEN)], W / 2, BOUT_Y, halo=True)

if DETAIL:
    f_det = versa(38 * T)
    runs = []
    for i, d in enumerate(DETAIL):                      # one or more facts, split by green bars
        if i: runs.append(("  |  ", f_det, GREEN))
        runs.append((d, f_det, WHITE))
    put_text(img, runs, W / 2, DETAIL_Y, deep=False, halo=True)

if TITLE:                                               # the belt, with a soft green glow and a drop shadow
    belt = Image.open(SRC + "nfp-belt.webp").convert("RGBA")
    belt = belt.resize((round(BELT_W), round(BELT_W * belt.height / belt.width)), Image.LANCZOS)
    bx, by = round(W / 2 - belt.width / 2), round(BELT_CY - belt.height / 2)
    bm = Image.new("L", (W, H), 0); bm.paste(belt.getchannel("A"), (bx, by))
    img.alpha_composite(shadow(bm, 0, 0, 40, 0.38, (22, 194, 22)))
    img.alpha_composite(shadow(bm, 0, 12, 18, 0.75))
    img.alpha_composite(belt, (bx, by))

f_first, f_code = versa(36 * T), versa(26 * T)
for f, cx in zip(FIGHTERS, (NAME_CX, W - NAME_CX)):
    last = f["last"].split("\n")                       # a two-part surname stacks, both lines one size
    f_last = min((fit(t, round(63 * T), NAME_W) for t in last), key=lambda fn: fn.size)
    lines = [(f["first"], f_first, SOFT, 16 * T)] + [(t, f_last, WHITE, 16 * T) for t in last]
    if f["gym"]: lines.append((f["gym"], fit(f["gym"], 27 * T, NAME_W), GREEN, 14 * T))   # long gym names shrink to fit
    if f["code"]: lines.append(("CODE: " + f["code"], f_code, SOFT, 0))
    total = sum(cap(fn) for _, fn, _, _ in lines) + sum(g for *_, g in lines[:-1])
    y = NAMES_CY - total / 2                             # both blocks centred on one line
    for i, (t, fn, col, gap) in enumerate(lines):
        y += cap(fn)
        put_text(img, [(t, fn, col)], cx, y, deep=(fn is f_last), halo=True)
        y += gap

sponsors, _, _ = sponsor_row(W, H, LOGO_CY)
img.alpha_composite(sponsors)

rng = np.random.default_rng(27)
g = arr(img) + rng.normal(0, 0.012, (H, W, 1)).astype(np.float32)
img_of(g).save(out, optimize=True)
print("wrote", out)
