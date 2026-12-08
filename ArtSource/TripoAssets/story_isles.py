"""童话空岛的立体底座、岛沿和建筑，以厘米坐标建造，导出 UE 可编辑网格。"""
from pathlib import Path
import math,random,sys,bpy
from math import sin,cos,pi,tau
from mathutils import Vector
art=Path(__file__).resolve().parent;sys.path.insert(0,str(art))
from mill_lane import ground,creek_profile,rim_scale,island_radius,rx,ry,x_min,x_max,y_min,y_max
sys.path.insert(0,str(art.parents[1]/"Saved/MillWork/lib"))
from PIL import Image
rng=random.Random(731)
# 局部更新磨坊草木时保留既有调色板坐标，其他章节仍可引用原有材质。
palette_path=art/'T_IslePaint.png'
field_only='--field-only' in sys.argv
atlas=Image.open(palette_path).convert('RGB') if field_only and palette_path.exists() else Image.new('RGB',(512,512))
swatches={}
for row in range(64):
    for col in range(64):
        color=atlas.getpixel((col*8+4,row*8+4))
        if color!=(0,0,0):
            swatches[color]=((col*8+4)/512,1.-(row*8+4)/512)
def paint_uv(c):
    srgb=tuple(max(0,min(255,4*round(255*(1.055*max(0,min(1,t))**(1/2.4)-.055)/4))) for t in c[:3])
    if srgb not in swatches:
        i=len(swatches);assert i<4096
        x,y=i%64*8,i//64*8;atlas.paste(srgb,(x,y,x+8,y+8));swatches[srgb]=((x+4)/512,1.-(y+4)/512)
    return swatches[srgb]
def rgb(hexcol,k=1):
    col=tuple(int(hexcol[i:i+2],16)/255 for i in (0,2,4))
    return tuple(min(1,max(.001,((v+.055)/1.055)**2.4*k)) for v in col)+(1.,)
class Mesh:
    def __init__(self):self.v=[];self.f=[];self.c=[]
    def face(self,pts,col,k=1):
        n=len(self.v);self.v.extend((x/100,-y/100,z/100) for x,y,z in pts)
        self.f.append(tuple(reversed(range(n,n+len(pts)))));self.c.append(rgb(col,k))
    def block(self,x,y,z,sx,sy,sz,col):
        rings=[[(x+u*sx*.5,y+v*sy*.5,h) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))] for h in (z,z+sz)]
        for i in range(4):self.face([rings[0][i],rings[0][(i+1)%4],rings[1][(i+1)%4],rings[1][i]],col)
        self.face(rings[1],col)
    def rod(self,a,b,r1,r2,col,n=8):
        a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.cross(Vector((0,0,1)) if abs(d.z)<.9 else Vector((1,0,0))).normalized();v=d.cross(u)
        rings=[[o+(u*cos(i*tau/n)+v*sin(i*tau/n))*r for i in range(n)] for o,r in ((a,r1),(b,r2))]
        for i in range(n):self.face([rings[0][i],rings[0][(i+1)%n],rings[1][(i+1)%n],rings[1][i]],col,.90+.1*cos(i*tau/n))
        self.face(rings[1],col)
    def lump(self,x,y,z,rx,ry,rz,col,n=10):
        rings=[]
        for j in range(1,6):
            a=-pi/2+j*pi/6
            rings.append([(x+rx*cos(a)*cos(i*tau/n+.13*(j%2)),y+ry*cos(a)*sin(i*tau/n+.13*(j%2)),z+rz*sin(a)) for i in range(n)])
        for i in range(n):
            k=(i+1)%n;self.face([(x,y,z-rz),rings[0][k],rings[0][i]],col)
            self.face([rings[-1][i],rings[-1][k],(x,y,z+rz)],col,1.07)
            for j in range(4):self.face([rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]],col,.95+j*.02)
    def export(self,id):
        name='SM_Isle'+id;bpy.ops.wm.read_factory_settings(use_empty=True);m=bpy.data.meshes.new(name);m.from_pydata(self.v,[],self.f);m.update()
        c=m.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='CORNER')
        uv=m.uv_layers.new(name="Paint")
        for poly,color in zip(m.polygons,self.c):
            sample=paint_uv(color)
            for j in poly.loop_indices:c.data[j].color=color;uv.data[j].uv=sample
        o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
        bpy.ops.export_scene.fbx(filepath=str(art/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',colors_type='SRGB',add_leaf_bones=False)
def rim(a,cx,cy,rx,ry,power):
    u,v=cos(a),sin(a);return cx+rx*math.copysign(abs(u)**(2/power),u),cy+ry*math.copysign(abs(v)**(2/power),v)
def island(m,cx,cy,rx,ry,height,top,colors,seed,mill=False):
    n=160 if mill else 84;rr=random.Random(seed);pp=4 if mill else 2
    rim0=[rim(i*tau/n,cx,cy,rx,ry,pp) for i in range(n)]
    if not mill:
        rings=[[(cx+(x-cx)*s,cy+(y-cy)*s,top(cx+(x-cx)*s,cy+(y-cy)*s)) for x,y in rim0] for s in (.01,.38,.73,1.)]
        for j in range(3):
            for i in range(n):
                k=(i+1)%n;m.face([rings[j][i],rings[j+1][i],rings[j+1][k],rings[j][k]],colors[0],rr.uniform(.97,1.04))
        m.face(rings[0],colors[0])
    rings=[]
    for scale,level,variation in [(1. if not mill else .995,-.010,0),(1.,-.025,.012),(.97,-.16,.04),(.92,-.37,.062),(.70,-.56,.09),(.57,-.79,.13),(.22,-.97,.08),(.025,-1.03,.02)]:
        row=[]
        for i,(x,y) in enumerate(rim0):
            a=i*tau/n;f=scale*(1+(sin(7*a)+.6*cos(11*a))*variation)
            z=top(x,y)+height*(level-variation*(.4+.3*sin(9*a)+.18*cos(5*a)))
            row.append((cx+(x-cx)*f,cy+(y-cy)*f,z))
        rings.append(row)
    for j in range(len(rings)-1):
        for i in range(n):
            k=(i+1)%n;col=colors[min(1+j,len(colors)-1)];q=rr.uniform(.88,1.10)
            m.face([rings[j][i],rings[j+1][i],rings[j+1][k]],col,q);m.face([rings[j][i],rings[j+1][k],rings[j][k]],col,q*.98)
    m.face(rings[-1][::-1],colors[-1])
def tree(m,x,y,z,h,winter=False):
    lean=rng.uniform(-.06,.06)*h;m.rod((x,y,z),(x+lean,y,z+h*.64),h*.046,h*.020,'75614F')
    for j in range(6):
        a=tau*j/6+1.2;d=h*(.10+.06*(j%2));end=(x+lean+d*cos(a),y+d*sin(a),z+h*(.64+.14*(j%3)/2))
        m.rod((x+lean*.55,y,z+h*(.36+.03*j)),end,h*.022,h*.008,'75614F')
        m.lump(*end,h*.20,h*.178,h*.22,(['608080','77918E','728888'] if winter else ['70794D','9B995B','94965E'])[j%3])
        if winter:m.lump(end[0]-2,end[1]-2,end[2]+.11*h,h*.165,h*.145,h*.145,'E1E7D6')
# 承重崖壁已与草地共用顶点，这个装饰网格只负责岩凸、草木和根须。
m=Mesh()
# 崖壁有凸出的岩层和沿土缝下垂的根须。所有细节从同一圈边缘位置长出。
for j in range(115):
    a=j*tau/115+rng.uniform(-.008,.008);qx,qy=rim(a,450,25,rx,ry,4)
    scale=rim_scale(qx,qy);qx=450+(qx-450)*scale;qy=25+(qy-25)*scale
    water,ww,_=creek_profile(qx)
    if abs(qy-water)<ww*1.14:continue
    height=ground(qx,qy)
    face=rng.uniform(.035,.24)
    # 岩脊埋入承重崖身，只从天然岩层里露一小部分，避免圆块悬在轮廓外。
    k=.976-.19*face
    x=450+(qx-450)*k;y=25+(qy-25)*k
    m.lump(x,y,height-1000*face,rng.uniform(34,67),rng.uniform(36,74),rng.uniform(12,27),rng.choice(['8C7967','95816F','998572']),11)
    if j%5==0:
        start=(qx,qy,height-5);end=(qx*.978+450*.022,qy*.978+25*.022,height-rng.uniform(62,133))
        mid=(qx+4,qy+5,height-46);m.rod(start,mid,2.5,1.6,'776344',6);m.rod(mid,end,1.6,.6,'796746',5)
# 低草和点状野花沿路肩成簇生长，保留中间的通行宽度。
from mill_lane import sample_lanes,grass_clearance,building_margin
for line in sample_lanes(18):
    for j in range(1,len(line)-1,2):
        x,y,width=line[j];dx,dy=line[j+1][:2]-line[j-1][:2];mag=max(1,(dx*dx+dy*dy)**.5)
        for side in (-1,1):
            dist=(width+rng.uniform(11,33))*side;cx=x-dy/mag*dist;cy=y+dx/mag*dist
            wet,ww,_=creek_profile(cx)
            if abs(cy-wet)<ww*1.13 or building_margin(cx,cy)<17 or grass_clearance(cx,cy)<4:continue
            for b in range(7):
                px=cx+rng.uniform(-9,9);py=cy+rng.uniform(-8,8);z=ground(px,py)-.8
                h=rng.uniform(4,14);a=rng.uniform(0,tau);rx,ry=1.4*cos(a),1.4*sin(a)
                m.face([(px-rx,py-ry,z),(px+rx,py+ry,z),(px+3+rx*.32,py+2+ry*.32,z+h*.72),(px+4,py+3,z+h)],rng.choice(['A9A369','B5AD77','84905B','9F9B66']))
                if j%7==1 and b<2:m.lump(px+4,py+3,z+h,2.8,2.6,1.25,rng.choice(['F2DAA4','E7D4BB','C9B3CB']),6)
# 草簇的中心按斑块布置。每片叶有独立的朝向和弯曲，脚下仍能看到土壤。
for colony in range(473):
    cx,cy=rng.uniform(x_min+70,x_max-70),rng.uniform(y_min+70,y_max-70)
    if island_radius(cx,cy)>.982:continue
    rad=rng.uniform(32,110)
    for shoot in range(rng.randint(10,28)):
        a=rng.random()*tau;distance=rad*math.sqrt(rng.random())
        x,y=cx+cos(a)*distance,cy+sin(a)*distance*.63
        water,ww,_=creek_profile(x)
        if island_radius(x,y)>.995 or abs(y-water)<ww*1.12 or building_margin(x,y)<14 or grass_clearance(x,y)<12:continue
        z=ground(x,y)-.7
        palette=rng.choice([('768051','9EAA6D'),('8B915E','B5AE70'),('697B54','9AA475')])
        for blade in range(6):
            a=rng.uniform(0,tau);h=rng.uniform(5,19);w=rng.uniform(.8,1.8)
            dx,dy=cos(a),sin(a);rx,ry=-dy*w,dx*w
            px=x+dx*2;py=y+dy*2
            m.face([(px-rx,py-ry,z),(px+rx,py+ry,z),(px+dx*3+rx*.46,py+dy*3+ry*.46,z+h*.65),(px+dx*3-rx*.46,py+dy*3-ry*.46,z+h*.65)],palette[0])
            m.face([(px+dx*3-rx*.46,py+dy*3-ry*.46,z+h*.65),(px+dx*3+rx*.46,py+dy*3+ry*.46,z+h*.65),(px+dx*7,py+dy*7,z+h)],palette[1])
m.export('MillCliffs')
if field_only:
    atlas.save(palette_path)
    sys.exit(0)
# 溪流下游在真实岛沿转为瀑布，每条水线的起点来自同一条岸线曲线。
m=Mesh();lanes=24;bands=22;strips=[]
for i in range(lanes+1):
    t=-1.+2*i/lanes;lo,hi=x_min-240.,450.
    for _ in range(27):
        x=(lo+hi)/2;cy,width,z=creek_profile(x);y=cy+t*width*.91
        if island_radius(x,y)>1:lo=x
        else:hi=x
    row=[]
    for j in range(bands+1):
        k=j/bands;row.append((hi+6-31*math.sqrt(k)-34*k, y+t*8*k+2.5*sin(k*8.+t*3),z+1.4-(610+46*sin(t*7))*k**1.5))
    strips.append(row)
for i in range(lanes):
    for j in range(bands):
        m.face([strips[i][j],strips[i+1][j],strips[i+1][j+1],strips[i][j+1]],'A3C5C2')
m.export('Cascade')
# 从任何方位望去都能看到天空。天空网格的材质通过位置生成暖昼或夜色。
m=Mesh();n=96
for j in range(32):
    z0=-pi/2+pi*j/32;z1=-pi/2+pi*(j+1)/32
    for i in range(n):
        m.face([(14300*cos(b)*cos(a),14300*cos(b)*sin(a),14300*sin(b)) for a,b in ((i*tau/n,z0),((i+1)*tau/n,z0),((i+1)*tau/n,z1),(i*tau/n,z1))],'C5C5CF')
m.export('SkyBowl')
# 室内反打机位也能看到实木地板、墙板、窗格与顶梁。
m=Mesh()
for j in range(33):m.block(-115,-432+j*27,-11.5,1115,26.6,8,['AF8461','B08866','B58A68'][j%3])
m.block(-656,0,0,14,870,407,'AA8769')
for y in (-435,435):m.block(-119,y,0,1090,14,407,'B99879')
for y in range(-421,423,84):
    m.block(-645,y,0,12,8,404,'75573F')
for x in range(-624,417,150):
    m.block(x,0,397,16,872,18,'785B47')
m.block(-101,0,414,1116,882,15,'BA9B82')
m.block(-642,-52,0,13,114,214,'684D43')
for i in range(7):m.block(-633,-95+i*15,5,8,14,200,'946D52')
m.lump(-626,-17,95,4,4,4,'E5BC70')
for yy in (-263,213):
    m.block(-639,yy,125,14,121,139,'674E43');m.block(-630,yy,133,6,108,122,'D8C8A1')
    m.block(-625,yy,134,7,6,125,'856D52');m.block(-624,yy,191,8,109,5,'856D52')
m.export('AtticLining')
atlas.save(art/'T_IslePaint.png')
