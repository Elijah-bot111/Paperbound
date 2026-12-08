import bpy,bmesh
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'DonkeySource.fbx'))
for o in list(bpy.context.scene.objects):
    if o.type!='MESH':continue
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.transform(bm,verts=list(bm.verts),matrix=o.matrix_world)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
    pending=set(bm.verts);components=[]
    while pending:
        a=pending.pop();group={a};stack=[a]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in pending:pending.remove(n);group.add(n);stack.append(n)
        lo=[min(v.co[i] for v in group) for i in range(3)]
        hi=[max(v.co[i] for v in group) for i in range(3)]
        components.append((len(group),[round(t,3) for t in lo],[round(t,3) for t in hi]))
    print('DETAIL',o.name,len(o.data.polygons),len(components),sorted(components,reverse=True)[:18],flush=True)
    bm.free()
