"""为阿禾单体 FBX 展 UV、绘制四视贴图，按连通网格生成绑定分区。"""
from pathlib import Path
import sys
import bmesh
import bpy
import numpy as np
from mathutils import Matrix

root = Path(__file__).resolve().parents[2]
dest = root / 'ArtSource/TripoAssets/Ahe'
sys.path[:0] = [str(root/'Saved/MillWork/lib'), str(Path(__file__).parent)]
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, label, binary_fill_holes
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from surface_bake import bake, smooth

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.fbx_import(filepath=str(dest/'Ahe_Single.fbx'))
obj = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
mesh = obj.data
mesh.transform(obj.matrix_world.copy())
obj.parent = None
obj.matrix_world = Matrix.Identity(4)
bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.000015)
bm.to_mesh(mesh)
bm.free()
mesh.update()
mesh.calc_loop_triangles()
p = np.array([list(v.co) for v in mesh.vertices])
normals = np.array([list(v.normal) for v in mesh.vertices])
tri = np.array([list(t.vertices) for t in mesh.loop_triangles])
ed = np.array([list(e.vertices) for e in mesh.edges])
network = coo_matrix((np.ones(len(ed)),ed.T), shape=(len(p),len(p))).tocsr()
network = network + network.T
count, piece = connected_components(network)
assert count == 21 and max(p[piece==7,2]) > .70 and min(p[piece==13,2]) < .32
# 分区保存在顶点属性中，后续绑定道具、衣摆时仍能识别原来的几何部件。
part = mesh.attributes.new('ahe_piece','INT','POINT')
part.data.foreach_set('value',piece.astype(np.int32))
refs = root/'Tripo单体参考/阿禾'
maps=[]; paintings=[]; coats=[]; hair_views=[]; palms=[]

def row_bounds(mask):
    rows=np.where(mask.any(1))[0]
    data=mask[rows]
    return [gaussian_filter1d(np.interp(np.arange(mask.shape[0]), rows, v), 2)
            for v in (data.argmax(1),mask.shape[1]-1-data[:,::-1].argmax(1))]

for prefix,u in zip(('01','03','02','04'),(p[:,1],-p[:,1],-p[:,0],p[:,0])):
    im=np.asarray(Image.open(next(refs.glob(prefix+'*.png'))).convert('RGB')).astype(float)
    h,w=im.shape[:2]
    red,green,blue=im.transpose(2,0,1)
    labels,_=label((blue<199)&(green<221))
    sizes=np.bincount(labels.ravel());sizes[0]=0
    mask=binary_fill_holes(labels==sizes.argmax())
    iy,ix=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    paintings.append(im[iy,ix])
    # 发梢和帽檐跨过浅色背景，毛发采样只取头顶区域的有效深色笔触。
    hair_mask=mask & (np.arange(h)[:,None]<153) & (red<165)&(green<124)&(blue<122)&(red<green*2.05)
    hy,hx=distance_transform_edt(~hair_mask,return_distances=False,return_indices=True)
    hair_views.append(im[hy,hx])
    if prefix=='01':
        # 两只手单独取原画中手背和指缝的颜色，袖缘的绿布不会投到皮肤。
        for right in (False,True):
            X=np.arange(w)[None,:];Y=np.arange(h)[:,None]
            region=((X>447)&(X<498)) if right else ((X>221)&(X<272))
            skin=region&(Y>291)&(Y<350)&mask&(red>150)&(red-green>30)&(green>78)&(blue<205)
            sy,sx=distance_transform_edt(~skin,return_distances=False,return_indices=True)
            palms.append(im[sy,sx])
    if prefix=='03':back_art=im.copy()
    if prefix=='01':front_art=im.copy()
    yy=np.where(mask)[0];top,bottom=yy.min(),yy.max()
    y=bottom-p[:,2]*(bottom-top)
    x=(u-(u.min()+u.max())*.5)*(w*.60/np.ptp(u))+w*.5
    projected=Image.new('1',(w,h));pen=ImageDraw.Draw(projected)
    xy=np.column_stack((x,y))
    for f in tri:pen.polygon([tuple(v) for v in xy[f]],fill=1)
    l,r=row_bounds(np.asarray(projected));al,ar=row_bounds(mask)
    row=y.round().astype(int).clip(0,h-1)
    x=al[row]+(x-l[row])/(r[row]-l[row]).clip(2)*(ar[row]-al[row])
    maps.append(np.column_stack((x,y)))
    # 先移去原画衣服上的挎包、肩带和手掌，优先用同一高度的另一片衣料补色。
    cloth=mask & (red-green<34)&(green-blue>6)&(blue>33)&(green>65)
    height=(bottom-np.arange(h)[:,None])/(bottom-top)
    cloth &= (height>.245)&(height<.724)
    frac=(np.arange(w)[None,:]-al[:,None])/(ar-al)[:,None].clip(1)
    # 原画背面的包有一圈深色轮廓和浅色书页，单凭色相会漏掉。按其占据的衣片移除。
    if prefix in ('01','03'):
        bag_side=(frac>.52) if prefix=='01' else (frac<.48)
        cloth &= ~(bag_side & (height<.561) & (height>.28))
        if prefix=='03':
            cloth &= ~((frac<.61)&(frac>.24)&(height<.545)&(height>.30))
    iy,ix=distance_transform_edt(~cloth,return_distances=False,return_indices=True)
    clean=im[iy,ix].copy()
    mirror=np.clip((al+ar).round().astype(int)[:,None]-np.arange(w),0,w-1)
    rows=np.arange(h)[:,None]
    use=~cloth & cloth[rows,mirror]
    clean[use]=im[rows,mirror][use]
    if prefix=='03':
        repl=(frac<.60)&(height<.55)&(height>.299)
        target=np.clip(.65+(.44-frac)*.25,.57,.79)
        mx=np.clip((al[:,None]+target*(ar-al)[:,None]).astype(int),0,w-1)
        clean[repl]=clean[rows,mx][repl]
    coats.append(clean)

# 沿背带前后两段逐横截面取宽度。这样皮边、针脚能连续绕肩，转身也不会印到布上。
strap_sections=[]
strap_faces=tri[piece[tri[:,0]]==7]
levels=np.linspace(.427,.700,64)
for forward in (False,True):
    half=p[strap_faces]
    limits=[]
    for level in levels:
        edge_points=[]
        for a,b in ((0,1),(1,2),(2,0)):
            aa=half[:,a];bb=half[:,b];take=(aa[:,2]-level)*(bb[:,2]-level)<0
            aa=aa[take];bb=bb[take]
            edge_points.extend(aa+(bb-aa)*((level-aa[:,2])/(bb[:,2]-aa[:,2]))[:,None])
        section=np.asarray(edge_points)
        section=section[section[:,0]>(-.012)] if forward else section[section[:,0]<=(-.012)]
        limits.append((section[:,1].min(),section[:,1].max()) if len(section)>1 else (np.nan,np.nan))
    curves=np.array(limits);valid=np.isfinite(curves[:,0])
    strap_sections.append([np.interp(levels,levels[valid],c[valid]) for c in curves.T])
width_axis=np.array([-.76156,.64809])
def local_width(q,number):
    limits=p[piece==number,:2]@width_axis
    return np.clip((q[:,:2]@width_axis-limits.min())/np.ptp(limits),0,1)
def sample(im,uv):
    h,w=im.shape[:2];u,v=np.clip(uv.T,0,[[w-1.001],[h-1.001]])
    i,j=u.astype(int),v.astype(int);a,b=(u-i)[:,None],(v-j)[:,None]
    return (im[j,i]*(1-a)+im[j,i+1]*a)*(1-b)+(im[j+1,i]*(1-a)+im[j+1,i+1]*a)*b

def shader(q,indices,unused):
    vi=indices[:,:3].astype(int);b=indices[:,3:];k=piece[vi[:,0]]
    n=np.einsum('ij,ijk->ik',b,normals[vi]);n/=np.linalg.norm(n,axis=1)[:,None].clip(.001)
    x,y,z=q.T
    scores=np.column_stack((n[:,0],-n[:,0],n[:,1],-n[:,1]))
    front=smooth((x-.035)/.045)*smooth((z-.718)/.04)
    scores[:,0]+=1.7*front*(k==3)
    weights=np.exp((scores-scores.max(1)[:,None])*7);weights/=weights.sum(1)[:,None]
    color=np.zeros((len(q),3));cloth=np.zeros_like(color)
    for i in range(4):
        uv=np.einsum('ij,ijk->ik',b,maps[i][vi])
        projected=sample(paintings[i],uv)
        hair=np.isin(k,(9,10,11))
        if hair.any():projected[hair]=sample(hair_views[i],uv[hair])
        if i==0:front_uv=uv
        color+=weights[:,i,None]*projected
        cloth+=weights[:,i,None]*sample(coats[i],uv)
    # 领口的白衬衣与门襟保留原画；衣摆、袋体和手掌各用自己的网格着色。
    collar=(x>.048)&(abs(y)<np.clip((z-.594)*.55,0,.050))&(z>.60)
    use=(k==3)&(z<.715)&~collar
    color[use]=cloth[use]
    # 侧脸与鬓角共用的轮廓在原画有遮挡，皮肤网格下颌沿用颊部底色。
    jaw=(k==3)&(z>.714)&(z<.844)
    side=smooth((abs(y)-.019)/.023)
    skin_alpha=(1-smooth((x-.085)/.021))*smooth((z-.714)/.025)*(1-smooth((z-.790)/.048))*side
    skin_value=4*n[:,2]+1.2*np.sin(640*z+97*y)*np.cos(x*810)
    light=np.array([231,178,139])+skin_value[:,None]*[1,.88,.70]
    color[jaw]=color[jaw]*(1-skin_alpha[jaw,None])+light[jaw]*skin_alpha[jaw,None]
    grain=1.7*np.sin(1631*x+817*y+121*z)*np.cos(2191*z-697*y)+2*np.sin(69*x+115*z)
    tone=grain+4*n[:,2]
    for ids,base in [((7,14,18,20),[141,74,43]),((4,6,8),[126,85,53]),((16,19),[183,138,69]),((0,17),[232,182,145])]:
        take=np.isin(k,ids);color[take]=np.array(base)+tone[take,None]*[1,.84,.7]
    bag=k==13
    # 包盖的弧线和缝线沿着包体方向走，摆动时纹理随同皮革。
    along=.78*y-.625*x
    flap=.400+2.4*(along-.012)**2
    edge=np.exp(-((z-flap)/.0024)**2)
    stitch=np.exp(-((z-flap-.004)/.0014)**2)*(np.cos(along*1400)>.05)
    v=(z>flap)*12.-edge*30.+stitch*45.+tone+6*np.sin(along*31)+8*(n[:,0]+n[:,1])
    border=np.minimum(abs(along+.065),abs(along-.107))
    folded=np.exp(-(border/.004)**2)*13
    needle=np.exp(-((border-.005)/.0017)**2)*(np.cos(z*1280)>.15)*14
    leather_pore=1.4*np.sin(1760*x+1397*y)*np.sin(1181*z-827*y)
    color[bag]=np.array([141,75,46])+(v-folded+needle+leather_pore)[bag,None]*[1,.82,.65]
    pages=k==15
    v=3*np.sin(z*3300)+tone+5*n[:,2]
    color[pages]=np.array([218,193,147])+v[pages,None]
    binding=pages&((z<.451)|((x<-.005)&(y>.09)))
    color[binding]=np.array([112,72,50])+tone[binding,None]
    hands=np.isin(k,(0,17))
    knuckle=np.exp(-((z-.399)/.035)**2)*np.abs(n[:,1])
    color[hands]+=knuckle[hands,None]*[6,-3,-4]
    for number,handmap in ((0,palms[0]),(17,palms[1])):
        take=k==number
        if take.any():
            # 源图的手指与网格姿态接近；保留颜料变化，掌侧降低原画阴影强度。
            tint=sample(handmap,front_uv[take])
            color[take]=.65*tint+.35*color[take]
    strap=k==7
    if strap.any():
        zz=z[strap];yy=y[strap];tt=np.zeros(len(yy))
        for front,(l,r) in enumerate(strap_sections):
            take=(x[strap]>-.012)==bool(front)
            left=np.interp(zz[take],levels,l);right=np.interp(zz[take],levels,r)
            tt[take]=np.clip((yy[take]-left)/(right-left).clip(.006),0,1)
        # 避开原画上的扣件。其余皮条沿长度连续，扣件由现有几何承载。
        row=178+np.mod((.71-zz)*510,37)
        px=320+(row-170)*.535+(tt-.5)*11
        leather=sample(front_art,np.column_stack((px,row)))
        edging=np.exp(-(np.minimum(tt,1-tt)/.10)**2)
        color[strap]=.73*leather+.27*color[strap]-edging[:,None]*12
    if bag.any():
        tt=local_width(q[bag],13);zz=np.clip((z[bag]-.312)/(.458-.312),0,1)
        u=280+tt*65;v=357-zz*64
        # 原画包扣由三维铜扣替代，沿同一皮革横行取样以保留包盖的压线。
        u=np.where((u>299)&(u<320)&(v>312)&(v<340),u+22,u)
        texel=sample(back_art,np.column_stack((u,v)))
        facing=smooth((n[bag,0]*.648+n[bag,1]*.762+.05)/.65)
        color[bag]=color[bag]*(1-.88*facing[:,None])+texel*(.88*facing[:,None])
    if pages.any():
        tt=local_width(q[pages],15);zz=np.clip((z[pages]-.439)/(.516-.439),0,1)
        texel=sample(back_art,np.column_stack((296+tt*45,289-zz*24)))
        edge=smooth((np.minimum(tt,1-tt)-.01)/.065)*smooth((zz-.04)/.11)
        color[pages]=color[pages]*(1-.84*edge[:,None])+texel*(.84*edge[:,None])
    # 八片帽冠在顶纽处会合。顶面沿实际帽冠排布织纹，避免侧视原画的帽带投到头顶。
    cap=np.isin(k,(9,11))
    radius=np.hypot((x+.061)/.158,y/.143)
    angle=np.arctan2(y/.143,(x+.061)/.158)
    dist=np.abs(np.sin(4*angle+.16))*radius
    seam=np.exp(-(dist/.026)**2);welt=np.exp(-((dist-.033)/.018)**2)
    pigment=1.8*np.sin(132*x+92*y)*np.cos(103*y-51*z)+1.6*np.sin(1702*x+840*y)*np.cos(1091*z-929*y)
    crown=np.array([81,65,77])+(pigment+4.3*n[:,2]-9*seam+3*welt)[:,None]*[1,.84,.91]
    cap_mix=(smooth((z-.883)/.052)*smooth((n[:,2]+.20)/.53)*cap)[:,None]
    cap_mix[k==11]=1.
    color=color*(1-cap_mix)+crown*cap_mix
    # 扣框中间露出包舌，外围留暖色金属包边；铜扣不会整片呈亮黄色。
    metal=k==16
    if metal.any():
        cw=local_width(q[metal],16);cz=np.clip((z[metal]-.375)/.030,0,1)
        inner=smooth((.80-np.maximum(abs(cw-.50)/.50,abs(cz-.5)/.50))/.16)
        tongue=np.array([121,68,40])+tone[metal,None]
        prong=np.exp(-((cw-.53)/.065)**2)*smooth((cz-.3)/.30)
        color[metal]=color[metal]*(1-inner[:,None])+tongue*inner[:,None]+prong[:,None]*[29,22,13]
    return color

bake(obj,dest/'T_AheStory.png',shader,2048,p)
material=bpy.data.materials.new('Ahe_Painted');material.use_nodes=True
mesh.materials.clear();mesh.materials.append(material)
for f in mesh.polygons:f.material_index=0;f.use_smooth=True
tex=material.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(dest/'T_AheStory.png'));tex.image.pack()
material.node_tree.links.new(tex.outputs['Color'],material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
material.node_tree.nodes.active=tex
# 袖子与身片在肩头连接。在腋下截开拓扑，得到左右袖口，避免吸住邻近的挎包。
indices=np.flatnonzero((piece==3)&(p[:,2]<.570))
_,islands=connected_components(network[indices,:][:,indices])
armzone=np.zeros(len(p)); 
for num in np.unique(islands):
    ids=indices[islands==num]
    if abs(p[ids,1].mean())>.15:armzone[ids]=1.
def fade(v,a,b):return float(smooth((v-a)/(b-a)))
anatomy={}
for i,(x,y,z) in enumerate(p):
    k=piece[i];side='.L' if y>0 else '.R'
    hand= k in (0,17)
    if k in (9,10,11) or (k==3 and z>.76):d={'head':1}
    elif hand:d={'hand'+side:fade(.478-z,0,.040),'forearm'+side:1-fade(.478-z,0,.040)}
    elif k in (1,12):d={'foot'+side:1-fade(z,.073,.137),'shin'+side:fade(z,.073,.137)}
    elif k==2:
        thigh=fade(z,.15,.246);pelvis=max(fade(z,.32,.445),fade(.045-abs(y),0,.043)*fade(z,.24,.341))
        d={'shin'+side:1-thigh,'thigh'+side:thigh*(1-pelvis),'pelvis':thigh*pelvis}
    else:
        spine=fade(z,.37,.51);chest=fade(z,.49,.62);neck=fade(z,.68,.739);head=fade(z,.72,.76)
        d={'pelvis':1-spine,'spine':spine*(1-chest),'chest':chest*(1-neck),'neck':neck*(1-head),'head':head}
        if k==3:
            aw=armzone[i] if z<.570 else fade(abs(y),.075,.145)*(1-fade(z,.652,.695))
            up=fade(z,.505,.605)
            for bone in d:d[bone]*=1-aw
            d['upper_arm'+side]=up*aw;d['forearm'+side]=(1-up)*aw
    anatomy[i]=d
names=sorted(set().union(*(set(d) for d in anatomy.values())))
weights=np.array([[anatomy[i].get(n,0.) for n in names] for i in range(len(p))])
kernel=diags(1/network.sum(1).A1.clip(1))@network
for i in range(9):
    strength=np.where((piece==3)&(p[:,2]>.49)&(p[:,2]<.705),.56,0.)
    weights+=strength[:,None]*(kernel@weights-weights)
obj.vertex_groups.clear();groups=[obj.vertex_groups.new(name=n) for n in names]
for i,a in enumerate(weights):
    ids=np.argsort(a)[-4:];total=a[ids].sum()
    for j in ids:
        if a[j]>1e-6:groups[j].add([i],float(a[j]/total),'REPLACE')
mesh.transform(Matrix.Scale(1.245,4))
obj.name='SK_TripoAhe'
arm=bpy.data.objects.new('AheBindGuide',bpy.data.armatures.new('AheGuide'))
bpy.context.scene.collection.objects.link(arm);obj.parent=arm
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'AheStory.blend'),compress=True)
print('SINGLE_AHE_READY',len(p),len(tri),flush=True)