"""调整 ARP 热权重、保留可编辑控制器，并把实际变形骨与动作烘焙给 Unreal。"""
import math,sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
r=Path(__file__).resolve().parents[2];dest=r/'ArtSource/TripoAssets/Ahe';out=dest/'AutoRig';work=r/'Saved/TripoChecks'
if '--output-dir' in sys.argv:
 out=Path(sys.argv[sys.argv.index('--output-dir')+1]).resolve()
 out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(work/'ARPBound.blend'))
rig=bpy.data.objects['Ahe_ARP'];mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers))
def weights(o):
 return [{o.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>1.e-6} for v in o.data.vertices]
raw=weights(mesh)
with bpy.data.libraries.load(str(dest/'AheStory.blend')) as (src,dst):dst.objects=['SK_TripoAhe']
ref=dst.objects[0];fixed=weights(ref);assert len(fixed)==len(raw)
bpy.data.objects.remove(ref,do_unlink=True)
sc=bpy.context.scene;sc.render.fps=30
C=Matrix.Rotation(math.pi/2,4,'Z')
base={'root.x':('pelvis',None),'spine_01.x':('spine','root.x'),'spine_02.x':('chest','spine_01.x'),
      'neck.x':('neck','spine_02.x'),'head.x':('head','neck.x')}
regions={n:[a] for a,(n,_) in base.items()}
for s in ['.l','.r']:
 side=s[1].upper()
 for bone,logical,parent in [('shoulder','clavicle','spine_02.x'),('c_arm_twist_offset','upper_arm','shoulder'+s),('arm_stretch','upper_arm','c_arm_twist_offset'+s),
      ('forearm_stretch','forearm','arm_stretch'+s),('forearm_twist','forearm','forearm_stretch'+s),('hand','hand','forearm_twist'+s),
      ('thigh_twist','thigh','root.x'),('thigh_stretch','thigh','thigh_twist'+s),('leg_stretch','shin','thigh_stretch'+s),
      ('leg_twist','shin','leg_stretch'+s),('foot','foot','leg_twist'+s),('toes_01','foot','foot'+s)]:
  key=logical+'.'+side;ls=regions.setdefault(key,[]);gname=logical+'_'+side if not ls else bone+'_'+side
  ls.append(bone+s);base[bone+s]=(gname,parent)
# ARP 的自动分配保留在同一段肢体的主骨与扭转骨之间；外套、挎包及袖口按网格连通关系修权。
for g in list(mesh.vertex_groups):mesh.vertex_groups.remove(g)
groups={a:mesh.vertex_groups.new(name=a) for a in base}
for i,(heat,region) in enumerate(zip(raw,fixed)):
 combined={}
 for logical,amount in region.items():
  names=regions[logical];w=np.array([heat.get(a,0.) for a in names])
  if w.sum()<1.e-6:w[0]=1.
  else:w/=w.sum()
  for a,v in zip(names,w):combined[a]=amount*v
 top=sorted(combined.items(),key=lambda a:-a[1])[:4];total=sum(v for a,v in top);assert total>.01
 for a,v in top:
  if v>.000001:groups[a].add([i],v/total,'REPLACE')
for mod in mesh.modifiers:
 if mod.type=='ARMATURE':mod.use_deform_preserve_volume=False
# 以 ARP 的 FK 控制器记录动作。角色前方对应 -Y，抬臂的旋转轴随肩部静置朝向换算。
def select(o):
 if bpy.context.active_object and bpy.context.active_object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
select(rig)
# 挎包骨位于两处挂耳之间。挂耳以下连同书和搭扣整体运动，肩头保留原来的蒙皮。
extras={'satchel':((.070,.100,.442),(.085,.115,.329),'spine_01.x'),
        'hem_L':((-.010,.074,.433),(-.010,.094,.259),'root.x'),
        'hem_R':((-.010,-.074,.433),(-.010,-.094,.259),'root.x')}
bpy.ops.object.mode_set(mode='EDIT')
for name,(h,t,parent) in extras.items():
 e=rig.data.edit_bones.new(name);e.head=C.inverted()@(Vector(h)*1.245);e.tail=C.inverted()@(Vector(t)*1.245)
 e.parent=rig.data.edit_bones[parent];e.use_deform=True;e.use_connect=False
 base[name]=(name,parent)
bpy.ops.object.mode_set(mode='OBJECT')
extra_groups={name:mesh.vertex_groups.new(name=name) for name in extras}
def fade(v):
 v=max(0.,min(1.,v));return v*v*(3-2*v)
attr=mesh.data.attributes['ahe_piece']
for v in mesh.data.vertices:
 x,y,z=(C@v.co)/1.245;piece=attr.data[v.index].value;amount=0.
 if piece in (13,14,15,16,18,20):
  name='satchel';amount=1.
 elif piece==7:
  name='satchel';amount=fade((.545-z)/.10)
 elif piece==3 and z<.45 and abs(y)<.162:
  name='hem_L' if y>0 else 'hem_R';amount=.96*fade((.449-z)/.147)
 if amount<=0:continue
 rest=sorted([(mesh.vertex_groups[g.group],g.weight) for g in v.groups],key=lambda entry:-entry[1])
 for group,weight in rest:group.remove([v.index])
 if amount<1.:
  rest=rest[:2] if name.startswith('hem') else rest[:3];total=sum(w for group,w in rest)
  for group,w in rest:group.add([v.index],(1.-amount)*w/total,'REPLACE')
 if name.startswith('hem'):
  left=fade((y+.047)/.094)
  for side,frac in [('hem_L',left),('hem_R',1-left)]:
   if frac>0:extra_groups[side].add([v.index],amount*frac,'REPLACE')
 else:extra_groups[name].add([v.index],amount,'REPLACE')
for s in ['.l','.r']:
 rig.pose.bones['c_hand_ik'+s]['ik_fk_switch']=1.
 rig.pose.bones['c_foot_ik'+s]['ik_fk_switch']=1.
rig.pose.bones['c_head.x']['head_free']=0
control_names=['c_root.x','c_spine_01.x','c_spine_02.x','c_neck.x','c_head.x']
control_names += [base+s for s in ['.l','.r'] for base in ['c_shoulder','c_arm_fk','c_forearm_fk','c_hand_fk','c_thigh_fk','c_leg_fk','c_foot_fk']]
control_names.extend(extras)
def start(name):
 act=bpy.data.actions.new(name);act.use_fake_user=True;rig.animation_data_create().action=act;return act
def key(frame,angles):
 for n in control_names:
  pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion()
 for n,axis,deg in angles:
  pb=rig.pose.bones[n];v=pb.bone.matrix_local.to_quaternion().inverted()@(C.to_3x3().inverted()@Vector(axis))
  pb.rotation_quaternion=pb.rotation_quaternion@Quaternion(v,math.radians(deg))
 for n in control_names:rig.pose.bones[n].keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
check=start('ARP_JointChecks')
rig.pose.bones['c_root.x'].location=(0,0,0)
rig.pose.bones['c_root.x'].keyframe_insert(data_path='location',frame=1,group='c_root.x')
key(1,[]);key(16,[('c_shoulder.l',(1,0,0),10),('c_arm_fk.l',(1,0,0),80),('c_forearm_fk.l',(0,1,0),-27)])
key(23,[]);key(32,[('c_thigh_fk.r',(0,1,0),-43),('c_leg_fk.r',(0,1,0),77),('c_foot_fk.r',(0,1,0),-24)])
key(39,[]);key(48,[(n,(0,0,1),v) for n,v in zip(control_names[:5],[28,12,11,7,9])])
def gait(name,running):
 # 以左脚跟落地为零相位。双脚的接触、承重、离地、摆动依次驱动骨盆与上身。
 end=18 if running else 25
 speed=2.25 if running else 1.
 stance=.36 if running else .57
 travel=speed*(end-1)/30*stance
 act=start(name);hip=rig.pose.bones['c_root.x']
 up=(rig.data.bones['c_thigh_fk.l'].head_local-rig.data.bones['leg_stretch.l'].head_local).length
 low=(rig.data.bones['foot.l'].head_local-rig.data.bones['leg_stretch.l'].head_local).length
 for i in range(end):
  phase=i/(end-1);a=phase*math.tau
  load=math.cos(2*(a-.72))
  stride=math.cos(a);support=math.sin(a+.18)
  rise=(.023 if running else .010)*-load
  yaw=-(6.0 if running else 4.8)*stride
  roll=(4 if running else 3)*support
  lean=(10.8 if running else 3.)+(2.1 if running else 1.)*load
  angles=[('c_root.x',(0,0,1),yaw),('c_root.x',(1,0,0),roll),('c_root.x',(0,1,0),lean*.32),
          ('c_spine_01.x',(0,0,1),-yaw*1.05),('c_spine_02.x',(0,0,1),(5.7 if running else 4.2)*math.cos(a-.24)),
          ('c_spine_01.x',(0,1,0),lean*.34),('c_spine_02.x',(0,1,0),lean*.34),
          ('c_spine_02.x',(1,0,0),-roll*.83),('c_neck.x',(0,0,1),yaw*.54),
          ('c_head.x',(0,0,1),yaw*.31),('c_head.x',(0,1,0),-lean*.76-1.*math.sin(2*a-.55)),
          ('satchel',(0,1,0),(8.5 if running else 4.5)*math.cos(a-.75)),
          ('satchel',(1,0,0),(3.8 if running else 2.)*(1+math.sin(2*a-1.1))),
          ('satchel',(0,0,1),(3.5 if running else 1.8)*math.sin(a-.67))]
  for side,offset in (('.l',0.),('.r',.5)):
   sign=1 if side=='.l' else -1
   t=(phase+offset)%1;b=t*math.tau
   if t<stance:
    u=t/stance;forward=travel*(.5-u)
    toeoff=fade((u-.60)/.40)
    footroll=-11*(1-u)**3+(29 if running else 24)*toeoff
    lift=(.045 if running else .039)*toeoff
   else:
    u=(t-stance)/(1-stance)
    # 摆动两端保留向后的脚速，在触地前收脚，避免步子突然停在空中。
    ease=fade(u);back=travel*(1-stance)/stance
    forward=travel*(ease-.5)-back*(2*u**3-3*u*u+u)
    lift=(.045 if running else .039)*(1-ease)+(.110 if running else .052)*math.sin(math.pi*u)**1.55*(1.25-.55*u)
    footroll=(29 if running else 24)*(1-ease)-11*ease
   ankle_down=(up+low)-(.059 if running else .040)+rise-lift
   ankle_down+=.080*math.sin(math.radians(roll))*sign
   foot_x=forward-.080*math.sin(math.radians(-yaw))*sign
   knee=math.acos(max(-.996,min(.996,(ankle_down**2+foot_x**2-up**2-low**2)/(2*up*low))))
   thigh=-math.degrees(math.atan2(foot_x,ankle_down)+math.atan2(low*math.sin(knee),up+low*math.cos(knee)))
   shin=math.degrees(knee)
   angles.extend([('c_thigh_fk'+side,(0,1,0),thigh+6.65-lean*.32),('c_leg_fk'+side,(0,1,0),shin-15.45),
       ('c_thigh_fk'+side,(1,0,0),-roll*.75),('c_foot_fk'+side,(0,1,0),footroll-thigh-shin+8.8),
       ('hem_'+side[-1].upper(),(0,1,0),max(-50.,min(34.,.82*thigh-3.5*math.sin(b-.38)))),
       ('hem_'+side[-1].upper(),(1,0,0),sign*(2.2 if running else 1.1)*(1+math.sin(2*b-.6)))])
   if running:
    # 对侧脚承重时肘向后驱动；前摆时肩向前送，手沿小弧回到肋旁，肘腕依次换向。
    behind=math.cos(b-.10)
    elbow_delay=math.cos(b-.72)
    back_ease=3.*math.sin(2*b-.45)
    forearm=rig.data.bones['c_forearm_fk'+side]
    forearm_axis=C.to_3x3()@(forearm.tail_local-forearm.head_local).normalized()
    angles.extend([
        ('c_shoulder'+side,(0,0,1),sign*3.8*math.cos(b+.12)),
        ('c_shoulder'+side,(1,0,0),sign*(.8+1.8*math.sin(b-.35))),
        ('c_arm_fk'+side,(0,0,1),sign*(-11.+3.*behind)),
        ('c_arm_fk'+side,(0,1,0),9.+33.*behind+back_ease),
        ('c_arm_fk'+side,(1,0,0),sign*(-6.+5.*behind+(2. if side=='.l' else 0.))),
        ('c_forearm_fk'+side,(0,1,0),-76.+19.*elbow_delay-4.*math.sin(2*b-.6)),
        ('c_forearm_fk'+side,forearm_axis,sign*(2.+4.*math.sin(b-.75))),
        ('c_hand_fk'+side,(0,1,0),2.+5.*math.sin(b-.81)),
        ('c_hand_fk'+side,(1,0,0),sign*(2.6*math.sin(b-1.02)))])
   else:
    angles.extend([
        ('c_shoulder'+side,(0,0,1),-yaw*.22),('c_shoulder'+side,(1,0,0),sign*2.0*math.sin(b-.15)),
        ('c_arm_fk'+side,(0,1,0),16*math.cos(b-.18)+4),('c_arm_fk'+side,(1,0,0),sign*(3 if side=='.l' else -2)),
        ('c_forearm_fk'+side,(0,1,0),-15+7*math.cos(b-.41)),('c_hand_fk'+side,(0,1,0),3*math.sin(b-.59))])
  key(i+1,angles)
  world=C.to_3x3().inverted()@Vector((.006*math.sin(2*a-.33),(.013 if running else .018)*support,rise-(.059 if running else .040)))
  hip.location=hip.bone.matrix_local.to_3x3().inverted()@world
  hip.keyframe_insert(data_path='location',frame=i+1,group=hip.name)
 # 用实际蒙皮鞋底找接触点，保留跑步腾空而消除支撑期左右脚的漂浮。
 soles={s:[v.index for v in mesh.data.vertices if attr.data[v.index].value==part] for s,part in [('L',12),('R',1)]}
 for i in range(end):
  sc.frame_set(i+1);bpy.context.view_layer.update()
  phase=i/(end-1);local=[phase%1.,(phase+.5)%1.]
  evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
  heights=[min(evaluated[j].co.z for j in soles[side]) for side in ('L','R')]
  contacts=[heights[j] for j in (0,1) if local[j]<stance]
  if contacts:clearance=0.;lowest=min(contacts)
  else:
   flight=(min(local)-stance)/(.5-stance)
   clearance=.025*math.sin(math.pi*flight)**2;lowest=min(heights)
  hip.location+=hip.bone.matrix_local.to_3x3().inverted()@Vector((0,0,clearance-lowest))
  hip.keyframe_insert(data_path='location',frame=i+1,group=hip.name)
 return act,end
walk,walk_end=gait('ARP_Walk',False)
run,run_end=gait('ARP_Run',True)
rig.pose.bones['c_root.x'].location=(0,0,0)
idle=start('ARP_Idle')
rig.pose.bones['c_root.x'].location=(0,0,0)
rig.pose.bones['c_root.x'].keyframe_insert(data_path='location',frame=1,group='c_root.x')
for frame,angle in [(1,0),(25,.75),(49,0),(73,-.45),(97,0)]:key(frame,[('c_spine_02.x',(0,1,0),angle),('c_head.x',(0,0,1),angle*.8)])
rig.animation_data.action=check;sc.frame_start=1;sc.frame_end=48;sc.frame_set(1)
for label,f in [('静置',1),('抬手',16),('弯腿',32),('转身',48)]:sc.timeline_markers.new(label,frame=f)
# 保存可编辑版本。减少预设里的辅助线，让骨骼显示在模型上方供逐关节检查。
rig.show_in_front=True
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.shading.color_type='TEXTURE';area.spaces.active.region_3d.view_distance=2.5;area.spaces.active.region_3d.view_location=(0,0,.61)
sys.path.insert(0,str(r/'ArtSource/TripoAssets'))
# 单体的原画烘焙与 UV 已随 AheStory.blend 保存。
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Ahe_AutoRigPro.blend'),compress=True)
# 游戏只保留实际影响网格的变形骨。每一帧采样 ARP 约束求解后的矩阵，保证控制器与游戏播放一致。
arm=bpy.data.armatures.new('AheGameBones');game=bpy.data.objects.new('Ahe_GameRig',arm);sc.collection.objects.link(game);select(game)
bpy.ops.object.mode_set(mode='EDIT')
for src,(n,parent) in base.items():
 sb=rig.data.bones[src];e=arm.edit_bones.new(n);e.head=C@sb.head_local;e.tail=C@sb.tail_local
 e.align_roll((C.to_3x3()@sb.matrix_local.to_3x3())@Vector((0,0,1)))
 if parent:e.parent=arm.edit_bones[base[parent][0]]
bpy.ops.object.mode_set(mode='OBJECT')
copy=mesh.copy();copy.data=mesh.data.copy();sc.collection.objects.link(copy);copy.name='AheGameSkin';copy.parent=None;copy.matrix_world=Matrix.Identity(4);copy.data.transform(C);copy.modifiers.clear()
for v in copy.vertex_groups:v.name=base[v.name][0]
copy.parent=game;mod=copy.modifiers.new('蒙皮','ARMATURE');mod.object=game
kw=dict(use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,armature_nodetype='NULL',use_armature_deform_only=True,mesh_smooth_type='FACE',path_mode='STRIP')
select(game);copy.select_set(True);bpy.ops.export_scene.fbx(filepath=str(out/'SK_AheARP.fbx'),bake_anim=False,**kw)
edges=np.array([list(e.vertices) for e in mesh.data.edges]);faces=[list(f.vertices) for f in mesh.data.polygons]
def pts(o):return np.array([list(v.co) for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
rest=pts(mesh);rest_el=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1)
metrics={};motion={};gait_review={}
# 给下一次换模型保留可重复的检查：骨头在动，并不能证明袖口也跟着手腕。
sys.path.insert(0,str(r/'Saved/MillWork/lib'))
from scipy.spatial import cKDTree
pieces=np.array([v.value for v in mesh.data.attributes['ahe_piece'].data])
sleeves=np.where((pieces==3)&(abs(rest[:,0])>.155)&(rest[:,2]>.51)&(rest[:,2]<.62))[0]
wrists=np.where(np.isin(pieces,(0,17))&(rest[:,2]>.535))[0]
dist,nearest=cKDTree(rest[sleeves]).query(rest[wrists]);near=dist<.014
wrists,sleeves=wrists[near],sleeves[nearest[near]]
assert len(wrists)>8
mesh.data.calc_loop_triangles()
triangles=np.array([list(t.vertices) for t in mesh.data.loop_triangles])
face_piece=pieces[triangles[:,0]]
bag_faces=triangles[np.isin(face_piece,(13,14,15,16,18,20))]
hand_faces=triangles[np.isin(face_piece,(0,17))]
def inspect_gait(q,act,frame,end,report):
 gap=np.linalg.norm(q[wrists]-q[sleeves],axis=1).max()
 report['max_wrist_separation_m']=max(report['max_wrist_separation_m'],float(gap))
 bag=BVHTree.FromPolygons(q,bag_faces,all_triangles=True)
 hands=BVHTree.FromPolygons(q,hand_faces,all_triangles=True)
 report['hand_bag_overlaps']+=len(bag.overlap(hands))
 sole=min(q[pieces==1,2].min(),q[pieces==12,2].min())
 phase=(frame-1)/(end-1)
 if act!=run or min(phase%1,(phase+.5)%1)<.36:
  report['max_ground_error_m']=max(report['max_ground_error_m'],abs(float(sole)))
for act,end,fn in [(check,48,'AheARP_JointChecks'),(walk,walk_end,'AheARP_Walk'),(run,run_end,'AheARP_Run'),(idle,97,'AheARP_Idle')]:
 rig.animation_data.action=act;gact=bpy.data.actions.new(fn);game.animation_data_create().action=gact
 previous={};sc.frame_start=1;sc.frame_end=end
 if act!=check:gait_review[fn]={'max_wrist_separation_m':0.,'hand_bag_overlaps':0,'max_ground_error_m':0.}
 for f in range(1,end+1):
  sc.frame_set(f);bpy.context.view_layer.update()
  worlds={}
  for src,(n,parent) in base.items():
   sb=rig.data.bones[src];pb=game.pose.bones[n]
   worlds[src]=C@rig.pose.bones[src].matrix@sb.matrix_local.inverted()@C.inverted()@pb.bone.matrix_local
   R=pb.bone.matrix_local
   lead=worlds[parent]@arm.bones[base[parent][0]].matrix_local.inverted()@R if parent else R
   loc,rot,scale=(lead.inverted()@worlds[src]).decompose()
   if n in previous:rot.make_compatible(previous[n])
   previous[n]=rot.copy();pb.rotation_mode='QUATERNION';pb.location=loc;pb.rotation_quaternion=rot;pb.scale=scale
   for data in ['location','rotation_quaternion','scale']:pb.keyframe_insert(data_path=data,frame=f,group=n)
  if act!=check:inspect_gait(pts(mesh),act,f,end,gait_review[fn])
  if act==check and f in (1,16,32,48):
   bpy.context.view_layer.update();q=pts(mesh)
   # 使用明确的 Blender 变换把导出的顶点换回绑定空间。
   back=pts(copy)@np.array(C.to_3x3())
   error=np.linalg.norm(q-back,axis=1);lens=np.linalg.norm(q[edges[:,0]]-q[edges[:,1]],axis=1)
   ratio=lens[rest_el>.004]/rest_el[rest_el>.004]
   metrics[f]={'edge_p99':float(np.percentile(ratio,99)),'edge_max':float(ratio.max()),'export_max_cm':float(error.max()*100)}
   motion[f]=[list(rig.pose.bones[n].head) for n in ('hand.l','foot.r','head.x')]
   print('POSE_QA',f,metrics[f],motion[f],flush=True)
 sc.frame_set(1);select(game)
 bpy.ops.export_scene.fbx(filepath=str(out/(fn+'.fbx')),bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0,**kw)
assert all(v['export_max_cm']<.4 for v in metrics.values()),metrics
assert motion[16][0][2]>motion[1][0][2]+.16 and motion[32][1][2]>motion[1][1][2]+.045,(motion[16],motion[32])
assert all(v['max_wrist_separation_m']<.024 and v['hand_bag_overlaps']==0 and v['max_ground_error_m']<.008 for v in gait_review.values()),gait_review
(out/'PoseReview.json').write_text(json.dumps({'frames':metrics,'joint_centers_m':motion,'gait':gait_review},indent=2),encoding='utf-8')
print('ARP_EXPORT_READY',flush=True)
