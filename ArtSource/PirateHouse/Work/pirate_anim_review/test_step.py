# -*- coding: utf-8 -*-
import bpy, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pirate_rig as PR

def log(*a):
    print(*a); sys.stdout.flush()

rig = PR.PirateRig('PirateChief')
WATCH = ['c_traj','c_root_master.x','c_spine_01.x','c_spine_02.x','c_spine_03.x',
         'c_neck.x','c_head.x','head_scale_fix.x','c_shoulder.l']
def snap(tag):
    log('SNAP', tag)
    for n in WATCH:
        log('   ', n, 'dir', [round(c,3) for c in rig.bone_dir(n)],
            'pos', [round(c,3) for c in rig.bone_pos(n)])

rig.reset()
snap('reset')
rig.rot('c_root_master.x', 2.0, 0.0, 0.0)
snap('root+2')
rig.reset()
rig.rot('c_spine_01.x', 3.0, 0.0, 0.0)
rig.rot('c_spine_02.x', 4.0, 0.0, 0.0)
rig.rot('c_spine_03.x', 2.0, 0.0, 0.0)
snap('spine+3+4+2')
rig.reset()
rig.rot('c_neck.x', 2.0, 0.0, 0.0)
snap('neck+2')
rig.reset()
rig.rot('c_head.x', 2.0, 0.0, 0.0)
snap('head+2')
rig.reset()
rig.translate('c_traj', (0.0,0.0,0.0))
snap('traj0')
rig.reset()
rig.translate('c_traj', (0.0,0.0,0.05))
snap('traj+0.05')
log('DONE')
