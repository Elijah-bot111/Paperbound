"""门房朝镜头那一面（局部 +X）的占位图，找出窗洞的局部坐标范围。"""
from pathlib import Path
import sys
import bpy
import numpy as np

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import gatehouse_origin, gatehouse_scale

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art / 'Gatehouse/SM_GatehouseClose.fbx'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
me = obj.data
a = np.radians(-148.)
rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
scale = np.array(gatehouse_scale)
origin = np.array(gatehouse_origin)
pts = []
for poly in me.polygons:
    c = np.array(obj.matrix_world @ poly.center) * np.array([100, -100, 100]) * scale
    c[:2] = c[:2] @ rot
    w = c + origin
    d = w - origin
    lx = (-0.848 * d[0] - 0.530 * d[1]) / scale[0]
    ly = (0.530 * d[0] - 0.848 * d[1]) / scale[1]
    lz = d[2] / scale[2]
    pts.append((lx, ly, lz))
pts = np.array(pts)
print('LOCALCM bbox', pts.min(axis=0).round(1).tolist(), pts.max(axis=0).round(1).tolist())
for face, name in ((pts[:, 0] > 44, '+X'), (pts[:, 0] < -44, '-X'), (pts[:, 1] > 44, '+Y'), (pts[:, 1] < -44, '-Y')):
    sub = pts[face]
    if len(sub) == 0:
        print('FACE %s none' % name)
        continue
    print('FACE %s n=%d y[%.0f,%.0f] z[%.0f,%.0f]' % (name, len(sub), sub[:, 1].min(), sub[:, 1].max(), sub[:, 2].min(), sub[:, 2].max()))
sub = pts[pts[:, 0] > 44]
ys = np.arange(-50, 50, 5.0)
zs = np.arange(0, 100, 5.0)
grid = np.zeros((len(zs) - 1, len(ys) - 1), dtype=int)
for ly, lz in zip(sub[:, 1], sub[:, 2]):
    i = int((ly + 50) // 5); j = int(lz // 5)
    if 0 <= i < len(ys) - 1 and 0 <= j < len(zs) - 1:
        grid[j, i] += 1
for j in range(len(zs) - 2, -1, -1):
    print('GRID z=%3.0f %s' % (zs[j], ''.join('#' if grid[j, i] > 6 else ('+' if grid[j, i] > 0 else '.') for i in range(len(ys) - 1))))
print('GRID y from -50 step 5')
