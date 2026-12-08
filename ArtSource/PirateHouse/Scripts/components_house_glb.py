import bpy, sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
src = argv[0]
out = argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = ob.data
nv = len(me.vertices)
co = np.empty(nv * 3, dtype=np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(nv, 3).astype(np.float64)
mw = np.array(ob.matrix_world, dtype=np.float64)
co = co @ mw[:3, :3].T + mw[:3, 3]

lv = np.empty(len(me.loops), dtype=np.int32)
me.loops.foreach_get('vertex_index', lv)
tri = lv.reshape(-1, 3)
e0 = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
e1 = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
print('EDGES %d' % len(e0))

parent = np.arange(nv)
rounds = 0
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
    rounds += 1
print('ROUNDS %d' % rounds)

uniq, counts = np.unique(parent, return_counts=True)
print('COMPONENTS %d' % len(uniq))
order = np.argsort(-counts)
report = []
for k in order[:40]:
    r = uniq[k]
    sel = parent == r
    sub = co[sel]
    rec = {'verts': int(counts[k]), 'min': [float(v) for v in sub.min(0)], 'max': [float(v) for v in sub.max(0)]}
    report.append(rec)
    print('COMP verts=%d min=%s max=%s' % (counts[k], [round(float(v), 3) for v in sub.min(0)], [round(float(v), 3) for v in sub.max(0)]))

seed = np.argmin(np.linalg.norm(co - np.array([-0.35, 0.0, 0.03]), axis=1))
r = parent[seed]
sel = parent == r
sub = co[sel]
print('PORCH_SEED comp verts=%d min=%s max=%s' % (int(sel.sum()), [round(float(v), 3) for v in sub.min(0)], [round(float(v), 3) for v in sub.max(0)]))
print('PORCH_HAS_WALL_VERTS %d' % int((sub[:, 0] > -0.15).sum()))

seed2 = np.argmin(np.linalg.norm(co - np.array([0.29, 0.0, 0.15]), axis=1))
r2 = parent[seed2]
sel2 = parent == r2
sub2 = co[sel2]
print('DOOR_SEED comp verts=%d min=%s max=%s' % (int(sel2.sum()), [round(float(v), 3) for v in sub2.min(0)], [round(float(v), 3) for v in sub2.max(0)]))

json.dump(report, open(out, 'w'), indent=1)
print('COMP_DONE')
