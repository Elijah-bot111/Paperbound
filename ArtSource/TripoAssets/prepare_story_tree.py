"""把 Tripo 山坡树烘成游戏用树。近树保留原作纹理，远树使用同一棵树的简化轮廓。"""
from pathlib import Path
from io import BytesIO
import math, random, sys
import bpy, numpy as np
from mathutils import Matrix
art=Path(__file__).resolve().parent
root=art.parents[1]
work=root/'Saved/TripoChecks'
out=art/'HillTree'
sys.path[:0]=[str(root/'Saved/MillWork/lib'),str(art)]
from scipy.spatial import cKDTree
from PIL import Image
from hillside import ridge_height

def open_donor():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(work/'HillTree_Paint.glb'))
    obj=next(obj for obj in bpy.context.scene.objects if obj.type=='MESH')
    obj.data.transform(obj.matrix_world.copy());obj.parent=None;obj.matrix_world=Matrix.Identity(4)
    bpy.context.view_layer.objects.active=obj
    return obj

donor=open_donor().data
donor.calc_loop_triangles()
positions=np.array([list(v.co) for v in donor.vertices])
faces=np.array([list(t.vertices) for t in donor.loop_triangles])
loop_indices=np.array([list(t.loops) for t in donor.loop_triangles])
source_uv=np.array([list(q.uv) for q in donor.uv_layers.active.data])[loop_indices]
img=next(i for i in bpy.data.images if i.packed_file)
pic=np.asarray(Image.open(BytesIO(img.packed_file.data)).convert('RGB'))
hi,wi=pic.shape[:2]
source_tri=positions[faces]
low,high=positions.min(0),positions.max(0);height=high[2]-low[2]
pivot=(low+high)/2;pivot[2]=low[2]

def export(obj):
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(out/(obj.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',colors_type='SRGB',add_leaf_bones=False,path_mode='STRIP')

# 从有色原树上分离树皮，保留扎进地面的根盘和真实分叉；枝叶另走半透明剪影。
import bmesh
points=(positions-pivot)/height
ctr=(source_tri.mean(1)-pivot)/height
uv0=source_uv.mean(1);color0=pic[((1-uv0[:,1])*hi).astype(int).clip(0,hi-1),(uv0[:,0]*wi).astype(int).clip(0,wi-1)].astype(float)
keep=(ctr[:,2]<.335)|((color0[:,1]/np.maximum(color0[:,0],1)<.744)&(ctr[:,2]<.85))
img=Image.fromarray(pic);img.thumbnail((2048,2048),Image.Resampling.LANCZOS);img.save(out/'T_FieldOakTripo.jpg',quality=94)
def geometry(obj):
    m=obj.data;m.calc_loop_triangles();uv=m.uv_layers.active
    return (np.array([list(v.co) for v in m.vertices]),np.array([list(f.vertices) for f in m.loop_triangles]),np.array([[list(uv.data[j].uv) for j in f.loops] for f in m.loop_triangles]))
shapes={}
for name,tri_budget,slot in [('SM_FieldOak',5200,'Hero'),('SM_FieldOakFar',1100,'Middle'),('OakGrove',480,'Grove'),('OakHorizon',220,'Horizon')]:
    obj=open_donor();m=obj.data;assert len(m.polygons)==len(keep)
    bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[b for b in bm.faces if not keep[b.index]],context='FACES')
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=height*.00009)
    bm.verts.ensure_lookup_table();todo=set(bm.verts);parts=[]
    while todo:
        v=todo.pop();part=[v]
        for v in part:
            for edge in v.link_edges:
                other=edge.other_vert(v)
                if other in todo:todo.remove(other);part.append(other)
        parts.append(part)
    primary=max(parts,key=len);others=[v for part in parts if part is not primary for v in part]
    if others:bmesh.ops.delete(bm,geom=others,context='VERTS')
    bm.to_mesh(m);bm.free();m.update();m.calc_loop_triangles()
    dec=obj.modifiers.new('保形减面','DECIMATE');dec.ratio=min(1,tri_budget/max(1,len(m.loop_triangles)));dec.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=dec.name);m=obj.data
    for vert in m.vertices:vert.co=(np.array(vert.co)-pivot)/height
    for f in m.polygons:f.use_smooth=True
    m.update();m.materials.clear();obj.name=name;shapes[slot]=geometry(obj)
    if slot in ['Hero','Middle']:export(obj)
    print('WOOD_LOD',slot,len(shapes[slot][1]),flush=True)

# 近景枝梢只用裁切贴图表现。每张枝梢两面都可见，树冠无需逐叶建模。
def sprays(name,count,seed,slot):
 rng=np.random.default_rng(seed);tri=source_tri
 c=(tri.mean(1)-pivot)/height
 normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(normal,axis=1);normal/=np.maximum(area[:,None],1e-10)
 rgb=pic[((1-source_uv.mean(1)[:,1])*hi).astype(int).clip(0,hi-1),(source_uv.mean(1)[:,0]*wi).astype(int).clip(0,wi-1)].astype(float)
 eligible=(c[:,2]>.38)&(rgb[:,1]>.77*rgb[:,0])&(rgb[:,1]>rgb[:,2]*1.10)&(normal[:,2]>-.6)
 prob=area*eligible;prob/=prob.sum()
 v=[];faces=[];uvs=[];chosen=[]
 for idx in rng.choice(len(c),size=count*25,replace=True,p=prob):
    center=c[idx]
    if any(np.linalg.norm(p-center)<(.024 if count>180 else .032 if count>75 else .052) for p in chosen):continue
    chosen.append(center.copy());n=normal[idx];radial=np.array([center[0],center[1],.24]);radial/=np.linalg.norm(radial)
    end=n*.55+radial*.70+np.array([0,0,.16]);end/=np.linalg.norm(end)
    az=rng.uniform(0,2*math.pi);side=np.array([math.cos(az),math.sin(az),.16*rng.uniform(-1,1)])
    side-=end*(end@side);side/=max(.001,np.linalg.norm(side))
    size=rng.uniform(.133,.211) if count>180 else rng.uniform(.16,.245) if count>75 else rng.uniform(.20,.29)
    anchor=center-end*size*.67;side*=size*.49;top=anchor+end*size
    j=len(v)
    # 两段微弯的枝叶片，可以从侧面看见厚度和朝向变化。
    middle=anchor+end*(size*.5)+n*size*.13
    v.extend([anchor-side,anchor+side,middle+side,middle-side,top+side,top-side])
    faces.extend([(j,j+1,j+2,j+3),(j+3,j+2,j+4,j+5)])
    uvs.extend([(0,0),(1,0),(1,.5),(0,.5),(1,1),(0,1)])
    if len(chosen)>=count:break
 bpy.ops.wm.read_factory_settings(use_empty=True);m=bpy.data.meshes.new(name);m.from_pydata(v,[],faces);m.update()
 uv=m.uv_layers.new()
 for l in m.loops:uv.data[l.index].uv=uvs[l.vertex_index]
 obj=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(obj);shapes[slot+'Leaves']=geometry(obj)
 if slot in ['Hero','Middle']:export(obj)
 print('TREE_CARDS',name,len(shapes[slot+'Leaves'][1]),flush=True)
sprays('SM_FieldLeafClose',330,81,'Hero');sprays('SM_FieldLeafMiddle',136,92,'Middle')
sprays('GroveLeaves',70,83,'Grove');sprays('HorizonLeaves',38,19,'Horizon')
from mill_lane import dry_site,ground

for batch,groups in [('Near',[(1470,-1320,7),(1820,-730,4),(1740,-364,3),(1890,850,5),(1540,1150,6)]),
                     ('Far',[(2470,-1750,12),(2830,-1130,9),(2530,-455,8),(2950,140,6),(2840,1060,13),(2380,1520,10),(3650,-885,10),(3740,925,11)])]:
    bpy.ops.wm.read_factory_settings(use_empty=True);vv=[];ff=[];uu=[];mats=[]
    rng=random.Random(228 if batch=='Near' else 901);index=0
    slot='Grove' if batch=='Near' else 'Horizon'
    wood=shapes[slot];leaves=shapes[slot+'Leaves']
    for cx,cy,count in groups:
        for j in range(count):
            x=cx+rng.gauss(0,88);y=cy+rng.gauss(0,151);yaw=rng.uniform(0,math.tau);c,s=math.cos(yaw),math.sin(yaw)
            size=rng.uniform(1.35,2.55);x,y=dry_site(x,y,size*52+14) if x<2200 else (x,y)
            z=ground(x,y) if x<1850 else ridge_height(x,y);origin=np.array([x/100,-y/100,(z-1)/100])
            lean=rng.uniform(-.055,.055);scale=np.array([size*rng.uniform(.91,1.10),size,size*rng.uniform(.93,1.08)])
            for imat,(vertices,tris,texcoords) in enumerate((wood,leaves)):
                copy=vertices.copy();copy[:,0]+=lean*copy[:,2];vv.extend((copy*scale)@np.array([[c,s,0],[-s,c,0],[0,0,1]])+origin)
                ff.extend(tris+index);index+=len(vertices);uu.extend(texcoords.reshape(-1,2));mats.extend([imat]*len(tris))
    name='SM_FieldForest'+batch;m=bpy.data.meshes.new(name);m.from_pydata(vv,[],ff);m.update()
    for n in ['A_Bark','B_Leaves']:m.materials.append(bpy.data.materials.new(n))
    uv=m.uv_layers.new()
    for l,val in zip(uv.data,uu):l.uv=val
    for f,slot_id in zip(m.polygons,mats):f.material_index=slot_id;f.use_smooth=slot_id==0
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);export(o)
    print('FOREST_3D',name,'trees',sum(c[-1] for c in groups),'tri_per_tree',len(wood[1])+len(leaves[1]),flush=True)
