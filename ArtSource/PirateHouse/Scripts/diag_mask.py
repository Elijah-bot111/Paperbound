import bpy, sys, math
import numpy as np
args = sys.argv[sys.argv.index('--')+1:]
fbx = args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
o = next(x for x in bpy.context.selected_objects if x.type == 'MESH')
bpy.context.view_layer.update()
co = np.array([list(o.matrix_world @ v.co) for v in o.data.vertices]) * 100.0
X, Y, Z = co[:, 0], co[:, 1], co[:, 2]
def smooth(v):
    t = np.clip(v, 0, 1); return t * t * (3 - 2 * t)
ax = np.array([.702, 0, .712]); c0 = np.array([18., 0., 68.])
t = (X - c0[0]) * ax[0] + (Y - c0[1]) * ax[1] + (Z - c0[2]) * ax[2]
ring = smooth((4.2 - np.abs(t + 6.0)) / 1.0)
knot = smooth((X - 21.6) / 1.0) * smooth((30.4 - X) / 1.0) * smooth((Y + 4.2) / .9) * smooth((2.8 - Y) / .9) * smooth((Z - 47.8) / 1.0) * smooth((55.2 - Z) / 1.0)
def lobe(yc, hw):
    return smooth((hw - np.abs(Y - yc)) / .8) * smooth((X - 22.3) / 1.0) * smooth((28.8 - X) / 1.0) * smooth((Z - 38.5) / 1.0) * smooth((49.4 - Z) / 1.0)
tails = np.maximum(lobe(-3.75, 2.6), lobe(2.9, 2.7))
m = np.maximum(np.maximum(ring, knot), tails)
print('VERTS', len(co), 'PAINTED(>0.5)', int((m > 0.5).sum()), flush=True)
for nm, v in (('ring', ring), ('knot', knot), ('tails', tails)):
    s = v > 0.5
    if s.sum() == 0:
        print('ZONE %s none' % nm, flush=True); continue
    P = co[s]
    print('ZONE %-5s n=%4d x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (nm, s.sum(), P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()), flush=True)
# 找出远离围巾的孤点：涂上色但周围 6cm 内没有其他涂点
idx = np.flatnonzero(m > 0.5)
P = co[idx]
iso = []
for i, a in enumerate(P):
    d = np.sqrt(((P - a) ** 2).sum(1))
    if (d < 6.0).sum() <= 2:
        iso.append((a[0], a[1], a[2], float(m[idx[i]])))
print('ISOLATED', len(iso), flush=True)
for s in iso[:30]:
    print('   ISO (%.1f,%.1f,%.1f) m=%.2f' % s, flush=True)
print('MASK_DIAG_DONE', flush=True)
