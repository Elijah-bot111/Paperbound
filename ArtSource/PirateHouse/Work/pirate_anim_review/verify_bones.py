# -*- coding: utf-8 -*-
"""Compare the animation FBX bone tables with the shipped SK_*.fbx skeletons
and confirm that the root bones never translate (no root motion)."""
import bpy, os, sys, json

RIG = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse\Rig'
ANIM = os.path.join(RIG, 'Anim')

def imp(path):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=True,
                              axis_forward='-Z', axis_up='Y',
                              primary_bone_axis='Y', secondary_bone_axis='X')
    sc = bpy.context.scene
    arms = [o for o in sc.objects if o.type == 'ARMATURE']
    if not arms:
        return None, None
    a = arms[0]
    ad = a.animation_data
    act = ad.action if ad else None
    return a, act

def fcurves_of(action, ad):
    out = []
    slot = getattr(ad, 'action_slot', None)
    for layer in action.layers:
        for strip in layer.strips:
            cb = None
            if slot is not None:
                try:
                    cb = strip.channelbag(slot)
                except Exception:
                    cb = None
            if cb is not None:
                out.extend(list(cb.fcurves))
            else:
                for c in getattr(strip, 'channelbags', []):
                    out.extend(list(c.fcurves))
    return out

for name in ('PirateChief', 'PirateCloak', 'PirateDwarf'):
    sk_fbx = os.path.join(RIG, 'SK_%s.fbx' % name)
    if not os.path.isfile(sk_fbx):
        print('SK_MISSING ' + sk_fbx)
        continue
    a, act = imp(sk_fbx)
    sk_bones = set(b.name for b in a.data.bones) if a else set()
    print('%s SK bones=%d' % (name, len(sk_bones)))
    for clip in ('Idle', 'Startle', 'Run'):
        p = os.path.join(ANIM, 'Pirate%s_%s.fbx' % (name[6:], clip))
        a2, act2 = imp(p)
        an_bones = set(b.name for b in a2.data.bones) if a2 else set()
        only_an = sorted(an_bones - sk_bones)
        only_sk = sorted(sk_bones - an_bones)
        # root motion: translation span of the root chain bones
        rootspan = {}
        if act2:
            for fc in fcurves_of(act2, a2.animation_data):
                if fc.data_path.endswith('location'):
                    n = fc.data_path.split('"')[1]
                    if n.endswith('c_pos') or n.endswith('c_root.x') or n.endswith('c_traj'):
                        vals = [fc.evaluate(f) for f in range(1, 62)]
                        rootspan[n] = round(max(vals) - min(vals), 6)
        print('  %-8s animBones=%d  onlyInAnim=%s  onlyInSK=%s  rootLocSpan=%s' % (
            clip, len(an_bones), only_an[:6], only_sk[:6], rootspan))
        sys.stdout.flush()
print('BONE_TABLE_DONE')
