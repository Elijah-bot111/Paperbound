"""把模型色和树皮笔触烘成 UV 贴图，避免不同 FBX 导入器对顶点色的处理差异。"""
from pathlib import Path
import sys, math, bpy, bmesh, numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent.parent/'Saved/MillWork/lib'))
from PIL import Image
from scipy.ndimage import distance_transform_edt
bark=np.asarray(Image.open(root.parent/'Mill/OakBark.png').convert('RGB'),dtype=float)
for key in ('Oak','Cat','Daisies','Lavender','Sage'):
    folder=root/key
    bpy.ops.wm.open_mainfile(filepath=str(folder/('SM_'+key+'.blend')))
    o=bpy.context.view_layer.objects.active;m=o.data
    size=2048 if key=='Oak' else 1024
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.006)
    bpy.ops.object.mode_set(mode='OBJECT');m.calc_loop_triangles()
    uv=np.array([v.uv[:] for v in m.uv_layers.active.data])*size
    pos=np.array([v.co[:] for v in m.vertices])
    attr=m.color_attributes.get('Paint')
    color=np.array([v.color_srgb[:3] for v in attr.data])*255
    pixels=np.zeros((size,size,3),np.uint8);mask=np.ones((size,size),bool)
    for tri in m.loop_triangles:
        ids=list(tri.vertices);loops=list(tri.loops);p=uv[loops]
        lo=np.maximum(0,np.floor(p.min(axis=0)).astype(int));hi=np.minimum(size-1,np.ceil(p.max(axis=0)).astype(int))
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
        ab=p[1]-p[0];ac=p[2]-p[0];det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<1e-10:continue
        x0=x-p[0,0];y0=y-p[0,1]
        b=(x0*ac[1]-y0*ac[0])/det;c=(ab[0]*y0-ab[1]*x0)/det
        inside=(b>=0)&(c>=0)&(b+c<=1)
        if not inside.any():continue
        weights=np.column_stack((1-b[inside]-c[inside],b[inside],c[inside]))
        colors=weights@color[ids if attr.domain=='POINT' else loops]
        if key=='Oak':
            xx,yy,zz=(weights@pos[ids]).T
            rgb=colors.copy()
            wood=(colors[:,0]>colors[:,1]*1.085)
            u=np.mod(np.arctan2(yy,xx)/(2*np.pi)*3+.04*np.sin(14*zz),1)
            v=np.mod(zz*1.9+.09*np.sin(16*xx-8*yy),1)
            woodColor=bark[(v*(len(bark)-1)).astype(int),(u*(bark.shape[1]-1)).astype(int)]
            grain=5*np.sin(u*180+3*np.sin(zz*11))+3*np.sin(u*350+9*zz)
            colors[wood]=woodColor[wood]*.56+rgb[wood]*.44+grain[wood,None]
        X=x[inside].astype(int);Y=size-1-y[inside].astype(int)
        pixels[Y,X]=np.uint8(np.clip(colors,0,255));mask[Y,X]=False
    # UV 岛外扩可防止低分辨率 mip 采到岛外的黑边。
    indices=distance_transform_edt(mask,return_distances=False,return_indices=True)
    pixels=pixels[tuple(indices)]
    Image.fromarray(pixels).save(folder/('T_Baked'+key+'.png'))
    o.name='SM_Painted'+key
    bpy.ops.export_scene.fbx(filepath=str(folder/(o.name+'.fbx')),use_selection=True,add_leaf_bones=False,axis_forward='-Y',axis_up='Z')
    if key=='Oak':
        # 树冠由有叶缘的叶簇表现，移除树冠内从高机位会露出来的色块封片。
        bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
        col=attr.data
        cut=[bm.faces[p.index] for p in m.polygons if min(m.vertices[j].co.z for j in p.vertices)>.31 and sum(color[j,1]-color[j,0]*.955 for j in p.vertices)>0]
        bmesh.ops.delete(bm,geom=cut,context='FACES')
        # 删除已分离的叶片残边，树枝仍随树干连为一体。
        remaining=set(bm.verts);groups=[]
        while remaining:
            todo=[remaining.pop()];group=set(todo)
            while todo:
                for e in todo.pop().link_edges:
                    for k in e.verts:
                        if k in remaining:remaining.remove(k);group.add(k);todo.append(k)
            groups.append(group)
        main=max(groups,key=len);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in main],context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
        o.name='SM_OakTimber'
        bpy.ops.export_scene.fbx(filepath=str(folder/(o.name+'.fbx')),use_selection=True,add_leaf_bones=False,axis_forward='-Y',axis_up='Z')
    print('BAKE_DONE',key,flush=True)
