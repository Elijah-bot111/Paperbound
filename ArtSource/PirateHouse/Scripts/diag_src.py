import bpy, sys, math
from pathlib import Path
from mathutils import Vector
args = sys.argv[sys.argv.index("--")+1:]
fbx, outdir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
print("SRC_OBJECTS", [(o.name, len(o.data.vertices), len(o.data.polygons)) for o in objs], flush=True)
for o in objs:
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    print("SRC_BBOX", o.name, tuple(round(min(c[i] for c in co), 3) for i in range(3)), tuple(round(max(c[i] for c in co), 3) for i in range(3)), flush=True)
mat = bpy.data.materials.new("clay"); mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF"); bsdf.inputs["Base Color"].default_value = (0.8, 0.78, 0.74, 1); bsdf.inputs["Roughness"].default_value = 0.85
for o in objs:
    o.data.materials.clear(); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
allco = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
lo = Vector((min(c.x for c in allco), min(c.y for c in allco), min(c.z for c in allco)))
hi = Vector((max(c.x for c in allco), max(c.y for c in allco), max(c.z for c in allco)))
ctr = (lo + hi) / 2; size = hi - lo
print("SRC_ALL", tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi), flush=True)
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.0; sun.angle = 0.4
so = bpy.data.objects.new("sun", sun); bpy.context.collection.objects.link(so)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.9, 0.88, 0.86, 1); bg.inputs[1].default_value = 1.0
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"
co_ = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 40; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 900
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"
span = max(size.x, size.y, size.z) * 1.12
cam.ortho_scale = span
for name, dv in (("side", Vector((0, 1, 0))), ("front", Vector((-1, 0, 0))), ("q34", Vector((-0.75, 0.62, -0.15)))):
    d = dv.normalized()
    co_.location = ctr - d * 6.0
    co_.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    so.rotation_euler = (d + Vector((0, 0, -0.6))).normalized().to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(Path(outdir) / ("src_" + name + ".png"))
    bpy.ops.render.render(write_still=True)
print("SRC_DONE", flush=True)
