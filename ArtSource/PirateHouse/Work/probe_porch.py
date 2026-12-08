import bpy, sys, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r"D:EpicCodex-IndependentGames-20261204PaperboundArtSourcePirateHouseHouseTripoSM_PiratePorch.fbx")
ob = [o for o in bpy.data.objects if o.type=='MESH'][0]
m = ob.data
co = np.empty(len(m.vertices)*3, dtype=np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1,3)
M = np.array(ob.matrix_world)
co = co @ M[:3,:3].T + M[:3,3]
print('PORCH world min', co.min(0), 'max', co.max(0))
# top profile along x for |y|<40 cm (centerline)
for x0 in range(240, 500, 8):
    sel = co[(np.abs(co[:,1]) < 40) & (co[:,0] >= x0) & (co[:,0] < x0+8)]
    if len(sel):
        print('STEP x=%d..%d zmax=%.1f zmin=%.1f n=%d' % (x0, x0+8, sel[:,2].max(), sel[:,2].min(), len(sel)))
# side rails: max z at y in [200,250]
sel = co[(co[:,1] > 200) & (co[:,1] < 250)]
print('RAIL y200-250 zmax', sel[:,2].max(), 'xmin', sel[:,0].min(), 'xmax', sel[:,0].max())
for y0 in range(-250, 250, 25):
    s = co[(co[:,1] >= y0) & (co[:,1] < y0+25)]
    if len(s):
        print('BAND y=%d..%d xmin=%.0f xmax=%.0f zmax=%.0f' % (y0, y0+25, s[:,0].min(), s[:,0].max(), s[:,2].max()))
print('PORCH_DONE')
