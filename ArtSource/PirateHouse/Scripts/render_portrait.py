import bpy, sys, numpy as np
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
fbx, texp, outp = args[0], args[1], args[2]
cx, cy, cz = float(args[3]), float(args[4]), float(args[5])
frame = float(args[6])
dx, dy, dz = float(args[7]), float(args[8]), float(args[9])
res = int(args[10]) if len(args) > 10 else 900
paper = int(args[11]) if len(args) > 11 else 14

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
if len(meshes) > 1:
    bpy.context.view_layer.objects.active = meshes[0]
    for o in meshes: o.select_set(True)
    bpy.ops.object.join()
obj = meshes[0]
mw = obj.matrix_world.copy(); obj.parent = None; obj.matrix_world = mw
mat = bpy.data.materials.new("m"); mat.use_nodes = True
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
print("BBOX lo", tuple(round(v, 3) for v in lo), "hi", tuple(round(v, 3) for v in hi), "verts", len(co), "polys", len(obj.data.polygons), flush=True)
if frame <= 0:
    print("PROBE_DONE", flush=True); sys.exit(0)

d = Vector((dx, dy, dz)).normalized()
ctr = Vector((cx, cy, cz))
LENS = 85.0
dist = frame * LENS / 36.0

key = bpy.data.lights.new("key", "SUN"); key.energy = 3.0; key.angle = 0.35
ko = bpy.data.objects.new("key", key); bpy.context.collection.objects.link(ko)
ko.rotation_euler = (d + Vector((0, 0, -0.62))).normalized().to_track_quat("-Z", "Y").to_euler()
fill = bpy.data.lights.new("fill", "SUN"); fill.energy = 0.9; fill.angle = 0.6
fo = bpy.data.objects.new("fill", fill); bpy.context.collection.objects.link(fo)
fo.rotation_euler = (d + Vector((0.9, -0.9, -0.15))).normalized().to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.95, 0.90, 0.82, 1); bg.inputs[1].default_value = 1.0

cam = bpy.data.cameras.new("cam"); cam.type = "PERSP"; cam.lens = LENS; cam.sensor_width = 36
co_ = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
co_.location = ctr - d * dist
co_.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.render.resolution_x = res; sc.render.resolution_y = res
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
raw = str(Path(outp).with_name(Path(outp).stem + "_raw.png"))
sc.render.filepath = raw
bpy.ops.render.render(write_still=True)

# ---- 纸片立牌：白色纸边 + 柔和投影，直接烘进贴图 ----
img = bpy.data.images.load(raw)
Wd, Hd = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(Hd, Wd, 4)
a = px[..., 3]

def dilate_disk(m, r):
    p = np.pad(m, r, mode="constant")
    out = p.copy()
    for oy in range(-r, r + 1):
        for ox in range(-r, r + 1):
            if ox * ox + oy * oy <= r * r:
                out = np.maximum(out, np.roll(np.roll(p, oy, 0), ox, 1))
    return out[r:-r, r:-r]

def box(m, k, axis):
    r = k // 2
    pad = [(0, 0)] * m.ndim; pad[axis] = (r, r)
    p = np.pad(m, pad, mode="edge")
    c = np.cumsum(p, axis=axis)
    z = np.zeros_like(np.take(c, [0], axis=axis))
    c0 = np.concatenate([z, c], axis=axis)
    n = m.shape[axis]
    hi_ = np.take(c0, range(k, k + n), axis=axis)
    lo_ = np.take(c0, range(0, n), axis=axis)
    return (hi_ - lo_) / k

def blur(m, k, iters=2):
    for _ in range(iters):
        m = box(box(m, k, 0), k, 1)
    return m

def comp(b_rgb, b_a, t_rgb, t_a):
    oa = t_a + b_a * (1 - t_a)
    num = t_rgb * t_a[..., None] + b_rgb * (b_a * (1 - t_a))[..., None]
    rgb = np.where(oa[..., None] > 1e-6, num / np.maximum(oa, 1e-6)[..., None], 0)
    return rgb, oa

sil = dilate_disk(a, paper)
shadow = blur(dilate_disk(a, paper + 12), 25, 2)
shadow = np.roll(np.pad(shadow, 16, mode="constant"), -16, 0)[16:-16, 16:-16]
rgb, al = comp(np.zeros((Hd, Wd, 3), np.float32), shadow * 0.42,
               np.broadcast_to(np.array([0.965, 0.935, 0.875], np.float32), (Hd, Wd, 3)).copy(), sil)
rgb, al = comp(rgb, al, px[..., :3], a)

ys, xs = np.where(al > 0.02)
y0, y1, x0, x1 = max(ys.min() - 4, 0), min(ys.max() + 5, Hd), max(xs.min() - 4, 0), min(xs.max() + 5, Wd)
rgb = rgb[y0:y1, x0:x1]; al = al[y0:y1, x0:x1]
out = np.concatenate([rgb, al[..., None]], axis=-1).astype(np.float32)
im2 = bpy.data.images.new("standee", out.shape[1], out.shape[0], alpha=True)
im2.pixels.foreach_set(out.ravel())
im2.filepath_raw = outp; im2.file_format = "PNG"; im2.save()
print("PORTRAIT_DONE", outp, out.shape[1], "x", out.shape[0], flush=True)
