"""为祖母的书房建造可侧看、可绕行的木作家具和装订用具，局部单位为厘米。"""
import math
from pathlib import Path
import random
import sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from make_inquiry_props import Prop, lamp, wicker
out=here/'Furnishings'
out.mkdir(exist_ok=True)
rng=random.Random(4741)

def leg(p,x,y,z,height,r=4.4):
    p.turn((x,y,z),(x,y,z+height),[(0,r*.91),(.04,r),(.08,r*.86),(.14,r*.59),(.49,r*.85),(.54,r*1.12),(.59,r*.80),(.69,r*.71),(.74,r*1.04),(.82,r*1.1),(1,r*.92)],'oak',12)

def jug(p,x,y,z,h,r,mat,handle=True):
    p.turn((x,y,z),(x,y,z+h),[(0,r*.55),(.06,r*.66),(.15,r*.84),(.47,r),(.69,r*.88),(.83,r*.44),(.92,r*.43),(.96,r*.55),(1,r*.53)],mat,22)
    p.turn((x,y,z+h),(x,y,z+h+.06),[(0,.40*r),(1,.40*r)],'dark',20)
    if handle:
        p.line([(x,y+r*(.48+.79*math.sin(a)),z+h*(.64+.23*math.cos(a))) for a in np.linspace(0,math.pi,13)],max(.6,r*.123),mat,8)
    for t in (.21,.64):
        r0=r*(.9 if t<.3 else .92)
        p.turn((x,y,z+h*t),(x,y,z+h*t+.7),[(0,r0),(1,r0)],'plank' if mat!='linen' else 'teal',20)

def brass_pull(p,x,y,z):
    p.box(x,y,z-1.9,1.2,8,4,'copper',.7)
    p.line([(x-.7-3*math.sin(a),y+3.2*math.cos(a),z-1.4*math.sin(a)) for a in np.linspace(0,math.pi,11)],.65,'brass',7)

def drawer(p,x,y,z,w,h):
    p.box(x,y,z,4,w,h,'oak',1.1)
    p.box(x-2.2,y,z+2.2,1.6,w-6,h-4.4,'plank',.65)
    brass_pull(p,x-3.2,y,z+h*.55)

def upright(p,x,y,z,d,w,h,color,style,lean=0.):
    # 书脊向过道鼓起，后侧显出书口，两片硬皮包住有厚度的页芯。
    start=len(p.v)
    p.box(x+d*.5,y,z+.50,d-.95,w-.9,h-1.1,'linen',.32)
    for side in (-1,1):p.box(x+d*.5-.2,y+side*(w*.5-.18),z,d+.8,.46,h,color,.18)
    shape=[(x-.72,y,z),(x-.42,y-w*.28,z),(x+.48,y-w*.51,z),(x+1.05,y-w*.48,z),(x+1.05,y+w*.48,z),(x+.48,y+w*.51,z),(x-.42,y+w*.28,z)]
    p.joined([shape,[(px,py,pz+h) for px,py,pz in shape]],color)
    for t in ((.12,.23,.83,.91) if style%3==0 else (.17,.80,.87)):
        for gap in (0,.55) if style%2==0 else (0,):
            p.box(x-.68,y,z+h*t+gap,.6,w*.83,.48,'brass',.16)
    if style%3!=2:
        p.box(x-.77,y,z+h*.48,.62,w*.68,h*.13,'dark',.2)
        for j in range(2):p.box(x-1.1,y,z+h*(.52+.037*j),.19,w*(.43-.12*j),.32,'reed',.08)
    if lean:
        c=math.cos(lean);s=math.sin(lean)
        for i in range(start,len(p.v)):
            px,py,pz=p.v[i];dy=-py*100-y;dz=pz*100-z
            p.v[i]=(px,-(y+dy*c+dz*s)/100,(z+dz*c-dy*s)/100)

colors=('leather','teal','moss','dark','rose','copper')
def stack(p,x,y,z,d=25,w=18,n=3):
    for j in range(n):
        xx=x+1.1*math.sin(j);yy=y+1.6*math.cos(j*1.8)
        color=colors[(j+int(abs(y)))%len(colors)]
        h=2.7+.55*((j+1)%3)
        p.box(xx,yy,z,d+1,w+1,.55,color,.25);p.box(xx+.3,yy,z+.5,d-.3,w-.2,h,'linen',.3)
        p.box(xx,yy,z+h+.46,d+1,w+1,.6,color,.23)
        p.box(xx-d*.5,yy,z+.5,1.1,w+.8,h+.4,color,.39);z+=h+1.06
    return z

def arc_panel(p,x0,x1,ys,z0,zfun,mat,n=28):
    # 拱形背板：每个截面从固定高度 z0 顶到拱背。
    rings=[]
    for i in range(n+1):
        y=ys[0]+(ys[1]-ys[0])*i/n
        rings.append([(x0,y,zfun(y)),(x1,y,zfun(y)),(x1,y,z0),(x0,y,z0)])
    p.joined(rings,mat,True,True)

def arc_board(p,x0,x1,ys,zfun,thick,mat,n=28):
    # 拱顶板：贴着拱背的一条等厚板。
    rings=[]
    for i in range(n+1):
        y=ys[0]+(ys[1]-ys[0])*i/n
        z=zfun(y)
        rings.append([(x0,y,z),(x1,y,z),(x1,y,z-thick),(x0,y,z-thick)])
    p.joined(rings,mat,True,True)

def shelves(side):
    p=Prop();w=115 if side==1 else 124
    arch=side==1
    top=190 if arch else 222          # 最高一层搁板
    body=top+5                        # 侧板与背板顶端
    for x in (-17,17):
        for y in (-w*.5+7,w*.5-7):leg(p,x,y,0,13,5.0)
    p.box(0,0,12,48,w,5.4,'dark')
    p.box(16.8,0,17,5,w-4,body-21,'dark')
    for y in (-w*.5+2,w*.5-2):
        p.box(0,y,17,44,4,body-17,'oak')
        p.box(-21.3,y,18,4.2,6,body-21,'plank',.75)
        for z in (55,top-12):p.box(-21,y,z,6.6,7.6,3,'oak',.8)
    for z in ((17,48,86,124,162,190) if arch else (17,48,86,124,162,190,222)):
        p.box(0,0,z,45,w-1,3,'oak',.55)
        p.box(-22.4,0,z-.85,3.1,w+1,4,'plank',.65)
    for y in (-w*.24,w*.24):drawer(p,-21,y,23,w*.45,20)
    caps=(30,30,30,22,24)
    for i,z in enumerate((51,89,127,165) if arch else (51,89,127,165,193)):
        left=-w*.5+7;end=w*.5-7
        if i==(1 if side==1 else 2):
            stack(p,-1,left+16,z,n=3);left+=34
            jug(p,0,end-9,z,19,7,'teal');end-=21
        if i==3 and side==2:
            stack(p,1,end-14,z,n=4);end-=32
        while left<end-5:
            width=rng.uniform(3.5,7.4)
            height=rng.uniform(16,caps[i])
            if left+width>end:break
            lean=.14 if end-left-width<10 and i%2==0 else 0
            upright(p,rng.uniform(-15,-9),left+width*.5,z, rng.uniform(15,21),width,height,rng.choice(colors),rng.randrange(6),lean)
            left+=width+.65+(3.3 if lean else 0)
    if arch:
        # 拱形顶：拱内背板、拱顶板和前缘圆线脚，拱内再放一层随弧降低的书。
        a=w*.5-2;zs=193;rise=36
        ztop=lambda y: zs+rise*(1-(y/a)**2)
        arc_panel(p,14.3,19.3,(-a,a),zs-1,ztop,'dark')
        arc_board(p,-22.4,19.3,(-a,a),lambda y:ztop(y)+2,4,'oak')
        p.line([(-22.6,y,ztop(y)-1.5) for y in np.linspace(-a,a,31)],2.7,'oak',10)
        p.box(0,0,zs,44,4,34,'oak')
        p.ell(-23.6,0,ztop(0)-.5,1.3,4.2,4.2,'brass',steps=14)
        # 从中隔板向两侧排书，越靠拱脚越矮，装不下的位置留给背板。
        for sign in (-1,1):
            left=3.5;end=a-5
            while left<end-5:
                width=rng.uniform(3.5,7.4)
                if left+width>end:break
                yc=sign*(left+width*.5)
                height=min(rng.uniform(16,27),ztop(yc)-zs-8)
                if height<9:break
                lean=.14 if end-left-width<10 else 0
                upright(p,rng.uniform(-15,-9),yc,zs,rng.uniform(15,21),width,height,rng.choice(colors),rng.randrange(6),lean)
                left+=width+.65+(3.3 if lean else 0)
    else:
        # 高书架用平顶檐口加铜饰，柜顶留在横梁之下。
        p.box(0,0,224,49,w+5,4,'dark');p.box(.4,0,228,50,w+7,3.4,'plank')
        p.plaque(-23,0,229,[(-4.4,2.6),(0,6.4),(4.4,2.6),(0,0)],.8,'brass')
    return p

def scrollbasket():
    # 立在书架旁的藤篮，插着几卷高低不一的纸卷。
    p=Prop();wicker(p,0,0,0,17,13,40,handle=False)
    for x,y,lean,length in [(-3,-7,.05,64),(2,6,-.04,70),(-1,1,.02,76),(3,-5,-.08,58),(0,9,.07,66)]:
        top=(x+lean*length,y+lean*length*.4,length)
        p.turn((x,y,8),top,[(0,2.4),(.03,2.8),(.97,2.8),(1,2.5)],'linen',14)
        p.turn(top,(top[0]+lean*1.4,top[1]+lean*.6,top[2]+1.4),[(0,2.0),(1,1.9)],'reed',12)
        for t in (.32,.74):
            base=(x+lean*length*t,y+lean*length*.4*t,8+(length-8)*t)
            p.turn(base,(base[0]+lean*1.6,base[1]+lean*.7,base[2]+1.6),[(0,3.0),(1,3.0)],'rose',12)
    return p

def parcels(p,x,y,z,w=24):
    p.box(x,y,z,w*.74,w,9,'linen',1.5)
    p.box(x,y,z+9,w*.74+1.,1.15,.35,'reed',.1);p.box(x,y,z+9,1,w,.4,'reed',.1)
    p.ell(x-2,y,z+9.5,2.6,2.1,.7,'rose',steps=9)

def backbench():
    p=Prop()
    for y in (-70,-29,29,70):
        for x in (-16,16):leg(p,x,y,0,13,4)
    p.box(0,0,12,47,155,5,'dark');p.box(0,0,17,43,151,50,'dark')
    for row in range(2):
        for col in (-1,0,1):drawer(p,-21.5,col*48,18+row*21,45,19)
    p.box(-.5,0,67,51,157,5,'plank',1.15)
    for z in (116,157):
        for y in (-53,53):
            p.box(19,y,z-13,5,4,13,'oak')
            p.stick((16,y,z-12),(-1,y,z),2,'oak',2)
        p.box(8,0,z,33,149,3.5,'oak')
    parcels(p,-1,-40,72,29);stack(p,-3,46,72,n=4)
    # 手摇压书机的立柱、螺杆、压板和横柄。
    p.box(-1,1,72,21,36,3,'dark')
    for y in (-14,14):p.stick((1,y,75),(1,y,101),1.9,'iron',n=10)
    p.box(1,0,98,8,34,3,'oak')
    p.box(0,0,83,21,26,3,'oak')
    p.stick((0,0,86),(0,0,110),1.5,'iron',n=12)
    for k in range(7):
        p.turn((0,0,91+2*k),(0,0,92+2*k),[(0,2),(1,1.6)],'brass',10)
    p.stick((0,-11,110),(0,11,110),1.35,'oak')
    jug(p,3,-52,119.5,21,9,'teal')
    parcels(p,5,-1,119.5,30);parcels(p,6,2,129,25)
    jug(p,3,47,119.5,17,7,'linen')
    stack(p,7,-41,160.5,n=4)
    p.box(6,3,160.5,20,33,14,'leather');p.box(6,3,174.5,20.8,34,2,'oak')
    brass_pull(p,-4.8,3,167)
    jug(p,5,45,160.5,17,7.4,'teal')
    for i in range(10):
        a=i*2.4;end=(5+7*math.cos(a),45+7*math.sin(a),181+1.3*(i%4))
        p.stick((5,45,175),end,.37,'moss',.18,7)
        for j in range(5):p.ell(end[0]+1.3*math.cos(j*1.25),end[1]+1.3*math.sin(j*1.25),end[2],1.25,.78,.68,'rose' if i%2 else 'linen',j*1.25,8)
    return p

def workdesk():
    p=Prop()
    for x in (-24,24):
        for y in (-49,49):leg(p,x,y,0,50,3.5)
    for x in (-24,24):p.stick((x,-49,14),(x,49,14),2.1,'oak')
    p.stick((-24,0,14),(24,0,14),2,'oak')
    p.box(0,0,44,56,106,8,'oak')
    for y in (-27,27):drawer(p,-28,y,44,48,6)
    for i in range(4):p.box(-22.5+i*15,0,52,14.9,116,4,'plank',.55)
    stack(p,7,-39,56,17,22,2)
    p.turn((13,38,56),(13,38,65),[(0,3.1),(.12,4.3),(.65,4.),(.73,2.2),(1,2.25)],'teal',12)
    p.line([(13,38,64),(14,38.5,71),(17,39,80)],.43,'reed')
    for i in range(9):
        x=14+i*.35;z=69+i*1.25
        p.face([(x,39,z),(x+.8,37,z+3),(x+1.2,36.4,z+4.8),(x+.5,39,z+2)],'linen')
        p.face([(x,39,z),(x+.6,39,z+1.7),(x+.3,42,z+4),(x,41,z+2)],'linen')
    return p

def book(sides=(-1,1)):
    p=Prop()
    for side in sides:
        p.box(0,side*9,.0,26.6,18,1.2,'teal',.65)
        for j in range(5):
            z=1.12+.34*j
            p.box(0,side*8.65,z,24.8,16.4,.45,'linen' if j%2==0 else 'reed',.2)
        for x in (-8,-5,-2,1,4,7):p.box(x,side*9,3.04,.18,8.9-(x%3),.10,'oak',.07)
    if 1 in sides:
        p.stick((-13.4,0,1),(13.4,0,1),1.05,'leather')
        p.line([(-4,0,3.2),(-10,0,3.2),(-12,.5,2),(-14,1,.8),(-16,1.2,-.4)],.5,'rose')
    return p
def leaf():
    p=Prop()
    for j in range(8):
        a=j/8;b=(j+1)/8
        def y(t):return t*16.2
        def z(t):return .3+1.9*math.sin(math.pi*t)
        p.face([(-12,y(a),z(a)),(-12,y(b),z(b)),(12,y(b),z(b)),(12,y(a),z(a))],'linen')
        p.face([(12,y(a),z(a)-.06),(12,y(b),z(b)-.06),(-12,y(b),z(b)-.06),(-12,y(a),z(a)-.06)],'linen')
        if j in (2,3,4,5):
            for x in (-7,-4,0,3,7):p.face([(x,y(a),z(a)+.04),(x+.20,y(a),z(a)+.04),(x+.20,y(b),z(b)+.04),(x,y(b),z(b)+.04)],'oak')
    return p

def readinglamp():
    p=Prop()
    p.turn((0,0,0),(0,0,9),[(0,12),(.19,12.2),(.4,10.6),(.59,9.8),(.63,6.8),(1,4.2)],'copper',22)
    p.turn((0,0,9),(0,0,61),[(0,3.8),(.06,4.6),(.13,2.8),(.48,2),(.88,2.8),(.93,4),(1,3.6)],'oak',16)
    lamp(p,0,0,60,27,10.4)
    return p

def windowstation():
    p=Prop()
    for x in (-13,13):
        for y in (-30,30):leg(p,x,y,0,49,2.5)
    p.box(0,0,44,28,62,7,'oak');p.box(0,0,50.4,34,71,3.1,'plank',.55)
    return p
def export_book_halves():
    for side,label in ((-1,'L'),(1,'R')):
        book((side,)).export('SM_Volume'+label,out)

if __name__=='__main__':
    export_book_halves()
    import os
    if not os.environ.get('ONLY_BOOK_HALVES'):
        for label,p in [('BookcaseLeft',shelves(1)),('BookcaseRight',shelves(2)),('Bindery',backbench()),('WritingDesk',workdesk()),('GrandmaVolume',book()),('LooseLeaf',leaf()),('ReadingLamp',readinglamp()),('WindowConsole',windowstation()),('ScrollBasket',scrollbasket())]:
            p.export('SM_'+label,out)
        
