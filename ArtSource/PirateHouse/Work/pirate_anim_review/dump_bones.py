# -*- coding: utf-8 -*-
import bpy, os, sys
RIG = r'D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse\Rig'
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(RIG, 'SK_PirateChief.fbx'),
                          use_anim=False, axis_forward='-Z', axis_up='Y',
                          primary_bone_axis='Y', secondary_bone_axis='X')
a = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
names = sorted(b.name for b in a.data.bones)
pre = 'Chief_'
ctl = [n for n in names if n[len(pre):].startswith('c_')]
deform = [n for n in names if n not in ctl]
print('TOTAL', len(names))
print('CONTROL', len(ctl))
for n in ctl: print('  ', n)
print('DEFORM', len(deform))
for n in deform: print('  ', n)
