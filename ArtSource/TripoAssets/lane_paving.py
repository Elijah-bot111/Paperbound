"""沿每条步道铺真实石板：路心密、路边疏，石面略高出泥土，裙边下沉不留缝。单位厘米。

石板的随机色差写在 UV.x 里，材质据此逐块变色，不必为几千块石头准备专属贴图。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import numpy as np

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
sys.path.insert(0, str(art.parents[1] / 'Saved/MillWork/lib'))
from mill_lane import ground, sample_lanes, island_radius, building_margin, creek_profile

rng = random.Random(20311)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts = []
faces = []
tones = []
rims = []
CELL = 46.0


def blocked(x, y):
    if island_radius(x, y) > .972:
        return True
    if building_margin(x, y) < 2:
        return True
    creek, width, _ = creek_profile(x)
    if abs(y - creek) < width * .96 and abs(x - 610.) > 46.:
        return True
    # 拱桥桥面自带铺石，桥上不再叠石板。
    if abs(x - 610.) < 84. and abs(y + 514.177) < 192.:
        return True
    return False


def slab(x, y, radius, squash, rot, tone):
    # 扁平石块嵌在土里：顶面微拱，边缘倒角后贴地，裙边埋入土中不留缝。
    n = rng.randint(13, 17)
    # 大的石板垫得更高：相邻两块叠压时高的一方压住低的一方，不会闪烁。
    lift = 1.6 + max(0., (radius - 19.5)) / 6. * 1.0 + rng.uniform(0., .3)
    ring = []
    for j in range(n):
        a = rot + math.tau * (j + rng.uniform(-.28, .28)) / n
        rr = radius * rng.uniform(.80, 1.10)
        ring.append((x + math.cos(a) * rr, y + math.sin(a) * rr * squash))
    start = len(verts)
    for px, py in ring:  # 顶面外缘
        verts.append((px / 100, -py / 100, (ground(px, py) + lift - .4) / 100))
    for px, py in ring:  # 顶面中圈：顶面拱成缓坡，边缘才有圆润的转折
        qx = x + (px - x) * .55
        qy = y + (py - y) * .55
        verts.append((qx / 100, -qy / 100, (ground(qx, qy) + lift + .35) / 100))
    for px, py in ring:  # 倒角
        qx = x + (px - x) * 1.045
        qy = y + (py - y) * 1.045
        verts.append((qx / 100, -qy / 100, (ground(qx, qy) + lift - 1.4) / 100))
    for px, py in ring:  # 裙边埋进土里
        qx = x + (px - x) * 1.07
        qy = y + (py - y) * 1.07
        verts.append((qx / 100, -qy / 100, (ground(qx, qy) - 8.) / 100))
    centre = len(verts)
    verts.append((x / 100, -y / 100, (ground(x, y) + lift + .5) / 100))
    # UV.y 记下离石心的远近：材质据此把边缘和缝压暗，顶面不再是整片平光。
    for j in range(n):
        k = (j + 1) % n
        faces.append((centre, start + n + k, start + n + j)); tones.append(tone); rims.append((0., .5, .5))
        faces.append((start + n + j, start + n + k, start + k, start + j)); tones.append(tone); rims.append((.5, .5, 1., 1.))
        faces.append((start + j, start + k, start + 2 * n + k, start + 2 * n + j)); tones.append(tone); rims.append((1., 1., 1.6, 1.6))
        faces.append((start + 2 * n + j, start + 2 * n + k, start + 3 * n + k, start + 3 * n + j)); tones.append(tone); rims.append((1.6, 1.6, 2., 2.))


count = 0
for lane in sample_lanes(10.):
    xs, ys, ws = lane[:, 0], lane[:, 1], lane[:, 2]
    arc = np.r_[0., np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
    for k in range(int(arc[-1] // CELL) + 1):
        sc = (k + .5) * CELL
        i = int(np.clip(np.searchsorted(arc, sc) - 1, 0, len(xs) - 2))
        span = max(arc[i + 1] - arc[i], 1e-6)
        t = min(1., max(0., (sc - arc[i]) / span))
        cx = xs[i] + (xs[i + 1] - xs[i]) * t
        cy = ys[i] + (ys[i + 1] - ys[i]) * t
        half = ws[i] + (ws[i + 1] - ws[i]) * t
        tx, ty = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        norm = math.hypot(tx, ty) or 1.
        tx, ty = tx / norm, ty / norm
        nx, ny = -ty, tx
        # 横向按半格错位排布，相邻两排的石板互相嵌进对方空当里。
        for m in range(-6, 7):
            if (m + k) % 2:
                continue
            off = m * CELL * .5 + rng.uniform(-5, 5)
            edge = abs(off) / max(half, 1.)
            if edge > 1.05:
                continue
            # 路心密、路边疏：石板零散嵌在土里，而不是满铺的拼花。
            density = 1. if edge < .58 else max(0., 1. - (edge - .58) / .55)
            if rng.random() > density * .97:
                continue
            along = rng.uniform(-4, 4)
            px = cx + tx * along + nx * off
            py = cy + ty * along + ny * off
            if blocked(px, py):
                continue
            # 参考图里石板几乎首尾相接，只在缝里露出泥土；路边逐渐变小变疏。
            radius = rng.uniform(19.5, 25.5) * (1. - .22 * min(1., edge))
            slab(px, py, radius, rng.uniform(.72, 1.), rng.uniform(0, math.tau), rng.random())
            count += 1

mesh = bpy.data.meshes.new('SM_LanePaving')
mesh.from_pydata(verts, [], faces)
mesh.update()
uv = mesh.uv_layers.new(name='Pigment')
for poly, tone, rim in zip(mesh.polygons, tones, rims):
    for j, loop in enumerate(poly.loop_indices):
        uv.data[loop].uv = (tone, rim[j])
for poly in mesh.polygons:
    poly.use_smooth = True
ob = bpy.data.objects.new(mesh.name, mesh)
bpy.context.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=str(art / 'SM_LanePaving.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                          colors_type='SRGB', mesh_smooth_type='FACE', add_leaf_bones=False)
print('LANE_PAVING_READY', count, 'slabs', len(faces), 'faces')
