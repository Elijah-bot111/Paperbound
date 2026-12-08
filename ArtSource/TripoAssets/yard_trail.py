"""为门房旁通路制作木栅栏，按石径中心和门铰的位置预留开口。"""
from pathlib import Path
from math import radians
import random
import sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from mill_lane import ground

rng = random.Random(72)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = []

def beam(start, end, width, depth, tint, sides=5):
    """沿两个世界坐标端点架木，UV 取自游戏现有的木纹图集。"""
    a,b = (Vector((x/100,-y/100,z/100)) for x,y,z in (start,end))
    vec = b-a
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=1, radius2=.93, depth=1, location=(a+b)/2)
    ob = bpy.context.object
    ob.scale = (width/100,depth/100,vec.length)
    ob.rotation_euler = vec.to_track_quat('Z','Y').to_euler()
    for corner in ob.data.uv_layers.active.data:
        u,v = corner.uv
        corner.uv = ((tint+.12+u*.76)/7,.06+.88*v)
    parts.append(ob)

def fence(points):
    prev = None
    for i,(x,y) in enumerate(points):
        z = ground(x,y)
        h = 66 if i in (0,len(points)-1) else rng.uniform(57,64)
        beam((x,y,z-5),(x+.8,y-.5,z+h),5.0,4.5,0,7)
        if prev:
            px,py,pz,ph = prev
            for hh in (.35,.74):
                beam((px,py+1,pz+ph*hh),(x,y+.5,z+h*hh),3.3,4.0,1,5)
        prev = x,y,z,h

# 围栏转向院内，开口中心和门房路的中心重合，围栏不会横切主路。
fence([(-194,269),(-176,235),(-135,215),(-100,213),(-65,214)])
fence([(47,214),(85,215),(125,222),(156,238),(175,264)])
bpy.ops.object.select_all(action='DESELECT')
for ob in parts:
    ob.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join()
ob=bpy.context.object
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
ob.name='SM_YardGateRails'
bpy.ops.export_scene.fbx(filepath=str(root/(ob.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False)
