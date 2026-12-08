"""树冠外缘使用橡树参考图中的真实叶形，并独立补齐低枝末端。"""
from pathlib import Path
import bpy,sys,math,random,numpy as np
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root.parent.parent/'Saved/MillWork/lib'))
from PIL import Image,ImageDraw
ref=np.asarray(Image.open(root.parent/'Mill/OakReference.png').convert('RGB'))
def crop(box):
    h,w=ref.shape[:2];x,y,x1,y1=box
    return Image.fromarray(ref[round(y*h/450):round(y1*h/450),round(x*w/600):round(x1*w/600)])
palette=Image.open(root/'T_SlopeFoliage.jpg').convert('RGB')
for k,box in enumerate([(78,98,124,134),(340,51,384,83),(443,39,479,71)]):
    patch=np.asarray(crop(box).resize((256,256)),dtype='f')
    # 去除可能采到的灰色背景，让叶脉和受光叶缘保留在冠面。
    yy,xx=np.indices((256,256));m=patch.max(2)-patch.min(2)<20
    from scipy.ndimage import distance_transform_edt
    iy,ix=distance_transform_edt(m,return_distances=False,return_indices=True);patch=patch[iy,ix]
    patch=patch*np.array([.95,.92,.91])+np.array([12,15,18])
    palette.paste(Image.fromarray(np.uint8(np.clip(patch,0,255))),(k*256,0))
palette.save(root/'T_GoldenHill.jpg',quality=95)
leaf=crop((13,60,191,162)).resize((384,256));img=np.asarray(leaf,dtype='f');sat=img.max(2)-img.min(2)
y,x=np.indices(sat.shape);edge=np.clip((1-((x-178)/184)**2-((y-132)/126)**2)*6,0,1)
alpha=np.uint8(np.clip((sat-19)/23,0,1)*edge*255)
out=Image.fromarray(np.uint8(img));out.putalpha(Image.fromarray(alpha));out.save(root/'T_OakFringe.png')
verts=[];polys=[];uv=[];rng=random.Random(221)
for j in range(190):
    k=rng.uniform(.0,1.);c=np.array([.026+.085*k+rng.uniform(-.046,.046),-.235-.211*k+rng.uniform(-.023,.023),.428-.045*k+.026*math.sin(k*6)+rng.uniform(-.026,.026)])
    ang=rng.uniform(0,math.tau);tilt=rng.uniform(.1,1.12);s=rng.uniform(.024,.05)
    dx=np.array([math.cos(ang),math.sin(ang),0])*s;dy=np.array([-math.sin(ang)*math.cos(tilt),math.cos(ang)*math.cos(tilt),math.sin(tilt)])*s*.79
    start=len(verts);verts.extend([c-dx-dy,c+dx-dy,c+dx+dy,c-dx+dy]);polys.append(tuple(start+i for i in range(4)))
bpy.ops.wm.read_factory_settings(use_empty=True);m=bpy.data.meshes.new('SM_OakLowSpray');m.from_pydata(verts,[],polys);m.update();u=m.uv_layers.new()
for p in m.polygons:
    for i,coord in zip(p.loop_indices,[(.015,.015),(.985,.015),(.985,.985),(.015,.985)]):u.data[i].uv=coord
o=bpy.data.objects.new(m.name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath=str(root/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False)
