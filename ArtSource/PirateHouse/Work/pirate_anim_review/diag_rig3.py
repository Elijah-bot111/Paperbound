# -*- coding: utf-8 -*-
"""Diagnose the FK/IK driver chain of the ARP pirate rig."""
import bpy, math, os
from mathutils import Vector

ART = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse'
out = []
def p(*a): out.append(' '.join(str(x) for x in a))

bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, 'Rig', 'PirateChief_final.blend'))
arm = bpy.data.objects['SK_PirateChief']
pfx = 'Chief_'

def drv_info(fcu):
    try:
        d = fcu.driver
        vs = []
        for v in d.variables:
            t = ''
            for tg in v.targets:
                if tg.id:
                    t += '%s[%s] ' % (getattr(tg.id, 'name', '?'), tg.data_path)
            vs.append((v.name, v.type, t))
        return (d.type, d.expression, vs, d.is_valid)
    except Exception as e:
        return ('ERR', str(e), [], None)

def cons_of(bone):
    pb = arm.pose.bones.get(bone)
    if pb is None: return 'MISSING'
    r = []
    for c in pb.constraints:
        fcu = None
        try:
            fcu = pb.driver_remove if False else None
        except Exception:
            pass
        r.append((c.name, c.type, round(c.influence,3), c.mute))
    return r

def drivers_for(bone):
    pb = arm.pose.bones.get(bone)
    if pb is None: return 'MISSING'
    res = []
    ad = arm.animation_data
    if not ad: return 'NO_ANIM_DATA'
    for fcu in ad.drivers:
        if fcu.data_path.startswith('pose.bones["%s"]' % bone):
            res.append((fcu.data_path, drv_info(fcu)))
    return res

for b in ['arm.l','forearm.l','hand.l','arm_ik.l','arm_ik_nostr.l','forearm_ik_nostr.l',
          'thigh.l','leg.l','foot.l','thigh_ik_nostr.l','leg_ik_nostr.l','foot_ik.l',
          'c_arm_fk.l','c_thigh_fk.l','c_stretch_arm.l','c_stretch_leg.l','c_hand_ik.l','c_foot_ik.l',
          'head_scale_fix.x','c_arms_pole.l','c_leg_pole.l']:
    n = pfx+b
    p('CONS', n, cons_of(n))
    p('DRV ', n, drivers_for(n))

def ev(name):
    dg = bpy.context.evaluated_depsgraph_get()
    a2 = arm.evaluated_get(dg)
    pb = a2.pose.bones.get(name)
    if pb is None: return None
    return [round(c,4) for c in pb.matrix.to_translation()]

def orig(name):
    pb = arm.pose.bones.get(name)
    return None if pb is None else [round(c,4) for c in pb.matrix.to_translation()]

NAMES = [pfx+'c_arm_fk.l', pfx+'arm_fk.l', pfx+'forearm_fk.l', pfx+'hand_fk.l',
         pfx+'arm.l', pfx+'forearm.l', pfx+'hand.l',
         pfx+'c_thigh_fk.l', pfx+'thigh_fk.l', pfx+'leg_fk.l', pfx+'foot.l',
         pfx+'thigh.l', pfx+'leg.l']

def snap(tag):
    p('SNAP', tag)
    for n in NAMES:
        p('   ', n, 'orig', orig(n), 'eval', ev(n))

snap('rest')
for sw in (0.0, 1.0):
    arm.pose.bones[pfx+'c_hand_ik.l']['ik_fk_switch'] = sw
    arm.pose.bones[pfx+'c_foot_ik.l']['ik_fk_switch'] = sw
    bpy.context.view_layer.update()
    snap('switch_%s' % sw)

# rotate FK controls
c = arm.pose.bones[pfx+'c_arm_fk.l']
c.rotation_mode = 'XYZ'
c.rotation_euler = (math.radians(-60.0), 0.0, 0.0)
bpy.context.view_layer.update()
snap('arm_fk_rot60_switch0')
arm.pose.bones[pfx+'c_hand_ik.l']['ik_fk_switch'] = 1.0
arm.pose.bones[pfx+'c_foot_ik.l']['ik_fk_switch'] = 1.0
bpy.context.view_layer.update()
snap('arm_fk_rot60_switch1')

# try forcing constraint influences manually
for n, cn in [(pfx+'arm.l','rotFK'), (pfx+'arm.l','scaleFK')]:
    for cc in arm.pose.bones[n].constraints:
        if cc.name == cn: cc.influence = 1.0
for n in [pfx+'arm_ik_nostr.l']:
    for cc in arm.pose.bones[n].constraints:
        cc.influence = 0.0
bpy.context.view_layer.update()
snap('forced_rotFK')

# IK test: move the hand IK target
t = arm.pose.bones[pfx+'c_hand_ik.l']
t.matrix = t.matrix.copy()
t.location = (0.10, -0.20, 0.75)
bpy.context.view_layer.update()
snap('ik_hand_moved')

with open(os.path.join(ART, 'Work', 'pirate_anim_review', 'rig_diag3.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('DIAG3_DONE')
