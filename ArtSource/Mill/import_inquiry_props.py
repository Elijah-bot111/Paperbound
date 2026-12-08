"""把九个互动实物与共用彩绘材质导入 UE，不修改任何地图。"""
from pathlib import Path
import unreal as u

root=Path(u.Paths.project_dir()).resolve()/'ArtSource/Mill/Inquiry'
folder='/Game/Mill/Inquiry'
ed=u.EditorAssetLibrary
ed.make_directory(folder)
tools=u.AssetToolsHelpers.get_asset_tools()
mel=u.MaterialEditingLibrary

def source(path):
    dest=folder+'/'+path.stem
    task=u.AssetImportTask()
    task.filename=str(path)
    task.destination_path=folder
    task.destination_name=path.stem
    task.automated=True
    task.save=True
    task.replace_existing=ed.does_asset_exist(dest)
    if path.suffix=='.fbx':
        opt=u.FbxImportUI()
        opt.automated_import_should_detect_type=False
        opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_as_skeletal=False
        opt.import_materials=False
        opt.import_textures=False
        sm=opt.static_mesh_import_data
        sm.combine_meshes=True
        sm.auto_generate_collision=False
        sm.generate_lightmap_u_vs=False
        task.options=opt
    tools.import_asset_tasks([task])
    obj=ed.load_asset(dest)
    assert obj and task.imported_object_paths,path
    return obj

def node(cls):
    return mel.create_material_expression(mat,cls)

def link(a,pin,b,input):
    assert mel.connect_material_expressions(a,pin,b,input)

def output(a,pin,prop):
    assert mel.connect_material_property(a,pin,prop)

paint=source(root/'T_InquiryPaint.png')
surface=source(root/'T_InquirySurface.png')
surface.set_editor_property('srgb',False)
surface.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
ed.save_loaded_asset(surface,False)
matpath=folder+'/M_InquiryPaint'
mat=ed.load_asset(matpath) if ed.does_asset_exist(matpath) else tools.create_asset('M_InquiryPaint',folder,u.Material,u.MaterialFactoryNew())
mel.delete_all_material_expressions(mat)
mat.set_editor_property('two_sided',True)
albedo=node(u.MaterialExpressionTextureSample);albedo.texture=paint
mask=node(u.MaterialExpressionTextureSample);mask.texture=surface;mask.sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS
output(albedo,'RGB',u.MaterialProperty.MP_BASE_COLOR)
output(mask,'R',u.MaterialProperty.MP_ROUGHNESS)
output(mask,'G',u.MaterialProperty.MP_METALLIC)
# 仅灯罩的玻璃增强暖光；其余材质仅用少量反射色，让夜景中的轮廓可读。
ambient=node(u.MaterialExpressionConstant);ambient.r=.10
brightness=node(u.MaterialExpressionConstant);brightness.r=1.5
gain=node(u.MaterialExpressionMultiply);link(mask,'B',gain,'A');link(brightness,'',gain,'B')
summed=node(u.MaterialExpressionAdd);link(ambient,'',summed,'A');link(gain,'',summed,'B')
emit=node(u.MaterialExpressionMultiply);link(albedo,'RGB',emit,'A');link(summed,'',emit,'B')
output(emit,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(mat);ed.save_loaded_asset(mat,False)
for file in sorted(root.glob('SM_*.fbx')):
    mesh=source(file)
    mesh.set_material(0,mat);ed.save_loaded_asset(mesh,False)
    assert mesh.get_material(0)==mat
assert len(list(root.glob('SM_*.fbx')))==9
u.log('NINE_INQUIRY_PROPS_INSTALLED')

