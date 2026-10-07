# CD artwork: the printed label side, the booklet front, the rear inlay,
# and the pressed band (pits only as far as the album runs).
#   python design/media/cd_art.py  ->  design/media/textures/cd_*.png
import math
import os

from PIL import Image, ImageDraw

from label_art import cover, font, OUT
from edition_art import ALBUM, ring_text
from edition_masks import TRACKS_S

PX = 1000 / 25.4
R_PRINT = (11.5, 58.5)              # screen-print area on the label side (mm)
R_HOLE, R_METAL, R_PROG0, R_PROG_MAX = 7.5, 22.0, 25.0, 58.0
FULL_S = 74 * 60                    # a 74-minute disc fills the programme to r 58


def mm(v):
    return int(round(v * PX))


def prog_radius(seconds):
    """Constant linear velocity: area grows linearly with time."""
    return math.sqrt(R_PROG0 ** 2 + (R_PROG_MAX ** 2 - R_PROG0 ** 2) * min(1.0, seconds / FULL_S))


def disc_print():
    """Label side: the cover in a broad ring, an unprinted silver band where
    the metal (and its rainbow) shows, the title and rim text."""
    S = mm(120); c = S / 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    art = cover(S, grain=True).convert("RGBA")
    ring = Image.new("L", (S, S), 0); rd = ImageDraw.Draw(ring)
    rd.ellipse([c - mm(R_PRINT[1])] * 2 + [c + mm(R_PRINT[1])] * 2, fill=255)
    rd.ellipse([c - mm(34)] * 2 + [c + mm(34)] * 2, fill=0)          # silver band 22-34 left unprinted
    im.paste(art, (0, 0), ring)
    # Inner printed ring: black, title small, round the hub.
    inner = Image.new("L", (S, S), 0); idr = ImageDraw.Draw(inner)
    idr.ellipse([c - mm(21.5)] * 2 + [c + mm(21.5)] * 2, fill=255)
    idr.ellipse([c - mm(R_PRINT[0])] * 2 + [c + mm(R_PRINT[0])] * 2, fill=0)
    im.paste(Image.new("RGBA", (S, S), (18, 18, 20, 255)), (0, 0), inner)
    ring_text(d, c, c, mm(17.6), f'{ALBUM["title"]}  ·  {ALBUM["artist"]}  ·  {ALBUM["year"]}  ·  ', mm(1.7), (236, 236, 230, 255), start_deg=-90)
    ring_text(d, c, c, mm(56.0), f'{ALBUM["hometown"]}  ·  12 TRACKS  ·  {sum(TRACKS_S) // 60} MIN  ·  PRESSED AUDIO DISC  ·  ', mm(1.5), (240, 240, 236, 255), start_deg=-90)
    im.save(os.path.join(OUT, "cd_print.png"))


def pressed_band():
    """Read-side map, 120 mm: white where pits are pressed, a dim ring at each
    track gap, black on the mirror band and beyond the programme."""
    S = mm(120) // 2; s = S / 120; c = S / 2
    im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im)
    end = prog_radius(sum(TRACKS_S)) + 0.6
    d.ellipse([c - end * s] * 2 + [c + end * s] * 2, fill=255)
    d.ellipse([c - (R_PROG0 - 1.6) * s] * 2 + [c + (R_PROG0 - 1.6) * s] * 2, fill=0)     # lead-in starts at 23.4
    t = 0
    for sec in TRACKS_S[:-1]:
        t += sec; r = prog_radius(t) * s
        d.ellipse([c - r - 1, c - r - 1, c + r + 1, c + r + 1], outline=110, width=2)
    im.save(os.path.join(OUT, "cd_band.png"))
    return prog_radius(sum(TRACKS_S))


def booklet():
    S = mm(120)
    im = cover(S, grain=True).convert("RGB"); d = ImageDraw.Draw(im)
    d.text((mm(6), mm(6)), ALBUM["title"], font=font(mm(9)), fill=(242, 242, 236))
    d.text((mm(6.3), mm(17)), f'{ALBUM["artist"]}  ·  {ALBUM["year"]}', font=font(mm(3), mono=True), fill=(242, 242, 236))
    im.save(os.path.join(OUT, "cd_booklet.png"))


def inlay():
    """Rear inlay, 138 x 118 mm seen through the base: the track list."""
    w, h = mm(138), mm(118)
    im = Image.new("RGB", (w, h), (238, 237, 232)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, mm(30)], fill=(20, 20, 22))
    d.text((mm(8), mm(9)), ALBUM["title"], font=font(mm(7)), fill=(242, 242, 236))
    for i, (t, s) in enumerate(zip(ALBUM["tracks"], TRACKS_S)):
        y = mm(38 + i * 5.6)
        d.text((mm(8), y), f"{i + 1:02d}", font=font(mm(2.4), mono=True), fill=(255, 106, 31))
        d.text((mm(16), y), t, font=font(mm(2.6)), fill=(25, 25, 25))
        d.text((mm(120), y), f"{s // 60}:{s % 60:02d}", font=font(mm(2.4), mono=True), fill=(90, 90, 88))
    im.save(os.path.join(OUT, "cd_inlay.png"))


if __name__ == "__main__":
    disc_print(); booklet(); inlay()
    print("programme ends at r = %.2f mm" % pressed_band())
