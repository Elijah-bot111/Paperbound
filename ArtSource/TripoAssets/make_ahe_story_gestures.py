"""在阿禾现有 Auto-Rig Pro 控制器上制作互动姿势，保留皮肤、骨架和三种步态资源。"""
import math
import json
from pathlib import Path
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'ArtSource/TripoAssets/Ahe/AutoRig'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'Ahe_AutoRigPro.blend'))
scene = bpy.context.scene
scene.render.fps = 30
rig = bpy.data.objects['Ahe_ARP']
C = Matrix.Rotation(math.pi / 2, 4, 'Z')
axes = C.to_3x3()
pose = rig.pose.bones
skin = next(o for o in scene.objects if o.type == 'MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers))
controls = ['c_root.x','c_spine_01.x','c_spine_02.x','c_neck.x','c_head.x','satchel','hem_L','hem_R']
for side in ('.l','.r'):
    pose['c_hand_ik'+side]['ik_fk_switch'] = 1.
    pose['c_foot_ik'+side]['ik_fk_switch'] = 1.
    controls.extend(n+side for n in ('c_shoulder','c_arm_fk','c_forearm_fk','c_hand_fk','c_thigh_fk','c_leg_fk','c_foot_fk'))
pose['c_head.x']['head_free'] = 0
rig.animation_data.action = None
for n in controls:
    pose[n].matrix_basis = Matrix.Identity(4)
    pose[n].rotation_mode = 'QUATERNION'
bpy.context.view_layer.update()

# 各关键姿势指定左右手腕的落点（米）、躯干前倾、转体、双膝弯曲。镜头与道具根据烘焙后的手位对齐。
# 首尾采用绑定静置姿势，使提前松手、走回任务或合书均能自然接回待机。
GESTURES = {
    'TurnPage': (52, [
        (10,(.10,.165,.685),(.10,-.16,.70),6,-2,3),
        (17,(.150,.135,.723),(.195,-.116,.715),12,-5,6),
        (24,(.150,.137,.723),(.205,-.058,.778),11,0,5),
        (31,(.151,.140,.722),(.177,.012,.773),11,5,5),
        (37,(.154,.146,.718),(.156,.040,.730),10,6,4),
        (42,(.14,.177,.70),(.203,-.083,.723),6,2,3),
        (47,(.060,.230,.642),(.104,-.179,.660),3,0,2)]),
    'PlayTune': (64, [
        (10,(.115,.148,.701),(.110,-.153,.742),5,-3,4),
        (18,(.161,.105,.708),(.165,-.113,.810),4,-5,5),
        (24,(.159,.104,.706),(.201,-.082,.678),10,3,9),
        (31,(.159,.103,.706),(.164,-.120,.795),4,-4,5),
        (37,(.158,.101,.707),(.203,-.075,.679),9,2,8),
        (45,(.156,.109,.705),(.157,-.125,.786),3,-3,5),
        (51,(.159,.110,.706),(.192,-.079,.682),8,2,8),
        (56,(.127,.136,.692),(.125,-.146,.723),4,0,4)]),
    'FitShoe': (61, [
        (12,(.115,.182,.68),(.095,-.169,.65),9,0,15),
        (23,(.215,.118,.650),(.165,-.100,.586),22,-2,35),
        (32,(.226,.109,.645),(.171,-.062,.582),25,3,37),
        (38,(.225,.102,.650),(.178,-.102,.601),21,-3,33),
        (45,(.205,.119,.640),(.176,-.077,.589),20,1,30),
        (51,(.145,.184,.660),(.124,-.15,.635),12,0,20),
        (56,(.060,.239,.634),(.071,-.192,.609),5,0,8)]),
    'TendLamp': (64, [
        (12,(.111,.161,.637),(.128,-.157,.650),10,-4,14),
        (22,(.175,.097,.668),(.182,-.099,.677),16,-5,15),
        (32,(.174,.059,.728),(.166,-.089,.774),8,-4,8),
        (40,(.181,.047,.755),(.148,-.089,.812),3,-6,5),
        (48,(.18,.043,.755),(.148,-.090,.810),5,-3,4),
        (55,(.132,.169,.700),(.141,-.136,.737),5,-3,6),
        (59,(.066,.235,.652),(.068,-.195,.650),2,-1,2)]),
    'OpenGate': (54, [
        (10,(.033,.259,.634),(.106,-.166,.680),4,-5,5),
        (17,(.012,.258,.630),(.169,-.124,.718),9,-9,9),
        (23,(-.012,.253,.626),(.196,-.105,.711),12,-12,13),
        (30,(-.024,.253,.633),(.236,-.113,.730),16,-15,17),
        (36,(-.030,.250,.628),(.241,-.126,.743),14,-12,15),
        (43,(-.006,.254,.620),(.161,-.153,.699),7,-5,8)]),
}
def rotate_control(n, axis, angle):
    bone = pose[n]
    local = bone.bone.matrix_local.to_quaternion().inverted() @ (axes.inverted() @ Vector(axis))
    bone.rotation_quaternion = bone.rotation_quaternion @ Quaternion(local,math.radians(angle))

def point(n):
    return C @ pose[n].head

def aim_control(name, nearby, direction):
    pb = pose[name]
    cur = (point(nearby)-point(name)) if nearby else axes @ (pb.tail-pb.head)
    delta = cur.normalized().rotation_difference(direction.normalized())
    absolute = C.to_quaternion() @ pb.matrix.to_quaternion()
    pb.rotation_quaternion = pb.rotation_quaternion @ absolute.inverted() @ delta @ absolute
    bpy.context.view_layer.update()

def position_arm(side, target, wrist_dir):
    sign=1 if side=='.l' else -1
    upper='c_arm_fk'+side
    forearm='c_forearm_fk'+side
    hand='c_hand_fk'+side
    shoulder=point(upper)
    first=(point(forearm)-shoulder).length
    second=(point(hand)-point(forearm)).length
    ray=Vector(target)-shoulder
    distance=max(abs(first-second)+.001,min(ray.length,first+second-.001))
    ray.normalize()
    pole=Vector((-.45,sign*.85,-.75))
    lateral=(pole-ray*pole.dot(ray)).normalized()
    adjacent=(first*first+distance*distance-second*second)/(2*distance)
    elbow=shoulder+ray*adjacent+lateral*math.sqrt(max(0.,first*first-adjacent*adjacent))
    aim_control(upper,forearm,elbow-shoulder)
    aim_control(forearm,hand,shoulder+ray*distance-point(forearm))
    aim_control(hand,None,Vector(wrist_dir))

def fingers(name, side):
    sign=1 if side=='.l' else -1
    if name=='TurnPage':return (.85,-.28*sign,-.44)
    if name=='FitShoe':return (.82,-.43*sign,-.36)
    if name=='TendLamp':return (.70,-.50*sign,.41 if side=='.r' else -.35)
    if name=='OpenGate':return (.70,.04,.70) if side=='.r' else (.10,.25,-.95)
    return (.72,-.36*sign,-.48)

def add_action(name, end, keys):
    action = bpy.data.actions.new('Story_ARP_'+name)
    action.use_fake_user=True
    rig.animation_data.action=action
    prev={}
    for frame, left, right, lean, yaw, bend in [(1,None,None,0,0,0),*keys,(end,None,None,0,0,0)]:
        for n in controls:pose[n].matrix_basis=Matrix.Identity(4)
        pelvis=pose['c_root.x']
        for n, fraction in [('c_root.x',.16),('c_spine_01.x',.40),('c_spine_02.x',.44)]:
            rotate_control(n,(0,1,0),lean*fraction)
            rotate_control(n,(0,0,1),yaw*fraction)
        rotate_control('c_neck.x',(0,1,0),lean*.10)
        rotate_control('c_head.x',(0,1,0),lean*.22)
        rotate_control('c_head.x',(0,0,1),-yaw*.22)
        if name=='PlayTune' and left:
            # 第一次举手时视线先落在音板上。随落点轻轻点头，与手腕的强拍错开。
            look_down={10:4.,18:9.,24:12.,31:8.,37:11.,45:7.,51:10.,56:4.}
            rotate_control('c_head.x',(0,1,0),look_down[frame])
        # Mixamo Open Door Outwards 前半段。原片 5/9/13/21/29/41 帧骨盆到颈的方向，
        # 按儿童身高保留胸部侧移和前倾时序。手部轨迹另按本场门闩高度制作。
        if name=='OpenGate':
            source_up={10:(-.004,-.103),17:(.026,-.105),23:(.071,-.130),
                       30:(.103,-.220),36:(.125,-.170),43:(.090,-.092)}
            if frame in source_up:
                across,forward=source_up[frame]
                rotate_control('c_spine_01.x',(1,0,0),-math.degrees(math.asin(across+.017))*.75)
                rotate_control('c_spine_02.x',(0,1,0),-math.degrees(math.asin(forward+.087))*.4)
        rotate_control('satchel',(0,1,0),-lean*.65)
        rotate_control('satchel',(1,0,0),-bend*.11)
        for side in ('.l','.r'):
            sign=1 if side=='.l' else -1
            rotate_control('c_thigh_fk'+side,(0,1,0),-bend*.52-lean*.16)
            rotate_control('c_leg_fk'+side,(0,1,0),bend)
            rotate_control('c_foot_fk'+side,(0,1,0),-bend*.48)
            rotate_control('hem_'+side[1].upper(),(0,1,0),-bend*.40)
            rotate_control('c_shoulder'+side,(0,0,1),sign*(-lean*.20))
        bpy.context.view_layer.update()
        # 由变形脚骨校正脚部支撑高度。两脚着地时，避免下蹲导致整个人漂起来。
        dz=rig.data.bones['foot.l'].head_local.z-pose['foot.l'].head.z
        pelvis.location=pelvis.bone.matrix_local.to_3x3().inverted()@(axes.inverted()@Vector((0,0,dz)))
        bpy.context.view_layer.update()
        if left:
            for s,goal in (('.l',left),('.r',right)):position_arm(s,goal,fingers(name,s))
        for n in controls:
            rot=pose[n].rotation_quaternion.copy()
            if n in prev:rot.make_compatible(prev[n])
            prev[n]=rot.copy()
            pose[n].rotation_quaternion=rot
            pose[n].keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
        pelvis.keyframe_insert(data_path='location',frame=frame,group=pelvis.name)
    return action

base = {'root.x':('pelvis',None),'spine_01.x':('spine','root.x'),'spine_02.x':('chest','spine_01.x'),'neck.x':('neck','spine_02.x'),'head.x':('head','neck.x')}
for s in ('.l','.r'):
    seen=set()
    for bone,logical,parent in [('shoulder','clavicle','spine_02.x'),('c_arm_twist_offset','upper_arm','shoulder'+s),('arm_stretch','upper_arm','c_arm_twist_offset'+s),('forearm_stretch','forearm','arm_stretch'+s),('forearm_twist','forearm','forearm_stretch'+s),('hand','hand','forearm_twist'+s),('thigh_twist','thigh','root.x'),('thigh_stretch','thigh','thigh_twist'+s),('leg_stretch','shin','thigh_stretch'+s),('leg_twist','shin','leg_stretch'+s),('foot','foot','leg_twist'+s),('toes_01','foot','foot'+s)]:
        base[bone+s]=((bone if logical in seen else logical)+'_'+s[1].upper(),parent)
        seen.add(logical)
for n,p in [('satchel','spine_01.x'),('hem_L','root.x'),('hem_R','root.x')]:base[n]=(n,p)

actions={n:add_action(n,end,keys) for n,(end,keys) in GESTURES.items()}
# 单独保存可编辑的 ARP 动作，保持玩家原有模型和步态的源文件逐字节不变。
rig.animation_data.action=actions['TurnPage']
bpy.data.libraries.write(str(OUT/'AheStory_Actions.blend'),set(actions.values()),fake_user=True,compress=True)
arm=bpy.data.armatures.new('AheGameBones')
game=bpy.data.objects.new('Ahe_GameRig',arm)
scene.collection.objects.link(game)
bpy.ops.object.select_all(action='DESELECT')
game.select_set(True)
bpy.context.view_layer.objects.active=game
bpy.ops.object.mode_set(mode='EDIT')
for src,(name,parent) in base.items():
    sb=rig.data.bones[src]
    edit=arm.edit_bones.new(name)
    edit.head=C@sb.head_local
    edit.tail=C@sb.tail_local
    edit.align_roll((axes@sb.matrix_local.to_3x3())@Vector((0,0,1)))
    if parent:edit.parent=arm.edit_bones[base[parent][0]]
bpy.ops.object.mode_set(mode='OBJECT')
skin.data.calc_loop_triangles()
piece=skin.data.attributes['ahe_piece'].data
hand_tris=[];bag_tris=[];coat_tris=[]
for tri in skin.data.loop_triangles:
    indices=tuple(tri.vertices)
    kind=piece[indices[0]].value
    if kind in (0,17):hand_tris.append(indices)
    if kind in (13,14,15,16,18,20):bag_tris.append(indices)
    if kind==3:
        center=sum((skin.data.vertices[i].co for i in indices),Vector())/3
        if abs(center.x)<.165 and .32<center.z<1.:coat_tris.append(indices)
result={}
for name,(end,keys) in GESTURES.items():
    source=actions[name]
    rig.animation_data.action=source
    fn='AheARP_'+name
    game.animation_data_create().action=bpy.data.actions.new(fn)
    scene.frame_start=1;scene.frame_end=end
    previous={};contacts={};overlaps=[];coat_overlaps=[]
    for frame in range(1,end+1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        worlds={}
        for src,(dst,parent) in base.items():
            sb=rig.data.bones[src];pb=game.pose.bones[dst];rest=pb.bone.matrix_local
            world=C@pose[src].matrix@sb.matrix_local.inverted()@C.inverted()@rest
            worlds[src]=world
            lead=worlds[parent]@arm.bones[base[parent][0]].matrix_local.inverted()@rest if parent else rest
            loc,rot,scale=(lead.inverted()@world).decompose()
            if dst in previous:rot.make_compatible(previous[dst])
            previous[dst]=rot.copy()
            pb.rotation_mode='QUATERNION'
            pb.location=loc;pb.rotation_quaternion=rot;pb.scale=scale
            for channel in ['location','rotation_quaternion','scale']:pb.keyframe_insert(data_path=channel,frame=frame,group=dst)
        if frame in [k[0] for k in keys]:
            contacts[frame]={n:[round(p,4) for p in point(n)] for n in ['hand.l','hand.r','forearm_stretch.r']}
        evaluation=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
        verts=[v.co.copy() for v in evaluation.data.vertices]
        hand=BVHTree.FromPolygons(verts,hand_tris,all_triangles=True)
        bag=BVHTree.FromPolygons(verts,bag_tris,all_triangles=True)
        if hand.overlap(bag):overlaps.append(frame)
        coat=BVHTree.FromPolygons(verts,coat_tris,all_triangles=True)
        if hand.overlap(coat):coat_overlaps.append(frame)
    scene.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=str(OUT/(fn+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,armature_nodetype='NULL',use_armature_deform_only=True,mesh_smooth_type='FACE',path_mode='STRIP',bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0)
    result[name]={'duration_s':(end-1)/30,'contact_points_m':contacts,'hand_bag_overlap_frames':overlaps,'hand_coat_overlap_frames':coat_overlaps}
    print('GESTURE_RESULT',name,result[name],flush=True)
report=ROOT/'Saved/TripoChecks/StoryGestures/contacts.json'
report.parent.mkdir(parents=True,exist_ok=True)
report.write_text(json.dumps(result,indent=2),encoding='utf8')
assert all(not v['hand_bag_overlap_frames'] and not v['hand_coat_overlap_frames'] for v in result.values()),'手碰到衣身或书包，见 contacts.json'

