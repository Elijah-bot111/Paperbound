"""量出磨坊正面作坊在世界坐标里的范围，给作坊内的暖光找位置。"""
from pathlib import Path
import sys
import bpy
import numpy as np

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import mill_origin, mill_unit

def world(path, location=(0, 0, 0), scale=(1, 1, 1), yaw=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [100, -100, 100] * scale
    a = np.radians(yaw)
    pos[:, :2] = pos[:, :2] @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    return pos + location

pos = world(art / 'SM_MillFacade.fbx', mill_origin, (mill_unit,) * 3, 0)
print('MILL bbox', pos.min(axis=0).round(0).tolist(), pos.max(axis=0).round(0).tolist())
x0 = pos[:, 0].min()
for step in range(0, 320, 20):
    slab = pos[(pos[:, 0] >= x0 + step) & (pos[:, 0] < x0 + step + 20)]
    if len(slab) == 0:
        print('SLAB x+%d empty' % step)
        continue
    print('SLAB x+%03d n=%5d y[%6.0f,%6.0f] z[%5.0f,%5.0f]' % (
        step, len(slab), slab[:, 1].min(), slab[:, 1].max(), slab[:, 2].min(), slab[:, 2].max()))
# 正面最靠前 120 厘米的顶点，在 YZ 平面上的粗略占位图，用来辨认门洞与作坊开口。
front = pos[pos[:, 0] < x0 + 120]
ys = np.linspace(front[:, 1].min(), front[:, 1].max(), 25)
zs = np.linspace(front[:, 2].min(), front[:, 2].max(), 13)
print('FRONT y range %.0f..%.0f  z range %.0f..%.0f' % (front[:, 1].min(), front[:, 1].max(), front[:, 2].min(), front[:, 2].max()))
for j in range(len(zs) - 1, 0, -1):
    row = ''
    for i in range(len(ys) - 1):
        n = np.sum((front[:, 1] >= ys[i]) & (front[:, 1] < ys[i + 1]) & (front[:, 2] >= zs[j - 1]) & (front[:, 2] < zs[j]))
        row += '#' if n > 40 else ('+' if n > 8 else '.')
    print('GRID z=%4.0f %s' % (zs[j], row))
print('GRID y0=%.0f step=%.1f' % (ys[0], ys[1] - ys[0]))
