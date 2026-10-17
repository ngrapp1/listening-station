# The Plate, rebuilt for Unreal (owner, 17 October 2026: ground-up model
# pass, code-built, proper hard-surface topology). Dimensions are the named
# constants of design/instrument_model.py (one source of truth); geometry is
# design/hardsurface.py (swept profiles, graded caps, no booleans).
# Parts are built in groups that move together (platter, arm, dial, gel) with
# each group's pivot as the origin; materials are named for the Unreal
# material library (unreal/scripts/materials.py).
#   blender -b --python design/plate_model.py -- platter
import math
import sys

import bpy

NO_BUILD = True
exec(open(r"C:/dev/listening-station/design/instrument_model.py", encoding="utf-8").read())
CHORD_MM = globals().get("PLATE_CHORD_MM", 0.25)
exec(open(r"C:/dev/listening-station/design/hardsurface.py", encoding="utf-8").read())

TOP = PLINTH_H
TEXTURES = r"C:/dev/listening-station/design/media/textures"


def C(x, y):
    """Plinth millimetres (origin front-left) to model millimetres (origin at
    the plinth's centre), as instrument_model.P does."""
    return x - PLINTH_W / 2, y - PLINTH_D / 2


def mat(name, rgb=(0.5, 0.5, 0.5), metallic=0.0, rough=0.5, image=None):
    """A stand-in Blender material; Unreal replaces it by name with the
    library material of the same name."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{TEXTURES}/{image}", check_existing=True)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def arc(rc, zc, r, a0, a1):
    """Profile points (radius, z) on a circular arc centred at (rc, zc),
    from angle a0 to a1 (degrees; 0 = +r, 90 = +z)."""
    n = n_arc(abs(math.radians(a1 - a0)) * r, 3)
    return [(rc + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), zc + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def disc_profile(r, z0, z1, top_r=0.0, bottom_r=0.0):
    """Closed revolve profile of a disc with rounded top and bottom edges."""
    p = [(0.0, z0)]
    p += arc(r - bottom_r, z0 + bottom_r, bottom_r, -90, 0) if bottom_r else [(r, z0)]
    p += arc(r - top_r, z1 - top_r, top_r, 0, 90) if top_r else [(r, z1)]
    p += [(0.0, z1)]
    return p


# ---------------------------------------------------------------- record

RUN_OUT_W = 2.5          # smooth run-out band inside the groove (mm); one track per record (owner, 17 October 2026)
GROOVED, SMOOTH = 0, 1   # record material slots: vinyl (the groove, its detail in the material), vinyl_land


def record_profile():
    """The record's section (radius, height, slot): RECORD_PROFILE (spindle
    hole, label area, groove field, edge bead) with one continuous groove
    (the record is the current track) and a smooth run-out band before the
    label. Slot applies to the segment starting at each point."""
    (r_in, z_in), (r_out, z_out) = RECORD_PROFILE[5], RECORD_PROFILE[6]    # groove field ends (60, 146)
    zf = lambda r: z_in + (z_out - z_in) * (r - r_in) / (r_out - r_in)
    pts = [(r, z, SMOOTH) for r, z in RECORD_PROFILE[:6]]                   # hole, label area, slope to the field
    pts.append((r_in + RUN_OUT_W, zf(r_in + RUN_OUT_W), GROOVED))
    pts += [(r, z, SMOOTH) for r, z in RECORD_PROFILE[6:]]                  # lead-in edge, bead, bottom
    pts.append((RECORD_PROFILE[0][0], RECORD_PROFILE[0][1], SMOOTH))
    return pts


# ---------------------------------------------------------------- platter

def build_platter():
    """Platter, strobe dots, mat, record, label, spindle: the group that turns
    about the spindle (origin at the spindle on the plinth top)."""
    cx, cy = C(*PLATTER_C)
    parts = []
    plat_z0, plat_z1 = TOP + 2, TOP + PLATTER_H - 3
    parts.append(revolved("platter", disc_profile(PLATTER_D / 2, plat_z0, plat_z1, top_r=1.2, bottom_r=0.6), cx, cy,
                          mat("platter_alu", (0.86, 0.86, 0.85), 1.0, 0.22)))
    # Strobe dots near the rim: small raised domes.
    dot = mat("strobe_dark", (0.03, 0.03, 0.03), 0.0, 0.6)
    for i in range(180):
        a = 2 * math.pi * i / 180
        dx, dy = cx + (PLATTER_D / 2 - 2.4) * math.cos(a), cy + (PLATTER_D / 2 - 2.4) * math.sin(a)
        parts.append(revolved(f"strobe_{i}", [(0.0, plat_z1)] + arc(0.6, plat_z1, 0.2, 0, 90) + [(0.0, plat_z1 + 0.2)], dx, dy, dot))
    mat_z0, mat_z1 = plat_z1, plat_z1 + 1.5
    parts.append(revolved("mat", disc_profile(RECORD_D / 2 - 2, mat_z0, mat_z1, top_r=0.3), cx, cy, mat("rubber", (0.05, 0.05, 0.05), 0.0, 0.8)))
    rec_z = mat_z1
    parts.append(revolved("record", [(r, rec_z + z, slot) for r, z, slot in record_profile()], cx, cy,
                          [mat("vinyl", (0.008, 0.008, 0.008), 0.0, 0.35), mat("vinyl_land", (0.008, 0.008, 0.008), 0.0, 0.08)]))
    lab_z = rec_z + 1.9
    parts.append(revolved("label", disc_profile(LABEL_D / 2, lab_z, lab_z + 0.08), cx, cy, mat("label_print", image="rd_tt_label.png"),
                          uv_box=(cx - LABEL_D / 2, cy - LABEL_D / 2, cx + LABEL_D / 2, cy + LABEL_D / 2)))
    sp_z0, sp_z1 = TOP + PLATTER_H, TOP + PLATTER_H + 14
    parts.append(revolved("spindle", [(0.0, sp_z0), (3.6, sp_z0)] + arc(2.1, sp_z1 - 1.5, 1.5, 0, 90) + [(0.0, sp_z1)], cx, cy,
                          mat("chrome", (0.92, 0.92, 0.91), 1.0, 0.06)))
    return {"pivot": (cx, cy, TOP), "parts": parts}


GROUPS = {"platter": build_platter}

if __name__ == "__main__" and not globals().get("PLATE_IMPORT"):
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(GROUPS)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    import time
    for g in args:
        t = time.time()
        res = GROUPS[g]()
        qs = sorted(((mesh_quality(o), o.name) for o in res["parts"]), key=lambda t: t[0]["p0.1"])
        print(f"group {g}: {len(res['parts'])} parts, {sum(len(o.data.polygons) for o in res['parts'])} faces, {time.time() - t:.0f} s; worst: {qs[:3]}", flush=True)
