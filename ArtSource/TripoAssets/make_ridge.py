"""重新生成远山网格（世界坐标，演员留在原点）。

旧版把近端压成 z=-150 的平板、东端网格直接截断，在 B13 里读成一块硬边蓝灰板；
坡上林带的 Z 又是按未平移的 X 算的，actor 平移 +2400 之后树就悬空了。
新版：椭圆轮廓，四边都平滑沉到云海之下；山体用多座圆丘叠加，轮廓有起伏。
林带高度直接调用同一个 surface()，两边不再有平移错位。
"""
from pathlib import Path
import math
root = Path(__file__).resolve().parent

X0, X1 = 4200., 9800.
Y0, Y1 = -7000., 7000.
NX, NY = 95, 129
CX, CY = 7000., 0.
RX, RY = 2800., 7000.
BASE = -620.
RIM = 0.35

PEAKS = (
    (5200., -2300., 430., 900., 1500.),
    (5600.,  1900., 470., 1000., 1700.),
    (6400.,  -400., 560., 1100., 1800.),
    (7300., -3200., 520., 1200., 1700.),
    (7500.,  2800., 600., 1300., 1900.),
    (8600.,   300., 650., 1300., 2100.),
    (6100., -4800., 380., 1000., 1400.),
    (6300.,  4900., 400., 1000., 1500.),
)

def smooth(t):
    t = max(0., min(1., t)); return t*t*(3.-2.*t)

def hills(x, y):
    h = 0.
    for px, py, amp, sx, sy in PEAKS:
        h += amp*math.exp(-(((x-px)/sx)**2 + ((y-py)/sy)**2))
    h += 60.*math.sin(y/430.+x/900.) + 38.*math.cos(y/190.-x/520.)
    return h

def edge(x, y):
    u = (x-CX)/RX; v = (y-CY)/RY
    return smooth((1.-math.hypot(u, v))/RIM)

def surface(x, y):
    return BASE + (hills(x, y) - BASE)*edge(x, y)

if __name__ == '__main__':
    import bpy
    v = []; f = []; uv = []
    for i in range(NX):
        x = X0 + i*(X1-X0)/(NX-1)
        for j in range(NY):
            y = Y0 + j*(Y1-Y0)/(NY-1)
            v.append((x/100, -y/100, surface(x, y)/100))
    # 索引从远到近排列：半透明材质不写深度，所有机位都朝 +X 看，远处的山先画，近处的山后画。
    for i in range(NX-1, 0, -1):
        for j in range(1, NY):
            a = i*NY + j
            f.append((a, a-NY, a-NY-1, a-1)); uv.append([(1,1),(0,1),(0,0),(1,0)])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = bpy.data.meshes.new('SM_PastureRidges'); m.from_pydata(v, [], f); m.update(); uvl = m.uv_layers.new()
    for poly, coords in zip(m.polygons, uv):
        poly.use_smooth = True
        for k, q in zip(poly.loop_indices, coords): uvl.data[k].uv = q
    o = bpy.data.objects.new(m.name, m); bpy.context.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=str(root/'SM_PastureRidges.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE', add_leaf_bones=False)
    zs = [q[2]*100 for q in v]
    print('RIDGE_REBUILT verts', len(v), 'faces', len(f), 'z', round(min(zs)), round(max(zs)), flush=True)
