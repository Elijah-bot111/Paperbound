import bpy,bmesh,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
src=Path(r"D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/TripoAssets/Musicians/SM_OldDonkey.fbx")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(src))
obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
bm=bmesh.new();bm.from_mesh(obj.data);bm.transform(obj.matrix_world)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00005)
todo=set(bm.verts);parts=[]
while todo:
    v=todo.pop();g={v};q=[v]
    while q:
        v=q.pop()
        for e in v.link_edges:
            n=e.other_vert(v)
            if n in todo:todo.remove(n);q.append(n);g.add(n)
    parts.append(g)
body=sorted(parts,key=len,reverse=True)[0]
sub=bmesh.new()
look={v:i for i,v in enumerate(body)}
for v in body:sub.verts.new(v.co)
sub.verts.ensure_lookup_table()
for f in {f for v in body for f in v.link_faces}:
    sub.faces.new([sub.verts[look[v]] for v in f.verts])
bvh=BVHTree.FromBMesh(sub)
ys=np.arange(-12.,12.01,1.0);zs=np.arange(30.,70.01,1.0)
grid=np.full((len(zs),len(ys)),np.nan)
for i,z in enumerate(zs):
    for j,y in enumerate(ys):
        hit,nrm,idx,dist=bvh.ray_cast(Vector((1.5,y/100.,z/100.)),Vector((-1,0,0)),2.0)
        if hit:grid[i,j]=hit.x*100
print('GRID x_hit (cm), rows z=70..30, cols y=-12..12',flush=True)
for i in range(len(zs)-1,-1,-1):
    print('Z%5.1f'%zs[i],' '.join(('%5.1f'%grid[i,j]) if np.isfinite(grid[i,j]) else '  .  ' for j in range(len(ys))),flush=True)
