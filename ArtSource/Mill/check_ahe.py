"""用关节标记生成可撤换的 Blender 变形测试骨架；保留未绑定的独立源文件。"""
from pathlib import Path
import sys, statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ahe_model import *
from mathutils import Quaternion
dest=root.parent/'Characters'/'Ahe'
dest.mkdir(parents=True,exist_ok=True)
arm=bpy.data.armatures.new('Ahe_Deform')
rig=bpy.data.objects.new('Ahe_Deform',arm);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for name,(a,b,parent) in bones.items():
    eb=arm.edit_bones.new(name);eb.head=local(a);eb.tail=local(b)
    if parent:eb.parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
meshes=list(objects)
for o in meshes:
    scheme=bindings[o.name];groups={}
    for v in o.data.vertices:
        x,y,z=v.co;weight=scheme(100*x,-100*y,100*z) if callable(scheme) else {scheme:1}
        assert abs(sum(weight.values())-1)<.0001
        for n,w in weight.items():
            if w<=0:continue
            if n not in groups:groups[n]=o.vertex_groups.new(name=n)
            groups[n].add([v.index],w,'REPLACE')
    mod=o.modifiers.new('Deform','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True;o.parent=rig
rig.show_in_front=True;arm.display_type='STICK'
# 在父骨空间里将所需的世界轴换算为当前骨骼局部轴，姿态之间回到同一休息姿势。
def pose(angles,frame):
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion((1,0,0,0))
    for n,axis,angle in angles:
        pb=rig.pose.bones[n];rot=pb.bone.matrix_local.to_quaternion()
        pb.rotation_quaternion=pb.rotation_quaternion @ Quaternion(rot.inverted()@Vector(axis).normalized(),math.radians(angle))
    for pb in rig.pose.bones:pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=pb.name)
def action(name):
    if not rig.animation_data:rig.animation_data_create()
    rig.animation_data.action=bpy.data.actions.new(name)
    rig.animation_data.action.use_fake_user=True
action('Ahe_JointChecks')
cases=[('Rest',1,[]),('RaiseHand',16,[('clavicle.L',(1,0,0),12),('upper_arm.L',(1,0,0),83),('forearm.L',(0,1,0),-32)]),('BendKnee',32,[('thigh.R',(0,1,0),-46),('shin.R',(0,1,0),82),('foot.R',(0,1,0),-27)]),('Turn',48,[('pelvis',(0,0,1),30),('spine',(0,0,1),12),('chest',(0,0,1),12),('neck',(0,0,1),8),('head',(0,0,1),10)])]
for label,frame,angles in cases:pose(angles,frame)
checks=rig.animation_data.action
action('Ahe_Walk')
for i in range(17):
    a=i*2*pi/16;angles=[('chest',(0,0,1),3*sin(a))]
    for side,sign in [('L',1),('R',-1)]:
        s=sign*sin(a)
        angles.append(('upper_arm.'+side,(1,0,0),-23*sign))
        angles.extend([('thigh.'+side,(0,1,0),-24*s),('shin.'+side,(0,1,0),max(0,s)*31),('upper_arm.'+side,(0,1,0),16*s),('forearm.'+side,(0,1,0),-8-6*max(0,s))])
    pose(angles,1+i*2)
walk=rig.animation_data.action
action('Ahe_Idle')
for frame,deg in ((1,0),(25,.85),(49,0),(73,-.55),(97,0)):pose([('upper_arm.L',(1,0,0),-23),('upper_arm.R',(1,0,0),23),('chest',(0,1,0),deg),('head',(0,0,1),deg*.8)],frame)
idle=rig.animation_data.action
scene=bpy.context.scene;scene.render.fps=30;rig.animation_data.action=checks
# 逐帧检查有限数、非零边和拉伸分位；记录最大边，供局部修权比较。
report={'rig':'Blender native deformation test rig','bones':len(arm.bones),'case':{}}
for label,frame,angles in cases:
    scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get();metrics={}
    for o in meshes:
        eobj=o.evaluated_get(deps);em=eobj.to_mesh()
        ratios=[]
        for e in o.data.edges:
            a,b=e.vertices;d=(o.data.vertices[a].co-o.data.vertices[b].co).length
            if d<.0003:continue
            dl=(em.vertices[a].co-em.vertices[b].co).length
            assert math.isfinite(dl) and dl>1e-8,(label,o.name)
            ratios.append(dl/d)
        ratios.sort()
        metrics[o.name]={'p99':round(ratios[int(.99*(len(ratios)-1))],3),'max':round(ratios[-1],3)}
        eobj.to_mesh_clear()
    report['case'][label]=metrics
(dest/'PoseChecks.json').write_text(json.dumps(report,indent=2),'utf8')
bpy.ops.object.select_all(action='DESELECT')
for o in meshes+[rig]:o.select_set(True)
bpy.context.view_layer.objects.active=rig
# 分别导出休息网格和动作，以稳定的骨名供 UE 复用同一 Skeleton。
scene.frame_set(1);rig.animation_data.action=None
for pb in rig.pose.bones:pb.rotation_quaternion=Quaternion((1,0,0,0))
bpy.context.view_layer.update()
kwargs=dict(use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,armature_nodetype='NULL',use_armature_deform_only=True,mesh_smooth_type='FACE',colors_type='SRGB')
bpy.ops.export_scene.fbx(filepath=str(dest/'SK_Ahe.fbx'),bake_anim=False,**kwargs)
for act,end,name in [(walk,33,'Ahe_Walk'),(idle,97,'Ahe_Idle'),(checks,48,'Ahe_JointChecks')]:
    rig.animation_data.action=act;scene.frame_start=1;scene.frame_end=end;scene.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=str(dest/(name+'.fbx')),bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0,**kwargs)
rig.animation_data.action=checks;scene.frame_end=48;scene.frame_set(1)
rig['RigType']='Blender native test rig';rig['PoseMarkers']='1 rest / 16 raise hand / 32 bend knee / 48 turn'
for label,f,_ in cases:scene.timeline_markers.new(label,frame=f)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.shading.color_type='VERTEX';sp.region_3d.view_distance=2.5;sp.region_3d.view_location=(0,0,.65)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Ahe_DeformationTests.blend'))
# 与游戏相似的中性灯光下，输出可逐项核查的服装和关节正侧面。
rig.show_in_front=False
camdata=bpy.data.cameras.new('CheckCamera');camera=bpy.data.objects.new('CheckCamera',camdata);scene.collection.objects.link(camera);scene.camera=camera
camera.location=(2.8,-1.45,1.03);target=Vector((0,0,.64));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO';camdata.ortho_scale=1.54
scene.render.engine='CYCLES';scene.cycles.samples=12
world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.81,.77,.68,1);world.node_tree.nodes['Background'].inputs[1].default_value=.85
light=bpy.data.lights.new('Softbox','AREA');light.energy=280;light.shape='DISK';light.size=2.5
o=bpy.data.objects.new('Softbox',light);scene.collection.objects.link(o);o.location=(2.9,1.2,3.4);o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=500;scene.render.resolution_y=560;scene.render.resolution_percentage=100
for label,frame,_ in cases:
    scene.frame_set(frame);scene.render.filepath=str(dest/(label+'.png'));bpy.ops.render.render(write_still=True)
