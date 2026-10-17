# The Plate's Unreal material library (owner, 17 October 2026: Unreal-native
# materials). One master surface (M_LS_Surface) and an instance per material
# name used by design/plate_model.py; meshes named "<group>__<material>" get
# MI_<material>. Radial anisotropy stretches highlights around each part's
# pivot (machined aluminium, vinyl grooves): the tangent is the circle about
# the object's origin.
#   python unreal/scripts/ue.py "" unreal/scripts/materials.py
import unreal

L = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
DIR = "/Game/Library"

# name: (base rgb, metallic, roughness, specular, anisotropy (radial), clear coat, clear coat roughness, texture)
# (clear coat is not yet wired: UE 5.8's scripting exposes no coat inputs)
LIBRARY = {
    "platter_alu": ((0.86, 0.86, 0.85), 1.0, 0.22, 0.5, 0.65, 0.0, 0.1, None),
    "vinyl": ((0.008, 0.008, 0.008), 0.0, 0.16, 0.5, 0.8, 0.3, 0.12, None),         # the groove: a crisp streak toward the light
    "vinyl_land": ((0.008, 0.008, 0.008), 0.0, 0.08, 0.5, 0.0, 0.3, 0.12, None),    # smooth run-out, label area, bead
    "rubber": ((0.045, 0.045, 0.045), 0.0, 0.82, 0.4, 0.0, 0.0, 0.1, None),
    "chrome": ((0.95, 0.95, 0.95), 1.0, 0.05, 0.5, 0.0, 0.0, 0.1, None),
    "label_print": ((1.0, 1.0, 1.0), 0.0, 0.55, 0.5, 0.0, 0.0, 0.1, "/Game/Library/T_rd_tt_label"),
    "strobe_dark": ((0.03, 0.03, 0.03), 0.0, 0.6, 0.5, 0.0, 0.0, 0.1, None),
}


def expr(m, cls, x, y, **props):
    e = L.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


# Groove detail per material: pitch (mm), inner and outer radius (mm), normal tilt.
GROOVES = {"vinyl": (0.1, 62.5, 146.0, 0.35)}


def master():
    path = f"{DIR}/M_LS_Surface"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    m = AT.create_asset("M_LS_Surface", DIR, unreal.Material, unreal.MaterialFactoryNew())
    sp = lambda n, v, x, y: expr(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=v)
    col = expr(m, unreal.MaterialExpressionVectorParameter, -900, -300, parameter_name="BaseColor", default_value=unreal.LinearColor(0.5, 0.5, 0.5, 1))
    tex = expr(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, -100, parameter_name="BaseTex",
               texture=EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
    base = expr(m, unreal.MaterialExpressionMultiply, -500, -250)
    L.connect_material_expressions(col, "", base, "A")
    L.connect_material_expressions(tex, "RGB", base, "B")
    L.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    L.connect_material_property(sp("Metallic", 0.0, -500, 0), "", unreal.MaterialProperty.MP_METALLIC)
    rough = sp("Roughness", 0.5, -500, 80)
    L.connect_material_property(sp("Specular", 0.5, -500, 160), "", unreal.MaterialProperty.MP_SPECULAR)
    L.connect_material_property(sp("Anisotropy", 0.0, -500, 240), "", unreal.MaterialProperty.MP_ANISOTROPY)
    # Radial tangent: the circle about the object's origin, in tangent space.
    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1400, 400)
    op = expr(m, unreal.MaterialExpressionObjectPositionWS, -1400, 500)
    d = expr(m, unreal.MaterialExpressionSubtract, -1200, 450)
    L.connect_material_expressions(wp, "", d, "A")
    L.connect_material_expressions(op, "", d, "B")
    up = expr(m, unreal.MaterialExpressionConstant3Vector, -1200, 560, constant=unreal.LinearColor(0, 0, 1, 0))
    cr = expr(m, unreal.MaterialExpressionCrossProduct, -1000, 480)
    L.connect_material_expressions(up, "", cr, "A")
    L.connect_material_expressions(d, "", cr, "B")
    nz = expr(m, unreal.MaterialExpressionNormalize, -850, 480)
    L.connect_material_expressions(cr, "", nz, "VectorInput")
    tt = expr(m, unreal.MaterialExpressionTransform, -700, 480, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
              transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    L.connect_material_expressions(nz, "", tt, "")
    L.connect_material_property(tt, "", unreal.MaterialProperty.MP_TANGENT)

    # Record groove (GroovePitch > 0): concentric V-grooves about the object's
    # origin between GrooveRIn and GrooveROut (mm); each wall tilts the normal
    # across the groove; grooves smaller than a pixel fade into roughness (no
    # shimmer on the turning record); slow "loudness" bands vary depth and sheen.
    def op(cls, a, b=None, x=-1300, y=900, pa="A", pb="B", **props):
        e = expr(m, cls, x, y, **props)
        L.connect_material_expressions(a, "", e, pa if b is not None else "")
        if b is not None:
            L.connect_material_expressions(b, "", e, pb)
        return e
    const = lambda v: expr(m, unreal.MaterialExpressionConstant, -1500, 1000, r=v)
    pitch, rin, rout = sp("GroovePitch", 0.0, -1700, 900), sp("GrooveRIn", 0.0, -1700, 980), sp("GrooveROut", 0.0, -1700, 1060)
    tilt, groughness = sp("GrooveTilt", 0.35, -1700, 1140), sp("GrooveRoughness", 0.12, -1700, 1220)
    lp = expr(m, unreal.MaterialExpressionLocalPosition, -1900, 800)
    xy = expr(m, unreal.MaterialExpressionComponentMask, -1800, 800, r=True, g=True, b=False, a=False)
    L.connect_material_expressions(lp, "", xy, "")
    rlen = op(unreal.MaterialExpressionLength, xy, pa="Input")
    r = op(unreal.MaterialExpressionMultiply, rlen, const(10.0))                       # cm -> mm
    p_safe = op(unreal.MaterialExpressionMax, pitch, const(0.001))
    t = op(unreal.MaterialExpressionFrac, op(unreal.MaterialExpressionDivide, r, p_safe))
    wall = op(unreal.MaterialExpressionSubtract, const(1.0), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionRound, t), const(2.0)))
    fw = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionAbs, op(unreal.MaterialExpressionDDX, r)),
            op(unreal.MaterialExpressionAbs, op(unreal.MaterialExpressionDDY, r)))
    aa = op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionSubtract, const(1.0), op(unreal.MaterialExpressionDivide, fw, p_safe)))
    sine = lambda a, f, ph: op(unreal.MaterialExpressionSine, op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, a, const(f)), const(ph)), period=6.2831853)
    # irregular bands with crisp edges, like passages of different loudness:
    # several incommensurate waves summed, then sharpened
    waves = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionAdd, sine(r, 0.37, 0.0), sine(r, 0.83, 1.7)),
               op(unreal.MaterialExpressionAdd, sine(r, 1.91, 4.1), sine(r, 0.153, 2.9)))
    sharp = op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, waves, const(1.5)), const(0.5)))
    loud = op(unreal.MaterialExpressionAdd, const(0.65), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, sharp, const(0.5)), const(0.7)))
    inside = op(unreal.MaterialExpressionMultiply,
                op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, r, rin), const(1000.0))),
                op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, rout, r), const(1000.0))))
    on = op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionMultiply, pitch, const(100000.0)))
    mask = op(unreal.MaterialExpressionMultiply, inside, on)
    amt = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, wall, tilt), op(unreal.MaterialExpressionMultiply, aa, loud)), mask)
    # radial direction about the object, in tangent space, scaled by the tilt
    flat = op(unreal.MaterialExpressionMultiply, d, expr(m, unreal.MaterialExpressionConstant3Vector, -1500, 1300, constant=unreal.LinearColor(1, 1, 0, 0)))
    rad = expr(m, unreal.MaterialExpressionTransform, -1100, 1300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
               transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    L.connect_material_expressions(op(unreal.MaterialExpressionNormalize, flat, pa="VectorInput"), "", rad, "")
    nrm = op(unreal.MaterialExpressionNormalize, op(unreal.MaterialExpressionAdd, expr(m, unreal.MaterialExpressionConstant3Vector, -900, 1200, constant=unreal.LinearColor(0, 0, 1, 0)),
                                                   op(unreal.MaterialExpressionMultiply, rad, amt)), pa="VectorInput")
    L.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    # sub-pixel grooves read as rougher, louder bands a little brighter
    extra = op(unreal.MaterialExpressionMultiply, mask, op(unreal.MaterialExpressionAdd,
               op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, const(1.0), aa), groughness),
               op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, loud, const(0.65)), const(0.12))))
    L.connect_material_property(op(unreal.MaterialExpressionAdd, rough, extra), "", unreal.MaterialProperty.MP_ROUGHNESS)
    L.recompile_material(m)
    EAL.save_asset(path)
    return m


def build():
    if not EAL.does_asset_exist(f"{DIR}/T_rd_tt_label"):
        t = unreal.AssetImportTask()
        t.filename = r"C:/dev/listening-station/design/media/textures/rd_tt_label.png"
        t.destination_path, t.destination_name, t.automated, t.save = DIR, "T_rd_tt_label", True, True
        AT.import_asset_tasks([t])
    m = master()
    out = {}
    for name, (rgb, metal, rough, spec, aniso, cc, ccr, tex) in LIBRARY.items():
        path = f"{DIR}/MI_{name}"
        mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(f"MI_{name}", DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", m)
        L.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*rgb, 1))
        for k, v in (("Metallic", metal), ("Roughness", rough), ("Specular", spec), ("Anisotropy", aniso)):
            L.set_material_instance_scalar_parameter_value(mi, k, v)
        if tex:
            L.set_material_instance_texture_parameter_value(mi, "BaseTex", EAL.load_asset(tex))
        gp, gi, go, gt = GROOVES.get(name, (0.0, 0.0, 0.0, 0.0))
        for k, v in (("GroovePitch", gp), ("GrooveRIn", gi), ("GrooveROut", go), ("GrooveTilt", gt)):
            L.set_material_instance_scalar_parameter_value(mi, k, v)
        L.update_material_instance(mi)
        EAL.save_asset(path)
        out[name] = mi
    print("library:", sorted(out))
    return out


LIB = build()
