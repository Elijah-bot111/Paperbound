"""按阿禾的世界手位制作音板架、鞋夹和灯座。所有杆件与可取下的物件使用同一绘本图集。"""
import math
import sys
from pathlib import Path
from mathutils import Vector
import numpy as np

work = Path(__file__).resolve().parent
sys.path.insert(0,str(work))
from make_inquiry_props import Prop, lamp

out = work/'Handwork'
out.mkdir(exist_ok=True)

def workbench(p, x, y, z, depth, width):
    # 四只木脚沉入地面；穿榫横撑压在脚上，台面带有独立拼板。
    for sx in (-1,1):
        for sy in (-1,1):
            p.stick((x+sx*(depth*.46+1.8),y+sy*(width*.43+1.2),-8),
                    (x+sx*depth*.38,y+sy*width*.37,z-2),2.4,'oak',2.,9)
    for sy in (-1,1):
        p.box(x,y+sy*width*.35,z-7,depth-1,3,5,'dark',.4)
    p.box(x,y,z*.32,depth*.86,2.8,3.5,'oak',.5)
    for k in range(3):
        p.box(x,y+(k-1)*width/3,z-2.8,depth,width/3-.16,2.8,'plank',.52)

def soundboard():
    p=Prop()
    workbench(p,26,0,41,29,37)
    # 中空琴箱、开孔面板和儿童可扶的左侧把手。
    p.box(29,0,41,21,31,3.7,'dark',.9)
    p.box(29,0,44.6,20,30,.8,'copper',.24)
    for k in range(7):
        y=(k-3)*3.7
        r=(3-abs(k))*.25
        p.box(29,y,45.4,20-1.25*(k+1),2.9,1.65+r,'plank' if k%2 else 'reed',.47)
        for x in (25,33):p.ell(x,y,47.0+r,.47,.47,.23,'brass',steps=8)
    p.line([(18,-12,41),(17,-12,52),(16,-10,56),(16,-7,57),(17,-5,55),(18,-5,41)],.91,'teal',9)
    # 锤子未拿起的时候搁在带缺口的双木叉上。
    for x,z in ((10,58),(15,56)):
        p.stick((x,14,40),(x,14,z-1.),1.0,'oak',.66)
        for sign in (-1,1):
            p.stick((x,14,z-2),(x,14+sign*1.3,z+1),.65,'brass',.43,8)
    return p

def mallet():
    p=Prop()
    p.line([(-5,0,2),(0,0,0),(6,0,-2.8),(11.7,0,-6.2)],.78,'plank',11)
    p.ell(11.7,0,-6.2,2.1,2.25,2.0,'moss',steps=16)
    for t in range(5):p.stick((-3+t*.78,0,1.4-t*.30),(-2.65+t*.78,0,1.22-t*.30),.96,'leather',.96,9)
    return p

def leatherbench():
    p=Prop()
    workbench(p,26,0,40,24,30)
    # 皮鞋在矮夹座中，前掌外底和后跟分别贴紧木托。
    p.box(25,-1,40,21,13,2.1,'oak',.9)
    p.ell(25,-1.5,42.7,9.7,4.5,.95,'dark')
    p.ell(27,-1.5,44.35,8.8,4.35,1.9,'leather')
    p.ell(20.9,-1.5,44.4,4.8,4.35,2.1,'leather')
    # 真正的开口，用内外两圈缝合鞋面；内侧的深色鞋床位于开口之下。
    a=np.linspace(0,math.tau,25)[:-1]
    rings=[]
    for z,rx,ry,offset in [(43.7,8.6,4.2,0),(46.0,7.8,4.3,-.8),(49.2,4.4,3.8,-3.0),(51.6,4.1,3.4,-3.5)]:
        rings.append([(25+offset+rx*math.cos(t),-1.5+ry*math.sin(t),z+.55*math.cos(t)) for t in a])
    p.joined(rings,'leather',False)
    inner=[(21.5+3.4*math.cos(t),-1.5+2.75*math.sin(t),51.5+.55*math.cos(t))for t in a]
    p.joined([rings[-1],inner],'plank',False)
    p.joined([inner,[(x,y,z-4.2) for x,y,z in inner]],'dark',True)
    for i in range(3):
        x=25+i*1.8;z=49.2-i*.8
        p.line([(x,-3.7,z-.2),(x+.7,-1.6,z+.5),(x+1.,.7,z-.3)],.30,'linen',7)
    for x in (20,30):
        p.box(x,3.0,41.1,2.1,1.6,3.8,'brass',.4)
    p.turn((14,12,39),(14,12,52),[(0,1.8),(.25,1.3),(.85,1.4),(1,1.9)],'oak',14)
    p.line([(14,11,50),(14,11,53),(14,13,53),(14,14,51)],.52,'copper')
    return p

def awl():
    p=Prop()
    p.turn((-.8,2.8,2.8),(.8,-1.8,-1.0),[(0,1.1),(.18,1.6),(.60,1.3),(1,.65)],'oak',14)
    p.stick((.8,-1.8,-1),(1.2,-4.2,-2.7),.55,'brass',.44)
    p.stick((1.2,-4.2,-2.7),(1.6,-6.3,-4.5),.44,'iron',.08,9)
    return p

def starstand():
    p=Prop()
    p.box(21,5,-6,18,18,10,'stone',1.8)
    p.turn((21,5,1.2),(21,5,41),[(0,7),(.11,7),(.17,4.6),(.78,4.),(.84,4.6),(.91,6.4),(1,6.6)],'oak',12)
    for z,v in ((8,4.8),(33,4.5)):
        p.turn((21,5,z),(21,5,z+1),[(0,v),(1,v)],'brass',12)
    p.box(21,5,40.5,15.5,15.5,2.5,'plank',1.)
    for sy in (-1,1):p.box(21,5+6.8*sy,42.5,14.,1.25,1.65,'copper',.33)
    return p

def starlight():
    p=Prop()
    # 局部原点位于提手正中央。灯体完全位于握点下面。
    lamp(p,0,0,-15,8.8,3.8,'night')
    pts=[(0,4.1*math.cos(a),-6.9+6.9*math.sin(a)) for a in np.linspace(0,math.pi,21)]
    p.line(pts,.53,'brass',8)
    p.stick((0,-1.8,-.12),(0,1.8,-.12),.80,'leather',.8,8)
    p.plaque(-3.5,0,-10.55,[(0,1.65),(.37,.42),(1.45,0),(.37,-.42),(0,-1.65),(-.37,-.42),(-1.45,0),(-.37,.42)],.38,'brass')
    return p

for name,make in [('Soundboard',soundboard),('MusicMallet',mallet),('ShoeClamp',leatherbench),('StitchAwl',awl),('LanternStand',starstand),('StarLantern',starlight)]:
    make().export('SM_'+name,out)

