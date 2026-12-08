"""在现有不来梅关卡放大建筑和植被，保留已安装的门、桥、河石及其材质。"""
from pathlib import Path
import sys
import unreal as u

project=Path(u.Paths.project_dir()).resolve()
art=project/'ArtSource/TripoAssets'
sys.path.insert(0,str(art))
sys.path.insert(0,str(project/'ArtSource/Mill'))
from mill_scale import mill_origin,mill_unit,sail_origin,sail_scale,sail_tilt,gatehouse_origin,gatehouse_scale
from mill_lane import oak_position,oak_scale,tree_base
from mill_trees import groups

def transform(actor,location,size):
    actor.set_actor_location(u.Vector(*location),False,False)
    actor.set_actor_scale3d(u.Vector(*size))

def place(by):
    """缩放都以门槛或树根为固定点。树干和叶片共用世界变换。"""
    transform(by['FlourMill'],mill_origin,(mill_unit,)*3)
    transform(by['Sails'],sail_origin,sail_scale)
    by['Sails'].set_actor_rotation(u.Rotator(0,-sail_tilt,0),False)
    transform(by['Gatehouse'],gatehouse_origin,gatehouse_scale)
    for name in ('LaneOak','LaneOakLeafTips'):
        transform(by[name],oak_position,oak_scale)
    far,copse=groups()
    for i,(x,y,h,t) in enumerate(far):
        base=(x,y,tree_base(x,y,h))
        size=(h*(.86+.11*t),h*1.03,h)
        for name in ('FarOak%d_LaneOak'%i,'FarOakLeaf_%02d'%i):
            transform(by[name],base,size)
    for i,(x,y,h) in enumerate(copse):
        base=(x,y,tree_base(x,y,h))
        size=(h*.95,h,h*.92)
        for name in ('Copse%02dTrunk'%i,'CopseLeaves_%02d'%i):
            transform(by[name],base,size)

def update():
    from install_tripo_set import asset_file
    ed=u.EditorAssetLibrary
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    required={'KeystoneBridge':'SM_OriginalStoneBridge','OrchardFence':'SM_YardGateRails',
              'StreamPebbles':'SM_StreamRiffleGravel','RiverStones':'SM_LaneRiverStones'}
    def retained():
        result=[]
        for name,expected in required.items():
            actor=by[name]
            part=actor.static_mesh_component
            assert part.static_mesh.get_name()==expected,(name,part.static_mesh.get_name())
            location,size,rotation=actor.get_actor_location(),actor.get_actor_scale3d(),actor.get_actor_rotation()
            result.append((name,part.get_material(0).get_path_name(),location.x,location.y,location.z,
                           size.x,size.y,size.z,rotation.pitch,rotation.yaw,rotation.roll))
        return result
    original=retained()
    place(by)
    from mill_wall_light import bind_mill_wall
    bind_mill_wall(by['FlourMill'])
    asset_file(art/'T_MillRoadSurface.jpg')
    palette=asset_file(art/'T_IslePaint.png')
    palette.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    palette.set_editor_property('filter',u.TextureFilter.TF_NEAREST)
    ed.save_loaded_asset(palette,False)
    for label,filename in [('Meadow','SM_UnifiedMeadow'),('IslandMillCliffs','SM_IsleMillCliffs')]:
        part=by[label].static_mesh_component
        material=part.get_material(0)
        assert material
        mesh=asset_file(art/(filename+'.fbx'))
        mesh.set_material(0,material)
        ed.save_loaded_asset(mesh,False)
        part.set_static_mesh(mesh)
        part.set_material(0,material)
    assert retained()==original
    assert levels.save_current_level()
    assert levels.load_level('/Game/Mill/BremenMill')
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    assert retained()==original
    assert abs(by['FlourMill'].get_actor_scale3d().x-mill_unit)<1e-4
    assert abs(by['Gatehouse'].get_actor_scale3d().x-gatehouse_scale[0])<1e-4
    assert abs(by['LaneOak'].get_actor_scale3d().z-oak_scale[2])<1e-4
    hub=by['Sails'].get_actor_location()
    assert max(abs(a-b) for a,b in zip((hub.x,hub.y,hub.z),sail_origin))<.005
    u.log('BREMEN_SCALE_SAVED_AND_RELOADED')

if __name__=='__main__':
    update()
