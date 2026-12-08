"""探测门槛高度、正面墙内外表面位置与门帘范围。"""
import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
dg = bpy.context.evaluated_depsgraph_get()
trees = {n: BVHTree.FromObject(bpy.data.objects[n], dg)
         for n in ('SM_PH_Exterior', 'SM_PH_Interior')}


def hit(y_cm, z_cm, x_from_m=-0.6, x_limit=0.6):
    origin = Vector((x_from_m, -y_cm / 100.0, z_cm / 100.0))
    best = None
    for name, tree in trees.items():
        loc, norm, idx, dist = tree.ray_cast(origin, Vector((1, 0, 0)))
        if loc is not None and loc.x < x_limit and (best is None or loc.x < best[1]):
            best = (name, round(loc.x * 100, 1))
    return best


report = {}
# 门槛：沿门洞中线从下往上找第一处不被挡住的高度
sill = None
for z in range(30, 200, 1):
    if hit(0, z) is None:
        sill = z
        break
report['doorway_clear_from_z_cm'] = sill
report['doorway_center_probes'] = [{'z_cm': z, 'hit': hit(0, z)} for z in (40, 45, 50, 55, 60, 65, 70, 80, 100)]
# 正面墙外表面：门洞外侧、门帘之外
report['front_wall_probe'] = [{'y_cm': y, 'z_cm': z, 'hit': hit(y, z)} for y, z in
                              ((200, 150), (200, 250), (-200, 150), (300, 150), (450, 150))]
# 门帘范围：在 z=150 上找 x < -35 的遮挡（门帘在墙外）
curtain = []
for i in range(-220, 221, 4):
    h = hit(float(i), 150)
    if h is not None and h[0] == 'SM_PH_Exterior' and h[1] < -35:
        curtain.append(float(i))
report['curtain_y_range_cm'] = [min(curtain), max(curtain)] if curtain else None
# 门廊甲板顶面高度：在门廊上方往下打射线
origin = Vector((-1.5, 0.0, 2.0))
loc, norm, idx, dist = trees['SM_PH_Exterior'].ray_cast(origin, Vector((0, 0, -1)))
report['porch_deck_top_z_cm'] = round(loc.z * 100, 1) if loc is not None else None
with open(argv[1], 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print('PROBE_DONE')
