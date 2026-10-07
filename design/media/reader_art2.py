# Screen faces for the cassette and CD readers.
#   python design/media/reader_art2.py  ->  design/media/textures/rd_vu.png, rd_glcd.png
import math
import os

from PIL import Image, ImageDraw

from label_art import font, OUT

TITLE = "TELEMETRY"


def vu(path, W=900, H=540, needle=-0.18):
    """A VU meter face: cream, an engraved scale from -20 to +3 with the red
    zone past 0, the needle at `needle` (a fraction of the arc, -0.5..0.5)."""
    im = Image.new("RGB", (W, H), (236, 228, 205)); d = ImageDraw.Draw(im)
    cx, cy, R = W / 2, H * 1.18, H * 0.98
    marks = [(-20, 0.0), (-10, 0.2), (-7, 0.32), (-5, 0.42), (-3, 0.55), (-2, 0.62), (-1, 0.7), (0, 0.78), (1, 0.85), (2, 0.92), (3, 1.0)]
    a0, a1 = math.radians(-50), math.radians(50)
    ang = lambda u: a0 + (a1 - a0) * u - math.pi / 2
    for k in range(101):
        u = k / 100; a = ang(u); red = u >= 0.78
        col = (190, 40, 30) if red else (40, 36, 30)
        r0 = R * (0.93 if k % 10 else 0.9)
        d.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + R * math.cos(a), cy + R * math.sin(a))], fill=col, width=2 if k % 10 else 4)
    for v, u in marks:
        a = ang(u); r = R * 0.82
        t = str(v) if v <= 0 else f"+{v}"
        f = font(int(H * 0.06), mono=True)
        d.text((cx + r * math.cos(a) - d.textlength(t, font=f) / 2, cy + r * math.sin(a) - H * 0.04), t, font=f, fill=(190, 40, 30) if v > 0 else (40, 36, 30))
    d.arc([cx - R, cy - R, cx + R, cy + R], math.degrees(ang(0.78)), math.degrees(ang(1.0)), fill=(190, 40, 30), width=10)
    f = font(int(H * 0.09)); d.text((cx - d.textlength("VU", font=f) / 2, H * 0.55), "VU", font=f, fill=(40, 36, 30))
    a = ang(0.5 + needle)
    d.line([(cx, cy), (cx + R * 1.02 * math.cos(a), cy + R * 1.02 * math.sin(a))], fill=(20, 20, 20), width=5)
    im.save(path)


def glcd(path, W=900, H=600):
    """The yellow-green graphic LCD from the cassette deck reference, showing
    the track in brackets (the board's Graphic LCD study)."""
    im = Image.new("RGB", (W, H), (190, 212, 62)); d = ImageDraw.Draw(im)
    ink = (28, 38, 8)
    f = font(int(H * 0.15), mono=True)
    t = "(TRACK 03)"
    d.text(((W - d.textlength(t, font=f)) / 2, H * 0.36), t, font=f, fill=ink)
    fs = font(int(H * 0.05), mono=True)
    d.text((W * 0.05, H * 0.06), "LS-1  SIDE A  44.1K", font=fs, fill=ink)
    d.text((W * 0.05, H * 0.62), "ORBIT OF THE QUIET MOON", font=fs, fill=ink)
    d.rectangle([W * 0.55, H * 0.84, W * 0.95, H * 0.9], fill=ink)
    d.text((W * 0.05, H * 0.84), "0:47", font=fs, fill=ink)
    im.save(path)


if __name__ == "__main__":
    vu(os.path.join(OUT, "rd_vu_l.png"), needle=-0.12)
    vu(os.path.join(OUT, "rd_vu_r.png"), needle=-0.18)
    glcd(os.path.join(OUT, "rd_glcd.png"))
    print("ok")
