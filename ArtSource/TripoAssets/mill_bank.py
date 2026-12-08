from pathlib import Path
import bpy,math
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
v=[];f=[];coords=[]
def terrain(x,y):return max(0,min(1,(x-385)/800))**2*(170+28*math.sin(y/320))
for i in range(9):
    rx=14+i*37;ry=14+i*44
    for j in range(64):
        angle=j*math.tau/64;x=1142+rx*math.cos(angle);y=312+ry*math.sin(angle)
        fraction=max(0,min(1,(i-5)/3));t=fraction*fraction*(3-2*fraction)
        z=max(terrain(x,y)-1.9,157.5)*(1-t)+(terrain(x,y)-2.6)*t
        v.append((x/100,-y/100,z/100));coords.append(((x+750)/2750,1-(y+1050)/2100))
        if i:f.append((i*64+j,(i-1)*64+j,(i-1)*64+(j+1)%64,i*64+(j+1)%64))
f.append(tuple(range(63,-1,-1)))
m=bpy.data.meshes.new('SM_MillBank');m.from_pydata(v,[],f);m.update();uv=m.uv_layers.new()
for p in m.polygons:
    p.use_smooth=True
    for i in p.loop_indices:uv.data[i].uv=coords[m.loops[i].vertex_index]
o=bpy.data.objects.new(m.name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath=str(root/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False)
