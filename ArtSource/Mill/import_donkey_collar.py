"""把重烘的老驴贴图与带红色胸带的静态网格装回 /Game/Mill/Tripo。"""
from pathlib import Path
import hashlib, unreal as u
root=Path(u.Paths.project_dir()).resolve();art=root/'ArtSource'/'TripoAssets'/'Musicians';folder='/Game/Mill/Tripo'
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools()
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
asset_file(art/'T_OldDonkey.png')
asset_file(art/'SM_OldDonkey.fbx')
u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
u.log('DONKEY_COLLAR_ASSETS_READY')
