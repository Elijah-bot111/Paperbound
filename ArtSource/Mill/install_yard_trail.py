"""在现有关卡上定点安装门房小径、陆地石块和溪床碎石。"""
from pathlib import Path
import hashlib
import sys
import unreal as u

project=Path(u.Paths.project_dir()).resolve()
art=project/'ArtSource/TripoAssets'
sys.path.insert(0,str(art))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mill_lane import ground
from install_tripo_set import asset_file

folder='/Game/Mill/Tripo'

def stone_material(name,texture_name):
    """岩石原色和湿润度分开使用 RGB 与 Alpha；从源文件更新时同步更新 UE 导入缓存。"""
    ed=u.EditorAssetLibrary
    tools=u.AssetToolsHelpers.get_asset_tools()
    mel=u.MaterialEditingLibrary
    path=art/(texture_name+'.png')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    asset_path=folder+'/'+texture_name
    tex=ed.load_asset(asset_path) if ed.does_asset_exist(asset_path) else None
    if not tex or ed.get_metadata_tag(tex,'StoneAtlasDigest')!=digest:
        task=u.AssetImportTask()
        task.filename=str(path);task.destination_path=folder;task.destination_name=texture_name
        task.automated=True;task.save=True;task.replace_existing=bool(tex)
        tools.import_asset_tasks([task])
        tex=ed.load_asset(asset_path)
        if not tex or not task.imported_object_paths: raise RuntimeError('石纹图集未导入 '+asset_path)
        tex.set_editor_property('srgb',True)
        tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property('compression_no_alpha',False)
        ed.set_metadata_tag(tex,'StoneAtlasDigest',digest)
        assert ed.save_loaded_asset(tex,False)
    assert tex.blueprint_get_size_x()==2048 and tex.blueprint_get_size_y()==2048
    dst=folder+'/'+name
    mat=ed.load_asset(dst) if ed.does_asset_exist(dst) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',False)
    mel.delete_all_material_expressions(mat)
    pigment=mel.create_material_expression(mat,u.MaterialExpressionTextureSample,-490,-20)
    pigment.texture=tex
    # 背阴处留少量天光，迎光处由场景暖光表现石头的体积。
    sky=mel.create_material_expression(mat,u.MaterialExpressionMultiply,-160,160)
    sky.set_editor_property('const_b',.21)
    assert mel.connect_material_property(pigment,'RGB',u.MaterialProperty.MP_BASE_COLOR)
    assert mel.connect_material_property(pigment,'A',u.MaterialProperty.MP_ROUGHNESS)
    assert mel.connect_material_expressions(pigment,'RGB',sky,'A')
    assert mel.connect_material_property(sky,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    assert ed.save_loaded_asset(mat,False)
    assert tex in mel.get_used_textures(mat)
    return mat

def install(by):
    ed=u.EditorAssetLibrary
    gate=by['GateLeaf']
    gate.set_actor_location(u.Vector(-65,214,ground(-65,214)-.3),False,False)
    from install_garden_latch import install as install_latch
    install_latch(by)
    gate.set_actor_scale3d(u.Vector(.85,1.37,.64))
    wood=ed.load_asset('/Game/Mill/Tripo/M_GateLantern')
    stain=stone_material('M_FieldStonePigment','T_LaneStonesPigment')
    brook=stone_material('M_BrookStonePigment','T_BrookStonesPigment')
    assert wood and stain and brook
    for label, name,mat in [('OrchardFence','SM_YardGateRails',wood),('RiverStones','SM_LaneRiverStones',stain),('StreamPebbles','SM_StreamRiffleGravel',brook)]:
        actor=by[label]
        mesh=asset_file(art/(name+'.fbx'))
        mesh.set_material(0,mat)
        ed.save_loaded_asset(mesh,False)
        part=actor.static_mesh_component
        part.set_static_mesh(mesh)
        part.set_material(0,mat)
        actor.set_actor_location(u.Vector(),False,False)
        actor.set_actor_scale3d(u.Vector(1,1,1))
        actor.set_actor_rotation(u.Rotator(),False)
        if label=='OrchardFence':
            mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            ed.save_loaded_asset(mesh,False)
            part.set_collision_profile_name('BlockAll')
            part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
        assert part.get_material(0)==mat
        if label!='OrchardFence':
            assert u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_num_uv_channels(mesh,0)>=1
    u.log('YARD_GATE_AND_STONES_INSTALLED')

if __name__=='__main__':
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    install({a.get_actor_label():a for a in actors.get_all_level_actors()})
    assert levels.save_current_level()
    assert levels.load_level('/Game/Mill/BremenMill')
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    for label,tex in [('RiverStones','T_LaneStonesPigment'),('StreamPebbles','T_BrookStonesPigment')]:
        comp=by[label].static_mesh_component
        actual=comp.get_material(0)
        assert actual==comp.static_mesh.get_material(0)
        assert u.EditorAssetLibrary.load_asset(folder+'/'+tex) in u.MaterialEditingLibrary.get_used_textures(actual)
        u.log('STONE_ATLAS_RELOADED '+label+' '+actual.get_path_name()+' '+tex)
