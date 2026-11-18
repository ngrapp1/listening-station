# Generates docs/review-1/ideas-1.html (idea board round 1). Run: python docs/review-1/ideas-1.py
# One scene in millimetres (SPEC.md plinth space: x right, y back, z up), drawn through two cameras
# (Top = the TV's orthographic view, Hero = perspective), so both views always agree.
import json, math, random, os
HERE = os.path.dirname(os.path.abspath(__file__))
GL = json.load(open(os.path.join(HERE, '..', '..', 'design', 'fidelity', 'dot_glyphs.json'), encoding='utf-8'))['glyphs']
random.seed(7)
ORANGE = '#D2623A'
_n = [0]
def uid():
    _n[0] += 1; return f'u{_n[0]}'
def rgb(c): return [int(c[i:i+2], 16) for i in (1, 3, 5)]
def mix(a, b, t):
    a, b = rgb(a), rgb(b); return '#%02x%02x%02x' % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
def lighten(c, t): return mix(c, '#ffffff', t)
def darken(c, t): return mix(c, '#000000', t)
def f1(v): return ('%.1f' % v).rstrip('0').rstrip('.')

# ---------- geometry ----------
def circ(cx, cy, r, n=48): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def arc(cx, cy, r, a0, a1, n=24): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def sector(cx, cy, r0, r1, a0, a1): return arc(cx, cy, r1, a0, a1) + arc(cx, cy, r0, a1, a0)
def rrect(x0, y0, x1, y1, r, n=5):
    p = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        p += arc(cx, cy, r, a, a + 90, n)
    return p
def hull(pts):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])

class Top:
    vb = (-90, -68, 820, 520)
    def P(s, x, y, z=0): return (x, 384 - y)
    def S(s, x, y, z=0): return 1
class Hero:
    vb = (0, 0, 820, 520)
    def __init__(s, eye=(-150, -600, 520), tgt=(330, 175, 20)):
        s.e = eye
        f = [tgt[i] - eye[i] for i in range(3)]; l = math.sqrt(sum(v * v for v in f)); s.f = [v / l for v in f]
        r = (s.f[1], -s.f[0], 0); l = math.hypot(r[0], r[1]); s.r = [v / l for v in r]
        s.u = (s.r[1] * s.f[2] - s.r[2] * s.f[1], s.r[2] * s.f[0] - s.r[0] * s.f[2], s.r[0] * s.f[1] - s.r[1] * s.f[0])
        s.k, s.ox, s.oy = 1, 0, 0
        c = [s.P(x, y, z) for x in (0, 640) for y in (0, 384) for z in (0, 40)]
        w = max(p[0] for p in c) - min(p[0] for p in c)
        s.k = 700 / w
        c = [s.P(x, y, z) for x in (0, 640) for y in (0, 384) for z in (0, 40)]
        s.ox = 410 - (max(p[0] for p in c) + min(p[0] for p in c)) / 2
        s.oy = 262 - (max(p[1] for p in c) + min(p[1] for p in c)) / 2
    def _c(s, x, y, z):
        d = (x - s.e[0], y - s.e[1], z - s.e[2])
        return sum(d[i] * s.r[i] for i in range(3)), sum(d[i] * s.u[i] for i in range(3)), sum(d[i] * s.f[i] for i in range(3))
    def P(s, x, y, z=0):
        a, b, c = s._c(x, y, z); return (s.k * 1000 * a / c + s.ox, -s.k * 1000 * b / c + s.oy)
    def S(s, x, y, z=0): return s.k * 1000 / s._c(x, y, z)[2]

def pts(V, p, z): return ' '.join(f'{f1(a)},{f1(b)}' for a, b in (V.P(x, y, z) for x, y in p))
def attrs(fill='none', stroke=None, sw=1, op=None, extra=''):
    s = f' fill="{fill}"'
    if stroke: s += f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"'
    if op is not None: s += f' opacity="{op}"'
    return s + (' ' + extra if extra else '')
def pg(V, p, z, **k): return f'<polygon points="{pts(V, p, z)}"{attrs(**k)}/>'
def pl(V, p, z, **k): return f'<polyline points="{pts(V, p, z)}"{attrs(**k)} stroke-linecap="round"/>'
def prism(V, p, z0, z1, top, side):
    h = hull([V.P(x, y, z0) for x, y in p] + [V.P(x, y, z1) for x, y in p])
    return f'<polygon points="{" ".join(f"{f1(a)},{f1(b)}" for a, b in h)}" fill="{side}"/>' + pg(V, p, z1, fill=top)
def blurf(sd):
    i = uid(); return i, f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{f1(sd)}"/></filter>'
def shadow(V, p, zr, h0, h1, sh, op, blur, col='#000'):
    if op <= 0: return ''
    q = hull([(x + sh[0] * h0, y + sh[1] * h0) for x, y in p] + [(x + sh[0] * h1, y + sh[1] * h1) for x, y in p])
    i, fl = blurf(blur * V.S(320, 190))
    return fl + pg(V, q, zr, fill=col, op=op, extra=f'filter="url(#{i})"')
def blob(V, p, z, strength, blur, stroke=None, sw=0):
    i, fl = blurf(blur * V.S(320, 190))
    if stroke: return fl + pg(V, p, z, fill='none', stroke='#000', sw=sw * V.S(320, 190), op=strength, extra=f'filter="url(#{i})"')
    return fl + pg(V, p, z, fill='#000', op=strength, extra=f'filter="url(#{i})"')
def dark(V, col, op, holes=()):
    i = uid(); x, y, w, h = V.vb; r = f'x="{x}" y="{y}" width="{w}" height="{h}"'
    return (f'<mask id="{i}" maskUnits="userSpaceOnUse" {r}><rect {r} fill="#fff"/>{"".join(holes)}</mask>'
            f'<rect {r} fill="{col}" opacity="{op}" mask="url(#{i})" style="mix-blend-mode:multiply"/>')
def cells(text):
    out, c = [], 0
    for ch in text:
        g = GL[ch]; w = len(g) // 7
        out += [(c + i % w, i // w) for i, b in enumerate(g) if b == '1']
        c += w + 1
    return out, c - 1

SLAB = rrect(0, 0, 640, 384, 14)
LIT_SH = (0.67, 0.49)   # SPEC 11A Cover Lamp: 300 left, 220 forward, 450 up

def scene(V, body=ORANGE, sh=LIT_SH, shop=.36, shblur=5, sheen=(216, .16, '#ffffff')):
    tile, side, seam, Z = lighten(body, .07), darken(body, .38), '#131417', 40
    pre = shadow(V, SLAB, 0, 0, 40, sh, shop, shblur)
    o = [prism(V, rrect(3, 3, 637, 381, 12), 0, 6, '#0a0a0b', '#0a0a0b'), prism(V, SLAB, 6, Z, body, side),
         pg(V, rrect(18, 18, 622, 366, 8), Z, stroke=darken(body, .5), sw=.8),
         pg(V, circ(205, 196, 156), Z, fill='#120d0c'),
         pg(V, circ(205, 196, 153.6), Z, stroke='#9db0c8', sw=1.1, op=.75, extra='stroke-dasharray="1 2.4"'),
         pg(V, circ(205, 196, 151), Z, fill='#09090b')]
    for r in (141, 129, 114, 99, 85, 71, 59, 49): o.append(pg(V, circ(205, 196, r), Z, stroke='#fff', sw=.6, op=.07))
    a, sop, scol = sheen
    i, fl = blurf(3 * V.S(205, 196)); o.append(fl)
    for b in (a, a + 180): o.append(pg(V, sector(205, 196, 45, 149, b - 13, b + 13), Z, fill=scol, op=sop, extra=f'filter="url(#{i})"'))
    o += [pg(V, circ(205, 196, 38), Z, fill='#c9ced6'), pg(V, sector(205, 196, 0, 38, 200, 335), Z, fill='#3b4963'),
          pg(V, circ(205, 196, 27), Z, stroke='#fff', sw=.5, op=.6), pg(V, circ(205, 196, 3.6), Z, fill='#8a8d92')]
    # tile pocket: rows from the back; the dropped time window and fader rows are left blank for the new ideas
    o.append(pg(V, rrect(452, 66, 612, 352, 6), Z, fill=seam))
    y = 350; rows = []
    for h in (60, 63, 77, 76): rows.append((y - h, y)); y -= h + 2
    for n, (a0, a1) in enumerate(rows):
        for x0, x1 in ([(454, 610)] if n in (0, 3) else [(454, 531), (533, 610)]):
            o.append(pg(V, rrect(x0, a0, x1, a1, 2.2), Z, fill=tile))
    ky, ny = sum(rows[1]) / 2, sum(rows[2]) / 2
    for kx in (492.5, 571.5):
        o.append(shadow(V, circ(kx, ky, 21), Z, 0, 9, sh, shop * .8, 1.5))
        o.append(prism(V, circ(kx, ky, 21), Z, 49, lighten(tile, .04), darken(body, .3)))
        o.append(pg(V, circ(kx, ny, 27), Z, stroke=darken(body, .35), sw=.6))
    o += [pg(V, circ(571.5, ky, 3.5), 49, fill='#FF3B30'),
          shadow(V, rrect(472.5, ny - 6, 512.5, ny + 6, 6), Z, 0, 10, sh, shop * .8, 1.5),
          prism(V, rrect(472.5, ny - 6, 512.5, ny + 6, 6), Z, 50, lighten(tile, .04), darken(body, .3)),
          pg(V, circ(560, ny, 10), Z, fill='#131417'),
          pg(V, rrect(452, 24, 612, 52, 4), Z, fill=seam), pg(V, rrect(454, 26, 610, 50, 2.2), Z, fill=tile)]
    for sx, sy in [(22 + 149 * i, 9) for i in range(5)] + [(22 + 149 * i, 375) for i in range(5)]:
        o.append(pg(V, circ(sx, sy, 2.2, 12), Z, fill=darken(body, .45)))
    if isinstance(V, Top):
        o.append(f'<text x="38" y="{384 - 6.5}" font-family="Michroma,Arial,sans-serif" font-size="7.6" fill="#fff" opacity=".8" letter-spacing=".4">LISTENING STATION</text>')
    # the one moving element
    boom, car = rrect(241, 190, 406, 202, 4), rrect(307, 173, 329, 219, 11)
    o += [shadow(V, circ(406, 196, 32), Z, 0, 32, sh, shop, 2.5), shadow(V, boom, Z, 22, 30, sh, shop * .8, 2.5),
          shadow(V, car, Z, 18, 32, sh, shop * .8, 2.5),
          prism(V, boom, 62, 70, body, side), prism(V, circ(406, 196, 32), Z, 72, lighten(body, .05), side)]
    for r in (30, 28, 26): o.append(pg(V, circ(406, 196, r), 72, stroke=darken(body, .3), sw=.5))
    o += [pg(V, circ(406, 196, 18), 72, fill=darken(body, .22)), prism(V, car, 58, 72, lighten(body, .05), side),
          pg(V, rrect(315, 191, 321, 201, 1), 72, fill='#f3d9c8')]
    e = [f'<circle cx="{f1(V.P(318, 180, 72)[0])}" cy="{f1(V.P(318, 180, 72)[1])}" r="{f1(1.6 * V.S(318, 180, 72))}"/>']
    c, w = cells('3:13'); x0 = 532 - w * 4.6 / 2; y0 = 320 + 3 * 4.6
    for col, row in c:
        px, py = V.P(x0 + col * 4.6, y0 - row * 4.6, Z); e.append(f'<circle cx="{f1(px)}" cy="{f1(py)}" r="{f1(1.75 * V.S(532, 320, Z))}"/>')
    for k in range(50):  # the strip's waveform, as plain bars
        a = 1.5 + 8 * abs(math.sin(k * .37) * math.cos(k * .11 + 1)); px = 486 + k * 2.4
        e.append(pl(V, [(px, 38 - a), (px, 38 + a)], Z, stroke='currentColor', sw=f1(1.3 * V.S(532, 38, Z)), op=1 if k < 21 else .35))
    return pre, ''.join(o), ''.join(e)

def svg(V, body, label):
    x, y, w, h = V.vb
    return f'<svg viewBox="{x} {y} {w} {h}" role="img" aria-label="{label}">{body}</svg>'
def glow(inner, col='#FFF4E6', sd=1.6, op=1):
    i = uid()
    return (f'<filter id="{i}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{sd}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<g fill="{col}" color="{col}" opacity="{op}" filter="url(#{i})">{inner}</g>')

# ---------- grounds (theme C) ----------
def ground(V, kind):
    x, y, w, h = V.vb; r = f'x="{x}" y="{y}" width="{w}" height="{h}"'
    col = {'ink': '#13233B', 'timber': '#2B1A11', 'bone': '#E4DCCB', 'same': darken(ORANGE, .09)}[kind]
    g = f'<rect {r} fill="{col}"/>'
    if kind == 'timber':
        rnd = random.Random(3)
        for j in range(-3, 8): g += pl(V, [(-900, j * 118 - 20), (1600, j * 118 - 20)], 0, stroke='#120a06', sw=f1(1.6 * V.S(320, 190)), op=.9)
        for _ in range(110):
            yy = rnd.uniform(-380, 900); x0 = rnd.uniform(-900, 900); ln = rnd.uniform(250, 900)
            g += pl(V, [(x0, yy), (x0 + ln / 2, yy + rnd.uniform(-3, 3)), (x0 + ln, yy)], 0, stroke=rnd.choice(['#4a2d1c', '#3a2216', '#1c100a', '#5a3822']), sw=f1(rnd.uniform(.5, 1.8) * V.S(320, 190)), op=.55)
    return g

# ---------- light rigs (theme B) ----------
def rig_none(V, t): return dict(sh=LIT_SH, shop=.36, shblur=5, sheen=(216, .16, '#ffffff'), dark='', post='', emis=.95)
def rig_sun(V, t):   # B1: one low light from back-left that sinks
    k = 1 / math.tan(math.radians(18 if t < 1 else 6)); sh = (k * .92, -k * .39)
    rim = lambda p, z, w=1.5: pl(V, p, z, stroke='#FFB877', sw=f1(w * V.S(320, 190)), op=.95)
    post = rim([(0, 14), (0, 370)], 40) + rim([(14, 384), (626, 384)], 40) + rim(arc(406, 196, 32, 87, 227), 72)
    post += rim(arc(492.5, 258.5, 21, 87, 227), 49, 1) + rim(arc(571.5, 258.5, 21, 87, 227), 49, 1) + rim(arc(318, 208, 11, 87, 180, 8), 72, 1)
    post += rim([(454, 68), (454, 350)], 40, .8) if t == 1 else ''
    return dict(sh=sh, shop=.62, shblur=2.5 if t < 1 else 3.5, sheen=(157, .55, '#FFC79A'), dark=dark(V, '#1d100a', .5 if t < 1 else .8), post=post, emis=1)
def rig_bar(V, t):   # B2: one shaded lamp out of frame, a pool of warm light
    R = 380 if t < 1 else 215
    holes = [blob(V, circ(480, 240, R * 1.5), 20, .4 if t < 1 else .22, R * .4), blob(V, circ(480, 240, R * .8), 20, 1, R * .3)]
    return dict(sh=(-.5, -.34), shop=.5, shblur=7, sheen=(9, .3, '#FFE0BF'), dark=dark(V, '#0a0810', .62 if t < 1 else .94, holes), post='', emis=1)
def rig_moon(V, t):  # B3: cool light through an unseen window, four panes on the surface
    holes = []
    for i in (0, 1):
        for j in (0, 1):
            x0, y0 = 60 + i * 262, 20 + j * 196
            q = [(x0, y0), (x0 + 236, y0), (x0 + 236, y0 + 170), (x0, y0 + 170)]
            holes.append(blob(V, [(x + (y - 20) * .42, y) for x, y in q], 20, .55 if t < 1 else .82, 4))
    return dict(sh=(1.2, -.75), shop=.55, shblur=4, sheen=(148, .4, '#BCD0FF'), dark=dark(V, '#15224a' if t == 1 else '#33304a', .55 if t < 1 else .86, holes), post='', emis=1)
def rig_glow(V, t):  # B4: no room light: under-glow on the ground plus spill from the object's own lights
    s = .55 if t < 1 else 1
    hl = hull([V.P(a, b, z) for a, b in SLAB for z in (0, 40)])
    # mask order: ground halo first, then the slab re-darkened (light from below cannot reach its top), then the spills
    holes = [blob(V, rrect(-22, -22, 662, 406, 30), 0, .5 * s, 16, stroke=1, sw=44),
             f'<polygon points="{" ".join(f"{f1(a)},{f1(b)}" for a, b in hl)}" fill="#fff"/>',
             blob(V, circ(532, 320, 96), 40, .85 * s, 30), blob(V, circ(532, 38, 62), 40, .7 * s, 22),
             blob(V, circ(318, 182, 28), 40, .6 * s, 10), blob(V, circ(205, 196, 157), 40, .75 * s, 5, stroke=1, sw=13)]
    i, fl = blurf(13 * V.S(320, 190)); m = uid(); x, y, w, h = V.vb; r = f'x="{x}" y="{y}" width="{w}" height="{h}"'
    post = (fl + f'<mask id="{m}" maskUnits="userSpaceOnUse" {r}><rect {r} fill="#fff"/><polygon points="{" ".join(f"{f1(a)},{f1(b)}" for a, b in hl)}" fill="#000"/></mask>'
            + f'<g mask="url(#{m})" style="mix-blend-mode:screen">' + pg(V, rrect(-6, -6, 646, 390, 18), 0, stroke='#FF9E5E', sw=f1(34 * V.S(320, 190)), op=.75 * s, extra=f'filter="url(#{i})"') + '</g>')
    return dict(sh=LIT_SH, shop=.36 * (1 - s), shblur=5, sheen=(216, .1, '#ffffff'), dark=dark(V, '#06070b', .5 if t < 1 else .9, holes), post=post, emis=1)

def full(V, gkind, rig, t, label, body=ORANGE):
    r = rig(V, t)
    pre, obj, em = scene(V, body, r['sh'], r['shop'], r['shblur'], r['sheen'])
    return svg(V, ground(V, gkind) + pre + obj + r['dark'] + glow(em, op=r['emis']) + r['post'], label)

# ---------- theme A detail figures (top-down, 224 x 148 mm window on the pocket's top row and the strip) ----------
AVB = '0 0 224 148'
tx = lambda c: 38.4 + 4.6 * c
ty = lambda r: 22.3 + 4.6 * r
sx = lambda c: 37 + 2 * c
sy = lambda r: 111 + 2 * r
WAVE = [max(1, min(6, 1 + round(5.2 * abs(math.sin(i * .37) * math.cos(i * .11 + 1)) * (.6 + .4 * math.sin(i * .06 + .5))))) for i in range(53)]
TILE = lighten(ORANGE, .07)
def a_content(state, fmt4=False):
    """(time cells with level, strip cells with level, title or None)"""
    T, S, title = [], [], None
    if state == 'standby': txt = '21:47'
    else: txt = '03:13' if fmt4 else '3:13'
    c, w = cells(txt); off = (33 - w) // 2
    for col, row in c:
        colon = (txt[2] == ':' and col == 12) if len(txt) == 5 else col == 6
        T.append((col + off, row + 2, .5 if state == 'standby' or (state == 'pause' and colon) else 1))
    if state == 'play':
        c, w = cells('7:46'); S += [(col + 1, row + 2, 1) for col, row in c]
        for i, a in enumerate(WAVE):
            S += [(23 + i, r, 1 if i < 22 else .5) for r in range(6 - a, 6 + a)]
    if state == 'pause': title = 'LUNAR CHOIR'
    return T, S, title
STATUS = [('SOURCE', 44), ('HDR', 84), ('LIGHT', 112), ('STANDBY', 148)]
def a_fig(style, state):
    T, S, title = a_content(state, style == 'glass')
    on = {'play': (1, 1, 1, 0), 'pause': (1, 1, 1, 0), 'standby': (0, 0, 0, 1)}[state]
    d = [f'<defs><linearGradient id="pg{style}{state}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{lighten(ORANGE, .05)}"/><stop offset="1" stop-color="{darken(ORANGE, .06)}"/></linearGradient></defs>',
         f'<rect width="224" height="148" fill="url(#pg{style}{state})"/>',
         '<rect x="28" y="13" width="168" height="76" rx="5" fill="#131417"/>', f'<rect x="32" y="17" width="160" height="62" rx="2.2" fill="{TILE}"/>',
         f'<rect x="32" y="80.6" width="79.2" height="8.4" fill="{TILE}"/><rect x="112.8" y="80.6" width="79.2" height="8.4" fill="{TILE}"/>',
         f'<rect x="20" y="86" width="184" height="6" fill="url(#pg{style}{state})"/><path d="M24 86h176" stroke="#fff" stroke-width=".4" stroke-dasharray="2 2" opacity=".5"/>',
         '<rect x="28" y="104" width="168" height="36" rx="5" fill="#131417"/>', f'<rect x="32" y="108" width="160" height="28" rx="2.2" fill="{TILE}"/>',
         '<g font-family="Michroma,Arial,sans-serif" font-size="3.6" fill="#fff" opacity=".85" letter-spacing=".3"><text x="32" y="9">TIME TILE · 160 × 62</text><text x="32" y="100">SESSION STRIP · 160 × 28</text></g>']
    leg = lambda fill='#fff', op=.8: f'<g font-family="Michroma,Arial,sans-serif" font-size="2.7" fill="{fill}" opacity="{op}" letter-spacing=".2">' + ''.join(f'<text x="{x}" y="76.4">{n}</text>' for n, x in STATUS) + '</g>'
    ttl = lambda fill, extra='': f'<text x="112" y="127.6" text-anchor="middle" font-family="Doto,Consolas,monospace" font-weight="800" font-size="17" textLength="128" lengthAdjust="spacingAndGlyphs" fill="{fill}" {extra}>{title}</text>' if title else ''
    if style == 'pinhole':   # A1: clusters of pin-holes; nothing at all where unlit
        hexo = [(0, 0)] + [(1.25 * math.cos(math.radians(60 * k)), 1.25 * math.sin(math.radians(60 * k))) for k in range(6)]
        hi = ''.join(f'<circle cx="{f1(tx(c) + a)}" cy="{f1(ty(r) + b)}" r=".43" opacity="{1 if l == 1 else .32}"/>' for c, r, l in T for a, b in hexo)
        hi += ''.join(f'<circle cx="{sx(c)}" cy="{sy(r)}" r=".55" opacity="{1 if l == 1 else .3}"/>' for c, r, l in S)
        if title: hi += ttl('#FFF4E6')
        hi += '<g font-family="Michroma,Arial,sans-serif" font-size="2.7" letter-spacing=".2">' + ''.join(f'<text x="{x}" y="76.4" opacity=".8">{n}</text>' for (n, x), o in zip(STATUS, on) if o) + '</g>'
        d.append(glow(hi, sd=.9))
    if style == 'pins':      # A2: raised pins read by their own shadows
        pa, pb = uid(), uid()
        d.append(f'<defs><pattern id="{pa}" x="36.1" y="20" width="4.6" height="4.6" patternUnits="userSpaceOnUse"><circle cx="2.3" cy="2.3" r="1.7" fill="none" stroke="#8f3c1c" stroke-width=".3" opacity=".7"/></pattern>'
                 f'<pattern id="{pb}" x="36" y="110" width="2" height="2" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".72" fill="none" stroke="#8f3c1c" stroke-width=".2" opacity=".7"/></pattern></defs>'
                 f'<rect x="36.1" y="20" width="151.8" height="50.6" fill="url(#{pa})"/><rect x="36" y="110" width="152" height="24" fill="url(#{pb})"/>')
        d.append(f'<rect x="32" y="17" width="3" height="62" fill="#FFE7CF" opacity=".5"/><rect x="32" y="108" width="2" height="28" fill="#FFE7CF" opacity=".5"/>')
        sh = lambda x, y, L, w: f'<line x1="{f1(x)}" y1="{f1(y)}" x2="{f1(x + L)}" y2="{f1(y + L * .22)}" stroke="#4c1806" stroke-width="{w}" stroke-linecap="round" opacity=".82"/>'
        d.append(''.join(sh(tx(c), ty(r), 5.6 if l == 1 else 2.2, 3.4) for c, r, l in T) + ''.join(sh(sx(c), sy(r), 2.5 if l == 1 else .9, 1.44) for c, r, l in S))
        cap = lambda x, y, rr: f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{rr}" fill="#EE8E62"/><path d="M{f1(x - rr * .7)} {f1(y + rr * .7)}A{rr} {rr} 0 0 1 {f1(x + rr * .7)} {f1(y - rr * .7)}" fill="none" stroke="#FFD9BF" stroke-width="{rr * .28}"/>'
        d.append(''.join(cap(tx(c), ty(r), 1.7) for c, r, l in T) + ''.join(cap(sx(c), sy(r), .72) for c, r, l in S))
        if title: d.append(ttl('#4c1806', 'opacity=".9"'))
        d.append(leg() + ''.join((sh(x - 3.6, 75.4, 2.2, 2) + cap(x - 3.6, 75.4, 1)) if o else f'<circle cx="{x - 3.6}" cy="75.4" r="1" fill="none" stroke="#8f3c1c" stroke-width=".3"/>' for (n, x), o in zip(STATUS, on)))
    if style == 'flip':      # A3: bistable discs, white face or body-colour face
        pa, pb = uid(), uid()
        d.append(f'<defs><pattern id="{pa}" x="36.1" y="20" width="4.6" height="4.6" patternUnits="userSpaceOnUse"><circle cx="2.3" cy="2.3" r="2" fill="{darken(ORANGE, .05)}" stroke="#8f3c1c" stroke-width=".3"/></pattern>'
                 f'<pattern id="{pb}" x="36" y="110" width="2" height="2" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".85" fill="{darken(ORANGE, .05)}" stroke="#8f3c1c" stroke-width=".18"/></pattern></defs>'
                 f'<rect x="36.1" y="20" width="151.8" height="50.6" fill="url(#{pa})"/><rect x="36" y="110" width="152" height="24" fill="url(#{pb})"/>')
        w = '#F3EFE7'
        for c, r, l in T:
            if l == 1 or state == 'standby': d.append(f'<circle cx="{f1(tx(c))}" cy="{f1(ty(r))}" r="2" fill="{w}"/>')
            else: d.append(f'<ellipse cx="{f1(tx(c))}" cy="{f1(ty(r))}" rx="2" ry=".55" fill="{w}" transform="rotate(-45 {f1(tx(c))} {f1(ty(r))})"/>')
        d.append(''.join(f'<circle cx="{sx(c)}" cy="{sy(r)}" r=".85" fill="{w}"/>' for c, r, l in S if l == 1 or (c + r) % 2 == 0))
        if title: d.append(ttl(w))
        d.append(leg() + ''.join(f'<circle cx="{x - 3.6}" cy="75.4" r="1.1" fill="{w if o else darken(ORANGE, .05)}" stroke="#8f3c1c" stroke-width=".2"/>' for (n, x), o in zip(STATUS, on)))
    if style == 'glass':     # A4: clear block of ten engraved plates per figure, edge-lit; jewel strip
        d.append(f'<rect x="44" y="20.5" width="136" height="49" rx="2.5" fill="{darken(ORANGE, .16)}"/><rect x="44" y="20.5" width="136" height="49" rx="2.5" fill="none" stroke="#fff" stroke-width=".5" opacity=".55"/>'
                 '<path d="M46 23h132" stroke="#fff" stroke-width="1.2" opacity=".25"/><path d="M46.5 68.3h131" stroke="#FFE9C8" stroke-width=".7" opacity=".8"/>')
        gh = ''
        for st in (0, 6, 14, 20):  # ghost engravings of all ten figures, plus their lamp shadow on the floor
            for cc in range(5):
                for rr in range(7):
                    x, y = tx(st + 4 + cc), ty(rr + 2)
                    gh += f'<circle cx="{f1(x + .9)}" cy="{f1(y + .7)}" r="1.3" fill="#000" opacity=".1"/><circle cx="{f1(x)}" cy="{f1(y)}" r="1.3" fill="#fff" opacity=".13"/>'
        d.append(gh)
        d.append(glow(''.join(f'<circle cx="{f1(tx(c))}" cy="{f1(ty(r))}" r="1.5" opacity="{1 if l == 1 else .34}"/>' for c, r, l in T), sd=1.1))
        pb = uid()
        d.append(f'<defs><pattern id="{pb}" x="36" y="110" width="2" height="2" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".72" fill="#7d3317"/><circle cx=".75" cy=".75" r=".22" fill="#fff" opacity=".8"/></pattern></defs><rect x="36" y="110" width="152" height="24" fill="url(#{pb})"/>')
        d.append(glow(''.join(f'<circle cx="{sx(c)}" cy="{sy(r)}" r=".72" opacity="{1 if l == 1 else .32}"/>' for c, r, l in S) + (ttl('#FFF4E6') if title else ''), sd=.8))
        d.append(leg() + ''.join(f'<circle cx="{x - 3.6}" cy="75.4" r="1" fill="#7d3317"/>' + (glow(f'<circle cx="{x - 3.6}" cy="75.4" r="1"/>', sd=.6) if o else f'<circle cx="{x - 3.9}" cy="75.1" r=".3" fill="#fff"/>') for (n, x), o in zip(STATUS, on)))
    names = {'play': 'playing', 'pause': 'paused', 'standby': 'standby'}
    return f'<svg viewBox="{AVB}" role="img" aria-label="{style} display, {names[state]}">{"".join(d)}</svg>'

def note(x, y, text, x2=None, y2=None, anchor='start'):
    s = f'<text x="{x}" y="{y}" text-anchor="{anchor}">{text}</text>'
    if x2 is not None: s += f'<path d="M{x + (2 if anchor == "start" else -2)} {y + 1.6}L{x2} {y2}" stroke="#7d868d" stroke-width=".35" fill="none"/>'
    return s
def a_section(style):
    O, d = ORANGE, ['<rect width="224" height="148" fill="#101214"/>', '<text x="8" y="12" font-family="Michroma,Arial,sans-serif" font-size="3.6" fill="#969EA4" letter-spacing=".3">SECTION · NOT TO SCALE</text>']
    t = []
    if style == 'pinhole':
        lit = (78, 82, 86, 118, 122, 126, 130)
        d.append(f'<path d="M16 62H208V82H170V64.6H54V82H16Z" fill="{O}"/><rect x="56" y="66" width="112" height="4" fill="#efe9dd" opacity=".55"/><rect x="56" y="76" width="112" height="3" fill="#20392c"/>')
        for hx in range(62, 166, 4):
            on = hx in lit
            d.append(f'<path d="M{hx} 62v2.6" stroke="{"#fff" if on else "#5a2410"}" stroke-width=".6"/><rect x="{hx - 1}" y="74" width="2" height="2" fill="{"#fff" if on else "#59605f"}"/>')
            if on: d.append(f'<path d="M{hx - .3} 62L{hx - 5} 40H{hx + 5}L{hx + .3} 62Z" fill="#FFE2B8" opacity=".22"/><path d="M{hx} 74V66" stroke="#FFE2B8" stroke-width=".5" opacity=".7"/>')
        t = [note(16, 30, 'Lit: light leaves through laser-drilled holes', 79, 46), note(16, 100, 'Unlit: unbroken anodised metal, nothing to see', 62, 63),
             note(16, 112, 'Plate milled from below to a thin skin', 56, 64), note(120, 100, 'Diffuser', 150, 69), note(120, 112, 'One emitter per dot', 146, 76)]
    if style == 'pins':
        d.append(f'<rect x="16" y="64" width="192" height="18" fill="{O}"/><path d="M16 64V46H52V58H44V64Z" fill="{O}"/><rect x="45" y="58.5" width="6" height="3" fill="#FFE7CF"/><path d="M51 59L208 50V64H60Z" fill="#FFE2B8" opacity=".16"/>')
        for i, rise in enumerate((0, 0, 8, 8, 0, 8, 4, 0)):
            x = 72 + i * 15
            if rise: d.append(f'<path d="M{x + 7} {64 - rise}L{x + 7 + rise * 3.2} 64H{x + 7}Z" fill="#000" opacity=".6"/>')
            d.append(f'<rect x="{x}" y="{64 - rise}" width="7" height="{26 + rise}" fill="#EE8E62" stroke="#5a2410" stroke-width=".3"/><rect x="{x - 1}" y="90" width="9" height="5" fill="#6b7379"/>')
            if rise: d.append(f'<path d="M{x} {64 - rise}v{rise}" stroke="#FFE7CF" stroke-width=".9"/>')
        t = [note(16, 30, 'Hidden strip under the pocket lip: light skims the tile', 48, 58), note(120, 40, 'Raised pin: lit flank, long shadow', 112, 55),
             note(16, 112, 'Flush pin: no shadow, disappears', 75, 66), note(120, 112, 'Half height: half the shadow', 165, 62), note(16, 124, 'One lifter per pin, below the plate', 76, 93)]
    if style == 'flip':
        d.append(f'<path d="M16 60H36V68H188V60H208V92H16Z" fill="{O}"/>')
        for i, st in enumerate((1, 1, 0, 2, 0, 1, 0)):
            x = 52 + i * 20; rot = {0: 0, 1: 180, 2: -58}[st]
            d.append(f'<g transform="rotate({rot} {x} 63)"><rect x="{x - 8}" y="61.6" width="16" height="1.4" fill="{darken(O, .05)}"/><rect x="{x - 8}" y="63" width="16" height="1.4" fill="#F3EFE7"/></g><circle cx="{x}" cy="63" r="1" fill="#131417"/><rect x="{x - 3}" y="72" width="6" height="7" fill="#6b7379"/>')
        t = [note(16, 30, 'White matt face up: a dot', 52, 60), note(96, 30, 'Mid-flip, about 60 ms', 112, 54), note(150, 44, 'Body colour up: gone', 172, 60),
             note(16, 112, 'A magnetic pulse flips the disc; it then holds its', 53, 80), note(16, 118.5, 'state with no power and makes no light.')]
    if style == 'glass':
        d.append(f'<rect x="16" y="46" width="38" height="52" fill="{O}"/><rect x="170" y="46" width="38" height="52" fill="{O}"/><rect x="54" y="88" width="116" height="10" fill="{darken(O, .16)}"/>')
        for i in range(10):
            y = 48 + i * 3.9; on = i == 3
            d.append(f'<rect x="60" y="{f1(y)}" width="108" height="3" fill="{"#FFE9C8" if on else "#cfe6ff"}" opacity="{.42 if on else .1}"/><rect x="60" y="{f1(y)}" width="108" height="3" fill="none" stroke="#cfe6ff" stroke-width=".25" opacity=".45"/><rect x="55.5" y="{f1(y + .3)}" width="3.5" height="2.4" fill="{"#fff" if on else "#59605f"}"/>')
            if on: d.append(''.join(f'<circle cx="{x}" cy="{f1(y + 1.5)}" r="1.1" fill="#fff"/><path d="M{x} {f1(y)}V36" stroke="#FFE9C8" stroke-width=".5" opacity=".7"/>' for x in range(84, 150, 12)))
        t = [note(16, 28, 'Only the lit plate’s engraved dots catch the light', 96, 60), note(16, 112, 'Ten clear plates per figure, one engraved numeral each', 70, 86),
             note(16, 124, 'One emitter at the edge of each plate', 57, 80), note(130, 136, 'Orange floor: clear, never black glass', 150, 92)]
    d.append(f'<g font-family="Segoe UI,system-ui,sans-serif" font-size="4.4" fill="#d5d9dc">{"".join(t)}</g>')
    return f'<svg viewBox="{AVB}" role="img" aria-label="{style} section">{"".join(d)}</svg>'

# ---------- copy ----------
A = [
 ('A1', 'Pinhole Plate', 'pinhole', 'The numbers are light leaking through the metal itself. When nothing is lit there is no display, only the orange tile.',
  ['Playing: 3:13 in clusters of pin-holes; strip shows duration, the played waveform bright and the rest of the song at a third.',
   'Paused: figures hold, the colon breathes at 1 Hz, the strip rewrites into the title (scrolls when long).',
   'Standby: wall clock at a quarter level, drifting; strip is plain metal. Status words exist only while true.'],
  [('Argument', 'This is the purest reading of "barely uses a screen": it removes the window altogether. The dropped frosted panes always showed their rectangle and their ghost dots; here an unlit dot does not exist, so the tile stays monochrome and the figures arrive out of solid metal. Each dot is a cluster of seven holes, so figures sparkle like drilled metal and no longer read as an LED sign. It also gives Night a real light source that spills on the keys below it.'),
   ('Absorbs the status rail', 'SOURCE, HDR, LIGHT, STANDBY are perforated words along the tile’s lower edge. A word is visible only while it is true or has just changed, so the margin rail and its four LEDs go.'),
   ('First objection', '"Holes that small will shimmer or moire on a 4K panel, and a display with no ghost grid gives the eye nothing to hold in standby."'),
   ('Answer', 'The holes are authored on whole device pixels (the existing pixel-aligned rule) as an emission mask, never as geometry, and must pass the burst flicker map before it counts. Standby keeps the quarter-level clock, so there is always one lit thing; the empty tile is the point, and the carriage LED still breathes.'),
   ('Precedent', 'Laser micro-perforated aluminium that hides an indicator until it lights (the sleep light on aluminium notebook computers), and "dead-front" appliance panels that are blank until lit.'),
   ('Godot cost', 'Low. One emission mask and level texture on the tile material plus the existing glow; no new lights or geometry. Estimate, not measured.')]),
 ('A2', 'Shadow Pins', 'pins', 'No emitters at all. Pins rise a millimetre out of the tile and the figures are the shadows they throw.',
  ['Playing: raised pins write 3:13; in the strip, played pins stand full height, the song ahead stands at half height (shorter shadow).',
   'Paused: figures hold, the colon pins bob; the strip’s pins re-form as the title.',
   'Standby: every pin flush, a blank field; the wall clock stands at half height. Status is four single pins beside engraved legends.'],
  [('Argument', 'Information by absence of light, which is exactly what you asked to see explored. The figures are the same orange metal as everything else; you read them only because light skims the tile from a strip hidden under the pocket lip. It makes the display part of the machined object, it moves (pins rising in a wave at a song change), and it is the one idea here that no flat screen could fake without real light and shadow, which is what the renderer is for.'),
   ('Absorbs the status rail', 'Four pins at the tile’s lower edge with white engraved legends: pin up means true.'),
   ('First objection', '"Shadow on orange is low contrast: unreadable from the armchair, and in Night there is no light to cast it."'),
   ('Answer', 'The figures are 32 mm tall and their shadows merge into solid strokes about 5 mm wide, darker than any ink on the object. The tile carries its own skimming strip (a registry level, hidden source, no visible point light), so the angle is fixed whatever the room light does; in Night that strip is what remains on, and the display becomes a lit patch with dark figures. Contrast gets a measured target on the TV before it is kept.'),
   ('Precedent', 'Pinscreen animation (Alexeïeff and Parker), where pictures are nothing but pin shadows under raking light; refreshable braille pin displays; MIT’s inFORM shape display.'),
   ('Godot cost', 'Medium. About 1,300 instanced pins with per-pin height, plus one small shadow-casting light with sharp contact shadows; the shadow quality is the risk. Estimate, not measured.')]),
 ('A3', 'Flip Field', 'flip', 'A field of small discs, white on one face and body colour on the other. A dot is a disc that has turned over.',
  ['Playing: white discs write 3:13 in the 5×7 figures; the strip shows the played waveform solid and the rest of the song as a half-tone.',
   'Paused: the colon discs flip each second (two shown mid-flip); the strip flips over, left to right, into the title.',
   'Standby: the clock stays in full white (it is print, there is nothing to dim) and drifts; the strip is blank body colour.'],
  [('Argument', 'A mechanical, bistable display that needs no light and no power to hold a figure, so it behaves like the engraved white legends everywhere else on the object, except that it rewrites itself. The motion is the reward: seconds tick as a few discs turning, a song change is a wave rolling across the strip. It keeps the kept 5×7 dot figures exactly, and unflipped discs give the tile a fine machined texture instead of a ghost grid.'),
   ('Absorbs the status rail', 'Four discs with pad-printed legends on the tile’s lower edge.'),
   ('First objection', '"Flip-dots are a bus sign: coarse and retro, and real ones are 10 mm, not 2 mm. And with no light of its own it dies at Night."'),
   ('Answer', 'The scale is deliberately finer than any manufactured flip-disc and we say so; what is taken is the mechanism, in the object’s own colour and finish, so it reads as jewellery and not signage. White matt discs are the highest-albedo thing on the object, so they are the last thing to disappear as light falls; every Night concept on this board leaves enough light on the tile, and B4 would add the same hidden skimming strip as A2.'),
   ('Precedent', 'Electromagnetic flip-disc (flip-dot) signs on buses and station departure boards, and their recent use in kinetic wall art.'),
   ('Godot cost', 'Low. About 1,300 instanced discs with a per-disc flip angle animated in the shader; no lights. Estimate, not measured.')]),
 ('A4', 'Glass Stack', 'glass', 'Time floats inside a clear block of engraved glass plates lit from the edge; the strip is a row of glass jewels set in the metal.',
  ['Playing: 03:13, each numeral glowing at its own depth among the faint engravings of the other nine; jewels show duration and waveform.',
   'Paused: numerals hold, the colon plate breathes; the jewels spell the title.',
   'Standby: the block is clear over its orange floor with a quarter-level clock; unlit jewels still glint under the lamp.'],
  [('Argument', 'The only concept that adds a material: clear glass over the orange floor, so the tile gains depth where everything else is surface. Ten plates per figure, each engraved with one numeral in the kept round dots; the unlit nine stay faintly visible, which produces the ghost-dot look as a physical fact. In the hero view the seconds step toward and away from you. The strip needs free content, so it uses a matching technique: glass light-pipe ends, like jewels, that catch the lamp even when off.'),
   ('Absorbs the status rail', 'Four jewels with engraved legends on the tile’s lower edge.'),
   ('First objection', '"Black glass was already dropped, and from straight above the depth is invisible, so it is just another glowing digit."'),
   ('Answer', 'It is clear glass on an orange floor, not a black window: unlit, you look through it at the body colour. Top-down, depth still reads because the lamp throws each engraved plate’s dots onto the floor at a different offset and the deeper numerals glow softer; per-plate level is a registry value so 0 and 9 match. If the top-down depth does not read on the TV, the concept fails its test and is dropped whole.'),
   ('Precedent', 'Edge-lit stacked numeral indicators used in instruments before and alongside Nixie tubes; jewel pilot lights on valve amplifiers; light pipes on equipment panels.'),
   ('Godot cost', 'Medium. 40 transparent plates plus one glass block and about 900 jewel instances; transparency sorting and an honest floor shadow are the risk. Estimate, not measured.')]),
]
B = [
 ('B1', 'Low Sun', rig_sun, 'Night is the same lamp, set almost to the horizon: light skims the object and every machined edge throws a long shadow.',
  ['Dusk (the middle): the lamp at 18°, shadows three times the height of each part.', 'Night: the lamp at 6°; top faces fall to a deep brown, every edge facing the light is a bright line.', 'Hero view, Night.'],
  [('Argument', 'The dropped Night erased the object and kept its outline. This does the opposite: it removes the light from the flat faces and keeps it on the form. Tiles, keys, the tower’s rings, the 0.8 mm shoulder and the engravings are all relief, and relief is what skimming light is for. The record becomes the hero: one long bowtie of warm light across the grooves.'),
   ('In between', 'One dial, the lamp’s height: 60° is Lit, 18° is Dusk, 6° is Night, with colour warming and level falling as it sinks. Every position in between is a valid picture, so the user really can choose anywhere from Lit to Night.'),
   ('First objection', '"At 6° the flat plate gets almost no light, so most of the picture is dark brown again, and the long shadows will crawl and band."'),
   ('Answer', 'Dark brown with lit edges is still an object: the slab, pocket and tower keep their bodies and the ground carries the full silhouette as a shadow. A floor level (registry) keeps top faces from reaching black. Shadow quality is tested on a burst capture at 6° before the concept counts; if it bands, the floor of the dial rises until it does not.'),
   ('Precedent', 'Raking light as used in conservation photography of coins, paintings and inscriptions to reveal relief; a room at the last minutes of sunset.'),
   ('Godot cost', 'Low. The existing key light at a low angle; needs longer, finer shadow range. No new lights. Estimate, not measured.')]),
 ('B2', 'Bar Lamp', rig_bar, 'One shaded lamp, out of frame, drops a pool of warm light on the controls; the record half falls away into the dark.',
  ['Dusk (the middle): a wide pool, the whole object still inside it.', 'Night: the pool closes to the tower and pocket; the record survives as a dim disc and a warm highlight.', 'Hero view, Night.'],
  [('Argument', 'This is the hi-fi bar: a counter, one low lamp, the rest of the room gone. The object is fully there where the light is and honestly dark where it is not, which reads as a thing in a room and not a diagram. It puts the light where the hands and the information are, and the record edge sliding into darkness is the frame-worthy part.'),
   ('In between', 'Two linked values on one dial: the lamp’s dimmer and the width of its shade. Lit is the wide, bright end; Night the narrow, dim end; Dusk sits between. A second, optional control moves where the pool falls.'),
   ('First objection', '"Half the object in the dark is the dropped Night again, and the lamp you never see is a cheat."'),
   ('Answer', 'Nothing here is an outline: the dark half still receives the pool’s fall-off (a level floor in the registry) and the record shows a real highlight from the lamp. The source is a real spot light just outside the frame at a stated position, so shadows and reflections come from it; the hero view may show its glow at the frame edge but never a bulb.'),
   ('Precedent', 'A single shaded pendant over a bar counter or a billiard table; the pool of a desk lamp in an otherwise dark room.'),
   ('Godot cost', 'Low. One shadowed spot light with a soft cone; cheaper than the Lit rig. Estimate, not measured.')]),
 ('B3', 'Moon Window', rig_moon, 'Cool light through a window that is never shown: four soft panes lie across the object and the surface, and the displays glow warm against them.',
  ['Dusk (the middle): the warm lamp half down, the panes just visible.', 'Night: only the cool panes; mullion shadows cross the record and the plate.', 'Hero view, Night.'],
  [('Argument', 'It keeps the whole object visible at low level, in a colour that is unmistakably night, without a room: the window exists only as the shape of its light. Warm figures on a cool object give the display its strongest contrast of the four. The panes can creep a few millimetres a minute, a slow true motion for a picture watched for hours.'),
   ('In between', 'A cross-fade of two real lights on one dial: the warm lamp falls as the cool window rises, with a blue-hour middle where both are at half and the panes are faint. Any point between is usable.'),
   ('First objection', '"A window pattern is a room by the back door, and blue moonlight on orange metal turns it muddy brown."'),
   ('Answer', 'No wall, frame or view is ever drawn; the staging stays surface and light. The moon is set as a pale neutral-cool white, not saturated blue, so orange stays orange at low level, and its hue and level are registry values to be judged on the TV. If it reads as a room, the mullions go and it remains one soft cool key.'),
   ('Precedent', 'Window gobos in film and theatre lighting, where a cut-out pattern stands in for a window that is not on set.'),
   ('Godot cost', 'Low to medium. One shadowed spot light with a projector texture (Forward+), plus the dimmed lamp. Estimate, not measured.')]),
 ('B4', 'Afterglow', rig_glow, 'No room light at all. The slab floats on a rim of light from underneath, and its own displays light the metal around them.',
  ['Dusk (the middle): the lamp at half, under-glow and spill coming up.', 'Night: a dark slab on a warm halo; time, strip, carriage and platter gap each light their surroundings.', 'Hero view, Night.'],
  [('Argument', 'The object lights itself, physically: the hidden feet and the black band already make it float, so a light under the slab gives it an outline made of lit ground, and each display becomes a small lamp for the tiles, keys and record beside it. It is the quietest Night and the one where the time is most legible.'),
   ('In between', 'The room lamp fades while the object’s own lights hold steady, so they emerge as the room dims, the way instrument lights do at dusk. One dial; under-glow level is a second, optional one.'),
   ('First objection', '"A black rectangle with a glow round it is still the object vanishing, and it only works if the display emits light (A2 and A3 do not)."'),
   ('Answer', 'The halo shows the whole footprint and its height above the ground, the spill shows real metal, and a faint sky level (registry) keeps the top faces a few per cent above black. With a non-emitting display the tile’s hidden skimming strip supplies the spill instead. This concept also layers under B1, B2 or B3 as a switch, like the kept Night switches.'),
   ('Precedent', 'Furniture and plinths lit from beneath so they appear to float; a car’s instrument panel at night, lit only by itself.'),
   ('Godot cost', 'Highest of the four. Light from emissive strips and displays needs real-time global illumination or several clipped lights; must be proven at 60 fps. Estimate, not measured.')]),
]
C = [
 ('C1', 'Colour Paper', 'ink', 'A seamless sheet of matt colour, chosen once per edition by us, never by the cover.',
  ['Lit: Signal orange on ink blue, the only staging its shadow.', 'Night (shown with B2’s lamp as a stand-in): the paper takes the pool and fades evenly.', 'Hero view, Lit.'],
  [('Argument', 'What was ugly was the changing, cover-derived colour, not colour itself: a saturated object wants a considered opposite. Each edition gets one authored ground, tuned on the TV and then fixed, so every song looks as composed as the best one did. Matt paper has no texture to compete with the engraving and takes shadows and light pools cleanly.'),
   ('The palette', 'PALETTE'),
   ('First objection', '"A fixed colour is the old ground with the dial removed; it will bore, and some album labels will still clash with it."'),
   ('Answer', 'The label is 76 mm of a 640 mm object and sits on black vinyl, so it never touches the ground colour. Variety comes from the five editions and from the light (Lit to Night), which changes the paper far more than hue did. A second authored ground per edition can be added to the registry without changing the rule: authored, never derived.'),
   ('Precedent', 'Seamless colour paper backdrops in product and still-life photography.'),
   ('Godot cost', 'Lowest. A matt plane with one colour per edition. Estimate, not measured.')]),
 ('C2', 'Bar Top', 'timber', 'The instrument sits on a dark oiled timber counter: long boards, quiet grain, a surface with a history.',
  ['Lit: grain runs left to right under the slab; the shadow falls across the boards.', 'Night (B2’s lamp as a stand-in): the pool picks out the grain near the controls.', 'Hero view, Lit (the oil finish’s soft reflections are not drawn here).'],
  [('Argument', 'The mood you named is a hi-fi bar, and this is its counter. A real material gives the light something to do that paper cannot: grain catches skimming light in B1, the oil finish holds a soft reflection of the displays in the hero view, and machined orange against dark wood is a pairing with a long history in hi-fi. It works for every edition without a palette.'),
   ('First objection', '"Wood under a turntable is the most ordinary product shot there is, and grain will fight the engraving and shimmer."'),
   ('Answer', 'The boards are wide, dark and low in contrast (a registry range), closer to a shadow with texture than to a wood sample, and nothing else of the bar is shown. Grain is authored at a scale the 4K panel resolves and must pass the flicker map with the camera drift on. The material is a slot: honed dark stone or wool felt can sit in it under the same rule.'),
   ('Precedent', 'A timber bar counter; turntables and receivers of the 1970s set on or in dark wood.'),
   ('Godot cost', 'Low to medium. One textured plane with normal and roughness maps; soft reflections in the hero view cost more. Estimate, not measured.')]),
 ('C3', 'Bone', 'bone', 'A pale, warm mineral ground. The object’s shadow is the only staging, and the orange is the only colour.',
  ['Lit: the full shadow reads on the pale ground; the slab is the darkest and most saturated thing.', 'Night (B2’s lamp as a stand-in): the ground becomes the brightest thing; its level is capped.', 'Hero view, Lit.'],
  [('Argument', 'The most frame-worthy still: one saturated object on a quiet warm white, like a print. Every edition colour works on it, every engraving and edge is at maximum contrast, and a pale ground is the best receiver for everything in theme B: under-glow, window panes and long shadows all show at full strength. It is warm bone, not the neutral grey you ruled out.'),
   ('First objection', '"A bright ground on a 50-inch TV in a dark room is a lamp in your face, and Night cannot be dark."'),
   ('Answer', 'The ground’s level follows the Lit-to-Night dial and has a ceiling in nits (registry), so at Night it falls to a dim warm field while keeping its hue; mini-LED handles the gradient. If the capped Night still glares from the armchair, the Night end of the dial swaps to the ground’s dark counterpart, authored the same way as C1.'),
   ('Precedent', 'Objects photographed on honed limestone or plaster; a gallery plinth.'),
   ('Godot cost', 'Lowest. A matt plane; the shadow quality it exposes is the real cost. Estimate, not measured.')]),
 ('C4', 'Same Colour', 'same', 'The ground is the object’s own colour. The instrument is separated from it only by its shadow, its black band and its edges.',
  ['Lit: orange on orange; the shadow and the 6 mm black band draw the outline.', 'Night (B2’s lamp as a stand-in): object and ground sink together.', 'Hero view, Lit: the floating band becomes a dark line all round.'],
  [('Argument', 'The object is already monochrome by rule (every part in the edition’s anodise), and this takes that rule to the edge of the screen. It is the boldest image here, pure 1970s colour field, and it makes the black record, the white ink and the one red dot the only other colours in the picture. Each edition floods the whole TV with its colour.'),
   ('First objection', '"The object disappears into its background, and a full screen of saturated orange for hours is tiring."'),
   ('Answer', 'It is separated by real things, not a contrast trick: the 40 mm shadow, the floating black band, the lit shoulder and a ground set a registry step darker and more matt than the anodise. Fatigue is answered by the Lit-to-Night dial, which lowers the field with the light, and by the editions; whether the outline holds from the armchair is the test that keeps or drops it.'),
   ('Precedent', 'Tone-on-tone product photography, where an object sits on a ground of its own colour and reads by shadow alone.'),
   ('Godot cost', 'Lowest. A matt plane tied to the edition colour. Estimate, not measured.')]),
]
PAL = [('Signal orange', ORANGE, 'Ink', '#13233B'), ('Cobalt', '#2C4FA8', 'Bone', '#E4DCCB'), ('Sage', '#8FA189', 'Aubergine', '#33202E'),
       ('Dusty rose', '#C98F8B', 'Bottle', '#1C362D'), ('Teal', '#2A8583', 'Oxblood', '#4E1C1A')]
def palette():
    return '<span class="pal">' + ''.join(f'<span class="chip" style="background:{g}"><i style="background:{e}"></i></span><span class="pl">{en} on {gn}</span>' for en, e, gn, g in PAL) + '</span> Proposed pairs; the edition colours here are approximations and every value is to be tuned on the TV.'

def card(cid, name, pitch, figs, rows):
    f = ''.join(f'<figure>{s}<figcaption>{c}</figcaption></figure>' for s, c in figs)
    r = ''.join(f'<dt>{k}</dt><dd>{palette() if v == "PALETTE" else v}</dd>' for k, v in rows)
    return f'<article id="{cid}"><header><span class="no">{cid}</span><h3>{name}</h3></header><p class="pitch">{pitch}</p><div class="figs">{f}</div><dl>{r}</dl></article>'

T, H = Top(), Hero()
out = []
out.append('<h2 id="sA">A · Time and song display that barely uses a screen</h2><p class="lede">Replaces the frosted dot windows (16) and gives the time content (17) a new execution; each one also absorbs the dropped status rail (14). Every sketch is the pocket’s top row (160 × 62 mm) and the session strip (160 × 28 mm) seen from above, as on the TV, at about twice the size they have on the 50-inch screen. Figures are the kept 5×7 round-dot set, 32 mm tall, the same height as today.</p>')
for cid, name, style, pitch, caps, rows in A:
    figs = [(a_fig(style, s), c) for s, c in zip(('play', 'pause', 'standby'), caps)] + [(a_section(style), 'How it is made, in section.')]
    out.append(card(cid, name, pitch, figs, rows))
out.append('<h2 id="sB">B · Night where the instrument is still an object</h2><p class="lede">Replaces the dropped Night (30) and the dusk fader (13), and treats Lit, Dusk and Night as points on one continuous choice (32). No light source is ever visible. Each card shows the middle of the range and the Night end from above, then the Night end in the hero view. The ground is C1’s ink paper and the display is a plain glowing stand-in, so only the light changes between cards. The existing Lit lamp is the bright end in all four.</p>')
for cid, name, rig, pitch, caps, rows in B:
    figs = [(full(T, 'ink', rig, .5, f'{name}, dusk, top'), caps[0]), (full(T, 'ink', rig, 1, f'{name}, night, top'), caps[1]), (full(H, 'ink', rig, 1, f'{name}, night, hero'), caps[2])]
    out.append(card(cid, name, pitch, figs, rows))
out.append('<h2 id="sC">C · What the instrument sits on</h2><p class="lede">Replaces the cover-coloured ground (4) and is a first input to the atmosphere session (33): nothing here is taken from the album cover. Surface and light only, no rooms. Each card shows Lit and a Night from above, then Lit in the hero view. The Night uses B2’s lamp as a stand-in so the grounds can be compared under the same light.</p>')
for cid, name, g, pitch, caps, rows in C:
    figs = [(full(T, g, rig_none, 0, f'{name}, lit, top'), caps[0]), (full(T, g, rig_bar, 1, f'{name}, night, top'), caps[1]), (full(H, g, rig_none, 0, f'{name}, lit, hero'), caps[2])]
    out.append(card(cid, name, pitch, figs, rows))

PICKS = '''<h2 id="sP">My picks as art director</h2><article><dl>
<dt>A · A1 Pinhole Plate</dt><dd>It answers your note most directly (no window, no ghost grid, light out of solid metal), costs the least, and is the only display here that also feeds Night with real spill. A2 Shadow Pins is the bolder runner-up and worth a prototype if its contrast measures well.</dd>
<dt>B · B1 Low Sun</dt><dd>It makes Lit, Dusk and Night one physical dial with no seams, and it lights exactly what this object has most of: machined relief. I would keep B4’s under-glow as a switch on top of it.</dd>
<dt>C · C1 Colour Paper</dt><dd>It keeps the punch the orange had on a strong ground while removing the cause of the ugliness, which was the cover choosing the colour. C3 Bone is the runner-up, as the best receiver for B’s shadows.</dd>
</dl></article>
<h2>What these sketches are and are not</h2><article><p>Flat drawings in the object’s real proportions (640 × 384 mm slab from SPEC.md, both cameras from one model), made to choose directions before any 3D. Light is drawn by hand to show intent: shadows, pools and spill are placed where a real light at the stated position would put them, but nothing here is simulated, and no frame rate or contrast figure has been measured. The window panes in B3 are drawn on the ground plane only. Edition colours other than Signal orange are approximations. Keep or drop each card in chat by its number.</p></article>'''

CSS = ''':root{--bg:#0F1113;--s:#171A1D;--ink:#E5E7E8;--mu:#969EA4;--line:#2B3035;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "Segoe UI",system-ui,sans-serif;overflow-wrap:break-word}
main{max-width:1500px;margin:0 auto;padding:24px 16px 80px}
h1{font-weight:500;margin:0 0 4px} .lede{color:var(--mu);max-width:110ch;margin:6px 0}
nav{position:sticky;top:0;background:var(--bg);padding:8px 0;display:flex;gap:6px 14px;flex-wrap:wrap;border-bottom:1px solid var(--line);z-index:2;font-size:14px}
nav a{color:var(--ink);text-decoration:none;font-weight:600} nav span{color:var(--mu)}
h2{margin:44px 0 10px;font-weight:500;letter-spacing:.06em;text-transform:uppercase;font-size:14px;color:var(--mu);border-bottom:1px solid var(--line);padding-bottom:6px;scroll-margin-top:48px}
article{background:var(--s);border:1px solid var(--line);border-radius:6px;padding:14px;margin:12px 0;scroll-margin-top:48px}
header{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap} h3{margin:0;font-size:20px;font-weight:600}
.no{font:600 22px ui-monospace,Consolas,monospace;color:#E8855E}
.pitch{font-size:17px;margin:6px 0 10px;max-width:100ch}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(560px,100%),1fr));gap:10px}
figure{margin:0;min-width:0} svg{width:100%;height:auto;display:block;border-radius:3px;background:#000}
figcaption{color:var(--mu);font-size:13px;margin-top:4px}
dl{display:grid;grid-template-columns:11rem minmax(0,1fr);gap:8px 16px;margin:14px 0 2px}
dt{color:var(--mu);font-weight:600;font-size:13px;letter-spacing:.04em;text-transform:uppercase;padding-top:2px} dd{margin:0;max-width:105ch}
@media(max-width:720px){dl{grid-template-columns:1fr;gap:2px 0} dd{margin-bottom:8px}}
.pal{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin-bottom:6px}
.chip{display:inline-flex;width:64px;height:40px;border-radius:3px;align-items:center;justify-content:center;border:1px solid var(--line)}
.chip i{display:block;width:34px;height:20px;border-radius:2px;box-shadow:2px 2px 3px rgba(0,0,0,.45)} .pl{font-size:13px;color:var(--mu);margin-right:8px}'''
nav = ''.join(f'<span>{t}</span>' + ''.join(f'<a href="#{c[0]}">{c[0]} {c[1]}</a>' for c in L) for t, L in (('A', A), ('B', B), ('C', C))) + '<a href="#sP">Picks</a>'
html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Idea Board 1</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Doto:wght@800&family=Michroma&display=swap">
<style>{CSS}</style></head><body><main>
<h1>Idea board 1 · after review round 1</h1>
<p class="lede">Twelve argued concepts for the three things you dropped: the display (A), Night (B) and the ground (C). Four per theme, chosen to differ from each other. Each card has its sketches, the argument, the first objection it has to survive with its answer, a real precedent, and what it would cost in the Godot renderer against the 60 fps floor. Everything you kept (composition, cantilever, tile pocket, keys, knobs, the 5×7 figures, the session strip’s content) is drawn unchanged.</p>
<nav>{nav}</nav>
{"".join(out)}
{PICKS}
</main></body></html>'''
open(os.path.join(HERE, 'ideas-1.html'), 'w', encoding='utf-8').write(html)
print(len(html))
