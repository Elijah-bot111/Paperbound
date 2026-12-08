"""只把重做过的狗与公鸡接回工程：静态网格、贴图与材质，逻辑与 install_tripo_set.py 完全一致，但不碰关卡。"""
from pathlib import Path
import hashlib, os, unreal as u
root=Path(u.Paths.project_dir()).resolve();art=root/'ArtSource'/'TripoAssets';folder='/Game/Mill/Tripo'
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();mel=u.MaterialEditingLibrary
def asset_file(path):
 name=path.stem;dst=folder+'/'+name
 tracked=path.parent.name=='Musicians'
 digest=hashlib.sha256(path.read_bytes()).hexdigest() if tracked else ''
 existing=ed.load_asset(dst) if ed.does_asset_exist(dst) else None
 if existing and (not tracked or ed.get_metadata_tag(existing,'SourceDigest')==digest):return existing
 task=u.AssetImportTask();task.filename=str(path);task.destination_path=folder;task.destination_name=name;task.automated=True;task.save=True
 task.replace_existing=bool(existing);task.replace_existing_settings=bool(existing)
 if path.suffix=='.fbx':
  opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False
  sm=opt.static_mesh_import_data;sm.combine_meshes=True;sm.auto_generate_collision=False;sm.generate_lightmap_u_vs=False;sm.vertex_color_import_option=u.VertexColorImportOption.REPLACE;task.options=opt
 tools.import_asset_tasks([task]);a=ed.load_asset(dst);assert a and task.imported_object_paths,name
 if tracked:ed.set_metadata_tag(a,'SourceDigest',digest);ed.save_loaded_asset(a,False)
 return a
def tint_material(name,tex=None,base=.67,em=.20,mask=False):
 path=folder+'/'+name;m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
 mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
 sample=mel.create_material_expression(m,u.MaterialExpressionTextureSample if tex else u.MaterialExpressionVertexColor)
 if tex:sample.texture=tex
 if mask:
  m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.33)
  assert mel.connect_material_property(sample,'A',u.MaterialProperty.MP_OPACITY_MASK)
 for amount,out in [(base,u.MaterialProperty.MP_BASE_COLOR),(em,u.MaterialProperty.MP_EMISSIVE_COLOR)]:
  mul=mel.create_material_expression(m,u.MaterialExpressionMultiply)
  value=mel.create_material_expression(m,u.MaterialExpressionConstant);value.set_editor_property('r',amount)
  assert mel.connect_material_expressions(value,'',mul,'B')
  assert mel.connect_material_expressions(sample,'',mul,'A')
  assert mel.connect_material_property(mul,'',out)
 rough=mel.create_material_expression(m,u.MaterialExpressionConstant);rough.r=.93;mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
 mel.recompile_material(m);ed.save_loaded_asset(m);return m
for name in ('LaneHound','LaneRooster'):
 if os.environ.get('ONLY_ANIMAL') and name!=os.environ['ONLY_ANIMAL']:continue
 model=asset_file(art/'Musicians'/('SM_'+name+'.fbx'))
 coat=tint_material('M_'+name,asset_file(art/'Musicians'/('T_'+name+'.png')),.84,.18)
 model.set_material(0,coat);ed.save_loaded_asset(model)
 u.log('MUSICIANS_REFRESHED '+name)
u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
u.log('MUSICIANS_READY')
