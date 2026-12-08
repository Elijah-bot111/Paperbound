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
for lim in (1.20, 0.90, 0.70, 0.50, 0.35):
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='Paint')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=lim, island_margin=.012)
    bpy.ops.object.mode_set(mode='OBJECT')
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
    print('LIMIT %.2f covered=%d overlapped=%d (%.3f%%)' % (lim, int((cover > 0).sum()), int((cover > 1).sum()), 100.0 * (cover > 1).sum() / max(1, (cover > 0).sum())), flush=True)
print('UVLAP_DONE', flush=True)
