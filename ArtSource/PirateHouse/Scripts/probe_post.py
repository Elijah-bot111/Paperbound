import bpy, sys, os, math
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
blendpath = argv[0]
outdir = argv[1]
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blendpath)
scene = bpy.context.scene
house = bpy.data.objects['House']
me = house.data
nv = len(me.vertices)
co = np.empty(nv * 3, dtype=np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(nv, 3).astype(np.float64)
nf = len(me.polygons)
ls = np.empty(nf, dtype=np.int32); me.polygons.foreach_get('loop_start', ls)
lt = np.empty(nf, dtype=np.int32); me.polygons.foreach_get('loop_total', lt)
assert (lt == 3).all()
assert np.array_equal(ls, np.arange(nf, dtype=np.int32) * 3)
loop_v = np.empty(nf * 3, dtype=np.int32); me.loops.foreach_get('vertex_index', loop_v)
tri = loop_v.reshape(nf, 3).astype(np.int64)
cent = co[tri].mean(axis=1)
print('HOUSE faces=%d' % nf)

m = (cent[:, 0] < -0.19) & (cent[:, 2] < 0.26)
print('PROTRUDING faces (x<-0.19, z<0.26) = %d' % int(m.sum()))
h, e = np.histogram(cent[m, 1], bins=np.arange(-0.50, 0.52, 0.02))
for i in range(len(h)):
    if h[i] > 0:
        print('   y[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))
h, e = np.histogram(cent[m, 2], bins=np.arange(0.0, 0.28, 0.02))
for i in range(len(h)):
    if h[i] > 0:
        print('   z[%.2f,%.2f) %d' % (e[i], e[i + 1], h[i]))
if m.sum():
    print('   bbox=%s' % [round(float(v), 4) for v in list(cent[m].min(0)) + list(cent[m].max(0))])

scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = 900
scene.render.resolution_y = 900
world = scene.world
nt = world.node_tree
bg = nt.nodes.get('Background')
bg.inputs[0].default_value = (0.62, 0.62, 0.66, 1)
bg.inputs[1].default_value = 1.2
cam_data = bpy.data.cameras.new('C2'); cam = bpy.data.objects.new('C2', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = 'ORTHO'
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.hide_render = (o.name != 'House')

def shot(tag, centre, size, d):
    cam_data.ortho_scale = size
    d = Vector(d).normalized()
    c = Vector(centre)
    cam.location = c + d * 3.0
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(outdir, '%s.png' % tag)
    bpy.ops.render.render(write_still=True)
    print('RENDER ' + scene.render.filepath)

shot('probe_backposY', (-0.17, 0.33, 0.12), 0.34, (-1, 0, 0.05))
shot('probe_backnegY', (-0.17, -0.33, 0.12), 0.34, (-1, 0, 0.05))
print('PROBE_POST_DONE')