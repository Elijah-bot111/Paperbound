"""祖母的阁楼以厘米建造，门窗与桁架有真实厚度，窗外风景位于屋子外面。"""
from pathlib import Path
import sys,random,math
import bpy
from mathutils import Vector

src=Path(__file__).resolve().parent
out=src/'AtticJoinery';out.mkdir(exist_ok=True)
sys.path[:0]=[str(src),str(src.parents[1]/'Saved/MillWork/lib')]
from make_inquiry_props import Prop
from attic_pigments import palette,outdoors,paint

rng=random.Random(883);tau=math.tau

class Painted(Prop):
    def __init__(self,colors):
        super().__init__();self.colors=colors
    def face(self,pts,mat,uv=None):
        pts=[Vector(p) for p in pts];i=len(self.v)
        self.v.extend((p.x/100,-p.y/100,p.z/100) for p in pts)
        self.f.append(tuple(reversed(range(i,i+len(pts)))))
        if uv is None:
            if len(pts)==4: uv=[(0,1),(1,1),(1,0),(0,0)]
            else:uv=[(.5+.46*math.cos(tau*j/len(pts)),.5+.46*math.sin(tau*j/len(pts))) for j in range(len(pts))]
        cell=self.colors.index(mat);col=cell%4;row=cell//4
        self.uv.append([((col+.014+.972*u)/4,1-(row+.014+.972*v)/4) for u,v in reversed(uv)])

    def beam(self,a,b,width,depth,wood='beam',guide=None):
        """木料纹路沿榫头到榫头铺展，斜梁、窗棂、门板也使用同一木作工法。"""
        a,b=Vector(a),Vector(b);along=(b-a).normalized()
        up=Vector(guide or ((0,0,1) if abs(along.z)<.85 else (1,0,0)))
        cross=(up-along*up.dot(along)).normalized();side=along.cross(cross).normalized()
        w,h=width/2,depth/2;t=min(.85,w*.13,h*.13)
        ring=[(-w+t,-h),(w-t,-h),(w,-h+t),(w,h-t),(w-t,h),(-w+t,h),(-w,h-t),(-w,-h+t)]
        ra=[a+side*s+cross*v for s,v in ring];rb=[b+side*s+cross*v for s,v in ring]
        u0,v0=rng.uniform(.01,.16),rng.uniform(.01,.32)
        for j in range(8):
            k=(j+1)%8
            self.face([ra[j],rb[j],rb[k],ra[k]],wood,[(u0,v0),(.98,v0),(.98,.97),(u0,.97)])
        self.face(ra,wood);self.face(rb[::-1],wood)

room=Painted(palette);cloth=Painted(palette);view=Painted(outdoors)
X0,X1=-635.,389.; Y=409.; EAVE,RIDGE=252.,486.
def roof(y):return RIDGE-(RIDGE-EAVE)*abs(y)/Y

# 地板接缝错开，宽窄略有变化。封底阻止缝里看见窗外的天色。
room.face([(X0,-Y,-1.8),(X1,-Y,-1.8),(X1,Y,-1.8),(X0,Y,-1.8)],'beam')
y=-Y
while y<Y-.01:
    span=min(rng.uniform(18,25),Y-y);x=X0
    while x<X1-.01:
        end=min(X1,x+rng.uniform(130,240)); t=.19
        k=rng.choice(['floorA','floorA','floorB','floorC']);offset=rng.uniform(.02,.2)
        room.face([(x+t,y+t,-.18),(end-t,y+t,-.18),(end-t,y+span-t,-.18),(x+t,y+span-t,-.18)],k,
                  [(offset,.04),(.98,.04),(.98,.96),(offset,.96)])
        if rng.random()<.25 and end<X1-10:
            for dy in (4,span-4):room.ell(end-2.1,y+dy,-.15,.63,.63,.16,'iron',steps=8)
        x=end
    y+=span

def wall_panel(y,a,b,low,high,mat='lime'):
    if b>a and high>low:
        room.face([(a,y,low),(b,y,low),(b,y,high),(a,y,high)],mat)
def side_panel(x,a,b,low,high,mat='lime'):
    if b>a and high>low:
        room.face([(x,a,low),(x,b,low),(x,b,high),(x,a,high)],mat)

# 镶木墙裙上方是磨平的灰泥，窗洞本身留空。
for side in (-1,1):
    y=side*Y;inside=y-side*1.1
    left,right,base,top=(74,290,86,225) if side==-1 else (78,218,87,227)
    for a,b,lo,hi in [(X0,left,0,EAVE),(right,X1,0,EAVE),(left,right,0,base),(left,right,top,EAVE)]:
        wall_panel(y,a,b,lo,hi)
    for zz,w,d in [(6,5.8,12),(41,4,3.5),(46,5.8,5)]:
        room.beam((X0,inside,zz),(X1,inside,zz),w,d,'beam' if zz<10 else 'lightwood')
    for x in range(-612,390,65):
        room.beam((x,inside,10),(x,inside,41),2.8,3,'lightwood',(0,1,0))
    room.beam((X0,y-side*2,EAVE-4),(X1,y-side*2,EAVE-4),14,14)
for x in (X0,X1):
    inside=x+(1 if x==X0 else -1)*1.8
    # 前山墙的灰泥在门框后收止；门缝内另有深棕色闭合面。
    if x==X0:
        for a,b,lo,hi in [(-Y,19,0,EAVE),(129,Y,0,EAVE),(19,129,200,EAVE)]:side_panel(x,a,b,lo,hi)
        side_panel(x-5,17,131,0,204,'beam')
    else:side_panel(x,-Y,Y,0,EAVE)
    room.face([(x,-Y,EAVE),(x,Y,EAVE),(x,0,RIDGE)],'ochre')
    for a,b in ([(-Y,19),(129,Y)] if x==X0 else [(-Y,Y)]):
        room.beam((inside,a,6),(inside,b,6),6,12,'beam')
        room.beam((inside,a,47),(inside,b,47),6,4,'lightwood')
    room.beam((inside,-Y,246),(inside,Y,246),13,13)
    room.beam((inside,0,252),(inside,0,480),16,18)
    for side in (-1,1):
        room.beam((inside,side*296,252),(inside,side*114,410),12,13)

# 成组的倾斜顶板完整覆盖坡面；屋脊纵梁、檩条、斜撑投下不同深度的阴影。
for side in (-1,1):
    n=21
    # 顶板间隙后仍有连续的木屋面；细缝只会显出深木色，不能漏出天光。
    room.face([(X0-4,0,RIDGE+2.5),(X1+4,0,RIDGE+2.5),(X1+4,side*(Y+3),roof(Y+3)+2.5),
               (X0-4,side*(Y+3),roof(Y+3)+2.5)],'beam')
    for j in range(n):
        ya=side*(j*Y/n);yb=side*((j+1)*Y/n)
        x=X0
        while x<X1:
            ex=min(X1,x+rng.uniform(231,412));a=ya+side*.13;b=yb-side*.13;uv0=rng.uniform(.015,.18)
            room.face([(x,a,roof(a)+1),(ex,a,roof(a)+1),(ex,b,roof(b)+1),(x,b,roof(b)+1)],
                      rng.choice(['roof','roof','roof','floorB']),[(uv0,.04),(.97,.04),(.97,.98),(uv0,.98)])
            x=ex
    room.beam((X0,side*220,roof(220)-8),(X1,side*220,roof(220)-8),16,14,'beam')
room.beam((X0,0,477),(X1,0,477),21,20,'beam')
for ix,x in enumerate((-620,-390,-159,73,300,381)):
    for s in (-1,1):
        room.beam((x,s*402,-2),(x,s*402,250),17,18,'beam')
        room.beam((x,s*408,247),(x,s*1.5,480),15,18,'beam',(1,0,0))
        # 插入墙柱与檩条的弧形肘撑，分三段保留刨削转折。
        curve=[(x,s*399,167),(x,s*382,204),(x,s*353,243),(x,s*291,297)]
        for j in range(3):room.beam(curve[j],curve[j+1],12,12-j,'beam',(1,0,0))
    if ix in (0,2,4,5):
        room.beam((x,-205,353),(x,205,353),13,14,'beam',(1,0,0))
        room.beam((x,0,356),(x,0,478),10,11,'lightwood')
        for s in (-1,1):room.beam((x,s*103,357),(x,s*10,420),8.5,9,'beam',(1,0,0))
        for yy in (-171,171,0):room.ell(x-7.1,yy,354,.75,1.45,1.45,'brass',steps=9)

# 左侧采光窗以深色外框、浅木内扇和可见的窗洞侧壁形成景深。
wy=-Y;lo,hi=74.,290.
for x in (lo,hi):
    room.beam((x,wy,83),(x,wy,229),13,15,'beam',(0,1,0))
for z in (84,225):room.beam((lo-5,wy,z),(hi+5,wy,z),16,11,'beam')
room.beam((lo-13,wy+6,82),(hi+14,wy+6,82),29,6,'lightwood')
for x in (lo+4,lo+72,lo+144,hi-4):room.beam((x,wy-3,89),(x,wy-3,221),5.1,4.1,'lightwood',(0,1,0))
for z in (91,151,219):room.beam((lo+4,wy-3,z),(hi-4,wy-3,z),5.2,4.4,'lightwood')
for x in (lo+36,lo+108,lo+180):room.beam((x,wy-3,91),(x,wy-3,220),2.4,2.3,'lightwood',(0,1,0))
# 开启的一片内窗扇呈真实夹角，轻微越出窗台，视线从格窗直接投向树和远山。
for z in (92,216):room.beam((lo+3,wy+1,z),(lo+38,wy+25,z),3.0,3.5,'lightwood')
room.beam((lo+38,wy+25,92),(lo+38,wy+25,216),3.2,3.5,'lightwood',(0,1,0))
room.beam((lo+3,wy+1,151),(lo+38,wy+25,151),2.4,2.8,'lightwood')

cx,cz,rad=148.,157.,57.
for j in range(64):
    a=tau*j/64;b=tau*(j+1)/64
    def ringpoint(theta,r,y):return cx+math.cos(theta)*r,y,cz+math.sin(theta)*r
    def corner(theta):
        return ringpoint(theta,70/max(abs(math.cos(theta)),abs(math.sin(theta))),Y)
    room.face([corner(a),corner(b),ringpoint(b,rad,Y),ringpoint(a,rad,Y)],'lime')
    for ra,rb,ya,yb,mat in [(rad+5,rad-1,Y,Y-7,'beam'),(rad-1,rad-5,Y-7,Y-7,'lightwood'),(rad-5,rad-5,Y-7,Y+6,'beam')]:
        room.face([ringpoint(a,ra,ya),ringpoint(b,ra,ya),ringpoint(b,rb,yb),ringpoint(a,rb,yb)],mat)
room.beam((cx-rad+4,Y-2,cz),(cx+rad-4,Y-2,cz),4.2,4.8,'lightwood')
room.beam((cx,Y-2,cz-rad+4),(cx,Y-2,cz+rad-4),4.2,4.8,'lightwood',(0,1,0))
room.beam((cx-70,Y-5,cz-rad-7),(cx+70,Y-5,cz-rad-7),22,5,'lightwood')

# 背面的实木门带横撑、门框、手锻合页与拇指锁扣。两边的窄墙板有实物阴影。
for i in range(9):
    yy=19.5+12.1*i
    room.beam((X0+1,yy+6,2),(X0+1,yy+6,196),11.8,4,'green',(1,0,0))
for yy in (16,132):room.beam((X0+4,yy,-1),(X0+4,yy,211),13,15,'beam',(1,0,0))
room.beam((X0+4,10,205),(X0+4,138,205),16,12,'beam')
for z in (24,164):
    room.beam((X0+4,21,z),(X0+4,124,z),3.1,9,'lightwood',(0,0,1))
    room.beam((X0+7,96,z),(X0+7,129,z),1.6,3.5,'iron')
    for yy in (102,122):room.ell(X0+8,yy,z,.75,.9,.9,'brass',steps=12)
room.beam((X0+4,29,29),(X0+4,118,158),9,4,'lightwood',(1,0,0))
room.ell(X0+5,33,96,1.7,3.0,6.5,'iron')
room.line([(X0+6,34,100),(X0+11,34,104),(X0+13,39,106),(X0+10,47,103),(X0+8,48,99)],1.15,'brass',9)
room.beam((X0+8,13,1.3),(X0+8,135,1.3),24,3.6,'lightwood')
# 门扇上部的邮差玫瑰与木匠削出的双圈边，呼应祖母书页上的压花。
for rad,thick,mat in [(17,1.35,'lightwood'),(14.2,.6,'brass')]:
    room.line([(X0+4.6,74+rad*math.cos(tau*i/48),143+rad*math.sin(tau*i/48)) for i in range(49)],thick,mat,7)
for i in range(8):
    a=i*tau/8
    def petal(r,b):
        return X0+5.1,74+r*math.cos(a)+b*math.sin(a),143+r*math.sin(a)-b*math.cos(a)
    room.face([petal(1,0),petal(6.4,2.7),petal(12,0),petal(6.4,-2.7)],'lightwood')
room.ell(X0+5.5,74,143,1.1,2.1,2.1,'brass')
for yy in (11,137):
    room.ell(X0+12.1,yy,202,1.4,2,2,'brass',steps=10)

def drape(wall,centre,side,top,bottom,span):
    # 窗帘上缘有褶，系带收腰，下摆弧形展开。刺绣条只在下缘出现。
    n,m=18,20
    def at(i,j):
        u=i/n;t=j/m
        pinch=math.exp(-((t-.62)/.17)**2)
        width=span*(1-.66*pinch-.12*t)
        x=centre+side*(span*.20*pinch)+(u-.50)*width
        dy=6+4.5*math.cos(tau*(u*4.1+.12*t))*(1-.54*pinch)+3*math.sin(math.pi*t)
        y=wall-math.copysign(dy,wall)
        z=top+(bottom-top)*t+(2.1*math.sin(u*tau*2)+1.5*u)*t**7
        return (x,y,z)
    for i in range(n):
        for j in range(m):
            cloth.face([at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)],'embroidery',
                       [(i/n,j/m),((i+1)/n,j/m),((i+1)/n,(j+1)/m),(i/n,(j+1)/m)])
    for j in (12,13):cloth.line([at(i,j) for i in range(n+1)],.64,'brass',6)
    knot=at(n//2,13);xx,yy,zz=knot
    cloth.line([knot,(xx+side*3,yy-math.copysign(2,wall),zz-4),(xx+side*5,yy,zz-11)],.55,'brass',7)
    cloth.ell(xx+side*5,yy,zz-12.4,1.35,1.15,2.65,'brass',steps=10)
# 只有右侧圆窗挂窗帘；左侧方窗在参考图里只有绿藤和窗台花盆，没有帘布。
for wall,cen,span,width,top,bottom in [(Y,148,140,37,231,76)]:
    # 帘杆托架向室内伸过梁柱，不能让帘布陷在窗侧的木柱里。
    rail=wall-math.copysign(24,wall)
    cloth.stick((cen-span/2-7,rail-math.copysign(8,wall),top+1),(cen+span/2+7,rail-math.copysign(8,wall),top+1),1.7,'beam')
    for sign in (-1,1):
        x=cen+sign*(span/2-6)
        mount=cen+sign*(span/2+3)
        cloth.stick((mount,wall,top-1),(mount,rail-math.copysign(8,wall),top+1),1.15,'brass',1.3)
        cloth.ell(cen+sign*(span/2+9),rail-math.copysign(8,wall),top+1,2.8,2.4,2.4,'brass')
        drape(rail,x,sign,top,bottom,width)

# 窗框上的绿藤有前后两层叶片，每片折出叶脊；墙上保留可辨识的灰泥与木梁。
def ivy(x,y,z,length,angle):
    pts=[]
    for j in range(24):
        t=j/23;pts.append((x+length*math.cos(angle)*t+4*math.sin(t*9),
                           y+3*math.sin(t*7+.2),z+length*math.sin(angle)*t+6*math.sin(t*8+.5)))
    cloth.line(pts,.65,'ivy',7)
    for j,(xx,yy,zz) in enumerate(pts[2:]):
        s=(-1)**j;dx=s*rng.uniform(3,6);dz=rng.uniform(-4,3);off=Vector((xx,yy,zz));tip=off+Vector((dx*1.6,2,dz-5))
        mid=off.lerp(tip,.47)+Vector((0,1.6,0))
        a=mid+Vector((1.7,0,2.2));b=mid-Vector((1.7,0,2.2))
        cloth.face([off,a,tip,mid],'ivy');cloth.face([off,mid,tip,b],'green')
ivy(57,-396,232,72,-1.46);ivy(59,-391,229,71,-.16);ivy(52,-397,220,46,-1.64)

# 真正位于窗外的乡野。远山、树冠和村舍具有不同距离，左右探身时会发生视差。
for j in range(64):
    a,b=tau*j/64,tau*(j+1)/64
    def skyedge(t,z):return (4650*math.cos(t),4650*math.sin(t),z)
    view.face([skyedge(a,-1450),skyedge(b,-1450),skyedge(b,2600),skyedge(a,2600)],
              'sky',[(.01,.99),(.99,.99),(.99,.01),(.01,.01)])
view.face([(-4800,-4800,-400),(4800,-4800,-400),(4800,4800,-400),(-4800,4800,-400)],'hillFar')
for sign in (-1,1):
    def yt(d):return sign*d
    for layer,(dy,z0,amp,fx,mat) in enumerate([(2610,184,130,.0018,'hillFar'),(1890,127,112,.0024,'hill'),(1280,62,69,.0038,'meadowSun')]):
        knots=[]
        for j in range(74):
            x=-3600+j*100;z=z0+amp*(.49*math.sin(x*fx+layer*1.8)+.36*math.cos(x*fx*1.9+sign)+.22*math.sin(x*.009+2))
            knots.append((x,yt(dy+32*math.sin(x*.003)),z))
        for a,b in zip(knots,knots[1:]):
            view.face([(a[0],a[1],-400),(b[0],b[1],-400),b,a],mat)
    # 邻近草坡下沉至窗台以下，低树梢与乡间屋顶穿过远山线。
    view.face([(-2200,yt(455),-130),(2200,yt(455),-130),(2200,yt(1400),82),(-2200,yt(1400),82)],'meadow')
    for j in range(22):
        x=-1500+j*142+rng.uniform(-41,41);distance=rng.uniform(750,1280)
        base=-130+(distance-455)*.22;h=rng.uniform(105,195); yy=yt(distance)
        view.stick((x,yy,base-5),(x+3,yy,base+h*.80),4.5,'bark',2.5,9)
        for k in range(8):
            a=k*2.399;radius=25+rng.uniform(-9,10)
            xx=x+math.cos(a)*radius;yyy=yy+math.sin(a)*radius;zz=base+h*.70+rng.uniform(-18,23)
            view.ell(xx,yyy,zz,rng.uniform(29,51),rng.uniform(25,42),rng.uniform(26,49),
                     rng.choice(['olive','pine','leaf','tip','gold']),a,12)
    for j in range(5):
        x=-720+j*343+sign*64;dy=yt(1410+j%2*110);z=57
        view.box(x,dy,z,76,49,38,'house',1.5)
        for s in (-1,1):
            view.face([(x-42,dy+s*30,z+38),(x+42,dy+s*30,z+38),(x+42,dy,z+64),(x-42,dy,z+64)],'tile')
        for ex in (-1,1):view.face([(x+ex*38,dy-25,z+38),(x+ex*38,dy+25,z+38),(x+ex*38,dy,z+62)],'house')
        for dx in (-19,0,20):view.box(x+dx,dy-sign*25,z+12,8,1.8,13,'window',.5)

paint(out)
for ob,name in [(room,'SM_GrandmotherAttic'),(cloth,'SM_AtticNeedlework'),(view,'SM_WindowHills')]:ob.export(name,out)
