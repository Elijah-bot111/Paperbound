"""给原 Tripo 篱门加装可压下的拇指扣手与回弹铰链，尺寸按实际门扇厘米计。"""
from pathlib import Path
from math import sin,cos,tau
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from make_inquiry_props import Prop

def ironwork():
    p=Prop()
    # 长背板下端穿入原门横枨，上端托住用来提闩的黄铜指扣。
    p.plaque(8.75,70,50,[(-3.3,-6),(-2,-9),(0,-10),(2,-9),(3.3,-6),(3.3,6),(0,8.0),(-3.3,6)],2.4,'iron')
    for z in (44,55):
        p.ell(10.1,70,z,.8,1.1,1.1,'copper',steps=12)
    p.turn((10,67.4,54),(10,72.6,54),[(0,1.45),(.15,1.72),(.88,1.72),(1,1.45)],'brass',18)
    p.line([(9.4,67.8,48.),(12,67.8,48.),(13.2,68.6,47.6),(13.2,71.4,47.6),(12,72.2,48.),(9.4,72.2,48.)],.74,'iron',9)
    # 铰链的扭簧带有两端支脚。松开指扣后，小门沿柱自行推开。
    for z in (12.,46.):
        p.turn((3,-.4,z-4),(3,-.4,z+4),[(0,1.8),(.14,2.4),(.84,2.4),(1,1.8)],'iron',16)
    spring=[(3+2.6*cos(tau*j/12),-.4+2.6*sin(tau*j/12),30+j*.14) for j in range(97)]
    p.line([(7,7,29),(6.5,3.4,29.5),*spring,(6.5,1.4,44.8),(8,7,46)],.65,'dark',8)
    return p

def handle():
    p=Prop()
    p.line([(0,0,0),(2.4,0,.6),(5.8,0,2.3),(9.4,0,5.8)],1.08,'iron',12)
    p.turn((9.6,-4.5,6.5),(9.6,4.5,6.5),[(0,.7),(.12,1.65),(.3,1.9),(.68,1.9),(.9,1.55),(1,.7)],'brass',22)
    return p

if __name__=='__main__':
    target=here.parent/'TripoAssets'
    ironwork().export('SM_GardenLatchIron',target)
    handle().export('SM_GardenLatchHandle',target)
