import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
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
sel = (curv > 0.08) & (co[:, 2] > 58) & (np.abs(co[:, 1]) < 25) & (co[:, 0] > 0) & (co[:, 0] < 62)
P = co[sel]
print('CREASE n=%d x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (len(P), P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max()), flush=True)
ctr = P.mean(0)
U, S, Vt = np.linalg.svd(P - ctr, full_matrices=False)
print('PCA_CENTER', ctr.round(2).tolist(), flush=True)
print('PCA_SIGMA', (S / np.sqrt(len(P))).round(2).tolist(), flush=True)
for k in range(3):
    print('PCA_AXIS%d' % k, Vt[k].round(3).tolist(), flush=True)
ax = Vt[2]
if ax[0] < 0: ax = -ax
print('BAND_AXIS', ax.round(4).tolist(), flush=True)
t = (P - ctr) @ ax
hist, edges = np.histogram(t, bins=np.arange(-30, 31, 2.0))
print('T_HIST', ' '.join('%+.0f:%d' % (edges[i], hist[i]) for i in range(len(hist))), flush=True)
# 按 t 分成两簇看是否平行平面
mid = 0.5 * (t.min() + t.max())
for lo, hi in ((t.min(), mid), (mid, t.max())):
    m = (t >= lo) & (t <= hi)
    print('CLUSTER n=%d t[%.1f,%.1f] x[%.1f,%.1f] z[%.1f,%.1f]' % (m.sum(), t[m].min(), t[m].max(), P[m][:,0].min(), P[m][:,0].max(), P[m][:,2].min(), P[m][:,2].max()), flush=True)
# 用带轴做柱坐标，打印若干角度的径向轮廓
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromPolygons([tuple(p) for p in co], [tuple(p.vertices) for p in me.polygons])
c = Vector(ctr.tolist())
a = ax.cross(Vector((0, 1, 0))).normalized(); b = ax.cross(a).normalized()
print('FRAME a', a.round(3).tolist(), 'b', b.round(3).tolist(), flush=True)
print('PROFILE t: ' + ' '.join('%5.0f' % tt for tt in range(-30, 31, 3)), flush=True)
for name, ang in (('front', 0.0), ('f45', 45.0), ('side', 90.0), ('b135', 135.0), ('back', 180.0), ('side-', 270.0), ('f315', 315.0)):
    th = math.radians(ang)
    d = (a * math.cos(th) + b * math.sin(th)).normalized()
    row = []
    for tt in range(-30, 31, 3):
        o_ = c + ax * tt
        hit, n2, i2, dist = bvh.ray_cast(o_ + d * 70.0, -d, 70.0)
        row.append(70.0 - dist if hit else 0.0)
    print('PROFILE %-6s ' % name + ' '.join('%5.1f' % v for v in row), flush=True)
print('BAND_DIAG_DONE', flush=True)
