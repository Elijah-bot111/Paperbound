"""从 Tripo 四个人形中分离正面人物，按确认过的四视图配色，再绑定到游戏骨架。"""
import sys
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix
root=Path(__file__).resolve().parents[2]
dest=root/'ArtSource/TripoAssets/Ahe';work=root/'Saved/TripoChecks'
sys.path.insert(0,str(root/'Saved/MillWork/lib'))
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,gaussian_filter1d


bpy.ops.wm.open_mainfile(filepath=str(root/'ArtSource/Characters/Ahe/Ahe_DeformationTests.blend'))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
rig.animation_data.action=None;rig.data.pose_position='REST'
for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
bpy.ops.wm.fbx_import(filepath=str(dest/'Ahe_Source.fbx'))
o=next(o for o in bpy.context.selected_objects if o.type=='MESH')
mesh=o.data;mesh.transform(o.matrix_world.copy());o.parent=None;o.matrix_world=Matrix.Identity(4)
bm=bmesh.new();bm.from_mesh(mesh)
# 输入把四张视图做成了四个人；左上角的正面人物有脸、帽、书包和独立双手。
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x>=0 or v.co.z<=.50],context='VERTS')
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000035)
bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.00001)
bm.to_mesh(mesh);bm.free();mesh.update()
p=np.array([list(v.co) for v in mesh.vertices]);lo,hi=p.min(0),p.max(0)
feet=p[p[:,2]<lo[2]+.032];origin=np.array([np.median(feet[:,0]),np.median(feet[:,1]),lo[2]])
p=(p-origin)*(1.245/(hi[2]-lo[2]))
for v,xyz in zip(mesh.vertices,p):v.co=xyz
mesh.update();mesh.calc_loop_triangles()
tri=np.array([list(t.vertices) for t in mesh.loop_triangles])
material=bpy.data.materials.new('Ahe_Painted');material.use_nodes=True
mesh.materials.clear();mesh.materials.append(material)
for poly in mesh.polygons:poly.material_index=0;poly.use_smooth=True
uv=mesh.uv_layers.new(name='AhePainting')
refs=root/'Tripo单体参考/阿禾'
# 选择可见皮肤的投影面；先向背景扩展人物边缘颜色，避免 UV 接缝渗出白底。
views=[('01',1,1),('03',1,-1),('02',0,-1),('04',0,1)]
side_axes=np.array([[0,1,0],[0,-1,0],[-1,0,0],[1,0,0]])
directions=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]])
maps=[];atlas=None
for k,(prefix,axis,sign) in enumerate(views):
    pic=np.asarray(Image.open(next(refs.glob(prefix+'*.png'))).convert('RGB'))
    h,w=pic.shape[:2]
    if atlas is None:atlas=Image.new('RGB',(2*w,2*h))
    mask=(pic[:,:,2]<196)&(pic[:,:,1]<220)
    yy,xx=np.where(mask);top,bottom=yy.min(),yy.max()
    # 所有空白采用最邻近有效颜色，无需手工绘制接缝。
    near=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    atlas.paste(Image.fromarray(pic[near[0],near[1]]),((k%2)*w,(k//2)*h))
    u=p@side_axes[k];z=p[:,2];zmax=z.max()
    sv=(bottom-z/zmax*(bottom-top))
    unit=(w*.55)/(np.ptp(u))
    su=(u-(u.max()+u.min())/2)*unit+w/2
    projected=Image.new('1',(w,h));pen=ImageDraw.Draw(projected)
    pix=np.column_stack([su,sv])
    for face in tri:pen.polygon([tuple(pt) for pt in pix[face]],fill=1)
    def limits(m):
        minx=np.zeros(h);maxx=np.zeros(h);valid=[]
        for row in range(h):
            ii=np.flatnonzero(m[row])
            if len(ii):minx[row],maxx[row]=ii[0],ii[-1];valid.append(row)
        return tuple(gaussian_filter1d(np.interp(np.arange(h),valid,a[valid]),4) for a in (minx,maxx))
    left,right=limits(np.asarray(projected));rl,rr=limits(mask)
    j=np.rint(sv).astype(int).clip(0,h-1)
    ru=rl[j]+(su-left[j])/(right[j]-left[j]).clip(2)*(rr[j]-rl[j])
    maps.append(np.column_stack([((k%2)+(ru+.5)/w)/2,1-((k//2)+(sv+.5)/h)/2]))
for face in mesh.polygons:
    n=np.array(face.normal)
    # 前额、眼眶和正面的衣扣共享正面投影，侧背面按实际朝向取图。
    score=directions@n
    if p[list(face.vertices),2].mean()>.88:score[:2]*=1.24
    which=int(np.argmax(score));coords=maps[which]
    for loopidx in face.loop_indices:uv.data[loopidx].uv=coords[mesh.loops[loopidx].vertex_index]
# 袖子和挎包在空间上几乎相贴，沿布料网格辨认左右袖，避免抬手带起衣摆。
from scipy.sparse import coo_matrix,diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
bones=[b.name for b in rig.data.bones];ids={b:i for i,b in enumerate(bones)}
groups={b:o.vertex_groups.new(name=b) for b in bones}
edges=np.array([list(e.vertices) for e in mesh.edges]);length=np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)
net=coo_matrix((1/length.clip(.006),edges.T),shape=(len(p),len(p))).tocsr();net=net+net.T
indices=np.flatnonzero((p[:,2]>.38)&(p[:,2]<.66))
_,components=connected_components(net[indices,:][:,indices])
sleeve=np.zeros(len(p),int)
for j in set(components):
    ix=indices[components==j]
    if abs(p[ix,1].mean())>.20 and np.abs(p[ix,1]).max()>.30:
        sleeve[ix]=1 if p[ix,1].mean()>0 else -1

def fade(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3-2*t)
W=np.zeros((len(p),len(bones)));fixed=np.ones(len(p),bool)
for i,(x,y,z) in enumerate(p):
    side='.L' if y>0 else '.R'
    def setmix(**v):
        for b,weight in v.items():W[i,ids[b]]=weight
    if z>=.88:
        setmix(head=1.)
    elif sleeve[i]:
        hand=1-fade(z,.47,.54);upper=fade(z,.575,.68)
        setmix(**{'hand'+side:hand,'forearm'+side:1-hand-upper,'upper_arm'+side:upper})
    elif z<.38:
        foot=1-fade(z,.048,.135);thigh=fade(z,.213,.31)
        # 裤裆共用的上沿跟随骨盆，左右靴子仍分别跟脚。
        pelvis=fade(z,.275,.385)*(.72+.28*(1-fade(abs(y),.015,.10)))
        setmix(**{'foot'+side:foot,'shin'+side:(1-foot-thigh),'thigh'+side:thigh-pelvis,'pelvis':pelvis})
    elif z<.66 or abs(y)<.105:
        spine=fade(z,.47,.64);chest=fade(z,.61,.72);neck=fade(z,.80,.877)
        setmix(pelvis=1-spine,spine=spine*(1-chest),chest=spine*chest*(1-neck),neck=neck)
    elif abs(y)>.20 and z<.76:
        setmix(**{'upper_arm'+side:1.})
    else:
        fixed[i]=False
# 肩根在已有锚点之间沿拓扑扩散，避免把未相连的袖口吸到身上。
lap=diags(np.asarray(net.sum(1)).ravel())-net
u=np.flatnonzero(~fixed);known=np.flatnonzero(fixed)
W[u]=spsolve(lap[u,:][:,u].tocsc(),-lap[u,:][:,known]@W[known])
W=np.maximum(0,W)
# 沿共享边柔化肩窝及靴口的骨权；隔开的衣袋和袖子仍保持独立。
kernel=diags(1/np.maximum(1,net.sum(1).A1))@net
for step in range(4):
    blended=kernel@W
    strength=np.where(p[:,2]>.93,0.,np.where((p[:,2]>.56)&(p[:,2]<.77),.56,.38))
    W+=strength[:,None]*(blended-W)
for i,weights in enumerate(W):
    top=np.argsort(weights)[-4:];total=weights[top].sum();assert total>0
    for j in top:
        if weights[j]>1e-6:groups[bones[j]].add([i],weights[j]/total,'REPLACE')

# 四视图里的手在角色侧面遮住了衣摆。手和衣服分开取样，抬手后不会在衣摆上留下第二只手。
from PIL import ImageFilter
clean=atlas.copy()
W,H=atlas.width//2,atlas.height//2
for k,centers in enumerate([(.342,.654),(.341,.659),(.482,),(.51,)]):
    ox=(k%2)*W;oy=(k//2)*H
    tile=atlas.crop((ox,oy,ox+W,oy+H))
    for cx in centers:
        x0,x1=round((cx-.049)*W),round((cx+.049)*W)
        y0,y1=round(.545*H),round(.692*H)
        # 用同衣片的橄榄色布料盖住手部与深色轮廓。仅衣片的 UV 使用这张副本。
        if k<2:
            sample_x=.446 if cx<.5 else (.470 if k==1 else .485)
            patch=tile.crop((int(sample_x*W)-17,int(.545*H),int(sample_x*W)+17,int(.67*H)))
        else:
            patch=tile.crop((int(cx*W)-18,int(.413*H),int(cx*W)+18,int(.53*H)))
        patch=patch.resize((x1-x0,y1-y0),Image.Resampling.BICUBIC)
        mask=Image.new('L',patch.size);draw=ImageDraw.Draw(mask)
        draw.rounded_rectangle((2,2,mask.width-3,mask.height-3),radius=8,fill=255)
        clean.paste(patch,(ox+x0,oy+y0),mask.filter(ImageFilter.GaussianBlur(3)))
combined=Image.new('RGB',(atlas.width*2,atlas.height));combined.paste(atlas,(0,0));combined.paste(clean,(atlas.width,0))
for face in mesh.polygons:
    ids_face=list(face.vertices);is_coat=.31<p[ids_face,2].mean()<.69 and not sleeve[ids_face].any()
    for j in face.loop_indices:uv.data[j].uv.x=uv.data[j].uv.x*.5+(.5 if is_coat else 0)
combined.save(dest/'T_AheStory.png')

texture=material.node_tree.nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(dest/'T_AheStory.png'));texture.image.pack()
surface=next((n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
if surface is None:
    surface=material.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    output=next((n for n in material.node_tree.nodes if n.type=='OUTPUT_MATERIAL'),None) or material.node_tree.nodes.new('ShaderNodeOutputMaterial')
    material.node_tree.links.new(surface.outputs[0],output.inputs[0])
material.node_tree.links.new(texture.outputs['Color'],surface.inputs['Base Color'])
o.name='SK_TripoAhe';o.parent=rig
mod=o.modifiers.new('AheSkin','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
rig.data.pose_position='POSE'
for obj in list(bpy.context.scene.objects):
    if obj not in (o,rig):bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True);o.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'AheStory.blend'),compress=True)
bpy.ops.export_scene.fbx(filepath=str(dest/'SK_TripoAhe.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,armature_nodetype='NULL',use_armature_deform_only=True,mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
print('SINGLE_AHE',len(tri),'triangles',np.round(np.ptp(p,axis=0)*100,1),'cm',flush=True)
