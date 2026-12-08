"""用实际交付的猎犬蒙皮与走路 FBX 拍侧面、正侧和后侧，也检查抬脚时的姿势。"""
import math
from pathlib import Path
import bpy
from mathutils import Vector
import sys
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'Saved/MillWork/lib'))
from PIL import Image, ImageDraw
source=root/'ArtSource/TripoAssets/Musicians'
out=root/'Saved/Review/Hound'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(source/'Gaits/SK_LaneHound.fbx'))
dog=next(o for o in bpy.context.selected_objects if o.type=='MESH')
rig=next(o for o in bpy.context.selected_objects if o.type=='ARMATURE')
bpy.ops.import_scene.fbx(filepath=str(source/'Gaits/Walk_LaneHound.fbx'))
motion=next(o for o in bpy.context.selected_objects if o.type=='ARMATURE')
# 单独导出的动画 FBX 没有蒙皮绑定姿势。逐骨传绝对姿势，避免 Blender 从首帧推断的参考姿势污染侧面审查。
motion.hide_render=True
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.render.resolution_x=624;sc.render.resolution_y=468;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX'
mat=bpy.data.materials.new('三色猎犬');mat.use_nodes=True
nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');t=nt.nodes.new('ShaderNodeTexImage')
t.image=bpy.data.images.load(str(source/'T_LaneHound.png'));nt.links.new(t.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.84
dog.data.materials.clear();dog.data.materials.append(mat)
w=bpy.data.worlds.new('纸色影棚');sc.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(.65,.64,.62,1)
w.node_tree.nodes['Background'].inputs[1].default_value=.5
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.004))
floor=bpy.data.materials.new('浅纸色');floor.diffuse_color=(.65,.59,.48,1);bpy.context.object.data.materials.append(floor)
for label,pos,power,size in [('窗',(.65,-.82,1.65),48,1.05),('回光',(-.9,.8,1.2),37,1.2)]:
    data=bpy.data.lights.new(label,'AREA');data.energy=power;data.shape='DISK';data.size=size
    light=bpy.data.objects.new(label,data);sc.collection.objects.link(light);light.location=pos
    light.rotation_euler=(Vector((0,0,.24))-light.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('审查');cam.type='ORTHO';cam.ortho_scale=.90
camera=bpy.data.objects.new('审查',cam);sc.collection.objects.link(camera);sc.camera=camera
atlas=Image.new('RGB',(1248,936),'#ded8cc')
samples=[('side',(-.06,-1,.10),1),('front',(.72,-.68,.15),1),('walk',(.05,-1,.11),8),('rear',(-.75,-.68,.2),14)]
for i,(name,d,frame) in enumerate(samples):
    sc.frame_set(frame)
    for pose in rig.pose.bones:
        pose.matrix=motion.pose.bones[pose.name].matrix.copy()
        bpy.context.view_layer.update()
    target=Vector((-.015,0,.252));camera.location=target+Vector(d).normalized()*1.9
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    atlas.paste(Image.open(sc.render.filepath).convert('RGB'),((i%2)*624,(i//2)*468))
atlas.save(out/'猎犬体态与步姿.png')
print('HOUND_REVIEW_READY',flush=True)

