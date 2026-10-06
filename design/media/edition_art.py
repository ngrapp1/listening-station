# Artwork for MiniDisc editions: what the player knows (title, artist, art,
# track list) plus artist data (hometown, popularity) and your own listening
# (play count). Invented album data for now.
#   python design/media/edition_art.py  ->  design/media/textures/ed_*.png

import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from label_art import cover, font, DPI, OUT

ALBUM = dict(
    title="TELEMETRY", artist="THE LUNAR CHOIR", year="2026", hometown="LISBON, PORTUGAL",
    popularity=68, plays=214, first="02.03.2026",
    tracks=["Orbit of the Quiet Moon", "Lagonda Nights", "Signal Decay", "Low Earth", "Carrier Wave", "Phosphor",
            "Ground Station", "Apogee", "The Long Exposure", "Telemetry", "Night Pass", "Re-entry"],
)
DISC_R = 32.0  # mm


def ring_text(d, cx, cy, r, text, size, fill, start_deg=-90, spacing=1.0):
    """Set text along a circle, one glyph at a time."""
    f = font(size, mono=True)
    circ = 2 * math.pi * r
    widths = [d.textlength(ch, font=f) * spacing for ch in text]
    a = math.radians(start_deg)
    for ch, w in zip(text, widths):
        a += (w / 2) / r
        g = Image.new("L", (int(size * 1.6), int(size * 1.6)), 0)
        ImageDraw.Draw(g).text((size * 0.3, size * 0.1), ch, font=f, fill=255)
        g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC, expand=True)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d._image.paste(Image.new("RGBA", g.size, fill), (int(x - g.width / 2), int(y - g.height / 2)), g)
        a += (w / 2) / r


def disc_print(name, gold=False):
    """The disc's label side: art in the band, rim text with hometown, a clear hub."""
    S = int(2 * DISC_R * DPI)
    c = S / 2
    art = cover(S).convert("RGBA")
    if gold:
        # Engraving: the cover reduced to edges, for bump and roughness on gold.
        g = cover(S, grain=False).convert("L").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
        g = ImageOps.autocontrast(g)
        art = Image.merge("RGBA", (g, g, g, Image.new("L", (S, S), 255)))
    m = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(m)
    md.ellipse([0, 0, S, S], fill=255)
    hub = 15.0 * DPI
    md.ellipse([c - hub, c - hub, c + hub, c + hub], fill=0)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(art, (0, 0), m)
    d = ImageDraw.Draw(out)
    ink = (255, 255, 255, 255) if gold else (242, 242, 238, 255)
    a = ALBUM
    rim = f"{a['title']}  ·  {a['artist']}  ·  {a['year']}  ·  {a['hometown']}  ·  {len(a['tracks'])} TRACKS  ·  "
    ring_text(d, c, c, c - 1.6 * DPI, rim * 2, int(1.25 * DPI), ink, spacing=1.08)
    ring_text(d, c, c, hub + 1.6 * DPI, f"PLAYED {a['plays']}×  ·  SINCE {a['first']}  ·  ", int(1.0 * DPI), ink)
    out.save(os.path.join(OUT, name))


def tracklist_label(name, w_mm, h_mm, gold_film=False):
    """Track list label. Premium: dark paper. Gold: gold ink on clear film (alpha)."""
    W, H = int(w_mm * DPI), int(h_mm * DPI)
    bg = (0, 0, 0, 0) if gold_film else (24, 24, 26, 255)
    ink = (255, 255, 255, 255)
    im = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(im)
    m = int(2.6 * DPI)
    d.text((m, m), ALBUM["title"], font=font(int(3.4 * DPI)), fill=ink)
    d.text((m, m + int(4.4 * DPI)), f"{ALBUM['artist']}  ·  {ALBUM['year']}", font=font(int(1.5 * DPI), mono=True), fill=ink)
    y = m + int(9.0 * DPI)
    for i, t in enumerate(ALBUM["tracks"]):
        d.text((m, y), f"{i + 1:02d}", font=font(int(1.5 * DPI), mono=True), fill=ink)
        d.text((m + int(4.6 * DPI), y), t, font=font(int(1.6 * DPI), bold=False), fill=ink)
        y += int(2.75 * DPI)
    d.line([(m, H - m - int(2.6 * DPI)), (W - m, H - m - int(2.6 * DPI))], fill=ink, width=max(2, int(0.15 * DPI)))
    d.text((m, H - m - int(2.0 * DPI)), ALBUM["hometown"], font=font(int(1.3 * DPI), mono=True), fill=ink)
    im.save(os.path.join(OUT, name))


def spine(name, gold=False):
    W, H = int(60.0 * DPI), int(3.2 * DPI)
    im = Image.new("RGB", (W, H), (20, 18, 14) if gold else (242, 241, 236))
    d = ImageDraw.Draw(im)
    ink = (226, 186, 110) if gold else (21, 21, 21)
    f = font(int(H * 0.5))
    d.text((int(H * 0.6), int(H * 0.22)), f"{ALBUM['title']}   {ALBUM['artist']}", font=f, fill=ink)
    f2 = font(int(H * 0.42), mono=True)
    txt = f"PLAYED {ALBUM['plays']}×"
    d.text((W - int(H * 0.6) - d.textlength(txt, font=f2), int(H * 0.28)), txt, font=f2, fill=ink)
    im.save(os.path.join(OUT, name))


if __name__ == "__main__":
    disc_print("ed_disc_print.png")
    disc_print("ed_disc_gold.png", gold=True)
    tracklist_label("ed_label_tracklist.png", 36.6, 54.0)
    tracklist_label("ed_label_goldfilm.png", 36.6, 54.0, gold_film=True)
    spine("ed_spine_basic.png")
    spine("ed_spine_gold.png", gold=True)
    print(sorted(f for f in os.listdir(OUT) if f.startswith("ed_")))
