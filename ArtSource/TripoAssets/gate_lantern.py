"""木柱承重、铁钩与铜灯壳分别成形，四面透光。模型单位为米。"""
from pathlib import Path
import bpy,math,numpy as np,sys
from mathutils import Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent.parent/'Saved/MillWork/lib'))
from PIL import Image
bpy.ops.wm.read_factory_settings(use_empty=True)
parts=[];colors=['765643','AC8156','514D48','98714F','FFD780','ADA08C','C0AB90']
def finish(o,k):
    if not o.data.uv_layers:o.data.uv_layers.new()
    uv=o.data.uv_layers.active.data
    for p in o.data.polygons:
        for i in p.loop_indices:
            orig=uv[i].uv.copy();uv[i].uv=((k+.08+.84*orig.x)/len(colors),.08+.84*orig.y)
    parts.append(o);return o
def block(p,s,k):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.dimensions=s
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,k)
def rod(a,b,rad,k):
    a,b=Vector(a),Vector(b);v=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=rad,depth=v.length,location=(a+b)/2)
    o=bpy.context.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return finish(o,k)
def taper(p,r1,r2,d,k,sides=4):
    bpy.ops.mesh.primitive_cone_add(vertices=sides,radius1=r1,radius2=r2,depth=d,location=p,rotation=(0,0,math.pi/4))
    return finish(bpy.context.object,k)
block((0,0,.08),(.29,.31,.16),5);block((0,0,.19),(.24,.26,.08),6)
block((0,0,.99),(.145,.145,1.60),0);taper((0,0,1.82),.132,.04,.10,1)
rod((0,-.03,1.57),(0,-.43,1.73),.026,2);rod((0,-.07,1.74),(0,-.43,1.73),.03,2)
rod((0,-.40,1.75),(0,-.40,1.63),.018,2);y=-.40
taper((0,y,1.56),.154,.042,.11,3);taper((0,y,1.495),.157,.157,.035,2)
taper((0,y,1.353),.106,.119,.263,4);taper((0,y,1.20),.065,.13,.049,2)
for k in range(4):
    a=math.pi/4+k*math.pi/2
    rod((.106*math.cos(a),y+.106*math.sin(a),1.221),(.119*math.cos(a),y+.119*math.sin(a),1.479),.011,2)
bpy.ops.object.select_all(action='DESELECT')
for o in parts:o.select_set(True)
bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();o=bpy.context.object
bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR');o.name='SM_GateLantern'
im=np.zeros((128,128*len(colors),3),np.uint8);Y,X=np.mgrid[:128,:128]
for k,hexcolor in enumerate(colors):
    col=np.array([int(hexcolor[i:i+2],16) for i in (0,2,4)])
    v=3*np.sin(X*.34+np.sin(Y*.1))+2*np.sin(X*.83+Y*.15) if k!=4 else 11*np.cos((X-64)/47)*np.cos((Y-64)/49)
    im[:,128*k:128*(k+1)]=np.uint8(np.clip(col+v[...,None],0,255))
Image.fromarray(im).save(root/'T_GateLantern.png')
bpy.ops.export_scene.fbx(filepath=str(root/'SM_GateLantern.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False)
