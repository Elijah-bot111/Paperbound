"""诊断风车叶片扫掠圆与磨坊本体的间隙：全部换算到 UE 世界坐标（厘米）。"""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import mill_origin, mill_unit, sail_origin, sail_scale

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art / 'SM_MillFacade.fbx'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mesh = obj.data
mesh.calc_loop_triangles()
pos = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [100, -100, 100] * mill_unit
pos = pos + np.array(mill_origin)
tri = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
print('MILL_WORLD_MIN', pos.min(axis=0).round(1).tolist())
print('MILL_WORLD_MAX', pos.max(axis=0).round(1).tolist(), 'verts', len(pos), 'tris', len(tri))

hub = np.array(sail_origin)
R = 176 * sail_scale[1]
X0 = float(hub[0])
print('SAIL_HUB', hub.round(1).tolist(), 'TIP_R', round(R, 1),
      'HUB_TUBE_X', round(X0 - 8 * sail_scale[0], 1), round(X0 + 9 * sail_scale[0], 1),
      'BLADE_X', round(X0 - 5 * sail_scale[0], 1), round(X0 + 5 * sail_scale[0], 1))

bvh = BVHTree.FromPolygons(pos.tolist(), tri.tolist(), all_triangles=True)
step = 4.0
rows = []
for yy in np.arange(hub[1] - R - 12, hub[1] + R + 12, step):
    for zz in np.arange(hub[2] - R - 12, hub[2] + R + 12, step):
        r = float(np.hypot(yy - hub[1], zz - hub[2]))
        if r > R + 6:
            continue
        hit = bvh.ray_cast((-6000.0, float(yy), float(zz)), (1.0, 0.0, 0.0))
        if hit[0] is None:
            continue
        rows.append((float(hit[0][0]), float(yy), float(zz), r))
rows = np.array(rows) if rows else np.zeros((0, 4))
print('SAMPLED_HITS', len(rows))
if len(rows):
    blade = rows[rows[:, 3] > 26]
    print('BLADE_REGION_MIN_X', blade[np.argmin(blade[:, 0])].round(1).tolist())
    core = rows[rows[:, 3] <= 26]
    if len(core):
        print('AXLE_CORE_MIN_X', core[np.argmin(core[:, 0])].round(1).tolist(), 'n', len(core))
    for z0 in range(380, 960, 40):
        band = blade[(blade[:, 2] >= z0) & (blade[:, 2] < z0 + 40)]
        if len(band):
            j = int(np.argmin(band[:, 0]))
            print('  z', z0, z0 + 40, 'minX', band[j].round(1).tolist(), 'n', len(band))
    for y0 in range(-400, 160, 40):
        band = blade[(blade[:, 1] >= y0) & (blade[:, 1] < y0 + 40)]
        if len(band):
            j = int(np.argmin(band[:, 0]))
            print('  y', y0, y0 + 40, 'minX', band[j].round(1).tolist(), 'n', len(band))
    need = blade[:, 0] - (X0 + 5 * sail_scale[0])
    print('CLEARANCE_MIN', round(float(need.min()), 1), 'NEED_SHIFT_OUT', round(float(max(0.0, -need.min() + 4.0)), 1))
    worst = np.argsort(need)[:10]
    for i in worst:
        print('  worst', blade[i].round(1).tolist(), 'gap', round(float(need[i]), 1))
