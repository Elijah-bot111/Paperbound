# -*- coding: utf-8 -*-
"""Compare bake settings: all_bones True/False - size and round-trip fidelity."""
import bpy, os, sys, math, time, traceback
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pirate_rig as PR

def log(*a):
    print(*a); sys.stdout.flush()

CHECK = ['root.x','spine_01.x','spine_02.x','spine_03.x','neck.x','head.x',
         'shoulder.l','arm.l','forearm.l','hand.l','arm_twist.l','c_arm_twist_offset.l',
         'arm_stretch.l','forearm_stretch.l','forearm_twist.l',
         'thigh_twist.l','thigh_stretch.l','leg_stretch.l','leg_twist.l',
         'foot.l','toes_01.l','c_thigh_fk.l','c_leg_fk.l','leg_fk.l','c_shoulder.l',
         'head_scale_fix.x','c_head.x','c_neck.x','c_spine_03.x','c_pos','c_traj']

def snapshot(rig):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = rig.arm.evaluated_get(dg)
    out = {}
    for s in CHECK:
        pb = ev.pose.bones.get(rig.pfx + '_' + s)
        out[s] = None if pb is None else tuple(round(c,4) for c in pb.matrix.to_translation())
    return out

def build(rig, nframes):
    rig.setup_clip('Test', nframes)
    for f in range(1, nframes+1):
        bpy.context.scene.frame_set(f)
        rig.apply_pose([
            ('c_spine_01.x', {'rot': (-6, 0, 0)}),
            ('c_spine_02.x', {'rot': (-5, 0, 0)}),
            ('c_spine_03.x', {'rot': (3, 0, 0)}),
            ('c_neck.x',     {'rot': (-5, 0, 0)}),
            ('c_head.x',     {'rot': (-3, 0, 0)}),
            ('c_arm_fk.l',   {'aim': (0.67, -0.05, -0.74)}),
            ('c_forearm_fk.l', {'aim': (-0.76, -0.36, -0.56)}),
            ('c_arm_fk.r',   {'aim': (-0.67, -0.05, -0.74)}),
            ('c_forearm_fk.r', {'aim': (0.76, -0.36, -0.56)}),
            ('c_thigh_fk.l', {'aim': (0.30, -0.30, -0.90)}),
            ('c_leg_fk.l',   {'aim': (0.05, 0.10, -0.99)}),
            ('c_foot_fk.l',  {'aim': (0.05, -0.92, -0.39)}),
            ('c_thigh_fk.r', {'aim': (-0.30, -0.30, -0.90)}),
            ('c_leg_fk.r',   {'aim': (-0.05, 0.10, -0.99)}),
            ('c_foot_fk.r',  {'aim': (-0.05, -0.92, -0.39)}),
        ])
        rig.key(f)
    rig.finish_action('TestAction')

def export(rig, path, all_bones):
    if not os.path.isdir(os.path.dirname(path)):
        os.makedirs(os.path.dirname(path))
    for o in bpy.context.view_layer.objects:
        try: o.select_set(False)
        except Exception: pass
    rig.arm.select_set(True)
    bpy.context.view_layer.objects.active = rig.arm
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'ARMATURE'},
        mesh_smooth_type='FACE', use_mesh_modifiers=True, add_leaf_bones=False,
        primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=True,
        bake_anim=True, bake_anim_use_all_bones=all_bones,
        bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True, bake_anim_step=1.0,
        apply_scale_options='FBX_SCALE_NONE', path_mode='COPY', embed_textures=False)
    return os.path.getsize(path)

def roundtrip(path, expected, pfx='Chief_'):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    a2 = None
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            a2 = o; break
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    worst = 0.0; nmiss = 0
    for s, exp in expected.items():
        if exp is None: continue
        pb = a2.pose.bones.get(pfx + s)
        if pb is None:
            nmiss += 1; log('   MISSING', s); continue
        got = pb.matrix.to_translation()
        d = max(abs(got[i]-exp[i]) for i in range(3))
        worst = max(worst, d)
        if d > 0.003:
            log('   DIFF', s, 'exp', exp, 'got', [round(c,4) for c in got], 'd', round(d,4))
    return len(a2.data.bones), worst, nmiss

try:
    rig = PR.PirateRig('PirateChief')
    build(rig, 10)
    exp = snapshot(rig)
    log('EXPECTED_SAMPLE', {k: exp[k] for k in ('arm.l','hand.l','foot.l','head.x','leg_stretch.l','arm_stretch.l')})
    for ab in (True, False):
        path = os.path.join(PR.REV_DIR, '_cmp_all%s.fbx' % ab)
        sz = export(rig, path, ab)
        log('ALLBONES=%s SIZE=%d' % (ab, sz))
        nb, worst, nmiss = roundtrip(path, exp)
        log('   RT bones=%d worst=%.5f missing=%d' % (nb, worst, nmiss))
        os.remove(path)
except Exception:
    traceback.print_exc(); sys.stdout.flush(); raise
log('DONE')
