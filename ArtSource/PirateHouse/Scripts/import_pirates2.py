"""导入三个海盗角色：骨骼网格、贴图与材质。

UE 5.7 默认用 Interchange 导入 FBX，它会在目标目录里找现成骨架复用，
三个角色的骨树不同名时合并失败（cannot merge bone tree with the existing skeleton）。
策略 A：运行时关闭 Interchange 的 FBX 支持，改用旧导入器（尊重 FbxImportUI，每个网格各自建骨架）。
策略 B：Interchange 保持开启，但每个角色导入到互相独立的顶层目录。
先试 A，失败再试 B。
"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'Rig'
folder = '/Game/Characters/Pirates'
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

NAMES = ['PirateChief', 'PirateDwarf', 'PirateCloak']
MATS = {}
SKELETONS = {}


def log(msg):
    u.log('PIRATE ' + msg)


def bounds_text(asset):
    try:
        b = asset.get_bounds()
        e = b.box_extent
        o = b.origin
        return 'origin=(%.1f,%.1f,%.1f) extent=(%.1f,%.1f,%.1f)' % (o.x, o.y, o.z, e.x, e.y, e.z)
    except Exception as ex:
        return 'bounds_error=' + str(ex)


def set_flag(obj, names):
    for nm in names:
        try:
            obj.set_editor_property(nm, True)
            return nm
        except Exception:
            continue
    return None


def clean():
    if ed.does_directory_exist(folder):
        ed.delete_directory(folder)
    ed.make_directory(folder)


def make_material(n):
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
    ed.save_loaded_asset(tex, False)

    mname = 'M_' + n
    m = tools.create_asset(mname, folder, u.Material, u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property('two_sided', True)
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
    flag = set_flag(m, ['used_with_skeletal_mesh', 'b_used_with_skeletal_mesh'])
    s = mel.create_material_expression(m, u.MaterialExpressionTextureSample)
    s.set_editor_property('texture', tex)
    assert mel.connect_material_property(s, 'RGB', u.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, u.MaterialExpressionConstant)
    r.set_editor_property('r', 0.8)
    assert mel.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    ed.save_loaded_asset(m, False)
    log('MATERIAL %s skel_flag=%s' % (mname, flag))
    return m


def import_mesh(n, dest):
    op = u.FbxImportUI()
    op.automated_import_should_detect_type = False
    op.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH
    op.import_as_skeletal = True
    op.import_materials = False
    op.import_textures = False
    op.create_physics_asset = False
    op.import_mesh = True
    op.import_animations = False
    op.skeleton = None
    task = u.AssetImportTask()
    task.filename = str(src / ('SK_' + n + '.fbx'))
    task.destination_path = dest
    task.destination_name = 'SK_' + n
    task.replace_existing = True
    task.automated = True
    task.options = op
    task.save = True
    tools.import_asset_tasks([task])
    mesh = ed.load_asset(dest + '/SK_' + n)
    assert mesh, 'mesh ' + n
    slots = list(mesh.get_editor_property('materials'))
    if not slots:
        sm = u.SkeletalMaterial()
        sm.set_editor_property('material_interface', MATS[n])
        slots = [sm]
        log('SLOTS %s created one slot' % n)
    else:
        for slot in slots:
            slot.set_editor_property('material_interface', MATS[n])
    mesh.set_editor_property('materials', slots)
    ed.save_loaded_asset(mesh, False)
    sk = mesh.get_editor_property('skeleton')
    assert sk, 'skeleton ' + n
    ed.save_loaded_asset(sk, False)
    return mesh, sk


def bone_names(mesh):
    for fn in ('get_bone_names',):
        try:
            lib = u.AnimationLibrary
            names = getattr(lib, fn)(mesh)
            return [str(x) for x in names]
        except Exception as ex:
            log('BONE_NAMES_ERR ' + str(ex))
    return []


def attempt(tag, legacy, split):
    global SKELETONS
    SKELETONS = {}
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX %d' % (0 if legacy else 1))
    clean()
    for n in NAMES:
        MATS[n] = make_material(n)
    for n in NAMES:
        dest = ('/Game/Characters/Pirates_' + n) if split else folder
        if split and not ed.does_directory_exist(dest):
            ed.make_directory(dest)
        try:
            mesh, sk = import_mesh(n, dest)
        except Exception as ex:
            log('ATTEMPT %s EXCEPTION %s %s' % (tag, n, ex))
            return False
        skpath = sk.get_path_name()
        if n not in skpath or skpath in SKELETONS.values():
            log('ATTEMPT %s FAILED %s skel=%s' % (tag, n, skpath))
            return False
        SKELETONS[n] = skpath
        log('ATTEMPT %s OK %s mesh=%s skel=%s slots=%d %s' % (tag, n, mesh.get_path_name(), skpath,
                                                             len(mesh.get_editor_property('materials')),
                                                             bounds_text(mesh)))
        bn = bone_names(mesh)
        if bn:
            log('BONES %s count=%d first=%s' % (n, len(bn), bn[:10]))
    return True


for ref in ['/Game/Characters/Ahe/AutoRig/SK_AheARP', '/Game/Mill/Animals/OldDonkey/SK_OldDonkey',
            '/Game/Mill/Animals/LaneHound/SK_LaneHound', '/Game/Mill/Animals/LaneRooster/SK_LaneRooster',
            '/Game/Mill/Animals/Cat/SK_Cat']:
    a = ed.load_asset(ref)
    if a:
        log('REF ' + ref + ' ' + bounds_text(a))

ok = attempt('legacy', True, False)
if not ok:
    log('LEGACY_FAILED -> trying interchange split folders')
    ok = attempt('interchange_split', False, True)
assert ok, 'all import strategies failed'
u.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log('PIRATES_IMPORT_DONE ' + str(SKELETONS))
