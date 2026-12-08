"""门房窗内腔：按世界面积加权聚类最亮黄色面，输出局部坐标与世界坐标。"""
from pathlib import Path
import sys
import bpy
import numpy as np

art = Path(__file__).resolve().parent
sys.path.insert(0, str(art))
from mill_scale import gatehouse_origin, gatehouse_scale

tex = bpy.data.images.load(str(art / 'Gatehouse/T_Gatehouse.jpg'))
tw, th = tex.size
tp = np.array(tex.pixels[:], dtype=np.float32).reshape(th, tw, 4)[::-1]
rgb = tp[..., :3]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art / 'Gatehouse/SM_GatehouseClose.fbx'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
me = obj.data
uvl = me.uv_layers.active.data
a = np.radians(-148.)
rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
scale = np.array(gatehouse_scale)
local, centers, colors, areas = [], [], [], []
for poly in me.polygons:
    u = np.mean([uvl[li].uv[0] for li in poly.loop_indices])
    v = np.mean([uvl[li].uv[1] for li in poly.loop_indices])
    x = int(np.clip(u * tw, 0, tw - 1)); y = int(np.clip((1 - v) * th, 0, th - 1))
    colors.append(rgb[y, x])
    p = np.array(obj.matrix_world @ poly.center)
    local.append(p)
    c = p * np.array([100, -100, 100]) * scale
    c[:2] = c[:2] @ rot
    centers.append(c + np.array(gatehouse_origin))
    areas.append(poly.area * 10000 * scale[0] * scale[1])
local = np.array(local); centers = np.array(centers); colors = np.array(colors); areas = np.array(areas)
print('LOCAL bbox', local.min(axis=0).round(1).tolist(), local.max(axis=0).round(1).tolist())
R, G, B = colors[:, 0], colors[:, 1], colors[:, 2]
mask = (R > .70) & (G > .45) & (B < .25) & ((R - B) > .45)
print('CAND faces=%d worldarea=%.0f' % (int(mask.sum()), float(areas[mask].sum())))
cells = {}
for c, ar, col in zip(centers[mask], areas[mask], colors[mask]):
    cells.setdefault(tuple((c // 50).astype(int)), []).append((c, ar, col))
top = sorted(cells.items(), key=lambda kv: -sum(x[1] for x in kv[1]))[:8]
for key, items in top:
    pts = np.array([x[0] for x in items]); ar = sum(x[1] for x in items)
    col = np.array([x[2] for x in items]).mean(axis=0)
    print('CELL area=%7.0f n=%4d center=%s bbox=%s .. %s color=%s' % (
        ar, len(items), pts.mean(axis=0).round(0).tolist(), pts.min(axis=0).round(0).tolist(),
        pts.max(axis=0).round(0).tolist(), col.round(2).tolist()))
