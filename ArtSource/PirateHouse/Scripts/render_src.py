import bpy,math
from pathlib import Path
from mathutils import Vector
P=Path(r"D:/Epic/Codex-IndependentGames-20261204/Paperbound")
OUT=Path(r"C:/Users/13083/.minimax/sessions/mvs_7626004a8c3a4bafb96cf7c50b71a9c2/workspace/hound")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(P/'ArtSource/Mill/DonkeySource.fbx'))
obj=next(o for o in bpy.context.selected_objects if o.type=='MESH');obj.parent=None
mat=bpy.data.materials.new("g");mat.use_nodes=True
mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(0.6,0.6,0.6,1)
obj.data.materials.clear();obj.data.materials.append(mat)
for pl in obj.data.polygons:pl.use_smooth=True
bpy.context.view_layer.update()
co=[obj.matrix_world@v.co for v in obj.data.vertices]
lo=Vector((min(c.x for c in co),min(c.y for c in co),min(c.z for c in co)))
hi=Vector((max(c.x for c in co),max(c.y for c in co),max(c.z for c in co)))
ctr=(lo+hi)/2;size=hi-lo
print("SRC_BBOX lo",tuple(round(v,3) for v in lo),"hi",tuple(round(v,3) for v in hi),flush=True)
sun=bpy.data.lights.new("sun","SUN");sun.energy=3.2;sun.angle=math.radians(12)
so=bpy.data.objects.new("sun",sun);bpy.context.collection.objects.link(so);so.rotation_euler=(math.radians(52),0,math.radians(38))
w=bpy.data.worlds.new("w");bpy.context.scene.world=w;w.use_nodes=True
bg=w.node_tree.nodes.get("Background");bg.inputs[0].default_value=(0.82,0.80,0.78,1);bg.inputs[1].default_value=0.9
cam=bpy.data.cameras.new("cam");cam.type="ORTHO";co_=bpy.data.objects.new("cam",cam)
bpy.context.collection.objects.link(co_);bpy.context.scene.camera=co_
sc=bpy.context.scene;sc.render.engine="CYCLES";sc.cycles.samples=40;sc.cycles.use_denoising=False
sc.render.resolution_x=1000;sc.render.resolution_y=760;sc.render.image_settings.file_format="PNG"
sc.view_settings.view_transform="Standard"
for name,d in (("src_q34b",Vector((-0.72,-0.62,0.42)).normalized()),("src_front",Vector((1,0,0))),("src_side",Vector((0,-1,0)))):
    co_.location=ctr-d*6.0
    co_.rotation_euler=d.to_track_quat("-Z","Y").to_euler()
    cam.ortho_scale=max(size.x,size.y,size.z)*1.18
    sc.render.filepath=str(OUT/f"{name}.png");bpy.ops.render.render(write_still=True)
print("SRC_RENDER_DONE",flush=True)
