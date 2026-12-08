import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--')+1:]
fbx, outdir = args[0], args[1]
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
bm.free()
me = o.data
co = np.array([v.co[:] for v in me.vertices], dtype=float)
bvh = BVHTree.FromPolygons([tuple(p) for p in co], [tuple(p.vertices) for p in me.polygons])
AX = Vector((0.70, 0.0, 0.71)).normalized()
C0 = Vector((18.0, 0.0, 68.0))
a = AX.cross(Vector((0, 1, 0))).normalized(); b = AX.cross(a).normalized()
print('AXIS', tuple(round(v, 3) for v in AX), 'A', tuple(round(v, 3) for v in a), 'B', tuple(round(v, 3) for v in b), flush=True)
TS = np.arange(-34.0, 34.5, 1.0)
print('T ' + ' '.join('%4.0f' % t for t in TS), flush=True)
rows = {}
for deg in range(0, 360, 15):
    th = math.radians(deg)
    d = (a * math.cos(th) + b * math.sin(th)).normalized()
    r = []
    for t in TS:
        o_ = C0 + AX * float(t)
        hit, n2, i2, dist = bvh.ray_cast(o_ + d * 90.0, -d, 90.0)
        r.append(90.0 - dist if hit else 0.0)
    r = np.array(r); rows[deg] = r
    print('R%03d ' % deg + ' '.join('%4.0f' % v for v in r), flush=True)
print('RING_DONE', flush=True)
