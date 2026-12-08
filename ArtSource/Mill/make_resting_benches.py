"""制作溪畔与北坡的木工长椅。座面水平，每根椅脚单独配合关卡真实地形。"""
from pathlib import Path
from math import radians, cos, sin
import sys, bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector

here=Path(__file__).resolve().parent
art=here.parent/'TripoAssets'
sys.path[:0]=[str(here),str(art)]
from make_inquiry_props import Prop
from mill_lane import ground
from resting_seat_sites import resting_seats, feet, world_xy

def terrain_surface():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=str(art/'SM_UnifiedMeadow.fbx'))
    verts=[];faces=[]
    for obj in bpy.context.selected_objects:
        if obj.type!='MESH':continue
        offset=len(verts)
        for vertex in obj.data.vertices:
            p=obj.matrix_world@vertex.co
            verts.append((100*p.x,-100*p.y,100*p.z))
        faces.extend([tuple(i+offset for i in face.vertices) for face in obj.data.polygons])
    return BVHTree.FromPolygons(verts,faces)

def board(p, sections, mat):
    # 横截面在两端缩窄并倒圆角；贴图的木纹沿整块木板的长边走。
    rings=[]
    for y,x,z,d,h in sections:
        i=min(1.15,d*.19,h*.2)
        a=d/2;b=h/2
        ring=[(-a,-b+i),(-a,b-i),(-a+i,b),(a-i,b),(a,b-i),(a,-b+i),(a-i,-b),(-a+i,-b)]
        rings.append([(x+u,y,z+v) for u,v in ring])
    p.joined(rings,mat)

def resting_bench(name, terrain):
    p=Prop(); valley=(name=='ValleyRestSeat'); cx,cy,_=resting_seats[name]
    base=ground(cx,cy)
    for x,y in feet:
        levels=[]
        for dx in (-3.8,0.,3.8):
            for dy in (-3.8,0.,3.8):
                wx,wy=world_xy(name,x+dx,y+dy)
                hit=terrain.ray_cast((wx,wy,1400),(0,0,-1))[0]
                if hit is None:raise ValueError((name,x,y))
                levels.append(hit.z)
        z=min(levels)-base-.25
        first=len(p.v)
        p.box(x,y,z,7.6,7.6,41-z,'oak',.67)
        # 按脚掌实际位置切出斜底，两条倒角边也保持同一坡度。
        for i in range(first,len(p.v)):
            px,py,pz=p.v[i]
            if pz*100>z+.72:continue
            wx,wy=world_xy(name,px*100,-py*100)
            hit=terrain.ray_cast((wx,wy,1400),(0,0,-1))[0]
            p.v[i]=(px,py,pz+(hit.z-min(levels))/100)
        if x>0:
            p.stick((x,y,36),(x+7.6,y,77 if valley else 72),3.5,'oak',3.2,8)
        # 内侧短榫与可见的圆头榫钉。
        side=1 if y>0 else -1
        p.stick((x,y+3.6*side,34),(x,y+4.25*side,34),1.12,'dark',1.05,12)
    for y in (-48.,48.):
        p.box(0,y,31,44,6.5,8.2,'dark',.75)
        p.box(0,y,15,37.5,4.2,4.4,'oak',.65)
    for x in (-16.5,16.5):
        p.box(x,0,30,4.8,96,8,'oak',.75)
    p.box(4,0,15,5,97,4.4,'oak',.65)
    for n,(x,z) in enumerate([(-17.6,42),(-8.8,41.3),(0,40.9),(8.8,41.3),(17.6,42.3)]):
        board(p,[(y,x,z+lift,d,3.5) for y,lift,d in [(-61,.3,5.6),(-59,.1,7.4),(-52,0,7.7),(0,0,7.7),(52,0,7.7),(59,.1,7.4),(61,.3,5.6)]],'plank' if n%3 else 'oak')
    for n,z in enumerate((54.,68. if not valley else 70.)):
        x=18.8+n*2.7
        stations=[(-58.,-1,5.),(-55,-.3,8.5),(-46,0,9.3),(-25,.45,9.3),(0,1,10.),(25,.45,9.3),(46,0,9.3),(55,-.3,8.5),(58,-1,5.)]
        if valley and n:
            stations=[(y,a*.7+3.7*(1-abs(y)/58),h+1.5) for y,a,h in stations]
        board(p,[(y,x,z+v,3.6,h) for y,v,h in stations],'oak' if not n else 'plank')
        for y in (-48.,48.):
            p.stick((x-1.3,y,z),(x-2.1,y,z),1.15,'iron',1.1,14)
    # 靠背嵌细叶或初阳。两处共用一套木工语言，从道路也能区分。
    if valley:
        p.ell(19.35,0,74.8,.48,2.15,2.15,'brass',steps=16)
        for d in (-1,0,1):
            p.line([(19.34,d*2.1,77.5),(19.34,d*3.3,79.0)],.34,'brass',7)
    else:
        p.line([(19.45,-6,68),(19.45,-2,68.7),(19.45,4.7,71.7)],.39,'moss',7)
        for y,z in ((-3.9,68.5),(-1,69.7),(1.8,70.7)):
            p.plaque(19.37,y,z,[(0,0),(1.1,2.1),(2.7,2.8),(2.1,.9)],.22,'moss')
    p.export('SM_'+name,here/'Provisions')

if __name__=='__main__':
    terrain=terrain_surface()
    for name in resting_seats:resting_bench(name,terrain)
