# Concept sprint: reader ideas as cards with flat top-down thumbnails, for the
# owner to keep or drop before anything is modelled (owner, 7 October 2026).
# The app's view is orthographic and top-down, so a flat sketch to scale is
# faithful to what the TV shows. Media are drawn at real size (mm): 12-inch
# record r 151, CD r 60, MiniDisc 72 x 68, cassette 100.4 x 63.8.
#
#   python design/concepts.py   ->  writes the Concepts section into design/reference-board.html
import html
import math
import os

BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference-board.html")
START, END = "<!-- concepts:start -->", "<!-- concepts:end -->"


class S:
    """A tiny SVG sketch builder in millimetres, y down."""
    uid = 0

    def __init__(self, ground):
        self.ground, self.items, self.defs = ground, [], []
        self.box = [1e9, 1e9, -1e9, -1e9]

    def _id(self):
        S.uid += 1                # ids must be unique across every svg on the page
        return f"cg{S.uid}"

    def _ext(self, x0, y0, x1, y1):
        b = self.box
        b[0], b[1], b[2], b[3] = min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1)

    def rect(self, x, y, w, h, fill, r=0, stroke=None, sw=0.8, op=1, rot=None):
        t = f' transform="rotate({rot[0]:.2f} {rot[1]:.2f} {rot[2]:.2f})"' if rot else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.items.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" opacity="{op}"{st}{t}/>')
        self._ext(x, y, x + w, y + h)

    def circ(self, cx, cy, r, fill, stroke=None, sw=0.8, op=1, dash=None):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" opacity="{op}"{st}{d}/>')
        self._ext(cx - r, cy - r, cx + r, cy + r)

    def arc(self, cx, cy, r, a0, a1, stroke, sw, op=1):
        """Arc from angle a0 to a1 (degrees, 0 = up, clockwise)."""
        p = lambda a: (cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
        (x0, y0), (x1, y1) = p(a0), p(a1)
        large = 1 if (a1 - a0) % 360 > 180 else 0
        self.items.append(f'<path d="M{x0:.2f} {y0:.2f} A{r:.2f} {r:.2f} 0 {large} 1 {x1:.2f} {y1:.2f}" fill="none" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" stroke-linecap="round"/>')

    def line(self, pts, stroke, sw=1.0, op=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="none" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" stroke-linecap="round" stroke-linejoin="round"{d}/>')
        for x, y in pts:
            self._ext(x, y, x, y)

    def poly(self, pts, fill, op=1, stroke=None, sw=0.8):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.items.append(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{fill}" opacity="{op}"{st}/>')
        for x, y in pts:
            self._ext(x, y, x, y)

    def dots(self, x0, y0, cols, rows, pitch, r, fill, inside=None, op=1):
        for i in range(cols):
            for j in range(rows):
                x, y = x0 + i * pitch, y0 + j * pitch
                if inside and (x - inside[0]) ** 2 + (y - inside[1]) ** 2 > inside[2] ** 2:
                    continue
                self.items.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" opacity="{op}"/>')

    def glow(self, cx, cy, r, color, op=0.9):
        g = self._id()
        self.defs.append(f'<radialGradient id="{g}"><stop offset="0" stop-color="{color}" stop-opacity="{op}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
        self.items.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="url(#{g})"/>')

    def text(self, x, y, s, size, fill, anchor="start", weight=600, mono=False, rot=None):
        fam = "JetBrains Mono,monospace" if mono else "Inter,sans-serif"
        t = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        self.items.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" font-family="{fam}"{t}>{html.escape(s)}</text>')

    # ---- the album cover motif (Telemetry): stepped bars and a rising moon
    def cover_in(self, clip_svg):
        c = self._id()
        self.defs.append(f'<clipPath id="{c}">{clip_svg}</clipPath>')
        return c

    def cover(self, x, y, w, h, clip=None):
        c = clip or self.cover_in(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>')
        g = self._id()
        self.defs.append(f'<linearGradient id="{g}"><stop offset="0" stop-color="#151515"/><stop offset="1" stop-color="#e8e8e4"/></linearGradient>')
        parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#111"/>']
        for k in range(9):
            hh = h * (0.25 + 0.5 * abs(math.sin(k * 1.7)))
            parts.append(f'<rect x="{x + k * w / 9:.2f}" y="{y + h - hh:.2f}" width="{w / 9:.2f}" height="{hh:.2f}" fill="url(#{g})"/>')
        parts.append(f'<circle cx="{x + w * 0.3:.2f}" cy="{y + h * 0.38:.2f}" r="{w * 0.11:.2f}" fill="#f2f2ee"/>')
        self.items.append(f'<g clip-path="url(#{c})">{"".join(parts)}</g>')
        self._ext(x, y, x + w, y + h)

    # ---- media at real size
    def vinyl(self, cx, cy, body="#0b0b0c", label=True, op=1):
        self.circ(cx, cy, 151, body, op=op)
        for r in (148, 140, 128, 117, 104, 92, 79, 66, 60):
            self.circ(cx, cy, r, "none", stroke="#ffffff", sw=0.35, op=0.12)
        self.glow(cx - 60, cy - 70, 90, "#ffffff", 0.08)
        if label:
            c = self.cover_in(f'<circle cx="{cx}" cy="{cy}" r="50"/>')
            self.cover(cx - 50, cy - 50, 100, 100, clip=c)
            self.circ(cx, cy, 3.6, "#000")

    def cd(self, cx, cy):
        g = self._id()
        self.defs.append(f'<linearGradient id="{g}" x1="0" y1="0" x2="1" y2="1">' + "".join(
            f'<stop offset="{i / 6:.2f}" stop-color="{c}"/>' for i, c in enumerate(("#ff5a5a", "#ffd25a", "#7dff6a", "#5ad8ff", "#7a6aff", "#ff6ad8", "#ff5a5a"))) + "</linearGradient>")
        self.circ(cx, cy, 60, "#c9cbd0")
        self.circ(cx, cy, 51, "none", stroke=f"url(#{g})", sw=16, op=0.55)
        c = self.cover_in(f'<circle cx="{cx}" cy="{cy}" r="42"/>')
        self.cover(cx - 42, cy - 42, 84, 84, clip=c)
        self.circ(cx, cy, 17, "#d8dade", op=0.9)
        self.circ(cx, cy, 7.5, "#000", op=0.85)

    def md(self, x, y, shell="#b9c2cc", op=0.9):
        self.rect(x, y, 72, 68, shell, r=2, op=op)
        self.cover(x + 4, y + 4, 46, 40)
        self.rect(x + 54, y + 4, 14, 40, "#8b8f96", r=1)
        self.rect(x + 10, y + 48, 52, 17, "#9a9ea6", r=1)
        self.text(x + 61, y + 26, "80", 5, "#fff", "middle", mono=True)

    def cass(self, x, y, shell="#e9e6dc"):
        self.rect(x, y, 100.4, 63.8, shell, r=3)
        self.cover(x + 6, y + 5, 88.4, 15)
        self.rect(x + 22, y + 24, 56, 18, "#2a2a2c", r=3)
        for hx in (28.95, 71.45):
            self.circ(x + hx, y + 33.5, 7, "#f4f4f0")
            self.circ(x + hx, y + 33.5, 3.4, "#2a2a2c")
        self.circ(x + 28.95, y + 33.5, 13, "#4a3020", op=0.55)
        self.poly([(x + 26, y + 63.8), (x + 30, y + 52), (x + 70.4, y + 52), (x + 74.4, y + 63.8)], "#d0ccc0")

    def arm(self, px, py, sx, sy, color="#d9d9dc", head="#222", w=3.2, base=14, base_c="#2b2b2e"):
        self.circ(px, py, base, base_c)
        a = math.degrees(math.atan2(sy - py, sx - px))
        bx, by = sx - 20 * math.cos(math.radians(a)), sy - 20 * math.sin(math.radians(a))
        self.line([(px, py), (bx, by), (sx, sy)], color, w)
        self.rect(sx - 10, sy - 6, 20, 12, head, r=2, rot=(a, sx, sy))
        self.circ(px - 26 * math.cos(math.radians(a)), py - 26 * math.sin(math.radians(a)), 9, "#55575c")
        self.circ(px, py, 5, color)

    def svg(self, margin=24):
        x0, y0, x1, y1 = self.box
        x0, y0, x1, y1 = x0 - margin, y0 - margin, x1 + margin, y1 + margin
        w, h = x1 - x0, y1 - y0
        if w / h < 4 / 3:
            d = (h * 4 / 3 - w) / 2; x0 -= d; w = h * 4 / 3
        else:
            d = (w * 3 / 4 - h) / 2; y0 -= d; h = w * 3 / 4
        return (f'<svg class="thumb" viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}" xmlns="http://www.w3.org/2000/svg" role="img">'
                f'<defs>{"".join(self.defs)}</defs><rect x="{x0 - 10:.1f}" y="{y0 - 10:.1f}" width="{w + 20:.1f}" height="{h + 20:.1f}" fill="{self.ground}"/>'
                + "".join(self.items) + "</svg>")


# ---------------------------------------------------------------- the concepts
CONCEPTS = []


def concept(key, medium, name, hook, hero, trick, crosses, sprint=1, builds=None):
    def wrap(f):
        CONCEPTS.append(dict(key=key, medium=medium, name=name, hook=hook, hero=hero, trick=trick, crosses=crosses, draw=f, sprint=sprint, builds=builds))
        return f
    return wrap


# ---- Turntable
@concept("orrery", "Turntable", "Orrery", "The album as a solar system.",
         "As the arm crosses a track gap, the next planet lights and starts its slow orbit.",
         "Each track is a planet on its own brass orbit: size by length, order by radius. The whole album is readable from the chair.",
         "2001 · Vitra science fiction · brass of Brionvega and your deco objects · Nothing plate")
def _(s):
    s.rect(-190, -190, 380, 380, "#0e0f14", r=10)
    for i, t in enumerate([262, 247, 231, 198, 305, 214]):
        r = 158 + i * 5.2
        s.circ(0, 0, r, "none", stroke="#b08a4a", sw=0.6, op=0.7)
    s.vinyl(0, 0)
    for i, t in enumerate([262, 247, 231, 198, 305, 214]):
        a = 40 + i * 52
        r = 158 + i * 5.2
        s.circ(r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), 2 + t / 90, "#f2c46a" if i == 2 else "#6b5a3a")
    s.glow(158 * math.sin(math.radians(144)) + 10, -158 * math.cos(math.radians(144)), 14, "#f2c46a")
    s.arm(165, -150, 60, 92, "#c9a35a", base_c="#3a2e1a")


@concept("lathe", "Turntable", "Lathe", "Watch the record being cut while you listen.",
         "The cutting head spirals inward and the groove appears behind it; a thread of swarf curls to the suction nozzle.",
         "The blank lacquer is uncut ahead of the head, so the disc shows exactly how much of the side has played. On second play it is already cut.",
         "Revox and Studer machining · the oscilloscope (Scope mode) · your machined ridges · lacquer from your colour studies")
def _(s):
    s.rect(-200, -180, 460, 360, "#c9cacc", r=8)
    s.circ(0, 0, 156, "#7a7d82")
    s.circ(0, 0, 151, "#2a1d16")
    for r in range(150, 104, -3):
        s.circ(0, 0, r, "none", stroke="#000", sw=0.6, op=0.5)
    s.circ(0, 0, 103, "#5a3a2a")
    c = s.cover_in('<circle cx="0" cy="0" r="50"/>'); s.cover(-50, -50, 100, 100, clip=c)
    s.rect(60, -14, 200, 28, "#9da0a6", r=4)
    s.rect(96, -22, 40, 44, "#3a3c40", r=4)
    s.line([(104, 0), (90, 30), (60, 52), (22, 60), (4, 40)], "#e9b07a", 1.2)
    s.rect(180, 60, 60, 60, "#08130c", r=4)
    s.line([(186, 90), (196, 74), (206, 104), (216, 80), (226, 96), (234, 88)], "#7dff9a", 1.2)


@concept("sundial", "Turntable", "Sundial", "One shaft of light keeps the album's time.",
         "Late in the side, the bar of light reaches the label: the album is nearly over, and you can see it from across the room.",
         "A fixed blind throws a single slow bar of light across the plinth; it moves with the album's position like a sundial's shadow. The only clock is light.",
         "Your window-blind lighting study · the Lantern reader's warm light · plaster and Rams-plain surfaces")
def _(s):
    s.rect(-200, -170, 400, 340, "#d9d2c6", r=6)
    s.vinyl(-20, 0)
    s.poly([(-200, -120), (-170, -170), (200, 40), (200, 100)], "#fff2c8", op=0.55)
    s.poly([(-200, -40), (-200, -90), (200, 120), (200, 150)], "#fff2c8", op=0.3)
    s.arm(150, -130, 70, 70, "#9b9890")
    s.rect(150, 110, 34, 34, "#c7c0b2", r=17)


@concept("gridwall", "Turntable", "Grid wall", "The record set into a wall of lit pads.",
         "A slow bloom crosses the pads as the music moves from low to high: never on the beat, always on the phrase.",
         "Each pad is one band; brightness is energy averaged over seconds, so the wall breathes rather than flashes (design rule 1).",
         "GRID sound wall · monome grid · Designnina panels · your widget grids")
def _(s):
    s.rect(-250, -190, 500, 380, "#151517", r=8)
    for i in range(12):
        for j in range(9):
            x, y = -240 + i * 40, -180 + j * 40
            if (x + 18) ** 2 + (y + 18) ** 2 < 175 ** 2:
                continue
            e = max(0, math.sin(i * 0.5 + j * 0.3) * 0.5 + 0.5) * (1 - j / 12)
            s.rect(x, y, 36, 36, "#ff9a3a" if e > 0.7 else "#2a2a2e", r=5, op=0.35 + 0.65 * e)
    s.circ(0, 0, 168, "#0c0c0d")
    s.vinyl(0, 0)
    s.arm(150, -150, 60, 92)


@concept("binnacle", "Turntable", "Binnacle", "A grand tourer's instrument binnacle over the record.",
         "The rpm needle sits dead on 33⅓ while LED loudness bars run along the cowl.",
         "A sweeping leather cowl covers the back third of the record with analogue dials (speed, level) and red LED read-outs; the record turns under it like a road.",
         "Aston Martin Lagonda dash · McLaren M6GT render · tan leather and brushed aluminium")
def _(s):
    s.rect(-200, -190, 400, 380, "#2a1c14", r=10)
    s.vinyl(0, 30)
    s.poly([(-200, -190), (200, -190), (200, -60), (120, -30), (-120, -30), (-200, -60)], "#5a3520")
    s.rect(-190, -186, 380, 6, "#c7c8cc", r=3)
    for cx in (-90, 90):
        s.circ(cx, -110, 54, "#0b0b0c", stroke="#c7c8cc", sw=3)
        for k in range(11):
            a = -130 + k * 26
            s.line([(cx + 44 * math.sin(math.radians(a)), -110 - 44 * math.cos(math.radians(a))), (cx + 50 * math.sin(math.radians(a)), -110 - 50 * math.cos(math.radians(a)))], "#e9e9e4", 1.4)
    s.line([(90, -110), (90 + 40 * math.sin(math.radians(20)), -110 - 40 * math.cos(math.radians(20)))], "#ff4020", 2.4)
    s.text(-90, -100, "33⅓", 16, "#e9e9e4", "middle", mono=True)
    for k in range(14):
        s.rect(-70 + k * 10, -48, 6, 10, "#ff3018" if k < 10 else "#401010", r=1)


@concept("musicbox", "Turntable", "Comb", "The record read by a music-box comb.",
         "Steel teeth flick as the pins pass beneath them, each flick a note onset in the music.",
         "The tonearm becomes a tuned steel comb across the record; pins grow from the vinyl where the onsets are, so the music is visible as a pin roll.",
         "Your music box dispenser · machined ridges · Nothing Turntable plate")
def _(s):
    s.rect(-190, -180, 420, 360, "#e8e7e3", r=8)
    s.vinyl(0, 0)
    for k in range(70):
        a = k * 37 % 360; r = 66 + (k * 13) % 80
        s.circ(r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), 1.6, "#d6d6d6")
    s.rect(30, -18, 196, 36, "#a7aab0", r=3)
    for k in range(18):
        s.rect(34 + k * 6.6, 14, 4, 26 - (k % 5) * 3, "#c9ccd2", r=1)
    s.rect(196, -40, 40, 80, "#7a7d84", r=6)


@concept("float", "Turntable", "Mirror pool", "The record floats over a pool of black glass.",
         "Its reflection turns beneath it, slightly darker, slightly slower to catch the light.",
         "The platter is a clear acrylic column; the plinth is a basin of polished black glass, so the record appears twice: object and reflection.",
         "Tinted glass · acrylic glow · 2001 black · the Halo reader's light ring")
def _(s):
    s.rect(-210, -200, 420, 400, "#050506", r=12)
    s.circ(14, 18, 151, "#1a1a20", op=0.8)
    s.circ(14, 18, 151, "none", stroke="#7f9bff", sw=1.0, op=0.4)
    s.vinyl(0, 0)
    s.glow(0, 0, 175, "#7f9bff", 0.12)
    s.arm(160, -160, 62, 92, "#e0e0e4", base_c="#111")


@concept("crank", "Turntable", "Crank", "A turntable you could wind by hand.",
         "The side crank turns in step with the platter; pausing parks it upright, like a held breath.",
         "A Playdate-yellow body with a fold-out crank geared to the platter, and a 1-bit screen showing the groove as a spiral map.",
         "Playdate (1-bit, crank) · Analogue Pocket · your single-colour objects")
def _(s):
    s.rect(-180, -170, 420, 340, "#f0c419", r=26)
    s.vinyl(0, 0)
    s.rect(170, -150, 56, 72, "#b6b0a0", r=4)
    for k in range(9):
        s.arc(198, -114, 4 + k * 3, k * 20, k * 20 + 260, "#222", 1.1)
    s.circ(250, 40, 10, "#e0a800")
    s.line([(250, 40), (290, 40)], "#e0a800", 8)
    s.circ(290, 40, 8, "#222")
    s.arm(150, -60, 68, 88, "#222", base_c="#d8a800")


# ---- MiniDisc
@concept("carousel", "MiniDisc", "Carousel", "Your collection, indexed like slides in a carousel.",
         "The ring turns one notch and the next album drops into the gate.",
         "A ring of cartridges (the artist's albums, or recent plays) around a central gate; the current one sits in the gate under a lens.",
         "The collection study type · slide projector carousel · cartridges as album art · Brionvega lacquer")
def _(s):
    s.circ(0, 0, 200, "#3b3f46")
    s.circ(0, 0, 112, "#2a2d33")
    for k in range(12):
        a = k * 30
        x, y = 158 * math.sin(math.radians(a)), -158 * math.cos(math.radians(a))
        s.rect(x - 22, y - 21, 44, 42, ["#e8553a", "#3a7be8", "#e8c53a", "#d6d6d6"][k % 4], r=2, op=0.85, rot=(a, x, y))
    s.md(-36, -34, "#e8553a")
    s.circ(0, 0, 112, "none", stroke="#c7c8cc", sw=3)


@concept("specimen", "MiniDisc", "Specimen", "The disc examined like a specimen under a loupe.",
         "The loupe glides with the laser's radius, magnifying the pressed band where the music is.",
         "A lab stage holds the cartridge open; a big lens on an arm magnifies the band at the laser's radius, with the Scope on a side screen.",
         "The oscilloscope · your retro apparatus renders · tinted glass · the pressed-disc physics (§4b)")
def _(s):
    s.rect(-120, -110, 300, 220, "#d8dcd6", r=6)
    s.md(-60, -40)
    s.circ(22, -6, 30, "#bfe6ff", op=0.35, stroke="#2a2d33", sw=4)
    s.line([(22, -36), (22, -96), (120, -96)], "#2a2d33", 5)
    s.rect(80, 10, 80, 80, "#06120a", r=4)
    s.line([(90, 50), (102, 30), (114, 70), (126, 36), (138, 64), (150, 50)], "#7dff9a", 1.4)


@concept("dispenser", "MiniDisc", "Dispenser", "A clear column of albums that feeds itself.",
         "When the album ends the next cartridge drops through the column into the gate with a soft click.",
         "Cartridges stacked in a tinted column (the queue); the bottom one plays in a window; the stack height is the queue length.",
         "Your music box dispenser · players in clear shells · translucent materials")
def _(s):
    s.rect(-60, -260, 120, 300, "#cfd8e6", r=10, op=0.6)
    for k in range(4):
        s.rect(-36, -250 + k * 50, 72, 44, ["#e8553a", "#3a7be8", "#e8c53a", "#7ad6a0"][k], r=2, op=0.6)
    s.rect(-80, 40, 160, 120, "#f2f1ee", r=12)
    s.md(-36, 60, "#b9c2cc")
    s.circ(56, 140, 10, "#ff6a2a")


@concept("pocket", "MiniDisc", "Cartridge", "A handheld that boots the album like a game.",
         "The cartridge clicks into the top slot and the screen boots with the album art drawn in perfect pixels.",
         "The MiniDisc loads like a Game Pak: half the cartridge stands above the body; the big screen below shows the art, track list and modes; a D-pad is the transport.",
         "Analogue Pocket · Game Boy carts as album art · Playdate · pixel-aligned screens")
def _(s):
    s.rect(-70, -40, 140, 230, "#1f2024", r=14)
    s.md(-36, -82)
    s.rect(-56, -16, 112, 100, "#0a0a0b", r=4)
    s.cover(-50, -10, 64, 64)
    for k in range(5):
        s.rect(20, -6 + k * 12, 30, 5, "#c7c8cc", r=1, op=0.8)
    s.rect(-50, 112, 36, 12, "#444", r=2); s.rect(-38, 100, 12, 36, "#444", r=2)
    for x, y in ((30, 112), (46, 100)):
        s.circ(x, y, 9, "#c23a2a")


@concept("seismo", "MiniDisc", "Seismograph", "A pen writes the song beside the disc.",
         "Paper scrolls slowly from the drum while a needle-pen draws the loudness: a long trace of the album hangs off the edge.",
         "A drum recorder sits next to the cartridge; the paper is the Loudness mode made physical, kept per album.",
         "The oscilloscope · your retro apparatus · Revox machining · line-and-grain images")
def _(s):
    s.rect(-120, -90, 260, 180, "#e7e3d8", r=8)
    s.md(-104, -34)
    s.rect(-10, -70, 140, 120, "#f8f6ef", r=2)
    for k in range(9):
        s.line([(-10, -60 + k * 12), (130, -60 + k * 12)], "#d06a5a", 0.4, op=0.5)
    pts = [(-10 + i * 2, -10 + 22 * math.sin(i * 0.31) * math.exp(-((i - 30) / 40) ** 2)) for i in range(70)]
    s.line(pts, "#1a1a1a", 1.0)
    s.line([(130, -10), (150, -40), (150, -80)], "#2a2d33", 3)
    s.rect(-10, 50, 140, 150, "#f8f6ef", r=2)
    s.line([(-10 + i * 2, 120 + 14 * math.sin(i * 0.5)) for i in range(70)], "#1a1a1a", 0.8, op=0.7)


@concept("glyph", "MiniDisc", "Glyph", "Light strips trace the album's progress round the cartridge.",
         "The glyph fills clockwise through the album; each track gap is a dark notch in the light.",
         "A white plate with the cartridge in a window, wrapped by glyph light strips (one segment per track) and the pill dot matrix.",
         "Nothing Phone (4a) glyphs · Nothing Turntable plate · the kept pill dot matrix")
def _(s):
    s.rect(-90, -90, 180, 210, "#1d1d1f", r=14)
    s.md(-36, -54, "#c9ccd1")
    tot, acc = 2948, 0
    for i, t in enumerate([262, 247, 231, 198, 305, 214, 276, 189, 341, 258, 233, 294]):
        a0 = 360 * acc / tot; acc += t
        s.arc(0, -20, 70, a0 + 2, 360 * acc / tot - 2, "#ffffff" if acc < 900 else "#3a3a3c", 4)
    s.glow(-40, -80, 40, "#ffffff", 0.35)
    s.rect(-50, 70, 100, 22, "#111", r=11)
    s.dots(-42, 77, 20, 2, 4.4, 1.2, "#ff5a2a")


@concept("camera", "MiniDisc", "Rangefinder", "The disc loaded like film into a camera.",
         "At each track change the frame counter clicks forward, like winding on to the next exposure.",
         "A camera top plate in black chrome with knurled dials; the cartridge sits in the film-door window; the frame counter is the track number.",
         "Your camera's concentric ridges · machined knurls · seven-segment · Brionvega black")
def _(s):
    s.rect(-140, -70, 280, 150, "#18181a", r=14)
    s.md(-36, -34, "#9aa3ad")
    for cx, r in ((-96, 26), (96, 22)):
        s.circ(cx, -20, r, "#2a2a2c", stroke="#c7c8cc", sw=2)
        for k in range(8):
            s.circ(cx, -20, r - 3 - k * 2.6, "none", stroke="#c7c8cc", sw=0.4, op=0.6)
    s.circ(96, 40, 13, "#0a0a0a", stroke="#c7c8cc", sw=1.5)
    s.text(96, 45, "03", 12, "#ffb02a", "middle", mono=True)
    s.rect(-120, 52, 40, 10, "#c7c8cc", r=5)


@concept("ledger", "MiniDisc", "Ledger", "A grid that counts the album out.",
         "Each column is a track; it fills from the bottom while the track plays and stays lit once heard.",
         "The cartridge beside a monome-style grid in one colour; by the end the grid is a full picture of the album's lengths.",
         "monome grid · your widget grids · TM-4 single colour · Designnina tiles")
def _(s):
    s.rect(-110, -70, 300, 150, "#1736b8", r=10)
    s.md(-96, -34, "#5a78e8")
    for i in range(12):
        n = int(2 + ([262, 247, 231, 198, 305, 214, 276, 189, 341, 258, 233, 294][i] - 180) / 18)
        for j in range(8):
            on = j < n and (i < 2 or (i == 2 and j < 4))
            s.rect(-10 + i * 16, 50 - j * 15, 12, 12, "#cfe0ff" if on else "#2a4ad0", r=3, op=1 if on else 0.9)


# ---- CD
@concept("suncatcher", "CD", "Sun catcher", "The disc hung in a window, throwing its rainbow.",
         "As the disc turns, a band of spectrum sweeps slowly across the wall behind it.",
         "The disc stands in a frame against a bright panel; its real diffraction (the grating material) throws colour onto the plinth, strongest at the pressed band's edge.",
         "Your window lighting study · tinted glass · the grating physics (§4b)")
def _(s):
    s.rect(-160, -150, 320, 300, "#efece6", r=6)
    g = "rb"
    s.poly([(-160, 40), (-160, 150), (60, 150), (20, 40)], "#ff6ad8", op=0.25)
    s.poly([(-100, 40), (-60, 150), (100, 150), (40, 40)], "#5ad8ff", op=0.22)
    s.poly([(-40, 40), (20, 150), (160, 150), (80, 40)], "#ffd25a", op=0.25)
    s.rect(-80, -110, 160, 160, "#f9f9f7", r=4, stroke="#c4c0b8", sw=3)
    s.cd(0, -30)
    s.line([(0, -110), (0, -90)], "#9a968e", 1.4)


@concept("fresnel", "CD", "Fresnel", "A machined lens over the disc.",
         "The printed cover swims and swells under the ridged lens as the disc turns.",
         "A Fresnel lens turned in clear acrylic sits over the disc: the ridges of your machined objects become optics.",
         "Your machined ridges and camera rings · clear acrylic · Rams-plain body")
def _(s):
    s.rect(-120, -110, 240, 230, "#d9dadc", r=10)
    s.cd(0, 0)
    for r in range(8, 84, 4):
        s.circ(0, 0, r, "none", stroke="#ffffff", sw=0.6, op=0.45)
    s.circ(0, 0, 84, "none", stroke="#a0a3a8", sw=4)
    s.rect(-100, 92, 80, 12, "#111", r=6)


@concept("jewel", "CD", "Jewel case", "The jewel case is the reader.",
         "At each track change the booklet's page turns to that track's lyrics and credits.",
         "An enlarged, opened case: the tray holds the disc, the booklet becomes an e-paper screen, the spine is a status strip.",
         "CDs and jewel cases as album art · the packaging study type · glass UI")
def _(s):
    s.rect(-150, -70, 150, 140, "#dfe6ea", r=3, op=0.6, stroke="#b8c2c8", sw=2)
    s.cd(-75, 0)
    s.rect(6, -70, 150, 140, "#f4f2ec", r=3)
    s.text(18, -48, "03  Signal Decay", 9, "#1a1a1a", mono=True)
    for k in range(8):
        s.rect(18, -34 + k * 10, 110 - (k * 17) % 40, 3, "#9a968e", r=1)
    s.rect(0, -70, 6, 140, "#2a2a2c")


@concept("turbine", "CD", "Turbine", "The disc seen through a ring of turbine blades.",
         "Blades and disc turn at different speeds, and the rainbow strobes through the gaps.",
         "A machined intake of angled fins (from the PC case and your fin stack) frames the disc; the body is graphite and glass.",
         "APEER2 PC case · the Column reader's fins · tinted glass")
def _(s):
    s.rect(-130, -130, 260, 260, "#1c1d20", r=12)
    s.cd(0, 0)
    for k in range(24):
        a = k * 15
        x0, y0 = 64 * math.sin(math.radians(a)), -64 * math.cos(math.radians(a))
        x1, y1 = 104 * math.sin(math.radians(a + 22)), -104 * math.cos(math.radians(a + 22))
        s.line([(x0, y0), (x1, y1)], "#8a8d93", 5)
    s.circ(0, 0, 108, "none", stroke="#4a4c52", sw=6)


@concept("honeycomb", "CD", "Honeycomb", "The disc behind a honeycomb of lit cells.",
         "Cells over the pressed band glow faintly in the disc's own rainbow as it turns.",
         "A hexagon overlay in smoked acrylic over the disc; cells light by band like an acid-graphics poster.",
         "Hexagon overlay · acid graphic systems · tinted glass")
def _(s):
    s.rect(-120, -110, 240, 220, "#101012", r=6)
    s.cd(0, 0)
    r = 9
    for i in range(-8, 9):
        for j in range(-7, 8):
            x, y = i * r * 1.5, j * r * 1.732 + (i % 2) * r * 0.866
            pts = [(x + r * math.cos(math.radians(60 * k)), y + r * math.sin(math.radians(60 * k))) for k in range(6)]
            d = math.hypot(x, y)
            s.poly(pts, "#c8ff3a" if 40 < d < 52 and i % 3 == 0 else "#000", op=0.75 if d < 60 else 0.95, stroke="#2a2a2e", sw=0.6)


@concept("pedestal", "CD", "Pedestal", "The disc held aloft on one sculpted arm, like a hand mirror.",
         "Raking light catches the spinning disc and throws a moving glint along the arm.",
         "A single cast arm in lacquer rises from a weighted base and clamps the disc at its hub; nothing else touches it.",
         "Orion CD and ENSA P1 (Dubrovin) · your deco objects · raking lighting study")
def _(s):
    s.circ(0, 90, 70, "#c23a1a")
    s.poly([(-12, 90), (12, 90), (8, 10), (-8, 10)], "#c23a1a")
    s.cd(0, -40)
    s.circ(0, -40, 9, "#c23a1a")
    s.glow(-30, -70, 30, "#ffffff", 0.5)


@concept("poster", "CD", "Poster", "A reader that is a Swiss poster.",
         "At each track the typography reflows around the disc, as if the poster were re-set.",
         "Flat graphic object: the disc as the poster's circle, set in a strict grid of type and rules, printed in two inks.",
         "Acid graphic systems · line-and-grain images · Rams typography · the Swiss railway clock")
def _(s):
    s.rect(-120, -170, 240, 340, "#e9452a")
    s.cd(20, -40)
    s.text(-104, 70, "TELEMETRY", 30, "#111", weight=800)
    s.text(-104, 92, "THE LUNAR CHOIR — 03 SIGNAL DECAY", 8, "#111", mono=True)
    for k in range(4):
        s.rect(-104, 108 + k * 12, 208, 1.6, "#111")
    s.text(104, -150, "1:52", 14, "#111", "end", mono=True)


@concept("glasswidget", "CD", "Glass stack", "The disc under floating panes of glass.",
         "Panes slide aside to reveal the disc at a track change, then settle back.",
         "Three frosted panes hover at different heights over the disc, each carrying one screen mode (now playing, meters, spectrum).",
         "Glass and depth in interfaces · tinted glass · widget grids")
def _(s):
    s.rect(-140, -120, 280, 240, "#c9d3e6", r=12)
    s.cd(-30, 0)
    s.rect(10, -90, 110, 70, "#ffffff", r=10, op=0.45, stroke="#ffffff", sw=1)
    s.rect(30, -10, 100, 60, "#ffffff", r=10, op=0.4, stroke="#ffffff", sw=1)
    s.rect(-10, 60, 120, 44, "#ffffff", r=10, op=0.5, stroke="#ffffff", sw=1)
    for k in range(10):
        s.rect(40 + k * 8, 40 - (k * 7) % 26, 5, (k * 7) % 26 + 4, "#3a5ad8", r=1, op=0.8)


# ---- Cassette
@concept("reelout", "Cassette", "Reel-out", "The tape pulled out of the cassette onto big reels.",
         "Tape threads out of the shell, across chrome guides and around two open reels that turn at the hubs' speed.",
         "The cassette's tape path is exaggerated into a reel-to-reel: the small cassette becomes the heart of a large machine.",
         "Revox and Studer · TP-7 field recorder · OP-1 tape mode")
def _(s):
    s.rect(-230, -150, 460, 300, "#d2d3d6", r=8)
    s.cass(-50, 40)
    for cx in (-140, 140):
        s.circ(cx, -50, 86, "#3a3c40", op=0.9)
        s.circ(cx, -50, 52, "#6a4a30")
        for k in range(3):
            a = k * 120
            s.circ(cx + 30 * math.sin(math.radians(a)), -50 - 30 * math.cos(math.radians(a)), 14, "#d2d3d6")
    s.line([(-21, 73), (-60, 110), (-200, 30), (-210, -50)], "#5a3a20", 1.6)
    s.line([(21, 73), (60, 110), (200, 30), (210, -50)], "#5a3a20", 1.6)
    for x, y in ((-60, 110), (60, 110), (-200, 30), (200, 30)):
        s.circ(x, y, 6, "#f0f0f2")


@concept("exploded", "Cassette", "Exploded", "The cassette shown as its layers, apart.",
         "In the idle state the layers drift apart a few millimetres, then close again when play resumes.",
         "Shell, label, tape packs and window float in tinted translucent layers, offset like an exploded drawing, over a light table.",
         "Players in clear and coloured shells · translucent materials · tinted glass · acrylic glow")
def _(s):
    s.rect(-110, -100, 260, 210, "#f4f1ea", r=8)
    for k, c in enumerate(("#7ad6ff", "#ff8ad8", "#ffe07a")):
        s.rect(-80 + k * 22, -70 + k * 22, 100.4, 63.8, c, r=3, op=0.35, stroke="#ffffff", sw=1)
    s.cass(-14, -4, "#ffffff")


@concept("reelwheel", "Cassette", "Reel wheel", "A big jog reel turned by the tape.",
         "The large aluminium reel rotates exactly with the take-up hub, slow and heavy.",
         "A field-recorder body with the cassette under glass; one take-up hub drives a large knurled reel on the face, like the TP-7's motorised wheel.",
         "TP-7 field recorder · K.O. II panel · OP-1 tape mode · bead-blasted aluminium")
def _(s):
    s.rect(-120, -120, 240, 240, "#b8bcc2", r=16)
    s.cass(-104, -104)
    s.circ(40, 50, 62, "#d5d8dc", stroke="#8a8d93", sw=2)
    for k in range(36):
        a = k * 10
        s.line([(40 + 56 * math.sin(math.radians(a)), 50 - 56 * math.cos(math.radians(a))), (40 + 62 * math.sin(math.radians(a)), 50 - 62 * math.cos(math.radians(a)))], "#8a8d93", 1.2)
    s.circ(40, 50, 8, "#ff5a1a")
    s.rect(-104, 70, 60, 30, "#111", r=3)


@concept("case", "Cassette", "Deco case", "A lacquered case whose lid mirror shows the label.",
         "The lid stands open; its mirror reflects the turning hubs and the J-card's art, doubled.",
         "A deco cigarette-case form in one bold lacquer colour, hinged; the cassette lies in a velvet bed; controls are inlaid enamel buttons.",
         "Your deco objects in one bold colour · mirror and lacquer · Brionvega")
def _(s):
    s.rect(-80, -150, 160, 120, "#0d5a4a", r=10)
    s.rect(-70, -140, 140, 100, "#b9c7c4", r=6, op=0.7)
    s.cass(-50, -122, "#e9e6dc")
    s.rect(-80, -20, 160, 120, "#0d5a4a", r=10)
    s.rect(-66, -8, 132, 80, "#3a0d1a", r=6)
    s.cass(-50, 0)
    for x in (-40, -14, 12, 38):
        s.circ(x, 86, 5, "#e8c56a")


@concept("crt", "Cassette", "Graticule", "The cassette framed like a scope's screen.",
         "Phosphor traces of the music are drawn over the cassette window, fading slowly like a real tube.",
         "A rounded CRT bezel holds the cassette behind a green-tinted graticule; the Scope mode is drawn on the glass itself.",
         "The oscilloscope · kept phosphor screen · Lagonda CRT instruments")
def _(s):
    s.rect(-110, -90, 220, 180, "#2b2d2a", r=18)
    s.rect(-80, -60, 160, 120, "#0a140c", r=22)
    s.cass(-50.2, -31.9, "#c9d6c9")
    for k in range(1, 8):
        s.line([(-80 + k * 20, -60), (-80 + k * 20, 60)], "#3aff7a", 0.4, op=0.4)
    for k in range(1, 6):
        s.line([(-80, -60 + k * 20), (80, -60 + k * 20)], "#3aff7a", 0.4, op=0.4)
    s.line([(-70 + i * 2, 10 * math.sin(i * 0.4) + 6 * math.sin(i * 1.3)) for i in range(70)], "#7dff9a", 1.4)
    for x in (-90, 90):
        s.circ(x, 70, 9, "#c7c8cc")


@concept("conveyor", "Cassette", "Conveyor", "Your queue rides in on a belt.",
         "When a side ends the belt advances and the next cassette glides into the head.",
         "A belt of cassettes (the queue) runs along a slim track; the one at the head is read under a glass bridge with a screen.",
         "The collection study type · your modular toys · glass UI")
def _(s):
    s.rect(-260, -50, 520, 100, "#2c2e33", r=50)
    for k in range(4):
        s.cass(-240 + k * 112, -32, ["#ff8a5a", "#7ad6ff", "#ffe07a", "#e9e6dc"][k])
    s.rect(100, -60, 130, 120, "#ffffff", r=10, op=0.35, stroke="#ffffff", sw=1.5)


@concept("pinwheel", "Cassette", "Pinwheels", "The hubs drive two flowers of colour.",
         "Two big pinwheels turn at the hubs' speeds: one speeds up as the other slows, side by side.",
         "Each hub is geared to a flat coloured pinwheel on the face, so the tape's changing speed becomes two turning graphics.",
         "Spline 2D motion explorations · your modular toys · your colour studies")
def _(s):
    s.rect(-150, -120, 300, 240, "#f2ede4", r=16)
    for cx, cols in ((-74, ("#ff5a3a", "#ffc23a")), (74, ("#3a7bff", "#7ad6a0"))):
        for k in range(8):
            a0 = k * 45
            s.poly([(cx, -40), (cx + 50 * math.sin(math.radians(a0)), -40 - 50 * math.cos(math.radians(a0))), (cx + 50 * math.sin(math.radians(a0 + 30)), -40 - 50 * math.cos(math.radians(a0 + 30)))], cols[k % 2])
        s.circ(cx, -40, 6, "#222")
    s.cass(-50.2, 30)


# ================================================================ sprint two
# Builds on the sprint-one keeps (owner verdicts, 7 October 2026): crafted
# physical objects (Rangefinder, Deco case, Fresnel, Comb, Orrery,
# Pedestal), layers and glass (Exploded, Glass stack), visible queues
# (Conveyor), type and grids (Poster, Ledger, Grid wall), mechanisms made big
# (Reel-out, Reel wheel), packaging as the reader (Jewel case).
TRACKS = [262, 247, 231, 198, 305, 214, 276, 189, 341, 258, 233, 294]


def polar(cx, cy, r, a):
    return cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a))


def ticks_by_track(total=360.0):
    tot, acc, out = sum(TRACKS), 0, []
    for t in TRACKS:
        out.append(total * acc / tot); acc += t
    return out


# ---- Turntable
@concept("astrolabe", "Turntable", "Astrolabe", "A brass astrolabe laid over the record.",
         "The pierced rete turns once per side; when a track's star pointer reaches the meridian, that track begins.",
         "An engraved brass plate frames the record; the rete, a pierced ring with one star pointer per track, rotates slowly with the album's position.",
         "Orrery's brass and readable album · Rangefinder's engraving · Brionvega", sprint=2, builds="Orrery, Rangefinder")
def _(s):
    s.circ(0, 0, 200, "#9c7a3e")
    for r in (196, 186, 182):
        s.circ(0, 0, r, "none", stroke="#5a4320", sw=0.8)
    for k in range(72):
        x0, y0 = polar(0, 0, 186, k * 5); x1, y1 = polar(0, 0, 196 if k % 6 == 0 else 191, k * 5)
        s.line([(x0, y0), (x1, y1)], "#5a4320", 0.8)
    s.vinyl(0, 0)
    s.circ(0, 0, 168, "none", stroke="#d9b36a", sw=6)
    for i, a in enumerate(ticks_by_track()):
        a += 40
        x, y = polar(0, 0, 168, a); xt, yt = polar(0, 0, 180, a)
        s.poly([(x + 4 * math.cos(math.radians(a)), y + 4 * math.sin(math.radians(a))), (xt, yt), (x - 4 * math.cos(math.radians(a)), y - 4 * math.sin(math.radians(a)))], "#f2c46a" if i == 2 else "#d9b36a")
    s.line([(0, -200), (0, -168)], "#e8553a", 2)
    s.arm(150, -150, 60, 92, "#d9b36a", base_c="#5a4320")


@concept("musicroom", "Turntable", "Music room", "A lacquered music box with the record inside.",
         "Open the lid and the mirror shows the comb flicking over the turning record, doubled.",
         "A deco case in deep lacquer: the record in the base, a tuned comb as the arm, the lid's mirror carrying the album's cover etched into it.",
         "Comb · Deco case · your deco objects in one bold colour", sprint=2, builds="Comb, Deco case")
def _(s):
    s.rect(-200, -400, 400, 220, "#0d4a3e", r=12)
    s.rect(-186, -388, 372, 196, "#b9c7c4", r=8, op=0.8)
    s.circ(0, -290, 151, "#2a3533", op=0.35)
    s.rect(-200, -170, 400, 340, "#0d4a3e", r=12)
    s.rect(-186, -158, 372, 316, "#2a0d14", r=8)
    s.vinyl(-20, 0)
    s.rect(40, -16, 150, 32, "#c9ccd2", r=3)
    for k in range(16):
        s.rect(44 + k * 6.6, 12, 4, 22 - (k % 5) * 3, "#e6e8ec", r=1)
    for x in (-150, -120):
        s.circ(x, 150, 6, "#e8c56a")


@concept("ledgerwall", "Turntable", "Ledger wall", "The record beside a wall that fills in the album.",
         "Each column is a track and fills from the floor up while it plays; once heard, it stays lit, so the wall ends as the album's silhouette.",
         "Grid wall's pads become Ledger's columns: one colour, slow fill, never on the beat.",
         "Grid wall · Ledger · monome · TM-4 single colour", sprint=2, builds="Grid wall, Ledger")
def _(s):
    s.rect(-190, -200, 620, 400, "#1736b8", r=10)
    s.vinyl(0, 0)
    s.arm(150, -150, 62, 92, "#cfe0ff", base_c="#0f2690")
    for i, t in enumerate(TRACKS):
        n = int(3 + (t - 180) / 14)
        for j in range(14):
            on = j < n and (i < 2 or (i == 2 and j < 6))
            s.rect(178 + i * 20, 170 - j * 26, 15, 22, "#cfe0ff" if on else "#2a4ad0", r=3)


@concept("cantilever", "Turntable", "Cantilever", "The record held out in the air on one sculpted arm.",
         "Raking light runs along the arm and onto the turning record; nothing else is near it.",
         "Pedestal's single cast arm grows from a weighted base and carries the platter at its tip; the tonearm rides on the same casting.",
         "Pedestal · Orion and ENSA P1 (Dubrovin) · your deco lacquer", sprint=2, builds="Pedestal")
def _(s):
    s.rect(-260, -220, 520, 440, "#e8e2d6")
    s.circ(170, 150, 64, "#c23a1a")
    s.poly([(150, 140), (190, 160), (30, 30), (-10, -10)], "#c23a1a")
    s.circ(-30, -30, 156, "#1a1a1c", op=0.35)
    s.vinyl(-40, -40)
    s.arm(110, -170, 20, 52, "#d9d9dc", base_c="#c23a1a")
    s.glow(-120, -140, 60, "#ffffff", 0.4)


@concept("explodeddeck", "Turntable", "Exploded deck", "The turntable shown as its layers, apart.",
         "In the idle state the plinth, platter, mat and record drift a few millimetres apart; play draws them together.",
         "Each layer is a tinted translucent slab offset diagonally like an exploded drawing, so you see the machine's anatomy at rest.",
         "Exploded · tinted glass · translucent materials", sprint=2, builds="Exploded")
def _(s):
    s.rect(-260, -250, 420, 360, "#ff8ad8", r=10, op=0.25, stroke="#fff", sw=1)
    s.circ(-60, -70, 156, "#7ad6ff", op=0.35, stroke="#fff", sw=1)
    s.circ(-30, -35, 149, "#ffe07a", op=0.4, stroke="#fff", sw=1)
    s.vinyl(0, 0)
    s.arm(150, -150, 62, 92)


@concept("posterdeck", "Turntable", "Poster deck", "A turntable set like a Swiss poster.",
         "At each track the type re-sets: the title grows, the rules shift, the record stays the poster's circle.",
         "The plinth is printed sheet steel in two inks; the record is the composition's circle, the arm its one diagonal.",
         "Poster · acid graphic systems · Rams typography", sprint=2, builds="Poster")
def _(s):
    s.rect(-200, -220, 420, 520, "#f2d22a")
    s.vinyl(10, -40)
    s.line([(170, -190), (70, 60)], "#111", 4)
    s.circ(170, -190, 12, "#111")
    s.text(-184, 190, "SIGNAL", 54, "#111", weight=800)
    s.text(-184, 240, "DECAY", 54, "#111", weight=800)
    s.text(204, 270, "03 / 12  ·  1:52", 12, "#111", "end", mono=True)
    for k in range(3):
        s.rect(-184, 252 + k * 10, 388, 2, "#111")


# ---- MiniDisc
@concept("tlr", "MiniDisc", "Twin lens", "Look down into a camera's hood and see the album.",
         "The hood's four flaps open and the ground glass shows the cartridge, framed by the focusing grid; the frame counter clicks per track.",
         "Seen top-down, a twin-lens reflex is a square hood with a ground glass: the reader's window. Wind crank, focus knob, frame counter.",
         "Rangefinder · your camera's concentric rings · leatherette and black chrome", sprint=2, builds="Rangefinder")
def _(s):
    s.rect(-90, -90, 180, 180, "#1b1b1c", r=8)
    s.dots(-84, -84, 30, 30, 5.8, 1.1, "#2c2c2e")
    for pts in ([(-60, -60), (60, -60), (80, -130), (-80, -130)], [(-60, 60), (60, 60), (80, 130), (-80, 130)],
                [(-60, -60), (-60, 60), (-130, 80), (-130, -80)], [(60, -60), (60, 60), (130, 80), (130, -80)]):
        s.poly(pts, "#2a2a2c", stroke="#4a4a4e", sw=1)
    s.rect(-60, -60, 120, 120, "#cfd2c8", r=2)
    s.md(-36, -34, "#aeb8c4")
    for k in (-20, 20):
        s.line([(k, -60), (k, 60)], "#000", 0.4, op=0.4); s.line([(-60, k), (60, k)], "#000", 0.4, op=0.4)
    s.circ(108, 30, 20, "#2a2a2c", stroke="#c7c8cc", sw=1.5)
    s.circ(-108, 30, 16, "#2a2a2c", stroke="#c7c8cc", sw=1.5)
    s.text(-108, 35, "03", 11, "#ffb02a", "middle", mono=True)


@concept("abacus", "MiniDisc", "Abacus", "Brass beads count the album out.",
         "As a track plays, its bead slides along its rail; finished tracks rest at the far end.",
         "Ledger's columns become rails of an abacus in brass and walnut, one rail per track, the bead's travel its progress.",
         "Ledger · Orrery's brass · your deco objects", sprint=2, builds="Ledger, Orrery")
def _(s):
    s.rect(-110, -100, 330, 210, "#4a2e1c", r=6)
    s.rect(-100, -90, 310, 190, "#2a1a10", r=4)
    s.md(-92, -34, "#c9ccd1")
    for i, t in enumerate(TRACKS):
        y = -82 + i * 15
        s.line([(-10, y), (200, y)], "#c9a35a", 1.6)
        x = 192 if i < 2 else (-2 + 0.45 * 194 if i == 2 else -2)
        s.circ(x, y, 6, "#e0b45a" if i == 2 else "#a07a3a")


@concept("explodedmd", "MiniDisc", "Exploded cartridge", "The MiniDisc taken apart in the air.",
         "Idle, the shell halves, label, disc and shutter drift apart; at play they close and the disc spins up.",
         "Each part floats in its own layer over a light table, offset like a parts drawing; the pressed band glows on the bare disc.",
         "Exploded · Glass stack · translucent shells", sprint=2, builds="Exploded")
def _(s):
    s.rect(-140, -140, 280, 260, "#f4f1ea", r=8)
    s.rect(-110, -110, 72, 68, "#7ad6ff", r=2, op=0.4, stroke="#fff", sw=1)
    s.circ(-40, -40, 32, "#c9cbd0")
    s.circ(-40, -40, 26, "none", stroke="#ff6ad8", sw=8, op=0.35)
    s.rect(-6, -18, 30, 40, "#9a9ea6", r=1)
    s.cover(20, 10, 46, 40)
    s.rect(30, 20, 72, 68, "#ffe07a", r=2, op=0.35, stroke="#fff", sw=1)


@concept("typecase", "MiniDisc", "Type case", "A printer's type drawer holding the album.",
         "At a track change, the letter blocks for its title slide into the long compartment.",
         "A walnut type case with compartments: the cartridge in the big one, the title set in wooden letter blocks, track numbers in brass.",
         "Poster's typography · Deco case's craft · Ledger's order", sprint=2, builds="Poster, Deco case, Ledger")
def _(s):
    s.rect(-140, -110, 300, 220, "#6a4426", r=4)
    cells = [(-130, -100, 90, 84), (-36, -100, 186, 30), (-36, -66, 60, 50), (28, -66, 60, 50), (92, -66, 58, 50),
             (-130, -12, 44, 40), (-82, -12, 44, 40), (-34, -12, 90, 40), (60, -12, 90, 40), (-130, 32, 280, 68)]
    for x, y, w, h in cells:
        s.rect(x, y, w, h, "#2e1c10", r=1)
    s.md(-121, -92, "#c9ccd1")
    for k, ch in enumerate("SIGNAL DECAY"):
        if ch != " ":
            s.rect(-30 + k * 14.5, -96, 13, 22, "#e8dcc4", r=1)
            s.text(-23.5 + k * 14.5, -80, ch, 13, "#2e1c10", "middle", weight=800)
    for k in range(12):
        s.circ(-118 + k * 23, 66, 8, "#c9a35a" if k == 2 else "#8a6a3a")


@concept("glassmd", "MiniDisc", "Glass stack", "The cartridge under floating panes of glass.",
         "Panes slide aside at a track change to show the disc, then settle back over it.",
         "Three frosted panes hover at different heights, each carrying one screen mode; the cartridge lies beneath on a pale plinth.",
         "Glass stack · tinted glass · glass UI", sprint=2, builds="Glass stack")
def _(s):
    s.rect(-120, -100, 260, 200, "#cfd6e2", r=12)
    s.md(-96, -34, "#b9c2cc")
    s.rect(-20, -80, 110, 66, "#ffffff", r=10, op=0.45, stroke="#fff", sw=1)
    s.rect(0, -6, 120, 50, "#ffffff", r=10, op=0.4, stroke="#fff", sw=1)
    s.rect(-50, 52, 130, 36, "#ffffff", r=10, op=0.5, stroke="#fff", sw=1)
    s.text(-12, -54, "TELEMETRY", 10, "#1a1a1a")
    for k in range(12):
        s.rect(8 + k * 9, 36 - (k * 7) % 24, 5, (k * 7) % 24 + 4, "#3a5ad8", r=1)


@concept("beltmd", "MiniDisc", "Belt", "The queue rides in on a belt of cartridges.",
         "At the end of an album the belt advances one step and the next cartridge slides under the lens.",
         "Conveyor for MiniDisc: a slim graphite track; the cartridge at the head sits under a glass bridge with the screen.",
         "Conveyor · Glass stack · your modular toys", sprint=2, builds="Conveyor")
def _(s):
    s.rect(-300, -44, 520, 88, "#2c2e33", r=44)
    for k, c in enumerate(("#ff8a5a", "#7ad6ff", "#ffe07a", "#c9ccd1")):
        s.md(-280 + k * 90, -34, c)
    s.rect(60, -56, 100, 112, "#ffffff", r=10, op=0.35, stroke="#fff", sw=1.5)


# ---- CD
@concept("lighthouse", "CD", "Lighthouse", "The disc at the heart of a lighthouse lens.",
         "Turning, the disc throws its rainbow through tier after tier of glass prisms.",
         "Fresnel grows into a lighthouse lens: concentric glass prisms in brass mullions around the disc; the reader is a lens with music at its focus.",
         "Fresnel · Pedestal's object quality · tinted glass · brass", sprint=2, builds="Fresnel, Pedestal")
def _(s):
    s.circ(0, 0, 150, "#1a2a33")
    for k, r in enumerate(range(66, 146, 8)):
        s.circ(0, 0, r, "none", stroke="#bfe6ff", sw=5, op=0.25 + 0.05 * (k % 3))
    s.cd(0, 0)
    for k in range(8):
        x0, y0 = polar(0, 0, 64, k * 45); x1, y1 = polar(0, 0, 148, k * 45)
        s.line([(x0, y0), (x1, y1)], "#c9a35a", 3)
    s.circ(0, 0, 148, "none", stroke="#c9a35a", sw=6)


@concept("specimen_type", "CD", "Type specimen", "The disc is a letter O in the track's title.",
         "At a track change the title is re-set; the disc rolls to wherever the next O falls.",
         "The reader is a sheet of huge type; the spinning disc takes the place of an O (or a full stop, when there is none).",
         "Poster · acid graphic systems · Rams typography", sprint=2, builds="Poster")
def _(s):
    s.rect(-90, -110, 520, 240, "#efe9dc")
    s.cd(-20, 0)
    s.text(48, 50, "RBIT", 150, "#111", weight=800)
    s.text(-80, 112, "01  ORBIT OF THE QUIET MOON  ·  THE LUNAR CHOIR", 9, "#111", mono=True)


@concept("booklet", "CD", "Booklet", "The booklet's pages are panes of glass.",
         "At each track a pane turns like a page, carrying that track's credits, and settles over the disc.",
         "Jewel case meets Glass stack: the tray holds the disc; the booklet is a fan of frosted panes hinged at the spine.",
         "Jewel case · Glass stack · CDs as album art", sprint=2, builds="Jewel case, Glass stack")
def _(s):
    s.rect(-150, -70, 150, 140, "#dfe6ea", r=3, op=0.6, stroke="#b8c2c8", sw=2)
    s.cd(-75, 0)
    for k in range(3):
        s.rect(4, -70, 150, 140, "#ffffff", r=3, op=0.35, stroke="#ffffff", sw=1, rot=(-8 * k, 4, 0))
    s.text(20, -46, "03  Signal Decay", 9, "#1a1a1a", mono=True)
    s.rect(0, -70, 5, 140, "#2a2a2c")


@concept("vanity", "CD", "Vanity", "The disc as the glass of a lacquered vanity mirror.",
         "The mirror tilts a few degrees as the disc spins up, catching the room's light.",
         "A round lacquer frame on a stepped deco foot holds the disc where the mirror would be; engraved fan rays around it.",
         "Pedestal · Deco case · your deco objects", sprint=2, builds="Pedestal, Deco case")
def _(s):
    s.rect(-120, -150, 240, 300, "#e9dfd0")
    s.circ(0, -30, 82, "#1e2a5a")
    for k in range(18):
        x0, y0 = polar(0, -30, 66, k * 20); x1, y1 = polar(0, -30, 80, k * 20)
        s.line([(x0, y0), (x1, y1)], "#e8c56a", 1.4)
    s.cd(0, -30)
    s.poly([(-50, 120), (50, 120), (30, 70), (-30, 70)], "#1e2a5a")
    s.rect(-70, 120, 140, 14, "#1e2a5a", r=3)


@concept("cdorrery", "CD", "Little orrery", "The disc as a sun with its tracks in orbit.",
         "When a track begins its planet lights and begins one slow orbit; earlier planets keep turning, dimmer.",
         "Orrery at CD scale: brass rings round the disc, one planet per track, a small brass arm reading the radius.",
         "Orrery · brass · 2001", sprint=2, builds="Orrery")
def _(s):
    s.rect(-130, -130, 260, 260, "#0e0f14", r=10)
    for i, t in enumerate(TRACKS):
        r = 66 + i * 4.8
        s.circ(0, 0, r, "none", stroke="#b08a4a", sw=0.5, op=0.7)
        x, y = polar(0, 0, r, 30 + i * 47)
        s.circ(x, y, 1.6 + t / 140, "#f2c46a" if i == 2 else "#6b5a3a")
    s.cd(0, 0)


@concept("combcd", "CD", "Comb", "A music-box comb reads the disc.",
         "Teeth flick as the pins on the disc's printed face pass beneath them.",
         "Comb at CD scale: a steel comb across the disc, pins printed where the onsets are, a lacquer base.",
         "Comb · Fresnel's machining · Deco case lacquer", sprint=2, builds="Comb")
def _(s):
    s.rect(-110, -100, 260, 200, "#7a1a14", r=10)
    s.cd(0, 0)
    for k in range(40):
        x, y = polar(0, 0, 24 + (k * 7) % 34, k * 41)
        s.circ(x, y, 1.1, "#ffffff")
    s.rect(10, -10, 130, 20, "#c9ccd2", r=2)
    for k in range(12):
        s.rect(14 + k * 6.6, 8, 4, 16 - (k % 4) * 3, "#e6e8ec", r=1)


# ---- Cassette
@concept("loom", "Cassette", "Loom", "The tape drawn out across a field of brass pins.",
         "Tape winds through the pins in a pattern set by the album's track lengths: every album weaves a different figure.",
         "Reel-out's exaggerated tape path becomes string art: brass pins on a lacquer board, the cassette at its centre.",
         "Reel-out · Orrery's brass · Comb's pins", sprint=2, builds="Reel-out")
def _(s):
    s.rect(-220, -160, 440, 320, "#122a2a", r=8)
    pins = [polar(0, 0, 140 if k % 2 else 110, k * 30) for k in range(12)]
    for x, y in pins:
        s.circ(x, y, 4, "#d9b36a")
    path = [(-21, 30)] + [pins[(k * 5) % 12] for k in range(12)] + [(21, 30)]
    s.line(path, "#6a4a30", 1.4)
    s.cass(-50.2, -31.9)


@concept("gauges", "Cassette", "Gauges", "The hubs drive two big gauges.",
         "One gauge fills as the other empties: supply and take-up, with the album's tracks marked round both dials.",
         "Reel wheel doubled into instruments: each hub turns a large needle over an engraved dial ticked at the track boundaries.",
         "Reel wheel · Ledger's counting · Rangefinder's dials", sprint=2, builds="Reel wheel, Ledger")
def _(s):
    s.rect(-160, -60, 320, 200, "#d5d6d8", r=14)
    s.cass(-50.2, -50)
    for cx, frac in ((-80, 0.27), (80, 0.73)):
        s.circ(cx, 70, 56, "#f4f3ef", stroke="#2a2a2c", sw=2)
        for a in ticks_by_track(270):
            x0, y0 = polar(cx, 70, 44, a - 135); x1, y1 = polar(cx, 70, 52, a - 135)
            s.line([(x0, y0), (x1, y1)], "#2a2a2c", 1.4)
        x, y = polar(cx, 70, 46, frac * 270 - 135)
        s.line([(cx, 70), (x, y)], "#e8553a", 2.2)
        s.circ(cx, 70, 4, "#2a2a2c")


@concept("compact", "Cassette", "Compact", "A lacquered case whose lid is the J-card.",
         "Open, the lid shows the full cover art like a booklet; closed, only the window of turning hubs.",
         "Deco case meets Jewel case: the J-card's art fills the lid under glass, the cassette lies in the velvet bed below.",
         "Deco case · Jewel case · your deco objects", sprint=2, builds="Deco case, Jewel case")
def _(s):
    s.rect(-80, -170, 160, 130, "#7a1a14", r=10)
    s.cover(-66, -158, 132, 106)
    s.rect(-80, -30, 160, 130, "#7a1a14", r=10)
    s.rect(-66, -18, 132, 90, "#1a0a08", r=6)
    s.cass(-50.2, -6)
    for x in (-36, -12, 12, 36):
        s.circ(x, 86, 5, "#e8c56a")


@concept("paternoster", "Cassette", "Paternoster", "A vertical lift of cassettes on the wall.",
         "When a side ends, the column of cassettes rises one step and the next one stops in the glass window.",
         "Conveyor turned vertical for a wall-hung TV: a tall graphite column, the queue moving up through it, the current one under glass at eye level.",
         "Conveyor · Grid wall · the wall-mounted view", sprint=2, builds="Conveyor, Grid wall")
def _(s):
    s.rect(-70, -260, 140, 520, "#2c2e33", r=20)
    for k, c in enumerate(("#ff8a5a", "#7ad6ff", "#ffe07a", "#e9e6dc", "#ff8ad8", "#c9e07a")):
        s.cass(-50.2, -240 + k * 80, c)
    s.rect(-62, -6, 124, 84, "#ffffff", r=8, op=0.3, stroke="#fff", sw=1.5)


@concept("patent", "Cassette", "Patent drawing", "The cassette as its own patent drawing.",
         "Idle, the parts drift apart along their leader lines; numbered callouts name each one, set in the album's type.",
         "Exploded meets Poster: line-drawn layers on blueprint white with numbered callouts and a title block carrying the album and track.",
         "Exploded · Poster · line-and-grain images", sprint=2, builds="Exploded, Poster")
def _(s):
    s.rect(-160, -130, 340, 260, "#f6f6f2")
    for k in range(3):
        x, y = -120 + k * 30, -110 + k * 30
        s.rect(x, y, 100.4, 63.8, "none", r=3, stroke="#1a3a8a", sw=1)
    s.cass(-30, -20, "#ffffff")
    for k, (x, y) in enumerate(((-130, -110), (-100, -80), (-70, -50), (80, 20))):
        s.line([(x, y), (x - 20, y - 14)], "#1a3a8a", 0.6)
        s.text(x - 24, y - 16, str(k + 1), 8, "#1a3a8a", "middle", mono=True)
    s.rect(80, 80, 96, 44, "none", stroke="#1a3a8a", sw=1)
    s.text(86, 96, "TELEMETRY", 9, "#1a3a8a")
    s.text(86, 112, "FIG. 3  SIGNAL DECAY", 7, "#1a3a8a", mono=True)


@concept("glasscass", "Cassette", "Glass stack", "The cassette under floating panes.",
         "Panes part at a track change to show the hubs, then settle.",
         "Glass stack for cassette: frosted panes carry Now playing, Meters and the spectrum over the turning hubs.",
         "Glass stack · tinted glass · glass UI", sprint=2, builds="Glass stack")
def _(s):
    s.rect(-140, -100, 300, 200, "#e6d6cc", r=12)
    s.cass(-120, -32)
    s.rect(-30, -80, 120, 60, "#ffffff", r=10, op=0.45, stroke="#fff", sw=1)
    s.rect(10, -2, 130, 56, "#ffffff", r=10, op=0.4, stroke="#fff", sw=1)
    s.rect(-60, 62, 120, 30, "#ffffff", r=10, op=0.5, stroke="#fff", sw=1)
    for k in range(12):
        s.rect(20 + k * 9, 44 - (k * 7) % 26, 5, (k * 7) % 26 + 4, "#d8553a", r=1)


# ================================================================ sprint three
# High end and restrained (owner, 7 October 2026: "high end and elegant, not
# silly or goofy"). Built on the sprint-two keeps: Astrolabe, Little orrery
# (celestial and horological instruments), Poster deck and Type specimen
# (refined type), Glass stack (glass), Cantilever (one sculptural gesture).
# No wood or nostalgia props (PLAN §3, rule 5).


def ellipse(s, cx, cy, rx, ry, stroke, sw=0.6, op=1, rot=0):
    s.items.append(f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="none" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" transform="rotate({rot} {cx:.2f} {cy:.2f})"/>')
    s._ext(cx - rx, cy - rx, cx + rx, cy + rx)


def guilloche(s, cx, cy, r0, r1, color, n=60, op=0.35):
    """Engine-turned rosette: offset circles round the centre."""
    for k in range(n):
        a = 360 * k / n
        ox, oy = polar(0, 0, (r1 - r0) / 2, a)
        s.circ(cx + ox, cy + oy, (r0 + r1) / 2, "none", stroke=color, sw=0.35, op=op)


def hand(s, cx, cy, r, a, color, w=1.2, tail=6):
    x, y = polar(cx, cy, r, a); xt, yt = polar(cx, cy, tail, a + 180)
    s.line([(xt, yt), (x, y)], color, w)


def subdial(s, cx, cy, r, ground, ink, frac, hand_c):
    s.circ(cx, cy, r, ground, stroke=ink, sw=0.5)
    for k in range(12):
        x0, y0 = polar(cx, cy, r - 3, k * 30); x1, y1 = polar(cx, cy, r - 0.8, k * 30)
        s.line([(x0, y0), (x1, y1)], ink, 0.6)
    hand(s, cx, cy, r - 4, frac * 360, hand_c, 1.0, 2)
    s.circ(cx, cy, 1.4, hand_c)


# ---- Turntable
@concept("complication", "Turntable", "Complication", "The record as the main dial of a grand complication.",
         "At a track change the track subdial's blued hand steps on; the reserve arc empties as the side runs down.",
         "An engine-turned silver plinth with applied indices; subdials for track and elapsed time, a power-reserve arc for time left on the side; the record is the dial's centre.",
         "Astrolabe · Little orrery · the Swiss railway clock · your camera's engraved rings", sprint=3, builds="Astrolabe, Little orrery")
def _(s):
    s.rect(-200, -200, 440, 400, "#d9d9d6", r=16)
    guilloche(s, 0, 0, 160, 196, "#9a9a96", 90)
    s.vinyl(0, 0)
    subdial(s, 196, -110, 26, "#e6e6e2", "#3a3a3a", 2 / 12, "#2a3fa0")
    subdial(s, 196, 110, 26, "#e6e6e2", "#3a3a3a", 0.42, "#2a3fa0")
    s.arc(196, 0, 34, 200, 340, "#3a3a3a", 0.6)
    s.arc(196, 0, 34, 200, 290, "#2a3fa0", 2.2)
    s.text(196, 4, "RESERVE", 5, "#3a3a3a", "middle", mono=True)
    s.arm(150, -170, 60, 92, "#cfd0d2", base_c="#bfbfbc")


@concept("travertine", "Turntable", "Travertine", "A single block of stone, a bronze platter, one arm.",
         "Raking light grazes the stone's pores and the turning bronze; nothing else moves.",
         "A monolithic honed travertine plinth; a solid bronze platter; the cantilevered arm grows from a bronze post set into the stone. No screen on the object: the screen modes live beside it.",
         "Cantilever · Pedestal · Brionvega and Rams restraint · raking lighting study", sprint=3, builds="Cantilever")
def _(s):
    s.rect(-210, -190, 430, 380, "#d8cbb4", r=4)
    for k in range(140):
        x, y = -200 + (k * 97) % 410, -180 + (k * 53) % 360
        s.rect(x, y, 6 + k % 9, 1.2, "#bba98a", r=0.6, op=0.6)
    s.circ(0, 0, 156, "#8a6a3e")
    s.vinyl(0, 0)
    s.circ(170, -150, 16, "#8a6a3e")
    s.line([(170, -150), (100, -10), (62, 88)], "#8a6a3e", 3.4)
    s.rect(52, 82, 20, 12, "#3a2a1a", r=2, rot=(60, 62, 88))


@concept("imprint", "Turntable", "Imprint", "The title blind-debossed into a white plinth.",
         "At a track change the raking light slides across and the new title appears in relief, as if pressed into the plinth.",
         "Uncoated white plinth with the album set large and blind (no ink): it is legible only by light and shadow. The record is the composition's one dark form.",
         "Poster deck · Type specimen · the blind emboss of the premium edition · raking light", sprint=3, builds="Poster deck, Type specimen")
def _(s):
    s.rect(-200, -220, 420, 520, "#f1efea")
    s.vinyl(10, -40)
    s.text(-184, 190, "SIGNAL", 54, "#e2dfd8", weight=800)
    s.text(-182.6, 191.4, "SIGNAL", 54, "#ffffff", weight=800)
    s.text(-184, 240, "DECAY", 54, "#e2dfd8", weight=800)
    s.text(-182.6, 241.4, "DECAY", 54, "#ffffff", weight=800)
    s.text(204, 276, "03 / 12", 10, "#b9b5ac", "end", mono=True)
    s.line([(170, -190), (70, 60)], "#9a968e", 2.4)
    s.circ(170, -190, 10, "#d8d5ce")


@concept("glassdeck", "Turntable", "Glass deck", "The record beneath panes of low-iron glass.",
         "A pane slides a hand's width at a track change, revealing the label, and settles back.",
         "Three thick, polished-edge panes hover over the platter on steel standoffs, each etched with one screen mode; their green edges are the only colour.",
         "Glass stack · tinted glass · Nothing plate", sprint=3, builds="Glass stack")
def _(s):
    s.rect(-200, -190, 460, 380, "#ececea", r=10)
    s.vinyl(0, 0)
    for (x, y, w, h) in ((-120, -170, 240, 90), (40, -40, 200, 120), (-160, 100, 220, 70)):
        s.rect(x, y, w, h, "#ffffff", r=4, op=0.42, stroke="#7fbfa6", sw=1.6)
        for cx, cy in ((x + 8, y + 8), (x + w - 8, y + 8), (x + 8, y + h - 8), (x + w - 8, y + h - 8)):
            s.circ(cx, cy, 2.4, "#9a9da2")
    s.text(-108, -146, "TELEMETRY", 14, "#1a1a1a", weight=600)
    s.text(-108, -130, "03  SIGNAL DECAY  1:52", 7, "#3a3a3a", mono=True)
    s.arm(200, -160, 64, 92, "#cfd0d2", base_c="#b9bbbe")


@concept("meridian", "Turntable", "Meridian", "One brass line through black granite, and the arm runs along it.",
         "The linear arm travels the inlaid meridian inward across the side, at the pace of the music.",
         "A polished black granite slab with a single fine brass line inlaid through the spindle; the linear-tracking arm rides exactly on that line. One line, one movement.",
         "Astrolabe's meridian · Crater's linear arm · 2001 black", sprint=3, builds="Astrolabe, Cantilever")
def _(s):
    s.rect(-230, -190, 460, 380, "#0e0e10", r=4)
    s.line([(-230, 0), (230, 0)], "#c9a35a", 1.0)
    s.vinyl(0, 0)
    s.line([(-230, 0), (230, 0)], "#c9a35a", 0.6, op=0.6)
    s.rect(96, -9, 40, 18, "#c9a35a", r=2)
    s.glow(-80, -90, 70, "#ffffff", 0.06)


# ---- MiniDisc
@concept("planisphere", "MiniDisc", "Planisphere", "A star wheel in deep enamel around the cartridge.",
         "The wheel turns once per album; the current track's star crosses the gold horizon window.",
         "A rotating planisphere of deep blue enamel with gold stars at each track's position; the cartridge sits at the pole under glass.",
         "Astrolabe · Little orrery · your deco objects' enamel and gold", sprint=3, builds="Astrolabe, Little orrery")
def _(s):
    s.circ(0, 0, 130, "#13205a")
    for k in range(4):
        s.circ(0, 0, 60 + k * 18, "none", stroke="#c9a35a", sw=0.3, op=0.5)
    for i, a in enumerate(ticks_by_track()):
        x, y = polar(0, 0, 104, a + 60)
        s.circ(x, y, 2.6 if i == 2 else 1.6, "#f2d48a")
    s.arc(0, 0, 118, -50, 50, "#c9a35a", 1.2)
    s.md(-36, -34, "#b9c2cc")
    s.circ(0, 0, 130, "none", stroke="#c9a35a", sw=2)


@concept("sheet", "MiniDisc", "Specimen sheet", "The cartridge set like the plate in a fine book.",
         "At a track change the bold weight moves down one line in the track list.",
         "A cream two-ink page: the cartridge as the plate, the album set in a strict grid beside it, the current track in bold, a hairline rule between.",
         "Type specimen · Poster deck · Rams typography", sprint=3, builds="Type specimen, Poster deck")
def _(s):
    s.rect(-110, -100, 300, 210, "#f3efe6")
    s.md(-90, -60, "#c9ccd1")
    s.line([(0, -70), (0, 80)], "#b4ab98", 0.5)
    s.text(12, -58, "TELEMETRY", 13, "#1a1a1a", weight=700)
    s.text(12, -46, "The Lunar Choir · 2026", 6, "#6a6458", weight=400)
    for i, t in enumerate(("Orbit of the Quiet Moon", "Lagonda Nights", "Signal Decay", "Low Earth", "Carrier Wave", "Phosphor", "Ground Station")):
        s.text(12, -28 + i * 11, f"{i + 1:02d}  {t}", 6, "#1a1a1a" if i == 2 else "#8a8478", weight=700 if i == 2 else 400, mono=False)
    s.text(-90, 22, "Plate III", 5, "#8a8478", weight=400)


@concept("floatmd", "MiniDisc", "Float glass", "The cartridge held between two thick plates of glass.",
         "The disc turns in the cartridge, suspended in clear glass; the screen modes are etched into the upper plate.",
         "Two low-iron glass plates, 10 mm each, with polished green edges and four steel standoffs; nothing else touches the cartridge.",
         "Glass stack · tinted glass · Cantilever's restraint", sprint=3, builds="Glass stack")
def _(s):
    s.rect(-130, -100, 260, 200, "#e9eceb", r=4)
    s.rect(-96, -76, 192, 152, "#ffffff", r=3, op=0.5, stroke="#7fbfa6", sw=2.2)
    s.md(-60, -34, "#c9ccd1")
    for cx, cy in ((-84, -64), (84, -64), (-84, 64), (84, 64)):
        s.circ(cx, cy, 4, "#9a9da2", stroke="#6a6d72", sw=0.6)
    s.text(22, -20, "TELEMETRY", 7, "#3a3a3a", weight=600)
    s.text(22, -11, "03 · 1:52", 5, "#6a6a6a", mono=True)


@concept("fold", "MiniDisc", "Fold", "One sheet of aluminium, one bend, holding the cartridge.",
         "The cartridge slides into the fold and the sheet's edge lights a single line of type.",
         "A single bead-blasted anodised sheet folded once to cradle the cartridge, the fold's edge carrying a hairline screen; Rams-like economy.",
         "Cantilever · Rams and Braun · the titanium material study", sprint=3, builds="Cantilever")
def _(s):
    s.rect(-120, -90, 240, 180, "#e6e5e1")
    s.rect(-90, -60, 180, 120, "#9fa3a8", r=2)
    s.rect(-90, -60, 180, 34, "#b8bbbf", r=2)
    s.md(-36, -40, "#c9ccd1")
    s.rect(-80, 40, 160, 4, "#0c0c0d", r=2)
    s.text(-78, 50, "TELEMETRY · 03 SIGNAL DECAY", 4.5, "#3a3a3a", mono=True)


@concept("enamel", "MiniDisc", "Enamel", "A grand feu enamel dial with the cartridge as its centre.",
         "A small seconds subdial turns quietly; applied gold indices mark the album's tracks round the window.",
         "Deep enamel in the album's colour, applied gold indices (one per track), a small seconds and a date window for the track number.",
         "Little orrery · Astrolabe · watchmaking", sprint=3, builds="Little orrery, Astrolabe")
def _(s):
    s.rect(-110, -110, 220, 220, "#0d2a24", r=110)
    for a in ticks_by_track():
        x, y = polar(0, 0, 92, a)
        s.rect(x - 1.5, y - 7, 3, 14, "#d9b36a", r=0.6, rot=(a, x, y))
    s.md(-36, -34, "#b9c2cc")
    subdial(s, 0, 68, 14, "#0a221d", "#d9b36a", 0.62, "#d9b36a")
    s.rect(54, -6, 18, 12, "#f3efe6", r=1)
    s.text(63, 3, "03", 7, "#1a1a1a", "middle", mono=True)


# ---- CD
@concept("armillary", "CD", "Armillary", "The disc inside fine rings of an armillary sphere.",
         "As the album plays the rings rotate slowly at different rates, so their crossings drift across the disc.",
         "Seen from above, hairline brass rings become nested ellipses round the disc; one ring is the album, one the track, one the side.",
         "Little orrery · Astrolabe · brass", sprint=3, builds="Little orrery, Astrolabe")
def _(s):
    s.rect(-140, -130, 280, 260, "#0f1116", r=6)
    s.cd(0, 0)
    for rx, ry, rot in ((96, 96, 0), (100, 44, 20), (100, 64, -35), (98, 30, 70)):
        ellipse(s, 0, 0, rx, ry, "#c9a35a", 1.0, 0.9, rot)
    s.circ(0, -96, 3, "#e6c27a")


@concept("floatcd", "CD", "Float glass", "The disc turning between two plates of glass.",
         "The disc seems to hang in clear space; its rainbow slides across the glass edges.",
         "Two thick low-iron plates on steel standoffs; the disc clamps to a slim steel hub through the lower plate; one etched line of type.",
         "Glass stack · tinted glass · Prism reader", sprint=3, builds="Glass stack")
def _(s):
    s.rect(-130, -120, 260, 240, "#ececea", r=4)
    s.rect(-96, -96, 192, 192, "#ffffff", r=3, op=0.5, stroke="#7fbfa6", sw=2.2)
    s.cd(0, -6)
    for cx, cy in ((-84, -84), (84, -84), (-84, 84), (84, 84)):
        s.circ(cx, cy, 4, "#9a9da2", stroke="#6a6d72", sw=0.6)
    s.text(0, 82, "TELEMETRY  ·  03  SIGNAL DECAY", 5, "#3a3a3a", "middle", mono=True)


@concept("gimbal", "CD", "Gimbal", "One polished ring holds the disc in the air.",
         "The ring tilts a few degrees as the disc spins up and settles level when it plays.",
         "A single mirror-polished steel ring on one slender arm, the disc held at its centre by a fine clamp, like a gyroscope at rest.",
         "Cantilever · Pedestal · Little orrery", sprint=3, builds="Cantilever")
def _(s):
    s.rect(-140, -140, 300, 280, "#e8e6e1")
    s.circ(0, 0, 74, "none", stroke="#b9bbbe", sw=6)
    s.circ(0, 0, 74, "none", stroke="#ffffff", sw=1.4, op=0.8)
    s.cd(0, 0)
    s.line([(52, 52), (130, 120)], "#b9bbbe", 4)
    s.circ(130, 120, 14, "#9a9da2")


@concept("colophon", "CD", "Colophon", "The disc is the full stop of the album's colophon.",
         "When a track begins its credits are set as a paragraph; the turning disc ends the last sentence.",
         "A cream sheet of fine type: the credits of the current track, the disc as the final point, a hairline and the catalogue number below.",
         "Type specimen · Poster deck · liner notes", sprint=3, builds="Type specimen")
def _(s):
    s.rect(-160, -120, 360, 250, "#f3efe6")
    lines = ["Signal Decay. Written and produced by", "The Lunar Choir. Recorded at Ground", "Station, Lisbon. Mastered for the", "long exposure"]
    for i, t in enumerate(lines):
        s.text(-140, -80 + i * 22, t, 15, "#1a1a1a", weight=400)
    s.cd(80, -14 + 3 * 22 - 4)
    s.line([(-140, 96), (180, 96)], "#b4ab98", 0.5)
    s.text(-140, 110, "LS-01  ·  TRACK 03 OF 12", 6, "#8a8478", mono=True)


@concept("moonrise", "CD", "Moonrise", "The disc rises across a black lacquer field like the moon.",
         "Over the album the disc travels one slow arc from horizon to horizon above a fine gold line.",
         "A black lacquer panel, a single gold horizon line, the disc on a hidden carriage following an arc set by the album's length.",
         "Little orrery · Astrolabe · 2001", sprint=3, builds="Little orrery, Astrolabe")
def _(s):
    s.rect(-240, -130, 480, 260, "#08080a", r=4)
    s.arc(0, 140, 200, -80, 80, "#c9a35a", 0.4, 0.5)
    s.line([(-230, 100), (230, 100)], "#c9a35a", 0.8)
    s.cd(-70, -14)
    for k in range(6):
        s.circ(-200 + k * 80, -100 + (k * 37) % 50, 0.8, "#e6e6e6", op=0.6)


# ---- Cassette
@concept("movement", "Cassette", "Movement", "The cassette shown as a fine watch movement.",
         "The hubs turn like a balance and gear train under polished bridges; ruby jewels sit at their axes.",
         "Bridges with Côtes de Genève striping span the cassette, openings over the hubs, ruby jewels, blued screws; the tape path is the gear train.",
         "Little orrery · Astrolabe · watchmaking · Rangefinder's finishing", sprint=3, builds="Little orrery, Astrolabe")
def _(s):
    s.rect(-90, -70, 180, 140, "#cfd0d2", r=8)
    for k in range(8):
        s.rect(-90, -70 + k * 17.5, 180, 9, "#e2e3e5", op=0.8)
    s.cass(-50.2, -31.9, "#d9dadc")
    for hx in (-21.25, 21.25):
        s.circ(hx, 1.6, 11, "none", stroke="#9a9da2", sw=3)
        s.circ(hx, 1.6, 2.2, "#b0102a")
    for x, y in ((-80, -60), (80, -60), (-80, 60), (80, 60)):
        s.circ(x, y, 3, "#2a3fa0")


@concept("ceramic", "Cassette", "Ceramic", "White ceramic, a glass lens, nothing else.",
         "Through the lens the hubs turn quietly in anodised caps, the only colour in the object.",
         "A matte white ceramic body, a domed glass lens over the cassette, anodised hub caps in the album's colour, one hairline of type.",
         "Glass stack · the ceramic material study · Rams", sprint=3, builds="Glass stack, Cantilever")
def _(s):
    s.rect(-90, -70, 180, 150, "#f2f1ee", r=22)
    s.rect(-60, -40, 120.4, 84, "#ffffff", r=14, op=0.6, stroke="#d9d8d4", sw=1)
    s.cass(-50.2, -31.9, "#ececea")
    for hx in (-21.25, 21.25):
        s.circ(hx, 1.6, 6, "#c2502a")
    s.text(0, 64, "TELEMETRY", 5, "#8a8a86", "middle", mono=True)


@concept("binary", "Cassette", "Binary", "The two hubs as a binary star.",
         "Hairline orbits round each hub widen and narrow as the tape moves from one to the other.",
         "Black lacquer with two engraved orbit systems centred on the hubs, their radii the tape packs; a fine brass bar is the tape between them.",
         "Little orrery · Astrolabe · 2001", sprint=3, builds="Little orrery")
def _(s):
    s.rect(-150, -100, 300, 200, "#0b0b0d", r=6)
    for hx, n in ((-60, 7), (60, 4)):
        for k in range(n):
            s.circ(hx, 0, 14 + k * 9, "none", stroke="#c9a35a", sw=0.4, op=0.7)
    s.line([(-60, 0), (60, 0)], "#c9a35a", 0.8)
    s.cass(-50.2, 40, "#1a1a1c")


@concept("spine", "Cassette", "Spine", "The cassette set inside its own spine, writ large.",
         "At a track change the spine's type re-sets around the cassette, which stays the composition's anchor.",
         "The J-card's spine scaled to a wall: the title set vertically in a strict grid; the cassette is one block of the layout.",
         "Type specimen · Poster deck · J-cards as album art", sprint=3, builds="Type specimen, Poster deck")
def _(s):
    s.rect(-120, -200, 240, 420, "#ece7dc")
    s.text(-60, 190, "TELEMETRY", 58, "#1a1a1a", weight=800, rot=-90)
    s.cass(-10, -150, "#e6e2d8")
    s.text(-10, -70, "THE LUNAR CHOIR", 7, "#1a1a1a", mono=True)
    s.text(-10, -58, "03  SIGNAL DECAY", 7, "#c2502a", mono=True)
    s.line([(-10, -50), (100, -50)], "#1a1a1a", 0.5)


# ---------------------------------------------------------------- the board
CSS = (".study svg.thumb{width:100%;aspect-ratio:4/3;border-radius:3px;display:block}"
       ".card .hook{margin:0;font-size:15.5px;font-weight:600;line-height:1.35}")


def card(c):
    s = S("#e9e8e4")
    c["draw"](s)
    li = f'<li><b>Hero moment:</b> {html.escape(c["hero"])}</li><li><b>The trick:</b> {html.escape(c["trick"])}</li>'
    return f'''      <div class="card study" data-sid="concept-{c["key"]}">
        {s.svg()}
        <h3>{html.escape(c["name"])} · {c["medium"]}</h3>
        <p class="hook">{html.escape(c["hook"])}</p>
        <ul>{li}</ul>
        <div class="meta">{f'<b>Builds on:</b> {html.escape(c["builds"])}<br>' if c["builds"] else ""}<b>Crosses:</b> {html.escape(c["crosses"])}</div>
        <div class="verdict"><button data-sv="keep" disabled>Keep</button><button data-sv="drop" disabled>Drop</button></div>
        <textarea class="study-note note-in" rows="1" placeholder="Your note" disabled></textarea>
      </div>
'''


SPRINTS = {
    3: ("studies-concepts", "Concepts · sprint three",
        "High end and restrained, built on your sprint-two keeps: celestial and horological instruments (Astrolabe, Little orrery), refined type (Poster deck, Type specimen), glass (Glass stack) and one sculptural gesture (Cantilever). The craft props and novelty mechanics you dropped are gone; no wood, per the plan."),
    2: ("studies-concepts-2", "Concepts · sprint two",
        "Built on your sprint-one keeps. They leaned toward crafted physical objects (brass, lacquer, lenses, a camera), layers and glass, queues you can see, type set like a poster, and mechanisms made big; the drops leaned toward light used as a clock, lab and car instruments, game handhelds and busy tech patterns. Each card names what it builds on."),
    1: ("studies-concepts-1", "Concepts · sprint one",
        "Ideas before models. Each card is a reader idea: the hook, its hero moment, the trick that makes it work, and the cards it crosses, with a flat top-down sketch (the TV's view) with the media at real size. Keep the ones worth building; a note on any card steers the next sprint. Only kept ideas go to 3D."),
}


def section():
    out = [START]
    for n in sorted(SPRINTS, reverse=True):
        sid, title, lede = SPRINTS[n]
        out.append(f'''  <section>
    <div class="sechead">
      <h2 id="{sid}">{title}</h2>
      <p>{html.escape(lede)}</p>
    </div>
''')
        for m in ("Turntable", "MiniDisc", "CD", "Cassette"):
            cs = [c for c in CONCEPTS if c["medium"] == m and c["sprint"] == n]
            if cs:
                out.append(f'    <h3 class="subhead mono">{m}</h3>\n    <div class="grid studies">\n')
                out += [card(c) for c in cs]
                out.append("    </div>\n")
        out.append("  </section>\n\n")
    out.append(END)
    return "".join(out)


if __name__ == "__main__":
    b = open(BOARD, encoding="utf-8").read()
    if START in b:
        b = b[:b.index(START)] + section() + b[b.index(END) + len(END):]
    else:
        anchor = '  <section>\n    <div class="sechead">\n      <h2 id="studies-readers">'
        assert b.count(anchor) == 1
        b = b.replace(anchor, section() + "\n\n" + anchor)
        b = b.replace('<a href="#studies-readers">Readers</a>', '<a href="#studies-concepts">Concepts</a><a href="#studies-readers">Readers</a>')
        b = b.replace("</style>", CSS + "\n</style>", 1)
    keys = [c["key"] for c in CONCEPTS]
    assert len(keys) == len(set(keys))
    open(BOARD, "w", encoding="utf-8").write(b)
    print(len(CONCEPTS), "concepts")
