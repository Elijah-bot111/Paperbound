"""给门房原木门安装可动扣手及弹簧铰链，并核对实际保存的演员和网格。"""
import sys
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
art=root/'ArtSource/TripoAssets'
sys.path[:0]=[str(root/'ArtSource/Mill'),str(art)]
from install_tripo_set import asset_file
from mill_lane import ground

def install(by):
    ed=u.EditorAssetLibrary
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    z=ground(-65,214)-.3
    turn=u.Rotator(yaw=-90)
    gate=by['GateLeaf']
    gate.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
    gate.set_actor_rotation(turn,False)
    paint=ed.load_asset('/Game/Mill/Inquiry/M_InquiryPaint')
    for name,pos in [('GardenLatchIron',(-65,214,z)),('GardenLatchHandle',(5,204,z+54))]:
        mesh=asset_file(art/('SM_'+name+'.fbx'))
        mesh.set_material(0,paint);ed.save_loaded_asset(mesh,False)
        a=by.get(name)
        if not a:
            a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*pos),turn)
            a.set_actor_label(name);by[name]=a
        part=a.static_mesh_component
        part.set_mobility(u.ComponentMobility.MOVABLE);part.set_static_mesh(mesh);part.set_material(0,paint)
        part.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        a.tags=['MillAuthored',name];a.set_actor_location(u.Vector(*pos),False,False);a.set_actor_rotation(turn,False)

if __name__=='__main__':
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    collect=lambda:{a.get_actor_label():a for a in actors.get_all_level_actors()}
    assert levels.load_level('/Game/Mill/BremenMill')
    install(collect());assert levels.save_current_level()
    assert levels.load_level('/Game/Mill/BremenMill')
    group=collect();assert abs(group['GateLeaf'].get_actor_rotation().yaw+90)<.01
    for k in ('GardenLatchIron','GardenLatchHandle'):
        a=group[k];assert a.static_mesh_component.static_mesh.get_name()=='SM_'+k and a.static_mesh_component.mobility==u.ComponentMobility.MOVABLE
    u.log('YARD_FITTINGS_RELOADED')
