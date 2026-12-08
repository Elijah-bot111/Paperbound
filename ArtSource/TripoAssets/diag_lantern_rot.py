"""旋转后的灯臂与门房、围栏的最近距离。"""
from pathlib import Path
import sys
import bpy
import numpy as np
from math import sin, cos, radians

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import gatehouse_origin, gatehouse_scale

def world(path, location=(0, 0, 0), scale=(1, 1, 1), yaw=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [100, -100, 100] * scale
    a = radians(yaw)
    pos[:, :2] = pos[:, :2] @ np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
    return pos + location

gate = world(art / 'Gatehouse/SM_GatehouseClose.fbx', gatehouse_origin, gatehouse_scale, -148)
rails = world(art / 'SM_YardGateRails.fbx')
for yaw in (168, 224):
    lan = world(art / 'SM_GateLantern.fbx', (37, 304, -1), (.83, .83, .83), yaw)
    d_gate = min(float(np.hypot(gate[:, 0] - p[0], gate[:, 1] - p[1]).min()) for p in lan)
    d_rails = min(float(np.hypot(rails[:, 0] - p[0], rails[:, 1] - p[1]).min()) for p in lan)
    far = lan[int(np.argmax(np.hypot(lan[:, 0] - 37, lan[:, 1] - 304)))]
    print('YAW', yaw, 'arm_end', far.round(1).tolist(), 'dist_gatehouse %.1f' % d_gate, 'dist_rails %.1f' % d_rails)
