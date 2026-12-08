"""门房：贴图暖色像素在世界坐标里的分布，用来把窗光遮罩收紧到真正的窗。"""
from pathlib import Path
import sys
import bpy
import numpy as np

root = Path(r'D:/Epic/Codex-IndependentGames-20261204/Paperbound')
art = root / 'ArtSource' / 'TripoAssets'
sys.path.insert(0, str(art))
from mill_scale import gatehouse_origin, gatehouse_scale

# 1) 把主视角里门房那一块放大另存，方便看清亮斑到底是什么。
shot = bpy.data.images.load(str(root / 'Saved/Review/Concept/C1_Front.png'))
w, h = shot.size
px = np.array(shot.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
crop = px[300:820, 1200:1600]
crop = np.repeat(np.repeat(crop, 2, axis=0), 2, axis=1)
ch, cw, _ = crop.shape
out = bpy.data.images.new('crop', cw, ch, alpha=True)
out.pixels = crop[::-1].ravel().tolist()
out.filepath_raw = str(root / 'Saved/MCode/crop_gatehouse.png')
out.file_format = 'PNG'
out.save()
print('CROP saved %dx%d' % (cw, ch))

# 2) 贴图颜色统计。
tex = bpy.data.images.load(str(art / 'Gatehouse/T_Gatehouse.jpg'))
tw, th = tex.size
tp = np.array(tex.pixels[:], dtype=np.float32).reshape(th, tw, 4)[::-1]
rgb = tp[..., :3]
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
leaf = sstep(-.02, .10, G - R)
current = sstep(.12, .30, G - B) * (1 - sstep(.10, .25, B)) * (1 - leaf)
tight = sstep(.38, .55, G - B) * (1 - sstep(.06, .18, B)) * (1 - leaf)
print('ATLAS current frac>0.5 %.4f  tight frac>0.5 %.4f' % (float((current > .5).mean()), float((tight > .5).mean())))
print('ATLAS tight mean color', rgb[tight > .5].mean(axis=0).round(3).tolist() if (tight > .5).any() else None)

# 3) 用网格 UV 把贴图颜色映射回世界坐标。
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(art / 'Gatehouse/SM_GatehouseClose.fbx'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
me = obj.data
uvl = me.uv_layers.active.data
a = np.radians(-148.)
rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
centers, colors = [], []
for poly in me.polygons:
    u = np.mean([uvl[li].uv[0] for li in poly.loop_indices])
    v = np.mean([uvl[li].uv[1] for li in poly.loop_indices])
    x = int(np.clip(u * tw, 0, tw - 1)); y = int(np.clip((1 - v) * th, 0, th - 1))
    colors.append(rgb[y, x])
    c = np.array(obj.matrix_world @ poly.center) * np.array([100, -100, 100]) * np.array(gatehouse_scale)
    c[:2] = c[:2] @ rot
    centers.append(c + np.array(gatehouse_origin))
centers = np.array(centers); colors = np.array(colors)
R2, G2, B2 = colors[:, 0], colors[:, 1], colors[:, 2]
leaf2 = sstep(-.02, .10, G2 - R2)
cur2 = sstep(.12, .30, G2 - B2) * (1 - sstep(.10, .25, B2)) * (1 - leaf2)
tgt2 = sstep(.38, .55, G2 - B2) * (1 - sstep(.06, .18, B2)) * (1 - leaf2)
for name, m in (('current', cur2 > .5), ('tight', tgt2 > .5)):
    if m.any():
        print('WORLD %-8s faces=%5d bbox %s .. %s' % (name, int(m.sum()), centers[m].min(axis=0).round(0).tolist(), centers[m].max(axis=0).round(0).tolist()))
    else:
        print('WORLD %-8s no faces' % name)
print('WORLD mesh bbox', centers.min(axis=0).round(0).tolist(), centers.max(axis=0).round(0).tolist())
