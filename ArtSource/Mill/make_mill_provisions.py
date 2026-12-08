"""制作运粮手推车、谷物秤台和收货桶，零件单位均为厘米。"""
from math import sin,cos,pi,tau
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'ArtSource/Mill'),str(root/'ArtSource/TripoAssets')]
from make_inquiry_props import Prop
from mill_provision_layout import local_soil
out=root/'ArtSource/Mill/Provisions'
out.mkdir(exist_ok=True)

def cord(p,x,y,z,rx,ry,r,color='reed'):
    points=[(x+rx*cos(t*tau/36),y+ry*sin(t*tau/36),z) for t in range(37)]
    p.line(points,r,color,7)

def grain_sack(p,x,y,z,rx,ry,height,seed):
    # 布袋从压扁的底到收紧的袋颈，纵向褶线随弧面缩进。
    rings=[];n=22
    sections=[(0,.66),(.06,.92),(.19,1.0),(.47,.94),(.68,.82),(.82,.60),(.90,.25),(.94,.20),(.98,.36),(1,.39)]
    for h,r in sections:
        ring=[]
        for i in range(n):
            a=tau*i/n
            folds=1.+(.031+.095*h*h)*cos(7*a+seed+h*2)+.03*sin(3*a+seed)
            ring.append((x+rx*r*folds*cos(a)+h*h*2,y+ry*r*folds*sin(a)+h*h*sin(seed)*2,z+height*h+max(0.,h-.93)*15*sin(5*a+seed)))
        rings.append(ring)
    p.joined(rings,'linen')
    for dh in (0,.9):cord(p,x+1.8,y+sin(seed)*1.8,z+height*.915+dh,rx*.245,ry*.245,.79)
    p.line([(x+2,y-ry*.23,z+height*.92),(x+3,y-ry*.39,z+height*.85),(x+6,y-ry*.66,z+height*.79)],.66,'reed')
    for i in (4,15):
        p.line([tuple(v) for v in [r[i] for r in rings[:7]]],.42,'reed',5)

def wheels(p,x,y,z):
    # 榫合的木轮、黑铁轮箍和八根木辐条都围绕同一轴心。
    rad=23.
    for off,size,col in [(0,2.65,'dark'),(-.28,1.09,'iron')]:
        rr=rad+(1.8 if col=='iron' else 0)
        points=[(x+off,y+rr*cos(tau*j/40),z+rr*sin(tau*j/40)) for j in range(41)]
        p.line(points,size,col,8)
    for j in range(8):
        a=tau*j/8
        p.stick((x,y+2*cos(a),z+2*sin(a)),(x,y+(rad-.5)*cos(a),z+(rad-.5)*sin(a)),1.91,'plank',1.33,8)
    p.turn((x-4,y,z),(x+4,y,z),[(0,3.8),(.24,5.4),(.78,5.4),(1,3.9)],'oak',14)
    for k in (-1,1):p.ell(x+k*4,y,z,1.0,2.16,2.16,'iron',steps=12)

def handcart():
    p=Prop()
    for x in (-30.5,30.5):wheels(p,x,-12,25.4)
    p.stick((-33,-12,25.4),(33,-12,25.4),2.5,'iron')
    for x in (-20,20):
        p.stick((x,-40,28),(x,77,37),3,'oak',2.9)
        p.stick((x,62,35.8),(x,80,37.6),3.15,'leather',2.9)
        p.stick((x,25,29),(x,31,-1),2.45,'oak',2.55)
    for x in (-21,-10.5,0,10.5,21):p.box(x,-1,31,10.4,74,3.5,'plank',.55)
    for x in (-27,27):
        for y in (-35,33):p.stick((x,y,29),(x*1.09,y,56),2.15,'oak')
        for z in (37,47):p.box(x*1.05,-1,z,2.9,72,8,'plank',.6)
    for z in (38,48):p.box(0,-36,z,55,3.3,7.8,'plank',.6)
    grain_sack(p,-10,-12,34,12.8,17,40,.7)
    grain_sack(p,11,7,34,13,18,35,1.7)
    p.stick((8,23,54),(18,36,65),1.35,'oak')
    p.ell(19,37,65,4.3,5.8,2.2,'plank',.4)
    return p

def weighbench():
    p=Prop()
    for x in (-15,15):
        for y in (-29,29):
            z=local_soil('MillerWeighbench',x,y)-1.0
            p.box(x,y,z,5.3,5.3,45-z,'oak')
    for x in (-15,15):p.box(x,0,31,3.7,62,7.2,'oak')
    for y in (-29,29):p.box(0,y,35,33,3.5,6,'plank')
    for x in (-13.9,-4.65,4.65,13.9):p.box(x,0,44,9,68,4.9,'plank',.65)
    p.turn((2,-5,48.8),(2,-5,84),[(0,7),(.12,6.5),(.16,3),(.85,2.5),(1,3.5)],'copper',16)
    p.plaque(2,-5,84,[(-23,-3),(-1,-1.4),(0,4.7),(2,1.7),(24,2.4),(24,3.8),(0,4.8),(-23,-1.1)],1.5,'brass')
    for y,base,top in [(-26,59,82),(17,63,86)]:
        for j in range(3):
            a=tau*j/3
            p.line([(2,y,top),(2+6.9*cos(a),y+6.9*sin(a),base+4)],.37,'iron',5)
        p.turn((2,y,base),(2,y,base+4.5),[(0,2.25),(.25,4.9),(.90,7.7),(1,7.65)],'brass',18)
    p.ell(2,-26,61,4.7,4.7,2.3,'crumb')
    for y,h in [(18,4),(26,6)]:
        p.turn((-10,y,49),(-10,y,49+h),[(0,2.6),(.75,2.1),(.80,1.1),(1,1.3)],'iron',10)
    return p

def cask():
    p=Prop();x,y=-6,0
    levels=[(0,12.5),(1.8,13.5),(8,15),(21,15.9),(33,14.7),(40.8,13.1),(42,12.75)]
    for j in range(14):
        a=tau*(j+.022)/14;b=tau*(j+.978)/14
        for k in range(len(levels)-1):
            za,ra=levels[k];zb,rb=levels[k+1]
            p.face([(x+ra*cos(a),y+ra*sin(a),za),(x+ra*cos(b),y+ra*sin(b),za),
                    (x+rb*cos(b),y+rb*sin(b),zb),(x+rb*cos(a),y+rb*sin(a),zb)],'oak' if j%3==0 else 'plank')
    for z,r in [(3,13.7),(12.5,15.8),(29,15.6),(38.4,13.9)]:
        p.turn((x,y,z),(x,y,z+1.7),[(0,r+.1),(.2,r+.45),(.80,r+.45),(1,r)],'iron',20)
    p.turn((x,y,39.8),(x,y,41.4),[(0,12.8),(1,12.8)],'plank',20)
    for yy in (-5,2,8):
        half=(12.4**2-yy**2)**.5
        p.stick((x-half,y+yy,41.43),(x+half,y+yy,41.43),.17,'dark',.17,5)
    # 把收据塞进皮条下，表面留一小枚蜡印。
    p.plaque(-20.1,1,26,[(-3.6,-5.4),(3.5,-4.9),(3.2,5),(-3.7,5.5)],.55,'linen')
    p.ell(-20.5,1,23.1,.65,1.37,1.55,'rose',steps=12)
    grain_sack(p,14,9,-.2,9,11.5,29,2.6)
    return p

if __name__=='__main__':
    for name,create in [('FlourHandcart',handcart),('MillerWeighbench',weighbench),('DeliveryCask',cask)]:
        create().export('SM_'+name,out)
