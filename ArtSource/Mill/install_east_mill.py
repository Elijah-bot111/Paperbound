"""将磨坊、风翼、工作区和进院路一起放入东坡，独立运行后保存并重读同一张地图。"""
from pathlib import Path
from math import sin,cos,tau,hypot
import sys,unreal as u
root=Path(u.Paths.project_dir()).resolve()
code=root/'ArtSource/Mill';art=root/'ArtSource/TripoAssets'
sys.path[:0]=[str(code),str(art)]
from install_tripo_set import asset_file
from install_mill_scale import place
from install_mill_provisions import install as provisions
from install_scenic_meadows import art_file
from mill_wall_light import bind_mill_wall
from mill_scale import mill_origin,gatehouse_origin
from mill_lane import ground,grass_clearance,building_margin
from resting_seat_sites import resting_seats

def update(by):
    ed=u.EditorAssetLibrary
    def replace(label,mesh):
        component=by[label].static_mesh_component
        material=component.get_material(0)
        assert material
        mesh.set_material(0,material)
        assert ed.save_loaded_asset(mesh,False)
        component.set_static_mesh(mesh)
        component.set_material(0,material)
    place(by)
    bind_mill_wall(by['FlourMill'])
    asset_file(art/'T_MillRoadSurface.jpg')
    for label,filename in [('Meadow','SM_UnifiedMeadow'),('MillPastureFence','SM_MillEntryFence'),
                           ('IslandMillCliffs','SM_IsleMillCliffs'),('WaysideFlowers','SM_LaneWaysideFlowers')]:
        replace(label,asset_file(art/(filename+'.fbx')))
    if 'EastRye' in by:
        replace('EastRye',art_file(code/'Scenery/SM_EastRye.fbx'))
    provisions(by)
    # 稍微挪开原来单独栽在旧路边的几簇花，避免正中路面和台基。
    for name,actor in by.items():
        if not name.startswith('Verge_'):continue
        p=actor.get_actor_location();x,y=p.x,p.y
        if x<740:continue
        def safe(a,b):return grass_clearance(a,b)>18 and building_margin(a,b)>14
        if not safe(x,y):
            found=False
            for radius in range(12,160,12):
                for n in range(16):
                    ax=x+radius*cos(n*tau/16);ay=y+radius*sin(n*tau/16)
                    if safe(ax,ay):x,y=ax,ay;found=True;break
                if found:break
            assert found,name
        actor.set_actor_location(u.Vector(x,y,ground(x,y)-.8),False,False)

def install():
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    def all_actors():return {a.get_actor_label():a for a in actors.get_all_level_actors()}
    before=all_actors()
    def pose(actor):
        p=actor.get_actor_location();s=actor.get_actor_scale3d();q=actor.get_actor_rotation()
        return (p.x,p.y,p.z,s.x,s.y,s.z,q.yaw,q.pitch,q.roll)
    protected={k:pose(before[k]) for k in ('KeystoneBridge','Gatehouse','GateLeaf','GateLampPost','OrchardFence','OldDonkey','RiverStones','LaneOak')}
    update(before)
    assert levels.save_current_level()
    assert levels.load_level('/Game/Mill/BremenMill')
    by=all_actors()
    for name,expected in protected.items():assert max(abs(a-b) for a,b in zip(pose(by[name]),expected))<.01,name
    mill=by['FlourMill'].get_actor_location()
    gate=by['Gatehouse'].get_actor_location()
    assert max(abs(a-b) for a,b in zip((mill.x,mill.y,mill.z),mill_origin))<.01
    assert hypot(mill.x-gate.x,mill.y-gate.y)>2200
    assert by['FlourMill'].static_mesh_component.get_material(0).get_name()=='M_TripoMill'
    for name,(x,y,yaw) in resting_seats.items():
        actor=by[name];part=actor.static_mesh_component
        assert part.static_mesh.get_name()=='SM_'+name and part.get_material(0).get_name()=='M_InquiryPaint',name
        assert max(abs(a-b) for a,b in zip(pose(actor)[:3],(x,y,ground(x,y))))<.01,name
    u.log('BREMEN_REST_SEATS_RELOADED '+', '.join(resting_seats))
    u.log('EAST_MILL_LAYOUT_SAVED separation_cm=%.2f'%hypot(mill.x-gate.x,mill.y-gate.y))

if __name__=='__main__':install()
