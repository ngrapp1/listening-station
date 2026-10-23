# Body form sprint (owner, 18 October 2026): the white plate reads flat because
# its panels are flat, face the camera and sit high in the exposure. Each card
# is a height map of a body form, shaded as the TV sees it (top-down; Lit: the
# two key lights + diffuse fill; Night: the ring's glow alone), on the colour
# ground, with a cross-section. A relief preview to steer before modelling.
#   python design/body_sprint.py  ->  design/renders/sprint/body_*.png
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders", "sprint")
W, D, H = 640, 384, 46.0                       # plinth mm (instrument_model.py)
M = 60                                         # ground margin, mm
PX = 2                                         # pixels per mm
PLATTER_C, RING_R, PLATTER_R, RECORD_R = (190, 194), 167.0, 156.0, 151.0
PIVOT_C, DISPLAY_C, DISPLAY_WD, DIAL_C = (420, 318), (555, 268), (96, 170), (555, 150)
SEAM_X, SEAM_Y = 470.0, 115.0                  # module seams (from the TV render)
GROUND = np.array([0.81, 0.10, 0.01])          # linear orange (the ground study)

yy, xx = np.mgrid[0:(D + 2 * M) * PX, 0:(W + 2 * M) * PX] / PX - M   # mm, y up after flip
yy = (D - 1) - yy                                                     # image row 0 = top edge


def rrect_sdf(cx, cy, w, h, r):
    qx, qy = np.abs(xx - cx) - (w / 2 - r), np.abs(yy - cy) - (h / 2 - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def circle(c, r):
    return np.hypot(xx - c[0], yy - c[1]) - r


def body(edge_r, corner_r, top=H):
    """Plinth height with a rounded outer edge (quarter-circle profile of edge_r)."""
    d = rrect_sdf(W / 2, D / 2, W, D, corner_r)            # <0 inside
    inset = np.clip(-d, 0, None)
    prof = np.where(inset >= edge_r, top, top - edge_r + np.sqrt(np.clip(edge_r ** 2 - (edge_r - inset) ** 2, 0, None)))
    return np.where(d < 0, prof, 0.0), d < 0


def seams(h, width, depth, kind):
    """Cut module seams: kind 'v' (chamfered V), 'u' (soft U), 'hair' (square hairline)."""
    dist = np.minimum(np.abs(xx - SEAM_X), np.where(xx < SEAM_X + 1e9, np.abs(yy - SEAM_Y), 1e9))
    if kind == "hair":
        cut = np.where(dist < width / 2, depth, 0)
    elif kind == "v":
        cut = np.clip(depth - dist * depth / width, 0, None)
    else:
        cut = np.where(dist < width, depth * np.cos(np.clip(dist / width, 0, 1) * math.pi / 2) ** 2, 0)
    return h - cut


def features(h, inside, deck=0.0):
    """Platter well, arm base, display and dial (the same in every card)."""
    well = circle(PLATTER_C, RING_R)
    h = np.where(well < 0, deck + 30.0, h)                          # well floor, the platter sits in it
    h = np.where(circle(PLATTER_C, PLATTER_R) < 0, deck + 52.0, h)    # platter + record top
    h = np.where(circle(PIVOT_C, 52) < 0, np.maximum(h, deck + 56.0), h)
    h = np.where(circle(PIVOT_C, 30) < 0, deck + 64.0, h)
    h = np.where(rrect_sdf(*DISPLAY_C, *DISPLAY_WD, 48) < 0, h - 1.5, h)
    h = np.where(circle(DIAL_C, 29) < 0, h + 9.0, h)
    return np.where(inside, h, 0.0)


def card_now():
    h, inside = body(1.0, 9.0)
    return features(seams(h, 1.2, 2.0, "hair"), inside), "Today", "Flat panels, 1 mm edges, hairline seams: the lights have nothing to turn against."


def card_chamfer():
    h, inside = body(4.0, 9.0)
    h = seams(h, 4.0, 4.0, "v")
    return features(h, inside), "A  Machined slab", "Beogram 4000 + Teenage Engineering: one slab, every edge and seam a 45° chamfer that catches one light and loses the other."


def card_soft():
    h, inside = body(18.0, 26.0)
    pillow = np.where(inside, 2.0 * np.clip(np.minimum.reduce([xx, W - xx, yy, D - yy]) / 60.0, 0, 1) ** 0.5, 0)
    h = seams(h + pillow, 6.0, 4.0, "u")
    return features(h, inside), "B  Soft volume", "Teleavia P111 + the red speaker cube: big radii and slightly domed panels; every panel carries its own gradient."


def card_terraces():
    h, inside = body(3.0, 9.0)
    right = (xx > SEAM_X) & (yy > SEAM_Y)
    h = np.where(inside & right, h + 12.0, h)                       # display module stands proud
    h = np.where(inside & (yy < SEAM_Y) & (xx > SEAM_X), h - 6.0, h)  # speaker deck sunk
    h = seams(h, 3.0, 3.0, "v")
    return features(h, inside), "C  Terraces", "APEER2 + Sungwoo Choi: modules at different heights; every step throws a shadow line and shows a lit face."


def card_float():
    h, inside = body(2.0, 9.0, top=H + 30.0)                        # the plate lifted 30 mm on a hidden base
    h = seams(h, 2.0, 2.0, "v")
    return features(h, inside, deck=30.0), "D  Floating plate", "Unnamed Turntable + Vitra: the plate hovers over the colour ground; a crisp drop shadow sets it apart."


def shade(h, state):
    gy, gx = np.gradient(h, 1 / PX)
    n = np.dstack([-gx, gy, np.ones_like(h)])                      # image rows run down: flip y
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    inside = h > 0.5
    alb = np.where(inside[..., None], np.array([0.85, 0.85, 0.84]), GROUND)
    disc = (circle(PLATTER_C, RECORD_R) < 0)[..., None]
    alb = np.where(disc, 0.01, alb)
    col = np.zeros_like(alb)
    if state == "lit":
        lights = [(-150, 35, 80, 1.0), (-30, 35, 80, 1.0)]            # key points, record centre, 80 cm
        for az, el, dist, w in lights:
            a, e = math.radians(az), math.radians(el)
            L = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
            ndl = np.clip((n * L).sum(2), 0, None)
            sh = shadow(h, L)
            col += alb * (w * ndl * sh)[..., None] * 0.55
        a, e = math.radians(-125), math.radians(45)                    # fill: soft, unshadowed
        L = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        col += alb * (0.35 * (0.5 + 0.5 * (n * L).sum(2)))[..., None] * 0.6
        col *= 0.95                                                     # white body lands ~200, not 240
    else:
        ring = (np.abs(circle(PLATTER_C, RING_R - 4)) < 4)
        for k in range(36):                                            # the ring's glow as 36 points
            t = 2 * math.pi * k / 36
            p = np.array([PLATTER_C[0] + (RING_R - 4) * math.cos(t), PLATTER_C[1] + (RING_R - 4) * math.sin(t), H + 2])
            v = np.dstack([p[0] - xx, p[1] - yy, p[2] - h])
            r2 = (v ** 2).sum(2) + 25.0
            ndl = np.clip((n * v).sum(2) / np.sqrt(r2), 0, None)
            col += alb * (ndl / r2 * 900.0)[..., None] * np.array([1.0, 0.72, 0.42])
        col = np.where(ring[..., None], np.array([3.0, 2.2, 1.3]), col)
    return col


def shadow(h, L, steps=60, step=1.5):
    """Hard shadows by marching the height map toward the light (mm steps)."""
    lit = np.ones_like(h)
    dx, dy, dz = L[0] / math.hypot(L[0], L[1]), L[1] / math.hypot(L[0], L[1]), L[2] / math.hypot(L[0], L[1])
    rows, cols = h.shape
    r0, c0 = np.mgrid[0:rows, 0:cols]
    for i in range(1, steps):
        s = i * step
        c = np.clip((c0 + dx * s * PX).astype(int), 0, cols - 1)
        r = np.clip((r0 - dy * s * PX).astype(int), 0, rows - 1)
        lit = np.where(h[r, c] > h + dz * s, lit * 0.0, lit)
    return 0.15 + 0.85 * lit


def tone(c):
    c = c / (1 + c)                                                     # gentle shoulder
    return (np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def section(h, width):
    """The profile through the plinth along y = 60 mm (bottom module), drawn as a line."""
    row = int((D - 1 - 60 + M) * PX)
    prof = h[row]
    im = Image.new("RGB", (width, 120), (250, 250, 248))
    d = ImageDraw.Draw(im)
    sx = width / len(prof)
    pts = [(i * sx, 110 - prof[i] * 1.2) for i in range(0, len(prof), 2)]
    d.line(pts, fill=(30, 30, 30), width=2)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    f = ImageFont.truetype("arialbd.ttf", 30)
    g = ImageFont.truetype("arial.ttf", 22)
    tiles = []
    for fn in (card_now, card_chamfer, card_soft, card_terraces, card_float):
        h, title, thesis = fn()
        lit, night = Image.fromarray(tone(shade(h, "lit"))), Image.fromarray(tone(shade(h, "night")))
        w = lit.width
        card = Image.new("RGB", (w * 2 + 30, lit.height + 230), (255, 255, 255))
        d = ImageDraw.Draw(card)
        d.text((10, 8), title, fill=(0, 0, 0), font=f)
        d.text((10, 48), thesis, fill=(60, 60, 60), font=g)
        card.paste(lit, (10, 90)); card.paste(night, (w + 20, 90))
        d.text((14, 94), "Lit", fill=(255, 255, 255), font=g); d.text((w + 24, 94), "Night", fill=(255, 255, 255), font=g)
        card.paste(section(h, w * 2 + 10), (10, lit.height + 100))
        name = title.split()[0].lower() if title != "Today" else "today"
        card.save(os.path.join(OUT, f"body_{name}.png"))
        tiles.append(card)
        print("card", title)
    sheet = Image.new("RGB", (tiles[0].width, sum(t.height for t in tiles)), (255, 255, 255))
    y = 0
    for t in tiles:
        sheet.paste(t, (0, y)); y += t.height
    sheet.save(os.path.join(OUT, "body_sprint.png"))


if __name__ == "__main__":
    main()
