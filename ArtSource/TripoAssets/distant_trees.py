"""制作三种远景树形，共用含叶簇与树皮的图集。树冠有侧面和顶面。"""
from pathlib import Path
import sys,bpy,math,random,numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root));from hillside import ridge_height
sys.path.insert(0,str(root.parent.parent/'Saved/MillWork/lib'))
from PIL import Image,ImageDraw,ImageFilter
rng=random.Random(593)
size=256;atlas=Image.new('RGBA',(size*4,size))
palette=[((104,116,89),(182,175,112)),((105,122,100),(161,167,115)),((116,119,104),(184,164,118))]
for k,(base,lit) in enumerate(palette):
    im=Image.new('RGBA',(size,size));d=ImageDraw.Draw(im)
    heads=[(123,135,68,59),(80,143,47,39),(168,135,48,52),(111,96,47,37),(148,84,33,26)]
    pts=[]
    for j in range(1750):
        cx,cy,sx,sy=rng.choice(heads);ang=rng.uniform(0,math.tau);rv=math.sqrt(rng.random())
        pts.append((cx+math.cos(ang)*rv*sx,cy+math.sin(ang)*rv*sy,rng.uniform(2.6,8.3)))
    for x,y,rad in sorted(pts,key=lambda q:-q[1]+.35*q[0]):
        light=np.clip(.21+.5*(160-y)/95+.16*math.sin(x*.055-y*.012)+rng.uniform(-.19,.32),0,1)
        col=tuple(int(i+(j-i)*light) for i,j in zip(base,lit))+(255,)
        d.polygon([(x-rad,y),(x-rad*.25,y-rad*.7),(x+rad*.46,y-rad*.85),(x+rad,y-rad*.22),(x+rad*.33,y+rad*.44),(x-rad*.57,y+rad*.34)],fill=col)
    atlas.paste(im,(k*size,0))
wood=Image.new('RGBA',(size,size),(111,95,83,255))
d=ImageDraw.Draw(wood)
for i in range(120):
    x=rng.randrange(size);d.line((x,0,x+rng.randrange(-12,12),size),fill=rng.choice([(128,111,92,255),(92,87,78,255)]),width=rng.randint(1,4))
atlas.paste(wood,(size*3,0));atlas.save(root/'T_HillTrees.png')
# 远机位用不透明的树冠体积。微小叶形直接画入色块，缩小后仍有连续的轮廓。
surface=Image.new('RGB',atlas.size)
for k,(shadow,light) in enumerate(palette):
    tile=Image.new('RGB',(size,size),tuple((u+v)//2 for u,v in zip(shadow,light)));d=ImageDraw.Draw(tile)
    for i in range(2600):
        x=rng.randrange(-5,size+5);y=rng.randrange(-5,size+5);radius=rng.uniform(2,10)
        t=max(0,min(1,.47+.21*math.sin(x*.074+math.cos(y*.09))+.19*math.cos(y*.063)+rng.uniform(-.26,.28)))
        col=tuple(int(u+(v-u)*t) for u,v in zip(shadow,light))
        d.polygon([(x-radius,y),(x-radius*.4,y-radius*.54),(x+radius*.3,y-radius*.65),(x+radius,y),(x+radius*.15,y+radius*.40)],fill=col)
    surface.paste(tile,(k*size,0))
surface.paste(wood.convert('RGB'),(3*size,0));surface.save(root/'T_SlopeFoliage.jpg',quality=95)

def export(name,v,f,uvs,smooth=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();uv=m.uv_layers.new()
    for p,coords in zip(m.polygons,uvs):
        p.use_smooth=smooth
        for i,q in zip(p.loop_indices,coords):uv.data[i].uv=q
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False)
species=[]
for kind,(name,spread,rise,branches) in enumerate([('SM_HillSpreading',.53,.34,11),('SM_HillSlender',.30,.54,13),('SM_HillForked',.43,.40,12)]):
    v=[];f=[];uv=[];r=random.Random(848+kind)
    def polygon(points,coords):
        n=len(v);v.extend(points);f.append(tuple(range(n,n+len(points))));uv.append(coords)
    def branch(a,b,w1,w2):
        a,b=Vector(a),Vector(b);axis=(b-a).normalized();left=axis.cross(Vector((0,1,0))).normalized();up=axis.cross(left)
        step=6
        def off(j):return left*math.cos(j*math.tau/step)+up*math.sin(j*math.tau/step)
        for j in range(step):
            polygon([a+off(j)*w1,a+off(j+1)*w1,b+off(j+1)*w2,b+off(j)*w2],[(.77,.05),(.98,.05),(.98,.96),(.77,.96)])
    def tuft(center,rad):
        center=Vector(center);off=r.uniform(0,math.tau);slot=r.randrange(3)
        rings=[];n=9
        for band in range(5):
            lat=(band/4-.5)*math.pi
            ring=[]
            for j in range(n):
                ang=off+math.tau*j/n+.12*math.sin(lat*3)
                rr=rad*(1+.13*math.sin(ang*3+.7)+.12*math.sin(ang*5+lat)+.07*math.cos(ang*2+lat*4))
                ring.append(center+Vector((rr*math.cos(lat)*math.cos(ang),rr*math.cos(lat)*math.sin(ang)*.88,rad*math.sin(lat)*.76)))
            rings.append(ring)
        for band in range(4):
            for j in range(n):
                p=[rings[band][j],rings[band][(j+1)%n],rings[band+1][(j+1)%n],rings[band+1][j]]
                coords=[((slot+.08+.84*s)/4,.07+.86*t) for s,t in [(j/n,band/4),((j+1)/n,band/4),((j+1)/n,(band+1)/4),(j/n,(band+1)/4)]]
                if band==0:p=p[1:];coords=coords[1:]
                if band==3:p=p[:3];coords=coords[:3]
                polygon(p,coords)
    bend=Vector((-.04+kind*.03,.015,.32))
    branch((0,0,-.012),bend,.057,.034);peak=Vector((.045,0,.70));branch(bend,peak,.035,.013)
    for i in range(branches):
        ang=i*2.399+r.uniform(-.27,.27);dist=spread*(.47+.47*math.sqrt((i+.3)/branches))
        mid=bend+Vector((dist*.44*math.cos(ang),dist*.44*math.sin(ang),.14+r.random()*.13))
        tip=Vector((dist*math.cos(ang),dist*math.sin(ang),.65+rise*.65*(1-dist/spread)+r.uniform(-.08,.12)))
        branch(bend,mid,.020,.014);branch(mid,tip,.014,.0045)
        tuft(tip,r.uniform(.17,.24))
        if i%3==0:tuft(mid.lerp(tip,.67)+Vector((.034,-.044,.05)),r.uniform(.15,.21))
    for j in range(6):
        ang=j*2.399;tuft((.13*math.cos(ang),.13*math.sin(ang),.77+.1*math.sin(ang)+.1*kind/3),.22)
    export(name.replace('Hill','Slope'),v,f,uv,True)
    species.append((np.asarray(v),f,uv))
for name,groups in [('SM_HillNearGroves',[(1470,-1320,7),(1820,-730,4),(1740,-364,3),(1890,850,5),(1540,1150,6)]),('SM_HillFarGroves',[(2470,-1750,12),(2830,-1130,9),(2530,-455,8),(2950,140,6),(2840,1060,13),(2380,1520,10),(3650,-885,10),(3740,925,11)])]:
    vv=[];ff=[];uu=[]
    rr=random.Random(128 if 'Near' in name else 2019)
    for cx,cy,num in groups:
        for j in range(num):
            p,faces,tex=species[rr.randrange(3)];x=cx+rr.gauss(0,83);y=cy+rr.gauss(0,149)
            z=ridge_height(x,y);angle=rr.random()*math.tau;ca=math.cos(angle);sa=math.sin(angle)
            height=rr.uniform(137,252) if 'Near' in name else rr.uniform(120,242)
            scale=height/100*np.array([rr.uniform(.9,1.24),rr.uniform(.86,1.1),1])
            q=(p*scale)@np.array([[ca,sa,0],[-sa,ca,0],[0,0,1]])+[x/100,-y/100,(z-2)/100]
            ix=len(vv);vv.extend(q);ff.extend([tuple(ix+k for k in face) for face in faces]);uu.extend(tex)
    export(name.replace('Hill','Slope'),vv,ff,uu,True)
v=[];f=[];uv=[]
for i in range(66):
    x=1850+i*61
    for j in range(129):
        y=-5600+j*87.5;v.append((x/100,-y/100,(ridge_height(x,y)-2)/100))
        if i and j:
            a=i*129+j;f.append((a,a-129,a-130,a-1));uv.append([(1,1),(0,1),(0,0),(1,0)])
export('SM_PastureRidges',v,f,uv,True)
