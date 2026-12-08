"""按每人的原始 ARP 绑定重绘权重、解算着地步幅，并烘焙 UE 使用的固定骨长动作。"""
import bpy
import math
import sys
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
RIG=ROOT/'Rig'
OUTPUT=RIG/'MotionRepair'
OUTPUT.mkdir(exist_ok=True)
IDENTITY=Matrix.Identity(4)
TAU=math.tau
# 速度是角色在 UE 中未缩放时每秒走过的米数。帧数为左右脚一个完整周期。
CAST={'Chief':(1.,17), 'Cloak':(1.10,18), 'Dwarf':(.96,17)}
GROUPS=['root.x','spine_02.x','head.x']+[part+'.'+side for side in ('l','r')
    for part in ('arm_stretch','forearm_stretch','hand','thigh_stretch','leg_stretch','foot')]

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)

def rot(axis,degree):
    return Matrix.Rotation(math.radians(degree),4,axis)

def around(point,rotation):
    return Matrix.Translation(point) @ rotation @ Matrix.Translation(-point)

def limb_group(name):
    """把原绑定的手指、辅助扭转骨等权重合回解剖对应部位，避免同一只手内产生反向运动。"""
    if not name.endswith(('.l','.r')):
        if 'head' in name or 'neck' in name or 'jaw' in name: return 'head.x'
        if 'spine' in name or 'breast' in name: return 'spine_02.x'
        return 'root.x'
    part,side=name.rsplit('.',1)
    if 'shoulder' in part: return 'spine_02.x'
    if 'forearm' in part: target='forearm_stretch'
    elif 'arm' in part: target='arm_stretch'
    elif 'thigh' in part: target='thigh_stretch'
    elif 'leg' in part or 'knee' in part: target='leg_stretch'
    elif 'foot' in part or 'toe' in part: target='foot'
    else: target='hand'
    return target+'.'+side

def repaint(mesh,prefix,bones):
    """在焊接后的表面邻域平滑旧权重，固定五官并隔离披风背面和腰带配件。"""
    data=mesh.data
    p=np.array([v.co[:] for v in data.vertices])
    coords,rev=np.unique(p.round(5),axis=0,return_inverse=True)
    weights=np.zeros((len(coords),len(GROUPS)))
    for v in data.vertices:
        for g in v.groups:
            name=mesh.vertex_groups[g.group].name
            if name.startswith(prefix+'_'):
                weights[rev[v.index],GROUPS.index(limb_group(name[len(prefix)+1:]))]+=g.weight
    weights/=np.maximum(1.e-12,weights.sum(1))[:,None]
    edges=np.unique(np.sort(rev[np.array([e.vertices[:] for e in data.edges])],axis=1),axis=0)
    f,t=np.concatenate((edges,edges[:,::-1])).T
    connectivity=1./np.linalg.norm(coords[f]-coords[t],axis=1).clip(.005,.08)
    degree=np.bincount(f,weights=connectivity,minlength=len(coords)).clip(.001)
    # 每次只沿网格边传递，靠近腹部的手掌不会被衣服吸住。
    for _ in range(6):
        avg=np.zeros_like(weights)
        np.add.at(avg,f,weights[t]*connectivity[:,None])
        weights=.52*weights+.48*avg/degree[:,None]
    x,y,z=coords.T
    head_base={'Chief':.72,'Dwarf':.69,'Cloak':.745}[prefix]
    mask=np.clip((z-head_base)/.08,0,1)
    weights*=1-mask[:,None];weights[:,2]+=mask
    if prefix=='Cloak':
        coat=np.clip((y-.045)/.065,0.,1.)*np.clip((z-.32)/.13,0,1)*np.clip((.79-z)/.12,0,1)
        weights*=1.-coat[:,None];weights[:,1]+=coat
    # 靴底及裤腿绝不分给另一条腿，防止跑动时在两脚之间拉出尖角。
    for j,g in enumerate(GROUPS):
        if 'thigh' in g or 'leg' in g or 'foot' in g:
            other=(x<-.001) if g.endswith('.l') else (x>.001)
            weights[(z<.32)&other,j]=0.
    # 用这一角色的完整跑姿和受惊峰值测网格边的伸长，仅软化超限的局部皮肤。
    size=np.linalg.norm(coords[edges[:,0]]-coords[edges[:,1]],axis=1)
    poses=[pose(prefix,bones,'Run',j/24.) for j in range(24)]+[pose(prefix,bones,'Startle',.30)]
    for iteration in range(9):
        order=np.argsort(weights,axis=1)[:,:-4]
        np.put_along_axis(weights,order,0.,axis=1)
        weights/=np.maximum(1.e-12,weights.sum(1))[:,None]
        if iteration==8:break
        bad=np.zeros(len(edges),dtype=bool)
        for xform in poses:
            posed=np.zeros_like(coords)
            for i,g in enumerate(GROUPS):
                m=np.array(xform[g])
                posed+=(coords@m[:3,:3].T+m[:3,3])*weights[:,i,None]
            bad|=(np.linalg.norm(posed[edges[:,0]]-posed[edges[:,1]],axis=1)>size*1.65)&(size>.004)
        if not np.any(bad):break
        region=np.unique(edges[bad]);avg=np.zeros_like(weights)
        np.add.at(avg,f,weights[t]*connectivity[:,None])
        weights[region]=.34*weights[region]+.66*(avg[region]/degree[region,None])
    assert np.min(weights.sum(1))>.999
    mesh.vertex_groups.clear()
    groups=[mesh.vertex_groups.new(name=prefix+'_'+n) for n in GROUPS]
    for v in data.vertices:
        row=weights[rev[v.index]]
        for i in np.flatnonzero(row): groups[i].add([v.index],float(row[i]),'REPLACE')
    return p,weights[rev]

def pose(prefix,bones,clip,t):
    """用角色实际大腿/小腿长度解两段 IK，支撑相脚底匀速退回，手臂和胸口对侧摆动。"""
    def pivot(name): return bones[prefix+'_'+name].head_local.copy()
    speed,n=CAST[prefix];gait=t*TAU
    running=clip=='Run'
    idle=math.sin(gait) if clip=='Idle' else 0.
    # 受惊从稳定站姿起，有一次快速反应、停顿、回落，首尾与待机首帧一致。
    recoil=(smooth(t/.22)*(1.-smooth((t-.38)/.54))) if clip=='Startle' else 0.
    lag=(smooth((t-.05)/.23)*(1.-smooth((t-.45)/.48))) if clip=='Startle' else 0.
    sway=math.sin(gait-.38) if running else idle*.25
    body_up=(-.036+.014*math.cos(2*gait-.45)) if running else -.011*recoil
    pelvis=Matrix.Translation(Vector((.009*sway,0,body_up))) @ around(pivot('root.x'),rot('Z',3.4*sway))
    lean=(4.5+1.5*math.sin(2*gait)) if running else -4.*recoil+.7*idle
    chest=pelvis @ around(pivot('spine_01.x'),rot('X',lean) @ rot('Z',-7.*sway+3.*lag))
    head=chest @ around(pivot('c_neck.x'),rot('X',-.65*lean-3.*lag) @ rot('Z',3.*sway+5.*lag))
    out={'root.x':pelvis,'spine_02.x':chest,'head.x':head}
    for side,offset in [('l',0.),('r',.5)]:
        sign=1 if side=='l' else -1
        q=(t+offset)%1.;angle=q*TAU
        # 先由骨盆和肩转身，再带动肘腕。手臂扫过身体两侧，避免横穿外套。
        arm_pitch=(8.+22.*math.cos(angle-.05)) if running else 2.+sign*idle-12.*lag
        bend={'Chief':-12.,'Cloak':-21.,'Dwarf':-15.}[prefix]
        fore_pitch=(bend-31.+10.*math.cos(angle-.54)) if running else bend-(28.+sign*8.)*lag
        arm_pitch-=lag*(5.+sign*({'Chief':7.,'Cloak':13.,'Dwarf':4.}[prefix]))
        draw_in={'Chief':1.,'Cloak':22.,'Dwarf':5.}[prefix]
        if prefix=='Cloak': arm_pitch-=5.
        if prefix=='Dwarf': arm_pitch+=3.*sign
        shoulder=pivot('c_arm_fk.'+side)
        upper=chest @ around(shoulder,rot('Y',sign*(draw_in-5.*lag)) @ rot('X',arm_pitch))
        lower=upper @ around(pivot('c_forearm_fk.'+side),rot('X',fore_pitch))
        hand=lower @ around(pivot('c_hand_fk.'+side),rot('X',3.*math.sin(angle-.82) if running else 3.*lag))
        for label,m in [('arm_stretch',upper),('forearm_stretch',lower),('hand',hand)]:out[label+'.'+side]=m
        hip=pivot('c_thigh_fk.'+side);knee=pivot('c_leg_fk.'+side);ankle=pivot('c_foot_fk.'+side)
        stance=.46;dy=lift=foot_pitch=0.
        if running:
            sweep=speed*n/30.*stance
            if q<stance:
                v=q/stance;dy=sweep*(v-.5);foot_pitch=10.*smooth((v-.73)/.27)
            else:
                v=(q-stance)/(1.-stance)
                dy=sweep*(.5-smooth(v))+sweep*(1.-stance)/stance*v*(1.-v)*(1.-2*v)
                lift=.075*math.sin(math.pi*v)**1.65
                foot_pitch=10.*(1.-smooth(v))-8.*math.sin(math.pi*v)
        a=pelvis@hip;goal=ankle+Vector((0,dy,lift));line=goal-a
        l1=(knee-hip).length;l2=(ankle-knee).length
        length=max(abs(l1-l2)+1.e-5,min(l1+l2-.0001,line.length))
        axis=line.normalized();goal=a+axis*length
        pole=Vector((0,-1,0));pole=(pole-axis*pole.dot(axis)).normalized()
        joint=(l1*l1-l2*l2+length*length)/(2.*length)
        k=a+axis*joint+pole*math.sqrt(max(0.,l1*l1-joint*joint))
        for lab,orig,tail,dst,end in [('thigh_stretch',hip,knee,a,k),('leg_stretch',knee,ankle,k,goal)]:
            r=(tail-orig).rotation_difference(end-dst).to_matrix().to_4x4()
            out[lab+'.'+side]=Matrix.Translation(dst) @ r @ Matrix.Translation(-orig)
        out['foot.'+side]=Matrix.Translation(goal) @ rot('X',foot_pitch) @ Matrix.Translation(-ankle)
    return out

def build(prefix):
    name='Pirate'+prefix
    bpy.ops.wm.open_mainfile(filepath=str(RIG/(name+'_final.blend')))
    arm=bpy.data.objects['SK_'+name];mesh=bpy.data.objects[name+'_body']
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for bone in arm.data.edit_bones:bone.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT')
    for bone in arm.data.bones:
        bone.use_inherit_rotation=True;bone.use_local_location=True;bone.inherit_scale='FULL'
    arm.animation_data_clear()
    for bone in arm.pose.bones:
        for c in list(bone.constraints):bone.constraints.remove(c)
        bone.matrix_basis=IDENTITY
    arm.data.pose_position='POSE'
    p,w=repaint(mesh,prefix,arm.data.bones);mesh.data.update()
    bpy.context.view_layer.update()
    for obj in bpy.context.selected_objects:obj.select_set(False)
    arm.select_set(True);mesh.select_set(True);bpy.context.view_layer.objects.active=arm
    export=dict(use_selection=True,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',use_armature_deform_only=True,apply_scale_options='FBX_SCALE_NONE',mesh_smooth_type='FACE',path_mode='STRIP')
    bpy.ops.export_scene.fbx(filepath=str(OUTPUT/('SK_'+name+'.fbx')),bake_anim=False,**export)
    mesh.select_set(True)
    scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1
    scene.frame_set(1)
    # 所有动画在原骨架的绑定空间里解算，禁用控制骨的拉伸缩放后再导出。
    posebones=list(arm.pose.bones)
    rest={b.name:b.bone.matrix_local.copy() for b in posebones}
    last={}
    edges=np.array([e.vertices[:] for e in mesh.data.edges])
    base=np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)
    good=base>.004
    for clip,steps in [('Idle',72),('Startle',30),('Run',CAST[prefix][1])]:
        action=bpy.data.actions.new(name+'_'+clip);arm.animation_data_create().action=action
        scene.frame_end=steps+1
        percentile=0.;bad=0
        for f in range(steps+1):
            transforms=pose(prefix,arm.data.bones,clip,f/steps)
            tf={}
            # 父链与蒙皮骨一起运动，连接式踝、腕在 FBX 往返和 UE 压缩后仍严格落在关节处。
            for b in posebones:
                short=b.name[len(prefix)+1:]
                if not b.name.startswith(prefix+'_') or short in ('c_pos','c_traj'):continue
                group=limb_group(short)
                tf[b.name]=transforms[group]
            tf.update({prefix+'_'+key:value for key,value in transforms.items()})
            # 直接在实际蒙皮顶点上校准两只靴子的最低点，以免脚掌踏空。
            pp=np.zeros_like(p)
            for i,g in enumerate(GROUPS):
                m=np.array(transforms[g]);pp+=(p@m[:3,:3].T+m[:3,3])*w[:,i,None]
            floor=pp[:,2].min()
            flight=.012*max(0.,math.sin(TAU*((f/steps)%0.5-.46)/.08)) if clip=='Run' and (f/steps)%0.5>.46 else 0.
            lift=Matrix.Translation((0.,0.,flight-floor))
            mats={}
            for b in posebones:
                parent=b.parent
                rel=rest[parent.name].inverted()@rest[b.name] if parent else rest[b.name]
                inherited=mats[parent.name]@rel if parent else rel
                target=lift@tf[b.name]@rest[b.name] if b.name in tf else inherited
                mats[b.name]=target
                if b.name not in tf:continue
                if parent and parent.name in tf and tf[b.name] is tf[parent.name]:continue
                delta=inherited.inverted()@target
                loc,quat,scale=delta.decompose()
                if b.name in last:quat.make_compatible(last[b.name])
                last[b.name]=quat.copy()
                b.location=loc;b.rotation_mode='QUATERNION';b.rotation_quaternion=quat
                b.keyframe_insert('location',frame=f+1,group=b.name);b.keyframe_insert('rotation_quaternion',frame=f+1,group=b.name)
            lens=np.linalg.norm(pp[edges[:,0]]-pp[edges[:,1]],axis=1)
            strain=lens[good]/base[good]
            percentile=max(percentile,float(np.quantile(strain,.99)))
            bad=max(bad,int((strain>2).sum()))
        scene.frame_set(1)
        for tag in ('foot.l','leg_stretch.l','forearm_stretch.r','hand.l'):
            n=prefix+'_'+tag
            expected=(pose(prefix,arm.data.bones,clip,0.)[tag] @ rest[n]).translation
            observed=arm.pose.bones[n].matrix.translation
            print('BONE_AUDIT',prefix,clip,tag,'xy error',round((observed-expected).xy.length,5),flush=True)
        bpy.ops.export_scene.fbx(filepath=str(OUTPUT/(name+'_'+clip+'.fbx')),bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.,**export)
        print('SKIN_CHECK',name,clip,'p99 stretch',round(percentile,3),'edges over 2x',bad,flush=True)
        if '--review' in sys.argv:
            sys.path.insert(0,str(ROOT/'Work/pirate_anim_review'))
            from build_anims import setup_render
            from types import SimpleNamespace
            def box():
                obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
                vs=np.array([v.co[:] for v in obj.data.vertices])
                return [vs[:,i].min() if j==0 else vs[:,i].max() for i in range(3) for j in range(2)]
            setup_render(SimpleNamespace(body=mesh,mesh_bbox=box),[1,steps//4,steps//2],320)
            scene.cycles.samples=3
            for j,k in enumerate(([1] if clip=='Idle' else ([1,1+steps//4,1+steps//2,1+3*steps//4] if clip=='Run' else [1+steps//4,1+3*steps//4]))):
                scene.frame_set(k);scene.render.filepath=str(OUTPUT/f'{name}_{clip}_{j}.png')
                bpy.ops.render.render(write_still=True)
        arm.animation_data_clear()
        for b in arm.pose.bones:b.matrix_basis=IDENTITY
        bpy.context.view_layer.update()
if __name__=='__main__':
    for n in CAST: build(n)
