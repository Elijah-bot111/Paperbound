from pathlib import Path
import sys,bpy
art=Path(__file__).resolve().parent;sys.path.insert(0,str(art));from hillside import ridge_height
bpy.ops.wm.read_factory_settings(use_empty=True);v=[];f=[]
for i in range(68):
 x=1850+i*61
 for j in range(145):
  y=-5688+j*79;v.append((x/100,-y/100,(ridge_height(x,y)-2)/100))
  if i and j:
   k=i*145+j;f.append((k,k-145,k-146,k-1))
m=bpy.data.meshes.new('SM_PastureRidges');m.from_pydata(v,[],f);m.update()
for p in m.polygons:p.use_smooth=True
o=bpy.data.objects.new(m.name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath=str(art/(m.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False,mesh_smooth_type='FACE')
