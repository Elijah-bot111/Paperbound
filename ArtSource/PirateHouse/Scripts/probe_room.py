import bpy, sys, os
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
src = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
src_ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = src_ob.data
nv = len(me.vertices)
co = np.empty(nv * 3, dtype=np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(nv, 3).astype(np.float64)
mw = np.array(src_ob.matrix_world, dtype=np.float64)
co = co @ mw[:3, :3].T + mw[:3, 3]
nf = len(me.polygons)
ls = np.empty(nf, dtype=np.int32); me.polygons.foreach_get('loop_start', ls)
lt = np.empty(nf, dtype=np.int32); me.polygons.foreach_get('loop_total', lt)
assert (lt == 3).all()
assert np.array_equal(ls, np.arange(nf, dtype=np.int32) * 3)
loop_v = np.empty(nf * 3, dtype=np.int32); me.loops.foreach_get('vertex_index', loop_v)
tri = loop_v.reshape(nf, 3).astype(np.int64)
cent = co[tri].mean(axis=1)
e0 = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
e1 = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
parent = np.arange(nv)
while True:
    p0 = parent[e0]; p1 = parent[e1]
    m = p0 != p1
    if not m.any():
        break
    lo = np.minimum(p0[m], p1[m]); hi = np.maximum(p0[m], p1[m])
    np.minimum.at(parent, hi, lo)
    while True:
        pp = parent[parent]
        if np.array_equal(pp, parent):
            break
        parent = pp
uniq, inv = np.unique(parent, return_inverse=True)
nc = len(uniq)
cmin = np.full((nc, 3), 1e9); cmax = np.full((nc, 3), -1e9)
np.minimum.at(cmin, inv, co); np.maximum.at(cmax, inv, co)
comp_of_f = inv[tri[:, 0]]
fmin = cmin[comp_of_f]; fmax = cmax[comp_of_f]
PORCH = (fmin[:, 0] < -0.20) & (fmax[:, 2] < 0.25)
FRONTPLAT = (fmin[:, 0] > 0.30) & (fmax[:, 0] > 0.352) & (fmax[:, 2] < 0.26) & (fmax[:, 1] < -0.20)
yc = -0.005
zz = cent[:, 2]
half = np.where(zz <= 0.28, 0.110, np.sqrt(np.maximum(0.0, 0.110 ** 2 - (zz - 0.28) ** 2)))
DOOR = (cent[:, 0] < 0.308) & (cent[:, 0] > 0.27) & (zz > 0.085) & (zz < 0.392) & (np.abs(cent[:, 1] - yc) < half)
HOUSE = ~(PORCH | FRONTPLAT | DOOR)
nrm = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12)

def bb(c):
    return [round(float(v), 4) for v in list(c.min(0)) + list(c.max(0))]

def wall(tag, reg, axis, sign):
    m = HOUSE & reg & (np.abs(nrm[:, 2]) < 0.6)
    n = nrm[m, axis] * sign
    inw = n > 0.5
    out = n < -0.5
    print('WALL %-6s all=%d inward=%d outward=%d' % (tag, int(m.sum()), int(inw.sum()), int(out.sum())))
    if inw.sum():
        c = cent[m][inw]
        print('   inward bbox=%s' % bb(c))
        sel = c[(c[:, 2] > 0.12) & (c[:, 2] < 0.25)]
        if len(sel):
            v = sel[:, axis]
            print('   inward coord@z0.12-0.25 p5=%.4f p50=%.4f p95=%.4f' % (np.percentile(v, 5), np.percentile(v, 50), np.percentile(v, 95)))
    if out.sum():
        c = cent[m][out]
        print('   outward bbox=%s' % bb(c))
        sel = c[(c[:, 2] > 0.12) & (c[:, 2] < 0.25)]
        if len(sel):
            v = sel[:, axis]
            print('   outward coord@z0.12-0.25 p5=%.4f p50=%.4f p95=%.4f' % (np.percentile(v, 5), np.percentile(v, 50), np.percentile(v, 95)))

wall('back', cent[:, 0] < -0.10, 0, 1.0)
wall('front', cent[:, 0] > 0.28, 0, -1.0)
wall('left', cent[:, 1] < -0.38, 1, 1.0)
wall('right', cent[:, 1] > 0.38, 1, -1.0)

foot = (cent[:, 0] > -0.12) & (cent[:, 0] < 0.33) & (np.abs(cent[:, 1]) < 0.42)
print('CEILING down-facing z>0.2 inside footprint')
m = HOUSE & foot & (nrm[:, 2] < -0.5) & (cent[:, 2] > 0.2)
print('  faces=%d bbox=%s' % (int(m.sum()), bb(cent[m]) if m.sum() else None))
h, e = np.histogram(cent[m, 2], bins=np.arange(0.2, 0.9, 0.05))
for i in range(len(h)):
    print('   z[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))
print('FLOOR up-facing z<0.15 inside footprint')
m = HOUSE & foot & (nrm[:, 2] > 0.7) & (cent[:, 2] < 0.15)
print('  faces=%d bbox=%s' % (int(m.sum()), bb(cent[m]) if m.sum() else None))
h, e = np.histogram(cent[m, 2], bins=np.arange(0.0, 0.16, 0.01))
for i in range(len(h)):
    print('   z[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))
print('FLOOR up-facing z<0.15 whole house')
m = HOUSE & (nrm[:, 2] > 0.7) & (cent[:, 2] < 0.15)
print('  faces=%d bbox=%s' % (int(m.sum()), bb(cent[m]) if m.sum() else None))
h, e = np.histogram(cent[m, 2], bins=np.arange(0.0, 0.16, 0.01))
for i in range(len(h)):
    print('   z[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))
print('INTERIOR max z of inward wall faces')
for tag, reg, axis, sign in (('back', cent[:, 0] < -0.10, 0, 1.0), ('front', cent[:, 0] > 0.28, 0, -1.0), ('left', cent[:, 1] < -0.38, 1, 1.0), ('right', cent[:, 1] > 0.38, 1, -1.0)):
    m = HOUSE & reg & (np.abs(nrm[:, 2]) < 0.6) & ((nrm[:, axis] * sign) > 0.5)
    if m.sum():
        print('  %s maxz=%.4f' % (tag, float(cent[m, 2].max())))
print('PROBE_ROOM_DONE')