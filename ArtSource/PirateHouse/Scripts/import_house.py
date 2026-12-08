"""导入强盗屋：六个静态网格 + 烘焙贴图 + 材质。

沿用海盗导入的做法：运行时关闭 Interchange 的 FBX 支持，改用旧导入器，
这样 FbxImportUI 里的选项（合并网格、不导入材质贴图）才会被尊重。
"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'House'
folder = '/Game/PirateHouse'
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

NAMES = ['Exterior', 'Interior', 'Door', 'Props', 'Yard', 'Ground']
ROUGH = {'Exterior': 0.9, 'Interior': 0.9, 'Door': 0.75, 'Props': 0.85, 'Yard': 1.0, 'Ground': 1.0}
TWO_SIDED = {'Exterior': True, 'Interior': True, 'Door': False, 'Props': True, 'Yard': False, 'Ground': False}
MATS = {}


def log(msg):
    u.log('HOUSE ' + msg)


def bounds_text(asset):
    b = asset.get_bounds()
    e = b.box_extent
    o = b.origin
    return ('origin=(%.1f,%.1f,%.1f) extent=(%.1f,%.1f,%.1f) '
            'min=(%.1f,%.1f,%.1f) max=(%.1f,%.1f,%.1f)') % (
        o.x, o.y, o.z, e.x, e.y, e.z, o.x - e.x, o.y - e.y, o.z - e.z, o.x + e.x, o.y + e.y, o.z + e.z)


def make_material(n):
    t = u.AssetImportTask()
    t.filename = str(src / ('T_SM_PH_' + n + '.png'))
    t.destination_path = folder
    t.destination_name = 'T_SM_PH_' + n
    t.replace_existing = True
    t.automated = True
    t.save = True
    tools.import_asset_tasks([t])
    tex = ed.load_asset(folder + '/T_SM_PH_' + n)
    assert tex, 'texture ' + n
    ed.save_loaded_asset(tex, False)

    mname = 'M_SM_PH_' + n
    m = tools.create_asset(mname, folder, u.Material, u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property('two_sided', TWO_SIDED[n])
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
    s = mel.create_material_expression(m, u.MaterialExpressionTextureSample)
    s.set_editor_property('texture', tex)
    assert mel.connect_material_property(s, 'RGB', u.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, u.MaterialExpressionConstant)
    r.set_editor_property('r', ROUGH[n])
    assert mel.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    ed.save_loaded_asset(m, False)
    log('MATERIAL %s two_sided=%s rough=%.2f' % (mname, TWO_SIDED[n], ROUGH[n]))
    return m


def import_mesh(n):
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
    task.filename = str(src / ('SM_PH_' + n + '.fbx'))
    task.destination_path = folder
    task.destination_name = 'SM_PH_' + n
    task.replace_existing = True
    task.automated = True
    task.options = op
    task.save = True
    tools.import_asset_tasks([task])
    mesh = ed.load_asset(folder + '/SM_PH_' + n)
    assert mesh, 'mesh ' + n
    mats = list(mesh.get_editor_property('static_materials'))
    if not mats:
        slot = u.StaticMaterial()
        slot.set_editor_property('material_interface', MATS[n])
        mats = [slot]
        log('SLOTS %s created one slot' % n)
    else:
        for slot in mats:
            slot.set_editor_property('material_interface', MATS[n])
    mesh.set_editor_property('static_materials', mats)
    ed.save_loaded_asset(mesh, False)
    return mesh


u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
if ed.does_directory_exist(folder):
    ed.delete_directory(folder)
ed.make_directory(folder)

for n in NAMES:
    MATS[n] = make_material(n)
for n in NAMES:
    mesh = import_mesh(n)
    log('MESH %s %s slots=%d %s' % (n, mesh.get_path_name(), len(mesh.get_editor_property('static_materials')),
                                    bounds_text(mesh)))
u.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log('HOUSE_IMPORT_DONE')
