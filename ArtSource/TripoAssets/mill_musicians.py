"""磨坊乐队的近景模型。分段截面塑出肌肉、足爪及羽片，将三维笔触烘焙为模型自身的颜色贴图。"""
import bpy,bmesh,numpy as np,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
art=Path(__file__).resolve().parent;sys.path.insert(0,str(art))
from surface_bake import bake,smooth,mix
from math import pi,sin,cos
out=art/'Musicians';out.mkdir(exist_ok=True)
colors={'fur':'ac794f','ear':'794c38','cream':'e0c39a','nose':'3e302e','eye':'322425','iris':'684633','shine':'fff3cf','line':'564236','tag':'c99b51','collar':'57766e','wing':'9d4d34','plume':'315956','saddle':'bc703e','gold':'d9a34b','comb':'ad4941','throat':'c15c49','roost':'a35e40','hackle':'dfac61','claw':'c3a27b','hide':'a69a8e','mane':'66574d','tuft':'54473f','strap':'b8402a','pad':'5b4038','lid':'7d5a3c','lobe':'e8d5c2','wattle':'b8352c','beak':'d8a23c','shank':'d9a441','spur':'c9b48a'}
materials={}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True);materials.clear()
def material(key):
    if key not in materials:materials[key]=bpy.data.materials.new(key)
    return materials[key]
def ball(pos,scale,key,tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=pos);o=bpy.context.object;o.scale=scale;o.rotation_euler.y=math.radians(tilt);o.data.materials.append(material(key));return o
def disc(pos,normal,r,t,key):
    # 沿法线压扁的圆片（虹膜、瞳孔、高光）。
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=pos);o=bpy.context.object;o.scale=(r,r,t)
    o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(normal).normalized())
    o.data.materials.append(material(key));return o
def loft(name,nodes,key,n=18,uref=None):
    # 路径点包含中心、侧向半径及另一截面半径；顺着骨架保持截面连续。uref 指定侧向参考方向。
    vs=[];fs=[]
    for i,(x,y,z,a,b) in enumerate(nodes):
        t=(Vector(nodes[min(i+1,len(nodes)-1)][:3])-Vector(nodes[max(i-1,0)][:3])).normalized()
        u=Vector(uref) if uref is not None else Vector((0,1,0))
        u=(u-t*u.dot(t)).normalized()
        if u.length<.1:u=Vector((1,0,0))
        v=t.cross(u)
        for j in range(n):vs.append(Vector((x,y,z))+u*(a*cos(j*2*pi/n))+v*(b*sin(j*2*pi/n)))
        if i:
            for j in range(n):
                k=(j+1)%n;fs.append(((i-1)*n+j,(i-1)*n+k,i*n+k,i*n+j))
    fs.append(tuple(reversed(range(n))));fs.append(tuple(range(len(vs)-n,len(vs))))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(material(key));return o
def join(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();o=obs[0]
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o
def union(obs,voxel,ratio=.48):
    o=join(obs);o.data.remesh_voxel_size=voxel;bpy.ops.object.voxel_remesh()
    mod=o.modifiers.new('轮廓柔化','SMOOTH');mod.factor=.85;mod.iterations=3;bpy.ops.object.modifier_apply(modifier=mod.name)
    dec=o.modifiers.new('保轮廓减面','DECIMATE');dec.ratio=ratio;bpy.ops.object.modifier_apply(modifier=dec.name);return o
def tuft(p0,p1,p2,r,key,n=8):
    # 三点锥形毛簇：根部粗，尖端收成一点。
    return loft('毛簇',[(p0[0],p0[1],p0[2],r,r*.72),(p1[0],p1[1],p1[2],r*.62,r*.45),(p2[0],p2[1],p2[2],r*.12,r*.1)],key,n)
def band(center,axis,uref,ra,rb,hw,ht,key,seg=36,n=10):
    # 沿椭圆环扫出一圈带子（颈圈、铭牌环）。uref 指向 ra 那一侧。
    ax=Vector(axis).normalized();u=Vector(uref);u=(u-ax*u.dot(ax)).normalized();v=ax.cross(u).normalized()
    vs=[];fs=[]
    for i in range(seg):
        ang=2*pi*i/seg;ca,sa=cos(ang),sin(ang)
        d=u*(ra*ca)+v*(rb*sa);nr=(u*(ca/ra)+v*(sa/rb)).normalized()
        for j in range(n):
            a2=2*pi*j/n;vs.append(Vector(center)+d+nr*(ht*cos(a2))+ax*(hw*sin(a2)))
    for i in range(seg):
        i2=(i+1)%seg
        for j in range(n):
            j2=(j+1)%n;fs.append((i*n+j,i*n+j2,i2*n+j2,i2*n+j))
    me=bpy.data.meshes.new('带');me.from_pydata(vs,[],fs);me.update()
    o=bpy.data.objects.new('带',me);bpy.context.collection.objects.link(o);o.data.materials.append(material(key));return o
def dog():
    # 躯干：深胸、收腹、肩隆、圆胯。x 向前，z 向上；a 是左右半径，b 是上下半径。
    core=[loft('肋笼与腰背',[(-21.6,0,31.7,1.9,3.),(-19.6,0,31.7,4.3,5.8),(-16.0,0,31.5,6.5,6.8),(-12.,0,31.5,6.7,6.8),(-8.4,0,31.1,5.9,6.5),(-4.,0,30.3,6.5,7.5),(1.,0,29.,7.6,9.3),(6.2,0,28.4,8.0,10.9),(10.8,0,28.2,7.8,11.2),(14.,0,28.8,6.7,10.0),(17.6,0,30.1,4.9,8.1),(19.1,0,31.1,2.3,4.1)],'fur',n=28),
     loft('颈',[(8.8,0,32.5,7.0,8.0),(12.3,0,35.8,6.8,7.7),(15.4,0,39.3,5.9,6.5),(17.6,0,42.5,5.1,5.8),(19.3,0,45.9,4.7,5.4)],'fur',n=22),
     ball((19.8,0,46.1),(7.5,6.4,6.4),'fur'),
     loft('上颌',[(21.4,0,45.4,4.9,4.45),(24.4,0,44.7,4.45,3.7),(27.4,0,44.0,3.45,2.9),(30.0,0,43.4,2.7,2.15),(31.8,0,43.0,1.55,1.35)],'fur',n=22),
     loft('下颌',[(20.8,0,42.7,4.15,2.55),(24.4,0,41.85,3.6,1.95),(27.6,0,41.15,2.55,1.35),(30.0,0,41.0,1.35,.85)],'fur',n=18),
     ball((16.3,0,25.1),(4.0,5.25,5.9),'fur')]
    for s in (-1,1):
        # 前腿：肩胛 → 肘 → 前臂 → 腕 → 掌 → 脚
        core.append(loft('肩胛与前腿',[(4.5,s*2.4,35.2,1.2,1.6),(5.5,s*3.6,34.4,3.25,4.),(8.0,s*5.45,31.6,4.0,4.55),(11.8,s*5.8,27.7,3.65,4.15),(11.1,s*5.9,23.1,3.15,3.65),(10.0,s*6.0,19.3,2.75,3.0),(10.8,s*6.15,15.2,2.0,2.15),(11.7,s*6.3,9.2,1.65,1.8),(12.05,s*6.35,6.6,1.8,1.9),(12.5,s*6.4,4.7,1.55,1.65),(13.8,s*6.5,2.35,2.25,1.75)],'fur',n=18))
        core.append(loft('臀部与后肢',[(-17.5,s*1.8,33.9,1.0,1.2),(-16.5,s*2.55,33.3,2.5,3.35),(-16.,s*3.55,32.65,3.35,4.0),(-15.,s*5.1,29.3,4.35,5.8),(-12.7,s*5.55,25.4,4.,5.15),(-10.2,s*5.9,21.,3.35,3.8),(-10.25,s*6.05,19.1,2.85,3.35),(-12.5,s*6.15,16.3,2.7,3.25),(-15.5,s*6.4,12.6,2.08,2.45),(-16.2,s*6.5,10.6,1.7,1.75),(-15.75,s*6.5,8.75,1.42,1.55),(-14.6,s*6.5,5.3,1.38,1.48),(-13.2,s*6.6,2.4,2.1,1.7)],'fur',n=18))
        # 爪垫、脚趾与腕、跖一起雕刻融合，缝隙只落在趾尖。
        for fx,fy in ((13.8,s*6.5),(-13.2,s*6.6)):
            core.append(ball((fx+1.0,fy,1.6),(2.28,2.20,1.37),'fur'))
            for k in (-1.5,-.5,.5,1.5):
                advance=.34*(1.5-abs(k))
                core.append(loft('趾垫',[(fx+.85,fy+k*.70,1.85,.85,.95),(fx+2.1+advance,fy+k*.91,1.32,.84,.85),(fx+3.36+advance,fy+k*1.02,.85,.51,.52)],'fur',n=12))
        core.extend([ball((21.0,s*4.8,43.5),(3.65,2.05,3.1),'fur'),ball((23.25,s*4.25,48.75),(2.35,1.85,1.35),'fur')])
    core.append(loft('尾',[(-17.5,0,32.4,2.6,2.7),(-21.0,.25,32.3,2.5,2.5),(-25.,.75,32.5,2.15,2.15),(-29.,1.4,33.45,1.85,1.85),(-33.,2.15,35.6,1.45,1.45),(-36.,2.9,38.4,1.02,1.05),(-38.1,3.4,41.0,.36,.38),(-38.65,3.65,41.8,.08,.09)],'fur',n=16))
    union(core,.42,.56)
    for s in (-1,1):
        # 耳：薄片，自头顶两侧垂下贴着脸颊
        loft('垂耳',[(17.5,s*4.5,50.1,.72,1.55),(17.35,s*5.85,49.4,1.,2.35),(16.8,s*6.7,47.2,1.02,3.15),(15.9,s*7.2,44.1,.89,3.65),(15.25,s*7.4,40.4,.88,3.68),(15.1,s*7.5,37.7,.77,3.25),(15.5,s*7.6,35.6,.62,2.3),(16.3,s*7.5,34.6,.25,.95)],'ear',n=22)
        loft('薄下唇',[(24.35,s*3.72,42.2,.08,.11),(25.9,s*3.55,41.95,.12,.15),(27.6,s*2.96,41.85,.115,.15),(29.15,s*2.33,41.95,.09,.11),(30.1,s*1.73,42.1,.045,.05)],'line',n=8)
        # 眼：沿眼球外法线依次叠虹膜、瞳孔与高光；眼睑画进贴图
        e=Vector((24.05,s*4.72,47.25));n=Vector((.56,s*.82,.13)).normalized()
        disc(e,n,1.23,.70,'eye')
        disc(e+n*.48,n,.87,.28,'iris')
        disc(e+n*.64,n,.52,.23,'eye')
        disc(e+n*.83+Vector((.14,0,.30)),n,.21,.12,'shine')
        lid=[]
        side_axis=Vector((n.y,-n.x,0)).normalized()
        for t in range(9):
            u=t/8;ang=.05*pi+.9*pi*u
            pt=e+n*.40+side_axis*(1.25*cos(ang))+Vector((0,0,.93*sin(ang)))
            r=.07+.15*sin(ang)
            lid.append((*pt,r,r))
        loft('上眼睑',lid,'lid',n=8)
        # 脚掌与脚趾
        for fx,fy in ((13.8,s*6.5),(-13.2,s*6.6)):
            for k in (-1.5,-.5,.5,1.5):
                advance=.34*(1.5-abs(k))
                loft('爪',[(fx+3.22+advance,fy+k,1.04,.29,.30),(fx+3.74+advance,fy+k*1.04,.57,.12,.13),(fx+3.83+advance,fy+k*1.04,.48,.055,.055)],'claw',n=8)
    ball((32.0,0,43.2),(1.3,1.8,1.2),'nose')
    for s in (-1,1):ball((32.5,s*.75,42.8),(.38,.45,.34),'eye')
    # 颈圈、D 形环与铭牌：颈圈贴着颈根外表面一圈，铭牌挂在胸前最低点。
    band(Vector((13.6,0,37.2)),Vector((8.6,0,11.2)).normalized(),(0,1,0),6.7,7.4,1.22,.43,'collar')
    band(Vector((19.5,0,33.0)),(0,1,0),(1,0,0),1.15,1.15,.26,.26,'tag',seg=18,n=6)
    ball((19.9,0,31.3),(1.6,.6,1.6),'tag')
def bird():
    # 躯干：胸深背圆、尾基上翘。x 向前，z 向上；a 是左右半径，b 是上下半径。
    core=[loft('躯干',[(-12.5,0,28.2,3.6,4.0),(-9.5,0,27.4,5.6,6.2),(-5.0,0,26.2,7.0,7.8),(.5,0,25.4,7.6,8.6),(6.0,0,25.0,7.6,8.6),(10.5,0,25.2,6.8,7.6),(13.6,0,25.6,5.2,5.8),(15.4,0,26.0,3.2,3.6),(16.2,0,26.4,1.2,1.4)],'roost',n=22),
     loft('尾基',[(-10.5,0,29.5,4.4,4.6),(-13.8,0,32.5,3.5,3.7),(-16.2,0,35.0,2.5,2.7)],'roost',n=16),
     loft('颈',[(4.0,0,28.5,6.2,6.4),(6.2,0,32.8,5.4,5.6),(7.8,0,36.6,4.4,4.6),(8.8,0,39.4,3.6,3.8)],'roost',n=18),
     ball((9.4,0,40.6),(3.9,3.3,4.0),'roost')]
    body=union(core,.45,.56);bpy.context.view_layer.update()
    def reach(origin,direction,limit=99.):
        # 自外向内打射线，取身体外表面离 origin 的距离；打空或跑出轮廓返回 None。
        o=Vector(origin);d=Vector(direction).normalized()
        hit,loc,nor,_=body.ray_cast(o+d*30.,-d)
        if not hit:return None
        dist=(loc-o).length
        return dist if dist<=limit else None
    def neck(z):return 4.0+(z-28.5)*.44
    # 颈羽披肩：自颈上段垂下，贴着颈与肩的表面向外飘；羽片宽面沿颈的切向。
    for j in range(15):
        th=math.radians(-168+336*j/14.0);ca,sa=cos(th),sin(th);pts=[]
        for z,off in ((38.6,.3),(36.8,.4),(35.0,.5),(33.2,.6),(31.4,.7),(29.6,.8),(27.8,.9)):
            ax=(neck(z),0,z);r=reach(ax,(ca,sa,0),10.5)
            if r is None:break
            pts.append((ax[0]+ca*(r+off),ax[1]+sa*(r+off),z))
        if len(pts)<3:continue
        p,q=pts[-1],pts[-2]
        pts[-1]=(p[0]+(p[0]-q[0])*.3,p[1]+(p[1]-q[1])*.3,p[2]-.8)
        n=len(pts);nodes=[(x,y,z,1.9 if i<n-1 else 1.25,.42) for i,(x,y,z) in enumerate(pts)]
        nodes.append((nodes[-1][0],nodes[-1][1],nodes[-1][2]-.8,.3,.1))
        loft('颈羽',nodes,'hackle',n=10,uref=(-sa,ca,0))
    for s in (-1,1):
        def side(x,z,off):
            r=reach((x,0,z),(0,s,0),12.)
            return s*((r if r is not None else 6.5)+off)
        # 翅：肩弓 + 覆羽（在外）+ 飞羽（在内，尖端向后压在背上）
        ball((2.0,side(2.0,27.4,.9),27.4),(5.6,1.4,3.8),'saddle',-8)
        for j in range(5):
            row=[(4.6-j*1.1,28.4-j*.45,.9),(1.6-j*1.2,26.8-j*.5,1.0),(-1.8-j*1.1,25.4-j*.55,.9),(-4.4-j*.9,24.6-j*.5,.75)]
            nodes=[(x,side(x,z,o),z,1.0,2.0) for x,z,o in row]
            x,z=-5.4-j*.9,24.2-j*.5
            nodes.append((x,side(x,z,.55),z,.15,.25))
            loft('覆羽',nodes,'saddle',n=10)
        for j in range(7):
            a=j/6.0
            row=[(1.8-j*.4,27.4-j*.6,.7),(-1.4-j*.5,26.4-j*.6,.8),(-5.2-j*.6,25.5-j*.55,.8),(-8.4-1.4*a,24.9-1.0*a,.65)]
            nodes=[(x,side(x,z,o),z,.7,1.4) for x,z,o in row]
            x,z=-9.6-2.0*a,24.4-1.2*a
            nodes.append((x,side(x,z,.45),z,.3,.35))
            loft('飞羽',nodes,'wing',n=10)
        # 主尾羽（硬，扇形）与镰羽（长而弯，尾端下垂）
        for j in range(5):
            a=(j-2)/2.0
            loft('尾羽',[(-13.6,s*(.7+abs(a)*1.5),35.4,.55,1.5),(-18.2,s*(1.5+abs(a)*2.2),38.4,.6,1.7),(-22.6,s*(2.2+abs(a)*2.8),40.0,.55,1.6),(-25.8,s*(2.7+abs(a)*3.2),39.4,.4,1.2),(-27.6,s*(2.9+abs(a)*3.4),37.6,.3,.4)],'plume',n=10)
        for j in range(3):
            a=j/2.0
            loft('镰羽',[(-13.2,s*(1.0+j*.7),35.0,.5,1.4),(-17.0,s*(1.7+j*.9),39.6,.55,1.6),(-21.0-j*.7,s*(2.3+j*1.0),42.4+j*.6,.55,1.6),(-24.6-j*.9,s*(2.8+j*1.1),42.2+j*.5,.5,1.5),(-27.6-j*1.0,s*(3.1+j*1.1),39.2+j*.9,.42,1.3),(-29.6-j*1.1,s*(3.3+j*1.1),35.2+j*1.2,.3,.95),(-30.6-j*1.1,s*(3.4+j*1.1),31.6+j*1.4,.22,.3)],'plume',n=10)
        # 眼、虹膜、瞳孔、高光；耳叶；肉垂
        e=Vector((11.6,s*2.25,41.6));n=Vector((.558,s*.797,.241)).normalized()
        ball(e,(.85,.62,.85),'eye')
        disc(e+n*.45,n,.62,.28,'iris')
        disc(e+n*.60,n,.40,.22,'eye')
        disc(e+n*.78+Vector((.1,0,.25)),n,.2,.14,'shine')
        ball((8.6,s*3.0,39.8),(1.0,.45,1.2),'lobe')
        loft('肉垂',[(12.0,s*1.4,38.2,.42,.8),(12.2,s*1.7,36.6,.5,1.05),(12.1,s*1.8,35.2,.42,.85),(12.0,s*1.8,34.2,.12,.25)],'wattle',n=10)
        # 腿：腿羽（胫）→ 跗跖（鳞）→ 距 → 三前趾一后趾 + 爪
        loft('腿羽',[(1.5,s*3.0,20.5,2.5,2.9),(.6,s*3.4,16.0,2.0,2.3),(-.2,s*3.6,12.6,.95,1.05)],'roost',n=12)
        loft('跗跖',[(-.2,s*3.7,12.8,1.35,1.45),(.5,s*3.8,7.0,1.1,1.2),(1.3,s*3.9,2.2,1.25,1.35)],'shank',n=12)
        loft('距',[(.2,s*3.7,5.6,.55,.55),(-1.2,s*3.7,5.0,.4,.4),(-2.2,s*3.7,4.5,.1,.12)],'spur',n=8)
        for ang in (-32,0,32):
            dx=cos(math.radians(ang));dy=sin(math.radians(ang))
            loft('趾',[(1.3,s*3.9,1.9,.8,.75),(1.3+3.0*dx,s*3.9+3.0*dy,1.2,.66,.62),(1.3+5.4*dx,s*3.9+5.4*dy,.75,.4,.4)],'shank',n=8)
            loft('爪',[(1.3+5.4*dx,s*3.9+5.4*dy,.75,.36,.36),(1.3+6.6*dx,s*3.9+6.6*dy,.3,.1,.12)],'claw',n=8)
        loft('后趾',[(1.0,s*3.9,1.9,.72,.68),(-1.4,s*3.9,1.2,.56,.54),(-2.9,s*3.9,.75,.34,.34)],'shank',n=8)
        loft('后爪',[(-2.9,s*3.9,.75,.32,.32),(-3.9,s*3.9,.3,.1,.12)],'claw',n=8)
    # 喙：上喙与下喙
    loft('上喙',[(12.4,0,41.2,1.4,1.4),(14.2,0,40.9,1.15,1.1),(15.6,0,40.5,.72,.68),(16.6,0,40.0,.12,.14)],'beak',n=12)
    loft('下喙',[(12.2,0,40.0,1.1,.85),(14.0,0,39.6,.9,.66),(15.3,0,39.2,.48,.38),(16.1,0,39.0,.1,.12)],'beak',n=12)
    # 单冠：基座 + 五枚冠齿
    loft('冠基',[(4.4,0,43.0,.9,1.2),(8.0,0,43.9,.9,1.3),(11.8,0,43.2,.8,1.1)],'comb',n=10)
    for j in range(5):
        a=j/4.0
        loft('冠齿',[(5.0+6.4*a,0,43.6,.75,1.35),(5.5+6.4*a,0,45.6+.9*sin(a*pi),.6,1.05),(6.1+6.4*a,0,47.0+1.3*sin(a*pi),.12,.25)],'comb',n=10)
def donkey():
    bpy.ops.wm.fbx_import(filepath=str(art.parent/'Mill/DonkeySource.fbx'));src=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    bm=bmesh.new();bm.from_mesh(src.data);bm.transform(src.matrix_world);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>-.25 or v.co.z<.51],context='VERTS')
    todo=set(bm.verts);parts=[]
    while todo:
        v=todo.pop();g={v};q=[v]
        while q:
            v=q.pop()
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in todo:todo.remove(n);q.append(n);g.add(n)
        parts.append(g)
    part_objs=[]
    for i,g in enumerate(sorted(parts,key=len,reverse=True)):
        vs=list(g);look={v:j for j,v in enumerate(vs)};fs={f for v in g for f in v.link_faces}
        coords=[((v.co.x+.265)*267,(v.co.y+.406)*267,(v.co.z-.526)*267) for v in vs]
        mesh=bpy.data.meshes.new('部位');mesh.from_pydata(coords,[],[[look[v] for v in f.verts] for f in fs]);mesh.update()
        o=bpy.data.objects.new('原模雕修',mesh);bpy.context.collection.objects.link(o);mesh.materials.append(material(('hide','mane','tuft','eye','eye')[min(4,i)]));part_objs.append(o)
        mod=o.modifiers.new('平滑鬃毛与鼻梁','SUBSURF');mod.levels=1;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
    bm.free();bpy.data.objects.remove(src,do_unlink=True)
    for side,cy in ((1,5.55),(-1,-7.65)):
        ball((51.8,cy,91.5),(2.15,1.5,2.45),'eye')
        ball((52.6,cy+side*1.13,92.4),(.58,.46,.64),'shine')
        ball((64.6,side*4.4-1.0,73.8),(2.05,1.24,1.12),'nose',-13)
    # 围巾完全取自源模型自带的雕刻（绕颈一圈的宽带、胸前结、两条垂带），不再另加配件；
    # 上色遮罩在 finish() 的 shade() 里按实测几何给出。
def finish(name):
    o=join([o for o in bpy.context.scene.objects if o.type=='MESH'])
    o.name='SM_'+name
    for p in o.data.polygons:p.use_smooth=True
    keys=[m.name for m in o.data.materials]
    palette=np.array([[int(colors[k][a:a+2],16) for a in (0,2,4)] for k in keys],dtype=float)
    def shade(q,ij,mid):
        x,y,z=q.T;rgb=palette[mid].copy();streak=None
        def zone(key):
            return np.flatnonzero(mid==keys.index(key)) if key in keys else np.zeros(0,int)
        if name=='OldDonkey':
            h=zone('hide');X,Y,Z=x[h],y[h],z[h]
            base=rgb[h]
            base=mix(base,np.array([204,184,159]),np.maximum(smooth((X-48)/14)*smooth((88-Z)/10),.8*smooth((54-Z)/14)*smooth((Z-15)/14)))
            base=mix(base,np.array([78,68,60]),smooth((12-Z)/8))
            # 灰褐毛色、耳内暖色及驴背十字纹均与身体位置绑定。
            ear=smooth((Z-103)/11)*smooth((X-20)/12)
            base=mix(base,np.array([166,123,112]),ear*.77)
            mark=np.exp(-((Y+1)/3.3)**2)*smooth((Z-69)/8)+.53*np.exp(-((X-5)/4.1)**2)*smooth((Z-58)/13)
            rgb[h]=mix(base,np.array([91.,77.,67.]),np.clip(mark*.53,0,.72))
            # 源模型自带的围巾：绕颈一圈的宽带、胸前结、两条垂带。
            # 颈轴坐标系（轴向 0.702,0,0.712，过 (18,0,68)）：实测围巾圈在 t≈-6、半宽约 3.4。
            ax=np.array([.702,0,.712]);c0=np.array([18.,0.,68.])
            t=(X-c0[0])*ax[0]+(Y-c0[1])*ax[1]+(Z-c0[2])*ax[2]
            ring=smooth((4.2-np.abs(t+6.0))/1.0)
            knot=smooth((X-21.6)/1.0)*smooth((30.4-X)/1.0)*smooth((Y+4.2)/.9)*smooth((2.8-Y)/.9)*smooth((Z-47.8)/1.0)*smooth((55.2-Z)/1.0)
            def lobe(yc,hw):
                return smooth((hw-np.abs(Y-yc))/.8)*smooth((X-22.3)/1.0)*smooth((28.8-X)/1.0)*smooth((Z-37.6)/1.0)*smooth((49.4-Z)/1.0)
            tails=np.maximum(lobe(-3.75,2.6),lobe(2.9,2.7))
            scarf=np.maximum(np.maximum(ring,knot),tails)
            rgb[h]=mix(rgb[h],np.array([184,64,42.]),scarf)
        elif name=='LaneHound':
            h=zone('fur');X,Y,Z=x[h],y[h],z[h]
            base=rgb[h]
            # 背脊深、腹部浅、胸口奶油色、口吻与四肢下段转淡、脚掌与尾尖最浅。
            base=mix(base,np.array([124,82,52.]),smooth((Z-31)/8)*smooth((9-np.abs(Y))/7)*.6)
            base=mix(base,np.array([198,166,126.]),smooth((25-Z)/7)*smooth((9-np.abs(Y))/7)*.55)
            base=mix(base,np.array([222,194,152.]),smooth((X-11)/6)*smooth((37-Z)/6)*smooth((Z-17)/7)*smooth((8.5-np.abs(Y))/5)*.85)
            base=mix(base,np.array([214,186,148.]),smooth((X-24)/5)*smooth((47-Z)/4)*smooth((Z-39.5)/3)*smooth((5.5-np.abs(Y))/4)*.5)
            base=mix(base,np.array([196,162,120.]),smooth((11-Z)/6)*.45)
            base=mix(base,np.array([208,180,140.]),smooth((3.4-Z)/1.6)*.6)
            base=mix(base,np.array([222,198,160.]),smooth((-18-X)/4)*smooth((Z-42)/5)*.8)
            # 老猎犬的深栗色背鞍、浅奶油灰的口鼻与眉尖连续跨过 UV 岛。
            saddle=np.exp(-((X+3.)/16.8)**4)*smooth((Z-24.5-.018*(X+3.)**2)/8.)*smooth((17.-X)/10.)
            base=mix(base,np.array([75.,56.,48.]),saddle*.93)
            bib=smooth((X-8.5)/7.)*smooth((37.-Z)/9.)*smooth((Z-16.)/6.)*smooth((9.-np.abs(Y))/5.)
            base=mix(base,np.array([222.,201.,169.]),bib*.76)
            muzzle=smooth((X-23.)/5.)*smooth((48.-Z)/5.)
            brow=np.exp(-((X-23.5)/1.55)**2-((np.abs(Y)-5.35)/1.18)**2-((Z-49.05)/.88)**2)
            base=mix(base,np.array([221.,200.,169.]),np.maximum(muzzle*.83,brow*.49))
            # 口鼻边细小的毛囊点跟随表面，而不会在转头时游动。
            freckles=np.zeros(len(X))
            for fx,fz,fy in ((26.2,43.0,3.8),(27.1,43.7,3.48),(28.15,43.08,3.05),(26.7,42.53,3.3),(28.9,43.55,2.88)):
                freckles=np.maximum(freckles,np.exp(-((X-fx)/.23)**2-((Z-fz)/.19)**2-((np.abs(Y)-fy)/.62)**2))
            base=mix(base,np.array([101.,77.,63.]),freckles*.65)
            rgb[h]=base
            h=zone('ear');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(rgb[h],np.array([81.,54.,45.]),smooth((Z-39)/11)*.65)
            fold=np.exp(-((X-15.65-.085*(Z-39))/.40)**2)*smooth((Z-36)/5)*smooth((50.-Z)/4)
            rgb[h]=mix(rgb[h],np.array([154.,104.,77.]),fold*.32)
            h=zone('cream');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(rgb[h],np.array([232,206,166.]),smooth((Z-22)/4)*.5)
            h=zone('nose');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(rgb[h],np.array([112,100,98.]),smooth((Z-43.5)/.7)*.35)
            h=zone('claw');rgb[h]=mix(rgb[h],np.array([150,124,96.]),np.full(len(h),.5))
            h=zone('tag');rgb[h]=mix(rgb[h],np.array([236,196,110.]),np.full(len(h),.5))
            h=zone('collar');X,Y,Z=x[h],y[h],z[h]
            ax=np.array([.608,0,.794]);c=np.array([13.6,0,37.2]);u=np.array([0,1,0]);v=np.cross(ax,u)
            d=np.stack([X-c[0],Y-c[1],Z-c[2]],1);t=d@ax;ang=np.arctan2(d@v/7.5,d@u/6.8)
            rgb[h]=mix(mix(rgb[h],np.array([112,152,142.]),smooth((.75-np.abs(t))/.35)*.55),np.array([44,84,82.]),(.5+.5*np.sin(ang*26))*.22)
            h=zone('iris');X,Y,Z=x[h],y[h],z[h]
            r=np.sqrt(((X-25.2)/.95)**2+((np.abs(Y)-5.47)/.95)**2+((Z-47.14)/.95)**2)
            rgb[h]=mix(np.array([152,106,56.]),np.array([92,58,34.]),smooth(r))
            h=zone('eye');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(rgb[h],np.array([74,54,44.]),smooth((Z-47.9)/.5)*smooth((27-X)/2)*.85)
            streak=(1.9*np.sin(z*8.3+2.4*np.sin(x*.45)+1.7*np.sin(y*1.3))+1.2*np.sin(z*13.7+1.9*np.sin(x*.7+y*.9))+.9*np.sin(y*10.9+z*3.7+1.5*np.sin(x*.8)))*np.isin(mid,[i for i,k in enumerate(keys) if k in ('fur','ear','cream')])
        elif name=='LaneRooster':
            h=zone('roost');X,Y,Z=x[h],y[h],z[h]
            base=rgb[h]
            # 背与肩橙红、颈金、胸深红褐、腹与腿羽更暗、尾基转墨绿。
            base=mix(base,np.array([196,104,48.]),smooth((Z-27)/5)*.7)
            base=mix(base,np.array([214,152,80.]),smooth((Z-31)/4)*smooth((X-1)/5)*smooth((39.5-Z)/2)*.75)
            base=mix(base,np.array([178,86,58.]),smooth((Z-39.5)/2)*.6)
            base=mix(base,np.array([116,48,36.]),smooth((28.5-Z)/5)*smooth((X-1)/6)*.7)
            base=mix(base,np.array([84,44,36.]),smooth((22-Z)/6)*.7)
            base=mix(base,np.array([36,60,58.]),smooth((-9-X)/5)*smooth((Z-28)/4)*.75)
            rgb[h]=base
            h=zone('saddle');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(rgb[h],np.array([212,134,62.]),smooth((Z-26)/4)*.5)
            h=zone('wing');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(mix(rgb[h],np.array([86,54,42.]),smooth((-3-X)/8)*.65),np.array([118,70,46.]),(.5+.5*np.sin(Z*1.9+X*.9))*.25)
            h=zone('hackle');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(np.array([186,104,50.]),np.array([228,172,98.]),smooth((37-Z)/11))
            h=zone('plume');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(np.array([22,40,42.]),np.array([58,98,84.]),(.5+.5*np.sin(Z*1.1+X*.45+Y*.8))*.6)
            h=zone('comb');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(np.array([168,40,38.]),np.array([214,66,54.]),smooth((Z-43.4)/3.2))
            h=zone('wattle');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(np.array([198,48,44.]),np.array([150,34,34.]),smooth((36-Z)/3))
            h=zone('lobe');rgb[h]=np.array([238,216,202.])
            h=zone('beak');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(np.array([186,138,58.]),np.array([222,170,72.]),smooth((X-12.4)/4))
            h=zone('shank');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(np.array([214,162,64.]),np.array([176,124,48.]),(.5+.5*np.sin(Z*5.2))*.3)
            h=zone('spur');rgb[h]=np.array([196,176,138.])
            h=zone('claw');rgb[h]=np.array([168,138,104.])
            h=zone('iris');rgb[h]=np.array([196,118,40.])
            h=zone('eye');X,Y,Z=x[h],y[h],z[h]
            rgb[h]=mix(rgb[h],np.array([150,70,56.]),smooth((Z-42.0)/.3)*.8)
            streak=(1.6*np.sin(z*7.9+x*3.1+1.8*np.sin(y*1.4))+1.1*np.sin(z*12.7-x*2.3+1.6*np.sin(y*2.2))+.8*np.sin(y*9.7+z*4.1+1.4*np.sin(x*.9)))*np.isin(mid,[i for i,k in enumerate(keys) if k in ('roost','saddle','wing','hackle','plume')])
        grain=1.25*np.sin(x*7.2+z*9.1+np.sin(y*3.1))+1.15*np.sin(z*3.8-y*2.3+x*.9)+2.15*np.sin(.18*x+.21*z+.11*y)
        if streak is not None:grain=grain+streak
        return rgb+grain[:,None]
    bake(o,out/('T_'+name+'.png'),shade,2048,split_overlap=True)
    o.data.materials.clear();o.data.materials.append(material('fur'))
    for p in o.data.polygons:p.material_index=0
    o.data.transform(Matrix.Scale(.01,4))
    bpy.ops.export_scene.fbx(filepath=str(out/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False,mesh_smooth_type='FACE')
    print('PAINTED_FIGURE',name,len(o.data.polygons),flush=True)
import os
for name,build in (('LaneHound',dog),('LaneRooster',bird),('OldDonkey',donkey)):
    if os.environ.get('ONLY_FIGURE') and name!=os.environ['ONLY_FIGURE']:continue
    reset();build();finish(name)
