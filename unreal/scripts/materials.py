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

# name: (base rgb, metallic, roughness, specular, anisotropy, clear coat, clear coat roughness, texture)
# Anisotropy is about the circular tangent: negative stretches highlights
# across concentric grooves and turning marks (the radial "bowtie").
# (clear coat is not yet wired: UE 5.8's scripting exposes no coat inputs)
LIBRARY = {
    "platter_alu": ((0.86, 0.86, 0.85), 1.0, 0.22, 0.5, -0.65, 0.0, 0.1, None),
    "ground": ((0.81, 0.10, 0.01), 0.0, 0.7, 0.5, 0.0, 0.0, 0.5, None),             # colour ground; the driver tints it from the album art
    "vinyl": ((0.008, 0.008, 0.008), 0.0, 0.16, 0.5, 0.0, 0.3, 0.12, None),          # the bowtie comes from the groove filter
    "vinyl_land": ((0.008, 0.008, 0.008), 0.0, 0.08, 0.5, 0.0, 0.3, 0.12, None),    # smooth run-out, label area, bead
    "rubber": ((0.045, 0.045, 0.045), 0.0, 0.82, 0.4, 0.0, 0.0, 0.1, None),
    "chrome": ((0.95, 0.95, 0.95), 1.0, 0.05, 0.5, 0.0, 0.0, 0.1, None),
    "label_print": ((1.0, 1.0, 1.0), 0.0, 0.55, 0.5, 0.0, 0.0, 0.1, "/Game/Library/T_rd_tt_label"),
    "strobe_dark": ((0.03, 0.03, 0.03), 0.0, 0.6, 0.5, 0.0, 0.0, 0.1, None),
    "machined_alu": ((0.86, 0.86, 0.85), 1.0, 0.22, 0.5, -0.65, 0.0, 0.1, None),   # turned parts: counterweight, finial, pivot plates
    "anodised": ((0.62, 0.62, 0.61), 1.0, 0.30, 0.5, 0.0, 0.0, 0.1, None),         # satin anodised aluminium: headshell, bearing base
    "dark_recess": ((0.03, 0.03, 0.03), 0.0, 0.6, 0.5, 0.0, 0.0, 0.1, None),
    "accent": ((1.0, 0.30, 0.04), 0.0, 0.4, 0.5, 0.0, 0.0, 0.1, None),             # the one accent (Play, the playhead mark): glows
}


def expr(m, cls, x, y, **props):
    e = L.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


# Groove detail per material: pitch (mm), inner and outer radius (mm), normal tilt.
GROOVES = {"vinyl": (0.1, 62.5, 146.0, 0.35)}

# Record editions (owner's references, 18 October 2026): vinyl and vinyl_land
# per edition as MI_vinyl_<edition> / MI_vinyl_land_<edition>; review.py's
# EDITION picks one. (base rgb, metallic, groove roughness, land roughness, iridescence)
EDITIONS = {
    "black": ((0.008, 0.008, 0.008), 0.0, 0.16, 0.08, 0.0),
    "smoke": ((0.03, 0.032, 0.04), 0.0, 0.14, 0.07, 0.0),
    "red": ((0.50, 0.025, 0.015), 0.0, 0.16, 0.08, 0.0),
    "orange": ((0.45, 0.085, 0.01), 0.0, 0.16, 0.08, 0.0),
    "silver": ((0.72, 0.72, 0.74), 1.0, 0.18, 0.10, 0.0),
    "iridescent": ((0.55, 0.55, 0.6), 0.0, 0.12, 0.06, 0.45),
    "fullgroove": ((0.008, 0.008, 0.008), 0.0, 0.16, 0.08, 0.0),   # black, groove walls unfaded (A/B, 18 October)
}
EMISSIVE = {"accent": 2.0}  # emissive strength x base colour (Blender's accent_point emission)
GROOVE_FADE = {"vinyl_fullgroove": 0.0}    # per-material GrooveFade (default 1: filtered); fullgroove keeps raw walls for A/B
for ed, (rgb, metal, rg, rl, ir) in EDITIONS.items():
    LIBRARY[f"vinyl_{ed}"] = (rgb, metal, rg, 0.5, 0.0, 0.3, 0.12, None)
    LIBRARY[f"vinyl_land_{ed}"] = (rgb, metal, rl, 0.5, 0.0, 0.3, 0.12, None)
    GROOVES[f"vinyl_{ed}"] = GROOVES["vinyl"]
IRIDESCENCE = {f"vinyl{part}_{ed}": e[4] for ed, e in EDITIONS.items() for part in ("", "_land")}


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
    # Iridescence (pressings that shift colour with angle): a thin-film style
    # rainbow from the view angle and the radius, carried as metallic colour.
    irid = sp("Iridescence", 0.0, -900, -500)
    cam = expr(m, unreal.MaterialExpressionCameraVectorWS, -1500, -650)
    vn = expr(m, unreal.MaterialExpressionVertexNormalWS, -1500, -560)
    cosv = expr(m, unreal.MaterialExpressionDotProduct, -1350, -600)
    L.connect_material_expressions(cam, "", cosv, "A")
    L.connect_material_expressions(vn, "", cosv, "B")
    lpi = expr(m, unreal.MaterialExpressionLocalPosition, -1500, -470)
    lpxy = expr(m, unreal.MaterialExpressionComponentMask, -1400, -470, r=True, g=True, b=False, a=False)
    L.connect_material_expressions(lpi, "", lpxy, "")
    rr = expr(m, unreal.MaterialExpressionLength, -1300, -470)
    L.connect_material_expressions(lpxy, "", rr, "")
    def k(v, x=-1300, y=-400):
        return expr(m, unreal.MaterialExpressionConstant, x, y, r=v)
    def bin2(cls, a, b, x, y):
        e = expr(m, cls, x, y)
        L.connect_material_expressions(a, "", e, "A")
        L.connect_material_expressions(b, "", e, "B")
        return e
    hue = bin2(unreal.MaterialExpressionAdd, bin2(unreal.MaterialExpressionMultiply, cosv, k(2.2), -1200, -600),
               bin2(unreal.MaterialExpressionMultiply, rr, k(0.06), -1200, -470), -1100, -540)
    chans = []
    for i, off in enumerate((0.0, 0.33, 0.67)):
        ph = bin2(unreal.MaterialExpressionAdd, hue, k(off + 0.25), -1000, -620 + 60 * i)        # +0.25 turns sin into cos
        sn = expr(m, unreal.MaterialExpressionSine, -900, -620 + 60 * i, period=1.0)
        L.connect_material_expressions(ph, "", sn, "")
        chans.append(bin2(unreal.MaterialExpressionAdd, k(0.72), bin2(unreal.MaterialExpressionMultiply, sn, k(0.28), -800, -620 + 60 * i), -700, -620 + 60 * i))
    rainbow = expr(m, unreal.MaterialExpressionAppendVector, -600, -600)
    L.connect_material_expressions(chans[0], "", rainbow, "A")
    L.connect_material_expressions(chans[1], "", rainbow, "B")
    rainbow3 = expr(m, unreal.MaterialExpressionAppendVector, -500, -580)
    L.connect_material_expressions(rainbow, "", rainbow3, "A")
    L.connect_material_expressions(chans[2], "", rainbow3, "B")
    lb = expr(m, unreal.MaterialExpressionLinearInterpolate, -350, -300)
    L.connect_material_expressions(base, "", lb, "A")
    L.connect_material_expressions(rainbow3, "", lb, "B")
    L.connect_material_expressions(irid, "", lb, "Alpha")
    L.connect_material_property(lb, "", unreal.MaterialProperty.MP_BASE_COLOR)
    em = expr(m, unreal.MaterialExpressionMultiply, -250, -200)
    L.connect_material_expressions(lb, "", em, "A")
    L.connect_material_expressions(sp("EmissiveStrength", 0.0, -500, -150), "", em, "B")
    L.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    lm = expr(m, unreal.MaterialExpressionLinearInterpolate, -350, 0)
    L.connect_material_expressions(sp("Metallic", 0.0, -500, 0), "", lm, "A")
    L.connect_material_expressions(k(0.85, -500, 40), "", lm, "B")
    L.connect_material_expressions(irid, "", lm, "Alpha")
    L.connect_material_property(lm, "", unreal.MaterialProperty.MP_METALLIC)
    rough = sp("Roughness", 0.5, -500, 80)
    L.connect_material_property(sp("Specular", 0.5, -500, 160), "", unreal.MaterialProperty.MP_SPECULAR)
    aniso = sp("Anisotropy", 0.0, -500, 240)                     # connected after the groove filter (Substrate renders it)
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
    # across the groove; slow "loudness" bands vary depth and sheen.
    def op(cls, a, b=None, x=-1300, y=900, pa="A", pb="B", **props):
        e = expr(m, cls, x, y, **props)
        L.connect_material_expressions(a, "", e, pa if b is not None else "")
        if b is not None:
            L.connect_material_expressions(b, "", e, pb)
        return e
    const = lambda v: expr(m, unreal.MaterialExpressionConstant, -1500, 1000, r=v)
    pitch, rin, rout = sp("GroovePitch", 0.0, -1700, 900), sp("GrooveRIn", 0.0, -1700, 980), sp("GrooveROut", 0.0, -1700, 1060)
    tilt = sp("GrooveTilt", 0.35, -1700, 1140)
    lp = expr(m, unreal.MaterialExpressionLocalPosition, -1900, 800)
    xy = expr(m, unreal.MaterialExpressionComponentMask, -1800, 800, r=True, g=True, b=False, a=False)
    L.connect_material_expressions(lp, "", xy, "")
    rlen = op(unreal.MaterialExpressionLength, xy, pa="Input")
    r = op(unreal.MaterialExpressionMultiply, rlen, const(10.0))                       # cm -> mm
    # GrooveFade 0: the true pitch with square V walls, finer than a pixel,
    # left to the upscaler to average (moire, trails under the headshell).
    # 1: sine grooves; where a groove spans under two pixels it is filtered
    # (below): its wall slope becomes radial roughness, so the averaged
    # highlight is the bowtie with nothing sub-pixel to alias. GrooveMinPixels
    # > 0 instead draws grooves no finer than that many pixels (visible lines).
    fade = sp("GrooveFade", 1.0, -1700, 1300)
    fw = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionAbs, op(unreal.MaterialExpressionDDX, r)),
            op(unreal.MaterialExpressionAbs, op(unreal.MaterialExpressionDDY, r)))         # mm per pixel
    p_true = op(unreal.MaterialExpressionMax, pitch, const(0.001))
    p_res = op(unreal.MaterialExpressionMax, p_true, op(unreal.MaterialExpressionMultiply, fw, sp("GrooveMinPixels", 0.0, -1700, 1460)))
    p_safe = op(unreal.MaterialExpressionLinearInterpolate, p_true, p_res, pa="A", pb="B")
    L.connect_material_expressions(fade, "", p_safe, "Alpha")
    t = op(unreal.MaterialExpressionFrac, op(unreal.MaterialExpressionDivide, r, p_safe))
    square = op(unreal.MaterialExpressionSubtract, const(1.0), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionRound, t), const(2.0)))
    wave = op(unreal.MaterialExpressionSine, t, period=1.0)
    wall = op(unreal.MaterialExpressionLinearInterpolate, square, wave, pa="A", pb="B")
    L.connect_material_expressions(fade, "", wall, "Alpha")
    sine = lambda a, f, ph: op(unreal.MaterialExpressionSine, op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, a, const(f)), const(ph)), period=6.2831853)
    # irregular bands with crisp edges, like passages of different loudness:
    # several incommensurate waves summed, then sharpened
    # GrooveSeed (0..1, set per song by LSDriver): every song presses its own
    # record; each wave's frequency (x0.75..1.25) and phase come from the seed
    seed = sp("GrooveSeed", 0.0, -1700, 1380)
    rnd = lambda k: op(unreal.MaterialExpressionFrac, op(unreal.MaterialExpressionMultiply, seed, const(k)))
    def ssine(a, f, k1, k2):
        fr = op(unreal.MaterialExpressionMultiply, const(f), op(unreal.MaterialExpressionAdd, const(0.75), op(unreal.MaterialExpressionMultiply, rnd(k1), const(0.5))))
        ph = op(unreal.MaterialExpressionMultiply, rnd(k2), const(6.2831853))
        return op(unreal.MaterialExpressionSine, op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, a, fr), ph), period=6.2831853)
    waves = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionAdd, ssine(r, 0.37, 13.17, 7.31), ssine(r, 0.83, 29.93, 17.77)),
               op(unreal.MaterialExpressionAdd, ssine(r, 1.91, 53.11, 41.43), ssine(r, 0.153, 71.59, 97.13)))
    sharp = op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, waves, const(1.5)), const(0.5)))
    loud = op(unreal.MaterialExpressionAdd, const(0.65), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, sharp, const(0.5)), const(0.7)))
    inside = op(unreal.MaterialExpressionMultiply,
                op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, r, rin), const(1000.0))),
                op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, rout, r), const(1000.0))))
    on = op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionMultiply, pitch, const(100000.0)))
    mask = op(unreal.MaterialExpressionMultiply, inside, on)
    # filtered share: a groove highlights at both walls, so its light repeats at
    # twice its frequency; grooves under GrooveResolvePixels give all their
    # slope to roughness, blending to drawn grooves by twice that
    resolved = op(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionSubtract,
                  op(unreal.MaterialExpressionDivide, p_safe, op(unreal.MaterialExpressionMax,
                     op(unreal.MaterialExpressionMultiply, fw, sp("GrooveResolvePixels", 3.0, -1700, 1620)), const(1e-6))), const(1.0)))
    sub = op(unreal.MaterialExpressionMultiply, fade, op(unreal.MaterialExpressionSubtract, const(1.0), resolved))
    # Groove life: real grooves wiggle with the music, so the sheen breaks into
    # glints that ride round with the record. The wall slope varies around the
    # circle (whole-number frequencies: no seam at the angle wrap), more in loud
    # passages; patches stay many pixels wide, so nothing aliases.
    def chan(rr, gg):
        e = expr(m, unreal.MaterialExpressionComponentMask, -1500, 1700, r=rr, g=gg, b=False, a=False)
        L.connect_material_expressions(xy, "", e, "")
        return e
    th = op(unreal.MaterialExpressionArctangent2, chan(False, True), chan(True, False), pa="Y", pb="X")
    lf = sp("GrooveLifeFreq", 1.0, -1700, 1700)
    def ang(n, kr, k):
        e = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, th, op(unreal.MaterialExpressionRound, op(unreal.MaterialExpressionMultiply, lf, const(n)))),
               op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, r, const(kr)), op(unreal.MaterialExpressionMultiply, rnd(k), const(6.2831853))))
        return op(unreal.MaterialExpressionSine, e, period=6.2831853)
    glint = op(unreal.MaterialExpressionMultiply, ang(23.0, 0.9, 31.7), ang(37.0, -0.37, 57.3))          # -1..1 patches
    life = op(unreal.MaterialExpressionMultiply, sp("GrooveLife", 0.0, -1700, 1780), op(unreal.MaterialExpressionMultiply, glint, sharp))
    slope = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, tilt, loud), mask),
               op(unreal.MaterialExpressionMax, op(unreal.MaterialExpressionAdd, const(1.0), life), const(0.0)))
    amt = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, wall, slope), op(unreal.MaterialExpressionSubtract, const(1.0), sub))
    # radial direction about the object, in tangent space, scaled by the tilt
    flat = op(unreal.MaterialExpressionMultiply, d, expr(m, unreal.MaterialExpressionConstant3Vector, -1500, 1300, constant=unreal.LinearColor(1, 1, 0, 0)))
    rad = expr(m, unreal.MaterialExpressionTransform, -1100, 1300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
               transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    L.connect_material_expressions(op(unreal.MaterialExpressionNormalize, flat, pa="VectorInput"), "", rad, "")
    nrm = op(unreal.MaterialExpressionNormalize, op(unreal.MaterialExpressionAdd, expr(m, unreal.MaterialExpressionConstant3Vector, -900, 1200, constant=unreal.LinearColor(0, 0, 1, 0)),
                                                   op(unreal.MaterialExpressionMultiply, rad, amt)), pa="VectorInput")
    L.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    # Filtered grooves: GGX alpha across the grooves (the bitangent; the tangent
    # is the circle) grows by GrooveSpread x slope^2 (about 1 for a sine wall's slope
    # variance, alpha^2 = 2 sigma^2); roughness and anisotropy are re-derived
    # from the two alphas. Louder bands a little brighter.
    mul = lambda a, b: op(unreal.MaterialExpressionMultiply, a, b)
    add = lambda a, b: op(unreal.MaterialExpressionAdd, a, b)
    base_r = add(rough, mul(mask, mul(op(unreal.MaterialExpressionSubtract, loud, const(0.65)), const(0.12))))
    a0 = mul(base_r, base_r)
    ax = op(unreal.MaterialExpressionMax, mul(a0, add(const(1.0), aniso)), const(1e-4))
    ay0 = mul(a0, op(unreal.MaterialExpressionSubtract, const(1.0), aniso))
    ay = op(unreal.MaterialExpressionSquareRoot, add(mul(ay0, ay0), mul(mul(sp("GrooveSpread", 3.0, -1700, 1540), sub), mul(slope, slope))))
    asum = add(ax, ay)
    L.connect_material_property(op(unreal.MaterialExpressionSquareRoot, mul(asum, const(0.5))), "", unreal.MaterialProperty.MP_ROUGHNESS)
    L.connect_material_property(op(unreal.MaterialExpressionDivide, op(unreal.MaterialExpressionSubtract, ax, ay), asum), "", unreal.MaterialProperty.MP_ANISOTROPY)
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
        L.set_material_instance_scalar_parameter_value(mi, "Iridescence", IRIDESCENCE.get(name, 0.0))
        L.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", EMISSIVE.get(name, 0.0))
        # grooves resolved on the pixel grid (18 October 2026: raw sub-pixel
        # walls left to the upscaler made moire and trailed)
        L.set_material_instance_scalar_parameter_value(mi, "GrooveFade", GROOVE_FADE.get(name, 1.0))
        gp, gi, go, gt = GROOVES.get(name, (0.0, 0.0, 0.0, 0.0))
        for k, v in (("GroovePitch", gp), ("GrooveRIn", gi), ("GrooveROut", go), ("GrooveTilt", gt)):
            L.set_material_instance_scalar_parameter_value(mi, k, v)
        L.update_material_instance(mi)
        EAL.save_asset(path)
        out[name] = mi
    print("library:", sorted(out))
    return out


LIB = build()
