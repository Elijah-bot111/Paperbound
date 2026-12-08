"""只导入五个互动动作，沿用项目内的阿禾骨架和材质。"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
dst = '/Game/Characters/Ahe/AutoRig'
skeleton = u.EditorAssetLibrary.load_asset(dst+'/SK_AheARP_Skeleton')
assert skeleton
for name, duration in [('TurnPage',51/30),('PlayTune',63/30),('FitShoe',60/30),('TendLamp',63/30),('OpenGate',53/30)]:
    clip = 'AheARP_'+name
    options = u.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.mesh_type_to_import = u.FBXImportType.FBXIT_ANIMATION
    options.import_as_skeletal = True
    options.import_mesh = False
    options.import_animations = True
    options.import_materials = False
    options.import_textures = False
    options.create_physics_asset = False
    options.skeleton = skeleton
    task = u.AssetImportTask()
    task.filename = str(root/'ArtSource/TripoAssets/Ahe/AutoRig'/(clip+'.fbx'))
    task.destination_name = clip
    task.destination_path = dst
    task.replace_existing = True
    task.automated = True
    task.save = True
    task.options = options
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    actual = u.EditorAssetLibrary.load_asset(dst+'/'+clip)
    assert isinstance(actual,u.AnimSequence) and task.imported_object_paths
    assert actual.get_editor_property('skeleton')==skeleton and abs(actual.get_play_length()-duration)<.001
    u.log('STORY_GESTURE_IMPORTED %s %f' % (actual.get_path_name(),actual.get_play_length()))
