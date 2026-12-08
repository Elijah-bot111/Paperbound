import bpy, bmesh, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/House/Tripo/SM_PiratePorch.fbx")
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
m = ob.data
co = np.empty(len(m.vertices) * 3, dtype=np.float32)
m.vertices.foreach_get('co', co)
co = co.reshape(-1, 3).astype(np.float64)
M = np.array(ob.matrix_world)
co = co @ M[:3, :3].T + M[:3, 3]
co *= 100.0
print('PORCH world min', np.round(co.min(0), 1), 'max', np.round(co.max(0), 1))
for x0 in range(240, 500, 6):
    sel = co[(np.abs(co[:, 1]) < 45) & (co[:, 0] >= x0) & (co[:, 0] < x0 + 6)]
    if len(sel):
        print('STEP x=%d..%d zmax=%.1f zmin=%.1f n=%d' % (x0, x0 + 6, sel[:, 2].max(), sel[:, 2].min(), len(sel)))
for y0 in range(-250, 250, 25):
    s = co[(co[:, 1] >= y0) & (co[:, 1] < y0 + 25)]
    if len(s):
        print('BAND y=%d..%d xmin=%.0f xmax=%.0f zmax=%.0f' % (y0, y0 + 25, s[:, 0].min(), s[:, 0].max(), s[:, 2].max()))
bm = bmesh.new(); bm.from_mesh(m); bm.transform(ob.matrix_world)
ups = [f for f in bm.faces if f.normal.z > 0.7]
zs = sorted(set(round(f.calc_center_median().z * 100, 0) for f in ups))
print('UPFACE z levels', zs[:40])
for f in ups:
    c = f.calc_center_median() * 100
    if abs(c.y) < 60 and c.x > 240:
        print('UPFACE c=(%.0f,%.0f,%.0f) area=%.0f' % (c.x, c.y, c.z, f.calc_area() * 10000))
print('PORCH_DONE')
