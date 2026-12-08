"""叶片扫掠体与磨坊本体的最小间隙：按（外移量, 风轴前倾角）网格评估候选。
叶片按 make_sails.py 的真实轮廓取样：r<40 只有主梁，r>=40 是整片格栅翼面。"""
from pathlib import Path
import sys
import bpy
import numpy as np
from math import sin, cos, radians

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import mill_origin, mill_unit, sail_origin, sail_scale
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art / 'SM_MillFacade.fbx'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mesh = obj.data
mesh.calc_loop_triangles()
pos = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [100, -100, 100] * mill_unit
pos = pos + np.array(mill_origin)
tri = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
bvh = BVHTree.FromPolygons(pos.tolist(), tri.tolist(), all_triangles=True)

sx, sy, sz = sail_scale
hub0 = np.array(sail_origin)
base = []
for r in np.arange(16.0, 177.0, 4.0):
    tmax = 47.0 if r >= 40.0 else 0.0
    for t in np.arange(0.0, tmax + 0.1, 8.0):
        for x in (-6.0, 0.0, 6.0):
            base.append((x, r, t))
base = np.array(base)
X = base[:, 0]; R = base[:, 1]; T = base[:, 2]
phis = np.radians(np.arange(0.0, 360.0, 3.0))
idx = np.arange(len(X))
X = np.tile(X, len(phis)); R = np.tile(R, len(phis)); T = np.tile(T, len(phis))
P = np.repeat(phis, len(base))
yl = (R * np.cos(P) - T * np.sin(P)) * sy
zl = (R * np.sin(P) + T * np.cos(P)) * sz
xl = X * sx
print('SAMPLES', len(xl))

def clearance(shift, tilt_deg):
    p = radians(-tilt_deg)
    wx = xl * cos(p) - zl * sin(p) + hub0[0] - shift
    wz = xl * sin(p) + zl * cos(p) + hub0[2]
    wy = yl + hub0[1]
    best = 1e9
    where = None
    for i in range(0, len(wx), 2):
        hit = bvh.find_nearest((float(wx[i]), float(wy[i]), float(wz[i])))
        if hit[3] is not None and hit[3] < best:
            best = hit[3]
            where = (round(float(wx[i]), 1), round(float(wy[i]), 1), round(float(wz[i]), 1), round(float(R[i]), 1))
    return best, where

print('BASELINE', clearance(0, 0))
shifts = [0, 30, 50, 70, 100]
tilts = [0, 10, 15, 20, 24]
print('tilt\\shift', *['%7d' % s for s in shifts])
for t in tilts:
    row = []
    for s in shifts:
        c, _ = clearance(s, t)
        row.append('%7.1f' % c)
    print('tilt %2d' % t, *row)
for s, t in ((50, 15), (60, 15), (45, 18), (70, 10)):
    print('CANDIDATE shift', s, 'tilt', t, clearance(s, t))
