# Label artwork for the media models: an invented cover rendered at print
# resolution, cropped to each label. Run: python design/media/label_art.py
# Writes design/media/textures/*.png.

import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
DPI = 1200 / 25.4  # pixels per mm: the label must hold up in a 4K close-up

TITLE, ARTIST, YEAR = "TELEMETRY", "THE LUNAR CHOIR", "2026"


def font(size, bold=True, mono=False):
    names = (["consolab.ttf", "consola.ttf"] if mono else []) + (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def cover(S, grain=True):
    """Grain poster: stepped gradient blades and a rising disc, on black."""
    im = Image.new("L", (S, S), 17)
    px = im.load()
    blades = 9
    for k in range(blades):
        x0, x1 = int(k * S / blades), int((k + 1) * S / blades)
        h = int(S * (0.25 + 0.5 * abs(math.sin(k * 1.7))))
        for x in range(x0, x1):
            v = int(17 + (240 - 17) * ((x - x0) / (x1 - x0)) ** 1.6 * 0.92)
            for y in range(S - h, S):
                px[x, y] = v
    d = ImageDraw.Draw(im)
    r = int(S * 0.11)
    cx, cy = int(S * 0.3), int(S * 0.38)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=244)
    rng = random.Random(7)
    if grain:
        im = Image.blend(im, Image.effect_noise((S, S), 38), 0.12)
    return im.convert("RGB")


def label(w_mm, h_mm, band_mm, name):
    W, H = int(w_mm * DPI), int(h_mm * DPI)
    art = cover(max(W, H))
    a = art.crop(((art.width - W) // 2, 0, (art.width - W) // 2 + W, H)).copy()
    d = ImageDraw.Draw(a)
    m = int(2.2 * DPI)
    d.text((m, m), TITLE, font=font(int(3.6 * DPI)), fill=(242, 242, 238))
    d.text((m, m + int(4.6 * DPI)), f"{ARTIST}  ·  {YEAR}", font=font(int(1.7 * DPI), mono=True), fill=(242, 242, 238))
    if band_mm:
        bh = int(band_mm * DPI)
        d.rectangle([0, H - bh, W, H], fill=(242, 241, 236))
        d.text((m, H - bh + int(1.6 * DPI)), TITLE, font=font(int(2.6 * DPI)), fill=(21, 21, 21))
        d.text((m, H - bh + int(5.0 * DPI)), "SIDE A  ·  12 TRACKS  ·  74 MIN", font=font(int(1.3 * DPI), mono=True), fill=(21, 21, 21))
        s = int(2.4 * DPI)
        d.rectangle([W - m - s, H - bh + int(1.8 * DPI), W - m, H - bh + int(1.8 * DPI) + s], fill=(255, 106, 31))
    a.save(os.path.join(OUT, name))
    return a


def spine(w_mm, h_mm, name):
    W, H = int(w_mm * DPI), int(h_mm * DPI)
    im = Image.new("RGB", (W, H), (242, 241, 236))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, int(H * 1.2), H], fill=(17, 17, 17))
    f = font(int(H * 0.52))
    d.text((int(H * 1.6), int(H * 0.2)), f"{TITLE}   {ARTIST}", font=f, fill=(21, 21, 21))
    s = int(H * 0.5)
    d.rectangle([W - int(H * 0.9) - s // 2, H // 2 - s // 2, W - int(H * 0.9) + s // 2, H // 2 + s // 2], fill=(255, 106, 31))
    im.save(os.path.join(OUT, name))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    label(36.6, 54.0, 11.0, "md_label_front.png")
    spine(60.0, 3.2, "md_label_spine.png")
    print("wrote", os.listdir(OUT))
