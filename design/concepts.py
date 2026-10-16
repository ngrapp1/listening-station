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
    aspect = 4 / 3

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
        k = self.aspect
        if w / h < k:
            d = (h * k - w) / 2; x0 -= d; w = h * k
        else:
            d = (w / k - h) / 2; y0 -= d; h = w / k
        return (f'<svg class="thumb{" wide" if k > 1.5 else ""}" viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}" xmlns="http://www.w3.org/2000/svg" role="img">'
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


# ================================================================ sprint four
# Fewer ideas, thought through (owner, 7 October 2026: "meaningfully thought
# through, critically considered, and refined"). Each concept synthesises the
# keeps of all three sprints for its medium, and is argued: why it works, how
# it reads from the chair, its motion in each state, where the screen modes
# live, editions, what changes per album, materials and light, and the risks
# with the test that would settle them. Two sketches show two states.
DEEP = {}


def deep(key, **kw):
    """Attach the full argument to a concept already registered."""
    def wrap(f):
        DEEP[key] = kw
        return f
    return wrap


def stylus(p, c, L, r):
    """Where an arm of effective length L from pivot p meets radius r."""
    dx, dy = c[0] - p[0], c[1] - p[1]; d = math.hypot(dx, dy)
    a = (L * L - r * r + d * d) / (2 * d); h = math.sqrt(max(0.0, L * L - a * a))
    mx, my = p[0] + a * dx / d, p[1] + a * dy / d
    pts = [(mx - h * dy / d, my + h * dx / d), (mx + h * dy / d, my - h * dx / d)]
    return max(pts, key=lambda q: q[0])


SIDE_A = TRACKS[:6]                              # Telemetry, side A (seconds)
GROOVE_R = (146.0, 60.0)                         # lead-in to lead-out, mm


def side_r(frac):
    return GROOVE_R[0] - (GROOVE_R[0] - GROOVE_R[1]) * frac


def side_bounds():
    tot, acc, out = sum(SIDE_A), 0, []
    for t in SIDE_A:
        out.append(acc / tot); acc += t
    return out + [1.0]


def callout(s, x, y, tx, ty, label, color="#5f5e5a"):
    s.line([(x, y), (tx, ty)], color, 0.5)
    s.circ(x, y, 1.4, color)
    s.text(tx + (3 if tx >= x else -3), ty + 2, label, 7, color, "start" if tx >= x else "end", weight=500, mono=True)


# ---- Turntable
@concept("grandcomp", "Turntable", "Grand complication", "A turntable built like a fine watch, where the tonearm is the retrograde hand.",
         "At the end of the side the arm lifts and flies back to rest in one eased stroke: a retrograde hand returning to zero.",
         "The tonearm sweeps an engraved scale of the side's tracks, like a retrograde hand; the subdials are the two VU meters; a power-reserve arc shows time left on the side.",
         "Complication · Astrolabe · Orrery · Meridian · the Swiss railway clock · Revox machining", sprint=4, builds="Complication, Astrolabe, Orrery, Meridian")
@deep("grandcomp",
      states=("Playing, track 3", "Side end: retrograde return"),
      thesis="The sprint-three Complication added watch dials to a turntable. This one makes the turntable itself the movement: the tonearm already sweeps an arc in time, so it becomes the watch's retrograde hand reading an engraved scale of the side's tracks, and its real return to rest at the end of a side is the retrograde fly-back. Nothing is a costume; every watch element is doing a turntable's job.",
      chair="From three metres the silhouette is a silver dial plate, a black record and one bright arm crossing a fine engraved arc. The track numbers on the arc are about 12 mm tall on the object, roughly 40 mm on the 50-inch screen: legible.",
      motion=[("Play", "Platter at a true 33⅓; the arm creeps inward with the groove, about 4 mm a minute."),
              ("Track change", "The arm's tip crosses the next engraved index. Nothing flashes; the track subdial's blued hand steps once."),
              ("Pause", "The arm lifts 3 mm (its shadow tightens); the platter coasts to rest with the label upright."),
              ("Side end", "Retrograde: the arm lifts and returns to rest over 1.4 s, eased; the A/B aperture turns to B.")],
      screens="Meters lives in the two subdials as true VU needles with 300 ms ballistics. The aperture at upper right is a window onto a rotating disc of modes: Now playing (title in fine type), Loudness (LUFS numerals), Spectrogram (a narrow strip). Scope stays in the full-screen mode.",
      editions="Basic: silver engine-turned plate, blued hands. Premium: salmon dial, rhodium hands. Gold: black onyx plate, applied gold indices, gold hands.",
      per_album="The engraved indices fall at the real radii of the side's track boundaries (groove radius from time), so every album engraves a different scale. Dial colour stays within the edition's three options; the label carries the cover.",
      materials="Engine-turned (guilloché) silver dial plate with a faint sunray; heat-blued steel hands; machined aluminium arm; one large soft key from upper left so the guilloché catches light.",
      risks=["Reads as a watch costume if indices and hands are decorative. Rule: every watch element must map to a turntable function (arm = hand, subdials = VU, reserve = side time).",
             "The guilloché moiré at 4K: render the pattern as geometry with a mip-aware normal map and check on the TV from the chair.",
             "Index crowding on albums with many short tracks: below 8 mm spacing, label only every other index."],
      test="Render the side-end retrograde and a track change in EEVEE at 4K; judge both from the chair: is the scale legible, and does the return feel like a watch or like a glitch?")
def _(s, st=0):
    P, C, L = (205.0, -170.0), (0.0, 0.0), 236.0
    s.rect(-200, -200, 460, 400, "#d6d6d2", r=14)
    guilloche(s, 0, 0, 158, 194, "#a2a29e", 110, 0.3)
    s.vinyl(0, 0)
    b = side_bounds()
    for i, f in enumerate(b):
        x, y = stylus(P, C, L, side_r(f))
        a = math.degrees(math.atan2(y - P[1], x - P[0]))
        x0, y0 = P[0] + (L + 12) * math.cos(math.radians(a)), P[1] + (L + 12) * math.sin(math.radians(a))
        x1, y1 = P[0] + (L + 20) * math.cos(math.radians(a)), P[1] + (L + 20) * math.sin(math.radians(a))
        s.line([(x0, y0), (x1, y1)], "#2a2a2a", 0.9)
        if i < len(SIDE_A):
            xm, ym = P[0] + (L + 28) * math.cos(math.radians(a + 2.5)), P[1] + (L + 28) * math.sin(math.radians(a + 2.5))
            s.text(xm, ym + 2.5, str(i + 1), 7, "#2a2a2a", "middle", weight=500)
    a0 = math.degrees(math.atan2(stylus(P, C, L, side_r(0))[1] - P[1], stylus(P, C, L, side_r(0))[0] - P[0]))
    a1 = math.degrees(math.atan2(stylus(P, C, L, side_r(1))[1] - P[1], stylus(P, C, L, side_r(1))[0] - P[0]))
    pts = [(P[0] + (L + 12) * math.cos(math.radians(a0 + (a1 - a0) * k / 40)), P[1] + (L + 12) * math.sin(math.radians(a0 + (a1 - a0) * k / 40))) for k in range(41)]
    s.line(pts, "#2a2a2a", 0.6)
    frac = (b[2] + b[3]) / 2 if st == 0 else None
    if frac is not None:
        x, y = stylus(P, C, L, side_r(frac)); s.arm(P[0], P[1], x, y, "#e2e3e6", base_c="#b9b9b5")
    else:
        s.arm(P[0], P[1], 228, 40, "#e2e3e6", base_c="#b9b9b5")
    for k, (cy0, lv) in enumerate(((60, 0.55), (140, 0.48))):
        s.circ(214, cy0, 28, "#ecebe6", stroke="#3a3a3a", sw=0.6)
        s.arc(214, cy0 + 6, 22, -50, 50, "#3a3a3a", 0.5)
        s.arc(214, cy0 + 6, 22, 25, 50, "#b0201a", 1.2)
        ang = -50 + 100 * (lv if st == 0 else 0.0)
        x, y = polar(214, cy0 + 6, 22, ang); s.line([(214, cy0 + 6), (x, y)], "#1a1a1a", 0.8)
        s.text(214, cy0 + 16, "L" if k == 0 else "R", 5, "#3a3a3a", "middle", mono=True)
    s.rect(196, -110, 36, 16, "#1a1a1a", r=2)
    s.text(214, -99, "A" if st == 0 else "B", 9, "#f2f2ee", "middle", weight=600)
    s.arc(150, 150, 30, 200, 340, "#3a3a3a", 0.5)
    s.arc(150, 150, 30, 200, 200 + 140 * (0.55 if st == 0 else 0.01), "#2a3fa0", 2.2)
    callout(s, 150, 120, 120, 190, "reserve", "#5f5e5a")


@concept("meridianii", "Turntable", "Meridian", "One graduated brass line through polished stone; the arm travels it.",
         "Over twenty minutes the brass carriage creeps from the lead-in mark to the last index: the only movement besides the record.",
         "A linear-tracking arm rides a brass rail inlaid flush in the stone; the rail is graduated with the side's track boundaries at their true radii, and the current track's marks are filled with a faint luminous fill.",
         "Meridian · Astrolabe · Complication · the vertical turntable's linear arm · 2001", sprint=4, builds="Meridian, Astrolabe, Complication")
@deep("meridianii",
      states=("Early in the side", "Late in the side"),
      thesis="Meridian was kept for its restraint: one line, one movement. Its risk was emptiness on a 50-inch screen. The refinement gives the line a job: it is a scale, graduated at the real radii where each track begins, so reading the carriage against it tells you where you are in the side. The stone and its reflection of one strip light fill the frame with material, not elements (design rule 2).",
      chair="A black field, a black record, one warm line across both. The carriage (40 mm brass) is about 140 mm on screen. The graduations are fine; legibility comes from the filled marks of the current track.",
      motion=[("Play", "Carriage advances along the rail with the groove; nothing else moves but the platter."),
              ("Track change", "The carriage crosses a graduation; the luminous fill moves to the next track's marks over 2 s."),
              ("Pause", "The carriage lifts 2 mm; its reflection in the stone separates from it."),
              ("Side end", "The carriage glides back along the rail to the outer mark.")],
      screens="A flush black-glass strip continues the rail beyond the plinth's right edge; Now playing in brass-coloured type sits in it. The other modes take over the same strip as a single line (Loudness as numerals, Meters as two bars) or go full-screen.",
      editions="Basic: Nero Marquina black stone, brass. Premium: Verde Guatemala green stone, brass. Gold: black granite, gold-plated rail and carriage.",
      per_album="Graduations at the album's real track-boundary radii; side A or B decides which set is engraved. The luminous fill takes the cover's dominant warm colour.",
      materials="Polished stone with a long showroom-strip reflection; brushed brass rail flush to 0.1 mm; the record's sheen. Light: one strip from above-left, mirrored in the stone.",
      risks=["Too empty on the screen: the stone must carry it. Test the strip reflection and the stone's veining at 4K; if bare, widen the plinth so the record sits left of centre with the strip screen at right.",
             "A linear arm over the full diameter reads as a ruler. Keep the rail flush and the carriage small; the line is engraved, not a bar.",
             "Luminous fill can look like a UI highlight: keep it below 15% of the brass's brightness."],
      test="One EEVEE clip of a full side compressed to 20 s, plus one still at 4K judged from the chair for emptiness.")
def _(s, st=0):
    s.rect(-240, -190, 520, 380, "#0d0d0f", r=4)
    s.poly([(-240, -120), (-140, -190), (-90, -190), (-190, -120)], "#ffffff", op=0.05)
    s.line([(-240, 0), (240, 0)], "#c9a35a", 1.0)
    s.vinyl(0, 0)
    s.line([(-240, 0), (240, 0)], "#c9a35a", 0.6, op=0.65)
    b = side_bounds()
    for i, f in enumerate(b):
        r = side_r(f)
        cur = i in (2, 3)
        for sx in (1, -1):
            s.line([(sx * r, -5), (sx * r, 5)], "#e8c97a" if cur else "#c9a35a", 1.0 if cur else 0.6)
    r = side_r((b[2] + b[3]) / 2 if st == 0 else 0.92)
    s.rect(r - 10, -9, 40, 18, "#c9a35a", r=2)
    s.rect(240, -12, 60, 24, "#050506", r=2)
    s.text(246, 3, "03 SIGNAL DECAY", 5, "#c9a35a", mono=True)


@concept("posterii", "Turntable", "Broadside", "The plinth is a reflective display set like a Swiss poster.",
         "At a track change the plinth re-sets in a slow e-paper wipe; the record stays the composition's circle.",
         "The whole plinth top is a matte reflective display (the kept reflective LCD), so the poster can honestly change: each track and each screen mode is a typographic layout in two inks drawn from the cover.",
         "Poster deck · Type specimen · Colophon · Spine · reflective LCD (kept) · Rams", sprint=4, builds="Poster deck, Type specimen, Colophon")
@deep("posterii",
      states=("Now playing layout", "Loudness layout"),
      thesis="You kept every typographic idea (Poster, Poster deck, Type specimen, Colophon, Spine) and dropped the deboss that could not change. The tension was honesty: printed type cannot re-set. A reflective display solves it without glow: it looks like paper in room light, refreshes slowly like e-paper, and makes every screen mode a poster. The record, the arm and the type are the only elements.",
      chair="Large type: the title at about 60 mm cap height on the object, roughly 200 mm on screen. Two inks only. The record is the one dark circle.",
      motion=[("Play", "Static type; the record turns. Elapsed time updates once a second in a small mono figure."),
              ("Track change", "A slow vertical wipe (1.2 s) re-sets the layout, like e-paper refreshing."),
              ("Pause", "The type stays; the record stops with the label upright; the time figure dims."),
              ("Mode change", "Same wipe; the layout becomes that mode's poster.")],
      screens="All five modes are layouts: Now playing (title, artist, track), Meters (two large needles drawn as rules), Scope (a single line figure), Spectrogram (the track as a band of bars across the plinth), Loudness (huge LUFS numerals).",
      editions="Basic: black on paper white. Premium: two inks from the cover. Gold: black on warm grey with the title in metallic ink.",
      per_album="Two inks from the cover's palette, contrast-checked; the grid stays fixed so albums differ by colour and words, never by layout chaos.",
      materials="Reflective display with a paper-like matte; machined aluminium arm; a thin aluminium frame. Light: room light only; no backlight.",
      risks=["A display plinth can read as a tablet. Keep it matte, unbacklit, with a visible paper grain and a 3 mm aluminium frame.",
             "Long titles: a fixed type ramp with three sizes and a hyphenation rule, tested on the ten longest titles in your library.",
             "Refresh wipes on every track can feel busy; limit to track changes and mode changes."],
      test="Set the layout for twenty real album titles from your library as flat posters (no 3D) and judge the system before modelling.")
def _(s, st=0):
    s.rect(-200, -220, 420, 520, "#e9e7df")
    ink, acc = "#151515", "#d8402a"
    s.vinyl(10, -40)
    s.line([(170, -190), (70, 60)], "#9a9a9a", 3)
    s.circ(170, -190, 12, "#9a9a9a")
    if st == 0:
        s.text(-184, 182, "SIGNAL", 50, ink, weight=800); s.text(-184, 230, "DECAY", 50, acc, weight=800)
        s.text(-184, 262, "THE LUNAR CHOIR — TELEMETRY", 9, ink, mono=True)
        s.text(204, 262, "03 / 12   1:52", 9, ink, "end", mono=True)
    else:
        s.text(-184, 236, "−14.2", 96, ink, weight=800)
        s.text(196, 236, "LUFS", 14, acc, "end", weight=700, mono=True)
        s.text(-184, 266, "INTEGRATED · RANGE 6.1 LU · PEAK −1.0 dBTP", 8, ink, mono=True)
    s.rect(-184, 276, 388, 1.2, ink)


# ---- MiniDisc
@concept("foldii", "MiniDisc", "Fold", "One sheet of anodised aluminium, folded once over the cartridge.",
         "The cartridge slides under the upper leaf, the shutter opens beneath a round window, and the fold's hairline display lights its twelve segments.",
         "The upper leaf has one round window over the disc; the fold's edge carries a hairline display that is the album's ledger (one segment per track) and its frame counter.",
         "Fold · Rangefinder · Ledger · Glass stack · Rams and Braun", sprint=4, builds="Fold, Rangefinder, Ledger")
@deep("foldii",
      states=("Playing, track 3", "Inserting"),
      thesis="Fold was the one MiniDisc idea kept for restraint; Rangefinder and Ledger were kept for counting. The refinement merges them: the fold is the only form, its edge the only display, and that display counts the album out like a frame counter. Seen from above, the fold reads as a change of finish (bead-blasted lower leaf, brushed upper leaf) and one bright edge.",
      chair="Two greys and one line of light. The round window (44 mm) shows the turning disc and its pressed band; the hairline is 3 mm, about 10 mm on screen, enough for twelve segments.",
      motion=[("Insert", "The cartridge slides in under the leaf, insert end first; the shutter opens; the disc spins up under the window."),
              ("Play", "Disc turns; the current segment of the hairline fills slowly over the track."),
              ("Track change", "The next segment begins to fill; the track number at the end of the line changes."),
              ("Pause", "The hairline dims to 30%; the disc stops with its print upright in the window.")],
      screens="The hairline carries the ledger and track number. The other modes appear on the hairline as a single line (Loudness as a bar, Meters as two short bars) or full-screen.",
      editions="Basic: natural anodised aluminium. Premium: graphite anodised. Gold: champagne anodised with the window ring polished.",
      per_album="Segment lengths proportional to track lengths; the cartridge's own edition and colour come from the MiniDisc editions.",
      materials="Bead-blasted lower leaf, brushed upper leaf, a sharp radius at the fold catching a highlight; the window ring diamond-cut. Light: a broad soft key raking along the fold.",
      risks=["A fold is hard to read in plan. Test the two-finish contrast and the fold highlight at 4K; if weak, add a 0.5 mm shadow line where the leaf lifts.",
             "The window hides the label: deliberate, the disc is the art here; check that the pressed band reads in the 44 mm window.",
             "Minimal can mean empty: show it large, the cartridge at about a third of the screen."],
      test="Model just the fold and window in Blender (an hour), render top-down at 4K under two lights, and judge legibility of the fold and hairline.")
def _(s, st=0):
    s.rect(-140, -110, 280, 220, "#e4e3df")
    s.rect(-110, -80, 220, 160, "#a9adb2", r=3)
    s.dots(-106, -76, 55, 40, 4, 0.5, "#9da1a6", op=0.6)
    if st == 0:
        s.md(-36, -10, "#c9ccd1")
    else:
        s.md(-36, 30, "#c9ccd1")
    s.rect(-110, -80, 220, 92, "#c3c6ca", r=3)
    for k in range(18):
        s.line([(-110, -76 + k * 5), (110, -76 + k * 5)], "#d4d7da", 0.4, op=0.7)
    cx = -36 + 33
    s.circ(cx, -30, 22, "#b9bcc0", stroke="#e8e9eb", sw=1.4)
    if st == 0:
        s.circ(cx, -30, 20.5, "#c9cbd0")
        s.circ(cx, -30, 17, "none", stroke="#ff6ad8", sw=6, op=0.3)
        s.circ(cx, -30, 5, "#8a8d92")
    s.rect(-110, 10, 220, 3, "#1a1a1a", r=1.5)
    tot, acc = sum(TRACKS), 0
    for i, t in enumerate(TRACKS):
        x0 = -104 + 190 * acc / tot; acc += t; x1 = -104 + 190 * acc / tot - 1.2
        on = 1 if (st == 0 and i < 2) else (0.5 if st == 0 and i == 2 else 0)
        if on:
            s.rect(x0, 10.6, (x1 - x0) * on, 1.8, "#f2f2ee", r=0.8)
    s.text(104, 13, "03" if st == 0 else "--", 4, "#f2f2ee", "end", mono=True)
    callout(s, 60, 11.5, 100, 50, "hairline ledger")


@concept("lensmd", "MiniDisc", "Pane", "Three panes of transparent display stacked over a ceramic plinth.",
         "At a mode change the panes trade places: the one with the new mode rises to the top; their shadows show the reorder.",
         "Each pane is a transparent display carrying one screen mode; their heights read from their shadows on the white ceramic, not from perspective.",
         "Glass stack (MiniDisc, cassette) · Ceramic · Float glass · tinted glass", sprint=4, builds="Glass stack, Ceramic")
@deep("lensmd",
      states=("Now playing on top", "Spectrogram on top"),
      thesis="Glass stack was kept twice; Float glass was dropped twice. The difference: the kept versions carried information, the dropped ones were just glass. So the panes earn their place as the screen modes themselves, and the critique of 'glassmorphism' is answered by making them real objects with thickness, green edges and shadows on a ceramic plinth, so depth reads in a top-down view through shadow alone.",
      chair="A white ceramic slab, a cartridge, three clear rectangles with green edges and soft shadows. The top pane's type is legible; the others recede.",
      motion=[("Play", "The cartridge's disc turns under the panes; the top pane's content updates."),
              ("Track change", "The Now playing pane's text cross-fades over 600 ms."),
              ("Mode change", "Panes reorder vertically over 900 ms; their shadows slide and sharpen or soften."),
              ("Pause", "All panes drop 2 mm (shadows tighten); content dims.")],
      screens="Three panes hold Now playing, Meters and Spectrogram; Loudness and Scope replace the lower panes when chosen.",
      editions="Basic: porcelain white plinth. Premium: celadon. Gold: black basalt with gold standoffs.",
      per_album="Pane tint takes a trace of the cover colour at the edges only.",
      materials="Glazed ceramic plinth; low-iron glass with polished green edges; brushed steel standoffs. Light: a high soft key so pane shadows fall short and soft.",
      risks=["Glass over the cartridge hides it: keep the panes over half the plinth, the cartridge uncovered.",
             "Shadows as the only depth cue may be too subtle at 4K; test three shadow softnesses.",
             "Transparent displays look like UI if the type is too bright: cap luminance and use the board's screen styles."],
      test="A three.js sketch (the remix bench's first job): three panes, real shadows, the app's lighting, judged on the TV.")
def _(s, st=0):
    s.rect(-140, -100, 300, 200, "#f2f1ee", r=14)
    s.md(-120, -34, "#c9ccd1")
    order = ([("np", -10, -76), ("me", 10, -20), ("sp", -4, 36)] if st == 0 else [("sp", -10, -76), ("np", 10, -20), ("me", -4, 36)])
    for k, (kind, x, y) in enumerate(reversed(order)):
        h = 3 - k
        s.rect(x + 6 * h, y + 6 * h, 130, 46, "#000", r=4, op=0.06 + 0.02 * h)
    for k, (kind, x, y) in enumerate(reversed(order)):
        s.rect(x, y, 130, 46, "#ffffff", r=4, op=0.45, stroke="#7fbfa6", sw=1.4)
        if kind == "np":
            s.text(x + 8, y + 16, "TELEMETRY", 9, "#1a1a1a", weight=600)
            s.text(x + 8, y + 28, "03 SIGNAL DECAY  1:52", 5, "#3a3a3a", mono=True)
        elif kind == "me":
            for j in range(2):
                s.rect(x + 8, y + 12 + j * 14, 80 - j * 12, 5, "#3a3a3a", r=1)
        else:
            for j in range(26):
                hh = 6 + 20 * abs(math.sin(j * 0.6))
                s.rect(x + 8 + j * 4.4, y + 40 - hh, 2.6, hh, "#d8553a", r=0.6)


# ---- CD
@concept("armillaryii", "CD", "Armillary", "The disc at the centre of a working armillary: three rings, three timescales.",
         "Over the album the outer ring's pointer completes one turn; at each track the inner ring steps to the next engraved name.",
         "A fixed horizon ring engraved with the track names; a meridian ring turning once per album; an inner ring turning once per track. The disc is the sun.",
         "Armillary · Little orrery · Astrolabe · Complication · brass", sprint=4, builds="Armillary, Little orrery, Astrolabe")
@deep("armillaryii",
      states=("Track 3", "Track 9"),
      thesis="The celestial ideas (Orrery, Astrolabe, Little orrery, Armillary) were kept across every sprint, but each was decoration around the disc. The refinement gives each ring one clock: album, track and side, so the instrument is read, not admired. The horizon ring is the album's map in engraved names, which is information the cover never shows.",
      chair="Thin brass ellipses round a bright disc. The horizon ring's names are small; the reading at a glance comes from the meridian pointer's position against them.",
      motion=[("Play", "Disc turns; the meridian ring turns at one revolution per album (about 50 minutes), imperceptibly."),
              ("Track change", "The inner ring rotates to the next name over 2 s, eased."),
              ("Pause", "Rings hold; the disc stops with its print upright."),
              ("Album end", "The meridian pointer reaches its start again; the rings settle.")],
      screens="Now playing is the horizon ring itself (names engraved, current one lit by a narrow warm light); other modes appear on a small elliptical brass-framed screen at the base.",
      editions="Basic: brushed steel rings. Premium: brass. Gold: gold plate with a black lacquer base.",
      per_album="Names engraved round the horizon at angles proportional to track lengths, so long tracks get wide arcs.",
      materials="Thin brass bands with engraved scales, a black lacquer base, the disc's real diffraction. Light: a single warm key so the brass glints and the rainbow appears.",
      risks=["Rings crossing the disc hide the cover print: keep rings outside r 62 mm in plan.",
             "Engraved names too small: at most twelve names; for longer albums, numbers.",
             "Three moving rings can feel busy: only the inner ring moves visibly, and only at track changes."],
      test="A flat animated sketch of the three rings over one album, compressed to 30 s, to judge whether the timescales read.")
def _(s, st=0):
    s.rect(-150, -140, 300, 280, "#0f1116", r=6)
    tot = sum(TRACKS)
    acc = 0
    for i, t in enumerate(TRACKS):
        a = 360 * acc / tot; acc += t
        x0, y0 = polar(0, 0, 112, a); x1, y1 = polar(0, 0, 120, a)
        s.line([(x0, y0), (x1, y1)], "#c9a35a", 0.8)
        xm, ym = polar(0, 0, 128, a + 360 * t / tot / 2)
        s.text(xm, ym + 2, f"{i + 1:02d}", 5, "#e6c27a" if i == (2 if st == 0 else 8) else "#8a7448", "middle", mono=True)
    s.circ(0, 0, 116, "none", stroke="#c9a35a", sw=1.2)
    s.cd(0, 0)
    pos = (sum(TRACKS[:2]) + 112) / tot if st == 0 else (sum(TRACKS[:8]) + 60) / tot
    ellipse(s, 0, 0, 96, 34, "#c9a35a", 1.0, 0.9, pos * 360)
    ellipse(s, 0, 0, 84, 60, "#c9a35a", 0.8, 0.8, (2 if st == 0 else 8) * 30 + 20)
    x, y = polar(0, 0, 108, pos * 360)
    s.circ(x, y, 3, "#f2d48a")


@concept("colophonii", "CD", "Colophon", "A page of credits on a reflective display; the disc is its end mark.",
         "When a track begins its credits are set as a paragraph, and the spinning disc closes it like the end mark of a magazine article.",
         "The disc stands for the end mark (■) of the text, not a full stop at text size; credits come from MusicBrainz; when there are none, the page sets a plainer colophon from what Windows reports.",
         "Colophon · Type specimen · Poster deck · Spine · Jewel case · reflective LCD (kept)", sprint=4, builds="Colophon, Type specimen, Jewel case")
@deep("colophonii",
      states=("With credits (MusicBrainz)", "Without credits (fallback)"),
      thesis="Colophon was the wittiest keep, but the sketch quietly cheated: a 120 mm disc cannot be a full stop in readable text. As an end mark (the square that closes a magazine article) it is typographically correct at any size. The other honest question is data: Windows reports title, artist, album and track number, not credits. Credits need MusicBrainz, which the plan already uses for the artist's hometown; when it has none, the page degrades to a colophon set from what we do know.",
      chair="A cream page, type at about 14 mm x-height on the object (around 45 mm on screen), a bright disc at the end of the last line.",
      motion=[("Play", "Static page; the disc turns."),
              ("Track change", "The paragraph re-sets in a slow wipe; the disc slides to the new end position over 1.2 s."),
              ("Pause", "The disc stops with its print upright; the page stays."),
              ("No data", "Fallback colophon, same grid, never an empty page.")],
      screens="The page is the Now playing mode. Other modes take the page over as set type (Loudness figures in a table, a spectrogram as a printer's ornament band).",
      editions="Basic: white stock, black ink. Premium: cream stock, two inks. Gold: grey stock, title in metallic ink.",
      per_album="Credits per track from MusicBrainz; ink colour from the cover; catalogue number line.",
      materials="Reflective display with paper grain; a thin frame; the disc's diffraction against matte type. Light: room light only.",
      risks=["MusicBrainz coverage is uneven: test hit rates on your recent listening before committing.",
             "Line breaking must leave room for the disc on the last line: a layout rule (the disc takes the last 130 mm of the final line, or a new line).",
             "Slow wipes feel like e-paper; good, but limit to track changes."],
      test="Pull credits for 30 recent tracks from MusicBrainz and set them as flat pages, including the fallbacks.")
def _(s, st=0):
    s.rect(-170, -120, 380, 300, "#f3efe6")
    if st == 0:
        lines = ["Signal Decay. Written by M. Arroyo and", "the Lunar Choir. Produced by T. Okafor.", "Recorded at Ground Station, Lisbon;", "mastered for the long exposure"]
    else:
        lines = ["Signal Decay. Track three of twelve,", "from Telemetry, by The Lunar Choir,", "2026"]
    for i, t in enumerate(lines):
        s.text(-150, -80 + i * 22, t, 14, "#1a1a1a", weight=400)
    last_w = len(lines[-1]) * 7.2
    s.cd(max(-150 + last_w + 70, 40), -80 + (len(lines) - 1) * 22 + 58)   # the end mark, below the last line's end
    s.line([(-150, 150), (190, 150)], "#b4ab98", 0.5)
    s.text(-150, 162, "LS-01  ·  TRACK 03 OF 12" + ("  ·  CREDITS: MUSICBRAINZ" if st == 0 else "  ·  NO CREDITS FOUND"), 6, "#8a8478", mono=True)


# ---- Cassette
@concept("movementii", "Cassette", "Movement", "A cassette transport finished like a fine watch movement.",
         "The capstan flywheel turns steadily like a balance wheel while the two hubs drift apart in speed as the tape moves.",
         "Real deck parts with watchmaking finishes: a perlage main plate, Côtes de Genève bridges with openings over the hubs, ruby jewels at every pivot, and the capstan flywheel shown as the balance.",
         "Movement · Reel wheel · Reel-out · Complication · Revox", sprint=4, builds="Movement, Reel wheel, Reel-out")
@deep("movementii",
      states=("Start of side", "End of side"),
      thesis="Movement was kept because it is authentic: a cassette deck is a small machine, and fine watchmaking is the vocabulary of small machines made beautiful. The refinement removes invention: every visible part is a real transport part (hubs, capstan, pinch roller, flywheel, guides), and only the finish is horological. The flywheel is the hero: it turns at constant speed, like a balance, while the hubs change speed with the tape packs.",
      chair="A silver plate with fine stripes and circles, two dark hub openings, one large spoked flywheel, red jewel points. The flywheel's motion reads from across the room.",
      motion=[("Play", "Flywheel constant; hubs at v/r, the supply hub slowing and the take-up hub speeding as the packs change."),
              ("Track change", "No mechanical event; the small sapphire window updates the title."),
              ("Pause", "Pinch roller lifts 1 mm; flywheel coasts down over 3 s."),
              ("Side end", "Auto-reverse: the head carriage rotates 180° with a soft click; hubs reverse.")],
      screens="A sapphire window at the plate's edge shows Now playing; Meters as two subdials on a bridge; other modes full-screen.",
      editions="Basic: rhodium plate and bridges. Premium: ruthenium (dark grey) with gold engraving. Gold: rose-gold plating with blued screws.",
      per_album="Tape pack sizes follow the album's real length (the packs on cassette_model.py conserve area); the engraved bridge text carries title and artist.",
      materials="Perlage plate, Côtes de Genève bridges, ruby jewels, blued screws, polished bevels (anglage). Light: a small hard key so the bevels glint, plus a broad fill.",
      risks=["Busy surface: restrict to three finishes and symmetric bridges; no fake gears.",
             "Perlage and stripes moiré at 4K: geometry or normal maps tested on the TV.",
             "The cassette itself disappears under bridges: openings must show both hubs and the window."],
      test="Model the plate, two bridges and flywheel only; render the hub-speed difference over a compressed side.")
def _(s, st=0):
    s.rect(-110, -90, 220, 190, "#cfd0d2", r=10)
    for i in range(10):
        for j in range(8):
            s.circ(-100 + i * 22, -80 + j * 24, 9, "none", stroke="#e6e7e9", sw=0.5, op=0.7)
    s.cass(-50.2, -70, "#d9dadc")
    sup, take = (13.0, 6.0) if st == 0 else (6.0, 13.0)
    for hx, rr_ in ((-21.25, sup), (21.25, take)):
        s.circ(hx, -36.5, rr_, "#5a3a24", op=0.6)
        s.circ(hx, -36.5, 2.2, "#b0102a")
    s.poly([(-100, 0), (100, 0), (90, 18), (-90, 18)], "#e2e3e5")
    for k in range(4):
        s.line([(-96, 3 + k * 4), (96, 3 + k * 4)], "#cfd0d2", 1.2)
    s.circ(52, 58, 30, "none", stroke="#b9bbbe", sw=4)
    for k in range(6):
        x, y = polar(52, 58, 28, k * 60 + (0 if st == 0 else 22))
        s.line([(52, 58), (x, y)], "#b9bbbe", 2)
    s.circ(52, 58, 2.4, "#b0102a")
    s.circ(-52, 58, 6, "#9a9da2"); s.circ(-52, 58, 1.8, "#b0102a")
    for x, y in ((-100, -80), (100, -80), (-100, 90), (100, 90)):
        s.circ(x, y, 3, "#2a3fa0")
    s.rect(-90, 30, 70, 14, "#0c0c0e", r=2)
    s.text(-86, 40, "03 SIGNAL DECAY", 4.5, "#d9dadc", mono=True)
    callout(s, 52, 28, 96, 20, "flywheel")


@concept("lithophane", "Cassette", "Lithophane", "White porcelain that reveals the music when lit from within.",
         "The spectrogram glows through the thin porcelain beside the cassette, soft and warm, and fades when paused.",
         "Thin areas of the porcelain body are a lithophane: invisible in room light, they show the Spectrogram or Meters as soft light when the display behind them is on. The cassette sits under a domed glass lens.",
         "Ceramic · Spine · Glass stack · acrylic glow · your lighting studies", sprint=4, builds="Ceramic, Spine, Glass stack")
@deep("lithophane",
      states=("Playing: spectrogram glows", "Paused: plain porcelain"),
      thesis="Ceramic was kept for calm; Spine for type; Glass stack for information. A lithophane joins them honestly: porcelain thin enough to pass light is an old, real technique, and here it lets the screen modes exist without a screen. In room light the object is plain white ceramic with a lens and one line of fired type; when music plays, the music appears in the material.",
      chair="A white form, a lens, a soft warm glow to one side. The glow's shape (the spectrogram's bands) reads; its detail does not need to.",
      motion=[("Play", "Hubs turn under the lens; the glow follows the spectrogram with a slow 2 s smoothing (design rule 1)."),
              ("Track change", "The glow fades out over 1 s and back in for the new track."),
              ("Pause", "The glow fades to nothing; the object is just porcelain."),
              ("Mode change", "The lithophane area shows Meters as two soft vertical glows instead.")],
      screens="Spectrogram and Meters glow through the porcelain; Now playing is the fired spine type (title only, set large along the long side); Loudness and Scope go full-screen.",
      editions="Basic: porcelain white. Premium: celadon glaze. Gold: black basalt (unglazed) with the lens ring in gold; the glow passes through a thin porcelain inlay.",
      per_album="The fired spine type carries the title; the glow takes a warm tint from the cover.",
      materials="Porcelain with a satin glaze, a domed glass lens, anodised hub caps; light transmission through 2 mm porcelain. Light: soft room key; the glow is the only emissive.",
      risks=["A lithophane is low resolution by nature: design the modes for soft shapes, not detail.",
             "A glow on mini-LED blooms: keep peak low and the area large.",
             "Changing fired type is not physical: the spine type stays the album title, never per-track."],
      test="A Cycles test of light through 2 mm porcelain with a simple bar pattern behind, judged on the TV at night and in day light.")
def _(s, st=0):
    s.rect(-150, -80, 300, 160, "#f3f2ef", r=26)
    s.rect(-130, -50, 120.4, 84, "#ffffff", r=14, op=0.6, stroke="#d9d8d4", sw=1)
    s.cass(-120.2, -41.9, "#ececea")
    for hx in (-91.25, -48.75):
        s.circ(hx, -8.4, 6, "#c2502a")
    if st == 0:
        for j in range(22):
            hh = 14 + 46 * abs(math.sin(j * 0.45)) * math.exp(-j / 30)
            s.rect(14 + j * 5.6, 30 - hh, 4.2, hh, "#ffb46a", r=1.5, op=0.35)
        s.glow(70, 0, 70, "#ffb46a", 0.25)
    s.text(-130, 64, "TELEMETRY", 9, "#a9a8a4", weight=600)


@concept("loomii", "Cassette", "Signature", "The tape draws the album's signature through a ring of pins.",
         "Across the album the tape is led from pin to pin, one pin per track, so the finished figure is a signature unique to that album.",
         "Polished steel pins on a black anodised field, one per track at an angle set by the album's running time; a moving guide leads the tape to the next pin at each track change.",
         "Loom · Reel-out · Armillary · Spine", sprint=4, builds="Loom, Reel-out")
@deep("loomii",
      states=("Track 3", "Album complete"),
      thesis="Loom was kept, but as string art it risked craft. The refinement makes the figure mean something: each pin is a track at its true position in the album's time (like the Armillary's names), so the drawing is the album's shape, and two albums never draw the same figure. Black anodised field and polished pins keep it an instrument, not a craft.",
      chair="A black field, a ring of bright points, a fine brown line building a figure. By the end of the album the figure is complete and reads as a single mark.",
      motion=[("Play", "Hubs turn; the tape runs along the current chord."),
              ("Track change", "The guide carries the tape to the next pin over 3 s; a new chord appears."),
              ("Pause", "Tape stops; the figure holds."),
              ("Album end", "The last chord closes the figure; it stays until the next album.")],
      screens="Now playing in fine type round the pin ring (track names at their pins); other modes on a slim screen under the field.",
      editions="Basic: black anodised, steel pins. Premium: graphite with brass pins. Gold: black with gold pins and gold-tinted tape guide.",
      per_album="Pin angles from cumulative track times; the figure's chords join each pin to the pin of the track that follows by a fixed step, so the shape is the album's.",
      materials="Black anodised aluminium, polished steel pins, the tape's oxide brown. Light: a low raking key so pins throw small shadows.",
      risks=["Real tape cannot be routed arbitrarily: the figure is drawn by a guide on the field (a visual tape), which must be stated honestly in the model.",
             "Twelve chords can look like a doodle: fixed step rule, symmetric pin ring, hairline weight.",
             "Albums with three tracks give weak figures; minimum of six pins (sub-dividing long tracks)."],
      test="Generate the figure for twenty real albums as flat line drawings and judge whether they read as signatures.")
def _(s, st=0):
    s.rect(-170, -150, 340, 300, "#101012", r=6)
    tot, acc, pins = sum(TRACKS), 0, []
    for t in TRACKS:
        pins.append(polar(0, -10, 120, 360 * acc / tot)); acc += t
    n = 3 if st == 0 else len(pins)
    order = [(k * 5) % len(pins) for k in range(n + 1)]
    s.line([pins[i] for i in order], "#7a4a2a", 1.0)
    for i, (x, y) in enumerate(pins):
        s.circ(x, y, 3.2, "#d9dadc")
        xm, ym = polar(0, -10, 134, 360 * sum(TRACKS[:i]) / tot)
        s.text(xm, ym + 2, f"{i + 1:02d}", 5, "#8a8a8a", "middle", mono=True)
    s.cass(-50.2, 100, "#1c1c1e")


# ================================================================ modes, sprint one
# App architecture (owner, 8 October 2026): a Readers section, plus modes that
# show now-playing information and enhanced, less conventional modes. Same
# argued format as concept sprint four; sketches are full 16:9 screens
# (1600 x 900 units). Builds on the board's kept screen studies (Phosphor,
# Dot matrix, Reflective LCD, Liner, Album map, Plates, Grain, Complications)
# and kept lighting (window, kissa, night); avoids the dropped ones (VFD,
# Labelled tiles, Day cycle).


def screen(s, ground):
    s.aspect = 16 / 9
    s.rect(0, 0, 1600, 900, ground)


# ---- Now playing
@concept("m_label", "Now playing", "Label", "The record's centre label, as large as the screen allows.",
         "At a track change the label's track line re-sets; at an album change a new label is pressed into place.",
         "The whole screen is a centre label in true proportion: title, artist, side, speed, catalogue number, and the rights text running round the rim, set in the album's own colours.",
         "The Turntable reader's label · Colophon · record-label typography (PLAN §3, rule 4)", sprint=5, builds="Colophon, Broadside")
@deep("m_label",
      states=("Playing, track 3", "Paused"),
      thesis="The plan's typography rule says record label. This mode takes it literally: the most typographic object in music, at the scale of a wall. It does not rotate (rotating type is unreadable); the only motion is a thin ring at the run-out groove that fills with the side's progress, so the label stays calm and legible from the chair.",
      chair="A disc of colour filling the screen's height, title at about 90 mm cap height on the 50-inch panel, the rim text a quiet texture.",
      motion=[("Play", "Still label; the run-out ring fills over the side."),
              ("Track change", "The track line cross-fades (600 ms)."),
              ("Pause", "The ring dims; the label holds."),
              ("Album change", "The old label slides down and out, the new one presses in from above (1.2 s, soft motion study).")],
      data="Title, artist, album, track number and count from Windows; year and label name from MusicBrainz when found; colours from the cover.",
      editions="Themes set the label paper (matte, gloss, metallic) and the ink; editions add the play count in the rim text for premium and gold.",
      per_album="Two colours from the cover; layout fixed (classic label grid: logo field top, title band, side and speed right, rights text on the rim).",
      materials="Printed paper with a faint emboss; one soft key so the paper reads as paper. No glow.",
      risks=["A huge flat disc can look like a logo: keep the paper texture and the spindle hole.",
             "Rim text is filler if invented: only real data (label, year, catalogue, country) or nothing.",
             "Mini-LED bloom around a white label on black: use the lifted ground (rule 3)."],
      test="Set ten real labels from your library as flat stills and judge them on the TV from the chair.")
def _(s, st=0):
    screen(s, "#121212")
    s.circ(800, 450, 420, "#e8e2d2")
    s.circ(800, 450, 405, "none", stroke="#1a1a1a", sw=1.2, op=0.4)
    s.arc(800, 450, 395, 0, 360 * (0.42 if st == 0 else 0.42), "#d8402a", 5, 1 if st == 0 else 0.35)
    s.circ(800, 450, 14, "#121212")
    s.text(800, 260, "THE LUNAR CHOIR", 34, "#1a1a1a", "middle", weight=600)
    s.text(800, 400, "TELEMETRY", 96, "#1a1a1a", "middle", weight=800)
    s.text(800, 560, "03  SIGNAL DECAY" if st == 0 else "PAUSED", 40, "#d8402a", "middle", weight=600)
    s.text(1120, 470, "SIDE A", 22, "#1a1a1a", "middle", mono=True)
    s.text(1120, 500, "33⅓", 22, "#1a1a1a", "middle", mono=True)
    s.text(800, 660, "LS-01  ·  2026  ·  LISBON", 20, "#6a6458", "middle", mono=True)


@concept("m_liner", "Now playing", "Liner", "The album as an open booklet: cover left, notes right.",
         "At a track change, the current track's line takes the bold weight and its credits open beneath it.",
         "A two-page spread in a fixed book grid: the cover as a full-bleed plate on the left, the track list and credits on the right, set like a fine liner booklet.",
         "Liner (kept screen study) · Colophon · Specimen sheet · Type specimen", sprint=5, builds="Colophon, Type specimen")
@deep("m_liner",
      states=("With credits", "Track list only"),
      thesis="The kept Liner study and Colophon point to the same pleasure: reading about the music while it plays. The spread is the most familiar, calm format for that; it also gives the cover its due at full height. Its honesty question is data: credits come from MusicBrainz; when missing, the right page sets the track list alone in the same grid.",
      chair="Cover at 1:1 filling the left half; the right page at about 30 mm x-height on screen, readable from three metres.",
      motion=[("Play", "Still; elapsed time in the running head updates once a second."),
              ("Track change", "Bold weight moves to the new line; its credits unfold beneath (900 ms)."),
              ("Pause", "Running head shows Paused; nothing else changes."),
              ("Album change", "Page turn: the spread slides left as one sheet (1.4 s).")],
      data="Track list (from Windows: only the current track; the full list needs MusicBrainz or the Spotify module), credits from MusicBrainz, cover from Windows.",
      editions="Themes set paper and ink; gold edition adds a foil rule and the play count in the colophon.",
      per_album="Ink colour from the cover; grid fixed.",
      materials="Uncoated paper look, a faint gutter shadow, no glow.",
      risks=["The full track list is not in Windows' data: without MusicBrainz or Spotify, only the current track is known. The fallback page must still look complete.",
             "Long credits overflow: cap at eight lines, then 'and others'."],
      test="Pull track lists and credits for 20 recent albums from MusicBrainz; set them as flat spreads, including two with no data.")
def _(s, st=0):
    screen(s, "#2a2824")
    s.rect(80, 60, 720, 780, "#111")
    s.cover(80, 60, 720, 780)
    s.rect(800, 60, 720, 780, "#f3efe6")
    s.rect(800, 60, 18, 780, "#000", op=0.08)
    s.text(860, 120, "TELEMETRY · THE LUNAR CHOIR · 1:52", 14, "#8a8478", mono=True)
    for i, t in enumerate(("Orbit of the Quiet Moon", "Lagonda Nights", "Signal Decay", "Low Earth", "Carrier Wave", "Phosphor", "Ground Station", "Apogee")):
        y = 200 + i * 52 + (90 if (st == 0 and i > 2) else 0)
        s.text(860, y, f"{i + 1:02d}", 18, "#8a8478", mono=True)
        s.text(910, y, t, 26, "#1a1a1a" if i == 2 else "#6a6458", weight=700 if i == 2 else 400)
        if st == 0 and i == 2:
            s.text(910, y + 32, "Written by M. Arroyo · Produced by T. Okafor", 16, "#6a6458", weight=400)
            s.text(910, y + 56, "Recorded at Ground Station, Lisbon", 16, "#6a6458", weight=400)


@concept("m_gallery", "Now playing", "Gallery", "The cover hung as a print, lit by a window.",
         "At an album change the print is lifted off the wall and the next one hung in its place, the window's light falling across it.",
         "The cover at museum scale in a deep passe-partout and a thin frame on a plaster wall; a small caption plate (title, artist, year, format); the kept window light falls across it at a fixed angle.",
         "Window and wall lighting studies (kept) · Grain · the Lantern reader's plaster", sprint=5, builds="Window light, Wall light")
@deep("m_gallery",
      states=("Playing", "Album change"),
      thesis="Sometimes the right thing is to show the art and stop. A print on a wall is the most respectful frame there is, and the kept window light gives it a single, believable light source. The day-cycle study was dropped, so the light does not track the clock; it changes only with the room's real light (the webcam, Phase 4b) and the idle dimming.",
      chair="A large square print, a pale wall, a diagonal of window light. The caption is small, like a museum's; it is read on approach, not from the chair.",
      motion=[("Play", "Still; a very slow drift of the window light (the blind moving in air), under 1% luminance."),
              ("Track change", "The caption plate's track line updates."),
              ("Pause", "Nothing; the print stays."),
              ("Album change", "Lift and re-hang: the print rises 20 mm and fades, the new one lowers into place (1.6 s).")],
      data="Cover and metadata from Windows; year from MusicBrainz; room light from the webcam (Phase 4b) if enabled.",
      editions="Themes set wall, frame (black, oak is excluded by rule 5, so aluminium, white, brass) and mount colour; gold edition gets a brass caption plate.",
      per_album="The print; the mount colour picked to sit quietly against the cover.",
      materials="Plaster wall, matte mount with a bevelled window, a thin aluminium frame, glass with a faint reflection of the window.",
      risks=["Low-resolution covers at 4K: upscale cleanly or show the print smaller, never blurry.",
             "Glass reflection over the art can annoy: keep it under 3% and only at the frame's edge."],
      test="Hang ten covers at three print sizes on the TV and judge from the chair.")
def _(s, st=0):
    screen(s, "#d9d4ca")
    s.poly([(0, 0), (520, 0), (1600, 640), (1600, 900), (1260, 900), (0, 160)], "#fff6e2", op=0.35)
    if st == 0:
        s.rect(520, 150, 560, 560, "#c9c9c9", op=0.4)
        s.rect(540, 130, 520, 560, "#2a2a2c")
        s.rect(556, 146, 488, 528, "#f4f2ee")
        s.cover(616, 206, 368, 368)
    else:
        s.rect(540, 110, 520, 560, "#2a2a2c", op=0.4)
        s.rect(556, 126, 488, 528, "#f4f2ee", op=0.4)
    s.rect(1100, 640, 160, 50, "#f2f0ea")
    s.text(1110, 660, "Telemetry, 2026", 12, "#3a3a3a", weight=600)
    s.text(1110, 678, "The Lunar Choir · 44.1 kHz / 24-bit", 9, "#6a6a6a", weight=400)


@concept("m_complications", "Now playing", "Complications", "Now playing as a watch dial: every subdial is a fact.",
         "At a track change the track subdial steps; at album end every hand returns to twelve together.",
         "A full-screen dial in the Grand complication's language: hours hand for the album, subdials for track, elapsed and level, a date window for the track number, a power-reserve arc for time left.",
         "Complications (kept screen study) · Grand complication · Armillary", sprint=5, builds="Complications, Grand complication")
@deep("m_complications",
      states=("Track 3", "Album end"),
      thesis="The Complications screen study was kept and the Grand complication concept argues that every watch element must do a job. This mode is that argument without the turntable: a dial where each subdial maps to something true about the music, so it is information first and ornament second.",
      chair="One large dial, three subdials and a window; hands are the legible part, indices secondary.",
      motion=[("Play", "Album hand moves continuously (one turn per album); elapsed subdial sweeps once a minute."),
              ("Track change", "Track subdial steps once, damped."),
              ("Pause", "All hands hold; the level subdial falls to zero over 300 ms (VU ballistics)."),
              ("Album end", "Retrograde: hands return together over 1.4 s.")],
      data="Track number and count from Windows; durations from Windows or MusicBrainz; level from the loopback analysis.",
      editions="Themes set dial (silver guilloché, salmon, onyx, blue enamel) and hands; gold edition applied gold indices.",
      per_album="Album-hand indices at the real track boundaries (like Armillary); dial colour from the theme, not the cover.",
      materials="Guilloché dial, heat-blued hands, applied indices, a sapphire crystal reflection. One soft key.",
      risks=["Watch costume: keep only functional elements; no fake brand, no tourbillon.",
             "Busy indices on long albums: label only every other boundary above twelve tracks."],
      test="Flat animated sketch over one album compressed to a minute; judge legibility and calm.")
def _(s, st=0):
    screen(s, "#101012")
    s.circ(800, 450, 400, "#d6d6d2")
    guilloche(s, 800, 450, 160, 360, "#a8a8a4", 90, 0.25)
    tot, acc = sum(TRACKS), 0
    for t in TRACKS:
        x0, y0 = polar(800, 450, 360, 360 * acc / tot); x1, y1 = polar(800, 450, 390, 360 * acc / tot)
        s.line([(x0, y0), (x1, y1)], "#2a2a2a", 4); acc += t
    for cx, cy, frac in ((800, 270, 2 / 12 if st == 0 else 0), (620, 520, 0.6 if st == 0 else 0), (980, 520, 0.5 if st == 0 else 0)):
        s.circ(cx, cy, 80, "#e6e6e2", stroke="#3a3a3a", sw=1.5)
        hand(s, cx, cy, 64, frac * 360, "#2a3fa0", 4, 10)
        s.circ(cx, cy, 5, "#2a3fa0")
    s.rect(1100, 430, 70, 44, "#f3efe6", r=3); s.text(1135, 462, "03" if st == 0 else "12", 28, "#1a1a1a", "middle", mono=True)
    pos = (sum(TRACKS[:2]) + 112) / tot if st == 0 else 0
    hand(s, 800, 450, 330, pos * 360, "#2a3fa0", 8, 40)
    s.circ(800, 450, 12, "#2a3fa0")


@concept("m_grain", "Now playing", "Grain", "A poster of the track, printed in grain.",
         "At each track a new poster develops out of the grain over four seconds, like a print in a tray.",
         "The kept Grain study as a full-screen mode: the cover's forms rebuilt as a two-tone stochastic print (risograph-like grain), the title set large, one per track.",
         "Grain (kept screen study) · Broadside · Plates", sprint=5, builds="Grain, Broadside")
@deep("m_grain",
      states=("Track 3", "Developing the next"),
      thesis="Grain was kept as a screen style; as a mode it gives every track its own poster from the same album art, varying the crop and the ink pair per track so an album becomes a set of prints. Grain is also the right answer on a mini-LED: no fine bright lines, large soft fields (rule 3).",
      chair="Big type and a big image field; grain is texture at walk-up distance, tone at the chair.",
      motion=[("Play", "Still. The grain does not shimmer (no noise animation)."),
              ("Track change", "The next poster develops over 4 s: grain density rises from paper."),
              ("Pause", "Still."),
              ("Album change", "Same develop, with a new ink pair.")],
      data="Cover and metadata from Windows. Nothing else.",
      editions="Themes pick ink pairs; gold edition adds a metallic third ink for the title.",
      per_album="Crops from the cover per track (deterministic, by track number), two inks from the cover.",
      materials="Paper white, two inks, grain at about 0.6 mm on the 50-inch panel (stable, pixel-aligned).",
      risks=["Grain aliasing at 4K: generate it in screen pixels, integer-aligned (pixel-aligned rule).",
             "Crops can cut faces badly: a saliency check picks crops."],
      test="Generate the twelve posters for Telemetry and two real albums; judge as a set.")
def _(s, st=0):
    screen(s, "#efe9dc")
    if st == 0:
        s.rect(120, 90, 760, 720, "#d8402a", op=0.85)
        s.cover(160, 130, 680, 640)
        s.rect(160, 130, 680, 640, "#d8402a", op=0.35)
        s.text(960, 600, "SIGNAL", 110, "#151515", weight=800)
        s.text(960, 720, "DECAY", 110, "#151515", weight=800)
    else:
        s.rect(120, 90, 760, 720, "#2a5ad8", op=0.35)
        s.dots(140, 110, 70, 64, 11, 2.2, "#2a5ad8", op=0.5)
        s.text(960, 720, "LOW EARTH", 90, "#151515", weight=800)
    s.text(960, 790, "THE LUNAR CHOIR — TELEMETRY — 0" + ("3" if st == 0 else "4"), 18, "#151515", mono=True)


# ---- Enhanced
@concept("m_exposure", "Enhanced", "Long exposure", "The album photographed as one long exposure while you listen.",
         "When the album ends, the finished image holds for a moment, then joins a wall of every album you have heard this way.",
         "The spectrum accumulates over the whole album into a single image, like a long exposure of a city at night: frequency is height, time runs across, energy is light. Each album leaves a unique print.",
         "Lathe (signal cut and cached) · Spectrogram mode · Plates · night lighting (kept)", sprint=5, builds="Lathe, Plates")
@deep("m_exposure",
      states=("A third of the way", "Album complete"),
      thesis="The Lathe idea (the record cut from the signal) was dropped as an object but its truth remains: music leaves a trace. A long exposure is the most elegant form of trace, slow by nature (rule 1), and it produces something worth keeping: one print per album, and a collection that grows from your listening, not from a catalogue.",
      chair="A dark field slowly filling with luminous strata from left to right; the strata's shapes are the album's dynamics.",
      motion=[("Play", "The exposure advances across the screen over the album's length; never faster."),
              ("Track change", "A faint vertical seam marks the boundary; nothing else."),
              ("Pause", "Exposure stops; a small 'shutter closed' mark appears."),
              ("Album end", "The print holds for 10 s, then shrinks into the wall of prints.")],
      data="Loopback spectrum (constant-Q, already planned for Spectrogram); the analysis cache (Phase 2) so replays show the full print at once.",
      editions="Themes set the palette of light (sodium, mercury, monochrome silver); premium and gold prints get a mount and the play count.",
      per_album="Entirely: the image is the album's own spectrum over time.",
      materials="Black ground lifted slightly (rule 3); light as soft bands, no hard lines; slight film grain, stable.",
      risks=["Skipping tracks leaves gaps: show them honestly as unexposed strips.",
             "Shuffle and playlists break the album frame: the print belongs to a listening session then (see the playlist roadmap).",
             "Peak brightness and bloom: cap and compress the energy curve."],
      test="Render prints for five real albums offline from their audio and judge them as a wall.")
def _(s, st=0):
    screen(s, "#07070a")
    w = 1440 * (0.33 if st == 0 else 1.0)
    for k in range(14):
        y = 160 + k * 44
        pts = [(80 + i * 8, y + 18 * math.sin(i * 0.05 + k) * math.exp(-((i * 8 - 600) / 700) ** 2)) for i in range(int(w / 8))]
        if len(pts) > 1:
            s.line(pts, ["#ffb46a", "#ff8a3a", "#ffd9a0", "#e86a2a"][k % 4], 10 - k * 0.5, op=0.18 + 0.04 * (k % 3))
    for x in (380, 720, 1030):
        if x < 80 + w:
            s.line([(x, 120), (x, 800)], "#ffffff", 0.6, op=0.15)
    s.text(80, 860, "TELEMETRY · EXPOSURE " + ("17:06" if st == 0 else "50:48") + " · ISO SIGNAL", 16, "#8a8a8a", mono=True)


@concept("m_score", "Enhanced", "Score", "The track drawn as a graphic score, its form visible at a glance.",
         "Where the music changes section, the score's shapes change; the playhead crosses into the new section as you hear it.",
         "The current track's structure (sections from loudness and novelty analysis) drawn as a graphic score in fine line, like mid-century graphic notation; one slow playhead.",
         "Plates (kept) · Spectrogram · Type specimen · Complications", sprint=5, builds="Plates, Complications")
@deep("m_score",
      states=("First play (drawn as heard)", "Replay (whole score known)"),
      thesis="Most visualisers react; a score anticipates. Seeing the shape of a song (the long build, the break, the return) changes how you listen, and graphic notation is an elegant, high-culture language for it. On first play the score draws as it is heard; on replay the cache shows the whole form from the start.",
      chair="A long horizontal composition of fine shapes; the playhead is the one bright line.",
      motion=[("Play", "Playhead moves at the track's pace; on first play the shapes are drawn behind it."),
              ("Track change", "The score slides out left as a whole; the new one sets in."),
              ("Pause", "Playhead holds; nothing else moves.")],
      data="Loopback analysis: loudness (EBU R128 short-term), spectral novelty for section boundaries; the Phase 2 cache for replays.",
      editions="Themes set paper and ink; no edition variations (it is a reading mode).",
      per_album="Each track's own structure.",
      materials="Paper or black ground, hairline ink, one accent.",
      risks=["Section detection is imperfect: draw boundaries as soft changes, never labelled 'chorus'.",
             "First play shows only the past: that is honest; say so in the caption."],
      test="Run the segmentation on ten tracks you know well; judge whether the drawn form matches what you hear.")
def _(s, st=0):
    screen(s, "#f2efe8")
    end = 1500 if st == 1 else 620
    secs = [(100, 380, 0.3), (380, 700, 0.8), (700, 860, 0.2), (860, 1240, 1.0), (1240, 1500, 0.4)]
    for x0, x1, e in secs:
        if x0 >= end:
            break
        x1 = min(x1, end)
        for k in range(int(4 + e * 10)):
            y = 450 + (k - (2 + e * 5)) * 18
            s.line([(x0, y), (x1, y + 8 * math.sin(k))], "#1a1a1a", 0.8, op=0.7)
        s.circ((x0 + x1) / 2, 250 + 40 * e, 6 + 12 * e, "none", stroke="#1a1a1a", sw=1)
    s.line([(620, 160), (620, 740)], "#d8402a", 2.4)
    s.text(100, 820, "03  SIGNAL DECAY  ·  " + ("FIRST PLAY: DRAWN AS HEARD" if st == 0 else "REPLAY: WHOLE FORM FROM CACHE"), 16, "#6a6458", mono=True)


@concept("m_almanac", "Enhanced", "Almanac", "Your history with this album, set like an almanac.",
         "On the hundredth play the edition changes, and the almanac records the day.",
         "A typographic almanac for the current album: plays, first heard, the months it returned, the tracks you skip and the ones you replay, the edition it has reached, all from the app's own listening log.",
         "Editions (play counts) · Complications · Liner · Album map (kept)", sprint=5, builds="Liner, Complications")
@deep("m_almanac",
      states=("Most of the year", "The day it turned gold"),
      thesis="The editions already make listening count; the almanac is where you read that story. It is private, true and slow (it changes only when you listen), which suits a mode you return to rather than watch. A calendar of fine marks shows the album's seasons in your life.",
      chair="A large number (plays), a year of fine marks, a few lines of plain prose generated from facts.",
      motion=[("Play", "Still; today's mark brightens slowly while the album plays."),
              ("Track change", "No change."),
              ("Milestone", "On an edition change, the line that records it is set in the edition's ink.")],
      data="The app's own play log (to build: per-track plays with timestamps, local only).",
      editions="This is where editions are explained: basic, premium, gold, with the date each was reached.",
      per_album="Entirely your history with it.",
      materials="Paper, black and one accent ink; tabular figures.",
      risks=["Needs months of logging before it is interesting: show a gentle 'first weeks' state.",
             "Privacy: local only, never sent anywhere."],
      test="Backfill a few weeks from Spotify's listening history export, if you want, and set three almanacs.")
def _(s, st=0):
    screen(s, "#f3efe6")
    s.text(100, 300, "214" if st == 0 else "300", 220, "#1a1a1a", weight=800)
    s.text(110, 360, "PLAYS SINCE 2 MARCH 2026", 20, "#6a6458", mono=True)
    for m in range(12):
        for d in range(30):
            v = abs(math.sin(m * 1.3 + d * 0.7)) * (1 if m < 8 else 0.3)
            s.rect(820 + d * 22, 140 + m * 50, 16, 34, "#1a1a1a" if v > 0.75 else "#d8d2c2", r=2)
    s.text(100, 520, "Returned every month since spring.", 26, "#1a1a1a", weight=400)
    s.text(100, 560, "Most replayed: Signal Decay. Most skipped: Apogee.", 26, "#1a1a1a", weight=400)
    s.text(100, 640, "Premium since 14 May." + (" Gold today." if st == 1 else ""), 26, "#b0802a" if st == 1 else "#1a1a1a", weight=600)


@concept("m_atlas", "Enhanced", "Atlas", "Where the music comes from, drawn as a fine-line map.",
         "At an album change the map travels slowly from the last artist's city to the new one, across the line-work of the coast.",
         "A plotter-drawn map plate centred on the artist's home city (MusicBrainz area), coastlines and rivers in hairline, the city marked, its local time and the distance from you in small type.",
         "Album map and V map (kept screen studies) · Astrolabe · Meridian", sprint=5, builds="Album map, Astrolabe")
@deep("m_atlas",
      states=("Lisbon", "Travelling to the next city"),
      thesis="The kept Album map studies show the appetite for place. Music is made somewhere; the artist's city is a real, quiet fact that the cover rarely tells you. Drawn as an engraved chart, the map is elegant at any scale, and the slow travel between albums is the only motion: it marks a change of place, not of beat.",
      chair="A pale plate with fine lines, one mark and the city's name large.",
      motion=[("Play", "Still; the city's local time ticks once a minute."),
              ("Album change", "The map pans and zooms along a great circle over 6 s, eased, to the new city."),
              ("Unknown city", "The plate shows the country, or the label's city, or a blank sea with coordinates of nothing: honest.")],
      data="MusicBrainz artist area (already in the plan for the hometown rim text) and coordinates from Wikidata; a vector coastline dataset (Natural Earth, public domain) bundled offline.",
      editions="Themes set paper and ink (chart white and sepia, navy and gold, black and silver).",
      per_album="The city.",
      materials="Engraved line look, hairline coast and rivers, a sparse graticule.",
      risks=["Coverage of artist areas is uneven; the fallbacks must look intentional.",
             "Maps can feel like a weather app: no zoom controls, no labels except the one city."],
      test="Look up areas for your 50 most played artists; count the hits and set five plates.")
def _(s, st=0):
    screen(s, "#efe9dc")
    for k in range(9):
        s.line([(0, 100 + k * 90), (1600, 100 + k * 90)], "#c9bfa8", 0.5)
        s.line([(100 + k * 180, 0), (100 + k * 180, 900)], "#c9bfa8", 0.5)
    off = 0 if st == 0 else 260
    coast = [(560 - off + 30 * math.sin(i * 0.4) + 12 * math.sin(i * 1.3), 60 + i * 26) for i in range(32)]
    s.line(coast, "#2a2a2a", 1.4)
    s.line([(c[0] - 14, c[1]) for c in coast], "#2a2a2a", 0.5, op=0.5)
    if st == 0:
        s.circ(590, 470, 8, "#d8402a")
        s.text(620, 470, "LISBON", 56, "#1a1a1a", weight=700)
        s.text(622, 506, "38.72° N  9.14° W  ·  17:42 LOCAL  ·  1,450 KM", 16, "#6a6458", mono=True)
    else:
        s.line([(590 - off, 470), (1100, 300)], "#d8402a", 1.0, dash="6 6")


@concept("m_constellation", "Enhanced", "Constellation", "Your month of listening as a night sky.",
         "The album playing now brightens among the others; when you return to an old favourite, its star warms.",
         "Each album you played this month is a star, its brightness its plays and its colour its cover's; albums by the same artist join in fine lines into constellations.",
         "Orrery · Astrolabe · Little orrery · night lighting (kept) · Cluster (kept)", sprint=5, builds="Orrery, Little orrery, Cluster")
@deep("m_constellation",
      states=("This month", "Now playing highlighted"),
      thesis="The celestial ideas were the most consistently kept thread across every sprint. Used for one album they were ornament; used for your listening they are a map. A sky is also the most forgiving data display: sparse, dark, calm, and it fills a 50-inch wall without looking empty.",
      chair="A deep sky with a few dozen points and fine lines; one star brighter, its name small beside it.",
      motion=[("Play", "The current star breathes very slowly (8 s), within 10% brightness."),
              ("Album change", "Highlight passes to the new star over 2 s."),
              ("Month turn", "The sky slowly rotates to the new month's arrangement overnight.")],
      data="The app's play log (to build); cover colours; artist names for the constellation lines.",
      editions="Gold-edition albums get a faint ring, like a planet's.",
      per_album="Position stable per album (hashed), so the sky is learnable over time.",
      materials="Lifted black (rule 3), points as soft discs not 1-px dots (bloom), hairline joins at low brightness.",
      risks=["Tiny bright points bloom on mini-LED: minimum disc size and capped peak.",
             "Few albums early on: begin with a smaller sky."],
      test="Generate a month's sky from a Spotify listening-history export and judge from the chair at night.")
def _(s, st=0):
    screen(s, "#06070c")
    pts = [(200 + (k * 397) % 1200, 120 + (k * 263) % 660) for k in range(34)]
    for a, b in ((0, 5), (5, 9), (9, 14), (3, 17), (17, 22), (11, 27), (27, 30)):
        s.line([pts[a], pts[b]], "#7f8aa8", 0.6, op=0.5)
    for k, (x, y) in enumerate(pts):
        r = 2 + (k * 7) % 6
        s.circ(x, y, r, ["#ffd9a0", "#a8c8ff", "#ffffff", "#ffb46a"][k % 4], op=0.8)
    hx, hy = pts[9]
    if st == 1:
        s.glow(hx, hy, 60, "#ffd9a0", 0.5)
        s.circ(hx, hy, 9, "#fff2d8")
        s.text(hx + 24, hy + 6, "Telemetry", 22, "#e6e2d6", weight=500)


@concept("m_plates", "Enhanced", "Plates", "A slow plotter drawing of the stereo field, one plate per track.",
         "Over a track, a harmonograph figure is drawn by the left and right channels; at the end the plate is complete and lifts away.",
         "The kept Plates study as a mode: the stereo signal drives two damped pendulums, smoothed over seconds, so the figure is the track's stereo character drawn at the pace of a plotter.",
         "Plates (kept) · Scope mode · Signature · Long exposure", sprint=5, builds="Plates, Signature")
@deep("m_plates",
      states=("Early in the track", "Plate complete"),
      thesis="The Scope shows the stereo field at waveform speed, which the plan reserves for one mode. Plates shows the same truth at the pace of a drawing: averaged over seconds, so it is calm, and accumulated, so it becomes an object. Wide mixes draw open figures; mono draws a line.",
      chair="A white plate, a fine figure growing; the pen is the only moving point.",
      motion=[("Play", "The pen draws continuously, slowly; ink settles behind it."),
              ("Track change", "The finished plate lifts and slides into a stack at the side (1.2 s); a fresh plate."),
              ("Pause", "Pen lifts; drawing stops.")],
      data="Loopback L and R, mid and side energy smoothed over 2 s.",
      editions="Themes set paper and ink; the stack of plates is the album's set.",
      per_album="Every figure is the track's.",
      materials="Paper plate with a soft shadow, a fine pen line with slight ink density variation.",
      risks=["Pendulum figures can look like a screensaver: keep a single colour, real damping, one figure per track, no colour cycling.",
             "Mono recordings draw a line: honest; the caption says mono."],
      test="Drive the figure from five tracks with different stereo images offline and compare plates.")
def _(s, st=0):
    screen(s, "#2a2a2c")
    s.rect(480, 70, 640, 760, "#f4f2ee", r=4)
    n = 260 if st == 0 else 1400
    pts = [(800 + 260 * math.sin(i * 0.031) * math.exp(-i / 1800), 450 + 260 * math.sin(i * 0.047 + 0.6) * math.exp(-i / 1800)) for i in range(n)]
    s.line(pts, "#1a1a1a", 0.7, op=0.8)
    if st == 0:
        s.circ(*pts[-1], 4, "#d8402a")
    for k in range(3):
        s.rect(1200 + k * 10, 640 - k * 10, 220, 260, "#e8e6e0", r=3, op=0.8)
    s.text(500, 860, "03  SIGNAL DECAY  ·  STEREO WIDTH 0.62", 14, "#b9b9b5", mono=True)


@concept("m_nocturne", "Enhanced", "Nocturne", "What the screen becomes late at night: almost nothing.",
         "As the room darkens, everything recedes until only a dim ring and the title remain, and the music carries on.",
         "A night mode for any reader or mode: luminance falls with the room (webcam) and the hour, detail recedes in a fixed order, and a single slow element remains, never black (the lifted ground).",
         "Night lighting (kept) · kissa lighting (kept) · idle behaviour (PLAN §3 rule 6) · Halo reader", sprint=5, builds="Night light, Kissa light")
@deep("m_nocturne",
      states=("Evening", "Late night"),
      thesis="The plan already requires idle dimming; Nocturne makes it a designed state rather than a fade to grey. A listening bar at closing time keeps one lamp on; the screen should do the same. It is also the best expression of the mini-LED: deep blacks, one quiet light.",
      chair="A dark wall with a soft ring and the title at very low luminance; nothing else.",
      motion=[("Dusk", "Over twenty minutes, secondary details fade out in order: captions, indices, meters."),
              ("Late", "Only the ring (progress) and title remain, at about 2% luminance."),
              ("Touch or command", "Everything returns over 1.5 s.")],
      data="Room light from the webcam (Phase 4b) or the clock; idle timer.",
      editions="None; it applies to every reader and mode.",
      per_album="The ring takes a dim trace of the cover colour.",
      materials="Lifted black, one emissive ring with a soft falloff, type in warm grey.",
      risks=["Near-black on mini-LED can show blooming halos and banding: dither (already in the present pass) and test at 1-3% luminance.",
             "Must not feel broken: the recede order must read as intentional."],
      test="Build as a luminance schedule on the existing debug face and live with it for an evening.")
def _(s, st=0):
    screen(s, "#060607" if st else "#0c0c0e")
    s.circ(800, 430, 200, "none", stroke="#ffb46a", sw=3, op=0.5 if st == 0 else 0.25)
    s.arc(800, 430, 200, 0, 150, "#ffb46a", 3, 0.9 if st == 0 else 0.45)
    s.text(800, 720, "TELEMETRY", 30, "#8a8478" if st == 0 else "#3a3632", "middle", weight=500)
    if st == 0:
        s.text(800, 760, "03 SIGNAL DECAY · 1:52", 16, "#5a5650", "middle", mono=True)


# ================================================================ modes, sprint two
# Built on modes sprint one's keeps (Label, Liner, Grain; Long exposure, Score,
# Almanac, Atlas, Nocturne) and away from its drops (Complications,
# Constellation, Plates, Gallery): the keeps reveal something true and
# specific; the drops were decorative metaphors. Every card states its data
# and whether we can get it.


@concept("m_discography", "Enhanced", "Discography", "The album in the arc of the artist's work.",
         "At an album change the line of covers slides so the new album sits at the centre, its year beneath, the ones you have played marked.",
         "The artist's albums as a single row of small covers along a year scale (MusicBrainz release groups), this album at full size in its place; your plays from the log as fine marks under each.",
         "Almanac · Atlas · Liner · Label", sprint=6, builds="Almanac, Atlas, Liner")
@deep("m_discography",
      states=("A middle album", "A debut"),
      thesis="Almanac told your history with one album; Atlas told where it came from. Discography tells when it came in the artist's life: early, late, after a long silence. It is factual, calm and specific, and it often surprises (you rarely know an album is the fifth of nine). Your plays under each cover make it personal without becoming a chart.",
      chair="One large cover at centre, a thin line of small covers either side, years in fine figures.",
      motion=[("Play", "Still."),
              ("Album change", "The row slides along the year scale (1.4 s) to centre the new album; the large cover cross-fades."),
              ("Same artist", "A short slide; different artist: the row is replaced.")],
      data="MusicBrainz release groups for the artist (albums only, official, primary type Album), covers from the Cover Art Archive (free), plays from the local log (to build).",
      editions="Themes set ground and type; gold albums carry a fine gold underline.",
      per_album="Entirely the artist's catalogue.",
      materials="Paper or dark ground, small covers with a hairline frame, tabular year figures.",
      risks=["Artists with fifty releases: albums only, and compilations excluded; the scale compresses decades without gaps.",
             "Cover Art Archive coverage gaps: a plain typographic tile with the title, never a broken image.",
             "Artist matching errors between Windows names and MusicBrainz: match on album title too."],
      test="Look up release groups for your 30 most played artists; count clean matches and set five rows.")
def _(s, st=0):
    screen(s, "#efe9dc")
    s.line([(80, 700), (1520, 700)], "#1a1a1a", 1)
    years = [2008, 2011, 2014, 2017, 2020, 2023, 2026] if st == 0 else [2026, 2028, 2030]
    centre = 3 if st == 0 else 0
    for i, y in enumerate(years):
        x = 800 + (i - centre) * 200
        if i == centre:
            s.cover(x - 170, 230, 340, 340)
        elif 60 < x < 1540:
            s.rect(x - 60, 450, 120, 120, "#d8d2c2")
            s.cover(x - 60, 450, 120, 120) if (st == 0 and i < centre) else None
        if 60 < x < 1540:
            s.line([(x, 692), (x, 708)], "#1a1a1a", 1)
            s.text(x, 740, str(y), 18, "#1a1a1a", "middle", mono=True)
            for k in range((5 - abs(i - centre)) if st == 0 and i <= centre else 0):
                s.rect(x - 20 + k * 9, 600, 5, 14, "#d8402a")
    s.text(800, 200, "TELEMETRY · FOURTH ALBUM" if st == 0 else "TELEMETRY · DEBUT", 22, "#1a1a1a", "middle", weight=600)


@concept("m_personnel", "Enhanced", "Personnel", "Who made this, and where else you have heard them.",
         "When a track's producer also made an album you love, that album's title appears beside their name.",
         "A typographic personnel list for the current track (players, producer, engineer, writer from MusicBrainz relationships), each name followed by the other records in your listening that they worked on.",
         "Liner · Almanac · Colophon (sprint four) · Label", sprint=6, builds="Liner, Almanac")
@deep("m_personnel",
      states=("Credits with connections", "Sparse credits"),
      thesis="Liner was kept for reading about the music; Almanac for your own history. Personnel joins them: the people behind a record, and the thread from them to other records you already love. That connection is the kind of fact that changes what you play next, and it comes from your library, not an algorithm.",
      chair="A short list of names in a large, quiet face; the connections in a lighter weight beside them.",
      motion=[("Play", "Still."),
              ("Track change", "List re-sets for the track's credits (900 ms)."),
              ("No credits", "The album's credits, then the artist alone; never empty.")],
      data="MusicBrainz recording and release relationships (performer, producer, engineer, composer); your play log for the connections (to build).",
      editions="Themes set paper and ink; no edition variation.",
      per_album="Per track where MusicBrainz has recording-level credits, otherwise per album.",
      materials="Paper ground, one serif or grotesque at two weights, hairline rules.",
      risks=["Credit coverage on MusicBrainz is uneven, especially for recent and electronic releases: measure on your library first.",
             "Connections need a log with enough history; early on, show credits alone."],
      test="Pull relationships for 30 recent tracks; count tracks with at least a producer credit and with at least one connection.")
def _(s, st=0):
    screen(s, "#f3efe6")
    s.text(100, 140, "03  SIGNAL DECAY  ·  PERSONNEL", 18, "#8a8478", mono=True)
    rows = [("M. Arroyo", "voice, synthesiser", "also: Low Tide (2019), Harbour Lights (2022)"),
            ("T. Okafor", "producer", "also: Night Freight (2021)"),
            ("R. Lindqvist", "mixing engineer", ""),
            ("The Lunar Choir", "written by", "")] if st == 0 else [("The Lunar Choir", "performer", ""), ("—", "no recording credits found", "album credits shown")]
    for i, (n, role, also) in enumerate(rows):
        y = 260 + i * 120
        s.text(100, y, n, 56, "#1a1a1a", weight=700)
        s.text(100, y + 34, role, 20, "#6a6458", weight=400)
        if also:
            s.text(820, y, also, 22, "#b0402a", weight=500)


@concept("m_profile", "Enhanced", "Profile", "The track's loudness drawn like a mountain stage profile.",
         "As the playhead climbs the track's loudest section, the profile's gradient figures show how steep it gets.",
         "A cycling roadbook profile of the current track: height is short-term loudness, distance is time, with minute markers, section gradients and the summit marked; the honest shape of the mix and master.",
         "Score · Long exposure · Loudness mode (Phase 3) · Label typography", sprint=6, builds="Score, Long exposure")
@deep("m_profile",
      states=("Climbing", "Replay: the whole stage"),
      thesis="Score shows a song's form; Profile shows its effort. A road-book profile is a beautifully exact, legible graphic genre, and it is honest about modern mastering: a flat-topped plateau tells you something real. It uses the loudness analysis the plan already builds for Phase 3.",
      chair="A long filled silhouette with fine grid lines, the playhead as a small marker on the ridge, gradient figures in small type.",
      motion=[("Play", "The marker moves along the ridge; on first play the profile is drawn as heard."),
              ("Track change", "The next stage slides in from the right."),
              ("Pause", "Marker holds.")],
      data="EBU R128 short-term loudness from the loopback analysis (Phase 3), the Phase 2 cache for replays.",
      editions="Themes set ground and fill (road-book yellow and black, paper and sepia, night).",
      per_album="Every track's own profile; the album's integrated loudness in the corner.",
      materials="Flat print look: a filled silhouette with stepped gradient bands, hairline grid, tabular figures.",
      risks=["Loudness from loopback depends on system volume: the plan's caveat (§6) already handles it; show a hint if suspect.",
             "Heavily compressed tracks are flat: that is the truth; the caption says so."],
      test="Compute profiles for ten tracks from different decades and compare.")
def _(s, st=0):
    screen(s, "#f2e6a8" if st == 0 else "#efe9dc")
    end = 760 if st == 0 else 1500
    pts = [(100, 760)]
    for i in range(141):
        x = 100 + i * 10
        if x > end:
            break
        pts.append((x, 700 - 300 * (0.4 + 0.5 * math.sin(i * 0.05) ** 2 + 0.1 * math.sin(i * 0.4))))
    pts.append((pts[-1][0], 760))
    s.poly(pts, "#1a1a1a", op=0.9)
    for k in range(8):
        s.line([(100 + k * 200, 760), (100 + k * 200, 780)], "#1a1a1a", 1)
        s.text(100 + k * 200, 805, f"{k * 0.5:.1f}′", 16, "#1a1a1a", "middle", mono=True)
    if st == 0:
        s.circ(end, pts[-2][1] - 10, 9, "#d8402a")
    s.text(100, 140, "03  SIGNAL DECAY  ·  −14.2 LUFS  ·  RANGE 6.1 LU  ·  PEAK −1.0", 20, "#1a1a1a", mono=True)


@concept("m_setlist", "Enhanced", "Set list", "Tonight's listening, set like a set list as it happens.",
         "At midnight the list closes with the evening's total, and it is kept as a page in the almanac.",
         "Every track played this evening is added to a typeset list in order, with its time and length; the current track is the open line at the foot.",
         "Almanac · Label · Liner typography", sprint=6, builds="Almanac, Liner")
@deep("m_setlist",
      states=("Early evening", "Late: the full list"),
      thesis="Almanac reads your history over months; Set list reads it tonight. It turns an evening's listening into a document, which is what a listening bar's chalkboard does, without the chalkboard (no nostalgia props). It is true, it grows slowly, and it is the natural partner to playlists and shuffle, where the album frame breaks.",
      chair="A column of titles in a clear face; times in figures; the open line slightly brighter.",
      motion=[("Play", "The open line's elapsed time updates once a minute."),
              ("Track change", "The open line closes and a new one is set below (600 ms)."),
              ("Midnight or idle 2 h", "The list closes with a total and is kept.")],
      data="The local play log (to build): track, artist, start time, duration.",
      editions="Themes only.",
      per_album="Not per album: per evening.",
      materials="Paper or dark ground, one face, two weights.",
      risks=["Long evenings exceed the screen: two columns, then the oldest compress to titles only.",
             "What counts as the evening: from first play after 4 pm to idle for two hours (all values in the registry)."],
      test="Log one real evening and set it.")
def _(s, st=0):
    screen(s, "#141414")
    s.text(100, 120, "FRIDAY 10 OCTOBER  ·  FROM 19:42", 18, "#8a8a86", mono=True)
    items = [("19:42", "Orbit of the Quiet Moon", "The Lunar Choir", "4:22"), ("19:46", "Lagonda Nights", "The Lunar Choir", "4:07"),
             ("19:50", "Signal Decay", "The Lunar Choir", "3:51")]
    if st == 1:
        items += [("20:31", "Harbour Lights", "M. Arroyo", "5:10"), ("20:36", "Night Freight", "T. Okafor", "6:02"),
                  ("21:15", "Low Earth", "The Lunar Choir", "3:18"), ("22:04", "Phosphor", "The Lunar Choir", "3:34")]
    for i, (t, ti, ar, d) in enumerate(items):
        y = 200 + i * 70
        last = i == len(items) - 1
        s.text(100, y, t, 22, "#8a8a86", mono=True)
        s.text(240, y, ti, 34, "#f2f0ea" if last else "#c9c7c0", weight=600 if last else 400)
        s.text(900, y, ar, 22, "#8a8a86", weight=400)
        s.text(1460, y, d, 22, "#8a8a86", "end", mono=True)
    if st == 1:
        s.text(100, 760, "7 TRACKS  ·  30:24", 22, "#f2f0ea", mono=True)


@concept("m_key", "Enhanced", "Key", "Where the harmony is, on the circle of fifths.",
         "When the song modulates, the marker travels round the circle to the new key, leaving a fine trace of its path.",
         "A single engraved circle of fifths with the detected key marked, its relative minor beside it, and the track's key path drawn as a line inside; tempo in figures below.",
         "Score · Profile · Label typography", sprint=6, builds="Score, Profile")
@deep("m_key",
      states=("One key", "A modulation"),
      thesis="Score and Profile showed form and effort; Key shows harmony, the third truth of a piece. The circle of fifths is one of music's most elegant diagrams and needs no decoration. Key detection from the loopback chroma is feasible locally; its uncertainty is shown, not hidden (a soft marker when confidence is low).",
      chair="A large circle with twelve letters, one filled marker, the key name large below.",
      motion=[("Play", "The marker breathes only when confidence changes; otherwise still."),
              ("Modulation", "The marker moves along the circle over 2 s; a fine trace stays."),
              ("Track change", "The trace clears; the new key is found over the first 10 s, shown as a soft marker until confident.")],
      data="Chroma features from the loopback analysis (to add to the Phase 2 analysis); key estimation (Krumhansl profiles); tempo from onset analysis.",
      editions="Themes only.",
      per_album="The album's keys can be summarised as a small row of letters on the Liner.",
      materials="Engraved-line look on paper or dark ground; one accent for the marker.",
      risks=["Key detection is wrong perhaps one time in four on real music: show confidence honestly, never a confident wrong key.",
             "Atonal or drum-only tracks: the marker stays soft at the centre and the caption says no clear key."],
      test="Run key detection on twenty tracks with known keys and measure the hit rate before designing further.")
def _(s, st=0):
    screen(s, "#efe9dc")
    keys = ["C", "G", "D", "A", "E", "B", "F♯", "D♭", "A♭", "E♭", "B♭", "F"]
    s.circ(800, 420, 300, "none", stroke="#1a1a1a", sw=1.2)
    s.circ(800, 420, 200, "none", stroke="#1a1a1a", sw=0.6, op=0.5)
    for i, k in enumerate(keys):
        x, y = polar(800, 420, 340, i * 30)
        s.text(x, y + 10, k, 30, "#1a1a1a", "middle", weight=600)
    a = 4 * 30 if st == 0 else 2 * 30
    if st == 1:
        s.arc(800, 420, 300, 2 * 30, 4 * 30, "#d8402a", 2, 0.5)
    x, y = polar(800, 420, 300, a)
    s.circ(x, y, 16, "#d8402a")
    s.text(800, 820, "E MAJOR · 118 BPM" if st == 0 else "E → D MAJOR · 118 BPM", 34, "#1a1a1a", "middle", weight=700)


@concept("m_verse", "Enhanced", "Verse", "The words, set one line at a time as they are sung.",
         "The line being sung is set large; the line before recedes upward in a lighter weight, like a poem read aloud.",
         "Time-synced lyrics from LRCLIB (an open, free database) typeset in the Label's typography, one line at a time; nothing when the track is instrumental or the lyrics are unknown.",
         "Label · Grain · Liner · Type specimen", sprint=6, builds="Label, Grain, Liner")
@deep("m_verse",
      states=("A sung line", "Instrumental passage"),
      thesis="You kept every typographic mode. Lyrics are the most personal text in music, and set well (one line, large, in a fine face) they become poetry on a wall rather than karaoke. The data question has an honest answer: LRCLIB is an open database of synced lyrics with no key or login; where it has nothing, the mode shows the title quietly.",
      chair="One line at 80 to 100 mm cap height on screen; the previous line small and grey above it.",
      motion=[("Line change", "The new line sets in place (300 ms fade); the old line moves up and lightens (600 ms)."),
              ("Instrumental", "The last line fades over 4 s to the title and a thin progress rule."),
              ("Pause", "Line holds.")],
      data="LRCLIB synced lyrics (free, open API, matched by title, artist, album and duration); the playback position from Windows.",
      editions="Themes set face and ink; gold edition sets the current line in metallic ink.",
      per_album="The ink from the cover; the face per theme.",
      materials="Pure typography on a lifted ground; no glow.",
      risks=["Timing drift between Spotify and LRCLIB: correct by the playback position, re-sync on seek.",
             "Coverage gaps and wrong matches: match on duration within 2 s, otherwise show the title.",
             "Lyrics are copyrighted text: display only, never stored or redistributed beyond the cache."],
      test="Check LRCLIB coverage and timing on your 50 most played tracks.")
def _(s, st=0):
    screen(s, "#121212")
    if st == 0:
        s.text(120, 360, "we tuned the dish to the quiet", 30, "#5a5650", weight=400)
        s.text(120, 480, "and the static sang back", 76, "#f2f0ea", weight=600)
    else:
        s.text(120, 480, "Signal Decay", 40, "#5a5650", weight=500)
        s.rect(120, 520, 600, 2, "#3a3632")
        s.rect(120, 520, 360, 2, "#8a8478")
    s.text(120, 820, "03  ·  THE LUNAR CHOIR  ·  LYRICS: LRCLIB", 16, "#5a5650", mono=True)


@concept("m_archive", "Enhanced", "Archive", "Every long exposure you have made, as a wall of prints.",
         "When an album finishes, its new print is pinned into the grid by date, and the grid settles around it.",
         "A grid of the Long exposure prints, one per album session, ordered by date, each captioned with title and day; the current session's print develops in its place.",
         "Long exposure · Almanac · Set list", sprint=6, builds="Long exposure, Almanac")
@deep("m_archive",
      states=("A month of prints", "A new print arrives"),
      thesis="Long exposure was kept for the print each album leaves. Its natural second half is the collection: a body of work made by your listening, unlike any shelf, since two listenings of the same album make different prints. It needs nothing new beyond the log and the cache.",
      chair="A grid of dark rectangles with luminous strata, small captions; from the chair it reads as a photographic contact sheet.",
      motion=[("Play", "The current print develops in its cell, left to right."),
              ("Album end", "The print is pinned; neighbours shift once (800 ms)."),
              ("Idle", "Still.")],
      data="Saved Long exposure prints (local images) and the play log.",
      editions="Prints of gold albums get a thin gold rule.",
      per_album="Every print.",
      materials="Prints on a lifted black ground; captions in small type; no glow.",
      risks=["Grows forever: a month per screen, older months a step back.",
             "Shuffle sessions have no album: they make one print per session, captioned by time."],
      test="Generate a month of prints offline from your recent albums and judge the wall.")
def _(s, st=0):
    screen(s, "#0b0b0d")
    n = 17 if st == 0 else 18
    for i in range(n):
        x, y = 100 + (i % 6) * 235, 90 + (i // 6) * 250
        s.rect(x, y, 210, 180, "#141418")
        for k in range(6):
            s.line([(x + 6, y + 30 + k * 24), (x + 204, y + 30 + k * 24 + 8 * math.sin(i + k))], ["#ffb46a", "#ff8a3a", "#ffd9a0"][k % 3], 4, op=0.3)
        s.text(x, y + 200, f"{i + 1:02d} OCT", 12, "#6a6a6a", mono=True)
    if st == 1:
        x, y = 100 + (17 % 6) * 235, 90 + (17 // 6) * 250
        s.rect(x - 4, y - 4, 218, 188, "none", stroke="#f2f0ea", sw=1.5)


@concept("m_itinerary", "Enhanced", "Itinerary", "Where the artist is playing next, on the Atlas's map.",
         "If the artist plays near you soon, the map draws the line from your city to theirs and gives the date.",
         "Atlas extended forward in time: the artist's next concert dates as fine marks on the engraved map, the nearest to you named with its date; nothing when there are none.",
         "Atlas · Discography · Almanac", sprint=6, builds="Atlas, Discography")
@deep("m_itinerary",
      states=("A tour with a date near you", "No dates"),
      thesis="Atlas was kept for place; the most useful place fact is where you could hear the music live. It is the one enhanced mode that can change what you do this month. The risk is data: concert listings need an API key (Bandsintown or setlist.fm); it belongs in the optional online module with Spotify, and the mode simply does not appear without it.",
      chair="The Atlas plate with a few marks and one line; the date large.",
      motion=[("Album change", "Marks appear one by one along the tour's order (2 s)."),
              ("Play", "Still."),
              ("No dates", "The Atlas plate alone.")],
      data="Bandsintown or setlist.fm upcoming events (needs an API key; optional online module); your city from settings, never from location services.",
      editions="Themes as Atlas.",
      per_album="Per artist.",
      materials="As Atlas: engraved line, one accent.",
      risks=["API terms and keys: check before building; cache daily.",
             "Can feel like advertising: no ticket links, no prices, only place and date."],
      test="Query upcoming dates for your 30 most played artists and see how often anything is within reach.")
def _(s, st=0):
    screen(s, "#efe9dc")
    for k in range(9):
        s.line([(0, 100 + k * 90), (1600, 100 + k * 90)], "#c9bfa8", 0.5)
        s.line([(100 + k * 180, 0), (100 + k * 180, 900)], "#c9bfa8", 0.5)
    coast = [(560 + 30 * math.sin(i * 0.4) + 12 * math.sin(i * 1.3), 60 + i * 26) for i in range(32)]
    s.line(coast, "#2a2a2a", 1.4)
    if st == 0:
        for x, y in ((640, 300), (900, 220), (1100, 380), (1300, 260)):
            s.circ(x, y, 6, "#1a1a1a")
        s.line([(1150, 600), (1100, 380)], "#d8402a", 1.2, dash="6 6")
        s.circ(1150, 600, 7, "#d8402a")
        s.text(1180, 590, "YOU", 14, "#d8402a", mono=True)
        s.text(1120, 370, "PARIS · 14 NOVEMBER", 40, "#1a1a1a", weight=700)
    else:
        s.text(620, 470, "NO DATES ANNOUNCED", 24, "#8a8478", mono=True)


@concept("m_parts", "Enhanced", "Parts", "The track's parts drawn as four lanes of a score.",
         "When the bass drops out for the break, its lane goes quiet, and you see the silence you just heard.",
         "After a first play, the captured audio is separated into voice, drums, bass and other (stem separation, offline on the GPU); replays show the track as four fine lanes of energy with the playhead crossing them.",
         "Score · Profile · Long exposure", sprint=6, builds="Score, Profile")
@deep("m_parts",
      states=("First play: one lane", "Replay: four parts"),
      thesis="Score shows form; Parts shows the arrangement, which is how musicians hear. It is the most revealing mode on the list and the most expensive: stem separation needs the audio itself, so the app would keep a temporary capture of a track's first play and separate it in the background. The card exists to decide whether that cost is worth it.",
      chair="Four thin horizontal bands of varying thickness across the screen, a playhead, the four part names at the left.",
      motion=[("First play", "One combined lane drawn as heard; caption says parts follow."),
              ("Replay", "Four lanes from the start; playhead crossing."),
              ("Track change", "Lanes slide out left.")],
      data="A temporary local capture of the loopback audio per track (deleted after separation); a stem-separation model (Demucs class) run on the GPU in the background; results cached as energy curves only.",
      editions="Themes only.",
      per_album="Every track.",
      materials="Hairline bands on paper or dark ground, one accent for voice.",
      risks=["Compute and storage: separation runs slower than real time on some GPUs and must never touch the frame budget; background only, paused while rendering at 4K if needed.",
             "Capturing audio, even temporarily, is a privacy and licence question: local only, deleted after analysis, opt-in.",
             "Separation artefacts: show energy, not audio, so errors are mild."],
      test="Separate five tracks offline with an open model and judge whether the four lanes are worth the cost.")
def _(s, st=0):
    screen(s, "#f2efe8")
    names = ["VOICE", "DRUMS", "BASS", "OTHER"] if st == 1 else ["ALL"]
    for k, nm in enumerate(names):
        y = 240 + k * 140 if st == 1 else 420
        s.text(100, y + 6, nm, 16, "#6a6458", mono=True)
        pts = [(240 + i * 10, y - (20 + 30 * abs(math.sin(i * (0.05 + k * 0.03) + k))) * (0 if (k == 2 and 60 < i < 80) else 1)) for i in range(127)]
        pts2 = [(x, 2 * y - yy) for x, yy in reversed(pts)]
        s.poly(pts + pts2, "#d8402a" if nm == "VOICE" else "#1a1a1a", op=0.75)
    s.line([(820, 160), (820, 780)], "#d8402a" if st == 0 else "#1a1a1a", 2)


@concept("m_shelf", "Now playing", "Shelf", "Your recent albums as spines on a shelf; the playing one pulled out.",
         "At an album change the playing album slides back into the row and the next is drawn out to face you.",
         "A row of album spines, typeset from metadata in each album's colours (most recent at the right), with the current album pulled forward to show its cover; no shelf furniture, just the spines on a plain ground.",
         "Spine (kept, cassette) · Label · Liner · Discography", sprint=6, builds="Spine, Label")
@deep("m_shelf",
      states=("Playing", "Changing albums"),
      thesis="Spine was kept as a reader; as a now-playing mode it gives the collection a face without a cover grid's noise. Spines are pure typography and colour, a beautiful, quiet texture on a 50-inch wall, and the one pulled out tells you what is playing. No wooden shelf, by the plan's rule; the spines stand on a plain ground.",
      chair="A dense band of vertical type in many colours; one cover face-on.",
      motion=[("Play", "Still."),
              ("Album change", "The current album slides back (800 ms) and the next draws forward (800 ms)."),
              ("Idle", "Still.")],
      data="The play log for recent albums (to build), cover colours, metadata from Windows.",
      editions="Gold albums have a foil spine title.",
      per_album="Each spine's colours from its cover; the type set to the spine's height.",
      materials="Printed spines with a faint board texture; one soft key from above.",
      risks=["Long titles on narrow spines: a fixed type ramp and abbreviation rule.",
             "Many similar dark spines: lift colours slightly within each cover's palette."],
      test="Set spines for your last forty albums as a flat image.")
def _(s, st=0):
    screen(s, "#e8e4dc")
    cols = ["#1a1a1a", "#d8402a", "#2a3fa0", "#e8c56a", "#3a6a4a", "#7a1a14", "#f2f0ea", "#5a5a5a", "#b0802a", "#1a3a5a"]
    x = 80
    for k in range(34):
        w = 26 + (k * 7) % 22
        if k == 20:
            if st == 0:
                s.cover(x, 200, 420, 420)
                x += 440
                continue
            w = 34
        s.rect(x, 230 + (k * 11) % 40, w, 470 - (k * 11) % 40, cols[k % len(cols)])
        s.text(x + w / 2 + 6, 640, "ALBUM", 12, "#f2f0ea" if k % len(cols) not in (3, 6) else "#1a1a1a", weight=600, rot=-90)
        x += w + 3


# ================================================================ Turntable sprint
# The Phase 1 design gate (owner, 10 October 2026: "one more sprint first").
# Candidates for the Phase 1 model, built on every Turntable keep (Grand
# complication, Meridian, Broadside; Astrolabe, Orrery, Cantilever, Poster
# deck; the Halo, Crater, Terrazzo, Lantern and Plate readers). Each is argued
# against the Phase 1 checks (33⅓ ±0.5%, label upright at rest, 8 ms at 4K,
# zero drops), the §3c Night and Lit states, and the new app structure
# (screen modes on the reader, editions as pressings). Two states: Lit, Night.


def lume(s, x, y, r, on):
    if on:
        s.glow(x, y, r * 3, "#9cffc8", 0.35)
    s.circ(x, y, r, "#cfeedd" if not on else "#b9ffd9")


@concept("t_grand", "Turntable", "Grand complication", "The turntable as a watch movement: the arm is the retrograde hand.",
         "At night the indices and hands glow with lume, and the arm's tip crossing the luminous track scale is the clock of the side.",
         "Refined from sprint four: fewer elements (two subdials, one reserve arc, one aperture); in Night the indices, hands and arm tip carry watch lume, so the Night state is native to the concept rather than a dimmed Lit.",
         "Grand complication · Complication · Astrolabe · Orrery · Swiss railway clock", sprint=7, builds="Grand complication, Complication, Astrolabe")
@deep("t_grand",
      states=("Lit", "Night (lume)"),
      thesis="The strongest Turntable keep, now made complete. Its sprint-four risk was costume; the answer is subtraction and function: every element maps to a turntable job (arm = hand over a track scale, subdials = VU, reserve = side time, aperture = side A/B and the screen modes). Its Night state is watchmaking's own: lume on indices and hands, which is exactly the §3c Night idea (body near black, light carried by a few marks) in an authentic material.",
      chair="Silver dial plate, black record, one bright arm over a fine engraved arc; at night, a constellation of pale green marks tracing the arc and subdials.",
      motion=[("Play", "33⅓ from the audio clock; arm creeps with the groove; VU subdials with 300 ms ballistics."),
              ("Track change", "Arm tip crosses an index; the track hand steps once."),
              ("Pause", "Arm lifts 3 mm, platter coasts to rest with the label upright (Phase 1 check)."),
              ("Side end", "Retrograde: the arm returns to rest in one eased 1.4 s stroke; aperture turns to B.")],
      screens="The aperture at upper right shows the screen modes on a rotating disc behind a sapphire window: Now playing, Loudness, Spectrogram strip. Meters live in the two subdials. Scope goes full screen.",
      editions="Pressings (tier-unlocked) on the record; the plate finish follows the theme (silver guilloché, salmon, onyx).",
      per_album="Indices at the side's real track-boundary radii; the label carries the cover.",
      materials="Engine-turned silver dial plate, heat-blued hands, machined aluminium arm, Super-LumiNova-style lume (soft green, low peak), sapphire window. Lit: one large soft key from upper left. Night: body near black, lume and a faint rim light only.",
      risks=["Lume as tiny bright marks blooms on mini-LED: marks at least 3 px at 4K (rule 3), peak capped, soft falloff.",
             "Guilloché moiré at 4K: geometry plus mip-aware normal map, judged on the TV.",
             "Watch costume: no brand, no tourbillon, nothing without a job."],
      test="Model the plate, scale arc, arm and one subdial in Blender; render Lit and Night at 4K and judge from the chair.",
      night="Night is lume: indices, hands, arm tip and reserve arc in a pale green-white, everything else near black with one cool rim light. Lit is the silver dial in one soft key.",
      phase1="Strong fit. Label upright and rpm are measured as before; the guilloché is a texture and the extra parts (subdials, aperture) are cheap. Cost: the most modelling of the five (about two days in Blender), all static except arm, hands and needles.")
def _(s, st=0):
    night = st == 1
    P, C, L = (205.0, -170.0), (0.0, 0.0), 236.0
    s.rect(-200, -200, 460, 400, "#121314" if night else "#d6d6d2", r=14)
    if not night:
        guilloche(s, 0, 0, 158, 194, "#a2a29e", 110, 0.3)
    s.vinyl(0, 0)
    b = side_bounds()
    for f in b:
        x, y = stylus(P, C, L, side_r(f))
        a = math.degrees(math.atan2(y - P[1], x - P[0]))
        xm, ym = P[0] + (L + 16) * math.cos(math.radians(a)), P[1] + (L + 16) * math.sin(math.radians(a))
        if night:
            lume(s, xm, ym, 2.4, True)
        else:
            x0, y0 = P[0] + (L + 12) * math.cos(math.radians(a)), P[1] + (L + 12) * math.sin(math.radians(a))
            x1, y1 = P[0] + (L + 20) * math.cos(math.radians(a)), P[1] + (L + 20) * math.sin(math.radians(a))
            s.line([(x0, y0), (x1, y1)], "#2a2a2a", 0.9)
    x, y = stylus(P, C, L, side_r((b[2] + b[3]) / 2))
    s.arm(P[0], P[1], x, y, "#3a3c40" if night else "#e2e3e6", base_c="#1c1d1f" if night else "#b9b9b5")
    if night:
        lume(s, x, y, 3, True)
    for k, cy0 in enumerate((60, 140)):
        s.circ(214, cy0, 28, "#18191a" if night else "#ecebe6", stroke="#3a3a3a", sw=0.6)
        xh, yh = polar(214, cy0 + 6, 22, -50 + 100 * 0.5)
        s.line([(214, cy0 + 6), (xh, yh)], "#b9ffd9" if night else "#1a1a1a", 1.2 if night else 0.8)
    s.rect(196, -110, 36, 16, "#050505" if night else "#1a1a1a", r=2)
    s.text(214, -99, "A", 9, "#b9ffd9" if night else "#f2f2ee", "middle", weight=600)
    s.arc(150, 150, 30, 200, 277, "#b9ffd9" if night else "#2a3fa0", 2.2)
    if night:
        s.glow(-120, -160, 120, "#7f9bff", 0.06)


@concept("t_meridian", "Turntable", "Meridian", "Polished stone, one graduated brass line, a carriage that travels it.",
         "Over a side the brass carriage creeps from the first mark to the last; at night only the line and the current track's marks are lit.",
         "Refined from sprint four: a wider stone plinth so the record sits left with the line running on into a flush black-glass screen strip at right, answering the emptiness risk with material and composition; Night lights the brass line from within the stone by a grazing slot light.",
         "Meridian · Astrolabe · Crater's linear gantry · 2001 · Terrazzo reader's stone", sprint=7, builds="Meridian, Astrolabe")
@deep("t_meridian",
      states=("Lit", "Night"),
      thesis="The most restrained keep: one line, one movement. Its only real risk was emptiness, which a wider stone plinth and the screen strip continuing the line resolve without adding elements. It is also the cheapest to build well, and linear tracking makes the arm's position exactly the groove radius, so the side's progress is read directly.",
      chair="Black stone, black record, one warm line running across both into a dark strip of type.",
      motion=[("Play", "Carriage advances with the groove; nothing else moves but the platter."),
              ("Track change", "The luminous fill moves to the next track's marks over 2 s."),
              ("Pause", "Carriage lifts 2 mm; its reflection separates from it; platter coasts to the label upright."),
              ("Side end", "Carriage glides back to the outer mark.")],
      screens="The flush black-glass strip at the right end of the line carries all screen modes as single-line layouts (Now playing, Loudness numerals, two Meters bars, a Spectrogram ribbon); Scope full screen.",
      editions="Pressings (tier-unlocked); stone per theme (Nero Marquina, Verde Guatemala, granite with gold line).",
      per_album="Graduations at the side's real track radii.",
      materials="Polished stone with a long strip reflection, flush brushed brass rail, brass carriage, black glass strip. Lit: one strip light mirrored in the stone. Night: a grazing light in a slot along the rail, the current track's marks filled.",
      risks=["Too bare: judged at 4K from the chair before modelling detail.",
             "Polished stone reflections are expensive in real time: use a baked environment plus one planar reflection for the strip; measure against 8 ms.",
             "The line reads as a ruler if raised: keep it flush."],
      test="Render one still Lit and one Night at 4K from the existing instrument model with the plinth swapped for stone.",
      night="Night is the line: a grazing slot light makes the brass glow along its length, the current track's marks brighter; the stone takes a faint reflection; the record nearly black.",
      phase1="Excellent fit and lowest cost. The linear arm already exists in Phase 1 milestone 3 (pivoted, linear, none). Cost: stone material and one planar reflection; under a day of modelling.")
def _(s, st=0):
    night = st == 1
    s.rect(-240, -190, 560, 380, "#060607" if night else "#0d0d0f", r=4)
    if not night:
        s.poly([(-240, -120), (-140, -190), (-90, -190), (-190, -120)], "#ffffff", op=0.05)
    s.line([(-240, 0), (320, 0)], "#e8c97a" if night else "#c9a35a", 1.6 if night else 1.0)
    if night:
        s.glow(40, 0, 220, "#e8c97a", 0.08)
    s.vinyl(0, 0)
    s.line([(-240, 0), (320, 0)], "#e8c97a" if night else "#c9a35a", 0.8, op=0.7)
    b = side_bounds()
    for i, f in enumerate(b):
        r = side_r(f); cur = i in (2, 3)
        for sx in (1, -1):
            s.line([(sx * r, -5), (sx * r, 5)], "#ffe2a0" if (cur and night) else "#c9a35a", 1.2 if cur else 0.6)
    r = side_r((b[2] + b[3]) / 2)
    s.rect(r - 10, -9, 40, 18, "#c9a35a", r=2)
    s.rect(236, -14, 84, 28, "#030304", r=2)
    s.text(242, 3, "03 SIGNAL DECAY", 6, "#c9a35a", mono=True)


@concept("t_broadside", "Turntable", "Broadside", "The plinth is a paper-like display set as a Swiss poster.",
         "At a track change the plinth re-sets in a slow e-paper wipe; at night a warm frontlight lifts the paper just enough to read.",
         "Refined from sprint four with the critical Night fix: a reflective display has no backlight and would vanish in the dark, so it gets an e-reader-style warm frontlight that rises with room darkness (Nocturne), never a glow from behind.",
         "Broadside · Poster deck · Type specimen · Spine · Label and Liner modes (kept) · reflective LCD (kept)", sprint=7, builds="Broadside, Poster deck")
@deep("t_broadside",
      states=("Lit (room light)", "Night (warm frontlight)"),
      thesis="The typographic keeps are the most numerous across all sprints, and the kept Label, Liner and Grain modes show the same appetite. Broadside makes the turntable itself typographic, and gives the screen modes the most natural home: each is a poster layout. The new risk found in this pass is Night: reflective displays are invisible in a dark room, so Night needs a frontlight, which is real e-reader technology and keeps the paper look.",
      chair="Large type in two inks, the record as the one dark circle, a slim arm.",
      motion=[("Play", "Static type; record turns; elapsed time ticks once a second in small figures."),
              ("Track change", "Slow 1.2 s wipe re-sets the poster."),
              ("Pause", "Record stops with the label upright; the time figure dims."),
              ("Mode change", "Same wipe; the plinth becomes that mode's poster.")],
      screens="All modes are poster layouts on the plinth itself; no separate screen.",
      editions="Pressings (tier-unlocked); ink pairs per theme; gold edition prints the title in metallic ink.",
      per_album="Two inks from the cover, contrast-checked; fixed grid.",
      materials="Matte reflective display with paper grain, thin aluminium frame, machined arm. Lit: room light only. Night: warm frontlight at low level, the type still dark-on-light.",
      risks=["At night a light plinth is the brightest thing in the room: the frontlight must stay low and warm; check against the kissa and night lighting keeps.",
             "Can read as a tablet: no bezel glare, visible paper grain, 3 mm frame.",
             "Long titles need a fixed type ramp; test on your library."],
      test="Set twenty titles from your library as flat posters, then judge one in a dark room on the TV with a simulated frontlight.",
      night="Night keeps it paper: a warm frontlight lifts the page to about 5% luminance; the record and arm sink to near black; the type stays ink on paper.",
      phase1="Good fit for rpm and upright checks; the poster is a texture on one plane, cheap to render. Cost: the type system (shared with the Label and Liner modes, so not wasted) and a layout engine; modest modelling.")
def _(s, st=0):
    night = st == 1
    s.rect(-200, -220, 420, 520, "#2a2620" if night else "#e9e7df")
    if night:
        s.glow(10, 40, 360, "#ffd9a0", 0.12)
    ink, acc = ("#0e0d0b", "#7a2a1a") if night else ("#151515", "#d8402a")
    s.vinyl(10, -40)
    s.line([(170, -190), (70, 60)], "#5a5a5a" if night else "#9a9a9a", 3)
    s.circ(170, -190, 12, "#5a5a5a" if night else "#9a9a9a")
    s.text(-184, 182, "SIGNAL", 50, ink if not night else "#6e6250", weight=800)
    s.text(-184, 230, "DECAY", 50, acc if not night else "#8a4a32", weight=800)
    s.text(-184, 262, "THE LUNAR CHOIR — TELEMETRY", 9, ink if not night else "#6e6250", mono=True)


@concept("t_observatory", "Turntable", "Observatory", "Meridian's stone and line, with one complication ring round the record.",
         "Over a side the brass carriage travels the meridian while the engraved track ring tells you which track it is reading; at night both are traced in light.",
         "A hybrid of the two most-kept directions: the stone slab and graduated meridian with a linear carriage (Meridian), plus a single engraved ring of track names round the platter and two flush VU apertures cut into the stone (Grand complication, Astrolabe).",
         "Meridian · Grand complication · Astrolabe · Orrery", sprint=7, builds="Meridian, Grand complication, Astrolabe")
@deep("t_observatory",
      states=("Lit", "Night"),
      thesis="Your keeps split between restraint (Meridian, Fold, Ceramic) and instruments (Grand complication, Astrolabe, Orrery). Observatory is the deliberate meeting point: Meridian's composition stays, and only the one instrument element that carries information (the track ring) is added, with the meters sunk flush into the stone so nothing rises above the plane except the carriage and record.",
      chair="Black stone, a brass line, an engraved ring of names round the record, two small dark meter windows.",
      motion=[("Play", "Carriage advances; VU needles in the flush windows with true ballistics."),
              ("Track change", "The current track's name on the ring fills with light over 2 s."),
              ("Pause", "Carriage lifts; platter to the label upright."),
              ("Side end", "Carriage returns.")],
      screens="The track ring is Now playing. Two flush apertures are Meters. The strip at the line's end carries Loudness and Spectrogram as single lines.",
      editions="Pressings (tier-unlocked); stone and metal per theme.",
      per_album="Ring names at angles proportional to track lengths; meridian graduations at real radii.",
      materials="Polished stone, engraved and paint-filled names, brass rail and carriage, black glass apertures. Lit: strip light mirrored in stone. Night: the rail's slot light and the current name lit.",
      risks=["Two ideas can dilute both: the ring must be engraved, flush, tone-on-tone in Lit, so it reads only on approach until lit.",
             "Engraved type at 4K: ring text at least 8 mm on the object."],
      test="One Lit still at 4K: does the ring add meaning without noise?",
      night="Night: the rail glows along its slot, the current track's name glows on the ring, VU needles faintly lit; everything else near black.",
      phase1="Good fit; cost between Meridian and Grand complication (about a day and a half).")
def _(s, st=0):
    night = st == 1
    s.rect(-240, -190, 560, 380, "#060607" if night else "#0d0d0f", r=4)
    s.line([(-240, 0), (320, 0)], "#e8c97a" if night else "#c9a35a", 1.4 if night else 1.0)
    s.vinyl(0, 0)
    tot, acc = sum(TRACKS), 0
    for i, t in enumerate(TRACKS):
        a = 360 * acc / tot; acc += t
        x0, y0 = polar(0, 0, 160, a); x1, y1 = polar(0, 0, 168, a)
        s.line([(x0, y0), (x1, y1)], "#5a5040" if not night else "#3a3428", 0.8)
        xm, ym = polar(0, 0, 176, a + 360 * t / tot / 2)
        lit = night and i == 2
        s.text(xm, ym + 2, f"{i + 1:02d}", 6, "#ffe2a0" if lit else ("#5a5040" if not night else "#2a2620"), "middle", mono=True)
    s.circ(0, 0, 164, "none", stroke="#5a5040" if not night else "#2a2620", sw=0.6)
    b = side_bounds(); r = side_r((b[2] + b[3]) / 2)
    s.rect(r - 10, -9, 40, 18, "#c9a35a", r=2)
    for k, y in enumerate((-110, 110)):
        s.rect(220, y - 22, 70, 44, "#030304", r=3)
        s.arc(255, y + 14, 26, -40, 40, "#e8c97a" if night else "#5a5040", 0.6)
        xh, yh = polar(255, y + 14, 26, -10 + k * 12)
        s.line([(255, y + 14), (xh, yh)], "#e8c97a" if night else "#c9a35a", 0.8)


@concept("t_halo", "Turntable", "Halo plate", "The Nothing plate, made with the craft it lacked, and a ring of light for Night.",
         "In Night the plate disappears and a ring of light in the album's colour holds the record, diffusing through frosted acrylic at the platter's edge.",
         "A return to the original anchor (the Nothing Turntable plate, kept from the first board) answering the 'childish and cheap' verdict with detail: machined bearing plate, engraved scale, layered frosted acrylic, Torx fasteners, the pill dot matrix (kept); Night uses the Halo reader's light ring.",
         "Halo reader · Plate reader · Nothing Turntable (anchor) · pill dot matrix (kept) · acrylic glow (kept)", sprint=7, builds="Halo, Plate")
@deep("t_halo",
      states=("Lit", "Night (light ring)"),
      thesis="This is the road the project started on, and it should be argued, not forgotten. The anchor was right about composition (platter left, arm upper right, pill display and dial); it failed on craft. The Halo reader you kept gave it the missing Night idea. The question this card asks: with real craft (bearing plate, engraved scale, layered acrylic), is the familiar layout the best one, or is it now too conventional next to the instrument concepts?",
      chair="A white precise plate, black record, one pill of orange dot matrix; at night a ring of soft colour round the record and nothing else.",
      motion=[("Play", "33⅓; pivoted arm with real geometry; the pill shows the track."),
              ("Track change", "Dot matrix staggers to the new title (kept motion: soft, precise)."),
              ("Pause", "Platter coasts to the label upright; ring dims to 30%."),
              ("Night", "Ring takes the album's colour, peak capped.")],
      screens="The pill dot matrix carries Now playing and short modes; the dial selects modes; Meters, Spectrogram and Loudness take the pill in turn or go full screen.",
      editions="Pressings (tier-unlocked); the ring colour per album; plate per theme.",
      per_album="Ring colour from the cover (Night only; the plate stays neutral, per the owner's colour decision).",
      materials="Bead-blasted white plate, machined aluminium bearing plate with engraved scale, frosted acrylic ring, Torx fasteners, black glass pill. Lit: one large soft key. Night: the acrylic ring as the only light.",
      risks=["Most conventional of the five: compare directly against Grand complication and Meridian on the TV.",
             "Colour in Night contradicts the 'instrument stays neutral' decision unless confined to the ring.",
             "A bright ring blooms: wide, soft, capped."],
      test="Upgrade the existing instrument model's plate and arm detail for half a day and render Lit and Night beside the others.",
      night="Night is the ring: frosted acrylic at the platter's edge glows in the album's colour; plate and arm vanish.",
      phase1="Best fit with the existing code (the current instrument model, pivoted arm and dot matrix are already built). Cost: a craft pass, not a new model.")
def _(s, st=0):
    night = st == 1
    s.rect(-200, -190, 460, 380, "#0b0b0c" if night else "#e6e5e1", r=16)
    if night:
        s.circ(0, 0, 162, "none", stroke="#ff9a5a", sw=8, op=0.6)
        s.glow(0, 0, 200, "#ff9a5a", 0.18)
    else:
        s.circ(0, 0, 162, "none", stroke="#f6f6f4", sw=8)
    s.vinyl(0, 0)
    if not night:
        s.circ(170, -150, 26, "#cfd0d2", stroke="#a9abae", sw=1)
        for k in range(12):
            x0, y0 = polar(170, -150, 28, k * 30); x1, y1 = polar(170, -150, 32, k * 30)
            s.line([(x0, y0), (x1, y1)], "#6a6a6a", 0.6)
    s.arm(170, -150, 62, 92, "#3a3c40" if night else "#d9d9dc", base_c="#1a1a1b" if night else "#bfc0c2")
    s.rect(170, -40, 70, 26, "#050505", r=13)
    s.dots(178, -33, 14, 3, 4, 1.1, "#ff6a2a" if not night else "#8a3a1a")
    if not night:
        s.circ(205, 60, 22, "#d9d9dc", stroke="#a9abae", sw=1)
        for x, y in ((-188, -178), (248, -178), (-188, 178), (248, 178)):
            s.circ(x, y, 3, "#9a9a9a")


# ---------------------------------------------------------------- the board
CSS = (".study svg.thumb{width:100%;aspect-ratio:4/3;border-radius:3px;display:block}"
       ".card .hook{margin:0;font-size:15.5px;font-weight:600;line-height:1.35}")
CSS_DEEP = (".studies.deep{grid-template-columns:repeat(auto-fill,minmax(520px,1fr))}"
            ".card .states{display:grid;grid-template-columns:1fr 1fr;gap:8px}"
            ".card .states figure{margin:0}.card .states figcaption{font-size:11.5px;color:var(--dim);margin-top:4px}"
            ".card .thesis{margin:0;color:var(--dim);font-size:14.5px}"
            ".card details{font-size:14px;color:var(--dim)}.card details summary{cursor:pointer;color:var(--ink);font-weight:600}"
            ".card dl{margin:6px 0 0}.card dt{font-weight:600;color:var(--ink);margin-top:10px}.card dd{margin:2px 0 0}"
            ".card dd ul{padding-left:18px;margin:2px 0}"
            "@media (max-width:640px){.studies.deep{grid-template-columns:1fr}}")


# ---------------------------------------------------------------- indications (sprint 8)
# How the Plate answers what you do: volume, pause, skip, track change, seek,
# rest (owner, 16 October 2026: physical first, with a brief dot-matrix
# readout; the Surface Dial as a controller). Sketched on Plate v3's real
# layout (instrument model millimetres, y up there, so y is flipped here).
PL = dict(w=640.0, d=384.0, platter=(190.0, 194.0), pivot=(420.0, 318.0), display=(555.0, 268.0, 96.0, 170.0),
          dial=(555.0, 150.0, 58.0), play=(56.0, 64.0), speeds=((450.0, 82.0), (450.0, 50.0)),
          capsule=(318.0, 26.0, 426.0, 44.0), speaker=(486.0, 18.0, 624.0, 98.0))


def plate(s, night=False, arm_r=120.0, lift=False, dial_deg=-120.0, screen=None, ring_col="#ff9a5a", ring_on=True,
          gel=0.6, play_flash=False, label_alt=False, arm_rest=False, coast=False):
    """Plate v3 seen from above. screen: list of (text, size) lines for the pill."""
    Y = lambda y: PL["d"] - y
    W, D = PL["w"], PL["d"]
    s.rect(0, 0, W, D, "#121214" if night else "#e4e3df", r=9)
    for x0, y0, x1, y1 in ((0, 116, 470, 384), (0, 0, 470, 116), (470, 116, 640, 384), (470, 0, 640, 116)):
        s.rect(x0 + 0.6, Y(y1) + 0.6, x1 - x0 - 1.2, y1 - y0 - 1.2, "none", r=6, stroke="#2a2a2c" if night else "#c9c8c4", sw=0.8)
    cx, cy = PL["platter"][0], Y(PL["platter"][1])
    if night and ring_on:
        s.glow(cx, cy, 200, ring_col, 0.22)
    s.circ(cx, cy, 162.5, "none", stroke=(ring_col if (night and ring_on) else "#f8f8f6"), sw=9, op=0.9 if night else 1)
    s.vinyl(cx, cy)
    if label_alt:
        s.circ(cx, cy, 50, "#2f6b3a", op=0.85)
    if coast:
        s.line([(cx, cy - 50), (cx, cy - 35)], "#f2f2ee", 2)
    # arm
    px, py = PL["pivot"][0], Y(PL["pivot"][1])
    if arm_rest:
        sx, sy = px + 268 * math.cos(math.radians(-98)), py - 268 * math.sin(math.radians(-98))
    else:
        tx, ty = stylus((px, py), (cx, cy), 268.0, arm_r)
        sx, sy = tx, ty
    s.arm(px, py, sx, sy, "#3a3c40" if night else "#d9d9dc", base=20, base_c="#1a1a1b" if night else "#c4c5c7")
    if lift:
        s.line([(sx + 8, sy + 10), (sx + 18, sy + 24)], "#7a7a7a", 1.2, dash="2 2")
    # display
    dx, dy, dw, dh = PL["display"]
    s.rect(dx - dw / 2, Y(dy + dh / 2), dw, dh, "#050506", r=dw / 2)
    if screen:
        n = len(screen)
        for i, (t, size) in enumerate(screen):
            s.text(dx, Y(dy) - (n - 1) * 14 + i * 28 + size / 3, t, size, "#f4f1e8" if not night else "#ffe9c8", "middle", mono=True)
        s.glow(dx, Y(dy), 110, "#fff4dc", 0.14 if night else 0.05)
    # dial with its mark
    gx, gy, gd = PL["dial"]
    s.circ(gx, Y(gy), gd / 2 + 4, "#0d0d0e")
    s.circ(gx, Y(gy), gd / 2, "#2a2b2e" if night else "#cfd0d3", stroke="#8a8c90", sw=1)
    mx, my = polar(gx, Y(gy), gd / 2 - 8, dial_deg)
    s.circ(mx, my, 3, "#ff5a14")
    # jewels, capsule, speaker
    pxj, pyj = PL["play"]
    if play_flash:
        s.glow(pxj, Y(pyj), 40, "#ff5a14", 0.6)
    s.circ(pxj, Y(pyj), 15, "#bfc0c2"); s.circ(pxj, Y(pyj), 12, "#ff5a14")
    for qx, qy in PL["speeds"]:
        s.circ(qx, Y(qy), 10, "#bfc0c2"); s.circ(qx, Y(qy), 7, "#0b0b0c")
    x0, y0, x1, y1 = PL["capsule"]
    s.rect(x0, Y(y1), x1 - x0, y1 - y0, "#1a1a1c", r=9)
    if gel > 0:
        s.rect(x0 + 3, Y(y1) + 3, (x1 - x0 - 6) * gel, y1 - y0 - 6, ring_col, r=6, op=0.95)
    x0, y0, x1, y1 = PL["speaker"]
    s.dots(x0 + 6, Y(y1) + 6, 22, 13, 6, 1.4, "#3a3a3c" if night else "#b9b8b4")


IND = dict(sprint=8, builds="Plate v3 (chosen Turntable) · physical + dot matrix (owner) · Surface Dial (owner) · light physics (owner)")

@concept("i_volume", "Indication", "The dial is the volume", "Turn the volume anywhere and the Plate's dial turns with it.",
         "You nudge the volume on the keyboard and, across the room, the dial on the TV rotates to match while the pill swaps to a big number for a moment.",
         "The on-screen dial is not a picture of a control: it is the volume, the same value Windows holds, so any source of change (keyboard, Spotify, the Surface Dial) moves it.",
         "Physical dial · dot-matrix readout · the screen's own light on its bezel", **IND)
@deep("i_volume", states=("At rest", "Turning (volume readout)"),
      thesis="Volume is the change people make most, so it gets the most honest answer: the thing that looks like a volume knob is one. The dial's orange mark travels a 300° scale with the endpoint volume; a change also swaps the pill to a large number and a bar for 1.5 s, then the title returns. Nothing else moves, so the answer is unambiguous.",
      chair="The dial's orange mark swings; the pill flashes a big number. Readable at 3 m because the number fills the pill.",
      motion=[("Change", "Dial follows the volume with a short damped spring (no overshoot); readout appears within one frame of the first change."),
              ("Hold", "Readout stays while changes keep arriving, then 1.5 s after the last one cross-fades back to the title."),
              ("Mute", "Mark dims to a ring; the pill shows MUTE; the gel empties (no signal)."),
              ("Surface Dial", "Rotating it turns the on-screen dial 1:1 with a haptic detent every 2 %, and sets the Windows volume.")],
      data="Endpoint volume, dB and mute: already reported by the engine (endpoint_volume, endpoint_volume_db, endpoint_mute). Surface Dial: Windows RadialController, read on the Rust side (WebView2 does not see it).",
      editions="Same on every theme; the mark is the one fixed accent.",
      per_album="None: volume is the room's, not the album's.",
      materials="The readout is brighter than the title (more lit dots), so the screen's light on its bezel and the dial below rises for the moment it shows, physically, and settles back.",
      risks=["Volume changed by the app itself (Spotify's own slider) still moves Windows volume only if Spotify uses it; per-app volume is invisible to the endpoint.",
             "A readout on every tiny change could feel busy: hold-and-fade is the test."],
      test="Change volume from the keyboard, from Spotify and (later) the Surface Dial while watching from the chair; count whether the readout ever feels late or busy.",
      night="At night the readout dots are the brightest thing after the ring; their glow on the bezel is the cue.",
      phase1="Small: the engine already has the values; the dial needs a pivot in the model.")
def _(s, st=0):
    plate(s, dial_deg=-60 if st else -120, screen=[("62", 34), ("━━━━━━", 12)] if st else [("1:42", 18), ("33", 18)])


@concept("i_pause", "Indication", "The arm lifts", "Pause, and the Plate does what a turntable does.",
         "You press pause; the arm rises a few millimetres off the record, the platter coasts down and stops with the label upright, and the time starts to blink.",
         "Every part of the answer is something a real turntable would do; nothing is drawn on top.",
         "Cue lift · coast to upright · blinking time", **IND)
@deep("i_pause", states=("Playing", "Paused"),
      thesis="Pause is a state, not an event, so it must read for as long as it lasts: a lifted arm and a stopped label are visible from anywhere in the room, and the blinking time says it is waiting, not finished.",
      chair="The label stops upright; the arm is visibly off the record (its shadow separates from it); the time blinks.",
      motion=[("Pause", "Arm lifts on the cue (0.6 s), then the platter coasts down and stops upright (existing motion)."),
              ("Resume", "Platter spins up first, the arm lowers once at speed, the time stops blinking."),
              ("Surface Dial", "A click toggles play and pause.")],
      data="Playing or paused: already reported (media playing, frame playing). Transport: play, pause, toggle commands exist.",
      editions="Same everywhere.",
      per_album="The label that stops upright is the album's.",
      materials="The lift is told by light: the arm's shadow on the record moves away from the arm as it rises (needs a real shadow from the key and, at night, from the ring).",
      risks=["A 3 to 6 mm lift is small from 3 m: the shadow separation is what sells it, so it depends on true shadows."],
      test="Pause mid-track and ask whether it reads as paused from the chair within 2 s.",
      night="Ring dims to 30 % while paused; the arm's shadow from the ring light is the lift cue.",
      phase1="Mostly built (cue lift, coast to upright); the ring dimming and blink are small.")
def _(s, st=0):
    plate(s, lift=bool(st), coast=bool(st), screen=[("II", 22), ("1:42" if not st else "", 18)] if st else [("▶", 18), ("1:42", 18)])


@concept("i_skip", "Indication", "The arm returns", "Skip, and the arm goes back to the start of the groove.",
         "You skip; the arm lifts, swings back to the lead-in, lowers, and the Play jewel gives one soft pulse.",
         "In this instrument the arm crosses the groove once per track, so a new track honestly means the arm starts again from the outside.",
         "Arm return · single accent pulse · new track number", **IND)
@deep("i_skip", states=("Late in a track", "After a skip"),
      thesis="Skips happen in bursts. The rule from the plan holds: one thing moves at a time and rapid skips collapse into one return. The Play jewel's pulse marks that the Plate heard you; the arm's return says what happened.",
      chair="A clear swing of the arm from the inner groove to the outer edge; one orange pulse at Play; the pill shows the new track number, then its title.",
      motion=[("Skip", "Lift (0.3 s), swing to the lead-in (0.8 s, damped), lower (0.3 s)."),
              ("Rapid skips", "Further skips during the swing retarget it; the jewel pulses once per burst."),
              ("Previous", "Same gesture; the readout shows the track number going down."),
              ("Surface Dial", "Press and hold, then turn: one detent per track (next or previous); release to play.")],
      data="Track change is seen as new metadata with position reset (already reported). Whether it was next or previous is only known when the Plate sends the command itself.",
      editions="Same everywhere.",
      per_album="The track number and title are the album's.",
      materials="The pulse is real light: the jewel's glow lights its pocket and bezel for a moment (a glow layer like the screen's).",
      risks=["Arm swings on every auto-advance would be tiring; auto-advance uses the slower track-change card instead."],
      test="Skip five times quickly; it must read as one calm return, not five.",
      night="The pulse is the brightest accent at night; capped.",
      phase1="Arm motion exists; needs the return choreography and the jewel's glow layer.")
def _(s, st=0):
    plate(s, arm_r=72 if not st else 145, play_flash=bool(st), screen=[("A 04", 22), ("0:00", 16)] if st else [("A 03", 22), ("4:51", 16)])


@concept("i_change", "Indication", "One thing at a time", "When a song ends on its own, the Plate changes record calmly.",
         "The arm reaches the inner groove, lifts, returns; the label cross-fades to the next album's art; the ring's colour drifts to the new album's; the arm lowers.",
         "A strict order (arm, then label, then colour, then arm) makes a four-second ceremony instead of a flicker of changes.",
         "Track-change choreography (plan, milestone 6) · album colour drift", **IND)
@deep("i_change", states=("Song ending", "New album"),
      thesis="Automatic changes should feel like the instrument turning a page, never like a screen refreshing. The plan's rule (about 4 s, one thing moves at a time) is the brief; the Plate adds the colour drift because its colour belongs to the album.",
      chair="A slow sequence you can follow without trying; the ring's colour shift is the only colour change on screen.",
      motion=[("End of track", "Arm lifts at the run-out (0.3 s)."),
              ("Return", "Arm swings to the lead-in (1.2 s)."),
              ("Label", "Artwork cross-fades while the arm is away (0.8 s)."),
              ("Colour", "Ring and gel drift to the new album colour (1.2 s, in a perceptual space)."),
              ("Lower", "Arm lowers; the pill shows the new title.")],
      data="Already reported: new metadata and artwork; same album or new album is known from the album name.",
      editions="Same everywhere.",
      per_album="Same album: no label swap, no colour drift, just the return. New album: the full sequence.",
      materials="The colour drift changes the light everywhere the ring reaches: plate, platter edge, arm, all shifting together.",
      risks=["Streaming apps start the next track before the old one's metadata ends; the sequence must start from the first sign and tolerate late artwork."],
      test="Play an album to its end and into the next; time the sequence and judge it from the chair.",
      night="The drift is the whole event at night.",
      phase1="This is milestone 6.")
def _(s, st=0):
    plate(s, night=True, arm_r=62 if not st else 146, lift=not st, ring_col="#ff9a5a" if not st else "#5ac87a", label_alt=bool(st), gel=0.2 if not st else 0.5,
          screen=[("A 03", 18), ("5:02", 16)] if not st else [("B 01", 18), ("0:00", 16)])


@concept("i_seek", "Indication", "Your hand on the arm", "Seek with the Surface Dial and you are moving the arm yourself.",
         "Hold the Surface Dial and turn: the arm lifts and follows your hand across the groove, the time scrubs on the pill, and it lowers where you let go.",
         "The arm's position is the track position, so seeking is just moving the arm; the dial's haptics click at each minute.",
         "Surface Dial · arm as playhead · time readout", **IND)
@deep("i_seek", states=("Playing", "Seeking with the dial"),
      thesis="The Surface Dial makes the arm a control. Seeking by moving the arm is the gesture every turntable owner knows, and here it is exact: the groove radius maps to time.",
      chair="The arm moving smoothly across the record under a held dial; the pill counting the time.",
      motion=[("Hold", "Arm lifts (0.3 s); the pill shows the time large."),
              ("Turn", "Arm follows the dial, damped; one haptic click per minute, a stronger one at the track's start."),
              ("Release", "Arm lowers; playback seeks to that time.")],
      data="Seeking needs a seek command to the media session (not yet in the engine; Windows media sessions support it for most apps). Surface Dial via RadialController on the Rust side.",
      editions="Same everywhere.",
      per_album="Track length sets the scale.",
      materials="The arm's reflection of the screen slides along the tube as it moves, and its shadow follows: the reason for true light.",
      risks=["Some apps ignore seek requests; then the gesture must snap back honestly."],
      test="Seek to a remembered moment by feel alone.",
      night="Same; the pill's light on the arm is the cue that it is held.",
      phase1="Needs the Surface Dial input and a seek command; later than the others.")
def _(s, st=0):
    plate(s, arm_r=120 if not st else 88, lift=bool(st), screen=[("2:10", 26)] if st else [("▶", 18), ("1:42", 18)])


@concept("i_rest", "Indication", "At rest", "When nothing plays, the Plate parks itself.",
         "The music stops; after a short wait the arm returns to its rest, the platter coasts to a stop, and the ring settles to frosted white.",
         "Rest is a designed state, not an empty screen: the object is complete and quiet, ready to play.",
         "Arm rest · coast · ring to white · clock on the pill", **IND)
@deep("i_rest", states=("Playing", "At rest"),
      thesis="The Plate will spend hours with nothing playing. At rest it should look like a fine object on a shelf, not a paused app: arm parked, platter still, label upright, and the pill showing the time of day.",
      chair="A still, complete object; the only change over minutes is the clock.",
      motion=[("Stop", "After 20 s without a source: arm lifts and returns to its rest, platter coasts to upright."),
              ("Wake", "A new track: arm leaves the rest and lowers at the lead-in as the platter spins up.")],
      data="Already reported: media available or not, playing or not.",
      editions="Themes show best at rest.",
      per_album="The last album's label stays, upright.",
      materials="At rest only the room's light remains; at night the ring fades to its frosted white glow and the pill to its dimmest.",
      risks=["Too eager a park interrupts brief pauses between apps: the 20 s wait is the knob."],
      test="Leave it at rest for an evening; it should read as an object, not a screensaver.",
      night="Night at rest is the Nocturne state: ring low and white, pill dim.",
      phase1="Small: the rest pose exists; the wait and the clock are new.")
def _(s, st=0):
    plate(s, arm_rest=bool(st), ring_on=not st, gel=0.0 if st else 0.6, screen=[("22:41", 20)] if st else [("▶", 18), ("1:42", 18)])



def deep_card(c, d):
    e = html.escape
    figs = []
    for st, label in enumerate(d["states"]):
        sk = S("#e9e8e4"); c["draw"](sk, st)
        figs.append(f'<figure>{sk.svg()}<figcaption>{e(label)}</figcaption></figure>')
    motion = "".join(f"<li><b>{e(k)}:</b> {e(v)}</li>" for k, v in d["motion"])
    risks = "".join(f"<li>{e(r)}</li>" for r in d["risks"])
    rows = [("From the chair", e(d["chair"])), ("Motion", f"<ul>{motion}</ul>"),
            ("Data it needs", e(d["data"])) if "data" in d else ("Screen modes", e(d["screens"])),
            ("Themes and editions" if "data" in d else "Editions", e(d["editions"])), ("Per album", e(d["per_album"])), ("Materials and light", e(d["materials"])),
            ("Risks", f"<ul>{risks}</ul>"), ("The test that settles it", e(d["test"]))]
    rows[5:5] = [(k, e(d[f])) for k, f in (("Night and Lit", "night"),) if f in d]
    rows += [(k, e(d[f])) for k, f in (("Phase 1 fit and cost", "phase1"),) if f in d]
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    return f'''      <div class="card study" data-sid="concept-{c["key"]}">
        <div class="states">{"".join(figs)}</div>
        <h3>{e(c["name"])} · {c["medium"]}</h3>
        <p class="hook">{e(c["hook"])}</p>
        <p class="thesis">{e(d["thesis"])}</p>
        <ul><li><b>Hero moment:</b> {e(c["hero"])}</li><li><b>The trick:</b> {e(c["trick"])}</li></ul>
        <details><summary>Full concept</summary><dl>{dl}</dl></details>
        <div class="meta"><b>Builds on:</b> {e(c["builds"])}<br><b>Crosses:</b> {e(c["crosses"])}</div>
        <div class="verdict"><button data-sv="keep" disabled>Keep</button><button data-sv="drop" disabled>Drop</button></div>
        <textarea class="study-note note-in" rows="1" placeholder="Your note" disabled></textarea>
      </div>
'''


def card(c):
    if c["key"] in DEEP:
        return deep_card(c, DEEP[c["key"]])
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
    8: ("studies-indications", "Indications · how the Plate answers",
        "Physical first, with a brief dot-matrix readout (owner), and the Surface Dial as a controller. Each card is one thing you do and the Plate's answer, sketched on Plate v3's real layout, with the data it needs and whether the engine already has it. These are behaviour and timing; they get built on whichever platform the Unreal spike settles, and each says how it should behave in light."),
    7: ("studies-concepts", "Turntable sprint · the Phase 1 gate",
        "Five full candidates for the Phase 1 Turntable model, built on every Turntable keep and argued against the Phase 1 checks (33⅓ ±0.5%, label upright at rest, 8 ms at 4K), the Night and Lit states the plan requires, and the new structure (screen modes on the reader, pressings unlocked by editions). The two sketches are Lit and Night. Full concept adds Night and Lit, and Phase 1 fit and cost."),
    6: ("studies-modes", "Modes · sprint two",
        "Built on sprint one's keeps (Label, Liner, Grain; Long exposure, Score, Almanac, Atlas, Nocturne) and away from its drops (Complications, Constellation, Plates, Gallery). The keeps each revealed something true and specific; the drops were decorative metaphors. So every mode here surfaces a real fact about the music or your listening, and says honestly where its data comes from and whether we can get it."),
    5: ("studies-modes-1", "Modes · sprint one",
        "Beyond the readers, the app has modes. Proposed architecture: Readers (the album as its medium, held by a reader), Now playing (the track and album as information, in the kept screen languages) and Enhanced (less conventional modes built on the listening itself). Twelve argued concepts, sketched as full 16:9 screens, two states each. Open Full concept for the argument, including the data each one needs and whether we have it."),
    4: ("studies-concepts-4", "Concepts · sprint four",
        "Fewer ideas, argued. Each card synthesises the keeps of all three sprints for its medium and makes the case: why it works, how it reads from the chair, its motion in each state, where the screen modes live, editions, what changes per album, materials and light, and the risks with the test that would settle them. Two sketches show two states. Open Full concept for the argument."),
    3: ("studies-concepts-3", "Concepts · sprint three",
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
        for m in ("Indication", "Turntable", "MiniDisc", "CD", "Cassette", "Now playing", "Enhanced"):
            cs = [c for c in CONCEPTS if c["medium"] == m and c["sprint"] == n]
            if cs:
                out.append(f'    <h3 class="subhead mono">{m}</h3>\n    <div class="grid studies{" deep" if n >= 4 else ""}">\n')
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
    wide = ".study svg.thumb.wide{aspect-ratio:16/9}"
    if wide not in b:
        b = b.replace("</style>", wide + "\n</style>", 1)
    nav = '<a href="#studies-concepts">Concepts</a>'
    if '<a href="#studies-modes">' not in b and nav in b:
        b = b.replace(nav, '<a href="#studies-modes">Modes</a>' + nav)
    if '<a href="#studies-indications">' not in b:
        b = b.replace('<a href="#plate">Plate</a>', '<a href="#plate">Plate</a><a href="#studies-indications">Indications</a>', 1)
        b = b.replace('const OPEN_BY_DEFAULT = new Set(["plate",', 'const OPEN_BY_DEFAULT = new Set(["plate", "studies-indications",', 1)
    b = b.replace('const OPEN_BY_DEFAULT = new Set(["studies-concepts"]);', 'const OPEN_BY_DEFAULT = new Set(["studies-modes", "studies-concepts"]);')
    if CSS_DEEP not in b:
        b = b.replace("</style>", CSS_DEEP + "\n</style>", 1)
    keys = [c["key"] for c in CONCEPTS]
    assert len(keys) == len(set(keys))
    open(BOARD, "w", encoding="utf-8").write(b)
    print(len(CONCEPTS), "concepts")
