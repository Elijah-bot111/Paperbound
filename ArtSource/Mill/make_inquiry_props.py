"""为书中九处调查物制作可近看的独立网格，单位为厘米，正面朝 UE 的负 X。"""
import math,random,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

out=Path(__file__).resolve().parent/'Inquiry'
out.mkdir(exist_ok=True)
sys.path.insert(0,str(out.parents[2]/'Saved/MillWork/lib'))
from PIL import Image

# 每种材料在同一图集占一格，纹理朝向随零件走。表面图存粗糙度、金属度和发光强度。
materials={
 'oak':('80563B','B18A62',.82,0,0), 'dark':('49392E','75604A',.86,0,0),
 'plank':('997351','CAA578',.78,0,0), 'reed':('AE8250','DAB884',.92,0,0),
 'iron':('353E40','69706A',.56,.63,0),'copper':('986342','D0A06B',.49,.50,0),
 'brass':('B99248','ECD184',.43,.61,0),'leather':('924F38','BE8057',.73,0,0),
 'moss':('657757','97A77B',.94,0,0),'linen':('C9BD98','F0E6C8',.95,0,0),
 'teal':('436F70','78A49A',.87,0,0),'rose':('A25F57','CA8976',.9,0,0),
 'stone':('6C7165','ADB0A0',.95,0,0),'crumb':('AB7343','E6BA76',.94,0,0),
 'amber':('E3AF57','FFF2AA',.32,.02,.83),'night':('75A4AB','F0EBC7',.34,.1,.86)}
def bake_palette():
    tile=128;ncol=4;side=tile*ncol
    atlas=np.empty((side,side,3),np.uint8); orm=atlas.copy()
    Y,X=np.mgrid[0:tile,0:tile];u=X/tile;v=Y/tile
    rng=np.random.default_rng(7506)
    for i,(name,(low,high,rough,metal,emission)) in enumerate(materials.items()):
        lo=np.array(list(bytes.fromhex(low)));hi=np.array(list(bytes.fromhex(high)))
        if name in ('oak','dark','plank'):
            drift=1.4*np.sin(2*np.pi*v)+.7*np.sin(4*np.pi*v+.9)
            grain=.5+.19*np.sin(2*np.pi*(5*u)+drift)+.085*np.sin(2*np.pi*(14*u)+2*drift)-.15*(np.cos(2*np.pi*8*u+1.6*drift)>.86)
        elif name in ('teal','linen','rose','moss','reed'):
            grain=.50+.13*np.sin(2*np.pi*16*u)+.10*np.sin(2*np.pi*21*v)+.07*np.sin(2*np.pi*(2*u+v))
        elif name in ('amber','night'):
            grain=.56+.24*v+.13*np.cos(2*np.pi*u)
        else:
            grain=.50+.13*np.sin(2*np.pi*(3*u+v))+.1*np.sin(2*np.pi*(2*v-4*u))+.06*np.sin(2*np.pi*(7*u+5*v))
        f=np.clip(grain+rng.normal(0,.046,(tile,tile)),0,1)[...,None]
        a=(i//4)*tile;b=(i%4)*tile
        atlas[a:a+tile,b:b+tile]=np.uint8(lo+(hi-lo)*f)
        orm[a:a+tile,b:b+tile]=np.uint8(np.array([rough,metal,emission])*255)
    Image.fromarray(atlas).save(out/'T_InquiryPaint.png')
    Image.fromarray(orm).save(out/'T_InquirySurface.png')

keys=list(materials)

class Prop:
    def __init__(self):
        self.v=[];self.f=[];self.uv=[]
    def face(self,pts,mat,uv=None):
        pts=[Vector(p) for p in pts];i=len(self.v);self.v.extend((p.x/100,-p.y/100,p.z/100) for p in pts)
        self.f.append(tuple(reversed(range(i,i+len(pts)))))
        if uv is None:
            n=len(pts)
            uv=([(0,0),(1,0),(1,1),(0,1)] if n==4 else [(0.5+.46*math.cos(2*math.pi*j/n),.5+.46*math.sin(2*math.pi*j/n)) for j in range(n)])
        col=keys.index(mat)%4;row=keys.index(mat)//4
        self.uv.append([((col+.02+.96*a)/4,1-(row+.98-.96*b)/4) for a,b in reversed(uv)])
    def joined(self,rings,mat,cap=True,smooth_uv=True):
        n=len(rings[0]);k=len(rings)
        for j in range(k-1):
            for i in range(n):
                h=(i+1)%n
                uv=[(i/n,j/(k-1)),((i+1)/n,j/(k-1)),((i+1)/n,(j+1)/(k-1)),(i/n,(j+1)/(k-1))] if smooth_uv else None
                self.face((rings[j][i],rings[j][h],rings[j+1][h],rings[j+1][i]),mat,uv)
        if cap:
            self.face(rings[0][::-1],mat);self.face(rings[-1],mat)
    def turn(self,a,b,profile,mat,sides=18,cap=True):
        a,b=Vector(a),Vector(b);axis=b-a;d=axis.normalized()
        x=d.cross(Vector((0,0,1)) if abs(d.z)<.88 else Vector((1,0,0))).normalized();y=d.cross(x)
        rings=[[a+axis*t+(x*math.cos(math.tau*i/sides)+y*math.sin(math.tau*i/sides))*radius for i in range(sides)] for t,radius in profile]
        self.joined(rings,mat,cap)
    def stick(self,a,b,r,mat,end=None,n=12):
        self.turn(a,b,[(0,r),(.12,r*1.035),(.86,end if end is not None else r), (1,end if end is not None else r)],mat,n)
    def line(self,pts,r,mat,n=7):
        pts=[Vector(v) for v in pts];rings=[]
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            x=t.cross(Vector((1,0,0)) if abs(t.x)<.90 else Vector((0,1,0))).normalized()
            y=t.cross(x)
            rings.append([p+r*(x*math.cos(j*math.tau/n)+y*math.sin(j*math.tau/n)) for j in range(n)])
        self.joined(rings,mat)
    def box(self,x,y,z,d,w,h,mat,bevel=1.2):
        bx=min(d*.2,bevel);by=min(w*.2,bevel);bz=min(h*.2,bevel)
        def ring(zz,k):
            a=d/2-k;b=w/2-k;t=min(bx,by,a*.45,b*.45)
            return [(x+u,y+v,zz) for u,v in [(-a+t,-b),(a-t,-b),(a,-b+t),(a,b-t),(a-t,b),(-a+t,b),(-a,b-t),(-a,-b+t)]]
        self.joined([ring(z,bevel*.40),ring(z+bz,0),ring(z+h-bz,0),ring(z+h,bevel*.40)],mat,True,False)
    def ell(self,x,y,z,rx,ry,rz,mat,rot=0.,steps=18):
        c,s=math.cos(rot),math.sin(rot);rings=[]
        for v in np.linspace(-1.52,1.52,10):
            ring=[]
            for i in range(steps):
                a=math.tau*i/steps;xx=rx*math.cos(v)*math.cos(a);yy=ry*math.cos(v)*math.sin(a)
                ring.append((x+c*xx-s*yy,y+s*xx+c*yy,z+rz*math.sin(v)))
            rings.append(ring)
        self.joined(rings,mat)
    def plaque(self,x,y,z,outline,thick,mat):
        rings=[[(px,y+u,z+v) for u,v in outline] for px in (x-thick/2,x+thick/2)]
        self.joined(rings,mat,True,False)
    def export(self,name,destination=out):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        m=bpy.data.meshes.new(name);m.from_pydata(self.v,[],self.f);m.update()
        uv=m.uv_layers.new(name='Pigment')
        for poly,coords in zip(m.polygons,self.uv):
            for j,k in zip(poly.loop_indices,coords):uv.data[j].uv=k
        o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
        bpy.ops.export_scene.fbx(filepath=str(destination/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False)
        print(name,len(m.polygons),flush=True)

def band(p,x,y,z,r,mat):
    p.turn((x,y,z),(x,y,z+1.8),[(0,r*.96),(.3,r),(1,r*.98)],mat,20)

def lamp(p,x,y,z,h,r,glass='amber'):
    p.turn((x,y,z),(x,y,z+h),[(0,.80*r),(.07,r),(.12,.90*r),(.16,.68*r)],'copper',12)
    p.turn((x,y,z),(x,y,z+h),[(.14,.65*r),(.25,.86*r),(.71,r),(.78,.79*r)],glass,8)
    for n in range(6):
        a=n*math.tau/6
        p.stick((x+.68*r*math.cos(a),y+.68*r*math.sin(a),z+h*.14),(x+r*math.cos(a),y+r*math.sin(a),z+h*.73),.60,'iron',.62,7)
    p.turn((x,y,z),(x,y,z+h),[(.73,r*1.03),(.79,r*1.16),(.85,r*1.13),(.96,r*.40),(1,r*.22)],'copper',12)

def wicker(p,x,y,z,w,d,h,handle=True):
    p.turn((x,y,z),(x,y,z+h*.78),[(0,.67*d),(1,.80*d)],'dark',18)
    for j in range(9):
        t=j/8;pts=[]
        for n in range(49):
            a=n*math.tau/48;wave=(.55 if j%2 else -.55)*math.cos(a*16)
            pts.append((x+(d*(.76+.24*t)+wave)*math.cos(a),y+(w*(.76+.24*t)+wave)*math.sin(a),z+h*t))
        p.line(pts,.79 if j<8 else 1.38,'reed',6)
    for n in range(16):
        a=n*math.tau/16
        p.stick((x+d*.75*math.cos(a),y+w*.75*math.sin(a),z),(x+d*math.cos(a),y+w*math.sin(a),z+h),.85,'plank',.7,6)
    if handle:
        pts=[(x-1.5*math.sin(a),y+w*math.cos(a),z+h+.99*w*math.sin(a)) for a in np.linspace(0,math.pi,19)]
        p.line(pts,1.55,'plank',9)
    # 折过篮沿的麻布有柔折与不同高度的下摆。
    for i in range(5):
        yy=y-w*.62+i*w*.20
        p.face([(x-d*.90,yy,z+h-4+math.sin(i)),(x-d*.90,yy+w*.2,z+h-4+math.sin(i+1)),
                (x-d*.82,yy+w*.2,z+h+1.5),(x-d*.82,yy,z+h+1.5)],'linen')
        p.face([(x-d*.82,yy,z+h+1.5),(x-d*.82,yy+w*.2,z+h+1.5),(x+3,yy+w*.2,z+h-1),(x+3,yy,z+h-1)],'linen')

def windrack():
    p=Prop()
    for side in (-1,1):
        y=side*33
        p.turn((1,y,-8),(2,y+side*4,119),[(0,4.8),(.23,4.7),(.58,4),(.96,3.5),(1,2.7)],'oak',12)
        p.stick((2,y,83),(1,side*18,112),2.8,'oak',2,10)
        for z in (101,103.3,105.6):band(p,2,y+side*3,z,4.9,'reed')
    p.stick((0,-44,114),(2,44,118),4.3,'dark',3.8,12)
    for i,(y,length) in enumerate([(-18,37),(0,51),(18,43)]):
        top=99+i*1.8
        p.line([(1,y-2,115),(0,y-2,108),(-1,y,top)],.62,'reed')
        p.turn((-1,y,top-length),(-1,y,top),[(0,3.1),(.035,3.8),(.09,3.3),(.98,3.3),(1,2.9)],'copper',18,False)
        p.turn((-1,y,top-length+1),(-1,y,top-length+2),[(0,2.9),(1,2.8)],'dark',15)
        for z in (top-5,top-length+4):band(p,-1,y,z,3.55,'brass')
    p.line([(-3,3,113),(-4,4,76),(-5,4,55),(-6,7,42)],.52,'reed')
    p.ell(-4,4,72,3,3,3,'dark')
    p.plaque(-6,7,37,[(-4,4),(0,12),(5,3),(0,-6)],1,'teal')
    return p

def sign():
    p=Prop()
    p.turn((0,0,-7),(2,0,145),[(0,5.3),(.28,5.7),(.84,4.6),(.98,4.8),(1,3.4)],'oak',12)
    p.ell(2,0,143,5.8,5.8,4.4,'copper')
    p.plaque(-3,2,113,[(-34,-7),(21,-8),(34,-1),(23,9),(-35,8)],5.4,'plank')
    p.plaque(-3,-3,94,[(-35,-1),(-24,-8),(27,-8),(28,7),(-23,9)],5,'oak')
    for y,z in [(-21,113),(4,113),(3,95),(14,95)]:
        p.ell(-6.2,y,z,.7,1.2,1.2,'brass',steps=12)
    for i in range(4):
        a=i*math.pi/2+.54;p.line([(-6.1,16,114),(-6.3,16+4.6*math.cos(a),114+4.6*math.sin(a))],.58,'dark')
    for i in range(2):
        p.line([(-6.2,y,92+i*4+1.2*math.sin(y*.49)) for y in np.linspace(-21,-8,10)],.55,'linen')
    for z in (127,129):band(p,1.7,0,z,5,'teal')
    return p

def bridgelight():
    p=Prop()
    p.turn((0,0,-7),(0,0,14),[(0,15),(.44,16),(.5,17),(.94,14),(1,12)],'stone',9)
    p.turn((0,0,11),(0,0,107),[(0,5.8),(.1,6.8),(.15,5.1),(.78,4),(.98,4.6),(1,3)],'dark',11)
    for z in (18,24,91):band(p,0,0,z,5.4,'copper')
    p.line([(0,0,97),(0,1,107),(0,6,113),(0,16,115),(0,24,109),(0,25,102),(0,21,101)],1.85,'iron',10)
    ring=[(0,20+3.8*math.cos(a),100.3+4*math.sin(a)) for a in np.linspace(0,math.tau,19)]
    p.line(ring,1.05,'iron')
    p.stick((0,20,94),(0,20,97.6),1.45,'copper')
    lamp(p,0,20,67,30,9)
    return p

def leathercase():
    p=Prop()
    p.box(0,0,-1,29,42,5,'dark')
    for x in (-14,14):p.box(x,0,2,2.8,42,13,'plank')
    for y in (-20,20):p.box(0,y,2,27,2.8,13,'oak')
    p.plaque(11,0,27,[(-21,-9),(20,-9),(20,9),(15,12),(-20,11)],3,'plank')
    for y in (-12,12):
        p.box(12.5,y,13.5,2.8,3.4,7.2,'copper')
        p.turn((13,y-2.7,16.8),(13,y+2.7,16.8),[(0,1.6),(1,1.6)],'brass',12)
    for y in (-13,13):
        p.box(0,y,0,30,3.3,3,'leather');p.box(-14.3,y,2,1.8,3.3,13,'leather')
        p.box(-14.5,y,9,.9,4.3,3.8,'brass')
    for i,(y,col) in enumerate([(-11,'leather'),(-1,'teal'),(9,'moss')]):
        p.turn((-14,y,17+i),(8,y+1,17+i),[(0,3.7),(.02,4.1),(.98,3.9),(1,3.4)],col,20)
        p.turn((-14.1,y,17+i),(-14.25,y,17+i),[(0,1.75),(1,1.7)],'dark',12)
    p.plaque(-15,5,10,[(-3,-3),(3,-3),(3,5),(-3,6)],.6,'linen')
    return p

def spools():
    p=Prop()
    for y in (-15,15):
        p.stick((-9,y,0),(2,y,63),2.1,'dark');p.stick((9,y,0),(2,y,63),2,'oak')
    for z in (18,42,61):p.stick((2,-17,z),(2,17,z),1.65,'plank')
    for j,(y,z,mat) in enumerate([(-9,20,'rose'),(3,20,'moss'),(9,43,'teal'),(-6,43,'linen')]):
        p.turn((2,y-4.1,z),(2,y+4.1,z),[(0,5.6),(.13,5.6),(.16,3.2),(.85,3.2),(.87,5.6),(1,5.6)],'plank',18)
        p.turn((2,y-3.1,z),(2,y+3.1,z),[(0,4.25),(.4,4.5),(1,4.25)],mat,18)
        p.line([(2+4.45*math.cos(a),y-3+6*a/(math.tau*6),z+4.45*math.sin(a)) for a in np.linspace(0,math.tau*6,85)],.25,mat,5)
    p.line([(-3,-6,43),(-5,-9,34),(-4,-6,27),(-3,0,25)],.48,'linen')
    return p

def tokenbasket():
    p=Prop();wicker(p,0,0,0,15,9,12)
    for y in (-4.5,5):
        p.ell(-1,y,14,6.8,3.9,3.6,'leather')
        p.turn((2,y,14),(2,y,20),[(0,3.4),(.81,3),(1,3.25)],'rose',13)
        p.ell(2,y,20,2.1,2,.45,'dark')
    p.plaque(-8.7,6,8,[(-2.8,-2.7),(2.8,-2.7),(2.8,3),(-2.5,3.2)],.5,'linen')
    return p

def breadbasket():
    p=Prop();wicker(p,0,0,0,18,12,18)
    for x,y,rot in [(-2,-6,-.6),(2,7,-.32)]:
        p.ell(x,y,20,10,5.8,6,'crumb',rot)
        for s in (-4.,0,4):
            pts=[]
            for t in np.linspace(-1,1,9):
                u=s+.9*t;v=2.9*t
                zz=20+6*math.sqrt(max(0.,1-(u/10)**2-(v/5.8)**2))
                pts.append((x+u*math.cos(rot)-v*math.sin(rot),y+u*math.sin(rot)+v*math.cos(rot),zz-.08))
            p.line(pts,.48,'linen')
    return p

def rootlight():
    p=Prop()
    # 留出树根的中空截面，从路面能直接看到里面温暖的小灯。
    for dy in (-1,1):
        p.line([(8,dy*3,70),(13,dy*14,61),(11,dy*21,47),(5,dy*22,23),(-8,dy*21,6),(-16,dy*26,-1)],5.2,'dark',13)
        p.line([(12,dy*12,64),(11,dy*20,45),(4,dy*24,21),(-20,dy*20,0)],3.6,'oak',12)
        p.line([(17,dy*11,36),(24,dy*14,16),(27,dy*24,1)],3.7,'oak',11)
    p.ell(15,0,33,7,20,32,'dark')
    p.ell(4,0,6,18,23,6.3,'stone')
    for y in (-14,-6,2,10,17):p.ell(7,y,66-abs(y)*.45,6,5,2.8,'moss')
    lamp(p,-3,0,10,30,8,'night')
    return p

def waterlight():
    p=Prop()
    p.ell(0,0,4,18,22,8,'stone',.15)
    p.ell(1,1,13,15,17,7,'stone',-.25)
    p.turn((1,1,15),(1,1,74),[(0,7),(.10,8.3),(.18,4.5),(.7,3.2),(.9,3.6),(1,4.8)],'copper',14)
    for i in range(3):
        a=math.tau*i/3;s,c=math.sin(a),math.cos(a)
        p.line([(1+c*2,1+s*2,47),(1+10*c,1+10*s,55),(1+13*c,1+13*s,66),(1+9*c,1+9*s,73)],1.26,'brass')
        p.ell(1+c*12,1+s*12,66,3.8,2,4.7,'teal',a)
    p.turn((1,1,67),(1,1,94),[(0,1.4),(.30,6.4),(.68,5.7),(1,.32)],'night',6)
    return p

if __name__=='__main__':
    bake_palette()
    for name,make in [('WindRack',windrack),('LetterSign',sign),('BridgeLamp',bridgelight),('LeatherCase',leathercase),
                          ('WaxSpools',spools),('GiftBasket',tokenbasket),('BreadHamper',breadbasket),('RootNiche',rootlight),('WatersideLight',waterlight)]:
        make().export('SM_'+name)
