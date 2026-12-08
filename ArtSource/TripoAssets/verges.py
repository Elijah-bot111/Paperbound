"""旧路旁的植物避开新路面，溪岸卵石和草根跟随新坡高。"""
from pathlib import Path
import sys,math,bpy,bmesh,numpy as np
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root))
sys.path.insert(0,str(root.parent.parent/'Saved/MillWork/lib'))
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from mill_lane import ground,main,bridge,house,creek_profile,grass_clearance,building_margin
lines=[]
for line in (main,bridge,house):
    p=np.array(line);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    v=PchipInterpolator(t,p)(np.linspace(0,t[-1],round(t[-1]/3)));lines.append((cKDTree(v[:,:2]),v[:,2]))
for name in ('WaysideFlowers',):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=str(root.parent/'Mill/Meshes'/(name+'.fbx')))
    o=next(o for o in bpy.context.scene.objects if o.type=='MESH');m=o.data
    bm=bmesh.new();bm.from_mesh(m);remaining=set(bm.verts);groups=[]
    while remaining:
        todo=[remaining.pop()];part=set(todo)
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in remaining:remaining.remove(v);part.add(v);todo.append(v)
        groups.append(part)
    centroids=np.array([np.mean([(v.co.x*100,-v.co.y*100) for v in g],axis=0) for g in groups])
    clearance=np.full(len(groups),1e6)
    for tree,width in lines:
        d,i=tree.query(centroids);clearance=np.minimum(clearance,d-width[i])
    discard=[]
    for (x,y),g,clear in zip(centroids,groups,clearance):
        radius=max(math.hypot(v.co.x*100-x,-v.co.y*100-y) for v in g)
        old_y=y
        cy,ww,_=creek_profile(x)
        if building_margin(x,y)<radius+3 or clear<0 or abs(y-cy)<ww*1.12+radius+4:
            discard.extend(g);continue
        creek=-555+.055*x+31*math.sin(x/210)
        old=-23*(1-max(0,min(1,(abs(old_y-creek)-32)/28)))+max(0,min(1,(x-385)/800))**2*(170+28*math.sin(old_y/320))+max(0,(abs(old_y)-680)/100)*10
        shift=(ground(x,y)-old)/100
        for v in g:
            v.co.y-=(y-old_y)/100
            v.co.z+=shift
    if discard:bmesh.ops.delete(bm,geom=discard,context='VERTS')
    bm.to_mesh(m);bm.free();m.update();o.name='SM_Lane'+name
    bpy.ops.export_scene.fbx(filepath=str(root/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False)
