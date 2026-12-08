import bpy, sys, json, os, math
from mathutils import Vector, Euler, Matrix, Quaternion

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))
P = cfg['prefix']
bpy.ops.wm.open_mainfile(filepath=cfg['blend'])
arm = bpy.data.objects[cfg['arm']]
body = bpy.data.objects[cfg['body']]
scene = bpy.context.scene
scene.frame_start = 1; scene.frame_end = 2; scene.render.fps = 30

def bn(n): return P + n
def rest_rot(n):
    return arm.data.bones[bn(n)].matrix_local.to_3x3().copy()
def ev_rot(n):
    return arm.pose.bones[bn(n)].matrix.to_3x3().copy()
def ev_pos(n):
    return arm.pose.bones[bn(n)].matrix.to_translation().copy()
def parent_of(n):
    b = arm.data.bones[bn(n)]
    return b.parent.name if b.parent else None

for n in ('c_hand_ik.l','c_hand_ik.r','c_foot_ik.l','c_foot_ik.r'):
    pb = arm.pose.bones[bn(n)]
    if pb and 'ik_fk_switch' in pb.keys():
        pb['ik_fk_switch'] = 1.0
bpy.context.view_layer.update()

def set_world_delta(n, dW):
    pb = arm.pose.bones[bn(n)]
    p = pb.parent
    if p is None:
        A = Matrix.Identity(3)
    else:
        A = ev_rot(p.name) @ rest_rot(p.name).inverted()
    Wcur = ev_rot(n)
    Wnew = dW @ Wcur
    D = rest_rot(n).inverted() @ A.inverted() @ Wnew
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = D.to_quaternion()
    bpy.context.view_layer.update()

def Rx(a): return Matrix.Rotation(math.radians(a), 3, 'X')
def Ry(a): return Matrix.Rotation(math.radians(a), 3, 'Y')
def Rz(a): return Matrix.Rotation(math.radians(a), 3, 'Z')

print('=== PIVOT TEST arm: c_arm_fk.l Rx(-60) ===')
b0 = {n: ev_pos(n).copy() for n in ('arm.l','forearm.l','hand.l','c_shoulder.l')}
set_world_delta('c_arm_fk.l', Rx(-60))
for n in ('arm.l','forearm.l','hand.l','c_shoulder.l'):
    print('PV', n, 'rest', [round(v,4) for v in b0[n]], '->', [round(v,4) for v in ev_pos(n)])

print('=== PIVOT TEST leg: c_thigh_fk.l Rx(-60) ===')
b0 = {n: ev_pos(n).copy() for n in ('thigh.l','leg.l','foot.l')}
set_world_delta('c_thigh_fk.l', Rx(-60))
for n in ('thigh.l','leg.l','foot.l'):
    print('PV', n, 'rest', [round(v,4) for v in b0[n]], '->', [round(v,4) for v in ev_pos(n)])

print('=== PIVOT TEST shin: c_leg_fk.l Rx(50) ===')
b0 = {n: ev_pos(n).copy() for n in ('leg.l','foot.l')}
set_world_delta('c_leg_fk.l', Rx(50))
for n in ('leg.l','foot.l'):
    print('PV', n, 'rest', [round(v,4) for v in b0[n]], '->', [round(v,4) for v in ev_pos(n)])

print('=== PIVOT TEST foot: c_foot_fk.l Rx(30) ===')
b0 = {n: ev_pos(n).copy() for n in ('foot.l','toes_01.l')}
set_world_delta('c_foot_fk.l', Rx(30))
for n in ('foot.l','toes_01.l'):
    print('PV', n, 'rest', [round(v,4) for v in b0[n]], '->', [round(v,4) for v in ev_pos(n)])

for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion()
    pb.location = (0,0,0); pb.scale = (1,1,1)
bpy.context.view_layer.update()

print('=== SPINE/NECK/HEAD ===')
for n, d in (('c_spine_02.x', Rx(10)), ('c_neck.x', Rx(10)), ('c_head.x', Rx(10))):
    set_world_delta(n, d)
    print('PV', n, {k: [round(v,4) for v in ev_pos(k)] for k in ('spine_02.x','neck.x','head.x','c_shoulder.l')})
for pb in arm.pose.bones:
    pb.rotation_quaternion = Quaternion(); pb.location=(0,0,0)
bpy.context.view_layer.update()
set_world_delta('c_root.x', Rz(8))
print('PV root Rz8', 'root.x', [round(v,4) for v in ev_pos('root.x')], 'thigh.l', [round(v,4) for v in ev_pos('thigh.l')])

print('=== FACE FRONT (mesh) ===')
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg); me = ev.to_mesh()
mw = body.matrix_world
pts = [(mw @ v.co) for v in me.vertices if 0.70 < (mw @ v.co).z < 0.82 and abs((mw @ v.co).x) < 0.09]
print('FACE n=', len(pts), 'minY=', round(min(p.y for p in pts),4), 'maxY=', round(max(p.y for p in pts),4))
ev.to_mesh_clear()

print('=== AIM TEST: right hand to mouth ===')
J = Vector((-0.2, 0.0582, 0.68))
El = Vector((-0.255, 0.0846, 0.555))
Wr = Vector((-0.31, 0.0189, 0.43))
L1 = (El - J).length; L2 = (Wr - El).length
T = Vector((-0.03, -0.055, 0.755))
d = (T - J).length
a = (L1*L1 - L2*L2 + d*d) / (2*d)
h = math.sqrt(max(L1*L1 - a*a, 0.0))
u = (T - J).normalized()
pole = Vector((0.0, 1.0, 0.25)).normalized()
perp = (pole - u*pole.dot(u)).normalized()
E = J + u*a + perp*h
print('DESIRED elbow', [round(v,4) for v in E], 'L1', round(L1,4), 'L2', round(L2,4))
for it in range(5):
    pivot = ev_pos('c_shoulder.r')
    cur_el = ev_pos('forearm.r')
    v0 = cur_el - pivot; v1 = E - pivot
    ax = v0.cross(v1)
    if ax.length < 1e-9:
        dW = Matrix.Identity(3)
    else:
        ang = math.atan2(ax.length, v0.dot(v1))
        dW = Matrix.Rotation(ang, 3, ax.normalized())
    set_world_delta('c_arm_fk.r', dW)
print('AIM upper ->', 'elbow', [round(v,4) for v in ev_pos('forearm.r')],
      'wrist', [round(v,4) for v in ev_pos('hand.r')])
print('PROBE6_DONE')
