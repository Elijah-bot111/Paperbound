"""在静置网格的展开面上烘焙像素。使用同一个三维采样函数跨 UV 岛取色。"""
import bpy,numpy as np,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Saved/MillWork/lib'))
from PIL import Image
from scipy.ndimage import distance_transform_edt
def split_overlaps(mesh,size):
    # smart_project 会让前后两层面落在同一投影组里而共用纹素；把重叠的面拆成独立岛再重新打包。
    mesh.update();mesh.calc_loop_triangles()
    layer=mesh.uv_layers.active
    uv=np.array([list(q.uv) for q in layer.data])
    cover=np.zeros((size,size),np.int32);owner=np.full((size,size),-1,np.int32)
    bad=set()
    for ti,tri in enumerate(mesh.loop_triangles):
        pix=uv[list(tri.loops)]*size
        x0,y0=np.maximum(np.ceil(pix.min(0)).astype(int),0);x1,y1=np.minimum(np.floor(pix.max(0)).astype(int),size-1)
        if x0>x1 or y0>y1:continue
        x,y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1))
        a,b=pix[1]-pix[0],pix[2]-pix[0];det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<.0001:continue
        dx=x-pix[0,0];dy=y-pix[0,1];v=(dx*b[1]-dy*b[0])/det;u=(a[0]*dy-a[1]*dx)/det
        inside=(u>=0)&(v>=0)&(u+v<=1)
        if not inside.any():continue
        yy=y[inside];xx=x[inside]
        hit=cover[yy,xx]>0
        if hit.any():
            for k in np.flatnonzero(hit):bad.add(int(owner[yy[k],xx[k]]))
            bad.add(ti)
        cover[yy,xx]+=1;owner[yy,xx]=ti
    if not bad:return 0
    polys=sorted({int(mesh.loop_triangles[ti].polygon_index) for ti in bad})
    for k,pi in enumerate(polys):
        for li in mesh.polygons[pi].loop_indices:layer.data[li].uv=(uv[li][0]+2.+k*.05,uv[li][1]+2.)
    return len(polys)
def bake(obj,path,shader,size=1024,coords=None,split_overlap=False):
    mesh=obj.data
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    while mesh.uv_layers:mesh.uv_layers.remove(mesh.uv_layers[0])
    mesh.uv_layers.new(name='Paint');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.20,island_margin=.012);bpy.ops.object.mode_set(mode='OBJECT')
    if split_overlap and split_overlaps(mesh,size):
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True,margin=.012);bpy.ops.object.mode_set(mode='OBJECT')
    mesh.update();mesh.calc_loop_triangles()
    positions=np.array([list(v.co) for v in mesh.vertices]) if coords is None else coords
    uv=np.array([list(q.uv) for q in mesh.uv_layers.active.data])
    uv[:,1]=1-uv[:,1];uv=uv*size-.5
    result=np.zeros((size,size,3),np.uint8);mask=np.zeros((size,size),bool)
    # 将同色材料的采样合并，避免每个三角分别计算皮毛纹理。
    points=[];indices=[];where=[];mats=[]
    def flush():
        if not points:return
        ix=np.concatenate(where);pts=np.concatenate(points);ids=np.concatenate(indices);ms=np.concatenate(mats)
        color=np.clip(shader(pts,ids,ms),0,255).astype('uint8')
        result.reshape(-1,3)[ix]=color;mask.ravel()[ix]=True
        points.clear();indices.clear();where.clear();mats.clear()
    for tri in mesh.loop_triangles:
        pix=uv[list(tri.loops)]
        x0,y0=np.maximum(np.ceil(pix.min(0)).astype(int),0);x1,y1=np.minimum(np.floor(pix.max(0)).astype(int),size-1)
        if x0>x1 or y0>y1:continue
        x,y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1))
        a,b=pix[1]-pix[0],pix[2]-pix[0];det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<.0001:continue
        dx=x-pix[0,0];dy=y-pix[0,1];v=(dx*b[1]-dy*b[0])/det;u=(a[0]*dy-a[1]*dx)/det
        inside=(u>=0)&(v>=0)&(u+v<=1)
        if not inside.any():continue
        t=np.column_stack((1-u[inside]-v[inside],v[inside],u[inside]))
        vs=np.array(tri.vertices);points.append(t@positions[vs]);where.append(y[inside]*size+x[inside])
        # 调用方也可用顶点编号和重心坐标插值原画投影。
        indices.append(np.column_stack((np.broadcast_to(vs,(len(t),3)),t)))
        mats.append(np.full(len(t),tri.material_index))
        if len(points)>=250:flush()
    flush()
    near=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    Image.fromarray(result[near[0],near[1]]).save(path)
def smooth(v):
    t=np.clip(v,0,1);return t*t*(3-2*t)
def mix(a,b,t):
    return a+(b-a)*np.asarray(t).reshape(-1,1)
