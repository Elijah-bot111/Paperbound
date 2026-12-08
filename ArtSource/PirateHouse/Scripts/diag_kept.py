import bpy, sys, bmesh, math
from pathlib import Path
from mathutils import Vector
args = sys.argv[sys.argv.index("--")+1:]
fbx, outdir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
src = next(o for o in bpy.context.selected_objects if o.type == "MESH")
bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00003)
# 与 donkey() 完全相同的删除
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -.25 or v.co.z < .51], context='VERTS')
todo = set(bm.verts); parts = []
while todo:
    v = todo.pop(); g = {v}; q = [v]
    while q:
        v = q.pop()
        for e in v.link_edges:
            n = e.other_vert(v)
            if n in todo: todo.remove(n); q.append(n); g.add(n)
    parts.append(g)
print("KEPT_PARTS", len(parts), flush=True)
for i, g in enumerate(sorted(parts, key=len, reverse=True)):
    xs = [v.co.x for v in g]; ys = [v.co.y for v in g]; zs = [v.co.z for v in g]
    print("  kept %2d n=%5d raw x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]  cm x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (
        i, len(g), min(xs), max(xs), min(ys), max(ys), min(zs), max(zs),
        (min(xs)+.265)*267, (max(xs)+.265)*267, (min(ys)+.406)*267, (max(ys)+.406)*267, (min(zs)-.526)*267, (max(zs)-.526)*267), flush=True)
# 用同样的换算重建网格（不做细分）
look = {}; coords = []; faces = []
for i, g in enumerate(sorted(parts, key=len, reverse=True)):
    for v in g: look[v] = len(coords); coords.append(((v.co.x+.265)*267/100.0, (v.co.y+.406)*267/100.0, (v.co.z-.526)*267/100.0))
for f in bm.faces:
    if all(v in look for v in f.verts): faces.append([look[v] for v in f.verts])
me = bpy.data.meshes.new("kept"); me.from_pydata(coords, [], faces); me.update()
o = bpy.data.objects.new("kept", me); bpy.context.collection.objects.link(o)
mat = bpy.data.materials.new("clay"); mat.use_nodes = True
b = mat.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value = (0.8, 0.78, 0.74, 1); b.inputs["Roughness"].default_value = 0.85
me.materials.append(mat)
for p in me.polygons: p.use_smooth = True
bm.free()
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.0; sun.angle = 0.4
so = bpy.data.objects.new("sun", sun); bpy.context.collection.objects.link(so)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.9, 0.88, 0.86, 1); bg.inputs[1].default_value = 1.0
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"
co_ = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 40; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 760
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"
ctr = Vector((0.36, 0.0, 0.64)); cam.ortho_scale = 0.78
for name, dv in (("side", Vector((0, 1, 0))), ("q34", Vector((-0.78, 0.60, -0.08))), ("front", Vector((-1, 0.0, -0.05)))):
    d = dv.normalized()
    co_.location = ctr - d * 6.0
    co_.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    so.rotation_euler = (d + Vector((0, 0, -0.6))).normalized().to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(Path(outdir) / ("kept_" + name + ".png"))
    bpy.ops.render.render(write_still=True)
print("KEPT_DONE", flush=True)
