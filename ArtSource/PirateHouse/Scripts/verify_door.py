"""核对强盗屋门扇：铰链位置、门洞是否贯通、两扇门的开合方向。

用法：blender --background --python verify_door.py -- <PirateHouse.blend> <输出目录>
坐标约定：脚本内部 y = -UE y（建模时 flip_y），所以 UE 的 +Y 在 Blender 里是 -Y。
"""
import bpy, sys, math, json
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
blend, out_dir = argv[0], argv[1]
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene

report = {'objects': [], 'lights': []}
for ob in bpy.data.objects:
    if ob.type == 'LIGHT':
        report['lights'].append({'name': ob.name, 'type': ob.data.type,
                                 'energy': round(ob.data.energy, 2)})
    if ob.type != 'MESH':
        continue
    bbox = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(v.x for v in bbox), min(v.y for v in bbox), min(v.z for v in bbox)))
    hi = Vector((max(v.x for v in bbox), max(v.y for v in bbox), max(v.z for v in bbox)))
    report['objects'].append({
        'name': ob.name,
        'loc': [round(v, 4) for v in ob.location],
        'rot_z_deg': round(math.degrees(ob.rotation_euler.z), 3),
        'min': [round(v, 4) for v in lo],
        'max': [round(v, 4) for v in hi],
    })

door = next((ob for ob in bpy.data.objects if ob.type == 'MESH' and 'Door' in ob.name), None)
assert door is not None, '找不到门扇物体'

# 门扇网格自身（物体变换归零后）的范围，用来确认铰链在原点、门扇朝哪一侧伸出。
local = [v.co.copy() for v in door.data.vertices]
llo = Vector((min(v.x for v in local), min(v.y for v in local), min(v.z for v in local)))
lhi = Vector((max(v.x for v in local), max(v.y for v in local), max(v.z for v in local)))
report['door_mesh_local'] = {'min': [round(v, 4) for v in llo], 'max': [round(v, 4) for v in lhi]}
extends_positive_y = abs(lhi.y) > abs(llo.y)
report['door_extends_blender_y'] = '+Y' if extends_positive_y else '-Y'

mesh = door.data
# 目标摆放（UE 坐标）：左扇铰链 (X=-0.15, Y=-0.95)，右扇铰链 (X=-0.15, Y=+0.95)，Z=0.45。
HINGE_X, HINGE_Y, HINGE_Z = -0.15, 0.95, 0.45


def make_leaf(name, ue_y, base_rot_deg):
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.location = (HINGE_X, -ue_y, HINGE_Z)
    ob.rotation_euler = (0, 0, math.radians(base_rot_deg))
    return ob


# 网格朝 Blender +Y 伸出时：UE 左扇（UE Y=-0.95 -> Blender y=+0.95）要朝 -Y 伸，需转 180 度。
left_base = 180 if extends_positive_y else 0
right_base = 0 if extends_positive_y else 180
left = make_leaf('LeafLeft', -HINGE_Y, left_base)
right = make_leaf('LeafRight', HINGE_Y, right_base)
door.hide_render = True
door.hide_viewport = True


def tip(ob, angle_deg):
    """门扇自由端在给定附加转角下的世界坐标。"""
    ob.rotation_euler = (0, 0, math.radians(ob['base'] + angle_deg))
    bpy.context.view_layer.update()
    local_tip = Vector((0, 0.95 if extends_positive_y else -0.95, 0))
    return ob.matrix_world @ local_tip


left['base'] = left_base
right['base'] = right_base
for ob in (left, right):
    ob['base'] = float(ob['base'])

# 开门方向：自由端必须朝屋内（Blender +X = UE +X）。
def solve_inward(ob):
    for angle in (90, -90):
        p = tip(ob, angle)
        if p.x > HINGE_X + 0.5:
            return angle, p
    return None, None


left_angle, left_tip = solve_inward(left)
right_angle, right_tip = solve_inward(right)
report['left_leaf'] = {'ue_hinge_y': -HINGE_Y, 'base_rot_deg': left_base,
                       'open_delta_deg': left_angle,
                       'tip_open': [round(v, 3) for v in left_tip] if left_tip else None}
report['right_leaf'] = {'ue_hinge_y': HINGE_Y, 'base_rot_deg': right_base,
                        'open_delta_deg': right_angle,
                        'tip_open': [round(v, 3) for v in right_tip] if right_tip else None}


# 射线核对门洞：屋外朝屋内打射线，看是否穿过门洞、是否被门扇挡住。
def cast(y_ue, z, x_from=-3.0, ignore=()):
    origin = Vector((x_from, -y_ue, z))
    direction = Vector((1, 0, 0))
    best = None
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name in ignore or ob.hide_render:
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        hit, loc, norm, idx, hob, mat = scene.ray_cast(dg, origin, direction)
        if hit:
            return {'hit': hob.name, 'x': round(loc.x, 3)}
    return {'hit': None}


def probe(y_ue, z):
    """先关着门打一次，再把门扇隐藏后打一次。"""
    closed = cast(y_ue, z)
    hidden = []
    for ob in (left, right):
        ob.hide_render = True
        hidden.append(ob)
    opened = cast(y_ue, z)
    for ob in hidden:
        ob.hide_render = False
    return {'y': y_ue, 'z': z, 'with_leaves': closed, 'without_leaves': opened}


report['rays'] = [probe(0, 150), probe(0, 250), probe(0, 320), probe(60, 200),
                  probe(90, 250), probe(110, 250), probe(0, 400), probe(-90, 250)]

# 渲染机位
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.render.resolution_x = 900
scene.render.resolution_y = 650


def shot(tag, eye, look, fov=50, ortho=None):
    data = bpy.data.cameras.new('cam_' + tag)
    cam = bpy.data.objects.new('cam_' + tag, data)
    scene.collection.objects.link(cam)
    cam.location = eye
    d = Vector(look) - Vector(eye)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        data.type = 'ORTHO'
        data.ortho_scale = ortho
    else:
        data.angle = math.radians(fov)
    scene.camera = cam
    scene.render.filepath = out_dir + '/doorcheck_' + tag + '.png'
    bpy.ops.render.render(write_still=True)
    print('SHOT', tag)


for ob in (left, right):
    ob.rotation_euler = (0, 0, math.radians(ob['base']))
shot('top_closed', (0.6, 0, 12), (0.6, 0.001, 0), ortho=9.0)
for ob, angle in ((left, left_angle), (right, right_angle)):
    ob.rotation_euler = (0, 0, math.radians(ob['base'] + angle * 0.5))
shot('top_half', (0.6, 0, 12), (0.6, 0.001, 0), ortho=9.0)
for ob, angle in ((left, left_angle), (right, right_angle)):
    ob.rotation_euler = (0, 0, math.radians(ob['base'] + angle))
shot('top_open', (0.6, 0, 12), (0.6, 0.001, 0), ortho=9.0)
shot('front_open', (-6.5, 0.0, 2.6), (0.5, 0, 1.5), fov=42)
shot('inside_open', (3.2, 0.0, 1.9), (-0.5, 0, 1.4), fov=60)

with open(out_dir + '/doorcheck_report.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print('DOORCHECK_DONE')
