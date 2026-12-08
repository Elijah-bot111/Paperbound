"""导入独立家具与翻页道具，使用室内木纹、书皮和五金的彩绘材质。"""
from pathlib import Path
import hashlib,os
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
folder='/Game/Mill/Attic'
ed=u.EditorAssetLibrary
ed.make_directory(folder)
paint=ed.load_asset('/Game/Mill/Inquiry/M_InquiryPaint')
assert paint
for file in sorted((root/'ArtSource/Mill/Furnishings').glob('SM_*.fbx')):
    half=file.stem in ('SM_VolumeL','SM_VolumeR')
    if os.environ.get('ONLY_BOOK_HALVES') and not half:continue
    dest=folder+'/'+file.stem;key=hashlib.sha256(file.read_bytes()).hexdigest()
    asset=ed.load_asset(dest) if ed.does_asset_exist(dest) else None
    if not asset or ed.get_metadata_tag(asset,'SourceDigest')!=key:
        task=u.AssetImportTask();task.filename=str(file);task.destination_path=folder;task.destination_name=file.stem
        task.automated=True;task.save=False;task.replace_existing=bool(asset);task.replace_existing_settings=bool(asset)
        opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False
        opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
        opt.static_mesh_import_data.generate_lightmap_u_vs=False;task.options=opt
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);asset=ed.load_asset(dest)
        assert asset and task.imported_object_paths,file
        asset.set_material(0,(ed.load_asset(folder+'/M_AtticFurniture') or paint) if half else paint);asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        ed.set_metadata_tag(asset,'SourceDigest',key);assert ed.save_loaded_asset(asset,False)
    u.log('ATTIC_FURNITURE '+file.stem+' '+str(asset.get_bounding_box()))
assert ed.does_asset_exist(folder+'/SM_LooseLeaf') and ed.does_asset_exist(folder+'/SM_BookcaseLeft')
u.log('ATTIC_FURNITURE_READY')

