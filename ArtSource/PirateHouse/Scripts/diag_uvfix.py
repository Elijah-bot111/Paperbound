import bpy, sys, math
import numpy as np
args = sys.argv[sys.argv.index('--')+1:]
fbx = args[0]
SIZE = 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
o = next(x for x in bpy.context.selected_objects if x.type == 'MESH')
bpy.context.view_layer.objects.active = o
o.select_set(True)
me = o.data
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name='Paint')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.20, island_margin=.012)
bpy.ops.object.mode_set(mode='OBJECT')
def measure(tag):
    me.update(); me.calc_loop_triangles()
    uv = np.array([list(q.uv) for q in me.uv_layers.active.data]) * [SIZE, SIZE]
    cover = np.zeros((SIZE, SIZE), np.int32)
    for tri in me.loop_triangles:
        pix = uv[list(tri.loops)]
        x0, y0 = np.maximum(np.ceil(pix.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.floor(pix.max(0)).astype(int), SIZE - 1)
        if x0 > x1 or y0 > y1: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        a, b = pix[1] - pix[0], pix[2] - pix[0]
        det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-4: continue
        dx = xs - pix[0, 0]; dy = ys - pix[0, 1]
        v = (dx * b[1] - dy * b[0]) / det; u = (a[0] * dy - a[1] * dx) / det
        ins = (u >= 0) & (v >= 0) & (u + v <= 1)
        if ins.any(): cover[ys[ins], xs[ins]] += 1
    print('%s covered=%d overlapped=%d' % (tag, int((cover > 0).sum()), int((cover > 1).sum())), flush=True)
measure('BEFORE')
# 找出重叠的三角形并把对应多边形拆出去
me.update(); me.calc_loop_triangles()
layer = me.uv_layers.active
uv = np.array([list(q.uv) for q in layer.data])
cover = np.zeros((SIZE, SIZE), np.int32); owner = np.full((SIZE, SIZE), -1, np.int32)
bad = set()
for ti, tri in enumerate(me.loop_triangles):
    pix = uv[list(tri.loops)] * SIZE
    x0, y0 = np.maximum(np.ceil(pix.min(0)).astype(int), 0)
    x1, y1 = np.minimum(np.floor(pix.max(0)).astype(int), SIZE - 1)
    if x0 > x1 or y0 > y1: continue
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    a, b = pix[1] - pix[0], pix[2] - pix[0]
    det = a[0] * b[1] - a[1] * b[0]
    if abs(det) < 1e-4: continue
    dx = xs - pix[0, 0]; dy = ys - pix[0, 1]
    v = (dx * b[1] - dy * b[0]) / det; u = (a[0] * dy - a[1] * dx) / det
    ins = (u >= 0) & (v >= 0) & (u + v <= 1)
    if not ins.any(): continue
    yy = ys[ins]; xx = xs[ins]
    hit = cover[yy, xx] > 0
    if hit.any():
        for k in np.flatnonzero(hit): bad.add(int(owner[yy[k], xx[k]]))
        bad.add(ti)
    cover[yy, xx] += 1; owner[yy, xx] = ti
polys = sorted({int(me.loop_triangles[ti].polygon_index) for ti in bad})
print('BAD_TRIS', len(bad), 'BAD_POLYS', len(polys), flush=True)
for k, pi in enumerate(polys):
    for li in me.polygons[pi].loop_indices:
        layer.data[li].uv = (uv[li][0] + 2.0 + k * 0.05, uv[li][1] + 2.0)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
try:
    bpy.ops.uv.pack_islands(rotate=True, margin=.012)
    print('PACK_OK', flush=True)
except Exception as e:
    print('PACK_FAIL', e, flush=True)
bpy.ops.object.mode_set(mode='OBJECT')
measure('AFTER')
uv2 = np.array([list(q.uv) for q in layer.data])
print('UV_RANGE', uv2.min(0).round(3).tolist(), uv2.max(0).round(3).tolist(), flush=True)
print('UVFIX_DONE', flush=True)
