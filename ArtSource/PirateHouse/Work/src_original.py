import bpy,bmesh
from pathlib import Path
from mathutils import Vector
from math import radians
root=Path('D:/Epic/Codex-IndependentGames-20261204/Paperbound')
out=root/'Saved/MCode/Crop'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'ArtSource/Mill/DonkeySource.fbx'))
src=next(o for o in bpy.context.selected_objects if o.type=='MESH')
print('IMAGES',[(i.name,i.filepath,tuple(i.size)) for i in bpy.data.images],flush=True)
for m in src.data.materials:
    if not m:continue
    print('MAT',m.name,flush=True)
    if m.use_nodes:
        for n in m.node_tree.nodes:
            extra=''
            if n.type=='TEX_IMAGE' and n.image:extra=' img=%s %s'%(n.image.name,n.image.filepath)
            print('NODE',n.type,extra,flush=True)
bm=bmesh.new();bm.from_mesh(src.data);bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00003)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>-.25 or v.co.z<.51],context='VERTS')
for v in bm.verts:
    v.co=Vector(((v.co.x+.265)*267,(v.co.y+.406)*267,(v.co.z-.526)*267))
bm.to_mesh(src.data);bm.free();src.data.update()
scn=bpy.context.scene
scn.render.engine='BLENDER_EEVEE'
scn.render.resolution_x=1200;scn.render.resolution_y=700
scn.render.image_settings.file_format='PNG'
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.35,0.33,0.32,1)
w.node_tree.nodes['Background'].inputs[1].default_value=1.0
sun=bpy.data.lights.new('s','SUN');so=bpy.data.objects.new('s',sun);scn.collection.objects.link(so)
so.rotation_euler=(radians(50),radians(10),radians(-30));sun.energy=3.0
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);scn.collection.objects.link(co);scn.camera=co
cam.type='ORTHO'
def shoot(name,scale,loc,rot):
    cam.ortho_scale=scale;co.location=Vector(loc);co.rotation_euler=rot
    scn.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('SHOT',name,flush=True)
shoot('src_orig_side',170,(4,-400,62),(radians(90),0,0))
shoot('src_orig_neck',80,(32,-400,76),(radians(90),0,0))
shoot('src_orig_34',170,(4,-400,62),(radians(72),0,radians(35)))
