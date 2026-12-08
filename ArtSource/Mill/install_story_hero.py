"""安装修复后的单人网格，复用动作和骨架。"""
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
src=root/'ArtSource/TripoAssets/Ahe'
folder='/Game/Characters/Ahe'
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();me=u.MaterialEditingLibrary

def import_file(filename,options=None):
    path=src/filename;t=u.AssetImportTask()
    t.filename=str(path);t.destination_name=path.stem;t.destination_path=folder
    t.replace_existing=True;t.replace_existing_settings=True;t.automated=True;t.save=True
    if options:t.options=options
    tools.import_asset_tasks([t])
    result=ed.load_asset(folder+'/'+path.stem);assert result and t.imported_object_paths,filename
    return result

opts=u.FbxImportUI();opts.automated_import_should_detect_type=False;opts.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
opts.import_as_skeletal=True;opts.import_mesh=True;opts.import_animations=False;opts.import_materials=False;opts.import_textures=False;opts.create_physics_asset=False
opts.skeleton=ed.load_asset(folder+'/SK_Ahe_Skeleton');assert opts.skeleton
mesh=import_file('SK_TripoAhe.fbx',opts)
assert mesh.get_editor_property('skeleton')==opts.skeleton
tex=import_file('T_AheStory.png')
path=folder+'/M_AheStory'
m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset('M_AheStory',folder,u.Material,u.MaterialFactoryNew())
m.set_editor_property('used_with_skeletal_mesh',True);m.set_editor_property('two_sided',True)
me.delete_all_material_expressions(m)
s=me.create_material_expression(m,u.MaterialExpressionTextureSample);s.texture=tex
for scale,prop in [(.73,u.MaterialProperty.MP_BASE_COLOR),(.25,u.MaterialProperty.MP_EMISSIVE_COLOR)]:
    mult=me.create_material_expression(m,u.MaterialExpressionMultiply);mult.set_editor_property('const_b',scale)
    assert me.connect_material_expressions(s,'RGB',mult,'A') and me.connect_material_property(mult,'',prop)
rough=me.create_material_expression(m,u.MaterialExpressionConstant);rough.r=.9
assert me.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
me.recompile_material(m);ed.save_loaded_asset(m,False)
slots=list(mesh.get_editor_property('materials'))
for i,slot in enumerate(slots):
    slot.set_editor_property('material_interface',m);slots[i]=slot
mesh.set_editor_property('materials',slots)
ed.save_loaded_asset(mesh,False);u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
u.log('STORY_HERO_READY '+mesh.get_path_name())
