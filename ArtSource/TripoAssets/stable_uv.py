"""以保留原始 UV 的模型导出窗框、门铰链和石桥近景。"""
from pathlib import Path
import bpy,math,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent;work=root.parent.parent/'Saved/TripoChecks'
for key in ('Gatehouse','GateLeaf','Bridge'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(work/(key+'_game.glb')))
    o=next(o for o in bpy.context.scene.objects if o.type=='MESH');m=o.data
    transform=o.matrix_world.copy();o.parent=None;m.transform(transform);o.matrix_world=Matrix.Identity(4)
    if key=='GateLeaf':m.transform(Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(Vector((-.048,.36,0))))
    if key=='Bridge':
        m.calc_loop_triangles();tree=BVHTree.FromPolygons([v.co for v in m.vertices],[list(f.vertices) for f in m.loop_triangles],all_triangles=True)
        along=np.linspace(-.497,.497,121);height=[]
        for y in along:
            hits=[tree.ray_cast(Vector((x,y,1)),Vector((0,0,-1)))[0] for x in np.linspace(-.115,.115,9)]
            hits=[h.z for h in hits if h is not None];height.append(np.median(hits) if hits else np.nan)
        valid=np.isfinite(height);height=np.interp(along,along[valid],np.array(height)[valid])
        height=np.convolve(np.pad(height,2,mode='edge'),[.1,.2,.4,.2,.1],mode='valid')
        delta=(56*np.maximum(0,np.cos(np.pi*along))+.5+((610-385)/800)**2*28*(np.sin((-514.177-300*along)/320)-np.sin(-514.177/320)))/178-height
        for v in m.vertices:v.co.z+=float(np.interp(v.co.y,along,delta))
    o.name='SM_'+key+'Close';o.select_set(True);bpy.context.view_layer.objects.active=o
    for ob in list(bpy.context.scene.objects):
        if ob.type=='EMPTY':bpy.data.objects.remove(ob,do_unlink=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/key/(o.name+'.blend')),compress=True)
    bpy.ops.export_scene.fbx(filepath=str(root/key/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',add_leaf_bones=False,path_mode='STRIP')
    print('UV_STABLE',key,len(m.polygons),flush=True)
