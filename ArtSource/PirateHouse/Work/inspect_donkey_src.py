import bpy,bmesh,sys
from pathlib import Path
from mathutils import Vector
root=Path('D:/Epic/Codex-IndependentGames-20261204/Paperbound')
out=root/'Saved/MCode/Crop'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'ArtSource/Mill/DonkeySource.fbx'))
for o in list(bpy.context.scene.objects):
    if o.type!='MESH':continue
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.transform(bm,verts=list(bm.verts),matrix=o.matrix_world)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
    for v in bm.verts:
        v.co=Vector(((v.co.x+.265)*267,(v.co.y+.406)*267,(v.co.z-.526)*267))
    bm.to_mesh(o.data);bm.free()
    o.data.update()
    print('SRC',o.name,'verts',len(o.data.vertices),'polys',len(o.data.polygons),flush=True)
    me=o.data
    seen=set();comps=[]
    for v in me.vertices:
        if v.index in seen:continue
        g=[];st=[v.index];seen.add(v.index)
        while st:
            i=st.pop();g.append(i)
            for e in me.edges:
                a,b=e.vertices
                if a==i and b not in seen:seen.add(b);st.append(b)
                elif b==i and a not in seen:seen.add(a);st.append(a)
        lo=[min(me.vertices[j].co[k] for j in g) for k in range(3)]
        hi=[max(me.vertices[j].co[k] for j in g) for k in range(3)]
        comps.append((len(g),[round(t,1) for t in lo],[round(t,1) for t in hi]))
    comps.sort(reverse=True)
    for n,lo,hi in comps[:14]:
        print('COMP n=%d lo=%s hi=%s'%(n,lo,hi),flush=True)
scn=bpy.context.scene
scn.render.engine='BLENDER_WORKBENCH'
scn.display.shading.light='STUDIO'
scn.display.shading.color_type='SINGLE'
scn.display.shading.single_color=(0.78,0.74,0.70)
scn.render.resolution_x=1100;scn.render.resolution_y=620
scn.render.image_settings.file_format='PNG'
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);scn.collection.objects.link(co);scn.camera=co
cam.lens=60
def shoot(name,loc,target):
    co.location=Vector(loc)
    d=Vector(target)-Vector(loc)
    co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('SHOT',name,flush=True)
shoot('donkey_src_side',(0,-330,62),(0,0,58))
shoot('donkey_src_34',(215,-185,95),(12,0,58))
shoot('donkey_src_neck',(120,-95,96),(34,0,76))
