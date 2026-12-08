import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--')+1:]
fbx, outdir = args[0], args[1]
RENDER_ITERS = int(args[2]) if len(args) > 2 else 400
TH = float(args[3]) if len(args) > 3 else 1.0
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
deg = np.zeros(n); np.add.at(deg, ed[:, 0], 1); np.add.at(deg, ed[:, 1], 1)
def lap(P):
    Q = np.zeros_like(P)
    np.add.at(Q, ed[:, 0], P[ed[:, 1]])
    np.add.at(Q, ed[:, 1], P[ed[:, 0]])
    return Q / deg[:, None] - P
polys = [tuple(p.vertices) for p in me.polygons]
def taubin(P, iters):
    S = P.copy()
    for _ in range(iters):
        S = S + 0.5 * lap(S)
        S = S - 0.53 * lap(S)
    return S
best = None
for it in (150, 400, 1000):
    S = taubin(co, it)
    bvh = BVHTree.FromPolygons([tuple(p) for p in S], polys)
    d = np.array([bvh.find_nearest(tuple(p))[3] for p in co])
    print('ITERS %4d  DIST med %.3f p90 %.3f p99 %.3f max %.3f' % (it, np.median(d), np.percentile(d, 90), np.percentile(d, 99), d.max()), flush=True)
    for th in (0.5, 0.8, 1.1, 1.5):
        m = d > th
        if m.sum() == 0:
            print('   TH %.1f none' % th, flush=True); continue
        P2 = co[m]
        print('   TH %.1f n=%4d x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f]' % (th, m.sum(), P2[:,0].min(), P2[:,0].max(), P2[:,1].min(), P2[:,1].max(), P2[:,2].min(), P2[:,2].max()), flush=True)
    if it == RENDER_ITERS: best = d
ca = me.color_attributes.new('mask', 'FLOAT_COLOR', 'POINT')
for i in range(n):
    t = min(1.0, max(0.0, (best[i] - TH * 0.75) / (TH * 0.5)))
    ca.data[i].color = (0.70 + 0.25 * t, 0.68 - 0.56 * t, 0.66 - 0.58 * t, 1.0)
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
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = 0.2
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((32.0, 0.0, 56.0)); cam.ortho_scale = 52.0
for name, dv, lv in (('q34', Vector((-0.70, 0.62, 0.10)), Vector((0.8, -0.5, 0.6))), ('front', Vector((-1, 0.0, 0.08)), Vector((0.2, 0.9, 0.5))), ('side', Vector((0, 1, 0)), Vector((0.9, 0.2, 0.5)))):
    dvv = dv.normalized()
    co_.location = ctr - dvv * 300.0
    co_.rotation_euler = dvv.to_track_quat('-Z', 'Y').to_euler()
    so.rotation_euler = (-lv.normalized()).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(Path(outdir) / ('s2_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('SCARF2_DONE', flush=True)
