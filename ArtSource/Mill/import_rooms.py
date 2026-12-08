"""导入阁楼和店铺的可编辑网格，保存各自的材质及静态资产。"""
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()/'ArtSource'/'Mill'
ed=u.EditorAssetLibrary; tools=u.AssetToolsHelpers.get_asset_tools(); folder='/Game/Mill/Rooms'
ed.make_directory(folder)
for name in ('Attic','Shop'):
    task=u.AssetImportTask();task.filename=str(root/'Meshes'/(name+'Room.fbx'));task.destination_path=folder;task.destination_name=name+'Room'
    task.automated=True;task.replace_existing=True;task.save=True
    opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True
    opt.static_mesh_import_data.auto_generate_collision=False; opt.static_mesh_import_data.generate_lightmap_u_vs=False
    task.options=opt;tools.import_asset_tasks([task]);mesh=ed.load_asset(folder+'/'+name+'Room');assert mesh
    mat_name='M_'+name+'Wash';mi=ed.load_asset(folder+'/'+mat_name) if ed.does_asset_exist(folder+'/'+mat_name) else tools.create_asset(mat_name,folder,u.Material,u.MaterialFactoryNew())
    mel=u.MaterialEditingLibrary; mel.delete_all_material_expressions(mi)
    mi.set_editor_property('two_sided',True)
    tex=mel.create_material_expression(mi,u.MaterialExpressionTextureSample);tex.set_editor_property('texture',ed.load_asset('/Game/Paint/'+name))
    for amount,property in [(.7,u.MaterialProperty.MP_EMISSIVE_COLOR),(.27,u.MaterialProperty.MP_BASE_COLOR)]:
        mul=mel.create_material_expression(mi,u.MaterialExpressionMultiply);mul.set_editor_property('const_b',amount);mel.connect_material_expressions(tex,'RGB',mul,'A');mel.connect_material_property(mul,'',property)
    mel.recompile_material(mi);ed.save_loaded_asset(mi,False)
    mesh.set_material(0,mi);ed.save_loaded_asset(mesh,False);u.log('ROOM_IMPORTED '+name)
