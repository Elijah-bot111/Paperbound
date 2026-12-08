import sys, os, bpy, math
from mathutils import Vector
sys.path.insert(0, r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse\Scripts')
import pirate_anim_lib as L
import pirate_anim_render as R

ART = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse'
rig = L.Rig(ART, 'PirateChief')
print('HEAD_HEAD', rig.head_pos('head.x'), 'HEAD_TAIL', rig.tail_pos('head.x'))
print('NECK', rig.head_pos('neck.x'), rig.tail_pos('neck.x'))
print('SPINE3', rig.head_pos('spine_03.x'), rig.tail_pos('spine_03.x'))
print('ROOT', rig.head_pos('root.x'), rig.tail_pos('root.x'))
print('SHOULDER_L', rig.head_pos('c_shoulder.l'), rig.tail_pos('c_shoulder.l'))
print('ARM_L', rig.head_pos('arm.l'), rig.tail_pos('arm.l'))
print('FOREARM_L', rig.head_pos('forearm.l'), rig.tail_pos('forearm.l'))
print('HAND_L', rig.head_pos('hand.l'), rig.tail_pos('hand.l'))
print('THIGH_L', rig.head_pos('thigh.l'), rig.tail_pos('thigh.l'))
print('LEG_L', rig.head_pos('leg.l'), rig.tail_pos('leg.l'))
print('FOOT_L', rig.head_pos('foot.l'), rig.tail_pos('foot.l'))
print('LEN arm', rig.bone_len('arm.l'), 'forearm', rig.bone_len('forearm.l'),
      'thigh', rig.bone_len('thigh.l'), 'leg', rig.bone_len('leg.l'))

# 网格头顶区域最前点（鼻子方向）
dg = bpy.context.evaluated_depsgraph_get()
ev = rig.body.evaluated_get(dg)
me = ev.to_mesh()
mw = rig.body.matrix_world
hz = rig.head_pos('head.x').z
pts = [(mw @ v.co) for v in me.vertices if hz - 0.06 < (mw @ v.co).z < hz + 0.10]
print('HEAD_REGION_N', len(pts), 'MINY', round(min(p.y for p in pts), 4),
      'MAXY', round(max(p.y for p in pts), 4), 'MINZ', round(min(p.z for p in pts), 4),
      'MAXZ', round(max(p.z for p in pts), 4))
ev.to_mesh_clear()

# 测试姿态：右臂抬到嘴边
mouth = Vector((0.0, -0.055, hz + 0.012))
spec = {
    'rot': {'spine_02.x': (4, 0, 0), 'spine_03.x': (2, 0, 0), 'neck.x': (-4, 0, 0), 'head.x': (2, 0, 0)},
    'arm_ik': {'r': {'target': (mouth.x + 0.02, mouth.y + 0.02, mouth.z - 0.01),
                     'pole': (-0.85, 0.55, -0.25)}},
}
W = rig.solve(spec)
bpy.context.view_layer.update()
for n in ('hand.r', 'hand.l', 'foot.l', 'foot.r'):
    pb = rig.arm.pose.bones[rig.p(n)]
    print('WORLD', n, [round(v, 4) for v in pb.matrix.to_translation()])
dg = bpy.context.evaluated_depsgraph_get()
ev = rig.body.evaluated_get(dg)
me = ev.to_mesh()
zs = [(rig.body.matrix_world @ v.co).z for v in me.vertices]
print('MESH_Z', round(min(zs), 4), round(max(zs), 4))
ev.to_mesh_clear()

R.setup_scene(rig.body_name)
R.render_to(os.path.join(ART, 'Work', 'pirate_anim_review', '_engine_test.png'))
print('TEST_DONE')
