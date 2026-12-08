from pathlib import Path
import unreal as u

# 导入强盗屋外景道具：网格 + 颜色贴图 + 两个材质槽（Yard / YardGlow）。
# 贴图在翻页后立刻就要用，所以直接设成常驻，避免流送延迟把道具显示成暗灰。
root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'Den'
folder = '/Game/PirateHouse/Den'
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


def log(msg):
    u.log('YARDIMPORT ' + msg)


def import_texture(path, name):
    task = u.AssetImportTask()
    task.filename = str(path)
    task.destination_path = folder
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    tools.import_asset_tasks([task])
    tex = ed.load_asset(folder + '/' + name)
    assert tex, name
    tex.set_editor_property('never_stream', True)
    ed.save_loaded_asset(tex, False)
    log('TEXTURE %s %dx%d never_stream=%s' % (name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), tex.get_editor_property('never_stream')))
    return tex


def make_material(name, tex, base_mul=1.0, emissive_mul=0.0, emissive_tint=None, two_sided=False, rough=.85, spec=.2):
    path = folder + '/' + name
    mat = ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided', two_sided)
    mat.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
    sample = mel.create_material_expression(mat, u.MaterialExpressionTextureSample)
    sample.set_editor_property('texture', tex)
    tint = mel.create_material_expression(mat, u.MaterialExpressionMultiply)
    tint.set_editor_property('const_b', base_mul)
    assert mel.connect_material_expressions(sample, 'RGB', tint, 'A')
    assert mel.connect_material_property(tint, '', u.MaterialProperty.MP_BASE_COLOR)
    if emissive_mul > 0.:
        glow = mel.create_material_expression(mat, u.MaterialExpressionMultiply)
        assert mel.connect_material_expressions(sample, 'RGB', glow, 'A')
        if emissive_tint:
            color = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector)
            color.set_editor_property('constant', u.LinearColor(emissive_tint[0] * emissive_mul, emissive_tint[1] * emissive_mul, emissive_tint[2] * emissive_mul, 1.))
            assert mel.connect_material_expressions(color, '', glow, 'B')
        else:
            glow.set_editor_property('const_b', emissive_mul)
        assert mel.connect_material_property(glow, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
    rough_node = mel.create_material_expression(mat, u.MaterialExpressionConstant)
    rough_node.set_editor_property('r', rough)
    assert mel.connect_material_property(rough_node, '', u.MaterialProperty.MP_ROUGHNESS)
    spec_node = mel.create_material_expression(mat, u.MaterialExpressionConstant)
    spec_node.set_editor_property('r', spec)
    assert mel.connect_material_property(spec_node, '', u.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(mat)
    ed.save_loaded_asset(mat, False)
    log('MATERIAL %s two_sided=%s' % (name, two_sided))
    return mat


def bounds_text(asset):
    b = asset.get_bounding_box()
    return ('min=(%.1f,%.1f,%.1f) max=(%.1f,%.1f,%.1f)' % (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
if not ed.does_directory_exist(folder):
    ed.make_directory(folder)

tex = import_texture(src / 'T_DenYard.png', 'T_DenYard')
yard_mat = make_material('M_DenYard', tex, base_mul=1.0, two_sided=True, rough=.9, spec=.15)
# 提灯玻璃在日光下会被太阳照得发白：底色压到几乎不反光，自发光用更暖的橙色。
glow_mat = make_material('M_DenYardGlow', tex, base_mul=.06, emissive_mul=1.0, emissive_tint=(1.0, .56, .18), two_sided=True, rough=.9, spec=.1)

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
task.filename = str(src / 'SM_DenYard.fbx')
task.destination_path = folder
task.destination_name = 'SM_DenYard'
task.replace_existing = True
task.automated = True
task.options = op
task.save = True
tools.import_asset_tasks([task])
mesh = ed.load_asset(folder + '/SM_DenYard')
assert mesh, 'SM_DenYard'
mesh.set_material(0, yard_mat)
mesh.set_material(1, glow_mat)
ed.save_loaded_asset(mesh, False)
slots = [str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
log('MESH SM_DenYard tris=%d sections=%d slots=%s %s' % (mesh.get_num_triangles(0), mesh.get_num_sections(0), slots, bounds_text(mesh)))

u.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log('YARD_IMPORT_DONE')
