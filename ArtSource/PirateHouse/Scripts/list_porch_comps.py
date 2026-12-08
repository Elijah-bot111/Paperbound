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

uniq, counts = np.unique(parent, return_counts=True)
recs = []
for k in range(len(uniq)):
    r = uniq[k]
    sel = parent == r
    sub = co[sel]
    recs.append({'verts': int(counts[k]),
                 'min': [round(float(v), 4) for v in sub.min(0)],
                 'max': [round(float(v), 4) for v in sub.max(0)]})

def dump(title, pred, sortkey):
    sel = [r for r in recs if pred(r)]
    sel.sort(key=sortkey)
    print('### %s  count=%d' % (title, len(sel)))
    for r in sel:
        print('  v=%-6d x[%7.3f,%7.3f] y[%7.3f,%7.3f] z[%7.3f,%7.3f]' % (r['verts'], r['min'][0], r['max'][0], r['min'][1], r['max'][1], r['min'][2], r['max'][2]))

dump('BACK PORCH CANDIDATES (xmin<-0.15, zmax<0.30)', lambda r: r['min'][0] < -0.15 and r['max'][2] < 0.30, lambda r: r['min'][0])
dump('FRONT PLATFORM CANDIDATES (xmin>0.30, xmax>0.352, zmax<0.26, ymax<-0.20)', lambda r: r['min'][0] > 0.30 and r['max'][0] > 0.352 and r['max'][2] < 0.26 and r['max'][1] < -0.20, lambda r: r['min'][1])
dump('FRONT DOOR AREA (xmin>0.27, xmax<0.36, zmax<0.42, |y|<0.13)', lambda r: r['min'][0] > 0.27 and r['max'][0] < 0.36 and r['max'][2] < 0.42 and r['min'][1] > -0.13 and r['max'][1] < 0.13, lambda r: -r['verts'])

json.dump(recs, open(out, 'w'))
print('LIST_DONE')
