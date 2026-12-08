import bpy,bmesh,numpy as np
from pathlib import Path
from mathutils import Vector
art=Path(r"D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/TripoAssets")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.fbx_import(filepath=str(art.parent/'Mill/DonkeySource.fbx'))
src=next(o for o in bpy.context.selected_objects if o.type=='MESH')
bm=bmesh.new();bm.from_mesh(src.data);bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>-.25 or v.co.z<.51],context='VERTS')
todo=set(bm.verts);parts=[]
while todo:
    v=todo.pop();g={v};q=[v]
    while q:
        v=q.pop()
        for e in v.link_edges:
            n=e.other_vert(v)
            if n in todo:todo.remove(n);q.append(n);g.add(n)
    parts.append(g)
parts=sorted(parts,key=len,reverse=True)
print('PARTS',len(parts),flush=True)
for i,g in enumerate(parts[:12]):
    co=np.array([((v.co.x+.265)*267,(v.co.y+.406)*267,(v.co.z-.526)*267) for v in g])
    print('PART',i,'verts',len(g),'lo',co.min(0).round(1),'hi',co.max(0).round(1),flush=True)
