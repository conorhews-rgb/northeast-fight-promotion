#!/usr/bin/env python3
"""Render the two NFP 2 ticket posts, 1080x1350: ON SALE DECEMBER 20 and ON SALE NOW.

The NFP 2 look of the flyers: the Sheraton at night over the blurred
hotel-and-cage art, "NFP 2", date and venue on top, the sponsor row along the
bottom. The hero is a pair of event tickets drawn here, not a photo: black
stock, the logo over cage mesh on the left, NFP 2 with the date and
venue, a perforated stub with a barcode. They are built flat at twice the
size, lit, then set in perspective with a soft shadow, the back one darker and
out of focus, over a green glow, a light streak and a few sparks.

Under them the headline. "dec20": TICKETS ON SALE, DECEMBER 20, and the site
in an outlined pill. "now": the same post with a larger NOW as the green line;
nothing else differs. Three options neither post uses: bars=True flanks the
green line with two bars of light, solid=True puts the site on a solid green
button, heat=1.0 brightens the glow. Edit POSTS to change the
wording, TICKET to change what is printed on the ticket.

"NFP 2" is Arial Black to match the logo; all other lettering is Versa Versa
(~/Library/Fonts/Versa-Versa.otf). On a machine without them pass
--font=FILE and --title-font=FILE.

Run from the repo root:
    python3 tools/make-ticket-posts.py OUT_DIR [dec20] [now]
writes OUT_DIR/nfp2-tickets-dec20.png and OUT_DIR/nfp2-tickets-now.png
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
from sponsor_row import sponsor_row


def opt(name, default):
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--" + name + "=")), default)

args = [a for a in sys.argv[1:] if not a.startswith("--")]
out_dir, ONLY = args[0], args[1:]
SRC = "assets/img/poster-src/"
W, H = 1080, 1350
SS = 2                                 # the tickets are built and set in perspective at this multiple
VERSA = opt("font", os.path.expanduser("~/Library/Fonts/Versa-Versa.otf"))
ARIAL_BLACK = opt("title-font", "/System/Library/Fonts/Supplemental/Arial Black.ttf")


def versa(px):
    f = ImageFont.truetype(VERSA, int(px))
    try: f.set_variation_by_axes([800])         # a variable stand-in: use its extra-bold
    except Exception: pass
    return f


POSTS = {
    "dec20": dict(lead="TICKETS ON SALE", big="DECEMBER 20", bars=False, site="NFPFIGHTS.COM", solid=False, heat=0.0),
    "now":   dict(lead="TICKETS ON SALE", big="NOW",         bars=False, site="NFPFIGHTS.COM", solid=False, heat=0.0),
}
DATE, VENUE = "SATURDAY MARCH 27", "SHERATON HOTEL  |  NASHUA, NH"
TICKET = dict(eyebrow="OFFICIAL EVENT TICKET", date="SATURDAY MARCH 27 2027", venue="SHERATON HOTEL  |  NASHUA, NH",
              stub="ADMIT ONE", serial="NFP 2  |  03.27.27")

# layout (feed)
TITLE_PX, TITLE_Y = 130, 134
DATE_Y, VENUE_Y = 196, 232
HOTEL_S, HOTEL_TOWER_Y, HOTEL_FADE0, HOTEL_FADE1 = 0.83, 236, 470, 720
FRONT = dict(cx=532, cy=655, w=836, rot=-7.0, tilt=0.050)    # centre, width, degrees, right edge nearer
BACK = dict(cx=507, cy=616, w=800, rot=-13.0, tilt=0.050)      # fanned from the front ticket's left end, clear of the hotel's sign
LEAD_Y, LEAD_PX = 946, 78              # TICKETS ON SALE baseline
BIG_CAP = {"dec20": 96, "now": 116}    # cap height of the green line
BIG_GAP = {"dec20": 30, "now": 27}     # lead baseline to the top of the green line
PILL_GAP, PILL_H = {"dec20": 34, "now": 30}, 58   # green line baseline to the pill, pill height
LOGO_CY = 1264
GREEN_RGB = (40, 206, 40)


# ---------------------------------------------------------------- helpers
def arr(im): return np.asarray(im.convert("RGB"), dtype=np.float32) / 255
def img_of(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def radial(cx, cy, rx, ry, power=2.0, w=W, h=H):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    return np.clip(1 - d, 0, 1) ** power


def screen(base, color, amount):
    c = np.array(color, np.float32)[None, None, :] / 255 * amount[..., None]
    return 1 - (1 - base) * (1 - c)


def vgrad(w, h, top, bottom):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    g = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    return Image.fromarray(np.repeat(g, w, axis=1).astype(np.uint8))


def fill_with(mask, top, bottom):
    bb = mask.getbbox()
    layer = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    layer.paste(vgrad(mask.width, bb[3] - bb[1], top, bottom).convert("RGBA"), (0, bb[1]))
    layer.putalpha(mask)
    return layer


def shadow(mask, dx, dy, blur, opacity, color=(0, 0, 0)):
    m = ImageChops.offset(mask, dx, dy).filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", mask.size, color + (0,))
    layer.putalpha(m.point(lambda v: int(v * opacity)))
    return layer


def text_mask(size, runs, x, y, track=0.0):
    masks = []
    for t, f in runs:
        m = Image.new("L", size, 0); md = ImageDraw.Draw(m)
        if track:
            for ch in t:
                md.text((x, y), ch, font=f, fill=255, anchor="ls")
                x += md.textlength(ch, font=f) + track
        else:
            md.text((x, y), t, font=f, fill=255, anchor="ls")
            x += md.textlength(t, font=f)
        masks.append(m)
    full = masks[0]
    for m in masks[1:]: full = ImageChops.lighter(full, m)
    return full, masks


def width_of(runs, track=0.0):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    return sum(d.textlength(t, font=f) for t, f in runs) + track * (sum(len(t) for t, _ in runs) - 1)


def cap(f): return -f.getbbox("H", anchor="ls")[1]

WHITE, SOFT, GREEN = ((255, 255, 255), (214, 218, 216)), ((204, 211, 206), (172, 180, 174)), ((70, 230, 70), (16, 156, 16))
INK = ((8, 30, 10), (4, 20, 6))                             # dark lettering on the green button


def put_text(img, runs, x, y, align="c", deep=True, glow=0.0, track=0.0, flat=False):
    """runs: [(text, font, (top, bottom))] on one baseline; align l / c / r about x. Returns the ink mask."""
    plain = [(t, f) for t, f, _ in runs]
    w = width_of(plain, track)
    x = x - w / 2 if align == "c" else x - w if align == "r" else x
    full, masks = text_mask(img.size, plain, x, y, track)
    if not flat:
        img.alpha_composite(shadow(full, 0, 7 if deep else 4, 11 if deep else 6, 0.85))
        img.alpha_composite(shadow(full, 0, 3, 2, 0.9))
    if glow: img.alpha_composite(shadow(full, 0, 0, 22, glow, (22, 194, 22)))
    for m, (_, _, (top, bottom)) in zip(masks, runs):
        img.alpha_composite(fill_with(m, top, bottom))
    return full


def top_light(img, mask, amount):
    """A thin light edge along the top of the ink, as on the NFP 2 title."""
    edge = ImageChops.subtract(mask, ImageChops.offset(mask, 0, 2)).point(lambda v: int(v * amount))
    hl = Image.new("RGBA", img.size, (255, 255, 255, 0)); hl.putalpha(edge); img.alpha_composite(hl)


def cap_fit(text, cap_px, max_w):
    """The font whose capitals stand cap_px tall, shrunk if text would pass max_w."""
    px = 40
    while cap(versa(px + 1)) <= cap_px: px += 1
    while width_of([(text, versa(px))]) > max_w: px -= 1
    return versa(px)


# ---------------------------------------------------------------- the ticket, flat, at k x size
def ticket_face(k):
    """One ticket as RGBA, 880k x 330k: logo panel, lettering, perforation with a notch top and bottom, stub."""
    TW, TH, STUB, R, NOTCH = 880 * k, 330 * k, 186 * k, 15 * k, 14 * k
    PX = TW - STUB                                          # the perforation
    shape = Image.new("L", (TW, TH), 0); sd = ImageDraw.Draw(shape)
    sd.rounded_rectangle((0, 0, TW - 1, TH - 1), R, fill=255)
    for cy in (0, TH):
        sd.ellipse((PX - NOTCH, cy - NOTCH, PX + NOTCH, cy + NOTCH), fill=0)

    # stock: near-black with a lift from the top left
    yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
    face = np.empty((TH, TW, 3), np.float32)
    face[:] = np.array((17, 21, 19), np.float32) / 255
    face *= (1.10 - 0.42 * yy / TH)[..., None]
    face = screen(face, (40, 70, 48), radial(TW * .30, -TH * .2, TW * .8, TH * 1.5, 1.4, TW, TH) * 0.55)

    # left panel: cage mesh printed faintly into the stock, a green bloom, the logo on top
    ccx = 0.199 * TW
    mesh = Image.new("L", (TW, TH), 0); md = ImageDraw.Draw(mesh)
    step, run = 12.5 * k, TH / math.tan(math.radians(57))
    for i in range(-int(run // step) - 2, int(0.46 * TW // step) + 2):
        md.line((i * step, 0, i * step + run, TH), fill=255, width=max(1, k // 2))
        md.line((i * step + run, 0, i * step, TH), fill=255, width=max(1, k // 2))
    mesh = np.asarray(mesh, np.float32) / 255 * np.clip((0.44 * TW - xx) / (0.20 * TW), 0, 1) ** 1.3
    face = screen(face, (120, 190, 136), mesh * 0.13)
    face = screen(face, (24, 120, 44), radial(ccx, TH * .5, TW * .26, TH * .62, 1.5, TW, TH) * 0.50)
    img = img_of(face).convert("RGBA")

    logo = Image.open("assets/img/nfp-logo-alpha.png").convert("RGBA")
    logo = logo.crop(logo.getbbox())
    lh = round(0.765 * TH)
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    ll = Image.new("RGBA", (TW, TH), (0, 0, 0, 0)); ll.paste(logo, (round(ccx - logo.width / 2), round((TH - lh) / 2)))
    img.alpha_composite(shadow(ll.getchannel("A"), 0, 3 * k, 4 * k, 0.75))
    img.alpha_composite(ll)

    # security print: fine green waves across the body, a finer set on the stub
    waves = Image.new("L", (TW, TH), 0); wd = ImageDraw.Draw(waves)
    for i in range(15):
        ph, amp = i * 0.47, (10 + 5 * math.sin(i * 1.3)) * k
        pts = [(x, TH * (0.10 + 0.058 * i) + amp * math.sin(x / (58.0 * k) + ph) + 0.5 * amp * math.sin(x / (23.0 * k) - ph))
               for x in range(int(0.30 * TW), TW, 2 * k)]
        wd.line(pts, fill=255, width=max(1, k // 2))
    wv = np.asarray(waves, np.float32) * np.clip((xx - 0.30 * TW) / (0.14 * TW), 0, 1) * 0.125
    g = Image.new("RGBA", (TW, TH), (70, 220, 90, 0)); g.putalpha(Image.fromarray(wv.astype(np.uint8))); img.alpha_composite(g)

    # foil keylines just inside each part
    key = Image.new("L", (TW, TH), 0); kd = ImageDraw.Draw(key)
    m = 11 * k
    kd.rounded_rectangle((m, m, PX - NOTCH - 5 * k, TH - m), 8 * k, outline=255, width=max(1, k))
    kd.rounded_rectangle((PX + NOTCH + 5 * k, m, TW - m, TH - m), 8 * k, outline=255, width=max(1, k))
    kl = fill_with(key, (96, 236, 96), (18, 140, 24)); kl.putalpha(key.point(lambda v: int(v * 0.62))); img.alpha_composite(kl)

    # lettering on the body
    x0 = 0.392 * TW
    room = PX - NOTCH - 5 * k - 20 * k - x0                 # lettering stops 20k short of the body's keyline
    def fit(text, px):
        while width_of([(text, versa(px * k))]) > room: px -= 0.25
        return versa(px * k)
    f_eye, f_date, f_ven = versa(14.5 * k), fit(TICKET["date"], 26.5), fit(TICKET["venue"], 17)
    f_t = ImageFont.truetype(ARIAL_BLACK, 104 * k)
    y_t = 0.585 * TH                                        # NFP 2 baseline
    put_text(img, [(TICKET["eyebrow"], f_eye, GREEN)], x0 + 2 * k, y_t - cap(f_t) - 26 * k, align="l", flat=True, track=3.2 * k)
    track = -0.03 * 104 * k
    full, (white_m, green_m) = text_mask(img.size, [("NF", f_t), ("P 2", f_t)], x0 - 3 * k, y_t, track)
    img.alpha_composite(shadow(full, 0, 3 * k, 3 * k, 0.8))
    img.alpha_composite(fill_with(white_m, (255, 255, 255), (198, 204, 200)))
    img.alpha_composite(fill_with(green_m, (66, 228, 66), (14, 150, 14)))
    top_light(img, full, 0.4)
    put_text(img, [(TICKET["date"], f_date, WHITE)], x0, y_t + 22 * k + cap(f_date), align="l", flat=True)
    put_text(img, [(TICKET["venue"], f_ven, SOFT)], x0 + k, y_t + 22 * k + cap(f_date) + 17 * k + cap(f_ven), align="l", flat=True)

    # stub: lettering and barcode laid out lying down, then stood on end
    sw, sh = TH, STUB
    stub = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    f_ad, f_ser = versa(25 * k), versa(11.5 * k)
    inner = sw - 2 * 34 * k
    bar_h = 58 * k
    block = cap(f_ad) + 17 * k + bar_h + 13 * k + cap(f_ser)
    y = (sh - block) / 2 + 2 * k
    put_text(stub, [(TICKET["stub"], f_ad, GREEN)], sw / 2, y + cap(f_ad), flat=True,
             track=(inner - width_of([(TICKET["stub"], f_ad)])) / (len(TICKET["stub"]) - 1))
    y += cap(f_ad) + 17 * k
    rng = np.random.default_rng(327)
    bd = ImageDraw.Draw(stub); x = 34.0 * k; ink = True
    while x < 34 * k + inner:
        w = float(rng.choice((1, 1, 2, 3, 4), p=(.30, .30, .2, .13, .07))) * 1.55 * k
        w = min(w, 34 * k + inner - x)
        if ink: bd.rectangle((x, y, x + w - 1, y + bar_h), fill=(226, 232, 228, 255))
        x += w; ink = not ink
    y += bar_h + 13 * k
    put_text(stub, [(TICKET["serial"], f_ser, SOFT)], sw / 2, y + cap(f_ser), flat=True,
             track=(inner - width_of([(TICKET["serial"], f_ser)])) / (len(TICKET["serial"]) - 1))
    stub = stub.rotate(90, expand=True)
    img.alpha_composite(stub, (PX + (STUB - stub.width) // 2 + k, 0))

    # perforation: a row of punched holes, each with a lit lower lip
    pd = ImageDraw.Draw(img)
    r = 1.9 * k
    for i in range(int((TH - 2 * NOTCH - 14 * k) // (8.5 * k)) + 1):
        cy = NOTCH + 9 * k + i * 8.5 * k
        if cy > TH - NOTCH - 7 * k: break
        pd.ellipse((PX - r, cy - r + 0.8 * k, PX + r, cy + r + 0.8 * k), fill=(74, 88, 80, 255))
        pd.ellipse((PX - r, cy - r, PX + r, cy + r), fill=(2, 3, 2, 255))

    # light: a broad sheen and a tight streak across the stock, shade towards the lower left
    a = arr(img)
    d = (xx * 0.83 + yy * 0.56) / TW
    sheen = np.exp(-((d - 0.56) / 0.13) ** 2) * 0.085 + np.exp(-((d - 0.69) / 0.022) ** 2) * 0.075
    a = screen(a, (226, 255, 232), sheen)
    a *= (1 - 0.20 * np.clip(1 - d / 0.55, 0, 1))[..., None]
    a += np.random.default_rng(5).normal(0, 0.010, (TH, TW, 1)).astype(np.float32)   # paper tooth
    out = img_of(a).convert("RGBA"); out.putalpha(shape)
    return out


def coeffs(dst, src):
    """Perspective coefficients taking output points dst back to source points src."""
    A = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    return np.linalg.solve(np.array(A, np.float64), np.array(src, np.float64).reshape(8))


def set_ticket(face, cx, cy, w, rot, tilt):
    """The flat ticket set in the frame: width w, turned rot degrees, the +tilt end nearer the camera."""
    tw, th = face.size
    hw, hh = w * SS / 2, w * SS / 2 * th / tw
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dst = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        near = 1 + tilt * sx
        lx, ly = sx * hw * (1 + 0.35 * tilt * sx), sy * hh * near
        dst.append((cx * SS + lx * c - ly * s, cy * SS + lx * s + ly * c))
    big = face.convert("RGBa").transform((W * SS, H * SS), Image.PERSPECTIVE,
                                         coeffs(dst, [(0, 0), (tw, 0), (tw, th), (0, th)]), Image.BICUBIC)
    return big.resize((W, H), Image.LANCZOS).convert("RGBA")


def lay(img, layer, lift, dim=1.0, soft=0.0, rim=0.5):
    """Composite one ticket with its shadow, card edge and top light. lift = how far it floats."""
    if soft: layer = layer.filter(ImageFilter.GaussianBlur(soft))
    a = layer.getchannel("A")
    if dim != 1.0:
        rgb = ImageEnhance.Brightness(layer.convert("RGB")).enhance(dim)
        layer = Image.merge("RGBA", (*rgb.split(), a))
    img.alpha_composite(shadow(a, round(lift * .35), lift, lift * 1.15, 0.78))
    img.alpha_composite(shadow(a, 2, 6, 5, 0.70))
    thick = Image.new("RGBA", (W, H), (52, 62, 56, 0)); thick.putalpha(ImageChops.offset(a, 0, 2)); img.alpha_composite(thick)
    img.alpha_composite(layer)
    edge = ImageChops.subtract(a, ImageChops.offset(a, 0, 2)).filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: int(v * rim))
    hl = Image.new("RGBA", (W, H), (214, 255, 222, 0)); hl.putalpha(edge); img.alpha_composite(hl)


# ---------------------------------------------------------------- one post
def render(key):
    P = POSTS[key]; heat = P["heat"]
    ys = np.arange(H, dtype=np.float32)

    # background, as on the flyers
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
    ha = np.clip((ys - hy) / 130, 0, 1) * np.clip((HOTEL_FADE1 - ys) / (HOTEL_FADE1 - HOTEL_FADE0), 0, 1) ** 1.2
    ha[(ys < hy) | (ys >= hy + hotel.height)] = 0
    base = base * (1 - ha[:, None, None]) + arr(canvas) * ha[:, None, None]

    beams = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(beams)
    for x0, x1, spread in ((-40, 250, 120), (200, 330, 150), (880, 750, 150), (1120, 830, 120), (540, 540, 210)):
        bd.polygon([(x0 - 14, -60), (x0 + 14, -60), (x1 + spread, 900), (x1 - spread, 900)], fill=70)
    beams = np.asarray(beams.filter(ImageFilter.GaussianBlur(38)), dtype=np.float32) / 255
    beams *= np.clip(1 - ys / 900, 0, 1)[:, None] ** 1.2
    base = screen(base, (150, 205, 165), beams * 0.55)
    base = screen(base, (34, 62, 40), radial(W / 2, 130, 620, 230, 1.6) * 0.95)       # haze behind the top block

    # the floor sinks to near-black under the tickets; green pools behind the headline
    base = base * (1 - 0.90 * np.clip((ys - 800) / 150, 0, 1))[:, None, None]
    base = screen(base, (22, 110, 38), radial(W / 2, 1040, 600, 230, 1.6) * (0.40 + 0.14 * heat))

    # light behind the tickets: a wide green bloom, a hot core, and a streak that runs out past both ends
    tcx, tcy = 540, 622
    base = screen(base, (26, 150, 46), radial(tcx, tcy, 640, 330, 1.5) * (0.50 + 0.22 * heat))
    base = screen(base, (150, 255, 170), radial(tcx, tcy, 380, 190, 2.2) * (0.22 + 0.16 * heat))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sy = tcy + 26 + (xx - tcx) * math.tan(math.radians(FRONT["rot"]))            # the streak follows the front ticket
    fall = np.exp(-((xx - tcx) / 640) ** 2)
    streak = np.exp(-((yy - sy) / 2.2) ** 2) + np.exp(-((yy - sy) / 18) ** 2) * 0.40
    base = screen(base, (190, 255, 200), streak * fall * (0.74 + 0.22 * heat))

    vig = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
    base = base * (1 - 0.38 * np.clip((vig - 0.6) / 0.6, 0, 1) ** 1.5)[..., None]

    # sparks: out-of-focus discs behind, sharp motes around the tickets
    rng = np.random.default_rng(2027)
    dust = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(dust)
    for _ in range(16):
        x, y, r = rng.normal(tcx, 330), rng.normal(tcy, 170), rng.uniform(7, 20)
        dd.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(16, 44)))
    dust = dust.filter(ImageFilter.GaussianBlur(2.2))
    motes = Image.new("L", (W, H), 0); md = ImageDraw.Draw(motes)
    for _ in range(int(120 + 70 * heat)):
        x, y, r = rng.normal(tcx, 300), rng.normal(tcy + 10, 150), rng.uniform(0.6, 2.3) ** 1.25
        md.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(90, 255)))
    motes_a = np.asarray(motes.filter(ImageFilter.GaussianBlur(0.55)), np.float32) / 255
    halo_a = np.asarray(motes.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    base = screen(base, (70, 230, 90), np.asarray(dust, np.float32) / 255 * (0.8 + 0.3 * heat))
    base = screen(base, (60, 230, 80), halo_a * 1.5)
    base = screen(base, (214, 255, 220), motes_a * 0.85)
    img = img_of(base).convert("RGBA")

    # the tickets
    face = ticket_face(SS)
    back, front = set_ticket(face, **BACK), set_ticket(face, **FRONT)
    both = ImageChops.lighter(back.getchannel("A"), front.getchannel("A"))
    img.alpha_composite(shadow(both, 0, 0, 46, 0.50 + 0.22 * heat, (24, 200, 52)))     # backlight around the pair
    img.alpha_composite(shadow(both, 0, 0, 12, 0.34 + 0.16 * heat, (96, 240, 116)))
    lay(img, back, lift=18, dim=0.52 + 0.06 * heat, soft=1.4, rim=0.34)
    lay(img, front, lift=30, rim=0.55)

    # a few motes in front of the tickets, so they sit in the air and not on a backdrop
    front = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(front)
    for _ in range(int(16 + 12 * heat)):
        x, y, r = rng.normal(tcx, 330), rng.normal(tcy + 20, 170), rng.uniform(0.8, 2.6)
        fd.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(110, 255)))
    a = arr(img)
    a = screen(a, (60, 230, 80), np.asarray(front.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255 * 1.4)
    a = screen(a, (220, 255, 226), np.asarray(front.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255 * 0.9)
    img = img_of(a).convert("RGBA")

    # top block
    ft = ImageFont.truetype(ARIAL_BLACK, TITLE_PX)
    track = -0.03 * TITLE_PX
    runs = [("NF", ft), ("P 2", ft)]
    full, (white_m, green_m) = text_mask(img.size, runs, (W - width_of(runs, track)) / 2, TITLE_Y, track)
    img.alpha_composite(shadow(full, 0, 13, 19, 0.70))
    img.alpha_composite(shadow(full, 0, 5, 4, 0.85))
    img.alpha_composite(shadow(green_m, 0, 0, 22, 0.34, (22, 194, 22)))
    img.alpha_composite(fill_with(white_m, (255, 255, 255), (206, 211, 208)))
    img.alpha_composite(fill_with(green_m, (58, 222, 58), (14, 152, 14)))
    top_light(img, full, 0.45)
    put_text(img, [(DATE, versa(50), WHITE)], W / 2, DATE_Y)
    put_text(img, [(VENUE, versa(28), SOFT)], W / 2, VENUE_Y, deep=False)

    # headline
    put_text(img, [(P["lead"], versa(LEAD_PX), WHITE)], W / 2, LEAD_Y)
    f_big = cap_fit(P["big"], BIG_CAP[key], W - 2 * 64)
    big_y = LEAD_Y + BIG_GAP[key] + cap(f_big)
    m = put_text(img, [(P["big"], f_big, GREEN)], W / 2, big_y, glow=0.34 + 0.10 * heat)
    top_light(img, m, 0.30)
    if P["bars"]:                                       # optional: the green line between two bars of light
        bw = width_of([(P["big"], f_big)])
        cy = big_y - cap(f_big) / 2
        a = arr(img)
        for x_in, sign in ((W / 2 - bw / 2 - 34, -1), (W / 2 + bw / 2 + 34, 1)):
            t = np.clip((xx - x_in) * sign / (abs(x_in - (64 if sign < 0 else W - 64))), 0, 1)
            on = ((xx - x_in) * sign >= 0) & (t < 1)
            fade = (1 - t) ** 1.6 * on
            a = screen(a, (70, 236, 84), np.exp(-((yy - cy) / 2.6) ** 2) * fade * 0.95)
            a = screen(a, (40, 200, 60), np.exp(-((yy - cy) / 14) ** 2) * fade * 0.30)
        img = img_of(a).convert("RGBA")

    # the site, in a pill
    f_site = versa(31)
    track = 2.5
    pw = width_of([(P["site"], f_site)], track) + 2 * 46
    y0 = round(big_y + PILL_GAP[key]); y1 = y0 + PILL_H
    box = (round(W / 2 - pw / 2), y0, round(W / 2 + pw / 2), y1)
    pm = Image.new("L", (W, H), 0); ImageDraw.Draw(pm).rounded_rectangle(box, 10, fill=255)
    ty = (y0 + y1) / 2 + cap(f_site) / 2
    if P["solid"]:                                      # the green button of the announcement poster
        img.alpha_composite(shadow(pm, 0, 0, 22, 0.50, (22, 194, 22)))
        img.alpha_composite(shadow(pm, 0, 8, 10, 0.75))
        img.alpha_composite(fill_with(pm, (78, 226, 70), (24, 150, 30)))
        top_light(img, pm, 0.55)
        low = ImageChops.subtract(pm, ImageChops.offset(pm, 0, -3)).point(lambda v: int(v * 0.40))
        dk = Image.new("RGBA", (W, H), (0, 40, 6, 0)); dk.putalpha(low); img.alpha_composite(dk)
        put_text(img, [(P["site"], f_site, INK)], W / 2, ty, flat=True, track=track)
    else:                                               # frosted, with a green keyline
        img.alpha_composite(shadow(pm, 0, 8, 12, 0.6))
        frost = Image.blend(img.filter(ImageFilter.GaussianBlur(14)), Image.new("RGBA", (W, H), (5, 9, 7, 255)), 0.60)
        img.paste(frost, (0, 0), pm)
        rim = Image.new("L", (W, H), 0); ImageDraw.Draw(rim).rounded_rectangle(box, 10, outline=255, width=2)
        rl = fill_with(rim, (96, 236, 96), (18, 150, 24)); rl.putalpha(rim.point(lambda v: int(v * 0.85))); img.alpha_composite(rl)
        put_text(img, [(P["site"], f_site, WHITE)], W / 2, ty, deep=False, track=track)

    sponsors, top, _ = sponsor_row(W, H, LOGO_CY)
    img.alpha_composite(sponsors)

    g = arr(img) + np.random.default_rng(27).normal(0, 0.012, (H, W, 1)).astype(np.float32)
    path = os.path.join(out_dir, "nfp2-tickets-%s.png" % key)
    img_of(g).save(path, optimize=True)
    print("wrote", path, "| green line baseline", round(big_y), "| pill", y0, y1, "| sponsors top", round(top))


os.makedirs(out_dir, exist_ok=True)
for key in POSTS:
    if not ONLY or key in ONLY: render(key)
