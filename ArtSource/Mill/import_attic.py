"""导入阁楼新的建筑和织物、窗外树林两组颜料，但不改动任何游戏地图。"""
from pathlib import Path
import unreal as u

src=Path(u.Paths.project_dir()).resolve()/'ArtSource/Mill/AtticJoinery'
folder='/Game/Mill/Attic'
ed=u.EditorAssetLibrary
ed.make_directory(folder)
tools=u.AssetToolsHelpers.get_asset_tools()
mel=u.MaterialEditingLibrary

def source(file):
    task=u.AssetImportTask()
    task.filename=str(file);task.destination_name=file.stem;task.destination_path=folder
    task.automated=True;task.save=True;task.replace_existing=ed.does_asset_exist(folder+'/'+file.stem)
    if file.suffix.lower()=='.fbx':
        opt=u.FbxImportUI()
        opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_materials=False;opt.import_textures=False
        sm=opt.static_mesh_import_data;sm.combine_meshes=True;sm.auto_generate_collision=False;sm.generate_lightmap_u_vs=False
        task.options=opt
    tools.import_asset_tasks([task])
    asset=ed.load_asset(folder+'/'+file.stem)
    assert asset and task.imported_object_paths,file
    return asset

def surface(name,texture,diffuse,bounce):
    tex=source(src/(texture+'.png'))
    tex.set_editor_property('srgb',True);tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
    ed.save_loaded_asset(tex,False)
    path=folder+'/'+name
    mat=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True);mel.delete_all_material_expressions(mat)
    paint=mel.create_material_expression(mat,u.MaterialExpressionTextureSample);paint.texture=tex
    for amount,pin in ((diffuse,u.MaterialProperty.MP_BASE_COLOR),(bounce,u.MaterialProperty.MP_EMISSIVE_COLOR)):
        strength=mel.create_material_expression(mat,u.MaterialExpressionMultiply)
        strength.set_editor_property('const_b',amount)
        assert mel.connect_material_expressions(paint,'RGB',strength,'A')
        assert mel.connect_material_property(strength,'',pin)
    rough=mel.create_material_expression(mat,u.MaterialExpressionConstant);rough.r=.82
    assert mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat);assert ed.save_loaded_asset(mat,False)
    return mat

house=surface('M_AtticWoodAndLime','T_AtticPapers',.84,.30)
distant=surface('M_DistantDaylight','T_AtticMeadows',.29,.72)
for name,material in [('SM_GrandmotherAttic',house),('SM_AtticNeedlework',house),('SM_WindowHills',distant)]:
    mesh=source(src/(name+'.fbx'));mesh.set_material(0,material)
    if material==house:
        setup=mesh.get_editor_property('body_setup')
        setup.set_editor_property('double_sided_geometry',True)
        setup.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert ed.save_loaded_asset(mesh,False)
    assert mesh.get_material(0)==material and u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_num_uv_channels(mesh,0)==1
    u.log('ATTIC_JOINERY_IMPORTED '+name+' '+str(mesh.get_bounds()))
