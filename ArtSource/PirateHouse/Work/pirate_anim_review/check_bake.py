# -*- coding: utf-8 -*-
import sys, os, math, json, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import pirate_rig as PR
import pirate_poses as PP

report = []
for char in ('PirateChief', 'PirateCloak', 'PirateDwarf'):
    rig = PR.PirateRig(char)
    print('CHAR', char, 'rest hip', [round(c,3) for c in rig.rest_pos['c_thigh_fk.l']],
          'head', [round(c,3) for c in rig.rest_pos['c_head.x']],
          'ankle', [round(c,3) for c in rig.rest_pos['c_foot_fk.l']],
          'wrist', [round(c,3) for c in rig.rest_pos['c_hand_fk.l']])
    for cl in ('Idle', 'Startle', 'Run'):
        n = PP.FRAMES[cl]
        specs = PP.CLIPS[char][cl](rig, n)
        sc = bpy.context.scene
        sc.render.fps = PR.FPS
        sc.frame_start = 1
        sc.frame_end = n
        ad = rig.arm.animation_data
        if ad is not None and ad.action is not None:
            ad.action = None
        for a in list(bpy.data.actions):
            if a.users == 0:
                bpy.data.actions.remove(a)
        data = []
        for spec in specs:
            rig.reset()
            PP.apply_frame(rig, spec)
            data.append(rig.capture())
        rig.write_action('%s_%s' % (char, cl), data)
        rig.set_interpolation(cyclic=(cl in ('Idle', 'Run')))
        maxd = 0.0
        for k in data[0]:
            a, b = data[0][k], data[-1][k]
            maxd = max(maxd, (a[0]-b[0]).length,
                       a[1].rotation_difference(b[1]).angle)
        zmin = 1e9; wf = 1
        for f in range(1, n+1):
            sc.frame_set(f)
            lo, hi = rig.mesh_z_range()
            if lo < zmin:
                zmin = lo; wf = f
        sc.frame_set(1)
        h1 = [round(c,3) for c in rig.bone_pos('c_head.x')]
        d1 = [round(c,3) for c in rig.bone_dir('c_head.x')]
        hl1 = [round(c,3) for c in rig.bone_pos('c_hand_fk.l')]
        sc.frame_set(n)
        hn = [round(c,3) for c in rig.bone_pos('c_head.x')]
        dn = [round(c,3) for c in rig.bone_dir('c_head.x')]
        hln = [round(c,3) for c in rig.bone_pos('c_hand_fk.l')]
        print('  %-8s n=%d loopdelta=%.5f deg  zmin=%.4f @f%d' % (cl, n, math.degrees(maxd), zmin, wf))
        print('     f1  head %s dir %s handL %s' % (h1, d1, hl1))
        print('     f%-2d head %s dir %s handL %s' % (n, hn, dn, hln))
        report.append({'char': char, 'clip': cl, 'n': n,
                       'loop_delta_deg': round(math.degrees(maxd), 5),
                       'zmin': round(zmin, 4), 'zmin_frame': wf})
print('CHECK_DONE')
