import bpy, sys, json, os, math
from mathutils import Vector, Euler, Matrix

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))
P = cfg['prefix']

bpy.ops.wm.open_mainfile(filepath=cfg['blend'])
arm = bpy.data.objects[cfg['arm']]
body = bpy.data.objects[cfg['body']]

print('=== FK/IK BONE TREE ===')
for b in arm.data.bones:
    if any(k in b.name for k in ('_fk.', '_ik.', 'fk_scale_fix', 'c_shoulder', 'c_thigh_b', 'stretch', 'twist', 'pole', 'c_hand_ik', 'c_foot_ik', 'c_arm_ik', 'c_thigh_ik', 'c_ikfk')):
        print('T', b.name, '<-', b.parent.name if b.parent else None,
              'head=', [round(v,4) for v in b.head_local], 'tail=', [round(v,4) for v in b.tail_local])

print('=== CONSTRAINT NAMES (key bones) ===')
key = [P+n for n in ('c_arm_fk.l','arm_fk.l','c_forearm_fk.l','forearm_fk.l','c_hand_fk.l','hand_fk.l',
                     'arm.l','forearm.l','hand.l','arm_twist.l','arm_stretch.l','c_stretch_arm.l',
                     'c_thigh_fk.l','thigh_fk.l','c_leg_fk.l','leg_fk.l','c_foot_fk.l','foot_fk.l',
                     'thigh.l','leg.l','foot.l','leg_twist.l','leg_stretch.l','thigh_stretch.l','thigh_twist.l',
                     'c_stretch_leg.l','c_hand_ik.l','c_foot_ik.l','c_arm_ik.l','c_thigh_ik.l',
                     'c_arms_pole.l','c_leg_pole.l','foot_pole.l','shoulder_pole.l',
                     'c_spine_01.x','c_spine_02.x','c_spine_03.x','c_neck.x','c_head.x','c_root.x',
                     'root.x','spine_01.x','neck.x','head.x','shoulder.l')]
for n in key:
    pb = arm.pose.bones.get(n)
    if pb is None:
        print('C', n, 'MISSING'); continue
    if pb.constraints:
        for c in pb.constraints:
            print('C', n, '|', c.name, '|', c.type, '|', getattr(c,'subtarget',''), '| inf=', round(c.influence,3),
                  '| mix=', getattr(c,'mix_mode',''), '| ts=', getattr(c,'target_space',''), '| os=', getattr(c,'owner_space',''),
                  '| mute=', c.mute, '| chain=', getattr(c,'chain_count',''))
    else:
        print('C', n, '| (no constraints)')

print('=== VERTEX GROUP WEIGHT TOTALS ===')
tot = {}
for v in body.data.vertices:
    for ge in v.groups:
        nm = body.vertex_groups[ge.group].name
        tot[nm] = tot.get(nm, 0.0) + ge.weight
for k in sorted(tot, key=lambda x: -tot[x])[:24]:
    print('VG', k, round(tot[k], 1))

print('=== IK CONTROL GEOM ===')
for n in ('c_hand_ik.l','c_hand_ik.r','c_foot_ik.l','c_foot_ik.r','c_arm_ik.l','c_thigh_ik.l','c_arms_pole.l','c_leg_pole.l','foot_pole.l'):
    pb = arm.pose.bones.get(P+n)
    b = arm.data.bones.get(P+n)
    if b is None:
        print('G', n, 'MISSING'); continue
    print('G', n, 'head=', [round(v,4) for v in b.head_local], 'tail=', [round(v,4) for v in b.tail_local],
          'props=', {k: pb[k] for k in pb.keys() if k != '_RNA_UI'} if pb else None)

def wpos(n):
    pb = arm.pose.bones[P+n]
    return [round(v,4) for v in pb.matrix.to_translation()]

def mz():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    zs = [(body.matrix_world @ v.co).z for v in me.vertices]
    r = (round(min(zs),4), round(max(zs),4))
    ev.to_mesh_clear(); return r

print('=== REST POSITIONS ===')
for n in ('c_hand_ik.l','c_foot_ik.l','arm.l','forearm.l','hand.l','thigh.l','leg.l','foot.l','arm_stretch.l','forearm_stretch.l','leg_stretch.l','thigh_stretch.l','leg_twist.l','thigh_twist.l','shoulder.l','hand.l'):
    print('P0', n, wpos(n))
print('MZ0', mz())

# --- EXPERIMENT FK ---
print('=== EXPERIMENT FK ===')
for n in ('c_hand_ik.l','c_hand_ik.r','c_foot_ik.l','c_foot_ik.r'):
    pb = arm.pose.bones.get(P+n)
    if pb and 'ik_fk_switch' in pb.keys():
        pb['ik_fk_switch'] = 1.0
bpy.context.view_layer.update()
for n in ('arm.l','forearm.l','hand.l','thigh.l','leg.l','foot.l','arm_stretch.l','forearm_stretch.l','leg_stretch.l'):
    print('FKPOS', n, wpos(n))

# rotate c_arm_fk.l with armature-space delta via user formula
def set_arm_delta(bone_name, rx, ry, rz):
    pb = arm.pose.bones[bone_name]
    R_rest = pb.bone.matrix_local.to_3x3()
    Rd = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix()
    q = (R_rest.inverted() @ Rd @ R_rest).to_quaternion()
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = q
    bpy.context.view_layer.update()

set_arm_delta(P+'c_arm_fk.l', 0, -70, 0)
print('AFTER ARM ROT')
for n in ('c_arm_fk.l','arm.l','forearm.l','hand.l','arm_stretch.l','forearm_stretch.l'):
    print('FKPOS', n, wpos(n))
print('MZ', mz())
print('PROBE5_DONE')
