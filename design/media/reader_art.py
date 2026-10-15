# Screen graphics for the reader blockouts.
#   python design/media/reader_art.py  ->  design/media/textures/rd_*.png
import math
import os

from PIL import Image, ImageDraw

from label_art import font, OUT

TITLE, ARTIST = "TELEMETRY", "THE LUNAR CHOIR"
F5 = {  # 5 x 7 dot glyphs for the pill screen
    "T": "11111001000010000100001000010000100", "E": "11111100001000011110100001000011111", "L": "10000100001000010000100001000011111",
    "M": "10001110111010110101100011000110001", "R": "11110100011000111110101001001010001", "Y": "10001100010101000100001000010000100",
    " ": "0" * 35, "A": "01110100011000111111100011000110001", "S": "01111100001000001110000010000111110", "0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111",
    "3": "11111000100010000010000011000101110", "4": "00010001100101010010111110001000010", "7": "11111000010001000100010000100001000", ":": "00000011000110000000011000110000000",
}


def pill_dots(path, cols=60, rows=16, dot=14):
    """A pill-shaped dot-matrix screen: the title and the time in lit dots."""
    W, H = cols * dot, rows * dot
    im = Image.new("RGB", (W, H), (8, 8, 9)); d = ImageDraw.Draw(im)
    lit = set()
    def stamp(text, c0, r0):
        c = c0
        for ch in text:
            g = F5.get(ch, F5[" "])
            for r in range(7):
                for k in range(5):
                    if g[r * 5 + k] == "1":
                        lit.add((c + k, r0 + r))
            c += 6
    stamp(TITLE, 3, 1)
    stamp("1:42", 3, 8)
    for c in range(30, 57):
        lit.add((c, 12)) if c < 40 else None
    for c in range(cols):
        for r in range(rows):
            x, y = c * dot + dot / 2, r * dot + dot / 2
            on = (c, r) in lit
            col = (242, 242, 236) if on else (34, 34, 36)
            d.ellipse([x - dot * 0.36, y - dot * 0.36, x + dot * 0.36, y + dot * 0.36], fill=col)
    # Rounded ends: everything outside the pill goes black.
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, H - 1], radius=H // 2, fill=255)
    out = Image.new("RGB", (W, H), (0, 0, 0)); out.paste(im, (0, 0), m)
    out.save(path)


def plate_dots(path, cols=26, rows=46, dot=24, progress=0.4):
    """The Plate's vertical pill: side and track, elapsed time, speed, and a
    progress bar, in lit dots (the instrument model's display window)."""
    W, H = cols * dot, rows * dot
    lit = set()
    def stamp(text, c0, r0):
        for i, ch in enumerate(text):
            g = F5.get(ch, F5[" "])
            for r in range(7):
                for k in range(5):
                    if g[r * 5 + k] == "1":
                        lit.add((c0 + i * 6 + k, r0 + r))
    stamp("A 03", 2, 14)
    stamp("1:42", 2, 23)
    stamp("33", 8, 33)
    for c in range(6, 21):
        lit.add((c, 42)) if c - 6 < 15 * progress else lit.discard((c, 42))
    im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    for c in range(cols):
        for r in range(rows):
            x, y = c * dot + dot / 2, r * dot + dot / 2
            col = (255, 255, 255) if (c, r) in lit else (26, 26, 26)
            d.ellipse([x - dot * 0.34, y - dot * 0.34, x + dot * 0.34, y + dot * 0.34], fill=col)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, H - 1], radius=W // 2, fill=255)
    out = Image.new("RGB", (W, H), (0, 0, 0)); out.paste(im, (0, 0), m)
    out.save(path)


def ring_screen(path, S=800, p=0.38):
    """CA-T's round screen: a ring of progress, the elapsed time, the title."""
    im = Image.new("RGB", (S, S), (6, 6, 7)); d = ImageDraw.Draw(im)
    c = S / 2
    for k in range(120):
        a = -math.pi / 2 + k / 120 * 2 * math.pi
        on = k / 120 < p
        r0, r1 = S * 0.40, S * 0.46
        d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=(255, 106, 31) if on else (48, 48, 50), width=6)
    f = font(int(S * 0.16), mono=True); t = "1:42"
    d.text((c - d.textlength(t, font=f) / 2, c - S * 0.12), t, font=f, fill=(242, 242, 236))
    f2 = font(int(S * 0.055), mono=True)
    d.text((c - d.textlength(TITLE, font=f2) / 2, c + S * 0.1), TITLE, font=f2, fill=(160, 160, 156))
    m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).ellipse([0, 0, S - 1, S - 1], fill=255)
    out = Image.new("RGB", (S, S), (0, 0, 0)); out.paste(im, (0, 0), m); out.save(path)


def strip_leds(path, n=5, lit=2, W=1200, H=80):
    """The monolith's touch strip: black glass with a row of status points."""
    im = Image.new("RGB", (W, H), (6, 6, 7)); d = ImageDraw.Draw(im)
    for k in range(n):
        x = W * (k + 0.5) / n
        d.ellipse([x - 9, H / 2 - 9, x + 9, H / 2 + 9], fill=(255, 106, 31) if k == lit else (40, 40, 42))
    im.save(path)


def scanner_bars(path, W=400, H=400):
    """The scanner's square screen: the cover, small."""
    from label_art import cover
    cover(W).convert("RGB").resize((W, H)).save(path)


if __name__ == "__main__":
    pill_dots(os.path.join(OUT, "rd_pill_dots.png"))
    plate_dots(os.path.join(OUT, "pl_dots.png"))
    ring_screen(os.path.join(OUT, "rd_ring.png"))
    strip_leds(os.path.join(OUT, "rd_strip.png"))
    scanner_bars(os.path.join(OUT, "rd_cover_sq.png"))
    print("ok")
