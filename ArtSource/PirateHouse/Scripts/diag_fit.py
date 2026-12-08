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
polys = [tuple(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons([tuple(p) for p in co], polys)
C0 = Vector((27.0, 0.0, 62.0))
NT = 24; TS = np.arange(-40.0, 40.5, 1.0)
def frame(ax):
    a = ax.cross(Vector((0, 1, 0))).normalized()
    b = ax.cross(a).normalized()
    return a, b
def profiles(ax, c, thetas):
    a, b = frame(ax)
    out = np.zeros((len(thetas), len(TS)))
    for i, th in enumerate(thetas):
        d = (a * math.cos(th) + b * math.sin(th)).normalized()
        for j, t in enumerate(TS):
            o_ = c + ax * float(t)
            hit, n2, i2, dist = bvh.ray_cast(o_ + d * 90.0, -d, 90.0)
            out[i, j] = 90.0 - dist if hit else 0.0
    return out
def bulge(P):
    w = 7; n = len(TS)
    best = []
    for i in range(P.shape[0]):
        r = P[i]; bh = -9.0; bt = 0.0
        for k in range(w, n - w - w):
            inside = r[k:k + w].mean()
            lo = r[k - w:k].mean(); hi = r[k + w:k + 2 * w].mean()
            if r[k:k + w].min() <= 0: continue
            s = inside - 0.5 * (lo + hi)
            if s > bh: bh = s; bt = TS[k] + w / 2.0
        best.append((bh, bt))
    return best
thetas = [math.radians(v) for v in range(0, 360, 15)]
bestscore = -9; bestax = None
for phi in range(15, 86, 10):
    for psi in range(-30, 31, 10):
        ax = Vector((math.cos(math.radians(phi)) * math.cos(math.radians(psi)), math.sin(math.radians(psi)), math.sin(math.radians(phi)) * math.cos(math.radians(psi)))).normalized()
        P = profiles(ax, C0, thetas)
        bl = bulge(P)
        hs = np.array([b[0] for b in bl])
        sc = float(np.median(hs))
        if sc > bestscore:
            bestscore = sc; bestax = (ax.copy(), phi, psi, bl)
ax, phi, psi, bl = bestax
print('BEST_AXIS phi=%d psi=%d score=%.2f vec=%s' % (phi, psi, bestscore, tuple(round(v, 3) for v in ax)), flush=True)
print('BULGE_TABLE', ' '.join('%d:%.1f@%.0f' % (i * 15, b[0], b[1]) for i, b in enumerate(bl)), flush=True)
# 细分角度，输出每个角度的台阶中心与宽度
fine = [math.radians(v) for v in range(0, 360, 10)]
P = profiles(ax, C0, fine)
bl = bulge(P)
a, b = frame(ax)
print('FINE_TABLE', ' '.join('%d:h%.1f,t%.0f' % (i * 10, x[0], x[1]) for i, x in enumerate(bl)), flush=True)
# 用台阶中心与半宽生成遮罩并渲染
n = len(me.vertices)
tc = np.array([x[1] for x in bl]); hh = np.array([x[0] for x in bl])
ang = np.arange(0, 360, 10)
def mask(p):
    rel = p - np.array(C0)
    t = rel @ np.array(ax)
    u = rel @ np.array(a); v = rel @ np.array(b)
    th = np.degrees(np.arctan2(v, u)) % 360.0
    i0 = np.floor(th / 10.0).astype(int) % 36; i1 = (i0 + 1) % 36
    f = th / 10.0 - np.floor(th / 10.0)
    c0 = tc[i0] * (1 - f) + tc[i1] * f
    h0 = hh[i0] * (1 - f) + hh[i1] * f
    half = 4.0
    m = np.clip((half - np.abs(t - c0)) / 1.0, 0, 1)
    return m, h0
m, h0 = mask(co)
ca = me.color_attributes.new('mask', 'FLOAT_COLOR', 'POINT')
for i in range(n):
    k = float(m[i])
    ca.data[i].color = (0.72 + 0.16 * k, 0.70 - 0.58 * k, 0.68 - 0.60 * k, 1.0)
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
    sc.render.filepath = str(Path(outdir) / ('fit_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('FIT_DONE', flush=True)
