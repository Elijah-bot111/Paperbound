"""定位叶片扫掠圆内、位于叶片平面之前的磨坊几何体，并统计石头资产的世界分布。"""
from pathlib import Path
import sys
import bpy
import numpy as np

art = Path(__file__).resolve().parent
project = art.parent.parent
sys.path.insert(0, str(art))
sys.path.insert(0, str(project / 'Saved/MillWork/lib'))
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from mill_scale import mill_origin, mill_unit, sail_origin, sail_scale

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    mesh = obj.data
    pos = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices])
    return mesh, pos

mesh, raw = load(art / 'SM_MillFacade.fbx')
world = raw * [100, -100, 100] * mill_unit + np.array(mill_origin)
hub = np.array(sail_origin)
R = 176 * sail_scale[1]
X0 = float(hub[0])
r = np.hypot(world[:, 1] - hub[1], world[:, 2] - hub[2])
front = (world[:, 0] < X0 - 12) & (r <= R + 6)
print('FRONT_VERTS', int(front.sum()), 'of', len(world))

# 还原到 Tripo 原始模型坐标（米），便于辨认是磨坊的哪个部件。
m = (world - np.array(mill_origin)) / mill_unit * [0.01, -0.01, 0.01]
ox = (m[:, 0] + 1.17) / 1.34 - 1.17
oy = (m[:, 1] + 0.18) / 1.52 - 0.18
oz = np.where(m[:, 2] <= 2.23, m[:, 2] / 2.23, 1.0 + (m[:, 2] - 2.23) / 0.90)
orig = np.stack([ox, oy, oz], axis=1)

n = len(world)
rows = np.array([e.vertices[0] for e in mesh.edges])
cols = np.array([e.vertices[1] for e in mesh.edges])
graph = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
ncomp, labels = connected_components(graph, directed=False)
print('LOOSE_PARTS', ncomp)
order = np.argsort(labels, kind='stable')
sorted_labels = labels[order]
bounds = np.flatnonzero(np.diff(np.r_[-1, sorted_labels, ncomp]))
counts = np.diff(bounds)
parts = []
for k in range(ncomp):
    idx = order[bounds[k]:bounds[k] + counts[k]]
    w = world[idx]
    o = orig[idx]
    parts.append((k, len(idx), w.min(axis=0), w.max(axis=0), o.min(axis=0), o.max(axis=0), int(front[idx].sum())))
parts.sort(key=lambda p: -p[6])
for k, cnt, wmin, wmax, omin, omax, nf in parts[:12]:
    print('PART', k, 'verts', cnt, 'front', nf,
          'world', wmin.round(0).tolist(), wmax.round(0).tolist(),
          'tripo_m', omin.round(2).tolist(), omax.round(2).tolist())
if front.any():
    f = world[front]
    print('FRONT_WORLD_BBOX', f.min(axis=0).round(1).tolist(), f.max(axis=0).round(1).tolist())
    print('FRONT_TRIPO_BBOX', orig[front].min(axis=0).round(3).tolist(), orig[front].max(axis=0).round(3).tolist())
    for z0 in range(380, 520, 20):
        band = f[(f[:, 2] >= z0) & (f[:, 2] < z0 + 20)]
        if len(band):
            print('  z', z0, z0 + 20, 'n', len(band), 'x', band[:, 0].min().round(0), band[:, 0].max().round(0),
                  'y', band[:, 1].min().round(0), band[:, 1].max().round(0))
    print('R_BINS_MIN_X')
    for r0 in range(0, 280, 20):
        band = f[(r[front] >= r0) & (r[front] < r0 + 20)]
        if len(band):
            print('  r', r0, r0 + 20, 'minX', band[:, 0].min().round(1), 'n', len(band))

# 三视图：侧视 XZ / 正视 YZ / 俯视 XY
scale = 1.6
def panel(points, xr, yr, draw_extra):
    w = int((xr[1] - xr[0]) * scale) + 40
    h = int((yr[1] - yr[0]) * scale) + 40
    img = Image.new('RGB', (w, h), (18, 20, 26))
    pen = ImageDraw.Draw(img)
    for x, y in points:
        px = 20 + (x - xr[0]) * scale
        py = h - 20 - (y - yr[0]) * scale
        pen.point((px, py), fill=(120, 130, 150))
    draw_extra(pen, img, w, h)
    return img

def to_px(x, y, xr, yr, h):
    return (20 + (x - xr[0]) * scale, h - 20 - (y - yr[0]) * scale)

front_pts = [(float(w[0]), float(w[2])) for w in world[front]]
def side_extra(pen, img, w, h):
    for z in (hub[2] - R, hub[2] + R):
        pen.line([to_px(2000, z, (2000, 2450), (150, 800), h), to_px(2450, z, (2000, 2450), (150, 800), h)], fill=(60, 160, 90))
    pen.line([to_px(X0, 150, (2000, 2450), (150, 800), h), to_px(X0, 800, (2000, 2450), (150, 800), h)], fill=(230, 200, 60))
    pen.line([to_px(X0 - 12, 150, (2000, 2450), (150, 800), h), to_px(X0 - 12, 800, (2000, 2450), (150, 800), h)], fill=(230, 120, 60))
    for x, z in front_pts:
        pen.point(to_px(x, z, (2000, 2450), (150, 800), h), fill=(240, 70, 70))

side = panel([(float(w[0]), float(w[2])) for w in world], (2000, 2450), (150, 800), side_extra)
front_yz = [(float(w[1]), float(w[2])) for w in world[front]]
def front_extra(pen, img, w, h):
    cx, cy = to_px(hub[1], hub[2], (-420, 220), (150, 800), h)
    rr = R * scale
    pen.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(230, 200, 60))
    for y, z in front_yz:
        pen.point(to_px(y, z, (-420, 220), (150, 800), h), fill=(240, 70, 70))
frontv = panel(front_yz, (-420, 220), (150, 800), front_extra)
top_xy = [(float(w[0]), float(w[1])) for w in world[front]]
def top_extra(pen, img, w, h):
    pen.line([to_px(X0, -420, (2000, 2450), (-420, 220), h), to_px(X0, 220, (2000, 2450), (-420, 220), h)], fill=(230, 200, 60))
    for x, y in top_xy:
        pen.point(to_px(x, y, (2000, 2450), (-420, 220), h), fill=(240, 70, 70))
topv = panel(top_xy, (2000, 2450), (-420, 220), top_extra)
canvas = Image.new('RGB', (side.width + frontv.width + topv.width, max(side.height, frontv.height, topv.height)), (10, 10, 12))
canvas.paste(side, (0, 0))
canvas.paste(frontv, (side.width, 0))
canvas.paste(topv, (side.width + frontv.width, 0))
out = project / 'Saved/MCode/diag_sails.png'
out.parent.mkdir(parents=True, exist_ok=True)
canvas.save(out)
print('DIAG_IMAGE', out, canvas.size)

# 石头资产的世界包围盒（关卡里 RiverStones / StreamPebbles 以单位变换放置）。
for name in ('SM_LaneRiverStones', 'SM_StreamPebbles', 'SM_StreamRiffleGravel'):
    path = art / (name + '.fbx')
    if not path.exists():
        print('STONE_MISSING', name)
        continue
    _mesh, p = load(path)
    w = p * [100, -100, 100]
    print('STONE', name, 'verts', len(w), 'min', w.min(axis=0).round(0).tolist(), 'max', w.max(axis=0).round(0).tolist())
