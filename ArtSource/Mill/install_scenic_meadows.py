"""把磨坊的生活道具、蜂场、田地和花坡写入现有的不来梅岛关卡。"""
import hashlib
import sys
from pathlib import Path
import unreal as u

root=Path(u.Paths.project_dir()).resolve()
source=root/'ArtSource/Mill'
sys.path[:0]=[str(source),str(root/'ArtSource/TripoAssets')]
from scenic_fields_layout import gardens
from mill_lane import ground
from install_mill_provisions import install as mill_provisions
from west_river_dressing import install as river_props
from install_north_apiary import install as apiary

destination='/Game/Mill/Scenery'
ed=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
mel=u.MaterialEditingLibrary

def art_file(file):
    asset_path=destination+'/'+file.stem
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    old=ed.load_asset(asset_path) if ed.does_asset_exist(asset_path) else None
    if old and ed.get_metadata_tag(old,'SourceDigest')==digest:return old
    task=u.AssetImportTask()
    task.filename=str(file);task.destination_path=destination;task.destination_name=file.stem
    task.automated=True;task.save=True;task.replace_existing=bool(old);task.replace_existing_settings=bool(old)
    if file.suffix=='.fbx':
        opt=u.FbxImportUI()
        opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False
        mesh=opt.static_mesh_import_data
        mesh.combine_meshes=True;mesh.auto_generate_collision=False;mesh.generate_lightmap_u_vs=False
        mesh.vertex_color_import_option=u.VertexColorImportOption.REPLACE
        task.options=opt
    tools.import_asset_tasks([task])
    asset=ed.load_asset(asset_path)
    assert asset and task.imported_object_paths,file
    ed.set_metadata_tag(asset,'SourceDigest',digest)
    ed.save_loaded_asset(asset,False)
    return asset

def painted_crop(atlas):
    path=destination+'/M_WindInTheFields'
    material=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset('M_WindInTheFields',destination,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(material)
    material.set_editor_property('two_sided',True)
    material.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
    material.set_editor_property('opacity_mask_clip_value',.34)
    add=lambda node:mel.create_material_expression(material,node)
    image=add(u.MaterialExpressionTextureSample);image.texture=atlas
    assert mel.connect_material_property(image,'A',u.MaterialProperty.MP_OPACITY_MASK)
    for amount,prop in ((.60,u.MaterialProperty.MP_BASE_COLOR),(.34,u.MaterialProperty.MP_EMISSIVE_COLOR)):
        mix=add(u.MaterialExpressionMultiply);factor=add(u.MaterialExpressionConstant);factor.r=amount
        assert mel.connect_material_expressions(factor,'',mix,'B')
        assert mel.connect_material_expressions(image,'RGB',mix,'A') and mel.connect_material_property(mix,'',prop)
    wind=add(u.MaterialExpressionCustom)
    args=[]
    for name in ('Place','Clock','Stem'):
        inp=u.CustomInput();inp.set_editor_property('input_name',name);args.append(inp)
    wind.set_editor_property('inputs',args)
    wind.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    wind.set_editor_property('code','float wave=sin(Clock*1.7+Place.x*.010+Place.y*.005)+.32*sin(Clock*2.9+Place.y*.023);return float3(2.5,1.1,-.15)*wave*Stem;')
    assert mel.connect_material_expressions(add(u.MaterialExpressionWorldPosition),'',wind,'Place')
    assert mel.connect_material_expressions(add(u.MaterialExpressionTime),'',wind,'Clock')
    assert mel.connect_material_expressions(add(u.MaterialExpressionVertexColor),'R',wind,'Stem')
    assert mel.connect_material_property(wind,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    rough=add(u.MaterialExpressionConstant);rough.r=.94;mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(material);assert ed.save_loaded_asset(material,False)
    return material

def install():
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    ed.make_directory(destination)
    folder=source/'Scenery'
    atlas=art_file(folder/'T_FieldBotanics.png')
    mat=painted_crop(atlas)
    mill_provisions(by);river_props();apiary(by)
    for name,(center,_) in gardens.items():
        mesh=art_file(folder/('SM_'+name+'.fbx'));mesh.set_material(0,mat)
        assert ed.save_loaded_asset(mesh,False)
        pos=u.Vector(*center,ground(*center))
        actor=by.get(name) or actors.spawn_actor_from_class(u.StaticMeshActor,pos)
        actor.modify();actor.set_actor_label(name);actor.tags=['MillAuthored','FieldBotanics',name]
        actor.set_actor_location(pos,False,False)
        comp=actor.static_mesh_component;comp.set_static_mesh(mesh);comp.set_material(0,mat)
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);comp.set_cast_shadow(False)
        u.log('SCENIC_CROP '+name+' '+str(mesh.get_bounding_box()))
    assert levels.save_current_level()
    u.log('BREMEN_SCENERY_SAVED')

if __name__=='__main__':install()

