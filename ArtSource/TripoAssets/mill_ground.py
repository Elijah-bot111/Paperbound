"""统一溪岸、草坡、上坡路和门前平台，避免独立叠片交界形成陡坎。"""
from pathlib import Path
import bpy,sys,math,random
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root));from mill_lane import ground,creek_profile,rim_scale,island_radius,building_margin,rx,ry,x_min,x_max,y_min,y_max
bpy.ops.wm.read_factory_settings(use_empty=True)
nx,ny=368,332;v=[];f=[];coords=[]
for i in range(nx+1):
    for j in range(ny+1):
        u,v0=2*i/nx-1,2*j/ny-1
        extent=max(abs(u),abs(v0));norm=(u**4+v0**4)**.25
        t=max(0.,(extent-.71)/.29);t=t*t*(3-2*t)
        factor=1.+((extent/norm if norm else 1.)-1.)*t
        factor*=1+(rim_scale(450+rx*u,25+ry*v0)-1)*t
        x=450+rx*u*factor;y=25+ry*v0*factor;z=ground(x,y)
        # 路面仍延伸到门口，台基内部的草土下沉到铺石底下。
        inset=max(0.,min(1.,(5-building_margin(x,y))/22.))
        z-=(24 if x>800 else 7)*inset*inset*(3-2*inset)
        v.append((x/100,-y/100,(z-.25)/100));coords.append(((x-x_min)/(2*rx),1-(y-y_min)/(2*ry)*(4032/4800)))
        if i and j:
            n=i*(ny+1)+j;f.append((n,n-1,n-ny-2,n-ny-1))
# 崖壁从草面已有的边界顶点继续向下挤出。只有贴图坐标分开，几何保持焊接。
perimeter=[i*(ny+1) for i in range(nx)]+[nx*(ny+1)+j for j in range(ny)]+[i*(ny+1)+ny for i in range(nx,0,-1)]+list(range(ny,0,-1))
top_faces=len(f);n=len(perimeter);rings=[perimeter];side_uv=[]
for layer,(rad,drop,spread) in enumerate(((.999,12,.004),(1.001,41,.010),(.986,120,.026),(.938,290,.045),(.815,500,.060),(.64,700,.080),(.40,885,.070),(.10,1010,.018))):
    row=[]
    for j,idx in enumerate(perimeter):
        px,py,pz=v[idx];a=math.atan2((-py-.25)/15.75,(px-4.5)/17.5)
        fault=.66*math.sin(9*a+.14*layer)+.34*math.sin(17*a-.23*layer)
        radius=rad+spread*fault
        row.append(len(v));v.append((4.5+(px-4.5)*radius,-.25+(py+.25)*radius,pz-drop*(1+.10*fault)/100))
    rings.append(row)
for k in range(len(rings)-1):
    for j in range(n):
        nextj=(j+1)%n
        f.append((rings[k][j],rings[k][nextj],rings[k+1][nextj],rings[k+1][j]))
        side_uv.append(((j/n,k),((j+1)/n,k),((j+1)/n,k+1),(j/n,k+1)))
f.append(tuple(rings[-1]));side_uv.append([(j/n,len(rings)-1) for j in range(n)])
m=bpy.data.meshes.new('SM_UnifiedMeadow');m.from_pydata(v,[],f);m.update();uv=m.uv_layers.new()
for p in m.polygons:
    p.use_smooth=True
    if p.index<top_faces:
        for i in p.loop_indices:uv.data[i].uv=coords[m.loops[i].vertex_index]
    else:
        for i,(u,band) in zip(p.loop_indices,side_uv[p.index-top_faces]):
            uv.data[i].uv=(.001+u*.998,(767-band*(762/(len(rings)-1)))/4800)
o=bpy.data.objects.new(m.name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath=str(root/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False)

if '--ground-only' in sys.argv:
    sys.exit(0)

# 水面与溪床分别建模，横向加宽到岸下，水线由溪床几何自然相交形成。
bpy.ops.wm.read_factory_settings(use_empty=True)
verts=[];faces=[]
# 每一条水线都在真实岛沿终止，瀑布也从同一曲线开始。
def water_edge(j,west):
    inside,outside=(450.,x_min-250. if west else x_max+250.)
    for _ in range(32):
        x=(inside+outside)/2;cy,w,_=creek_profile(x);y=cy+(j/8-1)*w*1.2
        if island_radius(x,y)>1:outside=x
        else:inside=x
    return inside
ends=[(water_edge(j,True),water_edge(j,False)) for j in range(17)]
for i in range(545):
    for j,(lo,hi) in enumerate(ends):
        x=lo+(hi-lo)*i/544;center,width,z=creek_profile(x)
        y=center+(j/8-1)*width*1.2
        verts.append((x/100,-y/100,z/100))
        if i and j:
            k=i*17+j;faces.append((k,k-1,k-18,k-17))
m=bpy.data.meshes.new('SM_MillStream');m.from_pydata(verts,[],faces);m.update()
o=bpy.data.objects.new(m.name,m);bpy.context.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath=str(root/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False)

# 溪床碎石透过浅水可见。露出水线的五块石头和水材质里的尾波共用同一批坐标。
bpy.ops.wm.read_factory_settings(use_empty=True)
from mill_stream_settings import wake_stones
rng=random.Random(85);parts=[]
stones=[(x,side,size,True) for x,side,size in wake_stones]
stones.extend((rng.uniform(x_min+110,x_max-110),rng.uniform(-140,140),rng.uniform(2,7),False) for _ in range(1230))
for x,side,s,exposed in stones:
    cy,_,level=creek_profile(x);y=cy+side
    if island_radius(x,y)>.989:continue
    bed=ground(x,y);z=level-2 if exposed else bed+.6
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x/100,-y/100,z/100))
    stone=bpy.context.object
    for face in stone.data.polygons:face.use_smooth=True
    stone.scale=(s*.013,s*.009,s*(.006 if exposed else .0045));stone.rotation_euler.z=rng.uniform(0,6.28)
    color=stone.data.color_attributes.new(name='Stone',type='BYTE_COLOR',domain='CORNER')
    c=rng.choice([(.28,.24,.18),(.36,.32,.24),(.24,.25,.235),(.37,.29,.22)])
    for v in color.data:v.color=(*c,1.)
    parts.append(stone)
for ob in parts:ob.select_set(True)
bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();ob=bpy.context.object
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);ob.name='SM_StreamPebbles'
bpy.ops.export_scene.fbx(filepath=str(root/(ob.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False,colors_type='SRGB')
