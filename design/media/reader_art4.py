# Screen faces for the CD and cassette hybrids.
#   python design/media/reader_art4.py  ->  design/media/textures/rd_scope.png, rd_7seg.png, rd_vfd.png, rd_hal.png
import math
import os

from PIL import Image, ImageDraw, ImageFilter

from label_art import font, OUT
from edition_art import ALBUM

# Seven segments as (x0, y0, x1, y1) in a unit cell 1 wide, 2 tall.
SEG = {"a": (0.1, 0.0, 0.9, 0.12), "b": (0.88, 0.06, 1.0, 0.98), "c": (0.88, 1.02, 1.0, 1.94), "d": (0.1, 1.88, 0.9, 2.0),
       "e": (0.0, 1.02, 0.12, 1.94), "f": (0.0, 0.06, 0.12, 0.98), "g": (0.1, 0.94, 0.9, 1.06)}
DIGIT = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def seg_text(d, x, y, w, text, on, off):
    for ch in text:
        if ch == ":":
            for yy in (0.6, 1.4):
                d.rectangle([x + w * 0.1, y + yy * w - w * 0.08, x + w * 0.26, y + yy * w + w * 0.08], fill=on)
            x += w * 0.45
            continue
        for k, (a, b, c, e) in SEG.items():
            d.rectangle([x + a * w, y + b * w, x + c * w, y + e * w], fill=on if k in DIGIT.get(ch, "") else off)
        x += w * 1.35


def glow(im, r=6, k=0.8):
    return Image.blend(im, Image.eval(im.filter(ImageFilter.GaussianBlur(r)), lambda v: min(255, int(v * 2))), k / 2)


def scope(path, S=800):
    """Phosphor vectorscope: a graticule and a soft L/R figure (Scope mode)."""
    im = Image.new("RGB", (S, S), (4, 10, 6)); d = ImageDraw.Draw(im)
    g = (24, 70, 36)
    for k in range(1, 8):
        d.line([(k * S / 8, 0), (k * S / 8, S)], fill=g, width=2); d.line([(0, k * S / 8), (S, k * S / 8)], fill=g, width=2)
    d.line([(0, 0), (S, S)], fill=g, width=2); d.line([(S, 0), (0, S)], fill=g, width=2)
    pts = []
    for i in range(3000):
        t = i * 0.031
        l = 0.6 * math.sin(t) + 0.25 * math.sin(3.1 * t + 1.0)
        r = 0.6 * math.sin(t + 0.35) + 0.22 * math.sin(2.7 * t)
        x, y = (l - r) * 0.7, (l + r) * 0.55
        pts.append((S / 2 + x * S / 2, S / 2 - y * S / 2))
    d.line(pts, fill=(120, 255, 150), width=2)
    glow(im, 8).save(path)


def seven(path, W=1000, H=300):
    """Red LED counter: track and time (the Lagonda dash)."""
    im = Image.new("RGB", (W, H), (14, 2, 2)); d = ImageDraw.Draw(im)
    on, off = (255, 40, 20), (40, 6, 6)
    seg_text(d, 50, 60, 80, "03", on, off)
    seg_text(d, 420, 60, 80, "1:52", on, off)
    glow(im, 5).save(path)


def vfd(path, W=1400, H=220):
    """Cyan VFD strip: title, track, a level bar, behind a fine mesh."""
    im = Image.new("RGB", (W, H), (4, 12, 14)); d = ImageDraw.Draw(im)
    c, dim = (90, 255, 230), (14, 50, 48)
    d.text((40, 30), ALBUM["title"], font=font(70, mono=True), fill=c)
    d.text((40, 120), "03  SIGNAL DECAY", font=font(44, mono=True), fill=c)
    seg_text(d, 820, 40, 40, "1:52", c, dim)
    for i in range(40):
        d.rectangle([820 + i * 13, 160, 829 + i * 13, 190], fill=c if i < 27 else dim)
    for x in range(0, W, 6):
        d.line([(x, 0), (x, H)], fill=(0, 0, 0), width=1)
    glow(im, 4).save(path)


def hal(path, W=640, H=460):
    """A 2001-style readout: white blocks of type, thin rules, small coloured bars."""
    im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    w = (240, 240, 236)
    d.text((30, 26), "AUDIO  CHANNEL  A", font=font(30, mono=True), fill=w)
    d.line([(30, 70), (W - 30, 70)], fill=w, width=3)
    d.text((30, 90), ALBUM["title"], font=font(66), fill=w)
    d.text((30, 170), ALBUM["artist"], font=font(28, mono=True), fill=w)
    for i, h in enumerate([0.9, 0.7, 0.8, 0.5, 0.6, 0.35, 0.45, 0.3, 0.25, 0.2, 0.3, 0.15]):
        x = 30 + i * 48
        d.rectangle([x, 400 - h * 160, x + 34, 400], fill=(220, 40, 30) if i == 2 else w)
    d.text((W - 170, 26), "03 / 12", font=font(30, mono=True), fill=w)
    im.save(path)


if __name__ == "__main__":
    j = lambda n: os.path.join(OUT, n)
    scope(j("rd_scope.png")); seven(j("rd_7seg.png")); vfd(j("rd_vfd.png")); hal(j("rd_hal.png"))
    print("ok")
