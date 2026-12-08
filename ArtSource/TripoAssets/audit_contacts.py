"""通过导出后的 FBX 三角面检查树根、椅脚、两岸桥台和门前铺石。长度单位为厘米。"""
from pathlib import Path
import bpy,numpy as np,math,sys,json
from mathutils.bvhtree import BVHTree
r=Path(__file__).resolve().parents[2];a=r/'ArtSource/TripoAssets';sys.path.insert(0,str(a));from mill_lane import tree_base,ground,oak_position,oak_scale
from mill_trees import groups
def take(path,scale=(1,1,1),origin=(0,0,0)):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.fbx_import(filepath=str(path))
    vs=[];fs=[]
    for o in bpy.context.selected_objects:
        if o.type!='MESH':continue
        start=len(vs);p=np.array([list(o.matrix_world@v.co) for v in o.data.vertices])*[100,-100,100]*scale+origin;vs.extend(p)
        fs.extend([tuple(start+i for i in poly.vertices) for poly in o.data.polygons])
    return np.array(vs),BVHTree.FromPolygons(vs,fs)
_,terrain=take(a/'SM_UnifiedMeadow.fbx')
def floor(x,y):
    hit=terrain.ray_cast((x,y,1500),(0,0,-1))[0];return hit.z if hit else -1500
sites=[('LaneOak',*oak_position[:2],oak_scale,0,oak_position[2])]
f,c=groups()
for i,(x,y,h,t) in enumerate(f):sites.append(('FarOak%d'%i,x,y,(h*(.86+.11*t),h*1.03,h),i*71,tree_base(x,y,h)))
for i,(x,y,h) in enumerate(c):sites.append(('Copse%d'%i,x,y,(h*.95,h,h*.92),i*137,tree_base(x,y,h)))
trunks=[take(a/('HillTree/SM_Field'+s+'.fbx'))[0] for s in ('Oak','OakFar')]
tree_results=[]
for idx,(name,x,y,scale,rot,z) in enumerate(sites):
    vs=trunks[bool(idx)];root=vs[vs[:,2]<vs[:,2].min()+4.0]*scale
    c0,s0=math.cos(math.radians(rot)),math.sin(math.radians(rot))
    gaps=[float(z+h-floor(x+c0*u-s0*v,y+s0*u+c0*v)) for u,v,h in root]
    tree_results.append((name,len(gaps),max(gaps),min(gaps)))
from resting_seat_sites import resting_seats,feet,world_xy
from mill_lane import grass_clearance,creek_profile
benches=[]
for name,(cx,cy,yaw) in resting_seats.items():
    _,seat_mesh=take(r/'ArtSource/Mill/Provisions'/('SM_'+name+'.fbx'))
    for x,y in feet:
        ground_gaps=[]
        for dx in (-2.9,0,2.9):
            for dy in (-2.9,0,2.9):
                hit=seat_mesh.ray_cast((x+dx,y+dy,-120),(0,0,1))[0]
                assert hit is not None,(name,x,y,dx,dy)
                ground_gaps.append(float(hit.z+ground(cx,cy)-floor(*world_xy(name,x+dx,y+dy))))
        benches.append(dict(seat=name,foot_xy=world_xy(name,x,y),samples=len(ground_gaps),gap_max_cm=max(ground_gaps),gap_min_cm=min(ground_gaps)))
        assert max(ground_gaps)<.15 and min(ground_gaps)>-.85,benches[-1]
    for dx in (-22,0,25):
        for dy in (-62,0,62):
            px,py=world_xy(name,dx,dy);creek,width,_=creek_profile(px)
            assert grass_clearance(px,py)>14 and abs(py-creek)>width+30,(name,px,py)
assert len(benches)==8
# 使用原始 Tripo 石脚和真实地形的三角面测接触；拱口按净空单独核对。
from bridge_layout import center as origin, scale, model_name
vertices,bridge=take(a/'Bridge'/(model_name+'.fbx'),(scale,)*3,origin)
seats=[]
for sign in (-1,1):
    base=vertices[((vertices[:,1]-origin[1])*sign>0)&(vertices[:,2]<origin[2]+4)]
    gap=[float(z-floor(x,y)) for x,y,z in base]
    seats.append(dict(side=sign,samples=len(gap),p95=float(np.percentile(gap,95)),maximum=max(gap),open_gaps=sum(t>2. for t in gap)))
apex=bridge.ray_cast((origin[0],origin[1],-140.),(0,0,1))[0]
from mill_lane import creek_profile
clearance=apex.z-creek_profile(origin[0])[2]
report=dict(trees=tree_results,bench_legs=benches,bridge_bearings=seats,water_to_soffit_cm=clearance)
(r/'Saved/TripoChecks/ModelContactReview.json').write_text(json.dumps(report,indent=2),encoding='utf8')
assert clearance>70., clearance
assert all(not s['open_gaps'] for s in seats), seats
print('CONTACT_REVIEW',len(tree_results),max(t[2] for t in tree_results),benches,seats)
