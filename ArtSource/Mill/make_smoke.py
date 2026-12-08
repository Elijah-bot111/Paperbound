"""烟囱炊烟：一串越往上越大、越淡的烟团，局部原点放在烟囱口。"""
from pathlib import Path
import sys
import bpy
try:
    bpy.context.preferences.view.language='en_US'
    bpy.context.preferences.view.use_translate_new_dataname=False
except Exception:pass
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_shapes import *
import random as _r
_r.seed(77)
smoke=Model('ChimneySmoke',(0,0,0))
for i in range(12):
    t=i/11.
    z=6+t*340
    drift=t*t*54
    r=17+t*60
    smoke.oval((drift*.35+_r.uniform(-7,7),drift+_r.uniform(-7,7),z),(r,r*.93,r*.80),'E9CE97',14,8)
o=smoke.finish()
bpy.ops.object.select_all(action='DESELECT')
o.select_set(True);bpy.context.view_layer.objects.active=o
old=o.location.copy();o.location=(0,0,0);bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(out/'ChimneySmoke.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',bake_space_transform=False,add_leaf_bones=False,mesh_smooth_type='FACE',colors_type='SRGB')
o.location=old
print('SMOKE',len(o.data.polygons),len(palette))
