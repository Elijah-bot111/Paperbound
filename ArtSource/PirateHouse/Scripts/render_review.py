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
porch = bpy.data.objects['Porch']
doorL = bpy.data.objects['DoorL']
doorR = bpy.data.objects['DoorR']
cut = bpy.data.objects.get('HouseCut')
if cut is not None:
    cut.hide_render = True
    cut.hide_viewport = True

scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = 900
scene.render.resolution_y = 900
world = scene.world
if world is None:
    world = bpy.data.worlds.new('W')
    scene.world = world
nt = world.node_tree
bg = nt.nodes.get('Background')
if bg is None:
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.get('World Output') or nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0], out.inputs[0])
bg.inputs[0].default_value = (0.62, 0.62, 0.66, 1)
bg.inputs[1].default_value = 1.2
cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
light_data = bpy.data.lights.new('L', 'POINT'); light_data.energy = 12.0
light = bpy.data.objects.new('L', light_data)
scene.collection.objects.link(light)
light.location = (0.09, 0.0, 0.24)
light.hide_render = True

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
    lo, hi = bounds(objs)
    centre = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    size = float(max(hi - lo))
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = size * margin
    light.hide_render = True
    for label, d in views:
        d = Vector(d).normalized()
        cam.location = centre + d * size * 3
        cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(outdir, '%s_%s.png' % (tag, label))
        bpy.ops.render.render(write_still=True)
        print('RENDER ' + scene.render.filepath)

def shoot_inside(tag, objs, shots):
    cam_data.type = 'PERSP'; cam_data.lens = 18.0
    light.hide_render = False
    for label, pos, tgt in shots:
        cam.location = Vector(pos)
        cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(outdir, '%s_%s.png' % (tag, label))
        bpy.ops.render.render(write_still=True)
        print('RENDER ' + scene.render.filepath)
    light.hide_render = True

objs = [house, porch, doorL, doorR]
shoot('rv', objs, [('front', (1, -0.35, 0.35)), ('quarter', (1, -1, 0.5)), ('back', (-1, -0.4, 0.35)), ('right', (0.25, 1, 0.35))])
shoot_inside('rv', objs, [
    ('in_todoor', (-0.05, 0.0, 0.20), (0.35, 0.0, 0.18)),
    ('in_toback', (0.20, 0.0, 0.20), (-0.20, 0.0, 0.18)),
    ('in_corner', (-0.10, -0.33, 0.24), (0.30, 0.30, 0.10)),
])
doorL.rotation_euler = (0, 0, math.radians(90))
doorR.rotation_euler = (0, 0, math.radians(-90))
shoot('rv', objs, [('open', (1, -0.2, 0.3))])
shoot_inside('rv', objs, [('in_open', (-0.05, 0.0, 0.20), (0.35, 0.0, 0.18))])
print('REVIEW_DONE')