"""围栏随磨坊高地起伏，朝向小路的一侧保留通道。"""
from pathlib import Path
import bpy,math,random,sys
from mathutils import Vector
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root));from mill_lane import ground
bpy.ops.wm.read_factory_settings(use_empty=True);parts=[];rng=random.Random(498)
def point(x,y,z):return Vector((x/100,-y/100,z/100))
def pole(a,b,rad,kind):
    v=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=rad,radius2=rad*.93,depth=v.length,location=(a+b)*.5)
    o=bpy.context.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();uv=o.data.uv_layers.active.data
    for loop in uv:
        s,t=loop.uv;loop.uv=((kind+.1+s*.8)/7,.05+t*.9)
    parts.append(o)
def span(route):
    prev=None
    for x,y in route:
        z=ground(x,y);top=rng.uniform(42,56)
        pole(point(x,y,z-2),point(x+1,y+2,z+top),.035,0)
        if prev:
            ox,oy,oz,old=prev
            for h in (.34,.77):
                pole(point(ox,oy+1,oz+old*h),point(x,y+1,z+top*h),.026,1)
        prev=x,y,z,top
# 朝山坡留门，同时让房屋围栏的转折在俯视机位可辨认。
from mill_scale import east_site
route=[east_site(1220+300*math.cos(a),338+435*math.sin(a)) for a in [math.radians(x) for x in range(218,532,6)]]
span(route)
parts[0].select_set(True)
for ob in parts:ob.select_set(True)
bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();ob=bpy.context.object
bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR');ob.name='SM_MillEntryFence'
bpy.ops.export_scene.fbx(filepath=str(root/(ob.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False)
