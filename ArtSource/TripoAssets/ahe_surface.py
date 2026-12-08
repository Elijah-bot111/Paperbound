"""为绑定好的阿禾重新展开贴图。脸、帽冠、袖口和挎包在静置姿势烘焙，动作中沿骨骼移动。"""
import numpy as np
from surface_bake import bake,smooth,mix,root
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,gaussian_filter1d
def repair(obj,out):
    import bpy,io,math
    m=obj.data;m.calc_loop_triangles()
    original_uv=np.array([list(i.uv) for i in m.uv_layers.active.data])
    image=next(i for i in bpy.data.images if i.name.startswith('T_AheStory') and i.packed_file)
    original=Image.open(io.BytesIO(bytes(image.packed_file.data))).convert('RGB')
    # ARP 的前方是 -Y，转换回参考图的正前、左和高。
    p=np.array([[-v.co.y,v.co.x,v.co.z] for v in m.vertices])
    norms=np.array([[-v.normal.y,v.normal.x,v.normal.z] for v in m.vertices])
    triangles=[list(t.vertices) for t in m.loop_triangles]
    ref=root/'Tripo单体参考/阿禾';pics=[];maps=[]
    for i,axis in enumerate((p[:,1],-p[:,1],-p[:,0],p[:,0])):
        prefix=('01','03','02','04')[i]
        im=np.asarray(Image.open(next(ref.glob(prefix+'*.png'))).convert('RGB'))
        mask=(im[:,:,2]<196)&(im[:,:,1]<220);h,w=mask.shape;yy,xx=np.where(mask)
        near=distance_transform_edt(~mask,return_distances=False,return_indices=True);pics.append(im[near[0],near[1]])
        row=yy.max()-p[:,2]/p[:,2].max()*np.ptp(yy)
        col=(axis-(axis.max()+axis.min())/2)*w*.55/np.ptp(axis)+w/2
        sheet=Image.new('1',(w,h));pen=ImageDraw.Draw(sheet);pts=np.column_stack((col,row))
        for f in triangles:pen.polygon([tuple(q) for q in pts[f]],fill=1)
        def bounds(a):
            ids=np.where(a.any(1))[0];v=a[ids];rows=np.arange(h)
            return [gaussian_filter1d(np.interp(rows,ids,t),3) for t in (v.argmax(1),w-1-v[:,::-1].argmax(1))]
        l,r=bounds(np.asarray(sheet));ll,rr=bounds(mask);y=np.rint(row).astype(int).clip(0,h-1)
        maps.append(np.column_stack((ll[y]+(col-l[y])/(r[y]-l[y]).clip(2)*(rr[y]-ll[y]),row)))
    def shader(q,ij,mat):
        vi=ij[:,:3].astype(int);b=ij[:,3:];N=np.einsum('ij,ijk->ik',b,norms[vi]);N/=np.linalg.norm(N,axis=1)[:,None].clip(.001)
        x,y,z=q.T
        score=np.column_stack((N[:,0],-N[:,0],N[:,1],-N[:,1]))
        # 脸颊和眼角共享正面投影；只有越过太阳穴才交给侧视图。
        score[:,0]+=.65*smooth((z-.835)/.05)*smooth((x+.03)/.095)
        score=np.exp((score-score.max(1)[:,None])*8);score/=score.sum(1)[:,None]
        rgb=np.zeros((len(q),3))
        for k,(im,uv) in enumerate(zip(pics,maps)):
            pos=np.einsum('ij,ijk->ik',b,uv[vi]);h,w=im.shape[:2];a=pos[:,0].clip(0,w-1.01);d=pos[:,1].clip(0,h-1.01)
            ix=a.astype(int);iy=d.astype(int);sx=(a-ix)[:,None];sy=(d-iy)[:,None]
            c=(im[iy,ix]*(1-sx)+im[iy,ix+1]*sx)*(1-sy)+(im[iy+1,ix]*(1-sx)+im[iy+1,ix+1]*sx)*sy
            rgb+=c*score[:,k,None]
        # 背视原画中另画有一个包。只保留实际包体，背衣手绘织纹和跨肩皮带。
        cloth=1.8*np.sin(y*1600+z*760)+2*np.sin(z*61+y*23)+4*np.cos(y*22)
        back=np.array([137.,136.,100.])+cloth[:,None]
        strap=smooth((.023-np.abs(y-(-.125+(z-.38)*.56)))/.008)
        back=mix(back,np.array([149.,82.,49.])+cloth[:,None],strap)
        area=smooth((-x-.018)/.045)*smooth((z-.345)/.035)*smooth((.866-z)/.045)*smooth((.225-np.abs(y))/.035)
        rgb=mix(rgb,back,area)
        chestpatch=smooth((x+.042)/.035)*smooth((y+.012)/.042)*smooth((.238-y)/.028)*smooth((z-.343)/.027)*smooth((.712-z)/.041)
        shoulder=smooth((.018-abs(y-(.106-(z-.55)*.54)))/.004)*smooth((z-.563)/.025)
        lining=mix(np.array([137.,132.,90.])+cloth[:,None],np.array([154.,83.,49.])+cloth[:,None],shoulder)
        rgb=mix(rgb,lining,chestpatch)
        # 掌侧和手背用同一肤色，收紧到袖缘以下。微弱的指节和暖红指尖随手形分布。
        palm=smooth((np.abs(y)-.245)/.038)*smooth((.506-z)/.035)*smooth((z-.33)/.035)
        skin=np.array([226.,175.,137.])+((N[:,2]*6+2*np.cos(y*88))[:,None])*[1,.85,.65]
        rgb=mix(rgb,skin,palm)
        crown=smooth((z-1.118)/.037)
        theta=np.arctan2(y,x+.012);seam=np.exp(-(np.sin(4*theta+.4)/.09)**2)*5
        weave=1.6*np.sin((x+y)*1960)+1.5*np.sin(z*1530-y*174)+2.7*np.sin(y*62+z*24)
        hat=np.array([82.,65.,72.])+(weave+8*N[:,2]-seam)[:,None]
        return mix(rgb,hat,crown)
    bake(obj,out,shader,1024,p)
    corrected=Image.open(out).convert('RGB')
    texture=Image.new('RGB',(4096,2048),(135,121,98))
    texture.paste(original,(0,0));texture.paste(corrected,(3008,0))
    # 眼眉、嘴、衣钮等细小笔触保留角色原有的逐像素图集。重展部分单独排在右侧。
    # 源模型的袋体、金属扣和肩带是独立连通块。按实际包围范围识别，保留外套和肩带的原形。
    import bmesh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    edges=np.array([list(edge.vertices) for edge in m.edges])
    _,components=connected_components(coo_matrix((np.ones(len(edges)),edges.T),shape=(len(p),len(p))),directed=False)
    discarded=set();shoulder_parts=set()
    for number in np.unique(components):
        pts=p[components==number];low=pts.min(0);high=pts.max(0)
        if low[0]>0 and low[1]>.045 and low[2]>.37 and high[2]<.66 and high[1]>.166:
            discarded.add(number)
        if low[0]<-.05 and low[1]<-.07 and .53<low[2]<.59 and high[2]>.85 and high[1]<.13:
            shoulder_parts.add(number)
    assert len(discarded)==2 and len(shoulder_parts)==1,(discarded,shoulder_parts)
    ow,oh=original.size;uv=m.uv_layers.active.data
    for poly in m.polygons:
        x,y,z=p[list(poly.vertices)].mean(0)
        change=(z>1.112 or (abs(y)>.255 and .32<z<.515) or (x<-.025 and .34<z<.86))
        change |= -.052<x and -.017<y<.244 and .339<z<.714
        face_front=.865<z<1.08 and x>.017 and abs(y)<.129
        for li in poly.loop_indices:
            if components[poly.vertices[0]] in shoulder_parts:
                # 跟袋耳同色的皮带，避开原款上印的第二条肩带。
                u,v=original_uv[li];new=((8+u*235)/4096,1-(1288+v*235)/2048)
            elif change:
                u,v=uv[li].uv;new=((3008+u*1024)/4096,1-(1-v)*1024/2048)
            elif face_front:
                iu,iv=maps[0][m.loops[li].vertex_index]
                new=((iu+.5)/4096,1-(iv+.5)/2048)
            else:
                u,v=original_uv[li];new=(u*ow/4096,1-(1-v)*oh/2048)
            uv[li].uv=new
    bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    obsolete=[v for v in bm.verts if components[v.index] in discarded]
    bmesh.ops.delete(bm,geom=obsolete,context='VERTS');bm.to_mesh(m);bm.free();m.update()
    from ahe_satchel import add_satchel
    add_satchel(obj,texture)
    texture.save(out)
    skin_image=bpy.data.images.load(str(out),check_existing=False);skin_image.pack()
    for slot in obj.material_slots:
        m=slot.material
        if m and m.use_nodes:
            for node in m.node_tree.nodes:
                if node.type=='TEX_IMAGE':node.image=skin_image
