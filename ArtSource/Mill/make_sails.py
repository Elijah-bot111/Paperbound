"""只重建风车翼架：加长加宽的格栅翼面，翼宽约为翼长的四分之一，正反两面都能看到帆布。"""
from pathlib import Path
import sys
import bpy
# 中文界面下新建节点的名称会被本地化，按名字取不到 Principled BSDF。
try:
    bpy.context.preferences.view.language='en_US'
    bpy.context.preferences.view.use_translate_new_dataname=False
except Exception:pass
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_shapes import *
from math import pi,cos,sin
beam='6A4939';wood='A87148';cloth='E9CE97';hub='987452'
rot=Model('Sails',(0,0,0))
for i in range(4):
    a=pi*.19+i*pi/2
    def sail(r,t=0):return (0,r*cos(a)-t*sin(a),r*sin(a)+t*cos(a))
    # 主梁从轮毂一直伸到翼尖。
    rot.tube(sail(-9),sail(176),5,2.6,beam,8)
    # 帆布分两段，正反两个朝向都建面，转到背面时不会消失。
    for r1,r2 in ((46,108),(112,172)):
        pts=[sail(r1,4),sail(r2,4),sail(r2,46),sail(r1,42)]
        rot.poly(pts,[(0,1,2,3),(3,2,1,0)],cloth)
    # 外侧纵梁与中梁把翼面分成两列格栅。
    rot.tube(sail(40,44),sail(176,47),1.9,1.6,wood)
    rot.tube(sail(42,24),sail(174,25),1.5,1.3,wood)
    for k in range(44,178,12):rot.tube(sail(k,2),sail(k,47),1.5,1.2,wood,6)
# 轮毂外套在磨坊轴头上；轮毂外移后由一根锥形风轴把轴头整根套住并伸进帽顶，叶片不会悬空。
rot.tube((-8,0,0),(14,0,0),13,12,hub,12)
rot.tube((14,0,0),(160,0,0),11,8,beam,12)
o=rot.finish()
bpy.ops.object.select_all(action='DESELECT')
o.select_set(True);bpy.context.view_layer.objects.active=o
old=o.location.copy();o.location=(0,0,0);bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(out/'Sails.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',bake_space_transform=False,add_leaf_bones=False,mesh_smooth_type='FACE',colors_type='SRGB')
o.location=old
print('SAILS',len(o.data.polygons),len(palette))
