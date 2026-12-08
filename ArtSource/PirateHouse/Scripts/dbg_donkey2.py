import bpy,bmesh,numpy as np
from pathlib import Path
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
parts=sorted(parts,key=len,reverse=True)
print('ISLANDS',len(parts),flush=True)
for i,g in enumerate(parts):
    co=np.array([v.co[:] for v in g])*100
    print('ISLE',i,'verts',len(g),'lo',co.min(0).round(1),'hi',co.max(0).round(1),flush=True)
