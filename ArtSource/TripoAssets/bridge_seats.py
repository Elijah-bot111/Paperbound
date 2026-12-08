"""桥两端的砌石桥台。每一端从拱肩一直砌到河床以下，使用和行走面相同的世界坐标。"""
from pathlib import Path
import math,random,bpy
art=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(153)
verts=[];faces=[];colors=[]
# 直接测实桥两端不对称的拱腹。桥台不能依赖一条近似的桥面余弦曲线。
from mathutils.bvhtree import BVHTree
bpy.ops.wm.fbx_import(filepath=str(art/'Bridge/SM_BridgeClose.fbx'))
source=next(o for o in bpy.context.selected_objects if o.type=='MESH')
points=[]
for v in source.data.vertices:
    p=source.matrix_world@v.co;points.append((p.x*370,-p.y*520,11.234+p.z*178))
surface=BVHTree.FromPolygons(points,[list(f.vertices) for f in source.data.polygons])
bpy.data.objects.remove(source,do_unlink=True)
def bearing(x,d,sign):
    hit=surface.ray_cast((x,sign*d,-120),(0,0,1))[0]
    if hit:return hit.z+3.5
    hits=[p.z for dx in (0,-3,3,-8,8) for dd in (0,-3,3,-8,8)
          if (p:=surface.ray_cast((x+dx,sign*(d+dd),-120),(0,0,1))[0]) is not None]
    return min(hits)+3.5 if hits else 12.
def block(x0,x1,d0,d1,z0,tops,sign,color):
    i=len(verts)
    corners=((x0,d0),(x1,d0),(x1,d1),(x0,d1))
    for level in ([z0]*4,tops):
        for (x,d),z in zip(corners,level):verts.append(((610+x)/100,-(-514.177+sign*d)/100,z/100))
    for seq in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        faces.append(tuple(i+a for a in (seq if sign<0 else reversed(seq))));colors.append(color)
for sign in (-1,1):
    for d0,d1 in zip(range(117,267,10),range(127,277,10)):
        for x0 in range(-70,70,10):
            x1=x0+10
            top=[bearing(x,d,sign) for x,d in ((x0,d0),(x1,d0),(x1,d1),(x0,d1))]
            block(x0,x1,d0,d1,-57,top,sign,(.30,.25,.19))
mesh=bpy.data.meshes.new('SM_BridgeAbutments');mesh.from_pydata(verts,[],faces);mesh.update()
# 侧墙按实际米数连续投影，转角延续同一层灰缝；从河面看也有正常石料尺度。
uv=mesh.uv_layers.new()
for poly in mesh.polygons:
    nx,ny,nz=map(abs,poly.normal)
    for li in poly.loop_indices:
        x,y,z=mesh.vertices[mesh.loops[li].vertex_index].co
        if nz>max(nx,ny):u,v=x/.98,y/.92
        else:u,v=(y if nx>ny else x)/.98,z/.72
        uv.data[li].uv=(u,v)
attr=mesh.color_attributes.new(name='Stone',type='BYTE_COLOR',domain='CORNER')
for p,c in zip(mesh.polygons,colors):
    for j in p.loop_indices:attr.data[j].color=(*c,1.)
mesh.color_attributes.active_color=attr
o=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
# 相邻支承单元共面，整墙共用水平砌石纹理。
bpy.ops.export_scene.fbx(filepath=str(art/'SM_BridgeAbutments.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False,colors_type='SRGB')
