"""生成可独立编辑的磨坊、榫接木门、溪桥、地貌与配景。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_shapes import *
R=random
beam='6A4939'; wood='A87148'; rim='CEAB73'; plaster='E8CF9D'; shade='A7846D'
tiles=['AC624B','B76951','C7835D','A55D4B','D49167']
stone=['9B9783','B1AA94','BAB398','8E9389','C3B49B']
greens=['788650','889653','9BA358','687C4B','AAB366','79944E']
def creek(x):return -555+.055*x+31*sin(x/210)
def terrain(x,y):
    bank=abs(y-creek(x))
    base=-23*(1-max(0,min(1,(bank-32)/28)))
    hill=max(0,min(1,(x-385)/800))
    return base+hill*hill*(170+28*sin(y/320))+max(0,(abs(y)-680)/100)*10
def path_y(x):return 8+130*sin((x+60)/280)+.10*x
# 让可走的前庭保持平整，远端地形从土路缓缓抬升。
g=Model('Meadow')
v=[];f=[];colors=[]; nx=101;ny=91
for i in range(nx):
    x=-1300+35*i
    for j in range(ny):
        y=-1550+35*j
        z=terrain(x,y)
        v.append((x,y,z-1.1))
for i in range(nx-1):
    for j in range(ny-1):
        k=i*ny+j;f.append((k,k+ny,k+ny+1,k+1))
        x,y,_=v[k]; band=sin(x*.005)+.8*cos(y*.007)+.4*sin((x+y)*.016)
        colors.append(['8F9D61','919F62','95A267','99A668','9FAA6B'][max(0,min(4,int(band+2.3+R.uniform(-.3,.3))))])
g.poly(v,f,colors);g.finish()
def strip(model,steps,color):
    v=[pt for pair in steps for pt in pair];model.poly(v,[(i,i+2,i+3,i+1) for i in range(0,len(v)-2,2)],color)
ground=Model('Footpaths')
def ribbon(points,color):
    steps=[]
    for i,(x,y,w) in enumerate(points):
        prev=points[max(0,i-1)];nxt=points[min(len(points)-1,i+1)]
        vec=Vector((nxt[0]-prev[0],nxt[1]-prev[1])).normalized();dx,dy=-vec.y*w,vec.x*w
        steps.append([(x-dx,y-dy,terrain(x-dx,y-dy)+1.6),(x+dx,y+dy,terrain(x+dx,y+dy)+1.6)])
    strip(ground,steps,color)
ribbon([(x,path_y(x),72+10*sin(x*.006)) for x in range(-750,1550,24)],'CAA97B')
ribbon([(610+15*sin(t/70),t,42) for t in range(-650,145,14)],'C9AA7E')
ribbon([(230+t*.37,t,35) for t in range(0,475,13)],'C9AD81')
for i in range(590):
    x=R.uniform(-610,1460);y=path_y(x)+R.uniform(-65,65);z=terrain(x,y)+2.3
    ground.oval((x,y,z),(R.uniform(2,6),R.uniform(2,6),R.uniform(.4,1.2)),R.choice(['BA9A70','D7BC92','DECAA3']),7,3)
ground.finish()
water=Model('Brook')
strip(water,[[(x,creek(x)-49,terrain(x,creek(x))+11),(x,creek(x)+49,terrain(x,creek(x))+11)] for x in range(-1360,2260,15)],'729F99')
for i in range(260):
    x=R.uniform(-1250,2140);y=creek(x)+R.uniform(-37,37)
    water.oval((x,y,terrain(x,creek(x))+11.65),(R.uniform(3,17),.8,.35),R.choice(['A7C2AE','89B1A7','BCD0B7']),7,3)
water.finish()
# 砖拱以楔形石块贯穿桥宽，桥面由连续小段构成，便于核对桥洞与落脚点。
bridge=Model('KeystoneBridge',(610,creek(610),max(0,min(1,(610-385)/800))**2*(170+28*sin(creek(610)/320))))
for i in range(17):
    a=pi*i/17+.006;b=pi*(i+1)/17-.006
    def arc(t,outer):return ((76 if outer else 64)*cos(t),-18+(43 if outer else 34)*sin(t))
    side=[arc(a,False),arc(a,True),arc(b,True),arc(b,False)]
    vs=[(x,y,z) for x in (-55,55) for y,z in side]
    bridge.poly(vs,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],R.choice(stone))
for j in range(24):
    y=-120+(j+.5)*10;h=26*max(0,cos(y*pi/240))
    bridge.box((0,y,h-2),(107,10.6,5),R.choice(stone))
    if abs(y)>64:bridge.box((0,y,(h-19)/2),(105,10.6,h+18),R.choice(stone))
    for x in (-53,53):
        bridge.box((x,y,h+4),(8,10.4,9),R.choice(stone))
        bridge.box((x,y,h+9),(11,10.7,3),'CEC3A8')
bridge.finish()
# 山坡磨坊的塔身、轴与风翼分件，转动只作用在翼架。
mx,my=1180,216;base=terrain(mx,my)
mill=Model('FlourMill',(mx,my,base))
mill.rings([(0,0,-42,117,117),(0,0,0,115,115),(0,0,14,116,116),(0,0,171,101,101),(0,0,260,83,83),(0,0,275,86,86)],plaster,32)
for rr,zz,hh in [(114,-7,16),(116,2,7),(113,12,3)]:
    mill.rings([(0,0,zz,rr,rr),(0,0,zz+hh,rr,rr)],stone[1],32)
for i in range(23):
    ang=i*2*pi/23
    mill.tube((113*cos(ang),113*sin(ang),5),(107*cos(ang),107*sin(ang),57),6,5,R.choice(stone),7)
mill.rings([(0,0,267,99,99),(0,0,278,102,102),(0,0,307,74,74),(0,0,345,18,18),(0,0,351,3,3)],tiles[0],32)
for zz,rr in ((274,99),(284,94),(297,82),(311,68),(326,48)):
    mill.rings([(0,0,zz,rr,rr),(0,0,zz+3,rr+1,rr+1)],tiles[2],32)
for y,z in [(-5,49),(-54,157),(37,184)]:
    x=-math.sqrt(max(0,100**2-y*y))
    mill.box((x-5,y,z),(12,28,43),beam)
    mill.box((x-12,y,z+1),(2,19,31),'5E7874')
    mill.box((x-15,y,z+2),(2,2,32),rim);mill.box((x-15,y,z+4),(2,19,2),rim)
for a in range(16):
    t=a*pi/8;mill.tube((103*cos(t),103*sin(t),125),(100*cos(t),100*sin(t),157),3,3,wood,6)
mill.tube((-86,0,247),(-112,0,247),17,13,beam)
# 塔身上层覆以熏红色木瓦，背阴窗与亮灯窗形成明暗变化。
mill.rings([(0,0,94,110,110),(0,0,244,85,85),(0,0,262,85,85)],'A5614E',40)
for j in range(4):
    for i in range(32):
        a=2*pi*(i+.47*(j%2))/32; b=a+2*pi/32*.94
        z=96+j*40; r=110-j*6.3
        mill.poly([(r*cos(a),r*sin(a),z),(r*cos(b),r*sin(b),z),((r-6)*cos(b),(r-6)*sin(b),z+39),((r-6)*cos(a),(r-6)*sin(a),z+39)],[(0,1,2,3)],R.choice(['A86553','AB6954','AF715B']))
for y,z in [(-33,139),(18,205)]:
    x=-math.sqrt(105**2-y*y)-3
    mill.box((x,y,z),(8,22,37),beam);mill.box((x-5,y,z),(3,16,29),'F4CA7F')
    mill.box((x-7,y,z),(2,2,29),wood);mill.box((x-7,y,z+4),(2,16,2),wood)
mill.finish()
rot=Model('Sails',(mx-114,my,base+247))
for i in range(4):
    a=pi*.19+i*pi/2
    def sail(r,t=0):return (0,r*cos(a)-t*sin(a),r*sin(a)+t*cos(a))
    rot.tube(sail(-9),sail(153),5,2.4,beam,8)
    for r1,r2 in ((44,90),(94,143)):
        pts=[sail(r1,3),sail(r2,3),sail(r2,31),sail(r1,27)]
        rot.poly(pts,[(0,1,2,3)],'E9CE97')
    rot.tube(sail(37,26),sail(151,31),1.8,1.5,wood)
    for k in range(34,153,13):rot.tube(sail(k,-2),sail(k,32),1.5,1.2,wood,6)
rot.tube((-8,0,0),(9,0,0),13,12,'987452',12);rot.finish()
def cottage(name,origin,d,w,h):
    m=Model(name,origin)
    m.box((0,0,h/2),(d,w,h),plaster)
    m.box((0,0,-10),(d+6,w+6,31),stone[0])
    for row in range(2):
        for j in range(14):
            yy=-w/2+(j+.5)*w/14
            m.box((-d/2-3,yy,3+row*5.2),(7,w/14-1.4,5.1),R.choice(stone))
    for yy in (-w*.425,w*.425):
        m.tube((-d/2-4,yy,h*.14),(-d/2-4,yy*.80,h*.40),3.1,3.1,wood,5)
    for yy in (-w*.30,w*.31):
        m.tube((-d/2-4,yy,h+.5),(-d/2-4,yy*.53,h+w*.22),2.9,3,wood,6)
    for yy in (-w/2,w/2):
        for xx in (-d/2+.5,d/2-.5):
            m.box((xx,yy,h/2),(8,8,h+4),beam)
    for xx in (-d/2-1,d/2+1):
        m.poly([(xx,-w/2,h),(xx,w/2,h),(xx,0,h+w*.44)],[(0,1,2)],plaster)
        m.box((xx,0,h-7),(7,w+5,8),wood)
        m.box((xx,0,h+w*.21),(6,7,w*.44),beam)
    dx=d/2+14;wy=w/2+19;ridge=h+w*.44+3;eave=h-9
    for side in (-1,1):
        m.poly([(-dx,0,ridge),(dx,0,ridge),(dx,side*wy,eave),(-dx,side*wy,eave)],[(0,1,2,3)],tiles[0])
        for j in range(8):
            v0=j/8;v1=min(1,(j+1.16)/8)
            for k in range(13):
                u0=max(0,(k-.45*(j%2))/12);u1=min(1,(k+1-.45*(j%2))/12)
                if u0>=1 or u1<=u0:continue
                def rt(u,v):return (-dx+2*dx*u,side*wy*v,ridge+(eave-ridge)*v+1.4+v-v0)
                m.poly([rt(u0,v0),rt(u1,v0),rt(u1,v1),rt(u0,v1)],[(0,1,2,3)],R.choice(tiles))
        m.box((0,side*wy,eave-2),(d+31,5,6),beam)
    front=-d/2-2
    for y in (-w*.32,0,w*.32):m.box((front,y,h/2),(5,6,h),wood)
    for y in (-w*.31,w*.30):
        z=h*.55;ww=w*.19;hh=h*.34
        m.box((front-4,y,z),(6,ww+6,hh+7),beam);m.box((front-8,y,z),(3,ww,hh),'F8C47E')
        for off in (-.5,.5):m.box((front-9,y+off*(ww+12),z),(4,10,hh+1),'839078')
        m.box((front-11,y,z),(4,3,hh),rim);m.box((front-11,y,z+3),(4,ww,3),rim)
        m.box((front-12,y,z-hh/2-3),(16,ww+12,5),'AD845C')
    m.box((front-4,0,h*.26),(6,w*.19,h*.52),beam)
    for k in range(6):m.box((front-9,-w*.077+k*w*.03,h*.25),(3,w*.027,h*.48),R.choice([wood,'966745','A16C46']))
    m.oval((front-13,w*.058,h*.26),(2.8,2.6,2.6),'D3AC66',8,4)
    m.box((d*.20,w*.20,h+w*.34),(20,25,h*.68),'9E7867');m.box((d*.20,w*.20,h+w*.34+h*.34),(27,31,7),'B48773')
    if name=='Gatehouse':
        # 朝溪岸的长立面是实机进门时最先看到的一面，窗框、窗台、墙脚、藤叶分别成形。
        side=-w/2-3
        for xwall in (-d*.46,0,d*.46):
            m.box((xwall,side,h*.5),(9,8,h),beam)
        m.box((0,side-1,h*.80),(d,6,7),wood)
        for k in range(5):
            for j in range(9):
                xx=-d/2+(j+.5)*d/9
                m.box((xx,side-4,5+k*9),(d/9-1,9,8.2),R.choice(stone))
        for xx in (-d*.25,d*.23):
            ww=d*.31;hh=91;zz=103
            m.box((xx,side-6,zz),(ww+10,6,hh+11),beam)
            m.box((xx,side-10,zz),(ww,3,hh),'F6C176')
            m.box((xx,side-13,zz),(3,3,hh),wood)
            m.box((xx,side-13,zz+12),(ww,3,3),wood)
            m.box((xx,side-14,zz-hh/2),(ww+14,18,6),stone[4])
            for j in range(9):
                a1=j*pi/9;a2=(j+1)*pi/9
                m.tube((xx+ww*.52*cos(a1),side-13,zz+hh/2+14*sin(a1)),(xx+ww*.52*cos(a2),side-13,zz+hh/2+14*sin(a2)),3.1,3,wood,6)
        for xx in (-d*.38,d*.42):
            for j in range(29):
                z=h-j*5.4;q=(xx+14*sin(j*.29),side-8,z)
                for k in range(2):
                    off=1 if k else -1
                    m.poly([q,add(q,(off*7,-2,4)),add(q,(off*14,-5,-2)),add(q,(off*6,-3,-7))],[(0,1,2,3)],R.choice(greens))
        for base_y in [-w*.48,-w*.17,w*.46]:
            last=(front-8,base_y,8)
            for j in range(30):
                zz=8+j*8; yy=base_y+8*sin(j*.36)+4*cos(j*.49)
                tip=(front-12,yy,zz);m.tube(last,tip,1.4,1.2,'80664B',5);last=tip
                for side in (-1,1):
                    lens=R.uniform(6,13); q=(front-13,yy+side*2,zz)
                    m.poly([q,(front-18,yy+side*lens*.7,zz+4),(front-15,yy+side*lens,zz-2),(front-13,yy+side*lens*.72,zz-5)],[(0,1,2,3)],R.choice(greens))
        for row in range(4):
            for j in range(11):
                yy=-w/2+(j+.52)*w/11
                m.box((front-2,yy,6+row*9),(9,w/11-1,8),R.choice(stone))
    m.finish()
cottage('Gatehouse',(80,483,0),235,306,235)
cottage('MillerHouse',(1195,409,terrain(1195,409)),188,241,105)
gate=Model('GateLeaf',(151,42,0))
for i in range(7):
    yy=i*10;gate.box((0,yy,26),(4,7,50-i%2*3),R.choice([wood,'AF8457','B99164']))
    gate.oval((0,yy,50-i%2*1.5),(2,3.5,3),'B18A5D',8,4)
for z in (13,37):gate.box((2,30,z),(5,72,6),beam)
gate.tube((2,1,11),(2,62,40),3.3,3.3,beam,6);gate.finish()
fence=Model('OrchardFence')
for ya,yb in ((-148,40),(113,263)):
    pts=list(range(ya,yb+1,34))+[yb]
    for y in pts:
        fence.box((151,y,29),(8,8,60),wood);fence.rings([(151,y,59,5.6,5.6),(151,y,65,.4,.4)],rim,4)
    for z in (21,41):fence.box((153,(ya+yb)/2,z),(5,yb-ya,6),rim)
for yy in (253,271):
    fence.box((151,yy,65),(15,12,132),R.choice([wood,'B99164']))
for z in (20,56,91):fence.box((153,216,z),(6,84,6),beam)
for yy in range(179,249,10):fence.box((153,yy,45),(4,8,84+(yy-179)*.26),R.choice([wood,'B99164']))
fence.tube((147,179,12),(147,244,85),3,3,beam,6)
# 屋前的悬灯有挂钩、玻璃、底座和铜顶。
fence.tube((147,270,119),(133,284,119),2.1,2.0,beam,8)
fence.tube((133,284,119),(133,284,109),1,1,beam,6)
fence.rings([(133,284,84,7,7),(133,284,106,9,9)],'F4CA7F',4)
for z,rr in ((83,8),(106,10)):fence.rings([(133,284,z,rr,rr),(133,284,z+2,rr,rr)],beam,4)
fence.rings([(133,284,108,12,12),(133,284,114,2,2)],beam,4)
fence.finish()
