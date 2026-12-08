# -*- coding: utf-8 -*-
"""Deep rig probe: geometry, vertex groups, IK/FK switch behaviour, exporter props."""
import bpy, json, math, os
from mathutils import Vector, Matrix

ART = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse'
OUTDIR = os.path.join(ART, 'Work', 'pirate_anim_review')
CHARS = [('PirateChief','Chief'), ('PirateCloak','Cloak'), ('PirateDwarf','Dwarf')]

out = []
def p(*a):
    out.append(' '.join(str(x) for x in a))

p('FBX_OP_PROPS')
try:
    props = bpy.ops.export_scene.fbx.get_rna_type().properties.keys()
    p('  ', sorted(list(props)))
except Exception as e:
    p('  ERR', e)

for char, pfx in CHARS:
    blend = os.path.join(ART, 'Rig', char + '_final.blend')
    bpy.ops.wm.open_mainfile(filepath=blend)
    arm = bpy.data.objects.get('SK_Pirate' + char[6:])
    body = bpy.data.objects.get(char + '_body')
    p('=== CHAR', char, 'arm=', arm.name if arm else None, 'body=', body.name if body else None)
    p('ACTIONS', [a.name for a in bpy.data.actions])

    # ---- bone table with geometry
    p('BONES')
    for b in arm.data.bones:
        p('  B', b.name, b.parent.name if b.parent else None, int(b.use_deform),
          'H', [round(v,4) for v in b.head_local], 'T', [round(v,4) for v in b.tail_local])

    # ---- vertex groups of body
    if body:
        p('VG count', len(body.vertex_groups))
        for g in body.vertex_groups:
            n = 0; tot = 0.0
            for v in body.data.vertices:
                for ge in v.groups:
                    if ge.group == g.index:
                        n += 1; tot += ge.weight
            p('  VG', g.name, 'verts', n, 'wsum', round(tot,2))
        p('BODY mw', [round(v,4) for row in body.matrix_world for v in row])
        zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]
        p('BODY z', round(min(zs),4), round(max(zs),4))
        xs = [(body.matrix_world @ v.co).x for v in body.data.vertices]
        ys = [(body.matrix_world @ v.co).y for v in body.data.vertices]
        p('BODY x', round(min(xs),4), round(max(xs),4), 'y', round(min(ys),4), round(max(ys),4))
        # sample vertices with their groups
        p('VGROUP_SAMPLE')
        for v in body.data.vertices[:8]:
            p('  V', [round(c,4) for c in (body.matrix_world @ v.co)],
              [(body.vertex_groups[g.group].name, round(g.weight,3)) for g in v.groups])

    # ---- IK/FK switch experiment
    def wpos(n):
        pb = arm.pose.bones.get(n)
        return None if pb is None else [round(c,4) for c in pb.matrix.to_translation()]
    def report(tag):
        p('  POS', tag, 'arm.l', wpos(pfx+'_arm.l'), 'hand.l', wpos(pfx+'_hand.l'),
          'thigh.l', wpos(pfx+'_thigh.l'), 'leg.l', wpos(pfx+'_leg.l'),
          'foot.l', wpos(pfx+'_foot.l'), 'spine_03.x', wpos(pfx+'_spine_03.x'),
          'head.x', wpos(pfx+'_head.x'))
    p('IKFK')
    report('rest')
    hik = arm.pose.bones.get(pfx+'_c_hand_ik.l')
    fik = arm.pose.bones.get(pfx+'_c_foot_ik.l')
    p('  switches', hik.get('ik_fk_switch') if hik else None, fik.get('ik_fk_switch') if fik else None)
    # FK rotation of arm control
    if hik:
        hik['ik_fk_switch'] = 0.0
        c = arm.pose.bones[pfx+'_c_arm_fk.l']
        c.rotation_mode = 'XYZ'
        c.rotation_euler = (math.radians(-60.0), 0.0, 0.0)
        bpy.context.view_layer.update()
        report('arm_fk_switch0_rot60')
        hik['ik_fk_switch'] = 1.0
        bpy.context.view_layer.update()
        report('arm_fk_switch1_rot60')
        hik['ik_fk_switch'] = 0.0
        c.rotation_euler = (0.0,0.0,0.0)
        bpy.context.view_layer.update()
    if fik:
        fik['ik_fk_switch'] = 0.0
        t = arm.pose.bones[pfx+'_c_thigh_fk.l']
        t.rotation_mode = 'XYZ'
        t.rotation_euler = (math.radians(40.0), 0.0, 0.0)
        bpy.context.view_layer.update()
        report('leg_fk_switch0_rot40')
        fik['ik_fk_switch'] = 1.0
        bpy.context.view_layer.update()
        report('leg_fk_switch1_rot40')
        fik['ik_fk_switch'] = 0.0
        t.rotation_euler = (0.0,0.0,0.0)
        bpy.context.view_layer.update()
    p('CONTROL_HEADS')
    for nm in ['c_pos','c_traj','c_root_master.x','c_root.x','root.x',
               'c_spine_01.x','c_spine_02.x','c_spine_03.x','spine_01.x','spine_03.x',
               'c_neck.x','neck.x','c_head.x','head.x','head_scale_fix.x',
               'c_shoulder.l','shoulder.l','c_arm_fk.l','c_forearm_fk.l','c_hand_fk.l',
               'c_hand_ik.l','c_arm_ik.l',
               'c_thigh_b.l','c_thigh_fk.l','c_leg_fk.l','c_foot_fk.l','c_toes_fk.l','c_foot_ik.l',
               'thigh.l','leg.l','foot.l','toes_01.l','arm.l','forearm.l','hand.l',
               'thigh_twist.l','arm_twist.l','arm_stretch.l','forearm_stretch.l',
               'leg_stretch.l','leg_twist.l','thigh_stretch.l']:
        pb = arm.pose.bones.get(pfx+'_'+nm)
        if pb is None:
            p('  CTRL', nm, 'MISSING'); continue
        p('  CTRL', nm, 'head', [round(c,4) for c in pb.head], 'tail', [round(c,4) for c in pb.tail],
          'len', round((pb.tail-pb.head).length,4))
    p('CHAR_DONE', char)

with open(os.path.join(OUTDIR, 'rig_deep.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('DEEP_DONE', len(out))
