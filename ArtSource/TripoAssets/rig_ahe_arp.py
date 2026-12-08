"""按阿禾网格关节定位 Auto-Rig Pro 人形参考骨，匹配控制器并绑定角色。"""
from pathlib import Path
import math, sys
import bpy, addon_utils, numpy as np
from mathutils import Matrix,Vector,Quaternion
r=Path(__file__).resolve().parents[2];dest=r/'ArtSource/TripoAssets/Ahe';out=dest/'AutoRig';out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(dest/'AheStory.blend'))
assert addon_utils.check('bl_ext.user_default.auto_rig_pro')[1]
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH');old=mesh.parent
local_weights=[{mesh.vertex_groups[g.group].name:g.weight for g in v.groups} for v in mesh.data.vertices]
mesh.parent=None;mesh.modifiers.clear();mesh.vertex_groups.clear()
bpy.data.objects.remove(old,do_unlink=True)
C=Matrix.Rotation(math.pi/2,4,'Z')
mesh.data.transform(C.inverted());mesh.matrix_world=Matrix.Identity(4)
win=bpy.context.window;area=next(a for a in win.screen.areas if a.type=='VIEW_3D');region=next(reg for reg in area.regions if reg.type=='WINDOW')
with bpy.context.temp_override(window=win,area=area,region=region):
 result=bpy.ops.arp.append_arp(rig_preset='human');rig=bpy.context.active_object
 assert rig.type=='ARMATURE',result
 rig.name='Ahe_ARP';bpy.ops.object.mode_set(mode='OBJECT');bpy.ops.arp.edit_ref()
 if rig.mode!='EDIT':bpy.ops.object.mode_set(mode='EDIT')
 bones=rig.data.edit_bones;rig.data.use_mirror_x=False
 original={b.name:(b.head.copy(),b.tail.copy()) for b in bones if '_ref.' in b.name}
 # 坐标从 Tripo 网格的肩峰、肘窝、手腕、膝盖和靴口量取，转换到 ARP 的正面坐标。
 def pt(x,y,z):return C.inverted()@Vector((x,y,z))
 trunk=[pt(-.008,0,.449),pt(-.012,0,.57),pt(-.014,0,.735),pt(-.006,0,.851),pt(.015,0,.921),pt(-.014,0,1.208)]
 ipairs={'root_ref.x':trunk[:2],'spine_01_ref.x':trunk[1:3],'spine_02_ref.x':trunk[2:4],'neck_ref.x':trunk[3:5],'head_ref.x':trunk[4:6]}
 feet={}
 for suffix,sign in [('.l',1),('.r',-1)]:
  def side(x,y,z):return pt(x,y*sign,z)
  arm=[side(-.009,.037,.826),side(-.015,.127,.801),side(-.027,.194,.665),side(-.013,.255,.557),side(.003,.293,.446)]
  leg=[side(-.011,.080,.448),side(.012,.09,.251),side(-.013,.092,.090),side(.090,.092,.035),side(.135,.092,.027)]
  for part,pairs in [('shoulder',arm[:2]),('arm',arm[1:3]),('forearm',arm[2:4]),('hand',arm[3:5]),('thigh',leg[:2]),('leg',leg[1:3]),('foot',leg[2:4]),('toes',leg[3:5])]:ipairs[part+'_ref'+suffix]=pairs
  old_hand,old_end=original['hand_ref'+suffix];rot=(old_end-old_hand).rotation_difference(arm[4]-arm[3]);delta_scale=.46
  for n,(h,t) in original.items():
   if not n.endswith(suffix):continue
   if any(k in n for k in ['thumb','index','middle','ring','pinky']):
    ipairs[n]=[arm[3]+rot@(v-old_hand)*delta_scale for v in (h,t)]
   if 'foot_bank' in n or 'foot_heel' in n:
    ankle=original['foot_ref'+suffix][0]
    ipairs[n]=[Vector((leg[2].x+(v.x-ankle.x)*.85,leg[2].y+(v.y-ankle.y)*1.1,.004)) for v in (h,t)]
 for n,(h,t) in ipairs.items():bones[n].head=h;bones[n].tail=t
 bpy.ops.object.mode_set(mode='OBJECT')
 result=bpy.ops.arp.match_to_rig();assert 'FINISHED' in result,result
 print('ARP_MATCH',result,rig.data.get('has_match_to_rig'),flush=True)
 if rig.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
 sc=bpy.context.scene;sc.arp_bind_engine='HEAT_MAP';sc.arp_bind_split=True
 sc.arp_bind_scale_fix=False
 result=bpy.ops.arp.bind_to_rig()
 mods=[m for m in mesh.modifiers if m.type=='ARMATURE' and m.object==rig]
 print('ARP_BIND',result,len(mods),len(mesh.vertex_groups),flush=True)
 assert 'FINISHED' in result and mods and len(mesh.vertex_groups)>5
 print('DEFORM_BONES',[(b.name,[round(v,3) for v in b.head_local]) for b in rig.data.bones if b.use_deform and not any(f in b.name for f in ['finger','thumb','index','middle','ring','pinky'])],flush=True)
 print('GROUPS',[g.name for g in mesh.vertex_groups][:140],flush=True)
 print('CONTROLS',[b.name for b in rig.pose.bones if b.name.startswith('c_') and not any(s in b.name for s in ['thumb','index','pinky','middle','ring','eye','picker','proxy','nose','teeth','lips','base','hair','face','ref','scale','arm_twist','stretch','jaw','eyelid','twist','brow','bend','cheek','toes','pole','knee','elbow','offset'])][:140],flush=True)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(r/'Saved/TripoChecks/ARPBound.blend'),compress=True)
