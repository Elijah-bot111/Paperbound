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
print('COMPONENTS %d' % nc)

PORCH = (fmin[:, 0] < -0.20) & (fmax[:, 2] < 0.25)
FRONTPLAT = (fmin[:, 0] > 0.30) & (fmax[:, 0] > 0.352) & (fmax[:, 2] < 0.26) & (fmax[:, 1] < -0.20)
yc = -0.005
zz = cent[:, 2]
half = np.where(zz <= 0.28, 0.110, np.sqrt(np.maximum(0.0, 0.110 ** 2 - (zz - 0.28) ** 2)))
DOOR = (cent[:, 0] < 0.308) & (cent[:, 0] > 0.27) & (zz > 0.085) & (zz < 0.392) & (np.abs(cent[:, 1] - yc) < half)
HOUSE = ~(PORCH | FRONTPLAT | DOOR)

nrm = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12)

def omap(mask, tag, x_lo, x_hi, y0, y1, z0, z1, step):
    m = mask & (cent[:, 0] > x_lo) & (cent[:, 0] < x_hi)
    ny = int(round((y1 - y0) / step)); nz = int(round((z1 - z0) / step))
    grid = np.zeros((nz, ny), dtype=np.int32)
    iy = ((cent[m, 1] - y0) / step).astype(np.int64)
    iz = ((cent[m, 2] - z0) / step).astype(np.int64)
    ok = (iy >= 0) & (iy < ny) & (iz >= 0) & (iz < nz)
    np.add.at(grid, (iz[ok], iy[ok]), 1)
    print('MAP %s x[%.3f,%.3f] rows=z %.2f..%.2f step %.3f cols=y %.2f..%.2f' % (tag, x_lo, x_hi, z0, z1, step, y0, y1))
    hdr = ''.join(('%d' % (int(round(abs(y0 + i * step) * 100)) % 10)) for i in range(ny))
    print('     ' + hdr)
    for r in range(nz - 1, -1, -1):
        row = ''.join('.' if grid[r, c] == 0 else ('+' if grid[r, c] < 3 else '#') for c in range(ny))
        print('%5.3f %s' % (z0 + r * step, row))

Y0, Y1, Z0, Z1, ST = -0.30, 0.32, 0.0, 0.30, 0.01
omap(HOUSE, 'HOUSE-back-all', -0.26, -0.10, Y0, Y1, Z0, Z1, ST)
omap(PORCH, 'PORCH-back', -0.26, -0.10, Y0, Y1, Z0, Z1, ST)
omap(HOUSE, 'HOUSE-back-outer', -0.26, -0.155, Y0, Y1, Z0, Z1, ST)
omap(HOUSE, 'HOUSE-back-inner', -0.155, -0.10, Y0, Y1, Z0, Z1, ST)

print('XHIST back wall HOUSE z<0.12')
m = HOUSE & (cent[:, 0] < -0.10) & (cent[:, 2] < 0.12) & (cent[:, 1] > -0.30) & (cent[:, 1] < 0.32)
h, e = np.histogram(cent[m, 0], bins=np.arange(-0.26, -0.04, 0.01))
for i in range(len(h)):
    print('  x[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))
print('XHIST back wall HOUSE 0.12<=z<0.30')
m = HOUSE & (cent[:, 0] < -0.10) & (cent[:, 2] >= 0.12) & (cent[:, 2] < 0.30) & (cent[:, 1] > -0.30) & (cent[:, 1] < 0.32)
h, e = np.histogram(cent[m, 0], bins=np.arange(-0.26, -0.04, 0.01))
for i in range(len(h)):
    print('  x[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))

print('DOOR normals')
for nm, mk in (('DOOR', DOOR),):
    nx = nrm[mk, 0]
    print('  faces=%d nx>0.5=%d nx<-0.5=%d other=%d' % (int(mk.sum()), int((nx > 0.5).sum()), int((nx < -0.5).sum()), int(((nx <= 0.5) & (nx >= -0.5)).sum())))
    h, e = np.histogram(cent[mk, 0], bins=np.arange(0.27, 0.315, 0.005))
    for i in range(len(h)):
        print('  x[%.3f,%.3f) %d' % (e[i], e[i + 1], h[i]))

print('SHELL test HOUSE z in [0.05,0.30]')
m = HOUSE & (cent[:, 2] > 0.05) & (cent[:, 2] < 0.30) & (np.abs(nrm[:, 2]) < 0.5)
rad = cent[m, :2].copy()
rad /= (np.linalg.norm(rad, axis=1, keepdims=True) + 1e-12)
d = (rad * nrm[m, :2]).sum(axis=1)
print('  faces=%d inward=%d outward=%d' % (int(m.sum()), int((d > 0).sum()), int((d < 0).sum())))
m2 = m & (cent[:, 0] < -0.10)
rad2 = cent[m2, :2].copy(); rad2 /= (np.linalg.norm(rad2, axis=1, keepdims=True) + 1e-12)
d2 = (rad2 * nrm[m2, :2]).sum(axis=1)
print('  back half faces=%d inward=%d outward=%d' % (int(m2.sum()), int((d2 > 0).sum()), int((d2 < 0).sum())))

print('FLOOR HOUSE nz>0.9 z<0.06')
m = HOUSE & (nrm[:, 2] > 0.9) & (cent[:, 2] < 0.06)
print('  faces=%d bbox=%s' % (int(m.sum()), [round(float(v), 4) for v in list(cent[m].min(0)) + list(cent[m].max(0))] if m.sum() else None))
m = HOUSE & (nrm[:, 2] > 0.9) & (cent[:, 2] < 0.10)
print('  z<0.10 faces=%d bbox=%s' % (int(m.sum()), [round(float(v), 4) for v in list(cent[m].min(0)) + list(cent[m].max(0))] if m.sum() else None))

print('ROOF underside test HOUSE z>0.45')
m = HOUSE & (cent[:, 2] > 0.45)
print('  faces=%d nz>0.3=%d nz<-0.3=%d' % (int(m.sum()), int((nrm[m, 2] > 0.3).sum()), int((nrm[m, 2] < -0.3).sum())))
print('PROBE_DONE')