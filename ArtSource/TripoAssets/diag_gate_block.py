"""定位 (-9,249) 处的导航障碍来源：逐个检查被烘进障碍网格的模型，并读取实际障碍格。"""
from pathlib import Path
import re
import sys
import bpy
import numpy as np
from math import sin, cos, radians

art = Path(__file__).resolve().parent
project = art.parent.parent
sys.path.insert(0, str(art)); sys.path.insert(0, str(project / 'Saved/MillWork/lib'))
sys.path.insert(0, str(art.parent / 'Mill'))
from mill_lane import ground, oak_position, oak_scale
from mill_scale import mill_origin, mill_unit, gatehouse_origin, gatehouse_scale
from bridge_layout import center as bridge_center, scale as bridge_scale, model_name as bridge_name
from mill_provision_layout import sites as provision_sites, location as provision_location
from west_river_sites import sites as western_sites
from mill_apiary_sites import sites as apiary_sites, origin as apiary_origin
from mill_trees import groups

TARGET = np.array([-9.0, 249.0])

# 实际障碍格：直接读运行时用的 MillObstacleRuns.inl。
text = (project / 'Source/Paperbound/MillObstacleRuns.inl').read_text(encoding='utf-8')
ox = int(re.search(r'OriginX=(-?\d+)', text).group(1))
oy = int(re.search(r'OriginY=(-?\d+)', text).group(1))
cell = int(re.search(r'Cell=(\d+)', text).group(1))
starts = [int(v) for v in re.search(r'RowStart\[\]\s*=\s*\{([^}]*)\}', text, re.S).group(1).replace('\n', ' ').split(',') if v.strip()]
spans = [(int(a), int(b)) for a, b in re.findall(r'\{(-?\d+),\s*(-?\d+)\}', re.search(r'Spans\[\]\[2\]\s*=\s*\{(.*)\};', text, re.S).group(1))]
def blocked(x, y):
    col = int(round((x - ox) / cell)); row = int(round((y - oy) / cell))
    if row < 0 or row >= len(starts) - 1: return None
    for i in range(starts[row], starts[row + 1]):
        if col < spans[i][0]: return False
        if col <= spans[i][1]: return True
    return False
print('GRID_CELL', cell, 'ORIGIN', ox, oy)
for y in range(214, 276, 4):
    row = ''.join('#' if blocked(x, y) else '.' for x in range(-60, 44, 4))
    print('  y=%3d %s' % (y, row))

def footprint(path, location, scale, yaw=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [100, -100, 100] * scale
    a = radians(yaw)
    pos[:, :2] = pos[:, :2] @ np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
    pos += location
    d = np.hypot(pos[:, 0] - TARGET[0], pos[:, 1] - TARGET[1])
    i = int(np.argmin(d))
    return d[i], pos[i], pos[i, 2] - ground(pos[i, 0], pos[i, 1])

items = [
    ('SM_MillFacade', art / 'SM_MillFacade.fbx', mill_origin, [mill_unit] * 3, 0),
    ('SM_GatehouseClose', art / 'Gatehouse/SM_GatehouseClose.fbx', gatehouse_origin, gatehouse_scale, -148),
    ('SM_FieldOak', art / 'HillTree/SM_FieldOak.fbx', oak_position, oak_scale, 0),
    ('SM_GateLantern', art / 'SM_GateLantern.fbx', [37, 304, -1], [.83] * 3, 168),
    ('Bridge', art / 'Bridge' / (bridge_name + '.fbx'), bridge_center, [bridge_scale] * 3, 0),
    ('SM_MillEntryFence', art / 'SM_MillEntryFence.fbx', [0, 0, 0], [1] * 3, 0),
    ('SM_YardGateRails', art / 'SM_YardGateRails.fbx', [0, 0, 0], [1] * 3, 0),
    ('SM_LaneRiverStones', art / 'SM_LaneRiverStones.fbx', [0, 0, 0], [1] * 3, 0),
]
for name, (_x, _y, yaw) in provision_sites.items():
    items.append(('provision:' + name, art.parent / 'Mill/Provisions' / ('SM_' + name + '.fbx'), provision_location(name), [1] * 3, yaw))
for _label, name, (x, y) in western_sites[:3]:
    items.append(('west:' + name, art.parent / 'Mill/WestRiver' / (name + '.fbx'), [x, y, ground(x, y)], [1] * 3, 0))
for name, (_x, _y, yaw, _rest) in apiary_sites.items():
    items.append(('apiary:' + name, art.parent / 'Mill/Apiary' / ('SM_' + name + '.fbx'), apiary_origin(name), [1] * 3, yaw))

for name, path, loc, scale, yaw in items:
    if not Path(path).exists():
        print('MISSING', name, path)
        continue
    d, p, rel = footprint(path, loc, scale, yaw)
    if d < 90:
        print('NEAR', name, 'dist %.1f' % d, 'vertex', p.round(1).tolist(), 'above_ground %.1f' % rel)

far_sites, copse_sites = groups()
for x, y, s, *rest in list(far_sites) + list(copse_sites):
    d = float(np.hypot(x - TARGET[0], y - TARGET[1]))
    if d < 160:
        print('TREE_NEAR', round(x, 1), round(y, 1), 'scale', s, 'dist %.1f' % d, 'radius %.1f' % (s * 15))
