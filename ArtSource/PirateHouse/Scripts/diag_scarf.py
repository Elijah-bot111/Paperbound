import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--')+1:]
fbx, outdir = args[0], args[1]
ITERS = int(args[2]) if len(args) > 2 else 60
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
n = len(me.vertices)
co = np.array([v.co[:] for v in me.vertices], dtype=float)
ed = np.array([e.vertices[:] for e in me.edges], dtype=int)
print('BODY_VERTS', n, 'FACES', len(me.polygons), flush=True)
nbr = [[] for _ in range(n)]
for a, b in ed:
    nbr[a].append(b); nbr[b].append(a)
def lap(P):
    Q = np.empty_like(P)
    for i in range(n):
        Q[i] = P[nbr[i]].mean(axis=0)
    return Q - P
sm = co.copy()
for _ in range(ITERS):
    sm = sm + 0.5 * lap(sm)
    sm = sm - 0.53 * lap(sm)
bvh = BVHTree.FromPolygons([tuple(p) for p in sm], [tuple(p.vertices) for p in me.polygons])
d = np.array([bvh.find_nearest(tuple(p))[3] for p in co])
print('DIST_STATS min %.3f med %.3f p90 %.3f p99 %.3f max %.3f' % (d.min(), np.median(d), np.percentile(d, 90), np.percentile(d, 99), d.max()), flush=True)
hist, edges = np.histogram(d, bins=20)
print('HIST', ' '.join('%.2f:%d' % (edges[i], hist[i]) for i in range(20)), flush=True)
for th in (0.6, 0.9, 1.2, 1.6, 2.0):
    m = d > th
    if m.sum() == 0:
        print('TH %.1f none' % th, flush=True); continue
    P = co[m]
    print('TH %.1f n=%4d  x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (th, m.sum(), P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max()), flush=True)
top = np.argsort(-d)[:40]
print('TOP', ' '.join('(%.0f,%.0f,%.0f)=%.2f' % (co[i,0], co[i,1], co[i,2], d[i]) for i in top), flush=True)
# 可视化：按距离上色
ca = me.color_attributes.new('mask', 'FLOAT_COLOR', 'POINT')
TH = float(args[3]) if len(args) > 3 else 1.0
for i in range(n):
    t = min(1.0, max(0.0, (d[i] - TH * 0.6) / (TH * 0.6)))
    ca.data[i].color = (0.15 + 0.85 * t, 0.15 * (1 - t) + 0.75 * (1 - t), 0.15 * (1 - t), 1.0)
mat = bpy.data.materials.new('vis'); mat.use_nodes = True
nt = mat.node_tree
for nd in list(nt.nodes): nt.nodes.remove(nd)
at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'mask'
em = nt.nodes.new('ShaderNodeEmission')
out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(at.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
me.materials.append(mat)
for p in me.polygons: p.use_smooth = True
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.95, 0.95, 0.95, 1); bg.inputs[1].default_value = 1.0
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((36.0, 0.0, 58.0)); cam.ortho_scale = 62.0
for name, dv in (('side', Vector((0, 1, 0))), ('q34', Vector((-0.72, 0.62, 0.12))), ('front', Vector((-1, 0.0, 0.10))), ('top', Vector((-0.05, 0.0, -1)))):
    dvv = dv.normalized()
    co_.location = ctr - dvv * 300.0
    co_.rotation_euler = dvv.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(Path(outdir) / ('scarf_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('SCARF_DIAG_DONE', flush=True)
