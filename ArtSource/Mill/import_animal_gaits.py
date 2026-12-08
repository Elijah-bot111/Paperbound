"""把磨坊动物的可走动版本接回原来的手绘材质，保存网格、动作与速度混合。"""
import unreal as ue
from pathlib import Path
r=Path(ue.Paths.project_dir()).resolve();files=r/'ArtSource/TripoAssets/Musicians/Gaits'
ed=ue.EditorAssetLibrary;tools=ue.AssetToolsHelpers.get_asset_tools()
def import_one(name,folder,animation=False,skeleton=None):
    op=ue.FbxImportUI();op.automated_import_should_detect_type=False
    op.mesh_type_to_import=ue.FBXImportType.FBXIT_ANIMATION if animation else ue.FBXImportType.FBXIT_SKELETAL_MESH
    if not animation and name in ('SK_OldDonkey','SK_LaneHound'):
        op.skeletal_mesh_import_data.set_editor_property('update_skeleton_reference_pose',True)
    op.import_as_skeletal=True;op.import_mesh=not animation;op.import_animations=animation
    op.import_materials=False;op.import_textures=False;op.create_physics_asset=False;op.skeleton=skeleton
    t=ue.AssetImportTask();t.filename=str(files/(name+'.fbx'));t.destination_path=folder;t.destination_name=name
    t.options=op;t.automated=True;t.replace_existing=True;t.save=False;tools.import_asset_tasks([t])
    assert t.imported_object_paths,name
    asset=ed.load_asset(folder+'/'+name);assert asset,name
    ed.save_loaded_asset(asset,False)
    return asset
import os
if os.environ.get('ONLY_DONKEY_BRACE'):
    folder='/Game/Mill/Animals/OldDonkey'
    import_one('Brace_OldDonkey',folder,True,ed.load_asset(folder+'/SK_OldDonkey_Skeleton'))
    names=()
elif os.environ.get('ONLY_CAT_LEAP'):
    folder='/Game/Mill/Animals/Cat'
    import_one('Leap_Cat',folder,True,ed.load_asset(folder+'/SK_Cat_Skeleton'))
    ue.log('CAT_LEAP_IMPORTED')
    names=()
else:names=('OldDonkey','LaneHound','LaneRooster','Cat')
target=os.environ.get('ONLY_ANIMAL')
if target:names=tuple(n for n in names if n==target)
for name in names:
    folder='/Game/Mill/Animals/'+name;ed.make_directory(folder)
    skel=folder+'/SK_'+name+'_Skeleton'
    mesh=import_one('SK_'+name,folder,skeleton=ed.load_asset(skel) if ed.does_asset_exist(skel) else None)
    skeleton=mesh.get_editor_property('skeleton')
    mat=ed.load_asset('/Game/Mill/Tripo/M_'+name);assert mat
    if not mat.get_editor_property('used_with_skeletal_mesh'):
        mat.set_editor_property('used_with_skeletal_mesh',True);ue.MaterialEditingLibrary.recompile_material(mat);ed.save_loaded_asset(mat,False)
    slots=list(mesh.get_editor_property('materials'))
    for slot in slots:slot.set_editor_property('material_interface',mat)
    mesh.set_editor_property('materials',slots);ed.save_loaded_asset(mesh,False)
    assert mesh.get_editor_property('materials')[0].material_interface==mat,name
    prefixes=['Idle_','Walk_']
    if name=='Cat':prefixes.append('Leap_')
    if name=='OldDonkey':prefixes.append('Brace_')
    for prefix in prefixes:
        clip=import_one(prefix+name,folder,True,skeleton)
        assert clip.get_play_length()>0 and clip.get_editor_property('skeleton')==skeleton
if names and (not target or not ed.does_asset_exist('/Game/Mill/Animals/'+target+'/BS_'+target)):ue.SystemLibrary.execute_console_command(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(),'Paperbound.BakeAnimalGaits')
assert all(ed.does_asset_exist('/Game/Mill/Animals/'+n+'/BS_'+n) for n in names)
ue.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
ue.log('MILL_ANIMALS_READY')
