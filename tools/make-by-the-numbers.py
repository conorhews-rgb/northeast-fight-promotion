#!/usr/bin/env python3
"""Render an NFP 2 "BY THE NUMBERS" carousel for one bout, 1080x1350 per slide.

Slide 1 (cover): NFP 2, BY THE NUMBERS, both fighters' photos side by side in
black and white with a green VS on the seam, names, the bout line and the
sponsor row. Then one slide per fighter: the photo fills the top and sinks into
the dark, the name block sits on the fade, and six number tiles (big green
number, label, source line) fill the space above the sponsor row.

Lettering follows the flyers: "NFP 2" is Arial Black to match the logo, all
else Versa Versa (~/Library/Fonts/Versa-Versa.otf). House wording: labels and
facts only, " | " between facts, no full stops. A tile whose number is None
renders as a dim placeholder, so a slide can be laid out before its facts are in.

Photos live in assets/img/poster-src/. Each fighter's `frame` is the crop box
in the photo's own pixels for his slide; `cover` is the box for his half of
the cover.

Run from the repo root:
    python3 tools/make-by-the-numbers.py --fight=macneil-villeges OUT_DIR
writes OUT_DIR/<fight>-numbers-1.png, -2.png, -3.png
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from sponsor_row import sponsor_row

FIGHT = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fight=")), "macneil-villeges")
out_dir = [a for a in sys.argv[1:] if not a.startswith("--")][0]
SRC = "assets/img/poster-src/"
W, H = 1080, 1350
VERSA = os.path.expanduser("~/Library/Fonts/Versa-Versa.otf")
ARIAL_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
def versa(px): return ImageFont.truetype(VERSA, int(px))

# ---------------------------------------------------------------- the facts
# Tiles: (number, label, source line). Sources for each fact are in the comment beside it.
FIGHTS = {
    "macneil-villeges": dict(bout=("PROFESSIONAL ", "KICKBOXING"), detail=("135 LBS", "4 OZ GLOVES"), fighters=[
        dict(first="LIAM", last="MACNEIL", gym="KTA NASHUA", img="nfp2-liam-macneil-pads.jpg",
             frame=(330, 0, 2000, 1333), cover=(1040, 60, 1860, 1333), name_align="l", tiles=[
                 # Conor: no promotion names on Liam's slide, dates instead
                 ("2ND", "AT WORLDS", "SPAIN 2026"),                         # from Conor; ISKA Amateur Worlds, Madrid, Nov 5-8?
                 ("4-1", "AMATEUR RECORD", "BEFORE WORLDS"),                 # L CZ 74, W CZ 80, W BiB 14/16/17; Worlds bouts not counted - CONFIRM
                 ("1:15", "FIRST ROUND KO", "MARCH 22 2025"),                # Battle in Barre 16, vs Speckhardt
                 ("4-0", "UNBEATEN FIGHTER STOPPED", "SEPTEMBER 13 2025"),   # Battle in Barre 17, vs Serge Ushkevich (4-0), TKO R3 0:25
                 ("1", "AMATEUR TITLE", "AUGUST 24 2024"),                   # Battle in Barre 14, vacant featherweight title, UD vs Hayes - CONFIRM
                 ("0", "PRO FIGHTS", "NFP 2 IS HIS PRO DEBUT"),              # Tapology pro record 0-0-0 - CONFIRM
             ]),
        dict(first="JOSH", last="VILLEGES", gym="RECON MMA", img="nfp2-josh-villeges-cage.webp",
             frame=(0, 350, 1040, 1149), cover=(150, 400, 1040, 1513), name_align="l", tiles=[
                 # Little on public record; facts below are what exists plus this bout's own numbers
                 ("RD 3", "TKO WIN", "RFC 1  |  ROCKLAND 2021"),             # Tapology, 6 Aug 2021, vs Josh Ortega, kickboxing
                 ("2020", "FIRST BOUT ON RECORD", "FRIDAY NIGHT FIGHTS"),    # Tapology, 24 Jan 2020, kickboxing at 130
                 ("1-0", "PRO RECORD", "WIN OVER CONNOR MORRILL"),           # from Conor, Dec 2026 (Tapology shows 0-0-0, out of date)
                 ("135", "LBS", "PRO KICKBOXING"),                           # NFP 2 bout
                 ("4 OZ", "GLOVES", "PRO RULES"),                            # NFP 2 bout
                 ("0", "LOSSES", "UNDEFEATED IN 4 OZ GLOVES"),               # from Conor, Dec 2026
             ]),
    ]),
    # Title fight: the cover puts the NFP belt between the names. img=None draws a "PHOTO TO COME" panel.
    "kim-cetoute": dict(title=True, bout=("NFP 145 LB MUAY THAI ", "CHAMPIONSHIP"),
                        detail=("FIRST MUAY THAI TITLE IN NH HISTORY",), fighters=[
        dict(first="ARMANI", last="KIM", gym="GATE CITY MMA", img=None, frame=None, cover=None, tiles=[
                 ("0:29", "ROUND 2 TKO", "RING TITANS 1  |  2025"),          # combatreg/Tapology, 12 Sep 2025, vs Wayan Price, am Muay Thai 145
                 ("2-1", "AMATEUR RECORD", "ON FILE"),                       # L UD Johnson BiB 16 (Mar 2025), W Price, W Colon - CONFIRM (BiB 20 rematch?)
                 ("1-0", "AT NFP", "UD WIN OVER NATE COLON"),                # NFP 1, 24 Oct 2026, am kickboxing 150
                 ("145", "LBS", "MUAY THAI TKO AT THE TITLE WEIGHT"),        # Ring Titans 1 was 145 lb Muay Thai
                 ("HOME", "FIGHTING IN NASHUA", "GATE CITY MMA"),            # Tapology: out of Nashua NH
                 ("1", "COMMON OPPONENT", "JAMES JOHNSON"),                  # Kim L UD Johnson, BiB 16; Cetoute D/W vs Johnson, CZ 91/93
             ]),
        dict(first="JEFF", last="CETOUTE", gym="RAJASI MUAY THAI", img=None, frame=None, cover=None, tiles=[
                 ("3", "FIGHTS UNBEATEN", "SINCE FEB 2026"),                 # D Johnson CZ 91, W Johnson CZ 93, W Duffy NFP 1
                 ("2-1-1", "AMATEUR RECORD", "ON FILE"),                     # + L UD Angel Martinez, No Boundary Fight 21 (Jun 2024) - CONFIRM
                 ("1-0", "AT NFP", "UD WIN OVER TOM DUFFY"),                 # NFP 1, 24 Oct 2026, am kickboxing 145
                 ("145", "LBS", "WON AT THE TITLE WEIGHT AT NFP 1"),
                 ("2", "BOUTS WITH JAMES JOHNSON", "1 DRAW  |  1 WIN"),      # CZ 91 (21 Feb 2026) draw, CZ 93 (22 Aug 2026) UD
                 ("9", "ROUNDS UNBEATEN", "ALL 3 WENT THE DISTANCE"),        # three 3-round fights: D, W UD, W UD
             ]),
    ]),
}
BOUT, DETAIL, FIGHTERS = FIGHTS[FIGHT]["bout"], FIGHTS[FIGHT]["detail"], FIGHTS[FIGHT]["fighters"]
TITLE = FIGHTS[FIGHT].get("title", False)

# ---------------------------------------------------------------- helpers (as in make-fight-flyer.py)
def arr(im): return np.asarray(im.convert("RGB"), dtype=np.float32) / 255
def img_of(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
ys = np.arange(H, dtype=np.float32)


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
    if not bb: return layer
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
DIM = ((92, 100, 95), (70, 77, 72))


def put_text(img, runs, x, y, align="c", deep=True, halo=False):
    """runs: [(text, font, (top, bottom))] on one baseline; align l / c / r about x."""
    plain = [(t, f) for t, f, _ in runs]
    w = width_of(plain)
    x = x - w / 2 if align == "c" else x - w if align == "r" else x
    full, masks = text_mask(plain, x, y)
    if halo:
        img.alpha_composite(shadow(full.filter(ImageFilter.MaxFilter(9)), 0, 0, 20, 0.8))
    img.alpha_composite(shadow(full, 0, 7 if deep else 4, 11 if deep else 6, 0.85))
    img.alpha_composite(shadow(full, 0, 3, 2, 0.9))
    for m, (_, _, (top, bottom)) in zip(masks, runs):
        img.alpha_composite(fill_with(m, top, bottom))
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


def backdrop():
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
    base = screen(base, (22, 110, 38), radial(W / 2, 1060, 600, 240, 1.6) * 0.18)   # green pooled behind the tiles
    yy, xx = np.mgrid[0:H, 0:W]
    vig = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
    base = base * (1 - 0.38 * np.clip((vig - 0.6) / 0.6, 0, 1) ** 1.5)[..., None]
    return img_of(base).convert("RGBA")


def cover_fit(photo, box, w, h):
    """Crop `box` from the photo, then scale and centre-crop it to fill w x h."""
    p = photo.crop(box)
    k = max(w / p.width, h / p.height)
    p = p.resize((round(p.width * k), round(p.height * k)), Image.LANCZOS)
    x, y = (p.width - w) // 2, (p.height - h) // 2
    return p.crop((x, y, x + w, y + h))


def photo_of(f, key):
    """The fighter's photo and crop box, or a 'PHOTO TO COME' panel when img is None."""
    if f["img"]:
        photo = Image.open(SRC + f["img"]).convert("RGB")
        return photo, f[key] or (0, 0, photo.width, photo.height)
    p = Image.new("RGB", (1200, 1200), (46, 52, 48)); d = ImageDraw.Draw(p)
    for x in range(-1200, 1200, 60):
        d.line((x, 0, x + 1200, 1200), fill=(52, 59, 54), width=18)
    d.text((600, 560), f["last"] + " PHOTO", font=versa(90), fill=(110, 120, 113), anchor="ms")
    d.text((600, 640), "TO COME", font=versa(56), fill=(90, 98, 92), anchor="ms")
    return p, (0, 0, 1200, 1200)


def mono(p, lift=1.0):
    """Black and white with a faint green cast in the shadows, to sit in the NFP palette."""
    g = ImageEnhance.Contrast(p.convert("L")).enhance(1.12)
    a = np.asarray(g, dtype=np.float32)[..., None] / 255 * lift
    tint = np.array([0.93, 1.0, 0.95], np.float32)
    return img_of(a * tint + (1 - a) * 0.0)


def finish(img, path):
    rng = np.random.default_rng(27)
    g = arr(img) + rng.normal(0, 0.012, (H, W, 1)).astype(np.float32)
    img_of(g).save(path, optimize=True)
    print("wrote", path)


def name_block(img, f, x, y_top, align, first_px=36, last_px=84, gym_px=30, max_w=560):
    lines = [(f["first"], versa(first_px), SOFT, 14), (f["last"], fit(f["last"], last_px, max_w), WHITE, 16),
             (f["gym"], fit(f["gym"], gym_px, max_w), GREEN, 0)]
    y = y_top
    for i, (t, fn, col, gap) in enumerate(lines):
        y += cap(fn)
        put_text(img, [(t, fn, col)], x, y, align=align, deep=(i == 1), halo=True)
        y += gap
    return y


# ---------------------------------------------------------------- slide 1: cover
def cover(path):
    img = backdrop()
    top, bottom, seam = 300, 1010, 6
    half = (W - seam) // 2
    fade_top = np.clip((ys - top) / 90, 0, 1)
    fade_bot = np.clip((bottom - ys) / 230, 0, 1) ** 1.3
    for i, f in enumerate(FIGHTERS):
        photo, box = photo_of(f, "cover")
        p = mono(cover_fit(photo, box, half, bottom - top), 0.92)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        x = 0 if i == 0 else W - half
        layer.paste(p.convert("RGBA"), (x, top))
        a = np.zeros((H, W), np.float32); a[top:bottom, x:x + half] = 1
        a *= (fade_top * fade_bot)[:, None]
        layer.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
        img.alpha_composite(layer)
    # green seam down the middle, fading with the photos
    seam_l = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(seam_l)
    sd.rectangle((half, top, W - half - 1, bottom), fill=(22, 194, 22, 255))
    sa = np.asarray(seam_l.getchannel("A"), np.float32) * (fade_top * fade_bot)[:, None]
    seam_l.putalpha(Image.fromarray(sa.astype(np.uint8)))
    img.alpha_composite(shadow(seam_l.getchannel("A"), 0, 0, 14, 0.6, (22, 194, 22)))
    img.alpha_composite(seam_l)
    # dark floor under the names
    a = arr(img)
    a = a * (1 - 0.55 * np.clip((ys - 860) / 200, 0, 1))[:, None, None]
    img = img_of(a).convert("RGBA")

    nfp2(img, 130, W / 2, 134)
    fb = versa(62)
    put_text(img, [("BY THE ", fb, WHITE), ("NUMBERS", fb, GREEN)], W / 2, 210)
    put_text(img, [("SATURDAY MARCH 27  |  SHERATON HOTEL  |  NASHUA, NH", versa(26), SOFT)], W / 2, 252, deep=False)

    put_text(img, [("VS", versa(76), GREEN)], W / 2, 700, halo=True)
    if TITLE:                                           # the belt between the names, as on the title flyers
        belt = Image.open(SRC + "nfp-belt.webp").convert("RGBA")
        bw = 330
        belt = belt.resize((bw, round(bw * belt.height / belt.width)), Image.LANCZOS)
        bx, by = round(W / 2 - bw / 2), round(985 - belt.height / 2)
        bm = Image.new("L", (W, H), 0); bm.paste(belt.getchannel("A"), (bx, by))
        img.alpha_composite(shadow(bm, 0, 0, 40, 0.38, (22, 194, 22)))
        img.alpha_composite(shadow(bm, 0, 12, 18, 0.75))
        img.alpha_composite(belt, (bx, by))
    name_cx, name_w = ((190, W - 190), 330) if TITLE else ((W / 4, W * 3 / 4), 440)
    for f, cx in zip(FIGHTERS, name_cx):
        name_block(img, f, cx, 930, "c", first_px=34, last_px=66, gym_px=27, max_w=name_w)

    f_bout = fit("".join(BOUT), 48, W - 200)
    put_text(img, [(BOUT[0], f_bout, WHITE), (BOUT[1], f_bout, GREEN)], W / 2, 1126, halo=True)
    f_det = versa(32); runs = []
    for i, d in enumerate(DETAIL):
        if i: runs.append(("  |  ", f_det, GREEN))
        runs.append((d, f_det, WHITE))
    put_text(img, runs, W / 2, 1170, deep=False, halo=True)

    sponsors, _, _ = sponsor_row(W, H, 1264)
    img.alpha_composite(sponsors)
    finish(img, path)


# ---------------------------------------------------------------- slides 2 and 3: one fighter
PHOTO_H, FADE0, FADE1 = 830, 520, 830
TILE_TOP, TILE_H, TILE_GAP, MARGIN = 850, 104, 13, 48


def tile(img, x, y, w, h, number, label, source):
    box = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(box)
    d.rounded_rectangle((x, y, x + w, y + h), 10, fill=(8, 14, 10, 200), outline=(255, 255, 255, 34), width=2)
    img.alpha_composite(box)
    placeholder = number is None
    fn = versa(66)
    num = "?" if placeholder else number
    nw = width_of([(num, fn)])
    num_w = max(nw, 112)                                 # numbers share a column so labels line up
    put_text(img, [(num, fn, DIM if placeholder else GREEN)], x + 26, y + h / 2 + cap(fn) / 2, align="l")
    lx, lw = x + 26 + num_w + 20, w - (26 + num_w + 20) - 18
    f_label = fit(label, 30, lw)
    f_src = fit(source, 21, lw) if source else None
    if f_src:
        total = cap(f_label) + 12 + cap(f_src)
        y0 = y + (h - total) / 2 + cap(f_label)
        put_text(img, [(label, f_label, DIM if placeholder else WHITE)], lx, y0, align="l", deep=False)
        put_text(img, [(source, f_src, SOFT)], lx, y0 + 12 + cap(f_src), align="l", deep=False)
    else:
        put_text(img, [(label, f_label, DIM if placeholder else WHITE)], lx, y + h / 2 + cap(f_label) / 2,
                 align="l", deep=False)


def fighter_slide(f, path):
    img = backdrop()
    photo, box = photo_of(f, "frame")
    p = cover_fit(photo, box, W, PHOTO_H)
    p = ImageEnhance.Brightness(p).enhance(0.9)
    layer = p.convert("RGBA")
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0)); full.paste(layer, (0, 0))
    a = np.zeros((H, W), np.float32); a[:PHOTO_H] = 1
    a *= (np.clip((FADE1 - ys) / (FADE1 - FADE0), 0, 1) ** 1.4)[:, None]
    full.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    img.alpha_composite(full)
    # top shade so the header holds over a bright gym
    a = arr(img)
    a = a * (1 - 0.55 * np.clip((240 - ys) / 240, 0, 1) ** 1.2)[:, None, None]
    img = img_of(a).convert("RGBA")

    nfp2(img, 92, MARGIN, 116, align="l")
    fb = versa(40)
    put_text(img, [("BY THE ", fb, WHITE), ("NUMBERS", fb, GREEN)], MARGIN + 2, 170, align="l", halo=True)

    name_block(img, f, MARGIN, 636, "l", max_w=620)

    tw = (W - 2 * MARGIN - TILE_GAP) / 2
    for i, (number, label, source) in enumerate(f["tiles"][:6]):
        r, c = divmod(i, 2)
        tile(img, MARGIN + c * (tw + TILE_GAP), TILE_TOP + r * (TILE_H + TILE_GAP), tw, TILE_H, number, label, source)

    sponsors, _, _ = sponsor_row(W, H, 1264)
    img.alpha_composite(sponsors)
    finish(img, path)


os.makedirs(out_dir, exist_ok=True)
cover(os.path.join(out_dir, f"{FIGHT}-numbers-1.png"))
for i, f in enumerate(FIGHTERS):
    fighter_slide(f, os.path.join(out_dir, f"{FIGHT}-numbers-{i + 2}.png"))
