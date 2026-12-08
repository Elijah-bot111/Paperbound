import bpy, sys, math
import numpy as np
args = sys.argv[sys.argv.index('--')+1:]
fbx, texp = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
o = next(x for x in bpy.context.selected_objects if x.type == 'MESH')
bpy.context.view_layer.update()
me = o.data
img = bpy.data.images.load(texp)
W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
uvl = me.uv_layers.active
co = np.array([list(o.matrix_world @ v.co) for v in me.vertices]) * 100.0
def smooth(v):
    t = np.clip(v, 0, 1); return t * t * (3 - 2 * t)
ax = np.array([.702, 0, .712]); c0 = np.array([18., 0., 68.])
def mask(X, Y, Z):
    t = (X - c0[0]) * ax[0] + (Y - c0[1]) * ax[1] + (Z - c0[2]) * ax[2]
    ring = smooth((4.2 - np.abs(t + 6.0)) / 1.0)
    knot = smooth((X - 21.6) / 1.0) * smooth((30.4 - X) / 1.0) * smooth((Y + 4.2) / .9) * smooth((2.8 - Y) / .9) * smooth((Z - 47.8) / 1.0) * smooth((55.2 - Z) / 1.0)
    def lobe(yc, hw):
        return smooth((hw - np.abs(Y - yc)) / .8) * smooth((X - 22.3) / 1.0) * smooth((28.8 - X) / 1.0) * smooth((Z - 37.6) / 1.0) * smooth((49.4 - Z) / 1.0)
    return np.maximum(np.maximum(ring, knot), np.maximum(lobe(-3.75, 2.6), lobe(2.9, 2.7)))
red = (px[:, :, 0] > 0.58) & (px[:, :, 1] < 0.45) & (px[:, :, 2] < 0.40)
print('RED_TEXELS', int(red.sum()), flush=True)
bad = []
me.calc_loop_triangles()
uv = np.array([list(q.uv) for q in uvl.data]) * [W, H]
for tri in me.loop_triangles:
    pix = uv[list(tri.loops)]
    x0, y0 = np.maximum(np.ceil(pix.min(0)).astype(int), 0)
    x1, y1 = np.minimum(np.floor(pix.max(0)).astype(int), W - 1)
    if x0 > x1 or y0 > y1: continue
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    a, b = pix[1] - pix[0], pix[2] - pix[0]
    det = a[0] * b[1] - a[1] * b[0]
    if abs(det) < 1e-4: continue
    dx = xs - pix[0, 0]; dy = ys - pix[0, 1]
    v = (dx * b[1] - dy * b[0]) / det; u = (a[0] * dy - a[1] * dx) / det
    ins = (u >= 0) & (v >= 0) & (u + v <= 1) & red[ys, xs]
    if not ins.any(): continue
    t = np.column_stack((1 - u[ins] - v[ins], v[ins], u[ins]))
    vs = np.array(tri.vertices)
    P = t @ co[vs]
    m = mask(P[:, 0], P[:, 1], P[:, 2])
    sel = m < 0.08
    if sel.any():
        for k in np.flatnonzero(sel)[:6]:
            bad.append((P[k, 0], P[k, 1], P[k, 2], float(m[k]), int(xs[ins][k]), int(ys[ins][k]), int(tri.polygon_index)))
print('BAD_TEXELS', len(bad), flush=True)
seen = set()
for b in sorted(bad, key=lambda x: (x[6], x[4], x[5])):
    key = (round(b[0]), round(b[1]), round(b[2]))
    if key in seen: continue
    seen.add(key)
    print('   BAD pos(%.1f,%.1f,%.1f) m=%.2f texel(%d,%d) poly=%d' % b, flush=True)
    if len(seen) > 40: break
print('TEX2_DONE', flush=True)
