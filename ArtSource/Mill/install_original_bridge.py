"""在已有磨坊地图中安装原版石拱桥、扩建的岛岸、河口及外围林道。"""
from pathlib import Path
import sys
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
art = root/'ArtSource/TripoAssets'
sys.path.insert(0,str(art))
from bridge_layout import center, scale, model_name

def restore(actors_by_label, asset_file):
    """把原拱脚埋入两岸，移除旧桥外加的方形支座。"""
    ed = u.EditorAssetLibrary
    bridge = actors_by_label['KeystoneBridge']
    model = asset_file(art/'Bridge'/(model_name+'.fbx'))
    stone = ed.load_asset('/Game/Mill/Tripo/M_Bridge')
    if not stone:
        from install_tripo_set import tint_material
        stone=tint_material('M_Bridge',asset_file(art/'Bridge/T_Bridge.jpg'),.69,.41)
    assert model and stone
    model.set_material(0,stone)
    body = model.get_editor_property('body_setup')
    body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ed.save_loaded_asset(model,False)
    part = bridge.static_mesh_component
    part.set_static_mesh(model)
    part.set_material(0,stone)
    part.set_collision_profile_name('BlockAll')
    part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
    bridge.set_actor_location(u.Vector(*center),False,False)
    bridge.set_actor_rotation(u.Rotator(),False)
    bridge.set_actor_scale3d(u.Vector(scale,scale,scale))
    old = actors_by_label.pop('BridgeFootings', None)
    if old:
        assert u.get_editor_subsystem(u.EditorActorSubsystem).destroy_actor(old)

def update_level():
    """同步原桥与扩建的岛岸、河口、外围林群。保留已有任务演员与其他关卡。"""
    sys.path.insert(0,str(root/'ArtSource/Mill'))
    from install_tripo_set import asset_file
    from island_sky import build
    from mill_trees import groups
    from mill_lane import tree_base
    ed=u.EditorAssetLibrary
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    restore(by,asset_file)
    # 材质对象的引用保持稳定，只重导已有贴图和网格。
    asset_file(art/'T_MillRoadSurface.jpg')
    palette=asset_file(art/'T_IslePaint.png')
    palette.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    palette.set_editor_property('filter',u.TextureFilter.TF_NEAREST)
    ed.save_loaded_asset(palette,False)
    for name,label,material in (
        ('SM_UnifiedMeadow','Meadow','/Game/Mill/Tripo/M_PathField'),
        ('SM_MillStream','Brook',None),
        ('SM_StreamPebbles','StreamPebbles','/Game/Mill/M_Gouache'),
        ('SM_IsleMillCliffs','IslandMillCliffs','/Game/Mill/Tripo/M_IslePigment'),
        ('SM_IsleCascade','IslandWaterfall',None),
        ('SM_IsleSkyBowl',None,'/Game/Mill/Tripo/M_IslePigment'),
        ('SM_IsleAtticLining',None,'/Game/Mill/Tripo/M_IslePigment')):
        part=by[label].static_mesh_component if label else None
        paint=ed.load_asset(material) if material else part.get_material(0)
        assert paint,name
        mesh=asset_file(art/(name+'.fbx'))
        mesh.set_material(0,paint)
        ed.save_loaded_asset(mesh,False)
        if part:
            part.set_static_mesh(mesh)
            part.set_material(0,paint)
    build('/Game/Mill/Tripo',False)
    trunk=ed.load_asset('/Game/Mill/Tripo/SM_FieldOakFar')
    leaves=ed.load_asset('/Game/Mill/Tripo/SM_FieldLeafMiddle')
    assert trunk and leaves
    def plant(label,mesh,location,scale,yaw):
        actor=by.get(label)
        if actor is None:
            actor=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*location))
            actor.set_actor_label(label)
            actor.tags=['MillAuthored',label]
            by[label]=actor
        actor.static_mesh_component.set_static_mesh(mesh)
        actor.static_mesh_component.set_material(0,mesh.get_material(0))
        actor.set_actor_location(u.Vector(*location),False,False)
        actor.set_actor_scale3d(u.Vector(*scale))
        actor.set_actor_rotation(u.Rotator(yaw=yaw),False)
        if mesh==trunk:
            actor.static_mesh_component.set_collision_profile_name('BlockAll')
            actor.static_mesh_component.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
        else:
            actor.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    far,copse=groups()
    for i,(x,y,h,t) in enumerate(far):
        location=(x,y,tree_base(x,y,h))
        size=(h*(.86+.11*t),h*1.03,h)
        plant('FarOak%d_LaneOak'%i,trunk,location,size,i*71)
        plant('FarOakLeaf_%02d'%i,leaves,location,size,i*71)
    for i,(x,y,h) in enumerate(copse):
        location=(x,y,tree_base(x,y,h))
        size=(h*.95,h,h*.92)
        plant('Copse%02dTrunk'%i,trunk,location,size,i*137)
        plant('CopseLeaves_%02d'%i,leaves,location,size,i*137)
    from install_mill_scale import place
    place(by)
    assert levels.save_current_level()
    u.log('ORIGINAL_STONE_BRIDGE_INSTALLED')
    u.log('EXPANDED_MILL_ISLAND_INSTALLED')

if __name__=='__main__':
    update_level()
