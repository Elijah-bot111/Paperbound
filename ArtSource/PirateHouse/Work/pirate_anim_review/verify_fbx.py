# -*- coding: utf-8 -*-
"""Re-import the exported animation FBX files and verify bone table + loop."""
import bpy, os, sys, json

ANIM = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse\Rig\Anim'

def fcurves_of(action, ad):
    if hasattr(action, 'fcurves'):
        return list(action.fcurves)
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

report = []
for fn in sorted(os.listdir(ANIM)):
    if not fn.endswith('.fbx'):
        continue
    path = os.path.join(ANIM, fn)
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path,
                              use_anim=True,
                              axis_forward='-Z', axis_up='Y',
                              primary_bone_axis='Y', secondary_bone_axis='X',
                              use_custom_props=False)
    sc = bpy.context.scene
    arms = [o for o in sc.objects if o.type == 'ARMATURE']
    item = {'file': fn, 'bytes': os.path.getsize(path),
            'armatures': len(arms), 'meshes': len([o for o in sc.objects if o.type == 'MESH'])}
    if arms:
        a = arms[0]
        item['bones'] = len(a.data.bones)
        item['bone_sample'] = [b.name for b in list(a.data.bones)[:4]]
        ad = a.animation_data
        act = ad.action if ad else None
        if act:
            fcs = fcurves_of(act, ad)
            keys = sorted(set(round(kp.co.x, 4) for fc in fcs for kp in fc.keyframe_points))
            item['n_fcurves'] = len(fcs)
            item['anim_bones'] = len(set(fc.data_path for fc in fcs))
            item['first_key'] = keys[0] if keys else None
            item['last_key'] = keys[-1] if keys else None
            item['n_keys'] = len(keys)
            if len(keys) > 1:
                lo, hi = keys[0], keys[-1]
                worst = 0.0
                worst_path = ''
                for fc in fcs:
                    d = abs(fc.evaluate(lo) - fc.evaluate(hi))
                    if d > worst:
                        worst = d
                        worst_path = fc.data_path
                item['loop_max_delta'] = round(worst, 6)
                item['loop_worst_path'] = worst_path
        # any bone with world translation animating in XY? (root motion check)
        if ad and ad.action:
            fcs = fcurves_of(ad.action, ad)
            loc_fcs = [fc for fc in fcs if fc.data_path.endswith('location')]
            item['location_channels'] = len(loc_fcs)
            trans = []
            for fc in loc_fcs:
                vals = [fc.evaluate(f) for f in range(1, int(item.get('last_key') or 1) + 1)]
                trans.append((fc.data_path, round(max(vals) - min(vals), 5)))
            item['loc_span'] = sorted(trans, key=lambda x: -x[1])[:6]
    report.append(item)
    print('FBX ' + json.dumps(item, ensure_ascii=False))
    sys.stdout.flush()

print('VERIFY_DONE')
