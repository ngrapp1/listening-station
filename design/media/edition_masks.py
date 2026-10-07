# Maps for the MiniDisc edition studies, drawn in millimetres and projected
# straight down onto the shell or the disc.
#   python design/media/edition_masks.py  ->  design/media/textures/em_*.png
#
# Shell maps cover the 72 x 68 mm front at 20 px/mm (row 0 = the insert end).
# The disc map covers the 64 mm disc at 32 px/mm, centred.

import math
import os

from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
W, H = 72.0, 68.0
DISC_C = (33.0, 34.8)
SPX = 20          # shell px/mm
DPX = 32          # disc px/mm

# A pre-recorded (pressed) disc carries pits only as far as the programme
# runs, so the rainbow band ends at a radius set by the album's length, with
# a faint ring at each track gap. Area grows linearly with time.
PROGRAMME_R = (15.4, 30.8)   # programme start radius, radius at 80 minutes
FULL_MIN = 80.0
TRACKS_S = [262, 247, 231, 198, 305, 214, 276, 189, 341, 258, 233, 294]  # Telemetry, invented


def radius_at(seconds):
    r0, r1 = PROGRAMME_R
    return math.sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * min(1.0, seconds / 60 / FULL_MIN))


def shell_canvas():
    return Image.new("L", (int(W * SPX), int(H * SPX)), 0)


def sxy(x, y):
    return x * SPX, (H - y) * SPX


def ring_window():
    """Maxell XL style: an opaque shell with a circular stripe of window."""
    im = shell_canvas(); d = ImageDraw.Draw(im)
    cx, cy = sxy(*DISC_C)
    for r, v in ((30.4, 255), (23.2, 0)):
        d.ellipse([cx - r * SPX, cy - r * SPX, cx + r * SPX, cy + r * SPX], fill=v)
    return im


def teardrop_window():
    """Maxell GS style: a teardrop window, its round end over the disc, the
    point running toward the top-right corner."""
    im = shell_canvas(); d = ImageDraw.Draw(im)
    cx, cy = sxy(*DISC_C)
    r = 26.0 * SPX
    tip = sxy(64.5, 62.5)
    dx, dy = tip[0] - cx, tip[1] - cy
    L = math.hypot(dx, dy); a = math.atan2(dy, dx); b = math.asin(r / L)
    p1 = (cx + r * math.cos(a + math.pi / 2 - b), cy + r * math.sin(a + math.pi / 2 - b))
    p2 = (cx + r * math.cos(a - math.pi / 2 + b), cy + r * math.sin(a - math.pi / 2 + b))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    d.polygon([p1, tip, p2, (cx, cy)], fill=255)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def shaped_window(shape):
    """The teardrop's siblings, each from an owner image: a porthole and a
    pill (the silver recorder), an octagon (the octagonal player), a D (the
    D-shaped reader). The label covers the left of the disc and the shutter
    its middle right, so the porthole, octagon and D sit in the clear upper
    right; the pill runs past the shutter top to bottom."""
    im = shell_canvas(); d = ImageDraw.Draw(im)
    qx, qy = sxy(57.0, 55.6)                 # centre of the upper-right field
    if shape == "porthole":
        r = 10.6 * SPX
        d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=255)
    elif shape == "pill":
        w, h = 17.0 * SPX, 54.0 * SPX
        x, cy = sxy(58.0, 0)[0], sxy(*DISC_C)[1]
        d.rounded_rectangle([x - w / 2, cy - h / 2, x + w / 2, cy + h / 2], radius=w / 2, fill=255)
    elif shape == "octagon":
        hw, hh, c = 13.5 * SPX, 10.6 * SPX, 4.4 * SPX
        x0, y0, x1, y1 = qx - hw, qy - hh, qx + hw, qy + hh
        d.polygon([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)], fill=255)
    elif shape == "d":
        r = 10.6 * SPX
        ox = qx - 4 * SPX
        d.pieslice([ox - r, qy - r, ox + r, qy + r], -90, 90, fill=255)
        d.rectangle([ox - 10 * SPX, qy - r, ox, qy + r], fill=255)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def turned_rings():
    """In-mould texture: fine concentric rings, 0.5 mm pitch, round the disc
    centre (a height map; white is raised)."""
    im = shell_canvas(); px = im.load()
    cx, cy = sxy(*DISC_C)
    for y in range(im.height):
        for x in range(im.width):
            r = math.hypot(x - cx, y - cy) / SPX
            px[x, y] = int(127.5 + 127.5 * math.cos(r / 0.5 * 2 * math.pi))
    return im


def pressed_band():
    """Disc map: white where pits are pressed, black on the mirror beyond the
    programme, dimmed rings at the track gaps."""
    S = int(64 * DPX); c = S / 2
    im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im)
    total = sum(TRACKS_S)
    r_end = radius_at(total) + 0.6     # lead-out
    d.ellipse([c - r_end * DPX] * 2 + [c + r_end * DPX] * 2, fill=255)
    r0 = PROGRAMME_R[0] - 0.8          # lead-in
    d.ellipse([c - r0 * DPX] * 2 + [c + r0 * DPX] * 2, fill=0)
    d.ellipse([c - (r0 - 0.4) * DPX] * 2 + [c + (r0 - 0.4) * DPX] * 2, fill=255)
    d.ellipse([c - (PROGRAMME_R[0] - 1.6) * DPX] * 2 + [c + (PROGRAMME_R[0] - 1.6) * DPX] * 2, fill=0)
    t = 0
    for s in TRACKS_S[:-1]:
        t += s
        r = radius_at(t) * DPX
        d.ellipse([c - r - 1.2, c - r - 1.2, c + r + 1.2, c + r + 1.2], outline=110, width=2)
    return im, radius_at(total)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ring_window().save(os.path.join(OUT, "em_ring_window.png"))
    teardrop_window().save(os.path.join(OUT, "em_teardrop_window.png"))
    for shape in ("porthole", "pill", "octagon", "d"):
        shaped_window(shape).save(os.path.join(OUT, f"em_{shape}_window.png"))
    turned_rings().save(os.path.join(OUT, "em_turned_rings.png"))
    band, r = pressed_band()
    band.save(os.path.join(OUT, "em_pressed_band.png"))
    print("programme %d s, band ends at r = %.2f mm" % (sum(TRACKS_S), r))
