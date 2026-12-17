#!/usr/bin/env python3
"""Render 15 feed posts (1080x1350) for Kim vs Cetoute, the NFP 145 lb Muay Thai Championship at NFP 2.

Seven posts carry both fighters, eight carry one. They follow the NFP 2 look of the flyers and the
by-the-numbers carousel: dark green backdrop, "NFP 2" in Arial Black, everything else in Versa Versa
(~/Library/Fonts/Versa-Versa.otf), the sponsor row along the bottom. House wording: labels, names and
facts only on the art, " | " between facts, no full stops, no other promotion named (dates instead).

Photos are Paperview's from the NFP 1 gallery, pulled from Pixieset's CDN by key and cached in the temp
dir. Facts and where they come from:
  Kim, Gate City MMA, red corner, 2-1 (NFP 2 fight sheet)
    L UD James Johnson, 22 Mar 2025, Muay Thai (Tapology)
    W TKO RD 2 0:29 Wayan Price, 12 Sep 2025, Muay Thai (Tapology)
    W UD Nate Colon, NFP 1, 24 Oct 2026
  Cetoute, Rajasi Muay Thai, blue corner, 2-1-1 (NFP 2 fight sheet)
    L UD Angel Martinez, 29 Jun 2024, Muay Thai (Tapology)
    D James Johnson, 21 Feb 2026; W UD James Johnson, 22 Aug 2026, kickboxing (Tapology)
    W UD Tom Duffy, NFP 1, 24 Oct 2026
  The bout: 5 x 2 min rounds (fight sheet); first Muay Thai title in NH history and the bonuses
  (src/pages/index.html, events.html); ticket codes KIM and CETOUTE (the flyer).

Run from the repo root:
    python3 tools/make-title-fight-posts.py OUT_DIR [POST_NUMBER ...]
"""
import os, sys, tempfile, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from sponsor_row import sponsor_row

out_dir = sys.argv[1]
ONLY = {int(a) for a in sys.argv[2:]}
SRC = "assets/img/poster-src/"
W, H = 1080, 1350
VERSA = os.path.expanduser("~/Library/Fonts/Versa-Versa.otf")
ARIAL_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
def versa(px): return ImageFont.truetype(VERSA, int(px))
CDN = "https://images.pixieset.com/922645521/{}-xxlarge.jpg"
CACHE = os.path.join(tempfile.gettempdir(), "nfp-photos")

PHOTOS = {  # name: Pixieset key, set and position in the comment
    "kim-arms-wide":      "5512141fe82912318bc00586e95ea05c",  # kimvscolon 8
    "kim-arms-up-low":    "b886c0e55654321696b2c76db0ca6704",  # kimvscolon 39
    "kim-arms-wide-2":    "9f58591e8924891026d2c366d17c480d",  # kimvscolon 9
    "kim-high-kick":      "25dce825032bfe7a3a2023bec2404211",  # kimvscolon 19
    "kim-walkout":        "9e49bb1275b0f65f57bc691962748724",  # kimvscolon 0
    "kim-stance":         "6e3244937332c06c6eeae983f6b065b3",  # kimvscolon 37
    "kim-jab":            "f63b3d32bf197bc1dacd12bb475d6058",  # kimvscolon 22
    "kim-arms-up":        "a9e004a99ddfa9df163f243dfe967ea0",  # kimvscolon 7
    "kim-team":           "9b7224e1594b4280a6269313ef6f31a0",  # kimvscolon 53
    "kim-roar":           "1a9a39cb8c21e5169c9242d15a6a74ef",  # kimvscolon 42
    "cetoute-portrait":   "0bd11c4bb06732b7a771868b4d54b383",  # cetoutevsduffy 74
    "cetoute-roar":       "23c2aa1a75855dcc794829e8c602ae52",  # cetoutevsduffy 69
    "cetoute-look":       "ef4ed7b541538b282f6e7019238d4a65",  # cetoutevsduffy 68
    "cetoute-teep":       "1be7f3893d6b3b1a2a4177b9a8693e5e",  # cetoutevsduffy 34
    "cetoute-walkout":    "d904bb636ac76dd93bc1a3314ebd69dc",  # cetoutevsduffy 11
    "cetoute-stance":     "02cdfa29d0e766fbc1e83fef203f17f9",  # cetoutevsduffy 45
    "cetoute-right-hand": "0177ac2af69dd277d688b0016f7001c1",  # cetoutevsduffy 46
    "cetoute-flex":       "a50404f908b57a6cc2b8ae98f8574447",  # cetoutevsduffy 78
    "cetoute-team":       "6117e0b973aaf59321fd6e309a53dc3b",  # cetoutevsduffy 80
    "cetoute-point":      "712d031467a425e2d0f8d48df5b9eead",  # cetoutevsduffy 73
}
KIM = dict(first="ARMANI", last="KIM", gym="GATE CITY MMA", code="KIM")
CET = dict(first="JEFF", last="CETOUTE", gym="RAJASI MUAY THAI", code="CETOUTE")
BOUT = ("NFP 145 LB MUAY THAI ", "CHAMPIONSHIP")
INFO = "SATURDAY MARCH 27  |  SHERATON HOTEL  |  NASHUA, NH"
ys = np.arange(H, dtype=np.float32)


# ---------------------------------------------------------------- helpers (as in make-fight-flyer.py)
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
RED, BLUE = ((255, 96, 84), (196, 40, 36)), ((110, 170, 255), (40, 98, 214))       # corner colours, tale of the tape only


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
        if m.getbbox(): img.alpha_composite(fill_with(m, top, bottom))
    return full


def fit(text, px, max_w):
    while width_of([(text, versa(px))]) > max_w: px -= 1
    return versa(px)


def nfp2(img, px, x, y, align="c"):
    """The NFP 2 lockup in Arial Black, white NF and green P 2, as on every NFP 2 poster."""
    ft = ImageFont.truetype(ARIAL_BLACK, px)
    track = -0.03 * px
    runs = [("NF", ft), ("P 2", ft)]
    w = width_of(runs, track)
    x = x - w / 2 if align == "c" else x
    full, (white_m, green_m) = text_mask(runs, x, y, track)
    img.alpha_composite(shadow(full, 0, round(13 * px / 130), 19 * px / 130, 0.70))
    img.alpha_composite(shadow(full, 0, 5, 4, 0.85))
    img.alpha_composite(shadow(green_m, 0, 0, 22, 0.34, (22, 194, 22)))
    img.alpha_composite(fill_with(white_m, (255, 255, 255), (206, 211, 208)))
    img.alpha_composite(fill_with(green_m, (58, 222, 58), (14, 152, 14)))
    edge = ImageChops.subtract(full, ImageChops.offset(full, 0, 2)).point(lambda v: int(v * 0.45))
    hl = Image.new("RGBA", (W, H), (255, 255, 255, 0)); hl.putalpha(edge); img.alpha_composite(hl)


def backdrop(glow_cy=1060):
    """The flyers' dark green backdrop: blurred hotel-and-cage art, light beams, vignette."""
    art = Image.open(SRC + "nfp2-hotel-cage.jpg").convert("RGB")
    k = max(W / art.width, H / art.height)
    bg = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
    bx, by = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((bx, by, bx + W, by + H)).filter(ImageFilter.GaussianBlur(40))
    base = arr(ImageEnhance.Brightness(bg).enhance(0.26))
    beams = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(beams)
    for x0, x1, spread in ((-40, 250, 120), (200, 330, 150), (880, 750, 150), (1120, 830, 120), (540, 540, 210)):
        bd.polygon([(x0 - 14, -60), (x0 + 14, -60), (x1 + spread, 900), (x1 - spread, 900)], fill=70)
    beams = np.asarray(beams.filter(ImageFilter.GaussianBlur(38)), dtype=np.float32) / 255
    beams *= np.clip(1 - ys / 900, 0, 1)[:, None] ** 1.2
    base = screen(base, (150, 205, 165), beams * 0.45)
    base = screen(base, (22, 110, 38), radial(W / 2, glow_cy, 600, 240, 1.6) * 0.18)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
    base = base * (1 - 0.38 * np.clip((vig - 0.6) / 0.6, 0, 1) ** 1.5)[..., None]
    return img_of(base).convert("RGBA")


def mono(p, lift=1.0):
    """Black and white with a faint green cast, to sit in the NFP palette."""
    g = ImageEnhance.Contrast(p.convert("L")).enhance(1.12)
    a = np.asarray(g, dtype=np.float32)[..., None] / 255 * lift
    return img_of(a * np.array([0.93, 1.0, 0.95], np.float32))


def finish(img, name):
    sponsors, _, _ = sponsor_row(W, H, 1264)
    img.alpha_composite(sponsors)
    rng = np.random.default_rng(27)
    g = arr(img) + rng.normal(0, 0.012, (H, W, 1)).astype(np.float32)
    path = os.path.join(out_dir, name + ".png")
    img_of(g).save(path, optimize=True)
    print("wrote", path)


# ---------------------------------------------------------------- photos
def photo(name):
    key = PHOTOS[name]; path = os.path.join(CACHE, f"{key}-xxlarge.jpg")
    if not os.path.exists(path):
        req = urllib.request.Request(CDN.format(key), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=40) as r: data = r.read()
        with open(path + ".part", "wb") as f: f.write(data)
        os.replace(path + ".part", path)
    return Image.open(path).convert("RGB")


def cover(im, w, h, fx=.5, fy=.5, zoom=1.0):
    """Scale to fill w x h (times zoom), then crop around the focal point (fx, fy as fractions)."""
    s = max(w / im.width, h / im.height) * zoom
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(round(fx * im.width - w / 2), 0), im.width - w)
    y = min(max(round(fy * im.height - h / 2), 0), im.height - h)
    return im.crop((x, y, x + w, y + h))


def place(img, name, x, y, w, h, fx=.5, fy=.5, zoom=1.0, fade_t=0, fade_b=0, bw=False, lift=1.0):
    """A gallery photo cropped into (x, y, w, h), fading into the backdrop at the top and/or bottom."""
    p = cover(photo(name), w, h, fx, fy, zoom)
    p = mono(p, lift) if bw else ImageEnhance.Brightness(p).enhance(lift)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); layer.paste(p.convert("RGBA"), (x, y))
    a = np.zeros((H, W), np.float32); a[y:y + h, x:x + w] = 1
    if fade_t: a *= np.clip((ys - y) / fade_t, 0, 1)[:, None]
    if fade_b: a *= (np.clip((y + h - ys) / fade_b, 0, 1) ** 1.3)[:, None]
    layer.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    img.alpha_composite(layer)


def seam(img, x, y0, y1, fade_t=90, fade_b=230):
    """Green line between two photos, fading with them."""
    l = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(l).rectangle((x - 3, y0, x + 2, y1), fill=(22, 194, 22, 255))
    f = np.clip((ys - y0) / max(fade_t, 1), 0, 1) * np.clip((y1 - ys) / max(fade_b, 1), 0, 1) ** 1.3
    l.putalpha(Image.fromarray((np.asarray(l.getchannel("A"), np.float32) * f[:, None]).astype(np.uint8)))
    img.alpha_composite(shadow(l.getchannel("A"), 0, 0, 14, 0.6, (22, 194, 22)))
    img.alpha_composite(l)


def floor(img, y0, depth=200, strength=0.6):
    a = arr(img) * (1 - strength * np.clip((ys - y0) / depth, 0, 1))[:, None, None]
    return img_of(a).convert("RGBA")


# ---------------------------------------------------------------- shared pieces
def head_centre(img, label, info=INFO):
    nfp2(img, 130, W / 2, 134)
    f = fit("".join(label), 62, W - 120)
    put_text(img, [(label[0], f, WHITE), (label[1], f, GREEN)], W / 2, 210)
    put_text(img, [(info, versa(26), SOFT)], W / 2, 252, deep=False)


def head_left(img, label):
    nfp2(img, 84, 48, 100, align="l")
    put_text(img, [(label[0], versa(36), WHITE), (label[1], versa(36), GREEN)], 50, 148, align="l", halo=True)


def name_block(img, f, x, y_top, align, first_px=36, last_px=84, gym_px=30, max_w=560, gym=True):
    lines = [(f["first"], versa(first_px), SOFT, 14), (f["last"], fit(f["last"], last_px, max_w), WHITE, 16)]
    if gym: lines.append((f["gym"], fit(f["gym"], gym_px, max_w), GREEN, 0))
    y = y_top
    for i, (t, fn, col, gap) in enumerate(lines):
        y += cap(fn)
        put_text(img, [(t, fn, col)], x, y, align=align, deep=(i == 1), halo=True)
        y += gap
    return y


def bout_line(img, y=1126, px=48, detail=None):
    f = fit("".join(BOUT), px, W - 200)
    put_text(img, [(BOUT[0], f, WHITE), (BOUT[1], f, GREEN)], W / 2, y, halo=True)
    if detail: put_text(img, [(detail, versa(30), SOFT)], W / 2, y + 44, deep=False, halo=True)


def panel(img, x, y, w, h):
    box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(box).rounded_rectangle((x, y, x + w, y + h), 10, fill=(8, 14, 10, 200), outline=(255, 255, 255, 34), width=2)
    img.alpha_composite(box)


def tile(img, x, y, w, h, number, label, source, num_px=66, num_w=112, num_col=GREEN):
    """Big green number, then a label over a small source line."""
    panel(img, x, y, w, h)
    fn = versa(num_px)
    nw = max(width_of([(number, fn)]), num_w)
    put_text(img, [(number, fn, num_col)], x + 26, y + h / 2 + cap(fn) / 2, align="l")
    tx = x + 26 + nw + 24
    room = x + w - 22 - tx
    fl = fit(label, 30, room); fs = fit(source, 21, room)
    put_text(img, [(label, fl, WHITE)], tx, y + h / 2 - 5, align="l", deep=False)
    put_text(img, [(source, fs, SOFT)], tx, y + h / 2 + 5 + cap(fs), align="l", deep=False)


def belt(img, w, cy):
    b = Image.open(SRC + "nfp-belt.webp").convert("RGBA")
    b = b.resize((round(w), round(w * b.height / b.width)), Image.LANCZOS)
    bx, by = round(W / 2 - b.width / 2), round(cy - b.height / 2)
    bm = Image.new("L", (W, H), 0); bm.paste(b.getchannel("A"), (bx, by))
    img.alpha_composite(shadow(bm, 0, 0, 40, 0.38, (22, 194, 22)))
    img.alpha_composite(shadow(bm, 0, 12, 18, 0.75))
    img.alpha_composite(b, (bx, by))


def split(img, left, right, y0, y1, bw=False, lift=1.0, fade_b=230):
    """Two photos side by side with the green seam. left / right = (photo name, fx, fy, zoom)."""
    half = (W - 6) // 2
    for i, (name, fx, fy, zoom) in enumerate((left, right)):
        place(img, name, 0 if i == 0 else W - half, y0, half, y1 - y0, fx, fy, zoom, fade_t=90, fade_b=fade_b, bw=bw, lift=lift)
    seam(img, W // 2, y0, y1, 90, fade_b)


# ---------------------------------------------------------------- posts with both fighters
def tale_of_the_tape():
    img = backdrop()
    split(img, ("kim-arms-wide", .53, .42, 1.5), ("cetoute-portrait", .47, .46, 1.25), 290, 720)
    img = floor(img, 600, 140, 0.5)
    head_centre(img, ("TALE OF THE ", "TAPE"))
    put_text(img, [("VS", versa(70), GREEN)], W / 2, 560, halo=True)
    for f, cx in ((KIM, 270), (CET, 810)):
        name_block(img, f, cx, 652, "c", first_px=30, last_px=64, max_w=440, gym=False)
    rows = [("RECORD", "2-1", "2-1-1", WHITE, WHITE), ("GYM", "GATE CITY MMA", "RAJASI MUAY THAI", WHITE, WHITE),
            ("LAST FIGHT", "W  |  UD", "W  |  UD", WHITE, WHITE), ("AT NFP", "1-0", "1-0", WHITE, WHITE),
            ("CORNER", "RED", "BLUE", RED, BLUE)]
    y, rh, gap = 790, 68, 9
    for label, a, b, ca, cb in rows:
        panel(img, 48, y, W - 96, rh)
        base_y = y + rh / 2
        fl = versa(22)
        put_text(img, [(label, fl, SOFT)], W / 2, base_y + cap(fl) / 2, deep=False)
        for val, cx, col in ((a, 250, ca), (b, 830, cb)):
            fv = fit(val, 38, 330)
            put_text(img, [(val, fv, col)], cx, base_y + cap(fv) / 2, deep=False)
        y += rh + gap
    finish(img, "01-tale-of-the-tape")


def who_ya_got():
    img = backdrop()
    split(img, ("kim-arms-up-low", .49, .40, 1.0), ("cetoute-roar", .50, .42, 1.0), 290, 1010)
    img = floor(img, 820, 200, 0.6)
    head_centre(img, ("WHO YA ", "GOT?"))
    for f, cx in ((KIM, 270), (CET, 810)):
        name_block(img, f, cx, 900, "c", first_px=34, last_px=84, max_w=460, gym=True)
    bout_line(img, 1150, 44)
    finish(img, "02-who-ya-got")


def common_opponent():
    img = backdrop(980)
    head_centre(img, ("COMMON ", "OPPONENT"))
    put_text(img, [("JAMES JOHNSON", versa(84), WHITE)], W / 2, 372)
    put_text(img, [("KIM FOUGHT HIM ONCE  |  CETOUTE FOUGHT HIM TWICE", versa(26), SOFT)], W / 2, 414, deep=False)
    cols = ((KIM, 48, "kim-arms-wide-2", .52, .36, 1.9, [("L", "UNANIMOUS DECISION", "MARCH 2025  |  MUAY THAI")]),
            (CET, 552, "cetoute-look", .40, .42, 1.5, [("D", "DRAW", "FEB 2026  |  KICKBOXING"), ("W", "UNANIMOUS DECISION", "AUG 2026  |  KICKBOXING")]))
    for f, x, pic, fx, fy, zoom, res in cols:
        place(img, pic, x, 450, 480, 380, fx, fy, zoom, fade_b=140)
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(box).rectangle((x, 450, x + 480, 830), outline=(255, 255, 255, 30), width=2)
        img.alpha_composite(box)
        fl = versa(54)
        put_text(img, [(f["first"] + " ", versa(30), SOFT), (f["last"], fl, WHITE)], x + 240, 820, halo=True)
        y = 862 if len(res) == 2 else 920                # one result sits level with the middle of two
        for code, label, source in res:
            tile(img, x, y, 480, 104, code, label, source, num_w=64, num_col=GREEN if code == "W" else WHITE)
            y += 116
    bout_line(img, 1150, 40)
    finish(img, "03-common-opponent")


def first_title():
    img = backdrop()
    for name, y, fx, fy, tag, align in (("kim-high-kick", 290, .5, .52, "ARMANI KIM", "r"), ("cetoute-teep", 606, .56, .50, "JEFF CETOUTE", "r")):
        place(img, name, 0, y, W, 310, fx, fy, 1.0)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("L", (1, 120)); g.putdata([int(210 * i / 119) for i in range(120)])
        sh.paste(Image.merge("RGBA", (*[Image.new("L", (W, 120), 0)] * 3, g.resize((W, 120)))), (0, y + 190)); img.alpha_composite(sh)
        put_text(img, [(tag, versa(40), WHITE)], 40 if align == "l" else W - 40, y + 288, align=align, halo=True)
    line = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(line).rectangle((0, 600, W, 605), fill=(22, 194, 22, 255)); img.alpha_composite(line)
    top = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("L", (1, 110)); g.putdata([int(235 * (1 - i / 109) ** 1.4) for i in range(110)])
    top.paste(Image.merge("RGBA", (*[Image.new("L", (W, 110), 0)] * 3, g.resize((W, 110)))), (0, 290)); img.alpha_composite(top)
    head_centre(img, ("TITLE ", "FIGHT"))
    f = fit("THE FIRST MUAY THAI TITLE", 66, W - 110)
    put_text(img, [("THE FIRST MUAY THAI TITLE", f, WHITE)], W / 2, 1008)
    put_text(img, [("IN NEW HAMPSHIRE HISTORY", fit("IN NEW HAMPSHIRE HISTORY", 66, W - 110), GREEN)], W / 2, 1078)
    put_text(img, [("KIM VS CETOUTE  |  NFP 145 LB MUAY THAI CHAMPIONSHIP", versa(28), SOFT)], W / 2, 1150, deep=False)
    finish(img, "04-first-muay-thai-title")


def on_the_line():
    img = backdrop(560)
    a = screen(arr(img), (22, 110, 38), radial(W / 2, 500, 520, 230, 1.5) * 0.30); img = img_of(a).convert("RGBA")
    head_centre(img, ("ON THE ", "LINE"))
    belt(img, 820, 452)
    put_text(img, [("ARMANI KIM ", versa(44), WHITE), ("VS", versa(44), GREEN), (" JEFF CETOUTE", versa(44), WHITE)], W / 2, 664)
    bout_line(img, 726, 46)
    rows = [("5", "ROUNDS", "2 MINUTES EACH"), ("145", "LBS", "AMATEUR MUAY THAI"),
            ("$2,000", "FIGHT OF THE NIGHT", "$1,000 TO EACH FIGHTER"), ("$1,000", "PERFORMANCE OF THE NIGHT", "AMATEURS AND PROS ELIGIBLE")]
    y = 778
    for n, label, source in rows:
        tile(img, 48, y, W - 96, 92, n, label, source, num_px=60, num_w=250)
        y += 103
    finish(img, "05-on-the-line")


def big_two(name, word, left, right, bw, info):
    """FIGHT WEEK / FIGHT DAY: both fighters, one huge two-word line."""
    img = backdrop()
    split(img, left, right, 290, 1000, bw=bw, lift=0.95)
    img = floor(img, 760, 220, 0.7)
    head_centre(img, ("TITLE ", "FIGHT"), info)
    f = fit("FIGHT " + word, 190, W - 90)
    put_text(img, [("FIGHT ", f, WHITE), (word, f, GREEN)], W / 2, 1010, halo=True)
    put_text(img, [("ARMANI KIM ", versa(40), WHITE), ("VS", versa(40), GREEN), (" JEFF CETOUTE", versa(40), WHITE)], W / 2, 1082, halo=True)
    put_text(img, [("".join(BOUT), versa(28), SOFT)], W / 2, 1150, deep=False)
    finish(img, name)


# ---------------------------------------------------------------- posts with one fighter
def road_to_the_title(n, f, pic, fx, fy, zoom, rows):
    img = backdrop()
    rh, gap = 92, 12
    y = 1194 - len(rows) * rh - (len(rows) - 1) * gap
    place(img, pic, 0, 0, W, y - 20, fx, fy, zoom, fade_b=300)
    a = arr(img) * (1 - 0.55 * np.clip(1 - ys / 240, 0, 1))[:, None, None]; img = img_of(a).convert("RGBA")
    head_left(img, ("ROAD TO THE ", "TITLE"))
    name_block(img, f, 48, y - 216, "l")
    for code, label, source in rows:
        tile(img, 48, y, W - 96, rh, code, label, source, num_px=54, num_w=150, num_col=GREEN if code in ("W", "NEXT") else WHITE)
        y += rh + gap
    finish(img, f"{n:02d}-road-to-the-title-{f['last'].lower()}")


def ticket_code(n, f, pic, fx, fy, zoom):
    img = backdrop(1040)
    place(img, pic, 0, 0, W, 860, fx, fy, zoom, fade_b=320)
    a = arr(img) * (1 - 0.55 * np.clip(1 - ys / 240, 0, 1))[:, None, None]; img = img_of(a).convert("RGBA")
    head_left(img, ("TITLE ", "FIGHT"))
    name_block(img, f, 48, 640, "l")
    panel(img, 48, 880, W - 96, 300)
    put_text(img, [("TICKET CODE", versa(38), SOFT)], W / 2, 944, deep=False)
    fc = fit(f["code"], 150, W - 240)
    put_text(img, [(f["code"], fc, GREEN)], W / 2, 1028 + cap(fc) / 2 + 20)
    put_text(img, [("USE IT AT CHECKOUT  |  NFPFIGHTS.COM", versa(30), WHITE)], W / 2, 1150, deep=False)
    finish(img, f"{n:02d}-ticket-code-{f['last'].lower()}")


def team(n, f, pic, fx, fy, zoom, line):
    img = backdrop()
    place(img, pic, 0, 0, W, 930, fx, fy, zoom, fade_b=330)
    a = arr(img) * (1 - 0.55 * np.clip(1 - ys / 240, 0, 1))[:, None, None]; img = img_of(a).convert("RGBA")
    head_left(img, ("TITLE ", "FIGHT"))
    put_text(img, [(line, versa(34), SOFT)], W / 2, 936, halo=True)
    fg = fit(f["gym"], 96, W - 110)
    put_text(img, [(f["gym"], fg, WHITE)], W / 2, 956 + cap(fg) + 14, halo=True)
    bout_line(img, 1140, 40)
    finish(img, f"{n:02d}-team-{f['last'].lower()}")


def photo_card(n, f, pic, fx, fy, zoom, h=1060):
    img = backdrop()
    place(img, pic, 0, 0, W, h, fx, fy, zoom, fade_b=260)
    a = arr(img) * (1 - 0.55 * np.clip(1 - ys / 240, 0, 1))[:, None, None]; img = img_of(a).convert("RGBA")
    head_left(img, ("TITLE ", "FIGHT"))
    name_block(img, f, 48, 880, "l", last_px=110)
    put_text(img, [("".join(BOUT) + "  |  MARCH 27", versa(27), SOFT)], 50, 1176, align="l", deep=False, halo=True)
    finish(img, f"{n:02d}-{f['last'].lower()}")


POSTS = {
    1: tale_of_the_tape,
    2: who_ya_got,
    3: common_opponent,
    4: first_title,
    5: on_the_line,
    6: lambda: big_two("06-fight-week", "WEEK", ("kim-walkout", .42, .42, 1.0), ("cetoute-walkout", .47, .62, 1.6), True, INFO),
    7: lambda: big_two("07-fight-day", "DAY", ("kim-stance", .25, .56, 1.12), ("cetoute-stance", .66, .58, 1.12), False,
                       "TONIGHT  |  SHERATON HOTEL  |  NASHUA, NH"),
    8: lambda: road_to_the_title(8, KIM, "kim-jab", .70, .44, 1.3, [
        ("W", "TKO RD 2  |  0:29", "WAYAN PRICE  |  SEPT 2025  |  MUAY THAI"),
        ("W", "UNANIMOUS DECISION", "NATE COLON  |  NFP 1  |  OCT 2026"),
        ("NEXT", "JEFF CETOUTE", "NFP 145 LB MUAY THAI CHAMPIONSHIP  |  MARCH 27")]),
    9: lambda: road_to_the_title(9, CET, "cetoute-right-hand", .5, .5, 1.0, [
        ("D", "DRAW", "JAMES JOHNSON  |  FEB 2026"),
        ("W", "UNANIMOUS DECISION", "JAMES JOHNSON  |  AUG 2026"),
        ("W", "UNANIMOUS DECISION", "TOM DUFFY  |  NFP 1  |  OCT 2026"),
        ("NEXT", "ARMANI KIM", "NFP 145 LB MUAY THAI CHAMPIONSHIP  |  MARCH 27")]),
    10: lambda: ticket_code(10, KIM, "kim-arms-up", .5, .40, 1.0),
    11: lambda: ticket_code(11, CET, "cetoute-flex", .40, .45, 1.0),
    12: lambda: team(12, KIM, "kim-team", .52, .5, 1.0, "ARMANI KIM AND HIS CORNER"),
    13: lambda: team(13, CET, "cetoute-team", .47, .5, 1.0, "JEFF CETOUTE AND HIS TEAM"),
    14: lambda: photo_card(14, KIM, "kim-roar", .52, .45, 1.0),
    15: lambda: photo_card(15, CET, "cetoute-point", .5, .40, 1.0),
}

os.makedirs(out_dir, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)
for n, fn in POSTS.items():
    if not ONLY or n in ONLY: fn()
