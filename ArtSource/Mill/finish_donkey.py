"""从实际 Tripo 导出分离单体，保留鬃毛、双眼、尾穗；以每个连通部件区分着色。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_shapes import *
import bmesh
bpy.ops.import_scene.fbx(filepath=str(root/'DonkeySource.fbx'))
src=next(o for o in bpy.context.selected_objects if o.type=='MESH')
bm=bmesh.new();bm.from_mesh(src.data);bmesh.ops.transform(bm,verts=list(bm.verts),matrix=src.matrix_world)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>-.25 or v.co.z<.51],context='VERTS')
assert 1250<=len(bm.verts)<=1450
pending=set(bm.verts);parts=[]
while pending:
    a=pending.pop();g={a};q=[a]
    while q:
        v=q.pop()
        for e in v.link_edges:
            n=e.other_vert(v)
            if n in pending:pending.remove(n);q.append(n);g.add(n)
    parts.append(g)
parts.sort(key=len,reverse=True)
mesh=Model('OldDonkey')
for j,g in enumerate(parts):
    vs=list(g);ids={v:i for i,v in enumerate(vs)}
    coords=[((v.co.x+.265)*267,-(v.co.y+.406)*267,(v.co.z-.526)*267) for v in vs]
    faces={f for v in vs for f in v.link_faces}
    fs=[];cs=[]
    for f in faces:
        # 坐标从 Blender 世界映射为 UE 的左手系，先修正绕序，finish() 再转换为 Blender。
        inds=tuple(reversed([ids[v] for v in f.verts]))
        x,y,z=[sum(coords[k][i] for k in inds)/len(inds) for i in range(3)]
        if j==0:
            if z<5.6:c='574C46'
            elif z<18 or (x>49 and z>61):c='CABCAE'
            elif z>103 and x>10 and abs(y)<8 and abs(y)>3:c='BA9A90'
            elif x<8 and 34<z<48:c='ABA092'
            elif z>92 and x>13:c='9A9087'
            else:c='A0978F'
        elif j==1 or j==2:c='675B53'
        else:c='433B34'
        fs.append(inds);cs.append(c)
    mesh.poly(coords,fs,cs,True)
# 颈带贴着颈根一周，一枚扣环让它在暖色背景中仍有轮廓。
for i in range(20):
    def loop(t):return (22+7*cos(t),14*sin(t),75+10*cos(t))
    mesh.tube(loop(2*pi*i/20),loop(2*pi*(i+1)/20),2.1,2.1,'966446',7)
mesh.oval((22,-14,75),(2.1,1.4,2.4),'C49C64')
m=mesh.finish()
for o in list(bpy.context.scene.objects):
    if o!=m:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'OldDonkey.blend'))
m.select_set(True);bpy.context.view_layer.objects.active=m
bpy.ops.export_scene.fbx(filepath=str(out/'OldDonkey.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',add_leaf_bones=False,mesh_smooth_type='FACE',colors_type='SRGB')
print('DONKEY',len(parts),[len(g) for g in parts],len(m.data.polygons));bm.free()
