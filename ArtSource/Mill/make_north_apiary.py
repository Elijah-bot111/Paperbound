"""用 Blender 制作北坡三种草编蜂箱。环绳、缝扎、进蜂口和斜坡木脚均为实际网格。"""
from math import cos, pi, sin, tau
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from make_inquiry_props import Prop
from mill_apiary_sites import sites, soil

out = here / 'Apiary'

def post(p, lower, upper, r):
    p.stick(lower, upper, r, 'oak', r*.89, 9)

def stand(p, name, w, floor):
    # 板面保持水平，四脚各自取地表标高。横撑咬住立柱，板缝方向和窄边都可见。
    ex, ey = w*.61, w*.63
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx*ex, sy*ey
            post(p, (x*1.10, y*1.10, soil(name,x*1.10,y*1.10)-2.5), (x,y,floor-2), 3.15)
        p.stick((sx*ex,-ey,floor-8),(sx*ex,ey,floor-8),3,'dark',3,8)
    p.stick((-ex,-ey,floor-10),(ex,-ey,floor-22),2.15,'oak',1.85,7)
    p.stick((-ex,ey,floor-17),(ex,ey,floor-9),2.15,'oak',1.85,7)
    for k in range(6):
        y=(k-2.5)*w*.30
        p.box(.3*sin(k),y,floor-4.4, w*(1.95-.047*abs(k-2.5)),w*.291,4.4,'plank' if k%3 else 'oak',.63)

def profile(t, r):
    return r*(.97+.08*sin(pi*t)-.72*t**2.35)

def hive(p, r, h, base, phase, rings):
    seg=64
    def pt(t,a,pad=0):
        rad=profile(t,r)+pad+.24*sin(3*a+t*4+phase)
        return (rad*cos(a),rad*sin(a),base+h*t+.30*sin(2*a+phase+t*3))
    # 入口留在下圈中间；内壁向后退，实际孔边和遮雨门槛投出阴影。
    wall=[0,.045,.185,.28,.48,.67,.82,.93,1.]
    for j,(t,u) in enumerate(zip(wall,wall[1:])):
        for k in range(seg):
            if j==1 and abs((k+.5)*tau/seg-pi)<.25: continue
            a=k*tau/seg;b=(k+1)*tau/seg
            p.face([pt(t,a,-1.4),pt(t,b,-1.4),pt(u,b,-1.4),pt(u,a,-1.4)],'reed')
    p.plaque(-r*.83,0,base+h*.105,[(-r*.27,-h*.08),(r*.27,-h*.08),(r*.27,h*.1),(-r*.27,h*.1)],1.,'dark')
    p.box(-r-3,0,base+.1,13,r*.62,1.9,'oak',.6)
    for k in (-1,1):
        p.stick(pt(.045,pi+.245*k,0),pt(.187,pi+.245*k,0),1.05,'plank',.85,7)
    p.line([pt(.181,pi-.255+.51*k/9,.85) for k in range(10)],1.08,'plank',7)
    for j in range(rings+1):
        t=j/rings
        # 粗草束一层层缠绕，上下错缝，表面保留绑带压出来的起伏。
        a0=pi+.255 if .035<t<.18 else 0
        length=tau-.51 if a0 else tau
        pts=[]
        for k in range(seg+1):
            a=a0+length*k/seg
            x,y,z=pt(t,a,.15+.35*sin(12*a+phase+j*.38))
            pts.append((x,y,z))
        p.line(pts,h/rings*.54,'reed',7)
    for j in range(rings):
        t=(j+.52)/rings
        for k in range(18):
            a=tau*(k+(j%2)*.44)/18+phase
            if t<.23 and cos(a)<-.93: continue
            # 亚麻绑线短而斜，在交界处压下去，避免整顶蜂箱看起来像实心瓦罐。
            p.line([pt((j+.16)/rings,a-.032,.62),pt(t,a,2.12),pt((j+.88)/rings,a+.042,.65)],.45,'linen' if k%5==2 else 'plank',5)

def thatch(p,r,z,depth,phase):
    # 短茅草雨披压在上部，错落的锯齿边缘下仍露出草编轮廓。
    for level in (0,1):
        n=35 if not level else 29;scale=1 if not level else .70
        for i in range(n):
            a=tau*(i+.41*level)/n+phase;da=tau/n*.60
            foot=r*scale*(1+.025*sin(i*1.77));gz=z+level*depth*.34+sin(i*1.7)*1.5
            high=gz+depth*(.79 if level else .68)
            pts=[(foot*cos(a-da),foot*sin(a-da),gz+1),(foot*cos(a),foot*sin(a),gz-.8),
                 (foot*cos(a+da),foot*sin(a+da),gz+.6)]
            inn=foot*(.23 if level else .37)
            p.face([pts[0],pts[1],(inn*cos(a),inn*sin(a),high),(inn*cos(a-da),inn*sin(a-da),high)],'reed')
            p.face([pts[1],pts[2],(inn*cos(a+da),inn*sin(a+da),high),(inn*cos(a),inn*sin(a),high)],'reed' if i%5 else 'plank')
    for i in range(3):
        rr=r*(.19-.028*i)
        p.line([(rr*cos(n*tau/24),rr*sin(n*tau/24),z+depth*(.95+.055*i)) for n in range(25)],.92,'leather',7)
    p.turn((0,0,z+depth*.98),(0,0,z+depth*1.20),[(0,r*.13),(.36,r*.15),(1,r*.055)],'reed',11)

def roof(p,r,z):
    # 板片顺坡搭接，檐口与脊木有厚度。两根细柱从板台接到山墙。
    for y in (-r*.90,r*.90): post(p,(0,y,35),(0,y,z+11),2)
    for side in (-1,1):
        for k in range(7):
            ya=(k-3.5)*r*.275;yb=ya+r*.283
            end=(1.02+.035*sin(k*2.3+side))*r
            bottom=[(side*end,ya,z),(side*end,yb,z-.4),(0,yb,z+20),(0,ya,z+20)]
            upper=[(x,y,zz+2.65) for x,y,zz in bottom]
            p.joined([bottom,upper],'plank' if k%3 else 'oak',True,False)
    p.stick((0,-r*1.06,z+23),(0,r*1.06,z+23),2.1,'dark',1.7,9)

def make(name, index):
    p=Prop()
    r=(29.,26.,32.)[index];base=(33.,36.,29.)[index]
    h=(48.,41.,51.)[index];phase=(.12,.31,.52)[index]
    stand(p,name,r+2,base)
    hive(p,r,h,base,phase,(13,11,15)[index])
    if index==1: roof(p,r+6,base+h-2)
    else: thatch(p,r*(.91 if index==0 else .77),base+h*(.72 if index==0 else .83),23 if index==0 else 19,phase)
    return p

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    for index,name in enumerate(sites):
        make(name,index).export('SM_'+name,out)
