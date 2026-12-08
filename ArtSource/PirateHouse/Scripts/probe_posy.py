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

R = (cent[:, 1] > 0.25) & (cent[:, 1] < 0.42) & (cent[:, 2] < 0.25) & (cent[:, 0] < -0.10)
cnt = np.bincount(comp_of_f[R], minlength=nc)
rcmin = np.full((nc, 3), 1e9); rcmax = np.full((nc, 3), -1e9)
np.minimum.at(rcmin, comp_of_f[R], cent[R])
np.maximum.at(rcmax, comp_of_f[R], cent[R])
tot = np.bincount(comp_of_f, minlength=nc)
rows = []
for c in range(nc):
    if cnt[c] < 50:
        continue
    rows.append((int(cnt[c]), c, rcmin[c], rcmax[c], cmin[c], cmax[c], int(tot[c])))
rows.sort(reverse=True)
print('COMPONENTS in region y[0.25,0.42] z<0.25 x<-0.10 : %d' % len(rows))
for n, c, lo, hi, clo, chi, t in rows:
    inhouse = bool((HOUSE & (comp_of_f == c)).sum() > 0)
    print('  C%-5d inR=%-6d total=%-7d rbox=[%.3f,%.3f,%.3f | %.3f,%.3f,%.3f] cbox=[%.3f,%.3f,%.3f | %.3f,%.3f,%.3f] house=%s' % (c, n, t, lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], clo[0], clo[1], clo[2], chi[0], chi[1], chi[2], inhouse))

def omap(mask, tag, x_lo, x_hi, y0, y1, z0, z1, step):
    m = mask & (cent[:, 0] > x_lo) & (cent[:, 0] < x_hi)
    ny = int(round((y1 - y0) / step)); nz = int(round((z1 - z0) / step))
    grid = np.zeros((nz, ny), dtype=np.int32)
    iy = ((cent[m, 1] - y0) / step).astype(np.int64)
    iz = ((cent[m, 2] - z0) / step).astype(np.int64)
    ok = (iy >= 0) & (iy < ny) & (iz >= 0) & (iz < nz)
    np.add.at(grid, (iz[ok], iy[ok]), 1)
    print('MAP %s x[%.3f,%.3f] cols=y %.2f..%.2f' % (tag, x_lo, x_hi, y0, y1))
    hdr = ''.join(('%d' % (int(round(abs(y0 + i * step) * 100)) % 10)) for i in range(ny))
    print('     ' + hdr)
    for r in range(nz - 1, -1, -1):
        row = ''.join('.' if grid[r, c] == 0 else ('+' if grid[r, c] < 3 else '#') for c in range(ny))
        print('%5.3f %s' % (z0 + r * step, row))
omap(HOUSE, 'POSY-outer', -0.26, -0.145, 0.20, 0.45, 0.0, 0.25, 0.01)
omap(HOUSE, 'POSY-mid', -0.145, -0.10, 0.20, 0.45, 0.0, 0.25, 0.01)
print('PROBE_POSY_DONE')