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
    "vinyl": ((0.008, 0.008, 0.008), 0.0, 0.30, 0.5, 0.75, 0.3, 0.12, None),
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
    L.connect_material_property(sp("Roughness", 0.5, -500, 80), "", unreal.MaterialProperty.MP_ROUGHNESS)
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
        L.update_material_instance(mi)
        EAL.save_asset(path)
        out[name] = mi
    print("library:", sorted(out))
    return out


LIB = build()
