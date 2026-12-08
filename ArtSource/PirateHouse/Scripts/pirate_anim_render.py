"""自检渲染：3/4 侧前视角 + 平行光，小尺寸 PNG。"""

import bpy, math, os
from mathutils import Vector, Euler


def look_at(loc, target):
    d = (Vector(target) - Vector(loc))
    rot = d.to_track_quat('-Z', 'Y').to_euler()
    return rot


def setup_scene(body_name, target=(0.0, 0.0, 0.42), cam_loc=(0.78, -0.98, 0.62),
                res=700, samples=24):
    scene = bpy.context.scene
    for ob in list(bpy.data.objects):
        ob.hide_render = True
        try:
            ob.hide_viewport = True
        except Exception:
            pass
    body = bpy.data.objects.get(body_name)
    body.hide_render = False
    body.hide_viewport = False

    cam_data = bpy.data.cameras.new('review_cam')
    cam = bpy.data.objects.new('review_cam', cam_data)
    scene.collection.objects.link(cam)
    cam.location = cam_loc
    cam.rotation_euler = look_at(cam_loc, target)
    cam_data.lens = 60
    scene.camera = cam

    sun_data = bpy.data.lights.new('review_sun', type='SUN')
    sun_data.energy = 4.0
    sun_data.angle = math.radians(12.0)
    sun = bpy.data.objects.new('review_sun', sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Euler((math.radians(52.0), 0.0, math.radians(38.0)), 'XYZ')

    fill_data = bpy.data.lights.new('review_fill', type='SUN')
    fill_data.energy = 1.4
    fill_data.angle = math.radians(30.0)
    fill = bpy.data.objects.new('review_fill', fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = Euler((math.radians(68.0), 0.0, math.radians(-135.0)), 'XYZ')

    world = bpy.data.worlds.get('review_world') or bpy.data.worlds.new('review_world')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.10, 0.12, 0.16, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world

    scene.render.engine = 'CYCLES'
    try:
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
    except Exception as ex:
        print('CYCLE_WARN', ex)
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    return cam


def render_to(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path, os.path.getsize(path))
