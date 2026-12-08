"""按绘本中树干分叉、草坡和近景花头的位置生成有体积的植被。坐标单位为厘米。"""
from build_mill import *
from random import Random
rng=Random(614)
def oak_tree():
    trunk=Model('LaneOak',(410,-295,terrain(410,-295)))
    crown=Model('OakSprays',trunk.p)
    def limb(points,radii):
        rings=13; vs=[]; fs=[]
        for j,(p,r) in enumerate(zip(points,radii)):
            axis=(Vector(points[min(j+1,len(points)-1)])-Vector(points[max(j-1,0)])).normalized()
            side=axis.cross(Vector((0,1,0)) if abs(axis.y)<.88 else Vector((1,0,0))).normalized()
            edge=axis.cross(side)
            for i in range(rings):
                a=i*2*pi/rings;rad=r*(1+.13*sin(a*5+.36*j)+.06*cos(a*3))
                vs.append(tuple(Vector(p)+rad*(cos(a)*side+sin(a)*edge)))
            if j:fs.extend([((j-1)*rings+i,(j-1)*rings+(i+1)%rings,j*rings+(i+1)%rings,j*rings+i) for i in range(rings)])
        trunk.poly(vs,fs,'80664B',True)
    limb([(0,0,-8),(2,1,13),(0,6,55),(-7,17,116),(-2,30,192),(7,44,264),(4,52,323)],[68,49,39,36,33,23,12])
    for i in range(11):
        a=2*pi*i/11; dx,dy=cos(a),sin(a);r=rng.uniform(69,108)
        limb([(3,0,34),(dx*31,dy*32,14),(dx*r*.7,dy*r*.7,4),(dx*r,dy*r,-3)],[17,16,8,.7])
    def spray(center,r,a,tilt):
        v=[]; x,y,z=center
        for i,j in ((-1,-1),(1,-1),(1,1),(-1,1),(0,0)):
            along=i*r; across=j*r*.66
            v.append((x+along*cos(a)-across*sin(a)*cos(tilt),y+along*sin(a)+across*cos(a)*cos(tilt),z+across*sin(tilt)+(r*.22 if not i else 0)))
        crown.poly(v,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],'889653')
    for i in range(15):
        a=i*2.399+.15;rr=rng.uniform(130,239);start=rng.uniform(153,267)
        tip=(rr*cos(a)+18,rr*sin(a)+28,330+rng.uniform(-15,100))
        mid=(tip[0]*.47,27+tip[1]*.46,start+rng.uniform(33,66))
        limb([(0,24,start),mid,tip],[rng.uniform(12,23),10,2.7])
        for j in range(5):
            angle=a+rng.uniform(-1.25,1.25);le=rng.uniform(27,72)
            end=add(tip,(le*cos(angle),le*sin(angle),rng.uniform(5,44)))
            limb([mid,tip,end],[5.4,3.3,.65])
            for k in range(10):
                q=add(end,(rng.uniform(-27,27),rng.uniform(-27,27),rng.uniform(-17,22)))
                spray(q,rng.uniform(27,43),rng.uniform(0,pi*2),rng.uniform(.5,2.6))
    # 内侧短枝填满主杈上方，保留局部透光缝；俯视时仍能看到完整树冠。
    for i in range(36):
        a=i*2.399;d=rng.uniform(27,140);z=rng.uniform(326,434)
        mid=(d*.57*cos(a),25+d*.57*sin(a),z-35);end=(d*cos(a),25+d*sin(a),z)
        limb([(4,47,272),mid,end],[5,3,.8])
        for j in range(8):
            q=add(end,(rng.uniform(-27,27),rng.uniform(-27,27),rng.uniform(-15,19)))
            spray(q,rng.uniform(27,46),rng.uniform(0,2*pi),rng.uniform(.35,2.7))
    trunk.v=[(x*1.13,y*1.13,z*1.20) for x,y,z in trunk.v]
    crown.v=[(x*1.13,y*1.13,z*1.20) for x,y,z in crown.v]
    trunk.finish(); obj=crown.finish();uv=obj.data.uv_layers.active
    coords=[(0,0),(1,0),(1,1),(0,1),(.5,.5)]
    for face in obj.data.polygons:
        for idx in face.loop_indices:uv.data[idx].uv=coords[obj.data.loops[idx].vertex_index%5]

def camera_foot(u,v,lift=0):
    # 在实机正面镜头投射一条射线，与含溪床坡度的地面相交。
    s,c=sin(math.radians(7)),cos(math.radians(7));a=(u-.5)*2*math.tan(math.radians(29));b=(.5-v)*2*math.tan(math.radians(29))*9/16
    dx,dy,dz=c+b*s,a,-s+b*c
    if dz>=0:return None
    def gap(t):
        x,y=-840+t*dx,t*dy
        return 246+t*dz-terrain(x,y)-lift
    low,high=10,3410
    if gap(high)>0:return None
    for _ in range(25):
        mid=(low+high)*.5
        if gap(mid)>0:low=mid
        else:high=mid
    x,y=-840+high*dx,high*dy
    return (x,y,terrain(x,y))

def flowers_and_grass():
    m=Model('WaysideFlowers')
    greens=['697647','859253','91A059','A9AE62','767C43','B3AF64']
    def blade(x,y,z,h,a,w,c):
        dx,dy=cos(a),sin(a);side=(-dy*w,dx*w);bend=h*.43
        m.poly([(x+side[0],y+side[1],z),(x-side[0],y-side[1],z),(x+dx*bend*.32-side[0]*.62,y+dy*bend*.32-side[1]*.62,z+h*.62),(x+dx*bend,y+dy*bend,z+h),(x+dx*bend*.32+side[0]*.62,y+dy*bend*.32+side[1]*.62,z+h*.62)],[(0,1,2,4),(4,2,3)],c)
    for f in json.loads((root/'FlowerAnchors.json').read_text()):
        h=rng.uniform(12,24) if f['kind']!='spire' else rng.uniform(24,39)
        p=camera_foot(f['u'],f['v'],h)
        if not p:continue
        x,y,z=p;tip=(x,y,z+h);m.tube(p,tip,.52,.32,'74804C',5)
        for i in range(5):blade(x,y,z+i*h*.06,h*.62,i*2.399,1.1,rng.choice(greens))
        if f['kind']=='spire':
            for i in range(13):
                a=i*2.4;r=2*(1-i/16)
                m.oval((x+r*cos(a),y+r*sin(a),z+h*(.53+i*.039)),(1.8,1.9,2.2),rng.choice(['A376A4','B485B7','8D668F']),7,3)
        else:
            rad=f['size']*.73
            for i in range(6):
                a=i*pi/3;dx,dy=cos(a),sin(a);perp=(-dy*.42*rad,dx*.42*rad)
                m.poly([tip,(x+dx*rad+perp[0],y+dy*rad+perp[1],z+h+.7),(x+dx*rad*1.5,y+dy*rad*1.5,z+h+1.2),(x+dx*rad-perp[0],y+dy*rad-perp[1],z+h+.6)],[(0,1,2,3)],'F8E8D2' if f['kind']=='cream' else 'F5BC58')
            m.oval((x,y,z+h+.4),(rad*.42,rad*.42,.72),'DAA243',7,3)
    # 前景左右各自收口，中间留出宽路；溪坡与磨坊前只有较短的草和零星花。
    for u0,v0,ru,rv,amount,height in [(0,.85,.18,.19,190,17),(.2,.68,.082,.065,75,10),(.945,.92,.135,.12,195,19),(.747,.795,.065,.043,68,12),(.19,.60,.105,.048,77,8),(.64,.48,.092,.04,67,6),(.43,.45,.08,.035,51,5),(.75,.38,.06,.025,34,5)]:
        for i in range(amount):
            r=math.sqrt(rng.random());a=rng.uniform(0,2*pi);u=u0+ru*r*cos(a);v=v0+rv*r*sin(a)
            p=camera_foot(u,v)
            if not p:continue
            x,y,z=p
            if abs(y-creek(x))<56:continue
            for k in range(rng.randint(4,9)):
                blade(x+rng.uniform(-2.5,2.5),y+rng.uniform(-2.5,2.5),z-.4,rng.uniform(.45,1.2)*height,rng.random()*2*pi,rng.uniform(.45,1.05),rng.choice(greens))
    m.finish()
