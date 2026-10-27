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


def mat(name, rgb=(0.5, 0.5, 0.5), metallic=0.0, rough=0.5, image=None, alpha=1.0):
    """A stand-in Blender material; Unreal replaces it by name with the
    library material of the same name."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if alpha < 1.0:                       # clear parts: blended alpha (glTF BLEND)
        b.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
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

RUN_OUT_W = 7.0          # smooth, glossy run-out ring before the label (mm; idea 15, owner 27 Oct); one track per record
LEAD_IN_W = 3.0          # smooth lead-in band inside the edge bead (idea 15)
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
    pts.append((r_out - LEAD_IN_W, zf(r_out - LEAD_IN_W), SMOOTH))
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


# ---------------------------------------------------------------- tonearm
# Plate v3's arm (owner-approved geometry, 16 October 2026) rebuilt: same
# dimensions and arm geometry (instrument_model: ARM_EFFECTIVE, headshell
# offset for zero tracking error at NULL_R, CARTRIDGE_H, HEADSHELL_T).

def _arm_heights():
    rec_z = TOP + PLATTER_H - 1.5
    groove_z = rec_z + 1.4                       # the groove field's surface
    shell_z = groove_z + CARTRIDGE_H             # underside of the headshell
    return groove_z, shell_z, shell_z + HEADSHELL_T / 2


def _slab(name, cx, cy, w, d, r, z0, z1, edge, m):
    """A rounded-rectangle slab with rounded edges, built around (cx, cy)."""
    e = min(edge, (z1 - z0) / 2.1)
    return solid(name, rrect(cx, cy, w, d, r), z0, z1, top_r=e, bottom_r=e, mat=m)


def build_arm():
    """The moving arm (origin at the pivot on the plinth top); rotation 0
    points the arm along +x with the stylus at ARM_EFFECTIVE."""
    px, py = C(*PIVOT_C)
    groove_z, shell_z, arm_z = _arm_heights()
    chrome, machined = mat("chrome", (0.92, 0.92, 0.91), 1.0, 0.06), mat("machined_alu", (0.86, 0.86, 0.85), 1.0, 0.22)
    anod, dark = mat("anodised", (0.62, 0.62, 0.61), 1.0, 0.30), mat("dark_recess", (0.03, 0.03, 0.03), 0.0, 0.6)
    rubber, accent = mat("rubber", (0.05, 0.05, 0.05), 0.0, 0.8), mat("accent", (1.0, 0.30, 0.04), 0.0, 0.4)
    parts = [revolved("bearing_cap", disc_profile(15, arm_z - 7, arm_z + 6, top_r=1.0, bottom_r=1.0), px, py, chrome),
             revolved("bearing_finial", disc_profile(6, arm_z + 6, arm_z + 9, top_r=0.8), px, py, machined)]
    beta = headshell_offset()
    L = ARM_EFFECTIVE
    stylus = (px + L, py)
    hx, hy = math.cos(beta), math.sin(beta)
    SHELL_BACK, SHELL_FRONT = 30.0, 8.0            # headshell extent behind and ahead of the stylus
    elbow = (stylus[0] - hx * SHELL_BACK, stylus[1] - hy * SHELL_BACK)
    parts.append(tube("arm_tube", [(px, py), (px + L * 0.55, py), (elbow[0] - hx * 30, elbow[1] - hy * 30), elbow], arm_z, ARM_TUBE_R, chrome))
    parts.append(tube("arm_stub", [(px + 2, py), (px - 62, py)], arm_z, ARM_TUBE_R * 0.8, chrome))
    # Counterweight and its grip on the arm's axis, behind the pivot.
    parts.append(place(revolved("counterweight", disc_profile(15, -10, 10, top_r=1.2, bottom_r=1.2), 0, 0, machined), rot_y=math.pi / 2, at=(px - 46, py, arm_z)))
    parts.append(place(revolved("counterweight_grip", disc_profile(15.5, -3, 3, top_r=0.4, bottom_r=0.4), 0, 0, rubber), rot_y=math.pi / 2, at=(px - 46, py, arm_z)))
    # Headshell, cartridge, cantilever, finger lift: built around the stylus
    # on the headshell axis, then turned by the offset angle.
    turn = beta - math.pi / 2
    # Idea 3 (owner 27 Oct): a white headshell; a clear cartridge body with the copper coil inside.
    shell_white = mat("headshell_white", (0.86, 0.86, 0.84), 0.0, 0.3)
    clear = mat("cartridge_clear", (0.95, 0.97, 1.0), 0.0, 0.04, alpha=0.18)
    copper = mat("copper", (0.95, 0.55, 0.35), 1.0, 0.28)
    for name, (cx, cy, w, d, r), z0, z1, m, e in (
        ("headshell", (0, (SHELL_FRONT - SHELL_BACK) / 2, 18, SHELL_BACK + SHELL_FRONT, 3), shell_z, shell_z + HEADSHELL_T, shell_white, 0.5),
        ("cartridge", (0, -6.5, 15, 19, 1.5), groove_z + 3, shell_z, clear, 0.4),
        ("coil", (0, -8.0, 6, 7, 1.0), groove_z + 5, shell_z - 2.5, copper, 0.3),
        ("generator", (0, -1.5, 8, 4, 0.8), groove_z + 3.6, shell_z - 1.0, dark, 0.3),
        ("cantilever", (0, 1.5, 1.2, 5, 0.5), groove_z + 0.6, groove_z + 3.2, chrome, 0.2),
        ("finger_lift", (15, -4, 14, 4, 2), shell_z + 0.5, shell_z + 2.0, chrome, 0.4),
    ):
        parts.append(place(_slab(name, cx, cy, w, d, r, z0, z1, e, m), rot_z=turn, at=(*stylus, 0)))
    parts.append(revolved("stylus_tip", disc_profile(0.4, groove_z, groove_z + 0.8), *stylus, chrome))
    # The playhead mark: the one accent, on the headshell over the stylus.
    parts.append(revolved("playhead_mark", disc_profile(1.2, shell_z + HEADSHELL_T, shell_z + HEADSHELL_T + 0.2), *stylus, accent))
    return {"pivot": (px, py, TOP), "parts": parts}


def build_armbase():
    """The fixed bearing stack under the arm (origin at the pivot)."""
    px, py = C(*PIVOT_C)
    _, _, arm_z = _arm_heights()
    chrome, machined = mat("chrome", (0.92, 0.92, 0.91), 1.0, 0.06), mat("machined_alu", (0.86, 0.86, 0.85), 1.0, 0.22)
    anod = mat("anodised", (0.62, 0.62, 0.61), 1.0, 0.30)
    parts = []
    for name, d, z0, z1, m, e in (("pivot_plate", 92, TOP, TOP + 2.5, machined, 0.6), ("pivot_step_1", 74, TOP + 2.5, TOP + 5, chrome, 0.6),
                                  ("pivot_step_2", 58, TOP + 5, TOP + 8, machined, 0.6), ("bearing_base", 46, TOP + 8, TOP + 12, anod, 0.8),
                                  ("bearing_pillar", 22, TOP + 12, arm_z - 7, chrome, 0.6)):
        parts.append(revolved(name, disc_profile(d / 2, z0, z1, top_r=e), px, py, m))
    return {"pivot": (px, py, TOP), "parts": parts}


GROUPS = {"platter": build_platter, "arm": build_arm, "armbase": build_armbase}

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
