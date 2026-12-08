"""重导海盗蒙皮和动作，复用已发布的骨架与手绘材质。"""
from pathlib import Path
import unreal as u

editor=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
source=Path(u.Paths.project_dir()).resolve()/'ArtSource/PirateHouse/Rig/MotionRepair'
folder='/Game/Characters/Pirates'
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

def import_part(name,clip,skeleton):
    mesh=not clip
    target=('SK_'+name) if mesh else ('AS_'+name+'_'+clip)
    path=folder if mesh else folder+'/Anim'
    fbx=source/((target if mesh else name+'_'+clip)+'.fbx')
    assert fbx.exists(),fbx
    ui=u.FbxImportUI();ui.automated_import_should_detect_type=False
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH if mesh else u.FBXImportType.FBXIT_ANIMATION
    ui.import_as_skeletal=True;ui.import_mesh=mesh;ui.import_animations=not mesh
    ui.skeleton=skeleton;ui.create_physics_asset=False;ui.import_materials=False;ui.import_textures=False
    task=u.AssetImportTask();task.filename=str(fbx);task.destination_path=path;task.destination_name=target
    task.replace_existing=True;task.replace_existing_settings=True;task.automated=True;task.save=False;task.options=ui
    tools.import_asset_tasks([task]);asset=editor.load_asset(path+'/'+target)
    assert task.imported_object_paths and asset.get_editor_property('skeleton')==skeleton,(target,task.imported_object_paths)
    if mesh:
        slots=list(asset.materials);assert len(slots)==1
        slots[0].material_interface=editor.load_asset(folder+'/M_'+name)
        asset.materials=slots
    else:
        assert asset.get_play_length()>.4,target
    editor.save_loaded_asset(asset,False)
    u.log('PIRATE_REPAIRED '+target)

before=u.SystemLibrary.get_console_variable_int_value('Interchange.FeatureFlags.Import.FBX')
try:
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    for label in ['Chief','Cloak','Dwarf']:
        name='Pirate'+label
        skeleton=editor.load_asset(folder+'/SK_'+name+'_Skeleton')
        for clip in ('','Idle','Startle','Run'):import_part(name,clip,skeleton)
finally:
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX %d'%before)
