# -*- coding: utf-8 -*-
import sys, os, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pirate_rig as PR
import pirate_poses as PP

def show(tag, rig):
    print('%-22s head %s headdir %s neck %s root %s handL %s footL %s' % (
        tag,
        [round(c,3) for c in rig.bone_pos('c_head.x')],
        [round(c,3) for c in rig.bone_dir('c_head.x')],
        [round(c,3) for c in rig.bone_dir('c_neck.x')],
        [round(c,3) for c in rig.bone_dir('c_root_master.x')],
        [round(c,3) for c in rig.bone_pos('c_hand_fk.l')],
        [round(c,3) for c in rig.bone_pos('c_foot_fk.l')]))
    sys.stdout.flush()

rig = PR.PirateRig('PirateChief')
specs = PP.startle(rig, 24)
print('SPEC1', {k: (str(v)[:90]) for k, v in specs[0].items()})
print('SPEC24', {k: (str(v)[:90]) for k, v in specs[23].items()})
sys.stdout.flush()

print('=== PHASE 1: bake only (no action) ===')
for fi in (0, 1, 12, 22, 23):
    rig.reset()
    PP.apply_frame(rig, specs[fi])
    show('BAKE f%d' % (fi+1), rig)

print('=== PHASE 2: full bake loop, compare basis of f1 vs f24 ===')
rig2 = PR.PirateRig('PirateChief')
specs2 = PP.startle(rig2, 24)
data = []
for spec in specs2:
    rig2.reset()
    PP.apply_frame(rig2, spec)
    data.append(rig2.capture())
import mathutils
for fi in (0, 23):
    d = data[fi]
    print('basis f%d  c_root_master.x loc %s quat %s' % (fi+1,
        [round(c,4) for c in d['c_root_master.x'][0]],
        [round(c,4) for c in d['c_root_master.x'][1]]))
    print('basis f%d  c_head.x        loc %s quat %s' % (fi+1,
        [round(c,4) for c in d['c_head.x'][0]],
        [round(c,4) for c in d['c_head.x'][1]]))
    print('basis f%d  c_hand_fk.l    loc %s quat %s' % (fi+1,
        [round(c,4) for c in d['c_hand_fk.l'][0]],
        [round(c,4) for c in d['c_hand_fk.l'][1]]))
sys.stdout.flush()

print('=== PHASE 3: write action then evaluate ===')
rig2.write_action('TEST_STARTLE', data)
rig2.set_interpolation(cyclic=False)
sc = bpy.context.scene if False else None
import bpy
sc = bpy.context.scene
sc.frame_start = 1
sc.frame_end = 24
for f in (1, 12, 24):
    sc.frame_set(f)
    show('EVAL f%d' % f, rig2)
print('DONE')
