# -*- coding: utf-8 -*-
"""Rig diagnostics for Paperbound pirates (read-only on source blends)."""
import bpy, json, math, os
from mathutils import Vector

OUT = []
def p(*a):
    OUT.append(' '.join(str(x) for x in a))

KEY = ['c_pos','c_traj','c_root_master.x','c_root.x','root.x','c_p_spine_00.x',
       'c_spine_01.x','spine_01.x','c_spine_02.x','spine_02.x','c_spine_03.x','spine_03.x',
       'c_neck.x','neck.x','c_head.x','head.x','head_scale_fix.x','neck_twist.x',
       'c_shoulder.l','shoulder.l','arm.l','forearm.l','hand.l',
       'c_thigh_b.l','thigh.l','leg.l','c_thigh_fk.l','c_leg_fk.l','leg_fk.l',
       'foot.l','toes_01.l','c_foot_fk.l','foot_fk.l','c_toes_fk.l',
       'c_arm_fk.l','arm_fk.l','c_forearm_fk.l','forearm_fk.l','c_hand_fk.l','hand_fk.l',
       'thigh_twist.l','arm_twist.l','arm_stretch.l','leg_stretch.l']

p('FILE', bpy.data.filepath)
p('OBJECTS', [(o.name, o.type) for o in bpy.data.objects])
arm = None; body = None
for o in bpy.data.objects:
    if o.type == 'ARMATURE' and arm is None: arm = o
    if o.type == 'MESH' and body is None: body = o
p('ARM', arm.name, 'BODY', body.name)
p('ACTIONS', [a.name for a in bpy.data.actions])
p('POSEPOS', arm.data.pose_position)
p('ARMLOC', list(arm.location), 'ARMSCALE', list(arm.scale), 'ARMROT', list(arm.rotation_euler))
p('BODYLOC', list(body.location), 'BODYSCALE', list(body.scale), 'BODYROT', list(body.rotation_euler))
p('ARM_CUSTOM_PROPS')
for k in arm.keys():
    try:
        v = arm[k]
        if isinstance(v, (int, float, str, bool)):
            p('   PROP', k, v)
    except Exception as e:
        p('   PROP', k, 'ERR', e)
p('PB_CUSTOM_PROPS')
for pb in arm.pose.bones:
    vals = []
    for k in pb.keys():
        try:
            v = pb[k]
            if isinstance(v, (int, float, str, bool)):
                vals.append((k, v))
        except Exception:
            pass
    if vals:
        p('   PBPROP', pb.name, vals)
p('BONE_TABLE')
for bn in KEY:
    b = arm.data.bones.get(bn)
    if b is None:
        p('   BONE', bn, 'MISSING'); continue
    p('   BONE', bn, 'parent=', b.parent.name if b.parent else None,
      'deform=', b.use_deform, 'connected=', b.use_connect,
      'head=', [round(v,5) for v in b.head_local], 'tail=', [round(v,5) for v in b.tail_local],
      'ml=', [round(v,4) for row in b.matrix_local for v in row])
p('ALL_BONES_DEFORM_LIST')
for b in arm.data.bones:
    p('   AB', b.name, int(b.use_deform), b.parent.name if b.parent else None)
p('VERTEX_GROUPS')
vgs = [g.name for g in body.vertex_groups]
p('   COUNT', len(vgs))
p('   NAMES', vgs)
p('   BODY_MATRIX', [round(v,4) for row in body.matrix_world for v in row])
me = body.data
zs = [(body.matrix_world @ v.co).z for v in me.vertices]
p('   MESH_Z', round(min(zs),5), round(max(zs),5))
p('   MESH_X', round(min((body.matrix_world @ v.co).x for v in me.vertices),5), round(max((body.matrix_world @ v.co).x for v in me.vertices),5))
p('   MESH_Y', round(min((body.matrix_world @ v.co).y for v in me.vertices),5), round(max((body.matrix_world @ v.co).y for v in me.vertices),5))
p('MODIFIERS', [(m.name, m.type, getattr(m,'object',None).name if getattr(m,'object',None) else None) for m in body.modifiers])

# ---- export test with the SAME settings as export_painted.py ----
tmp = os.path.join(os.path.dirname(bpy.data.filepath), '..', 'Work', 'pirate_anim_review', '_diag_export.fbx')
tmp = os.path.abspath(tmp)
for o in bpy.context.view_layer.objects:
    try: o.select_set(False)
    except Exception: pass
body.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(
    filepath=tmp, use_selection=True, object_types={'ARMATURE','MESH'},
    mesh_smooth_type='FACE', use_mesh_modifiers=True, add_leaf_bones=False,
    primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=True,
    bake_anim=False, apply_scale_options='FBX_SCALE_NONE', path_mode='COPY',
    embed_textures=False)
p('EXPORTED', tmp, os.path.getsize(tmp))

# ---- import it back and dump the bone table ----
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.fbx(filepath=tmp)
a2 = None
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        a2 = o; break
p('REIMPORT_BONES', len(a2.data.bones))
for b in a2.data.bones:
    p('   RB', b.name, b.parent.name if b.parent else None)

with open(os.path.join(os.path.dirname(tmp), 'diag_rig.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(OUT))
print('DIAG_DONE')
