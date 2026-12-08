"""磨坊的建模工具。调用方使用 UE 的厘米坐标，源网格以米存入 Blender。"""
import bpy, math, random, json, os
from mathutils import Vector, Matrix
from pathlib import Path
from math import cos, sin, pi
root=Path(__file__).resolve().parent
out=root/'Meshes'
out.mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
random.seed(431)
def lin(x):
    x=x/255.
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def col(h):
    return tuple(lin(int(h[i:i+2],16)) for i in (0,2,4))+(1.,)
# Blender 采用右手坐标，雕刻沿 X 向前；翻转侧向保留角色惯用手。
def local(v): return (v[0]/100,-v[1]/100,v[2]/100)
def add(a,b):return tuple(i+j for i,j in zip(a,b))
mat=bpy.data.materials.new('Gouache')
mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF')
att=mat.node_tree.nodes.new('ShaderNodeVertexColor');att.layer_name='Paint'
mat.node_tree.links.new(att.outputs['Color'],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=.94
objects=[]
palette_path=root/'Palette.json'
palette=json.loads(palette_path.read_text()) if palette_path.exists() else []
def write_palette():
    import struct,zlib
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    pixels=bytearray()
    for y in range(256):
        pixels.append(0)
        for x in range(256):
            index=(y//16)*16+x//16
            pixels.extend(bytes.fromhex(palette[index] if index<len(palette) else '886644'))
    palette_path.write_text(json.dumps(palette))
    (root/'GouachePalette.png').write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>2I5B',256,256,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b''))

class Model:
    def __init__(self,name,p=(0,0,0)):
        self.name=name;self.p=p;self.v=[];self.f=[];self.c=[];self.sm=[]
    def poly(self,verts,faces,color,smooth=False):
        start=len(self.v);self.v.extend(verts)
        for i,f in enumerate(faces):
            self.f.append(tuple(start+j for j in f))
            self.c.append(color if isinstance(color,str) else color[i]);self.sm.append(smooth)
    def box(self,p,size,color,rot=0):
        x,y,z=[q/2 for q in size];a=math.radians(rot)
        v=[add(p,(dx*cos(a)-dy*sin(a),dx*sin(a)+dy*cos(a),dz)) for dx,dy,dz in ((-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z))]
        self.poly(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],color)
    def tube(self,a,b,r0,r1,color,n=9):
        axis=(Vector(b)-Vector(a)).normalized();u=axis.cross(Vector((0,1,0)) if abs(axis.y)<.85 else Vector((1,0,0))).normalized();v=axis.cross(u)
        vs=[tuple(Vector(p)+r*(cos(i*2*pi/n)*u+sin(i*2*pi/n)*v)) for p,r in ((a,r0),(b,r1)) for i in range(n)]
        fs=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        self.poly(vs,fs,color)
    def rings(self,rings,color,n=18,smooth=True):
        vs=[];fs=[]
        for x,y,z,rx,ry in rings:
            vs.extend((x+rx*cos(i*2*pi/n),y+ry*sin(i*2*pi/n),z) for i in range(n))
        for j in range(len(rings)-1):
            fs.extend((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n))
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        self.poly(vs,fs,color,smooth)
    def oval(self,p,r,c,n=12,layers=7,smooth=True,tilt=0):
        v=[(0,0,-r[2])];f=[]
        for j in range(1,layers):
            lat=-pi/2+j*pi/layers
            for i in range(n):
                lon=(i+(j%2)*.22)*2*pi/n
                v.append((r[0]*cos(lat)*cos(lon),r[1]*cos(lat)*sin(lon),r[2]*sin(lat)))
        tip=len(v);v.append((0,0,r[2]))
        for i in range(n):
            k=(i+1)%n;f.append((0,1+k,1+i))
            for j in range(layers-2):
                a=1+j*n;f.append((a+i,a+k,a+n+k,a+n+i))
            a=tip-n;f.append((a+i,a+k,tip))
        a=math.radians(tilt)
        self.poly([add(p,(x*cos(a)+z*sin(a),y,z*cos(a)-x*sin(a))) for x,y,z in v],f,c,smooth)
    def finish(self):
        m=bpy.data.meshes.new(self.name);m.from_pydata([local(v) for v in self.v],[],[tuple(reversed(f)) for f in self.f]);m.update()
        o=bpy.data.objects.new(self.name,m);bpy.context.collection.objects.link(o);o.location=local(self.p)
        ca=m.color_attributes.new(name='Paint',type='BYTE_COLOR',domain='CORNER')
        cache={c:col(c) for c in set(self.c)}
        for c in sorted(cache):
            if c not in palette:palette.append(c)
        assert len(palette)<=256
        uv=m.uv_layers.new(name='PaletteUV')
        indices={c:palette.index(c) for c in cache}

        for p,c,s in zip(m.polygons,self.c,self.sm):
            p.use_smooth=s
            ix=indices[c]
            for j,idx in enumerate(p.loop_indices):
                ca.data[idx].color=cache[c]
                ang=2*pi*j/len(p.loop_indices)
                uv.data[idx].uv=((ix%16+.5+.17*cos(ang))/16,1-(ix//16+.5+.17*sin(ang))/16)
        if self.name in ('Meadow','Footpaths','LaneOak'):
            for loop in m.loops:
                x,y,z=self.v[loop.vertex_index]
                if self.name=='LaneOak':
                    uv.data[loop.index].uv=((x*.27+y)*.012,z*.005)
                else:
                    uv.data[loop.index].uv=((x+750.)/2750.,1.-(y+1050.)/2100.)
        write_palette()
        m.materials.append(mat)
        objects.append(o)
        return o
def save():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True);bpy.context.view_layer.objects.active=o
        old=o.location.copy();o.location=(0,0,0);bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(out/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_space_transform=False,add_leaf_bones=False,mesh_smooth_type='FACE',colors_type='SRGB')
        o.location=old;o.select_set(False)
    bpy.context.scene.render.fps=30
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.shading.color_type='VERTEX';a.spaces.active.region_3d.view_distance=20
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'BremenMill.blend'))
    (root/'Layout.json').write_text(json.dumps([dict(name=o.name,position=[round(o.location.x*100,3),round(-o.location.y*100,3),round(o.location.z*100,3)]) for o in objects],indent=2))
