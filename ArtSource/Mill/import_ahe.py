"""把阿禾的变形网格与动作分别导入 UE，同一角色共用骨架与色板材质。"""
import unreal as u
from pathlib import Path
src=Path(u.Paths.project_dir()).resolve()/'ArtSource'/'Characters'/'Ahe'
ed=u.EditorAssetLibrary;at=u.AssetToolsHelpers.get_asset_tools();folder='/Game/Characters/Ahe';ed.make_directory(folder)
# 以经典 FBX 骨骼导入器保持 Blender 骨名和动画序列对应。
def task(name,option):
    op=u.AssetImportTask();op.filename=str(src/(name+'.fbx'));op.destination_name=name;op.destination_path=folder
    op.replace_existing=True;op.automated=True;op.save=True;op.options=option
    at.import_asset_tasks([op]);u.log('AHE_IMPORT '+name+' '+str(op.imported_object_paths))
def options():
    opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.import_materials=False;opt.import_textures=False
    opt.import_as_skeletal=True;return opt
opt=options();opt.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH;opt.import_mesh=True;opt.import_animations=False;opt.create_physics_asset=False
opt.skeletal_mesh_import_data.vertex_color_import_option=u.VertexColorImportOption.REPLACE
task('SK_Ahe',opt)
mesh=ed.load_asset(folder+'/SK_Ahe');assert mesh
paint=ed.load_asset('/Game/Mill/M_Gouache')
paint.set_editor_property('used_with_skeletal_mesh',True);u.MaterialEditingLibrary.recompile_material(paint);ed.save_loaded_asset(paint,False)
mats=list(mesh.get_editor_property('materials'))
for i,slot in enumerate(mats):
    slot.set_editor_property('material_interface',paint)
    mats[i]=slot
mesh.set_editor_property('materials',mats)
assert mesh.get_editor_property('materials')[0].get_editor_property('material_interface')
ed.save_loaded_asset(mesh,False)
skel=mesh.get_editor_property('skeleton');assert skel;ed.save_loaded_asset(skel,False);u.log('AHE_SKELETON '+skel.get_path_name())
for name in ('Ahe_Walk','Ahe_Idle','Ahe_JointChecks'):
    opt=options();opt.mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION;opt.import_mesh=False;opt.import_animations=True;opt.skeleton=skel
    task(name,opt)
    a=ed.load_asset(folder+'/'+name);assert isinstance(a,u.AnimSequence),name
    u.log('AHE_CLIP '+name+' '+str(a.get_play_length()))
u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
u.log('AHE_IMPORT_COMPLETE')
