"""只导入手边工作台和活动道具，沿用调查点已烘焙的手绘材质。"""
import unreal as u
from pathlib import Path

folder='/Game/Mill/Handwork'
root=Path(u.Paths.project_dir()).resolve()/'ArtSource/Mill/Handwork'
ed=u.EditorAssetLibrary
ed.make_directory(folder)
mat=ed.load_asset('/Game/Mill/Inquiry/M_InquiryPaint')
assert mat
for path in sorted(root.glob('SM_*.fbx')):
    task=u.AssetImportTask()
    task.filename=str(path);task.destination_path=folder;task.destination_name=path.stem
    task.automated=True;task.replace_existing=True;task.save=True
    options=u.FbxImportUI()
    options.automated_import_should_detect_type=False
    options.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    options.import_as_skeletal=False;options.import_materials=False;options.import_textures=False
    data=options.static_mesh_import_data
    data.combine_meshes=True;data.auto_generate_collision=False;data.generate_lightmap_u_vs=False
    task.options=options
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset=ed.load_asset(folder+'/'+path.stem)
    assert task.imported_object_paths and isinstance(asset,u.StaticMesh),path
    asset.set_material(0,mat);ed.save_loaded_asset(asset,False)
    assert asset.get_material(0)==mat
    u.log('HANDWORK_INSTALLED '+path.stem)
assert len(list(root.glob('SM_*.fbx')))==6

