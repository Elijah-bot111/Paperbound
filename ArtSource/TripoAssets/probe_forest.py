"""探查林带网格结构与植树点。"""
from pathlib import Path
import sys, math, random
import bpy, numpy as np
art=Path(__file__).resolve().parent
out=art/'HillTree'
sys.path.insert(0,str(art))
from hillside import ridge_height
from mill_lane import dry_site, ground

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    m=obj.data
    from mathutils import Matrix
    m.transform(obj.matrix_world.copy())
    m.calc_loop_triangles()
    v=np.array([list(p.co) for p in m.vertices])
    tris=np.array([list(t.vertices) for t in m.loop_triangles])
    uvl=m.uv_layers.active
    uv=np.array([[list(uvl.data[j].uv) for j in t.loops] for t in m.loop_triangles])
    mats=np.array([m.polygons[t.polygon_index].material_index for t in m.loop_triangles])
    return v,tris,uv,mats

for nm in ['SM_FieldOak','SM_FieldOakFar']:
    v,t,uv,mt=load(out/(nm+'.fbx'))
    print('WOOD',nm,'verts',len(v),'tris',len(t),'min',np.round(v.min(0),3),'max',np.round(v.max(0),3),flush=True)

for nm in ['SM_FieldForestNear','SM_FieldForestFar']:
    v,t,uv,mt=load(out/(nm+'.fbx'))
    first_one=int(np.argmax(mt==1)); rest=mt[first_one:]
    L=int(np.argmax(rest==0)) if (rest==0).any() else len(rest); W=first_one
    n=len(mt)//(W+L)
    ok=all((mt[i*(W+L):i*(W+L)+W]==0).all() and (mt[i*(W+L)+W:(i+1)*(W+L)]==1).all() for i in range(n))
    print('FOREST',nm,'tris',len(t),'W',W,'L',L,'trees',n,'exact',n*(W+L)==len(t),'pattern',ok,'min',np.round(v.min(0),2),'max',np.round(v.max(0),2),flush=True)

def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
FLOOR=-150.;TAPER=304.
def ridge_surface(x,y):
    z=ridge_height(x,y)-2
    if x<1850+TAPER:z=FLOOR+(z-FLOOR)*smooth((x-1850)/TAPER)
    return z
for batch,groups in [('Near',[(1470,-1320,7),(1820,-730,4),(1740,-364,3),(1890,850,5),(1540,1150,6)]),
                     ('Far',[(2470,-1750,12),(2830,-1130,9),(2530,-455,8),(2950,140,6),(2840,1060,13),(2380,1520,10),(3650,-885,10),(3740,925,11)])]:
    rng=random.Random(228 if batch=='Near' else 901);rows=[]
    for cx,cy,count in groups:
        for j in range(count):
            x=cx+rng.gauss(0,88);y=cy+rng.gauss(0,151);yaw=rng.uniform(0,math.tau)
            size=rng.uniform(1.35,2.55);x,y=dry_site(x,y,size*52+14) if x<2200 else (x,y)
            zo=ground(x,y) if x<1850 else ridge_height(x,y)
            zn=ground(x,y) if batch=='Near' else ridge_surface(x,y)
            lean=rng.uniform(-.055,.055);scale=np.array([size*rng.uniform(.91,1.10),size,size*rng.uniform(.93,1.08)])
            rows.append((x,y,zo,zn,size))
    print('SITES',batch,len(rows),flush=True)
    for r in rows: print('  %8.1f %8.1f  old %7.1f new %7.1f  d %6.1f  size %.2f'%(*r, r[3]-r[2]),flush=True)
