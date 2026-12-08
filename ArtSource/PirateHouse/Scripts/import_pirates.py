"""导入三个海盗角色：骨骼网格、贴图与材质。"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'Rig'
folder = '/Game/Characters/Pirates'
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
if ed.does_directory_exist(folder):
    ed.delete_directory(folder)
ed.make_directory(folder)

NAMES = ['PirateChief', 'PirateDwarf', 'PirateCloak']
SKELETONS = {}

def bounds_text(asset):
    try:
        b = asset.get_bounds()
        e = b.box_extent
        o = b.origin
        return 'origin=(%.1f,%.1f,%.1f) extent=(%.1f,%.1f,%.1f)' % (o.x, o.y, o.z, e.x, e.y, e.z)
    except Exception as ex:
        return 'bounds_error=' + str(ex)

for ref in ['/Game/Characters/Ahe/AutoRig/SK_AheARP', '/Game/Mill/Animals/OldDonkey/SK_OldDonkey',
            '/Game/Mill/Animals/LaneHound/SK_LaneHound', '/Game/Mill/Animals/LaneRooster/SK_LaneRooster',
            '/Game/Mill/Animals/Cat/SK_Cat']:
    a = ed.load_asset(ref)
    if a:
        u.log('PIRATE_REF ' + ref + ' ' + bounds_text(a))

for n in NAMES:
    t = u.AssetImportTask()
    t.filename = str(src / ('T_' + n + '.png'))
    t.destination_path = folder
    t.destination_name = 'T_' + n
    t.replace_existing = True
    t.automated = True
    t.save = True
    tools.import_asset_tasks([t])
    tex = ed.load_asset(folder + '/T_' + n)
    assert tex, 'texture ' + n

    mname = 'M_' + n
    m = ed.load_asset(folder + '/' + mname) if ed.does_asset_exist(folder + '/' + mname) else tools.create_asset(mname, folder, u.Material, u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property('two_sided', True)
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
    s = mel.create_material_expression(m, u.MaterialExpressionTextureSample)
    s.set_editor_property('texture', tex)
    assert mel.connect_material_property(s, 'RGB', u.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, u.MaterialExpressionConstant)
    r.set_editor_property('r', 0.8)
    assert mel.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    ed.save_loaded_asset(m, False)

    op = u.FbxImportUI()
    op.automated_import_should_detect_type = False
    op.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH
    op.import_as_skeletal = True
    op.import_materials = False
    op.import_textures = False
    op.create_physics_asset = False
    op.import_mesh = True
    op.import_animations = False
    task = u.AssetImportTask()
    task.filename = str(src / ('SK_' + n + '.fbx'))
    task.destination_path = folder
    task.destination_name = 'SK_' + n
    task.replace_existing = True
    task.automated = True
    task.options = op
    task.save = True
    tools.import_asset_tasks([task])
    mesh = ed.load_asset(folder + '/SK_' + n)
    assert mesh, 'mesh ' + n
    slots = list(mesh.get_editor_property('materials'))
    for slot in slots:
        slot.set_editor_property('material_interface', m)
    mesh.set_editor_property('materials', slots)
    ed.save_loaded_asset(mesh, False)
    sk = mesh.get_editor_property('skeleton')
    assert sk, 'skeleton ' + n
    ed.save_loaded_asset(sk, False)
    skpath = sk.get_path_name()
    assert n in skpath, 'skeleton was reused: ' + skpath
    assert skpath not in SKELETONS.values(), 'duplicate skeleton ' + skpath
    SKELETONS[n] = skpath
    u.log('PIRATE_READY ' + n + ' mesh=' + mesh.get_path_name() + ' skel=' + sk.get_path_name() + ' slots=' + str(len(slots)) + ' ' + bounds_text(mesh))

u.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
u.log('PIRATES_IMPORT_DONE')
