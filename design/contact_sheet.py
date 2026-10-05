# Assemble the blockout renders (design/blockouts.py) into labelled sheets.
#   python design/contact_sheet.py <render folder> <output folder>

import os
import sys
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
TILE = (960, 540)
PAD = 36
LABEL = 44
BG = (14, 14, 14)
INK = (220, 220, 215)
DIM = (130, 130, 125)


def font(size, bold=False):
    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(title, subtitle, tiles, cols, path):
    rows = (len(tiles) + cols - 1) // cols
    w = PAD + cols * (TILE[0] + PAD)
    h = 140 + rows * (TILE[1] + LABEL + PAD)
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    d.text((PAD, 34), title, fill=INK, font=font(40, True))
    d.text((PAD, 86), subtitle, fill=DIM, font=font(24))
    for i, (file, label) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = PAD + c * (TILE[0] + PAD)
        y = 140 + r * (TILE[1] + LABEL + PAD)
        p = os.path.join(SRC, file)
        if os.path.exists(p):
            img.paste(Image.open(p).convert("RGB").resize(TILE), (x, y + LABEL))
        d.text((x, y + 4), label, fill=INK, font=font(28, True))
    img.save(path)
    print("wrote", path)


os.makedirs(OUT, exist_ok=True)
sheet(
    "Listening Station: the faces as one modular instrument",
    "Blockouts, top down. The right column (screen, dial, dot grille) stays; the left bay swaps a module per face.",
    [("modular_cover.png", "Cover"), ("modular_sleeve.png", "Sleeve"), ("modular_lathe.png", "Lathe"), ("modular_scope.png", "Scope"),
     ("modular_needle.png", "Needle"), ("modular_plate.png", "Plate"), ("modular_instrument.png", "Instrument")],
    2,
    os.path.join(OUT, "sheet_modular.png"),
)
sheet(
    "Modular or separate?",
    "The same three faces as modules in one plinth (left) and as instruments of their own (right).",
    [("modular_lathe.png", "Lathe: module"), ("separate_lathe.png", "Lathe: its own machine"),
     ("modular_needle.png", "Needle: module"), ("separate_needle.png", "Needle: a meter box"),
     ("modular_plate.png", "Plate: module"), ("separate_plate.png", "Plate: a lightbox")],
    2,
    os.path.join(OUT, "sheet_family.png"),
)
sheet(
    "Themes: one instrument, four material sets",
    "Filled by role: body, accent, polished, glass, screen ink, emissive, ground.",
    [("theme_silver.png", "Silver"), ("theme_graphite.png", "Graphite"), ("theme_royal.png", "Royal blue luxury"), ("theme_deco.png", "Dopamine deco")],
    2,
    os.path.join(OUT, "sheet_themes.png"),
)
