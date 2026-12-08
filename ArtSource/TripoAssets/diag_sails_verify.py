"""复核新叶片摆位：叶片扫掠体与磨坊本体的间隙；风轴是否套住磨坊轴头并伸进帽顶。"""
from pathlib import Path
import sys
import bpy
import numpy as np
from math import sin, cos, radians

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import mill_origin, mill_unit, sail_origin, sail_scale, sail_tilt
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art / 'SM_MillFacade.fbx'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mesh = obj.data
mesh.calc_loop_triangles()
pos = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [100, -100, 100] * mill_unit + np.array(mill_origin)
tri = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
bvh = BVHTree.FromPolygons(pos.tolist(), tri.tolist(), all_triangles=True)

sx, sy, sz = sail_scale
hub = np.array(sail_origin)
p = radians(-sail_tilt)
def world(local):
    x = local[:, 0] * sx; y = local[:, 1] * sy; z = local[:, 2] * sz
    return np.stack([x * cos(p) - z * sin(p) + hub[0], y + hub[1], x * sin(p) + z * cos(p) + hub[2]], axis=1)

# 叶片按 make_sails.py 的轮廓密集取样（布面在顶点之间，网格顶点会高估间隙）。
base = []
for r in np.arange(16.0, 177.0, 4.0):
    tmax = 47.0 if r >= 40.0 else 0.0
    for t in np.arange(0.0, tmax + 0.1, 8.0):
        for x in (-6.0, 0.0, 6.0):
            base.append((x, r, t))
base = np.array(base)
samples = []
for ph in np.radians(np.arange(0.0, 360.0, 3.0)):
    c, s = cos(ph), sin(ph)
    samples.append(world(np.stack([base[:, 0], base[:, 1] * c - base[:, 2] * s, base[:, 1] * s + base[:, 2] * c], axis=1)))
samples = np.concatenate(samples)
best = 1e9; where = None
for i in range(0, len(samples), 2):
    hit = bvh.find_nearest(tuple(float(v) for v in samples[i]))
    if hit[3] is not None and hit[3] < best:
        best = hit[3]; where = samples[i].round(1).tolist()
print('BLADE_CLEARANCE', round(best, 1), where)

# 风轴：直接读重建后的网格，取轴线上的顶点推出半径随长度的变化。
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art.parent / 'Mill/Meshes/Sails.fbx'))
sails = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
local = np.array([tuple(sails.matrix_world @ v.co) for v in sails.data.vertices]) * [100, -100, 100]
shaft = local[local[:, 0] > 14.5]
radial = np.hypot(shaft[:, 1], shaft[:, 2])
print('SHAFT_LOCAL_X', shaft[:, 0].min().round(1), shaft[:, 0].max().round(1), 'RADIUS_LOCAL', radial.min().round(2), radial.max().round(2))
sw = world(shaft)
print('SHAFT_WORLD_X', sw[:, 0].min().round(1), sw[:, 0].max().round(1), 'AXIS_YZ', hub[1].round(1), hub[2].round(1))

# 磨坊轴头：轴线 26 厘米内、帽顶立面之前的顶点，逐个核对是否落在风轴半径之内。
axis_y, axis_z = hub[1], hub[2]
mill_r = np.hypot(pos[:, 1] - axis_y, pos[:, 2] - axis_z)
axle = pos[(mill_r < 26) & (pos[:, 0] < 2262)]
def shaft_radius_at(x_world):
    xl = (x_world - hub[0]) / sx
    t = np.clip((xl - 14.0) / (160.0 - 14.0), 0, 1)
    return (11.0 + (8.0 - 11.0) * t) * sy
if len(axle):
    r_axle = np.hypot(axle[:, 1] - axis_y, axle[:, 2] - axis_z)
    cover = shaft_radius_at(axle[:, 0]) - r_axle
    print('AXLE_VERTS', len(axle), 'X_RANGE', axle[:, 0].min().round(1), axle[:, 0].max().round(1),
          'AXLE_RADIUS_MAX', r_axle.max().round(1), 'MIN_COVER_MARGIN', cover.min().round(1))
    worst = np.argsort(cover)[:5]
    for i in worst:
        print('  axle', axle[i].round(1).tolist(), 'r', r_axle[i].round(1), 'shaft_r', shaft_radius_at(axle[i, 0]).round(1))
for dz in (-18.0, 18.0):
    hit = bvh.ray_cast((-6000.0, float(axis_y), float(axis_z + dz)), (1.0, 0.0, 0.0))
    print('CAP_FACE_X_AT_Z', round(axis_z + dz, 1), '->', None if hit[0] is None else round(float(hit[0][0]), 1))
