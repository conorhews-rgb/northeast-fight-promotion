#!/usr/bin/env python3
"""Cut square fighter headshots out of the fight posters.

Each poster has the venue line above the fighters' heads and the discipline
line across their chests, both in white type that runs behind the faces. A
crop that touches either band comes out with stray letters in it, so the
window is found from the pixels: scan a strip between the two fighters, where
there is only dark arena behind, for rows of near white, and fit the square
between the last venue row and the first discipline row.

Face centres are measured by eye off a gridded render of each poster, in
1080-wide poster space. Posters that are not 1080 wide are scaled to match.

Run from the repo root:  python3 tools/make-fighter-headshots.py [poster ...]
With poster file names, only those posters are cut.
"""
import sys

from PIL import Image

POSTERS = "assets/img/posters"
OUT = "assets/img/fighters"
SIZE = 320          # output edge in px
PAD = 10            # clearance from each text band

# poster file -> [(slug, face centre x in 1080 space), left then right]
CARD = {
    "nfp1-barry-teague.webp":     [("connor-barry", 302), ("paul-teague", 768)],
    "nfp1-ferri-smythe.webp":     [("jake-ferri", 318), ("tyler-smythe", 783)],
    "nfp1-stocker-connerton.webp": [("owen-stocker", 330), ("julian-connerton", 800)],
    "nfp1-bernard-silva.jpg":     [("ben-bernard", 323), ("ramon-silva", 790)],
    "nfp1-pacy-juarez.jpg":       [("bruce-pacy", 311), ("kris-juarez", 777)],
    "nfp1-zahir-walsh.webp":      [("maria-zahir", 318), ("victoria-walsh", 782)],
    "nfp1-silva-medina.webp":     [("jeff-silva", 290), ("john-medina", 790)],
    "nfp1-mackey-burbach.webp":   [("shayne-mackey", 303), ("blane-burbach", 802)],
    "nfp1-johnson-fagan.webp":    [("james-johnson", 310), ("mike-fagan", 794)],
    "nfp1-acuna-drazhan.webp":    [("andrew-acuna", 305), ("kyrylo-drazhan", 795)],
    "nfp1-cetoute-duffy.webp":    [("jeff-cetoute", 318), ("tom-duffy", 796)],
    "nfp1-colon-kim.webp":        [("nate-colon", 316), ("armani-kim", 792)],
    "nfp1-kelly-st-felix.webp":   [("josh-kelly", 300), ("jean-st-felix", 786)],
    "nfp1-molai-nash.webp":       [("moeketsi-molai", 330), ("connor-nash", 760)],
}

# NFP 2 posters put the venue line just above the heads and the hotel's own
# SHERATON sign between the fighters, so the band scan above would read the
# sign as type. The square is given directly instead, in 1080 space:
# (slug, face centre x, top y, edge). Framed like the NFP 1 set: crown about
# 5% down, chin about 80% down. Slugs carry the card so the NFP 1 results keep
# the photos from that night. The grey venue line still shows faint letter
# bottoms down to about y 235 on every NFP 2 poster, so no top goes above
# 239; tall hair gets cut at the top edge instead (Movessian, Villeges).
FIXED = {
    "nfp2-kim-cetoute.webp":      [("nfp2-armani-kim", 283, 242, 260),
                                   ("nfp2-jeff-cetoute", 808, 239, 270)],
    "nfp2-skelli-movessian.webp": [("nfp2-ronald-skelli", 270, 256, 287),
                                   ("nfp2-joe-movessian", 800, 240, 316)],
    "nfp2-graves-bourque.webp":   [("nfp2-justin-graves", 255, 272, 260),
                                   ("nfp2-tyler-bourque", 805, 263, 247)],
    "nfp2-macneil-villeges.webp": [("nfp2-liam-macneil", 265, 240, 293),
                                   ("nfp2-josh-villeges", 790, 240, 258)],
}


def text_rows(im):
    """Rows in 1080 space whose centre strip carries white type."""
    k = im.width / 1080.0
    px = im.load()
    x0, x1 = int(420 * k), int(660 * k)
    rows = []
    for y1080 in range(300, 761):
        y = int(y1080 * k)
        white = sum(1 for x in range(x0, x1) if min(px[x, y]) > 215)
        if white > 12 * k:
            rows.append(y1080)
    return rows


def save(im, box, slug, note):
    shot = im.crop(box).resize((SIZE, SIZE), Image.LANCZOS)
    shot.save(f"{OUT}/{slug}.jpg", quality=86, optimize=True, progressive=True)
    print(f"  {slug:18s} {note}  box {box}")


def main():
    only = set(sys.argv[1:])
    for poster, fighters in FIXED.items():
        if only and poster not in only:
            continue
        im = Image.open(f"{POSTERS}/{poster}").convert("RGB")
        k = im.width / 1080.0
        for slug, cx, top, edge in fighters:
            box = tuple(round(v * k) for v in (cx - edge / 2, top, cx + edge / 2, top + edge))
            save(im, box, slug, f"fixed y {top}-{top + edge} ({edge}px)")

    for poster, fighters in CARD.items():
        if only and poster not in only:
            continue
        im = Image.open(f"{POSTERS}/{poster}").convert("RGB")
        k = im.width / 1080.0
        rows = text_rows(im)
        above = [y for y in rows if y <= 400]
        below = [y for y in rows if y >= 600]
        if not above or not below:
            raise SystemExit(f"{poster}: could not find both text bands")
        top, bottom = max(above) + PAD, min(below) - PAD
        edge = bottom - top
        for slug, cx in fighters:
            box = tuple(round(v * k) for v in (cx - edge / 2, top, cx + edge / 2, bottom))
            save(im, box, slug, f"window y {top}-{bottom} ({edge}px)")


if __name__ == "__main__":
    main()
