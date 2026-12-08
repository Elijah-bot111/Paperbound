"""用 BVH 精确核对强盗屋门洞轮廓与门扇形状是否吻合。

用法：blender --background --python verify_opening.py -- <PirateHouse.blend> <报告.json>
坐标约定：脚本内部 y = -UE y；BVH 用米，扫描参数用厘米。
"""
import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

trees = {n: BVHTree.FromObject(bpy.data.objects[n], dg)
         for n in ('SM_PH_Exterior', 'SM_PH_Interior', 'SM_PH_Door')}
report = {}


def wall_hit(y_cm, z_cm, x_from_m=-0.6):
    """从门前朝屋内打射线，返回挡住它的物体与位置（米）；穿过去则为 None。"""
    origin = Vector((x_from_m, -y_cm / 100.0, z_cm / 100.0))
    direction = Vector((1, 0, 0))
    best = None
    for name in ('SM_PH_Exterior', 'SM_PH_Interior'):
        loc, norm, idx, dist = trees[name].ray_cast(origin, direction)
        # 只有正面墙一带（x < 0.6 米）的遮挡才算挡住门洞；屋内后墙和红幕不算。
        if loc is not None and loc.x < 0.6 and (best is None or loc.x < best[1]):
            best = (name, round(loc.x, 3))
    return {'object': best[0], 'x_m': best[1]} if best else None


# 门洞在各个高度上的左右边界
edges = []
for z in (60, 100, 150, 200, 235, 250, 265, 280, 300, 320, 330, 340, 360):
    blocked_y = []
    for i in range(-160, 161, 2):
        y = float(i)
        if wall_hit(y, z) is not None:
            blocked_y.append(y)
    left = max([y for y in blocked_y if y < 0], default=None)
    right = min([y for y in blocked_y if y > 0], default=None)
    edges.append({'z_cm': z, 'blocked_from_ue_y_left': left, 'blocked_from_ue_y_right': right})
report['opening_edges'] = edges

# 门洞顶缘：沿 UE Y 扫描，取还能穿过门洞的最高高度
tops = []
for i in range(-19, 20):
    y = i * 5.0
    top = None
    for z in range(380, 40, -2):
        if wall_hit(y, z) is None:
            top = z
            break
    tops.append({'ue_y_cm': round(y, 1), 'opening_top_cm': top})
report['opening_top'] = tops

# 门扇顶缘：右扇铰链在 UE Y=+95，门扇朝 UE Y=0 伸出；网格自身在原点，局部 y 从 0 到 -0.95
def leaf_top_at(ue_y_cm):
    y_local_m = (ue_y_cm - 95.0) / 100.0
    origin = Vector((0.0, y_local_m, 3.2))
    loc, norm, idx, dist = trees['SM_PH_Door'].ray_cast(origin, Vector((0, 0, -1)))
    if loc is None:
        return None
    return round(45.0 + loc.z * 100.0, 1)


compare = []
for i in range(0, 20):
    y = i * 5.0
    opening = next((t['opening_top_cm'] for t in tops if abs(t['ue_y_cm'] - y) < .1), None)
    leaf = leaf_top_at(y)
    if opening is not None and leaf is not None:
        compare.append({'ue_y_cm': y, 'opening_top_cm': opening, 'leaf_top_cm': leaf,
                        'gap_cm': round(opening - leaf, 1)})
report['compare'] = compare

# 门扇厚度方向的位置：门扇应落在墙厚中线 X=-15 附近
door = bpy.data.objects['SM_PH_Door']
report['leaf_bounds_local_cm'] = {
    'min': [round(min(v.co[i] for v in door.data.vertices) * 100, 1) for i in range(3)],
    'max': [round(max(v.co[i] for v in door.data.vertices) * 100, 1) for i in range(3)],
}
# 正面墙的外表面与内表面位置（沿门洞两侧各取一点）
report['wall_probe'] = [wall_hit(120, 150), wall_hit(120, 250), wall_hit(-120, 150)]

with open(argv[1], 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print('OPENING_DONE')
