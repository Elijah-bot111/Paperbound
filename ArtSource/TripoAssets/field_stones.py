"""按河岸与草坡分别雕刻页岩、花岗石、砂岩和水磨卵石，合并成一个可复烘场景资产。"""
from pathlib import Path
import math
import random
import sys
import bmesh
import bpy
import numpy as np

art = Path(__file__).resolve().parent
sys.path.insert(0,str(art))
sys.path.insert(0,str(art.parents[1]/'Saved/MillWork/lib'))
from PIL import Image
from mill_lane import ground, creek_profile, building_margin, grass_clearance, island_radius

rng = random.Random(8127)
bpy.ops.wm.read_factory_settings(use_empty=True)
# 共用细分种子顶点，只在生成时重塑轮廓、矿脉与断面。
seeds={}
for sub in (2,3):
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    bm.verts.index_update()
    seeds[sub]=([tuple(v.co) for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces])
    bm.free()
verts=[]; faces=[]; directions=[]; stones=[]
palette={'shale':(104,121,130), 'sand':(175,148,113), 'granite':(156,137,126),
         'cobble':(131,140,133), 'schist':(131,128,112)}
def stone(x,y,s,kind,river=False,bed=None):
    if island_radius(x,y)>.974 or (bed is None and (grass_clearance(x,y)<s*1.6+8 or building_margin(x,y)<s*1.5+12)):
        return
    ang=rng.uniform(-math.pi,math.pi)
    phase=rng.uniform(0,6.28)
    radius=s*rng.uniform(.82,1.06)
    length,width,height,exponent={
      'shale':(1.52,.78,.42,.78),'sand':(1.10,.83,.86,.72),
      'granite':(1.13,.98,.76,.91),'cobble':(1.13,.82,.57,1.02),
      'schist':(1.42,.70,.74,.80)}[kind]
    w=rng.uniform(.87,1.12)
    hue=[c+rng.uniform(-7,7) for c in palette[kind]]
    plane=rng.uniform(-.55,.55); tilt=rng.uniform(-.19,.19)
    polygons_start=len(verts)
    coords,triangles=seeds[3 if s>=11 else 2]
    stones.append((len(faces),len(triangles),s,kind,river,hue,phase,plane))
    for a,b,c in coords:
        variation=1+.084*math.sin(3*a+4*b+phase)*math.cos(2*c-3*b+phase)+.047*math.sin(6*a-3*b+2*c)
        def cut(t):return math.copysign(abs(t)**exponent,t)
        u=cut(a)*length*variation
        v=cut(b)*width*variation*w
        z=cut(c)*height*variation
        if kind=='shale':
            z=min(z,.29+.11*u-.09*v)+tilt*u
            u+=.20*c
        elif kind=='sand':
            u=min(u,.83+.14*v+.18*c)
            z=min(z,.62+.15*u+.07*v)
        elif kind=='schist':
            z=min(z,.47+.29*u+.20*v)
            v+=.15*u-.14*c
        elif kind=='granite':
            z=min(z,.71-.18*u+.08*v)
            v+=.13*c
        dx=radius*(u*math.cos(ang)-v*math.sin(ang))
        dy=radius*(u*math.sin(ang)+v*math.cos(ang))
        base=ground(x,y) if bed is None else bed
        verts.append(((x+dx)/100,-(y+dy)/100,(base+radius*(z-.045))/100))
        directions.append((a,b,c))
    for tri in triangles:
        faces.append(tuple(polygons_start+i for i in reversed(tri)))

# 地标大石朝向、宽高与周围碎石组成各异。避开主路径、屋基及桥口。
centers=[(-238,-296,27,'shale'),(-113,-365,20,'granite'),(-290,278,20,'sand'),(98,-375,19,'schist'),
         (158,-416,25,'shale'),(724,354,18,'granite'),(-815,480,32,'sand'),(-605,-406,22,'shale'),
         (1036,-918,25,'granite'),(1362,-324,30,'schist'),(1122,790,22,'shale'),(-1315,917,28,'granite'),
         (1930,1170,28,'schist'),(720,1460,25,'sand'),(2250,-560,29,'shale'),(-980,-1200,25,'sand')]
for x,y,size,kind in centers:
    stone(x,y,size,kind)
    for j in range(rng.choice((1,2,3))):
        a=rng.uniform(0,6.28);d=rng.uniform(1.6,2.5)*size
        stone(x+math.cos(a)*d,y+math.sin(a)*d,size*rng.uniform(.18,.48),rng.choice((kind,'cobble')))
for group in range(82):
    cx=rng.uniform(-1570,2200);cy,width,_=creek_profile(cx);side=rng.choice((-1,1))
    for _ in range(rng.randint(2,6)):
        x=cx+rng.gauss(0,24)
        cy,width,_=creek_profile(x)
        y=cy+side*width*rng.uniform(.91,1.15)
        stone(x,y,rng.triangular(3,14,6),rng.choice(('cobble','cobble','granite','shale','schist')),True)
def noise(x,y,z):
    """连续的三维颜料噪声；在经度接缝和每块石头的顶部都能接上。"""
    X,Y,Z=np.floor(x),np.floor(y),np.floor(z)
    a,b,c=x-X,y-Y,z-Z
    a,b,c=[v*v*(3-2*v) for v in (a,b,c)]
    out=np.zeros_like(x)
    for i in (0,1):
        for j in (0,1):
            for k in (0,1):
                q=np.sin((X+i)*127.1+(Y+j)*311.7+(Z+k)*74.7)*43758.5453
                out+=(q-np.floor(q))*(a if i else 1-a)*(b if j else 1-b)*(c if k else 1-c)
    return out

def paint_patch(width,height,stone_info,index):
    _,_,_,kind,wet,hue,phase,slope=stone_info
    j,i=np.mgrid[:height,:width]
    # 每个小图多画半圈经度和两个像素纬度，留足接缝、双线性过滤与远级 mip 的颜色。
    longitude=2*math.pi*((i+.5)/width*1.56-.28)
    latitude=math.pi*(.5-np.clip(((j+.5)-3)/(height-6),0,1))
    a,b,c=np.cos(latitude)*np.cos(longitude),np.cos(latitude)*np.sin(longitude),np.sin(latitude)
    seed=phase+index*.753
    wash=noise(2*a+seed,2.8*b-seed,2*c+seed*.31)
    chips=noise(11*a+seed,11*b-seed,17*c+seed*.7)
    tooth=noise(43*a+seed,51*b-seed,47*c+seed*.31)
    stratified=kind in ('shale','schist','sand')
    bedding=5.7*c+slope*a+.84*b+1.1*wash+.18*chips+phase
    ribbon=np.maximum(0,1-np.abs(bedding-np.round(bedding))*(9 if kind=='sand' else 15))
    variation=25*(wash-.5)+10*(chips-.5)+5*(tooth-.5)+8*c
    if stratified:
        variation+=ribbon*(14 if kind=='shale' else 19)
        variation+=3*np.sin(2*math.pi*bedding)
    else:
        variation+=np.clip((chips-.65)*48,0,15)-np.clip((tooth-.70)*50,0,15)
    warm=(wash-.5)*8
    base=np.array(hue)*(0.82 if wet else 1.0)
    rgb=np.stack((base[0]+variation+warm,base[1]+variation,base[2]+variation-warm+(4 if wet else 0)),axis=-1)
    if not wet:
        moss=np.clip((noise(3.1*a+seed,3.6*b-seed,3*c+seed*.23)+.12*chips+.12*c-.59)*3.2,0,.68)
        moss*=np.clip((c+.22)*1.6,0,1)
        green=np.array([116.,126.,82.])+np.expand_dims(15*(tooth-.5),2)
        rgb=rgb*(1-moss[:,:,None])+green*moss[:,:,None]
    rough=np.clip((.46 if wet else .84)+.13*(wash-.5)+.045*(chips-.5),.36,.94)
    return np.dstack((np.uint8(np.clip(rgb,0,255)),np.uint8(255*rough)))

def paint_atlas(mesh,texture_name):
    size=2048
    sizes=[256 if s[2]>=18 else 160 if s[2]>=11 else 96 if s[2]>=7 else 64 for s in stones]
    atlas=np.empty((size,size,4),dtype='uint8');atlas[:]=[119,124,117,200]
    uv=mesh.uv_layers.new(name='StonePigmentUV')
    coords=np.asarray(directions)
    longitude=np.arctan2(coords[:,1],coords[:,0])/(2*math.pi)%1.
    latitude=.5-np.arcsin(np.clip(coords[:,2],-1,1))/math.pi
    pole=np.abs(coords[:,2])>.9999
    x=y=row=0
    for index in sorted(range(len(stones)),key=lambda n:-sizes[n]):
        width=sizes[index];height=width//2
        if x+width>size: x=0;y+=row;row=0
        if y+height>size: raise ValueError(f'{texture_name} 容量不足')
        st=stones[index]
        atlas[y:y+height,x:x+width]=paint_patch(width,height,st,index)
        start,count=st[:2]
        for face_idx in range(start,start+count):
            face=mesh.polygons[face_idx]
            ids=list(face.vertices)
            lons=longitude[ids].copy()
            active=~pole[ids]
            vals=lons[active]
            if len(vals)>1 and np.ptp(vals)>.5:
                lons[lons<.5]+=1
                if lons[active].mean()>1.: lons-=1
            lons[~active]=lons[active].mean()
            for li,lon,vi in zip(face.loop_indices,lons,ids):
                uv.data[li].uv=((x+width*(lon+.28)/1.56)/size,1-(y+3+(height-6)*latitude[vi])/size)
        x+=width;row=max(row,height)
    Image.fromarray(atlas).save(art/(texture_name+'.png'))

def export(name,texture_name):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces);mesh.update()
    for p in mesh.polygons:
        p.use_smooth=True
    paint_atlas(mesh,texture_name)
    ob=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(art/(ob.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',colors_type='SRGB',mesh_smooth_type='FACE',add_leaf_bones=False)
    print('FIELD_STONES_READY',name,len(faces),'triangles')
export('SM_LaneRiverStones','T_LaneStonesPigment')
verts.clear();faces.clear();directions.clear();stones.clear()
from mill_stream_settings import wake_stones
for x,side,size in wake_stones:
    cy,_,level=creek_profile(x)
    stone(x,cy+side,size,'granite',True,level-2)
for _ in range(165):
    cx=rng.uniform(-2380,3200)
    u=rng.uniform(-.96,.96)
    for j in range(rng.randint(2,6)):
        x=cx+rng.gauss(0,17)
        cy,w,_=creek_profile(x);y=cy+w*u+rng.gauss(0,10)
        stone(x,y,rng.uniform(2,6),rng.choice(('cobble','shale','schist')),True,ground(x,y)+.25)
export('SM_StreamRiffleGravel','T_BrookStonesPigment')
