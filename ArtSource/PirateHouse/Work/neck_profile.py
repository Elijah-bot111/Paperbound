import bpy,bmesh
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path('D:/Epic/Codex-IndependentGames-20261204/Paperbound')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'ArtSource/Mill/DonkeySource.fbx'))
src=next(o for o in bpy.context.selected_objects if o.type=='MESH')
bm=bmesh.new();bm.from_mesh(src.data);bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>-.25 or v.co.z<.51],context='VERTS')
for v in bm.verts:
    v.co=Vector(((v.co.x+.265)*267,(v.co.y+.406)*267,(v.co.z-.526)*267))
bm.normal_update()
bvh=BVHTree.FromBMesh(bm)
axis=Vector((.86,0,.5)).normalized();c=Vector((30,-1,71))
a=axis.cross(Vector((0,1,0))).normalized();b=axis.cross(a).normalized()
print('PROFILE t  rmin rmax rmean',flush=True)
for k in range(-14,15):
    o=c+axis*(k*3.0)
    rs=[]
    for i in range(24):
        d=(a*__import__('math').cos(2*3.14159265*i/24)+b*__import__('math').sin(2*3.14159265*i/24)).normalized()
        hit,nrm,idx,dist=bvh.ray_cast(o+d*60.,-d,60.)
        if hit:rs.append(60.-dist)
    if rs:
        print('PROFILE %+5.1f  %5.1f %5.1f %5.1f'%(k*3.0,min(rs),max(rs),sum(rs)/len(rs)),flush=True)
    else:
        print('PROFILE %+5.1f  none'%(k*3.0),flush=True)
