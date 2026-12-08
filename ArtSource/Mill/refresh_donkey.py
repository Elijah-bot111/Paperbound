"""只把重烘的老驴接回工程：贴图、静态网格与带红色围巾的材质，不碰关卡。

材质与 art_pass.py 第 12 步完全一致（自定义节点 + 缩放 + 粗糙度），不能改用 tint_material，
否则围巾的红色处理会丢。
"""
from pathlib import Path
import hashlib, unreal as u
root=Path(u.Paths.project_dir()).resolve();art=root/'ArtSource'/'TripoAssets'/'Musicians';folder='/Game/Mill/Tripo'
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();mel=u.MaterialEditingLibrary

def asset_file(path):
    name=path.stem;dst=folder+'/'+name
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    existing=ed.load_asset(dst) if ed.does_asset_exist(dst) else None
    task=u.AssetImportTask();task.filename=str(path);task.destination_path=folder;task.destination_name=name;task.automated=True;task.save=True
    task.replace_existing=bool(existing);task.replace_existing_settings=bool(existing)
    if path.suffix=='.fbx':
        opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False
        sm=opt.static_mesh_import_data;sm.combine_meshes=True;sm.auto_generate_collision=False;sm.generate_lightmap_u_vs=False;sm.vertex_color_import_option=u.VertexColorImportOption.REPLACE;task.options=opt
    tools.import_asset_tasks([task]);a=ed.load_asset(dst);assert a and task.imported_object_paths,name
    ed.set_metadata_tag(a,'SourceDigest',digest);ed.save_loaded_asset(a,False)
    return a

def fresh(name):
    path=folder+'/'+name
    m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    return m

def custom(m,kind,code,**inputs):
    s=mel.create_material_expression(m,u.MaterialExpressionCustom);args=[]
    for k in inputs:
        i=u.CustomInput();i.set_editor_property('input_name',k);args.append(i)
    s.set_editor_property('inputs',args);s.set_editor_property('output_type',kind);s.set_editor_property('code',code)
    for k,v in inputs.items():assert mel.connect_material_expressions(v,'',s,k),k
    return s

def finish(m):
    rough=mel.create_material_expression(m,u.MaterialExpressionConstant);rough.set_editor_property('r',.93)
    assert mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m);ed.save_loaded_asset(m);return m

def scaled(m,src,amount,out):
    mul=mel.create_material_expression(m,u.MaterialExpressionMultiply);mul.set_editor_property('const_b',amount)
    assert mel.connect_material_expressions(src,'',mul,'A') and mel.connect_material_property(mul,'',out)
    return mul

tex=asset_file(art/'T_OldDonkey.png')
model=asset_file(art/'SM_OldDonkey.fbx')

dm=fresh('M_OldDonkey');dm.set_editor_property('used_with_skeletal_mesh',True)
ds=mel.create_material_expression(dm,u.MaterialExpressionTextureSample);ds.texture=tex
dc=custom(dm,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float3 g=lerp(C,float3(lum,lum,lum),.35)*float3(.76,.58,.40);float strap=smoothstep(.22,.36,C.r-C.g);return lerp(g,float3(.83,.097,.032),strap);',C=ds)
de=custom(dm,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float3 g=lerp(C,float3(lum,lum,lum),.35)*float3(.76,.58,.40);float strap=smoothstep(.22,.36,C.r-C.g);return lerp(g*.03,float3(.09,.006,.004),strap);',C=ds)
scaled(dm,dc,.60,u.MaterialProperty.MP_BASE_COLOR)
scaled(dm,de,1.,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(dm)
model.set_material(0,dm);ed.save_loaded_asset(model)
u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
u.log('DONKEY_REFRESH_READY')
