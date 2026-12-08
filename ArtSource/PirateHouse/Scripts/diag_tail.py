import bpy, sys, bmesh, math
import numpy as np
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
fbx = args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
src = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00003)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -.25 or v.co.z < .51], context='VERTS')
todo = set(bm.verts); parts = []
while todo:
    v = todo.pop(); g = {v}; q = [v]
    while q:
        v = q.pop()
        for e in v.link_edges:
            n = e.other_vert(v)
            if n in todo: todo.remove(n); q.append(n); g.add(n)
    parts.append(g)
parts.sort(key=len, reverse=True)
g = parts[0]
vs = list(g); look = {v: j for j, v in enumerate(vs)}
fs = {f for v in g for f in v.link_faces}
coords = [((v.co.x+.265)*267, (v.co.y+.406)*267, (v.co.z-.526)*267) for v in vs]
faces = [[look[v] for v in f.verts] for f in fs]
me = bpy.data.meshes.new('body'); me.from_pydata(coords, [], faces); me.update()
o = bpy.data.objects.new('body', me); bpy.context.collection.objects.link(o)
mod = o.modifiers.new('s', 'SUBSURF'); mod.levels = 1
bpy.context.view_layer.objects.active = o
bpy.ops.object.modifier_apply(modifier=mod.name)
bm2 = bmesh.new(); bm2.from_mesh(o.data)
def cut(co, no, lo, hi, ax):
    b3 = bm2.copy()
    geom = list(b3.verts) + list(b3.edges) + list(b3.faces)
    res = bmesh.ops.bisect_plane(b3, geom=geom, dist=0.0005, plane_co=Vector(co), plane_no=Vector(no), clear_inner=False, clear_outer=False)
    pts = [v.co.copy() for v in res['geom_cut'] if isinstance(v, bmesh.types.BMVert)]
    sel = [p for p in pts if lo[0] <= p.x <= hi[0] and lo[1] <= p.y <= hi[1] and lo[2] <= p.z <= hi[2]]
    sel.sort(key=lambda p: p[ax])
    print('CUT %s n=%d' % (str(co), len(sel)), flush=True)
    print('   ' + ' '.join('(%.1f,%.1f,%.1f)' % (p.x, p.y, p.z) for p in sel), flush=True)
    b3.free()
for y in (-5.0, -4.0, -3.0, -2.0, 2.0, 3.0, 4.0, 5.0):
    cut((0, y, 0), (0, 1, 0), (14, -30, 34), (40, 30, 60), 2)
for x in (21.0, 23.0, 25.0, 27.0, 29.0):
    cut((x, 0, 0), (1, 0, 0), (14, -12, 34), (40, 12, 60), 2)
bm2.free()
print('TAIL_DONE', flush=True)
