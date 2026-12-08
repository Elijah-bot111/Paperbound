import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
fbx, outdir = args[0], args[1]
TH = float(args[2]) if len(args) > 2 else 25.0
SEED = tuple(float(v) for v in args[3].split(',')) if len(args) > 3 else (27.0, 0.0, 48.0)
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
print('BODY_VERTS', n, 'FACES', len(me.polygons), flush=True)
# 面法线与边-面邻接
fn = np.array([p.normal[:] for p in me.polygons], dtype=float)
ed_faces = {}
for p in me.polygons:
    vs2 = list(p.vertices)
    for k in range(len(vs2)):
        a, b = vs2[k], vs2[(k+1) % len(vs2)]
        key = (min(a, b), max(a, b))
        ed_faces.setdefault(key, []).append(p.index)
ang = {}
for key, fl in ed_faces.items():
    if len(fl) == 2:
        c = float(np.clip(fn[fl[0]] @ fn[fl[1]], -1, 1))
        ang[key] = math.degrees(math.acos(c))
vals = np.array(list(ang.values()))
hist, edges = np.histogram(vals, bins=[0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 75, 90, 180])
print('DIHEDRAL_HIST', ' '.join('%d:%d' % (edges[i], hist[i]) for i in range(len(hist))), flush=True)
print('DIHEDRAL_MAX %.1f p99 %.1f' % (vals.max(), np.percentile(vals, 99)), flush=True)
# 区域生长
nbr = [[] for _ in range(n)]
for (a, b), a2 in ang.items():
    if a2 <= TH:
        nbr[a].append(b); nbr[b].append(a)
seed = int(np.argmin(((co - np.array(SEED)) ** 2).sum(1)))
print('SEED', seed, co[seed], flush=True)
seen = {seed}; q = [seed]
while q:
    v = q.pop()
    for m in nbr[v]:
        if m not in seen:
            seen.add(m); q.append(m)
seen = np.array(sorted(seen))
P = co[seen]
print('REGION n=%d  x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (len(seen), P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max()), flush=True)
# 可视化
ca = me.color_attributes.new('mask', 'FLOAT_COLOR', 'POINT')
for i in range(n):
    ca.data[i].color = (0.9, 0.12, 0.08, 1.0) if i in set(seen.tolist()) else (0.72, 0.70, 0.68, 1.0)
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
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.9, 0.9, 0.9, 1); bg.inputs[1].default_value = 0.55
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = 0.25
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((32.0, 0.0, 56.0)); cam.ortho_scale = 52.0
for name, dv in (('side', Vector((0, 1, 0))), ('q34', Vector((-0.72, 0.62, 0.12))), ('front', Vector((-1, 0.0, 0.10)))):
    dvv = dv.normalized()
    co_.location = ctr - dvv * 300.0
    co_.rotation_euler = dvv.to_track_quat('-Z', 'Y').to_euler()
    so.rotation_euler = (dvv + Vector((0.3, 0.0, -0.9))).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(Path(outdir) / ('crease_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('CREASE_DIAG_DONE', flush=True)
