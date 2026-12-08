"""用原画的木作轮廓建立室内透视尺寸。墙、地、顶、窗洞和柜架各有真实深度与侧面。"""
from pathlib import Path
from math import *
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
s,c=sin(radians(10)),cos(radians(10));tanx=tan(radians(29));aspect=16/9
def ray(u,v):
    a=(u-.5)*2*tanx;b=(.5-v)*2*tanx/aspect
    return Vector((c+b*s,a,-s+b*c))
eye=Vector((-800,0,236))
def crop_uv(u,v):return .035+.93*u,.035+.93*v
def profile(name,u,v):
    # 以批准正视图的像素标注搁板和柜档。同一构件的厚度在移动机位时保持不变。
    uu,vv=crop_uv(u,v);x=uu*700;y=vv*394
    deep=0
    def box(a,b,d,e):return a<=x<=d and b<=y<=e
    if name=='Attic':
        if box(190,83,308,217) or box(461,81,531,216):
            deep=31
            if any(abs(y-h)<2.6 for h in (102,129,151,172,188,211)) or min(abs(x-xx) for xx in (194,305,465,526))<3:deep=54
            elif y>174:deep=47
            else:deep=38+5*sin(floor(x/5)*5)
        if box(317,82,461,217):
            deep=24 if y>176 else 7
            if any(abs(y-h)<2.5 for h in (100,131,161,179,216)):deep=49
        if box(306,0,324,219):deep=40
        if box(42,59,155,174):deep=-14 if min(abs(x-xx) for xx in (47,86,115,150))>2.7 else 9
        if box(19,173,158,182):deep=18
        if ((x-647)/26)**2+((y-123)/38)**2<1:deep=-13
    else:
        if box(66,41,244,205):
            deep=26
            if min(abs(y-h) for h in (49,80,114,153,192))<3.2 or min(abs(x-h) for h in (70,244))<4:deep=49
            elif y>60:deep=36+5*sin(floor(x/13)*7)
        if box(269,129,378,201):deep=62
        if box(282,127,370,136):deep=72
        if box(307,16,347,128):deep=24
        if box(304,153,358,187):deep=47
        if ((x-581)/98)**2+((y-119)/59)**2<1 and y<162:deep=-20
        if box(477,161,677,173):deep=26
        if box(453,0,470,197) or box(40,14,55,214):deep=36
    return deep

def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    nx,ny=144,84
    # 把不可见面的封边指到木纹或砌石的局部采样，避免拉长一排书或窗户。
    tile=(.41,.55) if name=='Attic' else (.44,.32)
    vertices=[];faces=[];tex=[];cells={}
    def polygon(coords,uv):
        start=len(vertices);vertices.extend((p.x/100,-p.y/100,p.z/100) for p in coords)
        faces.append(tuple(range(start+len(coords)-1,start-1,-1)));tex.append(list(reversed([(a,1-b) for a,b in uv])))
    def bound(r):
        candidates=[(1210/r.x,'Back')]
        if abs(r.y)>.0001:candidates.append((abs(425/r.y),'Side'))
        if r.z<-.0001:candidates.append((-236/r.z,'Floor'))
        elif r.z>.0001:candidates.append(((468-236)/r.z,'Roof'))
        return min(candidates)
    for j in range(ny):
        for i in range(nx):
            uv=[(-.26+1.52*(i+a)/nx,-.23+1.5*(j+b)/ny) for a,b in ((0,0),(1,0),(1,1),(0,1))]
            u,v=uv[0][0]+.76/nx,uv[0][1]+.75/ny;r=ray(u,v);depth,part=bound(r)
            cut=0 if part=='Floor' else profile(name,u,v)
            points=[]
            for a,b in uv:
                direction=ray(a,b);t,_=bound(direction)
                points.append(eye+direction*(t-cut))
            clamped=[(max(.002,min(.998,a)),max(.002,min(.998,b))) for a,b in [crop_uv(*q) for q in uv]]
            if any(a<0 or a>1 or b<0 or b>1 for a,b in [crop_uv(*q) for q in uv]):
                # 镜头视锥以外补齐墙、地、顶的同材质。边界按镜像采样，避免拉丝。
                clamped=[(abs(1-abs(1-a)),abs(1-abs(1-b))) for a,b in [crop_uv(*q) for q in uv]]
            polygon(points,clamped)
            for neighbor,ids,other in [((i-1,j),(0,3),(1,2)),((i,j-1),(0,1),(3,2))]:
                if neighbor not in cells:continue
                q=cells[neighbor];a,b=ids;e,f=other
                if (points[a]-q[e]).length>.5 or (points[b]-q[f]).length>.5:
                    ta,tb=tile
                    polygon([points[a],points[b],q[f],q[e]],[(ta,tb),(ta+.016,tb),(ta+.016,tb+.012),(ta,tb+.012)])
            cells[(i,j)]=points
    mesh=bpy.data.meshes.new(name+'Room');mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new(name+'Room',mesh);bpy.context.collection.objects.link(obj);uv=mesh.uv_layers.new(name='RoomPaint')
    for face,coords in zip(mesh.polygons,tex):
        for idx,coord in zip(face.loop_indices,coords):uv.data[idx].uv=coord
    mat=bpy.data.materials.new(name+'Wash');mat.use_nodes=True;node=mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=bpy.data.images.load(str(root.parent/(name+'.png')));node.image.pack()
    mat.node_tree.links.new(node.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);mesh.materials.append(mat)
    bpy.context.view_layer.objects.active=obj;obj.select_set(True);bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(name+'Room.blend')))
    bpy.ops.export_scene.fbx(filepath=str(root/'Meshes'/(name+'Room.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False)
for room in ('Attic','Shop'):build(room)
