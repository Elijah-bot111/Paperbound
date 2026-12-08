import bpy, sys, os, json
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src = argv[0]
outdir = argv[1]
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print('OBJECT_COUNT %d' % len(bpy.data.objects))
for ob in bpy.data.objects:
    line = 'OBJ %s type=%s loc=%s rot=%s scale=%s' % (
        ob.name, ob.type,
        [round(v, 3) for v in ob.matrix_world.translation],
        [round(v, 3) for v in ob.matrix_world.to_euler()],
        [round(v, 3) for v in ob.matrix_world.to_scale()])
    if ob.type == 'MESH':
        me = ob.data
        line += ' verts=%d polys=%d tris=%d mats=%d uv=%d' % (
            len(me.vertices), len(me.polygons),
            sum(len(p.vertices) - 2 for p in me.polygons),
            len(me.materials), len(me.uv_layers))
    print(line)
for m in bpy.data.materials:
    print('MAT %s' % m.name)
for img in bpy.data.images:
    print('IMG %s %dx%d' % (img.name, img.size[0], img.size[1]))

bpy.context.view_layer.update()
allco = []
for ob in meshes:
    me = ob.data
    n = len(me.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', arr)
    arr = arr.reshape(n, 3)
    mw = np.array(ob.matrix_world, dtype=np.float64)
    arr = arr @ mw[:3, :3].T + mw[:3, 3]
    allco.append(arr)
co = np.concatenate(allco)
print('TOTAL_VERTS %d' % len(co))
lo = co.min(axis=0); hi = co.max(axis=0)
print('BOUNDS lo=%s hi=%s size=%s' % ([round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi], [round(float(v), 3) for v in (hi - lo)]))
zmin = float(co[:, 2].min())
print('ZMIN %.4f' % zmin)
band = 0.05
z = co[:, 2] - zmin
for i in range(0, 26):
    lb = i * band; hb = lb + band
    m = (z >= lb) & (z < hb)
    if m.sum() == 0:
        print('BAND %.2f-%.2f empty' % (lb, hb))
        continue
    sub = co[m]
    print('BAND %.2f-%.2f n=%d x=[%.3f,%.3f] y=[%.3f,%.3f]' % (lb, hb, int(m.sum()),
          float(sub[:, 0].min()), float(sub[:, 0].max()), float(sub[:, 1].min()), float(sub[:, 1].max())))

centre = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
size = float(max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]))

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = 800
scene.render.resolution_y = 800
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.62, 0.66, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.2
cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data)
scene.collection.objects.link(cam)
cam_data.type = 'ORTHO'; cam_data.ortho_scale = size * 1.25
scene.camera = cam

views = [
    ('negY', Vector((0, -1, 0.15))),
    ('posY', Vector((0, 1, 0.15))),
    ('negX', Vector((-1, 0, 0.15))),
    ('posX', Vector((1, 0, 0.15))),
    ('quarter_front', Vector((-0.7, -0.7, 0.45))),
    ('quarter_back', Vector((0.7, 0.7, 0.45))),
]
for label, direction in views:
    d = direction.normalized()
    cam.location = centre + d * size * 3
    cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(outdir, 'house_glb_%s.png' % label)
    bpy.ops.render.render(write_still=True)
    print('RENDER %s' % scene.render.filepath)

cam.location = centre + Vector((0, 0, size * 3))
cam.rotation_euler = (0, 0, 0)
scene.render.filepath = os.path.join(outdir, 'house_glb_top.png')
bpy.ops.render.render(write_still=True)
print('RENDER %s' % scene.render.filepath)
print('INSPECT_DONE')
