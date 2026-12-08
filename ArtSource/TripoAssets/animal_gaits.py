"""为磨坊岛的现有贴图动物绑定四足或双足骨架，制作按实际行走速度播放的小步循环。"""
import math,sys,os
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/"Saved/MillWork/lib"))
sys.path.insert(0,str(root))
import donkey_walk
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
out=root/'Musicians/Gaits';out.mkdir(exist_ok=True)
# 名称、足数、肩高占比、每秒米数、一个同脚周期的帧数。
species=(('OldDonkey',4,.52,.57,28),('LaneHound',4,.49,.54,21),
         ('LaneRooster',2,.35,.29,20),('Cat',4,.50,.29,22))
def ease(t):
    t=np.clip(t,0,1);return t*t*(3.-2.*t)
def rotation(axis,angle):
    return Quaternion(Vector(axis),angle).to_matrix().to_4x4()
def pose_at(bone,head,rotation_matrix):
    return Matrix.Translation(head)@rotation_matrix@Matrix.Translation(-bone.head_local)@bone.matrix_local
def leg_zones(mesh,p,biped):
    # 先识别网格中实际相连的足掌。橘猫的身体斜向站立，按左右坐标硬切会拉开同一只爪子。
    coords,rev=np.unique(p.round(5),axis=0,return_inverse=True)
    edges=rev[np.array([e.vertices[:] for e in mesh.edges])]
    edges=np.unique(np.sort(edges,axis=1),axis=0)
    lengths=np.linalg.norm(coords[edges[:,0]]-coords[edges[:,1]],axis=1).clip(.00001)
    graph=coo_matrix((lengths,edges.T),shape=(len(coords),len(coords))).tocsr()
    graph=graph+graph.T;h=np.ptp(coords[:,2]);low=np.where(coords[:,2]<.235*h)[0]
    count,labels=connected_components(graph[low,:][:,low],directed=False)
    islands=[low[labels==j] for j in range(count)]
    islands=[g for g in islands if len(g)>3 and coords[g,2].min()<.085*h]
    pts=coords[coords[:,2]<.08*h]
    rough=[]
    for fore in ([True] if biped else [True,False]):
        end=pts if biped else pts[(pts[:,0]>np.median(pts[:,0]))==fore]
        for left in (True,False):
            half=end[(end[:,1]>np.median(end[:,1]))==left]
            rough.append(np.median(half[:,:2],axis=0))
    rough=np.array(rough)
    if len(islands)==len(rough):
        # 独立足掌直接按前后、左右配对，避免较大的后爪挤占分类。
        ordered=sorted(islands,key=lambda g:coords[g,0].mean(),reverse=True)
        islands=[g for i in range(0,len(ordered),2) for g in sorted(ordered[i:i+2],key=lambda g:coords[g,1].mean(),reverse=True)]
        seeds=islands
    else:
        merged=[[] for _ in rough]
        for g in islands:merged[int(np.linalg.norm(rough-coords[g,:2].mean(0),axis=1).argmin())].extend(g)
        seeds=[np.array(ids,dtype=int) for ids in merged]
    assert all(len(g)>0 for g in seeds)
    feet=[];distances=[]
    for g in seeds:
        sole=coords[g][coords[g,2]<.065*h]
        feet.append(np.median(sole[:,:2],axis=0))
        distances.append(dijkstra(graph,indices=g,min_only=True)[rev])
    feet=np.array(feet);dist=np.array(distances).T
    isolated=~np.isfinite(dist).any(1)
    dist[isolated]=np.linalg.norm(p[isolated,None,:2]-feet[None,:,:],axis=2)
    weights=np.exp(-(dist-dist.min(1)[:,None])/(h*.033));weights/=weights.sum(1)[:,None]
    return feet,weights
def author(name,legs,hip_height,speed,frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src=root/('Cat/SM_PaintedCat.fbx' if name=='Cat' else 'Musicians/SM_'+name+'.fbx')
    bpy.ops.wm.fbx_import(filepath=str(src));obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data;transform=obj.matrix_world.copy()
    if name=='Cat':transform=Matrix.Scale(.33,4)@Matrix.Rotation(math.pi/2,4,'Z')@transform
    mesh.transform(transform);obj.parent=None;obj.matrix_world=Matrix.Identity(4)
    floor=min(v.co.z for v in mesh.vertices);mesh.transform(Matrix.Translation((0,0,-floor)))
    p=np.array([v.co[:] for v in mesh.vertices]);h=np.ptp(p[:,2]);feet,leg_mix=leg_zones(mesh,p,legs==2)
    if name=='Cat':
        heading=feet[:2].mean(0)-feet[2:].mean(0);mesh.transform(Matrix.Rotation(-math.atan2(heading[1],heading[0]),4,'Z'))
        p=np.array([v.co[:] for v in mesh.vertices]);feet,leg_mix=leg_zones(mesh,p,False)
    obj.name=name+'_Skin';ad=bpy.data.armatures.new(name+'Bones');rig=bpy.data.objects.new(name+'_Rig',ad)
    bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    def add(n,head,tail,parent=None):
        b=ad.edit_bones.new(n);b.head=Vector(head);b.tail=Vector(tail)
        if parent:b.parent=ad.edit_bones[parent]
    add('body',(0,0,h*.47),(0,0,h*.62))
    lo,hi=p[:,0].min(),p[:,0].max()
    nx=hi*.38 if legs==2 else hi*.48
    add('neck_head',(nx,0,h*(.66 if legs==2 else .58)),(hi*.83,0,h*.78),'body')
    tx=lo*(.35 if legs==2 else .65)
    add('tail',(tx,0,h*.49),(lo*.96,0,h*(.7 if legs==2 or name=='Cat' else .42)),'body')
    rest=[]
    for i,(x,y) in enumerate(feet):
        isfront=i<2 and legs==4
        ankle=Vector((x-.018*h,y,.042*h));hip=Vector((x+(-.020 if isfront else -.035)*h,y*.85,hip_height*h))
        knee=hip.lerp(ankle,.52);knee.x+=(.058 if not isfront else -.045)*h
        if name=='OldDonkey':hip,knee,ankle=donkey_walk.joints(i,(x,y))
        if name=='LaneHound':
            # 肘在肩后，后膝在髋前，飞节向后；骨轴跟随实测身形，四爪落在静置网格的位置。
            side=1 if y>0 else -1
            hip=Vector((.133 if isfront else -.157,side*.053,.293 if isfront else .316))
            knee=Vector((.082 if isfront else -.078,side*.061,.196 if isfront else .207))
            ankle=Vector((.120 if isfront else -.159,side*.065,.055 if isfront else .098))
        sole=Vector((x+.019,y,.002)) if name=='LaneHound' else ankle+Vector((h*.09,0,-h*.033))
        add('leg'+str(i),hip,knee,'body');add('shin'+str(i),knee,ankle,'leg'+str(i));add('foot'+str(i),ankle,sole,'shin'+str(i))
        rest.append((hip,knee,ankle))
    bpy.ops.object.mode_set(mode='OBJECT');obj.vertex_groups.clear()
    groups={b.name:obj.vertex_groups.new(name=b.name) for b in ad.bones}
    # 蹄、脚掌和趾尖归同一侧；越过肩胛或翼根后，权重平滑过渡到躯干。
    if name=='OldDonkey':
        labels,weights=donkey_walk.skin_weights(mesh,p,feet,leg_mix,rest)
        soles=[p[(leg_mix[:,i]>.98)&(p[:,2]<.08)] for i in range(4)]
        for j,row in enumerate(weights):
            ids=np.argsort(row)[-4:];total=row[ids].sum()
            for k in ids:
                if row[k]>1.e-7:groups[labels[k]].add([j],float(row[k]/total),'REPLACE')
    else:
        for j,(x,y,z) in enumerate(p):
            distances=[(x-f[0])**2+(y-f[1])**2 for f in feet];i=int(np.argmin(distances))
            tail=float(ease((tx-x)/(.13*h)))*float(ease((z-.11*h)/(.14*h)))
            head=float(ease((x-nx+.10*h)/(.20*h)))*float(ease((z/h-.49)/.18))
            limb=float(1-ease((z/h-(hip_height-.21))/.21))*(1-tail)*(1-head)
            if legs==2 and z/h>.30:limb*=float(1-ease((z/h-.30)/.05))
            midbody=ease((math.sqrt(min(distances))/h-.085)/.17)*ease((z/h-.21)/.12)
            limb*=1-float(midbody)
            ankle=float(1-ease((z/h-.034)/.068));upper=float(ease((z-rest[i][1].z+.06*h)/(.12*h)))
            if name=='LaneHound':
                ankle=float(1-ease((z-rest[i][2].z+.024)/.045))
                # 跖部和爪尖保持刚性，双肩与深胸之间留柔和的混合带。
                if z<.031:ankle=1.
            weights={'tail':tail,'neck_head':head*(1-tail),'body':max(0.,1-limb-tail-head*(1-tail))}
            for ii,mix in enumerate(leg_mix[j]):
                weights['leg'+str(ii)]=mix*limb*(1-ankle)*upper
                weights['shin'+str(ii)]=mix*limb*(1-ankle)*(1-upper)
                weights['foot'+str(ii)]=mix*limb*ankle
            top=sorted(weights.items(),key=lambda pair:-pair[1])[:4];total=sum(w for n,w in top)
            for n,w in top:
                if w>1.e-6:groups[n].add([j],w/total,'REPLACE')
    obj.parent=rig;mod=obj.modifiers.new('步态蒙皮','ARMATURE');mod.object=rig
    kw=dict(use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,armature_nodetype='NULL',
            add_leaf_bones=False,mesh_smooth_type='FACE',path_mode='STRIP')
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);obj.select_set(True)
    only_leap=bool(os.environ.get('ONLY_CAT_LEAP'))
    only_brace=bool(os.environ.get('ONLY_DONKEY_BRACE'))
    if not only_leap and not only_brace:
        bpy.ops.export_scene.fbx(filepath=str(out/('SK_'+name+'.fbx')),bake_anim=False,**kw)
    obj.select_set(False);scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1
    modes=(2,) if only_leap else ((0,1,2) if name=='Cat' else (0,1))
    if name=='OldDonkey':modes=(3,) if only_brace else (0,1,3)
    for mode in modes:
        walking=mode==1;leaping=mode==2
        opname=('Walk_' if walking else 'Idle_')+name
        bracing=mode==3
        if bracing:opname='Brace_OldDonkey'
        if leaping:opname='Leap_Cat'
        act=bpy.data.actions.new(opname);rig.animation_data_create().action=act
        end=60 if bracing else (42 if leaping else (frames if walking else 73));scene.frame_end=end+1
        for f in range(end+1):
            t=f/end;phi=math.tau*t
            body=Vector((0.,(.008 if legs==4 else .016)*h*math.sin(phi) if walking else 0,
                .007*h*math.cos(phi*2) if walking else .0008*h*math.sin(phi)))
            if leaping:
                # 身体先蹲低，着地时再压腿缓冲。腾空高度由关卡轨迹控制。
                squash=.085*math.sin(math.pi*min(t/.14,1.))**2+.10*math.sin(math.pi*max(0.,(t-.82)/.18))**2
                body.z=-h*squash
            if name=='OldDonkey':body,plants=donkey_walk.pose(t,walking,rest,soles,end/30.)
            worlds={};worlds['body']=Matrix.Translation(body)@ad.bones['body'].matrix_local
            if name=='LaneHound':
                # 平地行走时胸廓随承重腿轻轻侧移和转动，颈部反向平衡，停步时只保留呼吸。
                if walking:body.z-=.008
                sway=rotation((1,0,0),.022*math.sin(phi))@rotation((0,1,0),.009*math.sin(2*phi))
                pivot=ad.bones['body'].head_local
                trunk=Matrix.Translation(body+pivot)@(sway if walking else Matrix.Identity(4))@Matrix.Translation(-pivot)
                worlds['body']=trunk@ad.bones['body'].matrix_local
            if bracing:
                base,plants=donkey_walk.brace(t,rest,soles)
                worlds['body']=base@ad.bones['body'].matrix_local
            for n,axis,angle in [('neck_head',(0,1,0),(.048 if legs==2 else .027)*math.sin(phi*(2 if walking else 1))),
                                 ('tail',(0,0,1),(.14 if name in ('LaneHound','Cat') else .055)*math.sin(phi-.5))]:
                if leaping:
                    axis=(0,1,0)
                    angle=(.12 if n=='neck_head' else -.32)*math.sin(math.tau*t)
                if name=='OldDonkey':
                    angle=(math.radians(2.4)*math.sin(2*phi-.6) if n=='neck_head' else .10*math.sin(phi-.65))*(1. if walking else .18)
                bone=ad.bones[n];worlds[n]=pose_at(bone,bone.head_local+body,rotation(axis,angle))
                if name=='LaneHound':
                    angle=((.027 if walking else .013)*math.sin((2 if walking else 1)*phi-.4) if n=='neck_head'
                           else (.12 if walking else .054)*math.sin(phi-.7))
                    worlds[n]=trunk@pose_at(bone,bone.head_local,rotation(axis,angle))
                if bracing:
                    counter=math.radians(12.)*ease(min(1.,t/.72)) if n=='neck_head' else 0.
                    worlds[n]=base@pose_at(bone,bone.head_local,rotation((0,1,0),counter))
            for i,(hip,knee,ankle) in enumerate(rest):
                off=([.0,.5,.77,.27] if legs==4 else [.0,.5])[i];phase=(t+off)%1
                stance=.62;span=speed*end/30*stance
                if phase<stance:dx=(.5-phase/stance)*span;lift=0
                else:
                    a=(phase-stance)/(1-stance);dx=(ease(a)-.5)*span;lift=.055*h*math.sin(math.pi*a)**1.6
                if not walking:dx=lift=0
                if leaping:
                    airborne=math.sin(math.pi*max(0.,min(1.,(t-.12)/.72)))
                    reach=math.sin(math.tau*max(0.,min(1.,(t-.12)/.72)))
                    dx=h*((.11*airborne-.10*reach) if i<2 else (-.08*airborne-.14*reach))
                    lift=h*(.12 if i<2 else .18)*airborne
                # 跗关节对准脚掌的着地点，两段骨骼共同弯曲；站立腿不随躯干起伏。
                A=hip+body;D=ankle+Vector((dx,0,lift));line=D-A
                if name=='LaneHound':
                    A=trunk@hip
                    line=D-A
                if name=='OldDonkey':
                    D,foot_rot=plants[i]
                    if bracing:A=base@hip
                    line=D-A
                l1=(knee-hip).length;l2=(ankle-knee).length;d=min(line.length,l1+l2-.00001)
                direction=line.normalized();d=max(d,abs(l1-l2)+.00001)
                pole=Vector((-1 if legs==4 and i<2 else 1,0,0));pole=(pole-direction*pole.dot(direction)).normalized()
                if name=='OldDonkey':pole=-pole
                along=(l1*l1-l2*l2+d*d)/(2*d)
                B=A+direction*along+pole*math.sqrt(max(0,l1*l1-along*along));D=A+direction*d
                for n,origin,dest in [('leg'+str(i),A,B),('shin'+str(i),B,D)]:
                    b=ad.bones[n];rot=(b.tail_local-b.head_local).rotation_difference(dest-origin).to_matrix().to_4x4()
                    worlds[n]=pose_at(b,origin,rot)
                n='foot'+str(i);b=ad.bones[n];worlds[n]=pose_at(b,D,foot_rot.to_matrix().to_4x4() if name=='OldDonkey' else Matrix.Identity(4))
            for b in ad.bones:
                parent=b.parent;lead=(worlds[parent.name]@parent.matrix_local.inverted()@b.matrix_local) if parent else b.matrix_local
                pb=rig.pose.bones[b.name];pb.matrix_basis=lead.inverted()@worlds[b.name]
                for path in ('location','rotation_quaternion'):pb.keyframe_insert(data_path=path,frame=f+1)
        bpy.ops.export_scene.fbx(filepath=str(out/(opname+'.fbx')),bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,**kw)
    print('ANIMAL_BAKED',name,len(mesh.vertices),'feet',np.array(feet).round(3),flush=True)
selected=os.environ.get('ONLY_ANIMAL')
if os.environ.get('ONLY_DONKEY_BRACE'):selected='OldDonkey'
if os.environ.get('ONLY_CAT_LEAP'):selected='Cat'
for spec in species:
    if selected and spec[0]!=selected:continue
    author(*spec)