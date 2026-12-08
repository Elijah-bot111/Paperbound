"""重建坡上林带的枝干。

原先把原始树减面到 480/220 三角当林带枝干，减面后树干被压成倒锥形（近景是深色漏斗、远景是红色倒锥）。
改用已导出的 SM_FieldOakFar 枝干（1100 三角，树干与分叉完整），叶片沿用原林带网格里的卡片，
植树点按 prepare_story_tree.py 的随机序列复算，高度改用岛面/远山真实表面。"""
from pathlib import Path
import sys, math, random
import bpy, numpy as np
from mathutils import Matrix
art=Path(__file__).resolve().parent
out=art/'HillTree'
sys.path.insert(0,str(art))
from hillside import ridge_height
from mill_lane import dry_site, ground, grass_clearance
# 远山表面直接取 make_ridge 的同一个函数；旧版在这里另写一份，actor 平移后就和山体错位。
from make_ridge import surface as ridge_surface

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    m=obj.data;m.transform(obj.matrix_world.copy());obj.matrix_world=Matrix.Identity(4);m.calc_loop_triangles()
    v=np.array([list(p.co) for p in m.vertices])
    tris=np.array([list(t.vertices) for t in m.loop_triangles])
    uvl=m.uv_layers.active
    uv=np.array([[list(uvl.data[j].uv) for j in t.loops] for t in m.loop_triangles])
    mats=np.array([m.polygons[t.polygon_index].material_index for t in m.loop_triangles])
    return v,tris,uv,mats

def export(name,vv,ff,uu,mats):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m=bpy.data.meshes.new(name);m.from_pydata(vv,[],ff);m.update()
    for n in ['A_Bark','B_Leaves']:m.materials.append(bpy.data.materials.new(n))
    uv=m.uv_layers.new()
    for l,val in zip(uv.data,uu):l.uv=val
    for f,slot_id in zip(m.polygons,mats):f.material_index=slot_id;f.use_smooth=slot_id==0
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',colors_type='SRGB',add_leaf_bones=False,path_mode='STRIP')

def in_corridor(x,y):
    """磨坊拱门正前方的门廊走廊：迎客与推门的视线要留空。"""
    return 1600.<x<2110. and abs(y+150.)<140.

def off_road(x,y,size):
    """林带原先只避河道与桥头，会把树直接种在行走路线上。按根盘半径退到路沿之外，也不退进门廊走廊。"""
    need=15*size+32
    if grass_clearance(x,y)>=need and not in_corridor(x,y): return x,y
    for ring in range(1,45):
        steps=max(1,ring*7)
        for j in range(steps):
            theta=math.tau*j/steps
            nx,ny=dry_site(x+18*ring*math.cos(theta),y+18*ring*math.sin(theta),size*52+14)
            if grass_clearance(nx,ny)>=need and not in_corridor(nx,ny): return nx,ny
    return x,y

wv,wt,wuv,wmt=load(out/'SM_FieldOakFar.fbx')
assert (wmt==0).all() and len(wt)>1000
print('WOOD_TRUNK tris',len(wt),'z',round(float(wv[:,2].min()),3),round(float(wv[:,2].max()),3),flush=True)

GROUPS={'Near':[(1470,-1320,7),(1820,-730,4),(1740,-364,3),(1890,850,5),(1540,1150,6)]}
# 远景林带（原先的 Far 批）按要求整批删除：远山上那批树破碎且悬空，只留山体轮廓。
# 只重建近景林带；树数以文件里实际读到的为准——门廊走廊里那一棵在上一版导出时已经剔除，不再占位。
for batch in ('Near',):
    name='SM_FieldForest'+batch
    ov,ot,ouv,om=load(out/(name+'.fbx'))
    first=int(np.argmax(om==1));L=int(np.argmax(om[first:]==0));W=first
    n=len(om)//(W+L);assert n*(W+L)==len(om)
    rng=random.Random(228)
    vv=[];ff=[];uu=[];mats=[];index=0;tree=0
    for gi,(cx,cy,count) in enumerate(GROUPS[batch]):
        for j in range(count):
            x=cx+rng.gauss(0,88);y=cy+rng.gauss(0,151);yaw=rng.uniform(0,math.tau);c,s=math.cos(yaw),math.sin(yaw)
            size=rng.uniform(1.35,2.55);x,y=dry_site(x,y,size*52+14) if x<2200 else (x,y)
            lean=rng.uniform(-.055,.055);scale=np.array([size*rng.uniform(.91,1.10),size,size*rng.uniform(.93,1.08)])
            # 门廊走廊里的那一棵不种；文件里已经剔除，随机序列与其余树位置保持不变。
            if in_corridor(x,y): continue
            o0=np.array([x/100,-y/100,(ground(x,y)-1)/100])
            # 树干和树冠一起退到路沿之外：只挪树干会把树冠留在路中间。
            nx,ny=off_road(x,y,size);zn=ground(nx,ny)
            o1=np.array([nx/100,-ny/100,(zn-1)/100])
            R=np.array([[c,s,0],[-s,c,0],[0,0,1]])
            copy=wv.copy();copy[:,0]+=lean*copy[:,2]
            vv.extend((copy*scale)@R+o1);ff.extend(wt+index);index+=len(wv)
            uu.extend(wuv.reshape(-1,2));mats.extend([0]*len(wt))
            base=tree*(W+L)+W
            lv=ov[ot[base:base+L].ravel()]+(o1-o0)
            vv.extend(lv);ff.extend(np.arange(len(lv)).reshape(-1,3)+index);index+=len(lv)
            uu.extend(ouv[base:base+L].reshape(-1,2));mats.extend([1]*L)
            tree+=1
    assert tree==n
    export(name,vv,ff,uu,mats)
    print('FOREST_REBUILT',name,'trees',n,'tris',len(ff),'bark',len(wt),'leaf',L,flush=True)
