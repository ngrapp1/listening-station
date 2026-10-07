# Screen faces for reader blockouts set four (Sampler, Salmon).
#   python design/media/reader_art3.py  ->  design/media/textures/rd_sp_*.png, rd_sa_*.png
import math
import os

from PIL import Image, ImageDraw

from label_art import cover, font, OUT
from edition_art import ALBUM


def bars(n, i0=0):
    return [0.85 * math.exp(-i / (n * 0.4)) + 0.2 * abs(math.sin((i + i0) * 0.7)) for i in range(n)]


def sp_now(path, W=1340, H=640):
    """The sampler's now-playing tile: cover, title, an orange spectrum."""
    im = Image.new("RGB", (W, H), (8, 9, 12)); d = ImageDraw.Draw(im)
    im.paste(cover(H - 80), (40, 40))
    x = H + 10
    d.text((x, 50), ALBUM["title"].title(), font=font(72), fill=(70, 140, 255))
    d.text((x, 140), ALBUM["artist"].title(), font=font(36), fill=(220, 220, 216))
    d.text((x, 190), f"{len(ALBUM['tracks'])} songs", font=font(26, mono=True), fill=(130, 130, 126))
    hs = bars(48)
    bw = (W - x - 40) / len(hs)
    for i, h in enumerate(hs):
        d.rectangle([x + i * bw, H - 40 - h * 300, x + i * bw + bw * 0.6, H - 40], fill=(255, 92, 30))
    im.save(path)


def sp_title(path, S=640):
    """Big condensed album title in green on a dark tile."""
    im = Image.new("RGB", (S, S), (10, 14, 12)); d = ImageDraw.Draw(im)
    f = font(150)
    for k, t in enumerate(("TELE", "METRY")):
        d.text((30, 40 + k * 150), t, font=f, fill=(40, 230, 110))
    d.text((34, 380), "//THE LUNAR CHOIR", font=font(34, mono=True), fill=(210, 220, 214))
    d.rectangle([34, 450, 34 + 420, 470], fill=(40, 230, 110))
    d.polygon([(40, 520), (40, 580), (90, 550)], fill=(210, 220, 214))
    d.text((120, 525), "//SIDE A", font=font(34, mono=True), fill=(210, 220, 214))
    im.save(path)


def sp_num(path, S=640):
    """The track number as a big tile, orange on dark."""
    im = Image.new("RGB", (S, S), (255, 120, 70)); d = ImageDraw.Draw(im)
    d.rectangle([24, 24, S - 24, S - 24], outline=(20, 16, 14), width=8)
    d.text((50, 30), "03", font=font(330), fill=(20, 16, 14))
    d.text((56, 430), "Signal Decay", font=font(48), fill=(20, 16, 14))
    d.text((56, 500), "//4:07", font=font(40, mono=True), fill=(20, 16, 14))
    im.save(path)


def sp_next(path, S=640):
    im = Image.new("RGB", (S, S), (12, 13, 16)); d = ImageDraw.Draw(im)
    d.text((40, 40), "Up Next", font=font(60), fill=(40, 230, 110))
    for i, t in enumerate(ALBUM["tracks"][3:9]):
        d.text((40, 140 + i * 78), f"{i + 4:02d}", font=font(34, mono=True), fill=(120, 120, 116))
        d.text((110, 136 + i * 78), t, font=font(40), fill=(226, 226, 222))
    im.save(path)


def sa_arc(path, W=960, H=560):
    """The salmon panel's screen: a teal arc gauge holding a mirrored spectrum."""
    im = Image.new("RGB", (W, H), (14, 16, 18)); d = ImageDraw.Draw(im)
    teal, pink, ink = (40, 210, 190), (220, 90, 170), (120, 150, 150)
    cx, cy, R = W / 2, H * 0.52, H * 0.4
    d.arc([cx - R, cy - R, cx + R, cy + R], 0, 180, fill=teal, width=34)
    d.arc([cx - R - 26, cy - R - 26, cx + R + 26, cy + R + 26], 200, 330, fill=pink, width=6)
    hs = bars(25, 3)
    for i, h in enumerate(hs[::-1] + hs[1:]):
        x = cx - 49 * 9 / 2 + i * 9
        a = h * R * 0.75
        d.rectangle([x, cy - a, x + 5, cy + a * 0.35], fill=teal)
    f = font(28, mono=True)
    d.text((40, 30), "TELEMETRY", font=f, fill=ink); d.text((W - 200, 30), "03 / 12", font=f, fill=ink)
    d.text((40, H - 60), "SIGNAL DECAY", font=f, fill=ink); d.text((W - 160, H - 60), "1:52", font=f, fill=ink)
    im.save(path)


def sa_strip(path, W=1280, H=160):
    im = Image.new("RGB", (W, H), (16, 17, 19)); d = ImageDraw.Draw(im)
    teal, pink = (40, 210, 190), (230, 100, 120)
    for x in (60, W - 160):
        d.rectangle([x, 30, x + 100, 130], outline=pink, width=8)
    for i, t in enumerate(("SIDE A", "TAPE", "DOLBY", "70us")):
        d.text((260 + i * 200, 40), t, font=font(30, mono=True), fill=(170, 180, 180))
        d.arc([260 + i * 200, 80, 340 + i * 200, 130], 0, 180, fill=teal, width=8)
    im.save(path)


def tt_label(path, S=1600):
    """A pressed 100 mm record label: the cover in a circle, title and side
    round the rim, the spindle hole."""
    from edition_art import ring_text
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    art = cover(S).convert("RGBA")
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse([0, 0, S - 1, S - 1], fill=255)
    im.paste(art, (0, 0), mask)
    d.ellipse([S * 0.06, S * 0.06, S * 0.94, S * 0.94], outline=(240, 240, 236, 255), width=6)
    ring_text(d, S / 2, S / 2, S * 0.41, f"{ALBUM['title']} · {ALBUM['artist']} · SIDE A · 33⅓ RPM", 52, (240, 240, 236, 255), start_deg=-200)
    h = S * 7.24 / 100 / 2
    d.ellipse([S / 2 - h, S / 2 - h, S / 2 + h, S / 2 + h], fill=(10, 10, 10, 255))
    im.convert("RGB").save(path)


def fd_oled(path, W=900, H=420):
    """The field reader's amber OLED."""
    im = Image.new("RGB", (W, H), (8, 4, 2)); d = ImageDraw.Draw(im)
    amb, dim = (255, 150, 30), (120, 60, 10)
    d.rectangle([20, 20, W - 20, H - 20], outline=amb, width=6)
    d.text((50, 46), "TELEMETRY", font=font(80, mono=True), fill=amb)
    d.text((50, 150), "03 SIGNAL DECAY", font=font(44, mono=True), fill=amb)
    for i, h in enumerate(bars(28)):
        d.rectangle([50 + i * 29, 360 - h * 140, 50 + i * 29 + 18, 360], fill=amb if i < 12 else dim)
    d.text((W - 220, 150), "1:52", font=font(44, mono=True), fill=amb)
    im.save(path)


def du_screen(path, W=680, H=740):
    """The white reader's screen: an orange half disc, the title, a contour."""
    im = Image.new("RGB", (W, H), (10, 10, 12)); d = ImageDraw.Draw(im)
    r = W * 0.36
    d.pieslice([W / 2 - r, 40, W / 2 + r, 40 + 2 * r], 270, 90, fill=(255, 110, 40))
    d.pieslice([W / 2 - r, 40, W / 2 + r, 40 + 2 * r], 90, 270, fill=(236, 236, 230))
    f = font(44, mono=True)
    for k, t in enumerate(("TELEMETRY", "THE LUNAR CHOIR", "2026")):
        d.text((40, 40 + 2 * r + 30 + k * 52), t, font=f, fill=(236, 236, 230))
    pts = [(40 + i * 12, H - 70 - 60 * abs(math.sin(i * 0.35)) * math.exp(-((i - 24) / 18) ** 2)) for i in range(51)]
    d.line(pts, fill=(236, 236, 230), width=4)
    d.text((W / 2 - 60, H - 52), "<< > >>", font=font(30, mono=True), fill=(236, 236, 230))
    im.save(path)


def bb_holes(path, W=260, H=170, k=10):
    """The breadboard's face: cream with square holes, the red and blue rails."""
    im = Image.new("RGB", (W * k, H * k), (232, 222, 196)); d = ImageDraw.Draw(im)
    Y = lambda y: (H - y) * k
    for y0, y1, c in ((160, 163, (214, 64, 50)), (8, 11, (70, 86, 110))):
        d.rectangle([10 * k, Y(y1), (W - 10) * k, Y(y0)], fill=c)
    rows = [150, 154, 14, 18] + list(range(34, 79, 4)) + list(range(92, 137, 4))
    for y in rows:
        for x in range(14, W - 12, 4):
            d.rectangle([x * k - 7, Y(y) - 7, x * k + 7, Y(y) + 7], fill=(60, 52, 40))
    im.save(path)


if __name__ == "__main__":
    j = lambda n: os.path.join(OUT, n)
    sp_now(j("rd_sp_now.png")); sp_title(j("rd_sp_title.png")); sp_num(j("rd_sp_num.png")); sp_next(j("rd_sp_next.png"))
    sa_arc(j("rd_sa_arc.png")); sa_strip(j("rd_sa_strip.png")); tt_label(j("rd_tt_label.png"))
    fd_oled(j("rd_fd_oled.png")); du_screen(j("rd_du_screen.png")); bb_holes(j("rd_bb_holes.png"))
    print("ok")
