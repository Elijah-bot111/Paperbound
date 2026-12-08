import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
fbx, outdir = args[0], args[1]
RENDER_T = float(args[2]) if len(args) > 2 else 0.06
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
nrm = np.array([v.normal[:] for v in me.vertices], dtype=float)
ed = np.array([e.vertices[:] for e in me.edges], dtype=int)
deg = np.zeros(n); np.add.at(deg, ed[:, 0], 1); np.add.at(deg, ed[:, 1], 1)
Q = np.zeros_like(co)
np.add.at(Q, ed[:, 0], co[ed[:, 1]]); np.add.at(Q, ed[:, 1], co[ed[:, 0]])
lapv = Q / deg[:, None] - co
elen = np.zeros(n); np.add.at(elen, ed[:, 0], 1); np.add.at(elen, ed[:, 1], 1)
elen = elen / deg
curv = (lapv * nrm).sum(1) / np.maximum(elen, 1e-6)
print('CURV min %.3f p05 %.3f med %.3f p95 %.3f max %.3f' % (curv.min(), np.percentile(curv, 5), np.median(curv), np.percentile(curv, 95), curv.max()), flush=True)
hist, edges = np.histogram(curv, bins=[-1.0, -0.5, -0.35, -0.25, -0.18, -0.12, -0.08, -0.04, 0.0, 0.04, 0.08, 0.12, 0.18, 0.25, 0.35, 0.5, 1.0])
print('CURV_HIST', ' '.join('%.2f:%d' % (edges[i], hist[i]) for i in range(len(hist))), flush=True)
nbr = [[] for _ in range(n)]
for a, b in ed:
    nbr[a].append(b); nbr[b].append(a)
def grow(seeds, T):
    seen = set(seeds); q = list(seeds)
    while q:
        v = q.pop()
        for m in nbr[v]:
            if m not in seen and curv[m] < T:
                seen.add(m); q.append(m)
    return seen
seeds = [int(np.argmin(((co - np.array(s)) ** 2).sum(1))) for s in ((26.0, 0.0, 51.0),)]
print('SEEDS', [(s, co[s].round(1).tolist(), round(float(curv[s]), 3)) for s in seeds], flush=True)
best = None
for T in (0.02, 0.04, 0.06, 0.08, 0.12, 0.18):
    r = grow(seeds, T)
    P = co[sorted(r)]
    print('T %.2f n=%4d x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f]' % (T, len(r), P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max()), flush=True)
    if abs(T - RENDER_T) < 1e-6: best = r
ca = me.color_attributes.new('mask', 'FLOAT_COLOR', 'POINT')
for i in range(n):
    ca.data[i].color = (0.85, 0.13, 0.08, 1.0) if i in best else (0.74, 0.72, 0.70, 1.0)
mat = bpy.data.materials.new('vis'); mat.use_nodes = True
nt = mat.node_tree
for nd in list(nt.nodes): nt.nodes.remove(nd)
at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'mask'
bs = nt.nodes.new('ShaderNodeBsdfDiffuse')
out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(at.outputs['Color'], bs.inputs['Color']); nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
me.materials.append(mat)
for p in me.polygons: p.use_smooth = True
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.9, 0.9, 0.9, 1); bg.inputs[1].default_value = 0.5
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; sun.angle = 0.2
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((32.0, 0.0, 56.0)); cam.ortho_scale = 52.0
for name, dv, lv in (('front', Vector((-1, 0.0, 0.08)), Vector((0.2, 0.9, 0.5))), ('q34', Vector((-0.70, 0.62, 0.10)), Vector((0.8, -0.5, 0.6))), ('side', Vector((0, 1, 0)), Vector((0.9, 0.2, 0.5)))):
    dvv = dv.normalized()
    co_.location = ctr - dvv * 300.0
    co_.rotation_euler = dvv.to_track_quat('-Z', 'Y').to_euler()
    so.rotation_euler = (-lv.normalized()).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(Path(outdir) / ('curv_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('CURV_DONE', flush=True)
