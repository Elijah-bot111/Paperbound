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
print('UV_LAYER', uvl.name if uvl else None, 'SIZE', W, H, 'POLYS', len(me.polygons), flush=True)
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
bad = []
for p in me.polygons:
    vs = list(p.vertices)
    cen = np.array(list(o.matrix_world @ me.vertices[vs[0]].co)) * 100.0
    cen = np.mean([np.array(list(o.matrix_world @ me.vertices[v].co)) * 100.0 for v in vs], axis=0)
    m = float(mask(cen[0], cen[1], cen[2]))
    u = np.mean([uvl.data[li].uv[0] for li in p.loop_indices])
    v = np.mean([uvl.data[li].uv[1] for li in p.loop_indices])
    xi = int(min(max(u * W, 0), W - 1)); yi = int(min(max(v * H, 0), H - 1))
    c = px[yi, xi]
    red = c[0] > 0.55 and c[1] < 0.45 and c[2] < 0.40
    if red and m < 0.15:
        bad.append((cen[0], cen[1], cen[2], m, u, v, c[0], c[1], c[2], p.index))
print('BAD_FACES', len(bad), flush=True)
for b in sorted(bad, key=lambda x: -x[3])[:40]:
    print('   BAD pos(%.1f,%.1f,%.1f) m=%.2f uv(%.3f,%.3f) rgb(%.2f,%.2f,%.2f) poly=%d' % b, flush=True)
print('TEX_DIAG_DONE', flush=True)
