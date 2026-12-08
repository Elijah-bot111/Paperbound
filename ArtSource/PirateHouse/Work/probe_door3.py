import bpy, bmesh, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
base = "D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/House/Tripo/"
def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=base + name + ".fbx")
    ob = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
    co = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    return co
L = load("SM_PirateDoorL") + np.array([236, 92, 0.0])
R = load("SM_PirateDoorR") + np.array([236, -84, 0.0])
for tag, co in (('L', L), ('R', R)):
    print('LEAF', tag, 'n=%d' % len(co), 'min', np.round(co.min(0), 1), 'max', np.round(co.max(0), 1))
    top = co[co[:, 2] > 280]
    print('  verts z>280: %d' % len(top))
    # profile: for y bins of 6 cm, max z among vertices, and max z among faces via edge sampling
    ys = np.arange(co[:, 1].min(), co[:, 1].max() + 0.1, 6.0)
    row = []
    for y0 in ys:
        sel = co[(co[:, 1] >= y0) & (co[:, 1] < y0 + 6)]
        row.append('%d:%.0f' % (y0, sel[:, 2].max()) if len(sel) else '%d:-' % y0)
    print('  vertex profile', ' '.join(row))
# face-based top outline: sample face edges
def outline(co, faces):
    pts = []
    return pts
for tag, name, off in (('L', 'SM_PirateDoorL', (236, 92, 0.0)), ('R', 'SM_PirateDoorR', (236, -84, 0.0))):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=base + name + ".fbx")
    ob = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    co = co @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]
    co *= 100.0; co += np.array(off)
    nf = len(me.polygons)
    idx = np.empty(nf * 3, dtype=np.int32); me.polygons.foreach_get('vertices', idx); idx = idx.reshape(-1, 3)
    ymin, ymax = co[:, 1].min(), co[:, 1].max()
    row = []
    for y0 in np.arange(ymin, ymax + 0.1, 6.0):
        best = -1e9
        for k in range(3):
            a = co[idx[:, k]]; b = co[idx[:, (k + 1) % 3]]
            lo = np.minimum(a[:, 1], b[:, 1]); hi = np.maximum(a[:, 1], b[:, 1])
            hit = (lo <= y0 + 3) & (hi >= y0 + 3)
            if hit.any():
                t = np.where(hi[hit] - lo[hit] > 1e-6, (y0 + 3 - lo[hit]) / (hi[hit] - lo[hit]), 0.0)
                z = a[hit, 2] + (b[hit, 2] - a[hit, 2]) * t
                best = max(best, float(z.max()))
        row.append('%d:%.0f' % (y0, best) if best > -1e8 else '%d:-' % y0)
    print('EDGE PROFILE', tag, ' '.join(row))
print('PROBE3_DONE')
