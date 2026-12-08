"""为提灯灯柱找路外位置：候选点离围栏、门房、现有灯柱的距离，以及是否落在路宽内。"""
from pathlib import Path
import sys
import bpy
import numpy as np
from math import sin, cos, radians

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_lane import ground, grass_clearance
from mill_scale import gatehouse_origin, gatehouse_scale

def world(path, location=(0, 0, 0), scale=(1, 1, 1), yaw=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [100, -100, 100] * scale
    a = radians(yaw)
    pos[:, :2] = pos[:, :2] @ np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
    return pos + location

fences = {
    'MillEntryFence': world(art / 'SM_MillEntryFence.fbx'),
    'YardGateRails': world(art / 'SM_YardGateRails.fbx'),
    'Gatehouse': world(art / 'Gatehouse/SM_GatehouseClose.fbx', gatehouse_origin, gatehouse_scale, -148),
    'Lantern': world(art / 'SM_GateLantern.fbx', (37, 304, -1), (.83, .83, .83), 168),
}
for name, pos in fences.items():
    print('MESH', name, 'verts', len(pos), 'bbox', pos.min(axis=0).round(0).tolist(), pos.max(axis=0).round(0).tolist())
print('LANTERN_ARM_END', fences['Lantern'][np.argmin(np.hypot(fences['Lantern'][:, 0] - 19.2, fences['Lantern'][:, 1] - 264.4))].round(1).tolist())

for cx, cy in ((37, 304), (57, 300), (67, 304), (72, 300), (72, 304), (62, 296), (80, 296)):
    line = 'CANDIDATE (%d,%d) lane_clearance %.1f' % (cx, cy, grass_clearance(cx, cy))
    for name in ('MillEntryFence', 'YardGateRails', 'Gatehouse'):
        d = np.hypot(fences[name][:, 0] - cx, fences[name][:, 1] - cy).min()
        line += '  %s %.0f' % (name, d)
    arm_end = (cx - 17.8, cy - 39.6)
    line += '  灯臂末端(%.0f,%.0f)' % arm_end
    print(line)
