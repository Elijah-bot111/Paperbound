import bpy, sys, json, os
from mathutils import Vector

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

bpy.ops.wm.open_mainfile(filepath=cfg['blend'])
arm = bpy.data.objects[cfg['arm']]
body = bpy.data.objects[cfg['body']]
P = cfg['prefix']

def wb(n):
    pb = arm.pose.bones[P + n]
    return [round(v, 4) for v in pb.matrix.to_translation()]

def rot(n):
    pb = arm.pose.bones[P + n]
    return [round(v, 4) for v in pb.matrix.to_3x3().row[0]] + [round(v, 4) for v in pb.matrix.to_3x3().row[1]]

names = ['c_spine_01.x','c_spine_02.x','c_spine_03.x','c_neck.x','c_head.x','c_root.x','c_root_master.x',
         'c_shoulder.l','c_shoulder.r',
         'c_arm_fk.l','arm_fk.l','c_forearm_fk.l','forearm_fk.l','c_hand_fk.l','hand_fk.l',
         'c_arm_ik.l','arm_ik.l','c_forearm_ik.l','forearm_ik.l','c_hand_ik.l','hand_ik.l',
         'arm.l','forearm.l','hand.l',
         'c_thigh_fk.l','thigh_fk.l','c_leg_fk.l','leg_fk.l','c_foot_fk.l','foot_fk.l',
         'c_thigh_ik.l','thigh_ik.l','c_leg_ik.l','leg_ik.l','c_foot_ik.l','foot_ik.l',
         'thigh.l','leg.l','foot.l',
         'arm_stretch.l','forearm_stretch.l','thigh_stretch.l','leg_stretch.l','thigh_twist.l','leg_twist.l',
         'arm_twist.l','c_stretch_arm.l','c_stretch_leg.l','foot_pole.l','shoulder_pole.l',
         'c_foot_ik.l','c_hand_ik.l']
print('=== WORLD (rest) ===')
for n in names:
    if (P + n) in arm.pose.bones:
        print('W', n, wb(n))
    else:
        print('W', n, 'MISSING')

print('=== CONSTRAINT NAMES + influence drivers ===')
for pb in arm.pose.bones:
    if not pb.constraints:
        continue
    if not any(k in pb.name for k in ('fk', 'ik', 'arm', 'leg', 'hand', 'foot', 'spine', 'neck', 'head', 'shoulder', 'stretch', 'twist', 'pole', 'root')):
        continue
    for c in pb.constraints:
        print('C', pb.name, '|', c.name, '|', c.type, '|', getattr(c, 'subtarget', ''), '| inf=', round(c.influence, 3),
              '| mix=', getattr(c, 'mix_mode', ''), '| ts=', getattr(c, 'target_space', ''), '| os=', getattr(c, 'owner_space', ''))

print('=== DRIVERS on armature (all) ===')
for f in arm.animation_data.drivers:
    if any(k in f.data_path for k in ('ik', 'IK', 'fk', 'FK')):
        vs = []
        for v in f.driver.variables:
            t = v.targets[0]
            vs.append('%s=%s' % (v.name, t.data_path))
        print('D', f.data_path, '|', f.driver.expression, '|', ';'.join(vs))

print('=== BONE PROPS on ik controls ===')
for pb in arm.pose.bones:
    if pb.name.endswith(('c_hand_ik.l', 'c_hand_ik.r', 'c_foot_ik.l', 'c_foot_ik.r', 'c_arm_ik.l', 'c_thigh_ik.l')):
        print('P', pb.name, {k: pb[k] for k in pb.keys() if k != '_RNA_UI'})
        print('   constraint names:', [(c.name, c.type, round(c.influence, 3)) for c in pb.constraints])

# 实验：切 FK 并旋转上臂 FK 控制
print('=== EXPERIMENT: FK switch ===')
for side in ('l', 'r'):
    arm.pose.bones[P + 'c_hand_ik.' + side]['ik_fk_switch'] = 1.0
    arm.pose.bones[P + 'c_foot_ik.' + side]['ik_fk_switch'] = 1.0
bpy.context.view_layer.update()
for n in ('hand.l', 'hand.r', 'foot.l', 'foot.r', 'arm.l', 'thigh.l'):
    print('FK_ON', n, wb(n))

import math
from mathutils import Euler
pb = arm.pose.bones[P + 'c_arm_fk.l']
pb.rotation_mode = 'QUATERNION'
pb.rotation_quaternion = Euler((0.0, math.radians(-70.0), 0.0), 'XYZ').to_quaternion()
bpy.context.view_layer.update()
for n in ('c_arm_fk.l', 'arm.l', 'forearm.l', 'hand.l', 'arm_stretch.l', 'forearm_stretch.l'):
    print('AFTER_ROT', n, wb(n))
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
me = ev.to_mesh()
zs = [(body.matrix_world @ v.co).z for v in me.vertices]
xs = [(body.matrix_world @ v.co).x for v in me.vertices]
print('MESH_Z', round(min(zs), 4), round(max(zs), 4), 'MESH_X', round(min(xs), 4), round(max(xs), 4))
ev.to_mesh_clear()
print('PROBE4_DONE')
