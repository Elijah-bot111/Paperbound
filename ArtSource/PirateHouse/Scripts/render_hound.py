import bpy, math, sys
from pathlib import Path
from mathutils import Vector
P = Path(r"D:/Epic/Codex-IndependentGames-20261204/Paperbound")
SRC = P/"ArtSource/TripoAssets/Musicians"
OUT = P/"Saved/Review/Hound"
OUT.mkdir(parents=True, exist_ok=True)
fbx = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else str(SRC/"SM_LaneHound.fbx")
texp = sys.argv[sys.argv.index("--")+2] if "--" in sys.argv and len(sys.argv)>sys.argv.index("--")+2 else str(SRC/"T_LaneHound.png")
tag = sys.argv[sys.argv.index("--")+3] if "--" in sys.argv and len(sys.argv)>sys.argv.index("--")+3 else "cur"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
obj = next(o for o in bpy.context.selected_objects if o.type=="MESH")
obj.parent = None
mat = bpy.data.materials.new("hound"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(texp)
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.9
obj.data.materials.clear(); obj.data.materials.append(mat)
for pl in obj.data.polygons: pl.use_smooth = True
bpy.context.view_layer.update()
co = [obj.matrix_world @ v.co for v in obj.data.vertices]
lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
ctr = (lo+hi)/2; size = hi-lo
print("BBOX lo", tuple(round(v,3) for v in lo), "hi", tuple(round(v,3) for v in hi), "verts", len(co), "polys", len(obj.data.polygons), flush=True)
# 灯光
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(12)
so = bpy.data.objects.new("sun", sun); bpy.context.collection.objects.link(so)
so.rotation_euler = (math.radians(52), 0, math.radians(38))
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.82, 0.80, 0.78, 1); bg.inputs[1].default_value = 0.9
# 相机
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"
co_ = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 40; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 760; sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
views = {
  "side":  (Vector((0,-1,0)), 0),
  "front": (Vector((1,0,0)), 0),
  "q34":   (Vector((0.80,-0.60,0.36)).normalized(), 0),
  "q34b":  (Vector((-0.72,-0.62,0.42)).normalized(), 0),
  "top":   (Vector((0,0,1)), 1),
}
for name,(d,up) in views.items():
  d = d.normalized()
  co_.location = ctr + d*6.0 if up else ctr - d*6.0
  if up:
    co_.rotation_euler = (0, 0, math.radians(-90))
    cam.ortho_scale = max(size.x, size.y)*1.18
  else:
    q = d.to_track_quat("-Z", "Y")
    co_.rotation_euler = q.to_euler()
    span = max(size.x, size.y, size.z)*1.18
    cam.ortho_scale = span
  sc.render.filepath = str(OUT/f"{tag}_{name}.png")
  bpy.ops.render.render(write_still=True)
print("RENDER_DONE", tag, flush=True)