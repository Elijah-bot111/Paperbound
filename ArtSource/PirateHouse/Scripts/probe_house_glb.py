import bpy, sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
src = argv[0]
out = argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

allco = []
for ob in meshes:
    me = ob.data
    n = len(me.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', arr)
    arr = arr.reshape(n, 3)
    mw = np.array(ob.matrix_world, dtype=np.float64)
    arr = arr @ mw[:3, :3].T + mw[:3, 3]
    allco.append(arr)
co = np.concatenate(allco).astype(np.float64)
print('VERTS %d' % len(co))

def cell_map(a, b, w, lo_a, hi_a, lo_b, hi_b, step, mode):
    na = int(round((hi_a - lo_a) / step))
    nb = int(round((hi_b - lo_b) / step))
    ia = np.floor((co[:, a] - lo_a) / step).astype(np.int64)
    ib = np.floor((co[:, b] - lo_b) / step).astype(np.int64)
    ok = (ia >= 0) & (ia < na) & (ib >= 0) & (ib < nb)
    idx = ib[ok] * na + ia[ok]
    v = co[ok, w]
    if mode == 'max':
        m = np.full(na * nb, -1e9)
        np.maximum.at(m, idx, v)
    else:
        m = np.full(na * nb, 1e9)
        np.minimum.at(m, idx, v)
    m = m.reshape(nb, na)
    m[np.abs(m) > 1e8] = np.nan
    return m

def show_row(vals, lo, step):
    return ' '.join(('  .  ' if np.isnan(v) else '%5.3f' % v) for v in vals)

STEP = 0.01
H = cell_map(0, 1, 2, -0.45, 0.45, -0.55, 0.55, STEP, 'max')
F = cell_map(1, 2, 0, -0.55, 0.55, 0.0, 0.9, STEP, 'max')
B = cell_map(1, 2, 0, -0.55, 0.55, 0.0, 0.9, STEP, 'min')
SN = cell_map(0, 2, 1, -0.45, 0.45, 0.0, 0.9, STEP, 'min')
SP = cell_map(0, 2, 1, -0.45, 0.45, 0.0, 0.9, STEP, 'max')

np.savez_compressed(out, H=H, F=F, B=B, SN=SN, SP=SP, step=STEP)

def hy(yv):
    return int(round((yv + 0.55) / STEP))
def hx(xv):
    return int(round((xv + 0.45) / STEP))
def fz(zv):
    return int(round(zv / STEP))
def fy(yv):
    return int(round((yv + 0.55) / STEP))
def sx(xv):
    return int(round((xv + 0.45) / STEP))

print('=== TOP HEIGHT (max Z) along X, at several Y ===')
for yv in (0.0, 0.10, -0.10, 0.20, -0.20, 0.30, -0.30, 0.38, -0.38):
    row = H[hy(yv), hx(-0.45):hx(0.45)]
    print('Y=%+.2f : %s' % (yv, show_row(row, -0.45, STEP)))

print('=== TOP HEIGHT (max Z) along Y, at several X ===')
for xv in (-0.40, -0.35, -0.30, -0.25, -0.22, 0.36, 0.38, 0.40):
    col = H[hy(-0.55):hy(0.55), hx(xv)]
    print('X=%+.2f : %s' % (xv, show_row(col, -0.55, STEP)))

print('=== FRONT (max X) across Y at several Z ===')
for zv in (0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.45, 0.60):
    row = F[fz(zv), fy(-0.30):fy(0.30)]
    print('Z=%.2f : %s' % (zv, show_row(row, -0.30, STEP)))

print('=== BACK (min X) across Y at several Z ===')
for zv in (0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.45):
    row = B[fz(zv), fy(-0.45):fy(0.45)]
    print('Z=%.2f : %s' % (zv, show_row(row, -0.45, STEP)))

print('=== SIDE -Y (min Y) across X at several Z ===')
for zv in (0.02, 0.10, 0.20, 0.30, 0.40, 0.50):
    row = SN[fz(zv), sx(-0.45):sx(0.45)]
    print('Z=%.2f : %s' % (zv, show_row(row, -0.45, STEP)))

print('=== SIDE +Y (max Y) across X at several Z ===')
for zv in (0.02, 0.10, 0.20, 0.30, 0.40, 0.50):
    row = SP[fz(zv), sx(-0.45):sx(0.45)]
    print('Z=%.2f : %s' % (zv, show_row(row, -0.45, STEP)))

print('=== FRONT DEPTH ASCII (Y -0.30..0.30 step 0.02, Z 0..0.50 step 0.02) ===')
sub = F[fz(0.0):fz(0.50):2, fy(-0.30):fy(0.30):2]
base = np.nanmin(sub)
for i in range(sub.shape[0] - 1, -1, -1):
    zv = 0.0 + i * 0.02
    line = ''
    for j in range(sub.shape[1]):
        v = sub[i, j]
        if np.isnan(v):
            line += '.'
        else:
            d = int(round((v - base) * 200))
            line += str(min(9, max(0, d)))
    print('Z=%.2f %s' % (zv, line))

print('=== PORCH / WALL CONNECTIVITY ===')
me = meshes[0].data
nv = len(me.vertices)
lv = np.empty(len(me.loops), dtype=np.int32)
me.loops.foreach_get('vertex_index', lv)
tri = lv.reshape(-1, 3)
e0 = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
e1 = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
x0 = co[e0, 0]; x1 = co[e1, 0]
z0 = co[e0, 2]; z1 = co[e1, 2]
cross = ((x0 < -0.25) & (x1 > -0.20)) | ((x1 < -0.25) & (x0 > -0.20))
print('EDGES crossing X=-0.25..-0.20 : %d' % int(cross.sum()))
cross2 = ((x0 < -0.25) & (x1 > -0.20)) | ((x1 < -0.25) & (x0 > -0.20))
print('  of which both Z<0.35 : %d' % int((cross2 & (z0 < 0.35) & (z1 < 0.35)).sum()))
print('PROBE_DONE')
