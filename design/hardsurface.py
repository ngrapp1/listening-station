# Hard-surface geometry for the Unreal model (owner, 17 October 2026: ground-up
# model pass, code-built). Curved surfaces (walls, fillets, chamfers) are 2D
# profiles swept around a circle or a rounded rectangle: even quads, with
# segment length set by CHORD_MM so no facet shows at 4K. Flat faces (with or
# without holes) are filled by a constrained Delaunay triangulation seeded on
# inward rings whose spacing grows toward the inside: fine at the edges, coarse
# in the middle, no slivers and no poles.
# Plinth millimetres in, Blender metres out (x right, y away, z up).
#   exec(open(r"C:/dev/listening-station/design/hardsurface.py").read())
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

MM = 0.001
CHORD_MM = globals().get("CHORD_MM") or 0.25      # longest segment on a curve (one 4K pixel is ~0.2 mm)
SMOOTH_DEG = 35.0                                  # edges sharper than this shade hard
CAP_SLOPE = 0.3                                    # flat caps: seed spacing grows by this per mm from the nearest edge
CAP_MAX_MM = 12.0                                  # largest seed spacing on a flat cap
ASPECT = 4.0                                       # longest quad side over its shortest, on sweeps


def n_arc(length_mm, minimum=8):
    return max(minimum, math.ceil(length_mm / CHORD_MM))


# ------------------------------------------------------------------ paths
# path(inset) -> closed loop of (x, y) in mm, moved inward by inset, with the
# same number of points for every inset (so sweeps make quads).

def circle(cx, cy, r, n=None):
    n = n or n_arc(2 * math.pi * r, 32)
    def path(inset=0.0):
        rr = max(r - inset, 1e-4)
        return [(cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
    path.depth = r
    return path


def rrect(cx, cy, w, d, r):
    """Rounded rectangle centred at (cx, cy), w x d, corner radius r. Inset
    copies shrink the corner radius with the inset (never below 0)."""
    r = min(r, w / 2, d / 2)
    k = n_arc(math.pi / 2 * max(r, 0.5), 4)
    mx = n_arc(w - 2 * r, 1) if w - 2 * r > 1e-6 else 0     # fully rounded ends have no straight edge
    my = n_arc(d - 2 * r, 1) if d - 2 * r > 1e-6 else 0
    def path(inset=0.0):
        ww, dd, rr = w - 2 * inset, d - 2 * inset, max(r - inset, 0.0)
        corners = ((cx + ww / 2 - rr, cy + dd / 2 - rr, 0), (cx - ww / 2 + rr, cy + dd / 2 - rr, 90),
                   (cx - ww / 2 + rr, cy - dd / 2 + rr, 180), (cx + ww / 2 - rr, cy - dd / 2 + rr, 270))
        pts = []
        for ci, (ox, oy, a0) in enumerate(corners):
            for i in range(k):
                a = math.radians(a0 + 90 * i / k)
                pts.append((ox + rr * math.cos(a), oy + rr * math.sin(a)))
            a = math.radians(a0 + 90)
            sx, sy = ox + rr * math.cos(a), oy + rr * math.sin(a)
            nxt = corners[(ci + 1) % 4]
            ex, ey = nxt[0] + rr * math.cos(a), nxt[1] + rr * math.sin(a)
            m = mx if ci % 2 == 0 else my
            pts += [(sx + (ex - sx) * j / m, sy + (ey - sy) * j / m) for j in range(m)]
        return pts
    path.depth = min(w, d) / 2
    return path


def resample(pts, spacing):
    """Even points every `spacing` mm along a closed polyline."""
    segs = list(zip(pts, pts[1:] + pts[:1]))
    total = sum(math.dist(a, b) for a, b in segs)
    n = max(3, round(total / spacing))
    out, acc, si = [], 0.0, 0
    for i in range(n):
        t = total * i / n
        while acc + math.dist(*segs[si]) < t and si < len(segs) - 1:
            acc += math.dist(*segs[si])
            si += 1
        a, b = segs[si]
        L = math.dist(a, b) or 1.0
        u = (t - acc) / L
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


# ----------------------------------------------------------------- builders

class Builder:
    """One mesh: rings of vertices, quads between them, graded flat caps."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mi = 0                     # material slot for faces created next

    def ring(self, pts, z):
        return [self.bm.verts.new((x * MM, y * MM, z * MM)) for x, y in pts]

    def bridge(self, a, b):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            if (a[i].co - b[i].co).length < 1e-9 and (a[j].co - b[j].co).length < 1e-9:
                continue
            try:
                self.bm.faces.new((a[i], a[j], b[j], b[i])).material_index = self.mi
            except ValueError:
                pass

    def sweep(self, path, profile):
        """Profile [(inset_mm, z_mm), ...] around path; returns the rings.
        Long profile segments are split so quads stay within ASPECT:1."""
        fine = [profile[0]]
        for (i0, z0), (i1, z1) in zip(profile, profile[1:]):
            k = max(1, math.ceil(math.hypot(i1 - i0, z1 - z0) / (ASPECT * CHORD_MM)))
            fine += [(i0 + (i1 - i0) * t / k, z0 + (z1 - z0) * t / k) for t in range(1, k + 1)]
        rings = [self.ring(path(i), z) for i, z in fine]
        for a, b in zip(rings, rings[1:]):
            self.bridge(a, b)
        return rings

    def cap(self, boundary, path, z, up=True, holes=(), hole_paths=(), height=None):
        """Flat (or gently lifted, via height(x, y)) cap inside `boundary` (a
        ring of verts), leaving `holes` (rings of verts) open. Interior seeds
        are spaced by distance to the nearest edge (fine at edges, growing
        inward) and accepted Poisson-disk style, then triangulated with the
        edges as constraints."""
        bm = self.bm
        loops = [boundary] + list(holes)
        start = max(min((a.co - b.co).length for loop in loops for a, b in zip(loop, loop[1:])) / MM, CHORD_MM)
        spacing = lambda d: min(start + CAP_SLOPE * d, CAP_MAX_MM)
        verts2d = [Vector((v.co.x / MM, v.co.y / MM)) for loop in loops for v in loop]
        outer, inner = verts2d[:len(boundary)], []
        i = len(boundary)
        for h in holes:
            inner.append(verts2d[i:i + len(h)])
            i += len(h)
        bgrid = _Grid(2.0, verts2d)
        # candidates on rings inward from the boundary and outward from holes
        cands = []
        inset = spacing(0)
        while inset < path.depth:
            cands += resample(path(inset), spacing(inset))
            inset += spacing(inset)
        for hp in hole_paths:
            off = spacing(0)
            for _ in range(40):
                cands += resample(hp(-off), spacing(off))
                off += spacing(off)
        scored = []
        for c in cands:
            p = Vector(c)
            if not _inside(outer, p) or any(_inside(h, p) for h in inner):
                continue
            d = bgrid.nearest(p, CAP_MAX_MM * 2)
            hs = spacing(d)
            if d > 0.6 * hs:
                scored.append((hs, p))
        scored.sort(key=lambda t: t[0])
        acc = _Grid(2.0)
        keep = []
        for hs, p in scored:
            if acc.nearest(p, 0.75 * hs) >= 0.75 * hs:
                acc.add(p)
                keep.append(p)
        flat = [v for loop in loops for v in loop]
        edges, faces, idx = [], [], 0
        for loop in loops:
            n = len(loop)
            edges += [(idx + i, idx + (i + 1) % n) for i in range(n)]
            idx += n
        faces = [list(range(len(boundary)))]
        out = delaunay_2d_cdt(verts2d + keep, edges, faces, 3, 1e-6)
        o_verts, _, o_faces, o_orig = out[0], out[1], out[2], out[3]
        vmap = {}
        for k, co in enumerate(o_verts):
            src = next((i for i in o_orig[k] if i < len(flat)), None)
            vmap[k] = flat[src] if src is not None else bm.verts.new((co.x * MM, co.y * MM, (height(co.x, co.y) if height else z) * MM))
        for f in o_faces:
            vs = [vmap[i] for i in f]
            if len(set(vs)) < 3:
                continue
            c = sum((Vector((v.co.x / MM, v.co.y / MM)) for v in vs), Vector((0, 0))) / len(vs)
            if any(_inside(h, c) for h in inner):
                continue
            try:
                bm.faces.new(vs if up else vs[::-1]).material_index = self.mi
            except ValueError:
                pass

    def finish(self, name, mat=None, uv_box=None):
        """uv_box (x0, y0, x1, y1 mm): planar UVs over that box (printed art);
        otherwise planar UVs at 100 mm per unit (detail maps in Unreal)."""
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4 * MM)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uv = bm.loops.layers.uv.new("UVMap")
        x0, y0, x1, y1 = uv_box or (0.0, 0.0, 100.0, 100.0)
        for f in bm.faces:
            for l in f.loops:
                l[uv].uv = ((l.vert.co.x / MM - x0) / (x1 - x0), (l.vert.co.y / MM - y0) / (y1 - y0))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(SMOOTH_DEG))
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []):
            o.data.materials.append(m)
        return o


class _Grid:
    """Point hash for nearest-distance queries (mm)."""

    def __init__(self, cell, pts=()):
        self.cell, self.cells = cell, {}
        for p in pts:
            self.add(p)

    def add(self, p):
        self.cells.setdefault((int(p.x // self.cell), int(p.y // self.cell)), []).append(p)

    def nearest(self, p, limit):
        """Distance to the nearest point, or `limit` if none within it."""
        best = limit
        k = int(limit // self.cell) + 1
        gx, gy = int(p.x // self.cell), int(p.y // self.cell)
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                for q in self.cells.get((gx + dx, gy + dy), ()):
                    d = (q - p).length
                    if d < best:
                        best = d
        return best


def _inside(poly, p):
    c = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            c = not c
    return c


# ---------------------------------------------------------------- profiles

def fillet_bottom(z0, r):
    """Bottom edge: from (r, z0) on the bottom face round to (0, z0 + r) on the wall."""
    n = n_arc(math.pi / 2 * r, 3)
    return [(r - r * math.sin(math.pi / 2 * i / n), z0 + r - r * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]


def fillet_top(z1, r):
    """Top edge: from (0, z1 - r) on the wall round to (r, z1) on the top face."""
    n = n_arc(math.pi / 2 * r, 3)
    return [(r - r * math.cos(math.pi / 2 * i / n), z1 - r + r * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]


def solid(name, path, z0, z1, top_r=0.0, bottom_r=0.0, mat=None, uv_box=None):
    """A slab (disc, rounded plate) with rounded top and bottom edges: the
    workhorse for platters, panels, buttons, bezels."""
    b = Builder()
    prof = (fillet_bottom(z0, bottom_r) if bottom_r else [(0.0, z0)]) + (fillet_top(z1, top_r) if top_r else [(0.0, z1)])
    prof = [p for k, p in enumerate(prof) if k == 0 or p != prof[k - 1]]
    rings = b.sweep(path, prof)
    b.cap(rings[-1], _inset(path, prof[-1][0]), z1, up=True)
    b.cap(rings[0], _inset(path, prof[0][0]), z0, up=False)
    return b.finish(name, mat, uv_box)


def _inset(path, inset):
    def p(i=0.0):
        return path(inset + i)
    p.depth = path.depth - inset
    return p


def revolved(name, profile, cx, cy, mat=None, terrace_mm=3.0, terrace_slope=0.35, uv_box=None):
    """Solid of revolution about (cx, cy) from a closed profile [(r, z), ...]
    (mm, in order around the section). Steep or narrow runs are swept quads
    (each with its own segment count); wide, gentle runs ("terraces": radial
    extent over terrace_mm, slope under terrace_slope) are graded triangle
    fills lifted to the profile's height, so nothing degenerates toward the
    axis. A profile point at r = 0 closes the solid there."""
    b = Builder()
    profile = [p if len(p) == 3 else (p[0], p[1], 0) for p in profile]
    slot = []
    pts = []
    for p in profile:
        if not pts or p[:2] != pts[-1]:
            pts.append(p[:2])
            slot.append(p[2])
    segs = list(zip(pts, pts[1:]))
    # gentle runs that are wide, or that reach the axis, are terraces
    is_terrace = [abs(z1 - z0) < terrace_slope * abs(r1 - r0) and (abs(r1 - r0) > terrace_mm or min(r0, r1) <= 1e-6)
                  for (r0, z0), (r1, z1) in segs]
    rings = {}

    def ring_at(k, n):
        r, z = pts[k]
        if k not in rings:
            rings[k] = None if r <= 1e-6 else b.ring(circle(cx, cy, r, n)(0), z)
        return rings[k]

    # sweep runs: consecutive non-terrace segments share a segment count
    k = 0
    while k < len(segs):
        if is_terrace[k]:
            k += 1
            continue
        j = k
        while j < len(segs) and not is_terrace[j]:
            j += 1
        run = pts[k:j + 1]
        n = n_arc(2 * math.pi * max(r for r, _ in run), 16)
        fine, fslot = [run[0]], []
        for si, ((r0, z0), (r1, z1)) in enumerate(zip(run, run[1:])):
            m = max(1, math.ceil(math.hypot(r1 - r0, z1 - z0) / (ASPECT * CHORD_MM)))
            fine += [(r0 + (r1 - r0) * t / m, z0 + (z1 - z0) * t / m) for t in range(1, m + 1)]
            fslot += [slot[k + si]] * m
        rs = []
        for i, (r, z) in enumerate(fine):
            if i == 0 and k in rings and rings[k] is not None and len(rings[k]) == n:
                rs.append(rings[k])
            elif r <= 1e-6:
                rs.append(None)
            else:
                rs.append(b.ring(circle(cx, cy, r, n)(0), z))
        rings.setdefault(k, rs[0])
        rings[j] = rs[-1]
        for si, (a, c) in enumerate(zip(rs, rs[1:])):
            if a is not None and c is not None:
                b.mi = fslot[si]
                b.bridge(a, c)
        k = j
    # terraces: graded fills between their end rings, lifted to the profile
    for k, t in enumerate(segs):
        if not is_terrace[k]:
            continue
        (r0, z0), (r1, z1) = t
        a = ring_at(k, n_arc(2 * math.pi * r0, 16))
        c = ring_at(k + 1, n_arc(2 * math.pi * r1, 16))
        outer, inner = (a, c) if r0 > r1 else (c, a)
        ro, ri = max(r0, r1), min(r0, r1)
        zo, zi = (z0, z1) if r0 > r1 else (z1, z0)
        up = (r1 < r0)          # walking inward across a terrace means it faces up (outside of a CCW section)
        b.mi = slot[k]
        h = lambda x, y, ro=ro, ri=ri, zo=zo, zi=zi: zo + (zi - zo) * (ro - math.hypot(x - cx, y - cy)) / (ro - ri) if ro > ri else zo
        b.cap(outer, circle(cx, cy, ro), zo, up=up, holes=[inner] if inner else [],
              hole_paths=[circle(cx, cy, ri)] if inner else [], height=h)
    return b.finish(name, mat, uv_box)


# ------------------------------------------------------------------ quality

def mesh_quality(o):
    """Triangle shape: smallest angle (deg) at the 0.1 and 1 percentiles, and
    the share of triangles under 10 deg."""
    me = o.data
    me.calc_loop_triangles()
    angles = []
    for t in me.loop_triangles:
        a, b, c = (me.vertices[i].co for i in t.vertices)
        def ang(p, q, r):
            u, v = q - p, r - p
            return math.degrees(u.angle(v)) if u.length > 1e-12 and v.length > 1e-12 else 0.0
        angles.append(min(ang(a, b, c), ang(b, c, a), ang(c, a, b)))
    angles.sort()
    k = len(angles)
    return {"tris": k, "p0.1": round(angles[int(k * 0.001)], 1), "p1": round(angles[int(k * 0.01)], 1),
            "under_10deg_%": round(sum(1 for a in angles if a < 10) / k * 100, 3)}


# ------------------------------------------------------------------- tubes

def _catmull(pts, samples_per_mm):
    """Centripetal-style Catmull-Rom through 2D points; returns dense points."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, math.ceil(math.dist(p1, p2) * samples_per_mm))
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    out.append(tuple(pts[-1]))
    return out


def tube(name, pts_mm, z, r, mat=None, uv_box=None):
    """A round tube of radius r (mm) along a smooth curve through pts_mm at
    height z, open at both ends (ends meant to sit inside other parts)."""
    b = Builder()
    dense = _catmull(pts_mm, 20.0)                  # 20 samples per mm, then even arc-length steps
    step = ASPECT * CHORD_MM
    path, acc = [dense[0]], 0.0
    for a, c in zip(dense, dense[1:]):
        acc += math.dist(a, c)
        if acc >= step:
            path.append(c)
            acc = 0.0
    if path[-1] != dense[-1]:
        path.append(dense[-1])
    n = n_arc(2 * math.pi * r, 16)
    rings = []
    for i, p in enumerate(path):
        a, c = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        tx, ty = c[0] - a[0], c[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L, tx / L
        rings.append([b.bm.verts.new(((p[0] + r * math.cos(t) * nx) * MM, (p[1] + r * math.cos(t) * ny) * MM, (z + r * math.sin(t)) * MM))
                      for t in (2 * math.pi * k / n for k in range(n))])
    for a, c in zip(rings, rings[1:]):
        b.bridge(a, c)
    return b.finish(name, mat, uv_box)


def place(o, rot_z=0.0, rot_y=0.0, at=(0.0, 0.0, 0.0)):
    """Rotate a part built around the origin (about y, then z; radians) and
    move it to `at` (mm), baking it into the mesh."""
    from mathutils import Matrix
    o.data.transform(Matrix.Translation(tuple(v * MM for v in at)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(rot_y, 4, "Y"))
    return o
