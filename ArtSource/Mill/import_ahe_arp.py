"""导入从 Auto-Rig Pro 实际求解的游戏变形骨与逐帧烘焙的动作。"""
from pathlib import Path
import unreal as u
r=Path(u.Paths.project_dir()).resolve();src=r/'ArtSource/TripoAssets/Ahe/AutoRig';folder='/Game/Characters/Ahe/AutoRig'
ed=u.EditorAssetLibrary;ed.make_directory(folder);tools=u.AssetToolsHelpers.get_asset_tools()
def import_fbx(name,kind,skeleton=None):
 op=u.FbxImportUI();op.automated_import_should_detect_type=False;op.mesh_type_to_import=kind;op.import_as_skeletal=True
 op.import_materials=False;op.import_textures=False;op.create_physics_asset=False;op.skeleton=skeleton
 is_anim=kind==u.FBXImportType.FBXIT_ANIMATION;op.import_mesh=not is_anim;op.import_animations=is_anim
 t=u.AssetImportTask();t.filename=str(src/(name+'.fbx'));t.destination_path=folder;t.destination_name=name;t.replace_existing=True;t.automated=True;t.options=op;t.save=True
 tools.import_asset_tasks([t]);obj=ed.load_asset(folder+'/'+name);assert obj and t.imported_object_paths,name
 return obj
existing=folder+'/SK_AheARP_Skeleton'
mesh=import_fbx('SK_AheARP',u.FBXImportType.FBXIT_SKELETAL_MESH,ed.load_asset(existing) if ed.does_asset_exist(existing) else None)
texture_task=u.AssetImportTask();texture_task.filename=str(src.parent/'T_AheStory.png');texture_task.destination_path='/Game/Characters/Ahe';texture_task.destination_name='T_AheStory'
texture_task.replace_existing=True;texture_task.automated=True;texture_task.save=True;tools.import_asset_tasks([texture_task])
assert texture_task.imported_object_paths
mat=ed.load_asset('/Game/Characters/Ahe/M_AheStory');assert mat
slots=list(mesh.get_editor_property('materials'))
for slot in slots:slot.set_editor_property('material_interface',mat)
mesh.set_editor_property('materials',slots);ed.save_loaded_asset(mesh,False)
sk=mesh.get_editor_property('skeleton');assert sk;ed.save_loaded_asset(sk,False)
for name in ('AheARP_Walk','AheARP_Run','AheARP_Idle','AheARP_JointChecks'):
 a=import_fbx(name,u.FBXImportType.FBXIT_ANIMATION,sk)
 assert isinstance(a,u.AnimSequence) and a.get_editor_property('skeleton')==sk and a.get_play_length()>0
 u.log('ARP_CLIP '+name+' '+str(a.get_play_length()))
u.SystemLibrary.execute_console_command(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(),'Paperbound.BakeGaits')
assert ed.does_asset_exist(folder+'/BS_AheGaits')
u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True);u.log('ARP_GAME_READY '+mesh.get_path_name())