import bpy, sys, math, numpy as np
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index("--")+1:]
fbx, texp, outdir = args[0], args[1], args[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
obj = next(o for o in bpy.context.selected_objects if o.type == "MESH")
mw = obj.matrix_world.copy(); obj.parent = None; obj.matrix_world = mw
bpy.context.view_layer.update()
co = np.array([(obj.matrix_world @ v.co)[:] for v in obj.data.vertices], dtype=np.float64)
print("BBOX", np.round(co.min(0),3), np.round(co.max(0),3), "verts", len(co), flush=True)

c = np.array([0.30, -0.01, 0.63]); axis = np.array([0.86, 0.0, 0.5]); axis /= np.linalg.norm(axis)
d = co - c
s = d @ axis
rad = np.linalg.norm(d - np.outer(s, axis), axis=1)
m = (np.abs(s) < 0.32) & (rad < 0.26)
print("AXIS_PROFILE  s(cm)  n  r_mean  r_p90  r_max", flush=True)
bins = np.arange(-0.22, 0.26, 0.01)
for i in range(len(bins) - 1):
    sel = m & (s >= bins[i]) & (s < bins[i + 1])
    if sel.sum() == 0: continue
    print("  %6.1f  %4d  %5.2f  %5.2f  %5.2f" % ((bins[i] + bins[i + 1]) / 2 * 100, sel.sum(),
          rad[sel].mean() * 100, np.percentile(rad[sel], 90) * 100, rad[sel].max() * 100), flush=True)

mat = bpy.data.materials.new("m"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(texp)
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.9
obj.data.materials.clear(); obj.data.materials.append(mat)
for pl in obj.data.polygons: pl.use_smooth = True

sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = 0.35
so = bpy.data.objects.new("sun", sun); bpy.context.collection.objects.link(so)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.9, 0.88, 0.85, 1); bg.inputs[1].default_value = 1.0

cam = bpy.data.cameras.new("cam"); cam.type = "PERSP"; cam.lens = 85; cam.sensor_width = 36
co_ = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = False
sc.render.film_transparent = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 760
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"

ctr = Vector((0.40, 0.0, 0.62)); frame = 0.56; dist = frame * 85.0 / 36.0
for name, dv in (("side", Vector((0, 1, 0))), ("q34", Vector((-0.78, 0.60, -0.08))), ("front", Vector((-1, 0.0, -0.05)))):
    dd = dv.normalized()
    co_.location = ctr - dd * dist
    co_.rotation_euler = dd.to_track_quat("-Z", "Y").to_euler()
    so.rotation_euler = (dd + Vector((0, 0, -0.6))).normalized().to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(Path(outdir) / ("neck_" + name + ".png"))
    bpy.ops.render.render(write_still=True)
print("NECK_DONE", flush=True)
