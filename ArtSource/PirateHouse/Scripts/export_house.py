import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
blendpath = argv[0]
outdir = argv[1]
revdir = argv[2]
SCALE = 8.0
os.makedirs(outdir, exist_ok=True)
os.makedirs(revdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blendpath)
scene = bpy.context.scene

targets = [('House', 250000), ('Porch', 40000), ('DoorL', 10000), ('DoorR', 9000)]
for name, target in targets:
    ob = bpy.data.objects[name]
    nf = len(ob.data.polygons)
    ratio = min(1.0, target / float(nf))
    print('DECIMATE %s faces=%d ratio=%.5f' % (name, nf, ratio))
    t0 = time.time()
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new('Dec', 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    print('  -> faces=%d verts=%d  %.1fs' % (len(ob.data.polygons), len(ob.data.vertices), time.time() - t0))

# verification render of the decimated model
house = bpy.data.objects['House']; porch = bpy.data.objects['Porch']
doorL = bpy.data.objects['DoorL']; doorR = bpy.data.objects['DoorR']
cut = bpy.data.objects.get('HouseCut')
if cut is not None:
    cut.hide_render = True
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
cam_data = bpy.data.cameras.new('C3'); cam = bpy.data.objects.new('C3', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = 'ORTHO'

def bounds(objs):
    lo = np.array([1e9] * 3); hi = np.array([-1e9] * 3)
    for o in objs:
        m = np.array(o.matrix_world, dtype=np.float64)
        c = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get('co', c)
        c = c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        lo = np.minimum(lo, c.min(0)); hi = np.maximum(hi, c.max(0))
    return lo, hi

def shoot(tag, objs, views, margin=1.2):
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in objs
    lo, hi = bounds(objs)
    centre = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    size = float(max(hi - lo))
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = size * margin
    for label, d in views:
        d = Vector(d).normalized()
        cam.location = centre + d * size * 3
        cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(revdir, '%s_%s.png' % (tag, label))
        bpy.ops.render.render(write_still=True)
        print('RENDER ' + scene.render.filepath)

objs = [house, porch, doorL, doorR]
shoot('dec', objs, [('front', (1, -0.35, 0.35)), ('back', (-1, -0.4, 0.35)), ('quarter', (1, -1, 0.5))])
doorL.rotation_euler = (0, 0, math.radians(90))
doorR.rotation_euler = (0, 0, math.radians(-90))
shoot('dec', objs, [('open', (1, -0.2, 0.3))])
doorL.rotation_euler = (0, 0, 0)
doorR.rotation_euler = (0, 0, 0)

# bake the world scale into the meshes and put the door pivots at the origin
for name, _ in targets:
    ob = bpy.data.objects[name]
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(n, 3).astype(np.float64) * SCALE
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.update()
doorL.location = (0, 0, 0)
doorR.location = (0, 0, 0)

for name, _ in targets:
    ob = bpy.data.objects[name]
    co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    print('BOUNDS %s min=%s max=%s faces=%d' % (name, [round(float(v), 2) for v in co.min(0)], [round(float(v), 2) for v in co.max(0)], len(ob.data.polygons)))

def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False)
    print('EXPORT %s %.2f MB' % (path, os.path.getsize(path) / 1048576.0))

export([house], os.path.join(outdir, 'SM_PirateHouse.fbx'))
export([porch], os.path.join(outdir, 'SM_PiratePorch.fbx'))
export([doorL], os.path.join(outdir, 'SM_PirateDoorL.fbx'))
export([doorR], os.path.join(outdir, 'SM_PirateDoorR.fbx'))

best = None
for im in bpy.data.images:
    if im.size[0] > 512 and im.size[1] > 512:
        if best is None or im.size[0] > best.size[0]:
            best = im
if best is not None:
    tp = os.path.join(outdir, 'T_PirateHouse_basecolor.jpg')
    best.filepath_raw = tp
    best.file_format = 'JPEG'
    best.save()
    print('TEXTURE %s %dx%d %.2f MB' % (tp, best.size[0], best.size[1], os.path.getsize(tp) / 1048576.0))
else:
    print('TEXTURE not found')
print('EXPORT_DONE')