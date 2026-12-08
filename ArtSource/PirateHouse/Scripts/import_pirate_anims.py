"""导入三个海盗角色的动画 FBX（Idle / Startle / Run），并挂到已有骨架上。

用法（UE 编辑器内，Python 控制台或 -ExecutePythonScript）：
    exec(open(r'<project>/ArtSource/PirateHouse/Scripts/import_pirate_anims.py').read())

源文件（由 Blender 导出，骨架骨表 136 根，与 SK_Pirate*.fbx 一致）：
    <project>/ArtSource/PirateHouse/Rig/Anim/Pirate<Name>_Idle.fbx
    <project>/ArtSource/PirateHouse/Rig/Anim/Pirate<Name>_Startle.fbx
    <project>/ArtSource/PirateHouse/Rig/Anim/Pirate<Name>_Run.fbx

产物：
    /Game/Characters/Pirates/Anim/AS_Pirate<Name>_Idle
    /Game/Characters/Pirates/Anim/AS_Pirate<Name>_Startle
    /Game/Characters/Pirates/Anim/AS_Pirate<Name>_Run

骨架复用：动画挂到 import_pirates2.py 导入时建立的
    /Game/Characters/Pirates/SK_Pirate<Name>_Skeleton
本脚本不新建骨架、不导入网格、不碰材质。

UE 5.7 默认走 Interchange，Interchange 会忽略 FbxImportUI 的选项并且倾向于
自己建骨架，导致动画挂不到既有骨架上。因此这里临时关闭 Interchange 的 FBX
支持（Interchange.FeatureFlags.Import.FBX 0），走旧导入器，最后恢复原值。
"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'Rig' / 'Anim'
skel_folder = '/Game/Characters/Pirates'
anim_folder = '/Game/Characters/Pirates/Anim'

NAMES = ['PirateChief', 'PirateCloak', 'PirateDwarf']
CLIPS = ['Idle', 'Startle', 'Run']

# 只有 Idle / Run 是循环片段（首尾帧姿势完全一致），Startle 是一次性动作
LOOPING = {'Idle': True, 'Startle': False, 'Run': True}

ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()


def log(msg):
    u.log('PIRATE_ANIM ' + str(msg))


def world():
    try:
        return u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return None


def set_interchange_fbx(enabled):
    """切换 Interchange 的 FBX 支持，返回切换前的状态（None 表示读不到）。"""
    w = world()
    if w is None:
        return None
    before = None
    try:
        before = u.SystemLibrary.get_console_variable_int_value(
            'Interchange.FeatureFlags.Import.FBX')
    except Exception:
        before = None
    try:
        u.SystemLibrary.execute_console_command(
            w, 'Interchange.FeatureFlags.Import.FBX %d' % (1 if enabled else 0))
    except Exception as ex:
        log('INTERCHANGE_TOGGLE_FAILED ' + str(ex))
    return before


def find_skeleton(name):
    """找已有骨架：/Game/Characters/Pirates/SK_Pirate<Name>_Skeleton"""
    path = skel_folder + '/SK_' + name + '_Skeleton'
    sk = ed.load_asset(path)
    if sk is None:
        sk = ed.load_asset(skel_folder + '/SK_' + name)
        if sk is not None:
            try:
                sk = sk.get_editor_property('skeleton')
            except Exception:
                sk = None
    if sk is None:
        log('SKELETON_MISSING ' + name + ' (expected ' + path + ')')
    return sk


def set_loop(seq):
    """给循环片段打上循环标记（不同 UE 版本的属性名不一样，逐个尝试）。"""
    for prop in ('bLoop', 'loop'):
        try:
            seq.set_editor_property(prop, True)
            return prop
        except Exception:
            continue
    return None


def import_anim(name, clip, skeleton):
    """导入一个动画片段，返回生成的资产或 None。"""
    fbx = src / ('Pirate%s_%s.fbx' % (name[6:], clip))
    if not fbx.is_file():
        log('FBX_MISSING ' + str(fbx))
        return None

    op = u.FbxImportUI()
    op.automated_import_should_detect_type = False
    # 只导动画，不要在动画 FBX 里再生成一份网格
    op.mesh_type_to_import = u.FBXImportType.FBXIT_ANIMATION
    op.import_as_skeletal = True
    op.import_mesh = False
    op.import_animations = True
    op.import_materials = False
    op.import_textures = False
    op.create_physics_asset = False
    op.skeleton = skeleton

    asset_name = 'AS_' + name + '_' + clip
    task = u.AssetImportTask()
    task.filename = str(fbx)
    task.destination_path = anim_folder
    task.destination_name = asset_name
    task.replace_existing = True
    task.automated = True
    task.options = op
    task.save = True

    tools.import_asset_tasks([task])

    seq = ed.load_asset(anim_folder + '/' + asset_name)
    if seq is None:
        log('IMPORT_FAILED ' + asset_name)
        return None

    prop = set_loop(seq) if LOOPING.get(clip) else None
    if LOOPING.get(clip) and prop is None:
        log('LOOP_FLAG_UNAVAILABLE ' + asset_name)

    ed.save_loaded_asset(seq, False)
    frames = 0
    try:
        frames = int(seq.get_editor_property('number_of_sampled_keys'))
    except Exception:
        pass
    length = 0.0
    for name in ('sequence_length', 'play_length'):
        try:
            length = float(seq.get_editor_property(name))
            break
        except Exception:
            continue
    log('IMPORTED %s -> %s frames=%d length=%.3f loop=%s skeleton=%s' % (
        fbx.name, seq.get_path_name(), frames, length, prop,
        skeleton.get_path_name() if skeleton else 'None'))
    return seq


def main():
    if not ed.does_directory_exist(anim_folder):
        ed.make_directory(anim_folder)

    before = set_interchange_fbx(False)
    log('INTERCHANGE_FBX_DISABLED (was %s)' % before)
    try:
        done = 0
        for name in NAMES:
            skeleton = find_skeleton(name)
            if skeleton is None:
                continue
            for clip in CLIPS:
                if import_anim(name, clip, skeleton) is not None:
                    done += 1
        u.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
        log('DONE imported=%d/%d' % (done, len(NAMES) * len(CLIPS)))
    finally:
        if before is not None:
            set_interchange_fbx(bool(before))
            log('INTERCHANGE_FBX_RESTORED %s' % before)


main()
