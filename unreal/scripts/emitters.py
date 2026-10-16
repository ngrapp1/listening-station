# The glowing parts' material (Unreal spike): emissive = Color x Strength x Tex,
# on a dark glossy base, so the app (later the engine) can drive each glow.
# Creates /Game/Studio/M_Emit once, and one instance per emitter.
import unreal

L = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary


def master():
    path = "/Game/Studio/M_Emit"
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    m = AT.create_asset("M_Emit", "/Game/Studio", unreal.Material, unreal.MaterialFactoryNew())
    col = L.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    st = L.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 200)
    st.set_editor_property("parameter_name", "Strength")
    st.set_editor_property("default_value", 1.0)
    tex = L.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 400)
    tex.set_editor_property("parameter_name", "Tex")
    tex.set_editor_property("texture", EAL.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
    base = L.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, -250)
    base.set_editor_property("parameter_name", "Base")
    base.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 1))
    rough = L.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, -400)
    rough.set_editor_property("parameter_name", "Roughness")
    rough.set_editor_property("default_value", 0.3)
    a = L.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 100)
    L.connect_material_expressions(col, "", a, "A")
    L.connect_material_expressions(st, "", a, "B")
    b = L.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 200)
    L.connect_material_expressions(a, "", b, "A")
    L.connect_material_expressions(tex, "RGB", b, "B")
    L.connect_material_property(b, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    L.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    L.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    L.recompile_material(m)
    EAL.save_asset(path)
    return m


def instance(name, color, strength, tex=None, base=(0, 0, 0), rough=0.3):
    path = "/Game/Studio/" + name
    mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, "/Game/Studio", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", master())
    L.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1))
    L.set_material_instance_scalar_parameter_value(mi, "Strength", strength)
    L.set_material_instance_vector_parameter_value(mi, "Base", unreal.LinearColor(*base, 1))
    L.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    if tex:
        L.set_material_instance_texture_parameter_value(mi, "Tex", EAL.load_asset(tex))
    L.update_material_instance(mi)
    EAL.save_asset(path)
    return mi
