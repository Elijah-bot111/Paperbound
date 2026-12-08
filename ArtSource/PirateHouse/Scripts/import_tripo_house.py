"""导入减面后的 Tripo 强盗屋：外壳 / 门前平台 / 左右门扇 + 颜色贴图 + 双面材质。

门扇各自带铰链枢轴（Blender 里已把原点移到铰链），导入后按实测 bounds 记录坐标映射。
"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'House' / 'Tripo'
folder = '/Game/PirateHouse/Tripo'
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

MESHES = ['SM_PirateHouse', 'SM_PiratePorch', 'SM_PirateDoorL', 'SM_PirateDoorR']


def log(msg):
    u.log('TRIHOUSE ' + msg)


def bounds_text(asset):
    b = asset.get_bounding_box()
    return ('min=(%.2f,%.2f,%.2f) max=(%.2f,%.2f,%.2f) size=(%.2f,%.2f,%.2f)' % (
        b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z,
        b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z))


u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
if ed.does_directory_exist(folder):
    ed.delete_directory(folder)
ed.make_directory(folder)

tex_task = u.AssetImportTask()
tex_task.filename = str(src / 'T_PirateHouse_basecolor.jpg')
tex_task.destination_path = folder
tex_task.destination_name = 'T_PirateHouse'
tex_task.replace_existing = True
tex_task.automated = True
tex_task.save = True
tools.import_asset_tasks([tex_task])
tex = ed.load_asset(folder + '/T_PirateHouse')
assert tex, 'texture'
ed.save_loaded_asset(tex, False)
log('TEXTURE %s %dx%d' % (tex.get_path_name(), tex.blueprint_get_size_x(), tex.blueprint_get_size_y()))

mat = tools.create_asset('M_PirateHouse', folder, u.Material, u.MaterialFactoryNew())
mel.delete_all_material_expressions(mat)
mat.set_editor_property('two_sided', True)
mat.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
mat.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
sample = mel.create_material_expression(mat, u.MaterialExpressionTextureSample)
sample.set_editor_property('texture', tex)
tint = mel.create_material_expression(mat, u.MaterialExpressionMultiply)
tint.set_editor_property('const_b', .92)
assert mel.connect_material_expressions(sample, 'RGB', tint, 'A')
assert mel.connect_material_property(tint, '', u.MaterialProperty.MP_BASE_COLOR)
rough = mel.create_material_expression(mat, u.MaterialExpressionConstant)
rough.set_editor_property('r', .9)
assert mel.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
spec = mel.create_material_expression(mat, u.MaterialExpressionConstant)
spec.set_editor_property('r', .25)
assert mel.connect_material_property(spec, '', u.MaterialProperty.MP_SPECULAR)
mel.recompile_material(mat)
ed.save_loaded_asset(mat, False)
log('MATERIAL %s two_sided=True' % mat.get_path_name())

for name in MESHES:
    op = u.FbxImportUI()
    op.automated_import_should_detect_type = False
    op.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    op.import_as_skeletal = False
    op.import_mesh = True
    op.import_materials = False
    op.import_textures = False
    op.import_animations = False
    sm = op.static_mesh_import_data
    sm.combine_meshes = True
    sm.auto_generate_collision = False
    sm.generate_lightmap_u_vs = False
    try:
        sm.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    except Exception as ex:
        log('NORMAL_METHOD_ERR ' + str(ex))
    task = u.AssetImportTask()
    task.filename = str(src / (name + '.fbx'))
    task.destination_path = folder
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.options = op
    task.save = True
    tools.import_asset_tasks([task])
    mesh = ed.load_asset(folder + '/' + name)
    assert mesh, name
    mesh.set_material(0, mat)
    ed.save_loaded_asset(mesh, False)
    log('MESH %s tris=%d sections=%d %s' % (name, mesh.get_num_triangles(0),
                                           mesh.get_num_sections(0), bounds_text(mesh)))

u.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log('TRIHOUSE_IMPORT_DONE')
