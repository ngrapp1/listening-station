# Idea scan round 2 (owner, 27 Oct 2026): a new turntable from scratch. Numbered crops from the
# owner's references (G:\My Drive\Claude Code\listening-station\references), grouped by area.
#   python design/fidelity/idea_scan_r2.py <index.json from the contact sheets>
import json
import sys

from PIL import Image, ImageDraw

idx = json.load(open(sys.argv[1]))
AREAS = [
    ("Form and stance", [
        (18, 61, (0.08, 0.05, 0.95, 0.95), "One soft-square slab, one round dark well, one button: three gestures"),
        (19, 60, (0.05, 0.12, 0.95, 0.9), "Notched ceramic outline with stepped pockets: the outline is the detail"),
        (20, 64, (0.0, 0.0, 1.0, 1.0), "Upright, record facing you, as if hung on the wall (the TV is a wall)"),
        (21, 15, (0.05, 0.25, 0.95, 0.8), "A low deck lifted on offset legs: the slab floats"),
    ]),
    ("Record and platter", [
        (22, 60, (0.25, 0.2, 0.68, 0.62), "Tinted acrylic platter with a colour wedge: spin you can read, glow on the body"),
        (23, 61, (0.2, 0.18, 0.85, 0.85), "A dark glass well with a horizontal light flare inside"),
        (24, 3, (0.15, 0.2, 0.65, 0.7), "Clear acrylic mat with a white rim over the platter"),
        (25, 67, (0.25, 0.1, 0.85, 0.5), "A smoked lid over a coloured record"),
    ]),
    ("Mechanism and construction", [
        (26, 6, (0.15, 0.15, 0.9, 1.0), "The drive visible under glass: gears and a knurled lid"),
        (27, 81, (0.2, 0.1, 1.0, 0.9), "Coloured arcs and a hub inside a cut-away housing"),
        (28, 20, (0.3, 0.0, 0.85, 1.0), "Folded orange sheet metal on a chrome frame, black screws"),
        (29, 49, (0.0, 0.0, 1.0, 1.0), "Aluminium fins cut in a wave: a side wall with movement"),
    ]),
    ("Materials", [
        (30, 1, (0.1, 0.05, 1.0, 1.0), "Saturated orange anodised body, a darker orange screw and dial"),
        (31, 36, (0.0, 0.1, 1.0, 1.0), "Coloured translucent parts on frosted glass trays"),
        (32, 39, (0.15, 0.1, 0.9, 0.95), "A soft button on a clear acrylic base with a chrome spring"),
        (33, 106, (0.0, 0.1, 1.0, 1.0), "Concrete, rubber, glass and anodised metal in one object"),
    ]),
    ("Light", [
        (34, 115, (0.1, 0.1, 0.95, 0.95), "A continuous ring of light inside a clear block"),
        (35, 116, (0.0, 0.0, 1.0, 1.0), "A ribbed light pipe glowing from within"),
        (36, 40, (0.1, 0.1, 0.9, 0.95), "A tinted glass shell with a glowing core"),
        (37, 43, (0.2, 0.25, 1.0, 0.85), "A tinted visor whose edge glows"),
    ]),
    ("Controls and screen", [
        (38, 9, (0.3, 0.2, 1.0, 0.95), "A dot-matrix screen with the jog dial right under it: the knob drives it"),
        (39, 102, (0.2, 0.05, 0.8, 0.98), "A slider and dot-matrix tiles on one coloured face"),
        (40, 147, (0.0, 0.0, 1.0, 1.0), "A waveform session readout: big numerals, two channels"),
        (41, 120, (0.1, 0.05, 0.9, 0.95), "A round screen in a coloured panel ringed by knobs"),
    ]),
]
W, H, PAD = 520, 360, 64
sheet = Image.new("RGB", (4 * W, len(AREAS) * (H + PAD + 30)), (18, 18, 18))
d = ImageDraw.Draw(sheet)
y = 0
for area, ideas in AREAS:
    d.text((8, y + 6), area.upper(), fill=(255, 200, 80))
    for k, (n, ref, b, txt) in enumerate(ideas):
        im = Image.open(idx[str(ref)])
        im.seek(0)
        im = im.convert("RGB")
        w, h = im.size
        c = im.crop((int(b[0] * w), int(b[1] * h), int(b[2] * w), int(b[3] * h)))
        c.thumbnail((W - 12, H))
        x = k * W
        d.text((x + 8, y + 28), f"{n}  (ref #{ref})", fill="yellow")
        d.text((x + 8, y + 44), txt[:72], fill="white")
        sheet.paste(c, (x + 6, y + PAD + 30))
    y += H + PAD + 30
sheet.save("design/fidelity/idea_scan_r2.jpg", quality=86)
print(sheet.size)
