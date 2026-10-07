# Cassette label art: the A-side shell label (with its window cut out) and
# the B side. Album data from edition_art.ALBUM.
#   python design/media/cassette_art.py  ->  design/media/textures/cs_label_a.png, cs_label_b.png
import os

from PIL import Image, ImageDraw

from label_art import cover, font, OUT
from edition_art import ALBUM

PX = 1000 / 25.4                    # 1000 dpi
LAB = (5.0, 18.0, 95.4, 59.5)       # label on the shell (mm, cassette coordinates)
WIN = (13.0, 26.2, 87.4, 44.8)      # window through the label, over the clear band


def mm(v):
    return int(round(v * PX))


def label(side):
    w, h = LAB[2] - LAB[0], LAB[3] - LAB[1]
    im = Image.new("RGBA", (mm(w), mm(h)), (240, 239, 234, 255)); d = ImageDraw.Draw(im)
    # Upper field: the cover cropped into a band, title and artist over it.
    top = h - (WIN[3] - LAB[1])     # height above the window
    art = cover(mm(w), grain=True).convert("RGB")
    band = art.crop((0, int(art.height * 0.62), art.width, int(art.height * 0.62) + mm(top)))
    if side == "A":
        im.paste(band, (0, 0))
    else:
        im.paste(Image.new("RGB", band.size, (24, 24, 26)), (0, 0))
    ink = (242, 242, 236)
    d.text((mm(3.5), mm(2.6)), ALBUM["title"], font=font(mm(4.2)), fill=ink)
    d.text((mm(3.6), mm(7.6)), f'{ALBUM["artist"]}  ·  {ALBUM["year"]}', font=font(mm(1.7), mono=True), fill=ink)
    # Side letter, big, top right.
    d.text((mm(w - 10.5), mm(1.6)), side, font=font(mm(8.5)), fill=(255, 106, 31))
    # Lower strip, under the window: tracks for this side, tiny.
    tracks = ALBUM["tracks"][:6] if side == "A" else ALBUM["tracks"][6:]
    y0 = mm(h - (WIN[1] - LAB[1]) + 1.2)
    line = "   ".join(f"{i + (1 if side == 'A' else 7):02d} {t}" for i, t in enumerate(tracks))
    d.text((mm(3.6), y0), line[:120], font=font(mm(1.35), mono=True), fill=(30, 30, 30))
    d.text((mm(3.6), y0 + mm(2.4)), f'SIDE {side}  ·  {ALBUM["hometown"]}', font=font(mm(1.35), mono=True), fill=(120, 120, 118))
    # The window: cut clean through.
    hole = (mm(WIN[0] - LAB[0]), mm(LAB[3] - WIN[3]), mm(WIN[2] - LAB[0]), mm(LAB[3] - WIN[1]))
    m = Image.new("L", im.size, 255); ImageDraw.Draw(m).rounded_rectangle(hole, radius=mm(1.2), fill=0)
    im.putalpha(m)
    im.save(os.path.join(OUT, f"cs_label_{side.lower()}.png"))


if __name__ == "__main__":
    label("A"); label("B"); print("ok")
