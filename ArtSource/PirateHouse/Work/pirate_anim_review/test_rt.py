# -*- coding: utf-8 -*-
"""Validate FBX bake: deform bone positions must survive the export round trip."""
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
         'head_scale_fix.x','c_head.x','c_neck.x','c_spine_03.x','c_arm_fk.l']

def snapshot(rig):
    out = {}
    for s in CHECK:
        full = rig.pfx + '_' + s
        pb = rig.arm.pose.bones.get(full)
        if pb is None:
            out[s] = None; continue
        out[s] = tuple(round(c,4) for c in pb.matrix.to_translation())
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

def fcurves(action, slot):
    if hasattr(action, 'fcurves'):
        return list(action.fcurves)
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            try:
                cb = strip.channelbag(slot)
            except Exception:
                cb = None
            if cb:
                out.extend(list(cb.fcurves))
    return out

try:
    rig = PR.PirateRig('PirateChief')
    build(rig, 10)
    ad = rig.arm.animation_data
    log('ACTION', ad.action.name, 'SLOTS', [s.identifier for s in ad.action.slots])
    fcs = fcurves(ad.action, ad.action_slot)
    log('FCURVES', len(fcs), 'PATHS', sorted(set(f.data_path for f in fcs))[:6])
    log('KF_RANGE', min(fc.keyframe_points[0].co[0] for fc in fcs), max(fc.keyframe_points[-1].co[0] for fc in fcs))

    before = snapshot(rig)
    path = os.path.join(PR.REV_DIR, '_test_rt10.fbx')
    log('EXPORT_SIZE_allbones', rig.export_fbx(path))

    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    a2 = None
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            a2 = o; break
    log('RT_BONES', len(a2.data.bones))
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    worst = 0.0
    for s in CHECK:
        pb = a2.pose.bones.get('Chief_' + s)
        if pb is None:
            log('RT_MISSING', s); continue
        got = tuple(round(c,4) for c in pb.matrix.to_translation())
        exp = before[s]
        if exp is None: continue
        d = max(abs(got[i]-exp[i]) for i in range(3))
        worst = max(worst, d)
        if d > 0.002:
            log('RT_DIFF', s, 'exp', exp, 'got', got, 'd', round(d,4))
    log('RT_WORST_DELTA', round(worst,5))
except Exception:
    traceback.print_exc(); sys.stdout.flush(); raise
log('DONE')
