# -*- coding: utf-8 -*-
"""Build the nine pirate animation FBX files and the self-check renders.

usage:  blender -b --python build_anims.py -- <char|all> [clip|all]
"""
import bpy, os, sys, math, time, json, traceback
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pirate_rig as PR
import pirate_poses as PP

SHOTS = {
    'Idle': [1, 9, 16, 30, 45, 60],
    'Startle': [1, 4, 8, 11, 15, 19, 24],
    'Run': [1, 6, 11, 16, 21],
}

LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)
    sys.stdout.flush()


# ------------------------------------------------------------------ render
def setup_render(rig, shots, res=640):
    scene = bpy.context.scene
    for ob in list(bpy.data.objects):
        ob.hide_render = True
    rig.body.hide_render = False
    me = bpy.data.meshes.new('gnd')
    me.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)])
    me.update()
    ob = bpy.data.objects.new('gnd', me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new('gnd_mat')
    mat.diffuse_color = (0.20, 0.21, 0.25, 1.0)
    me.materials.append(mat)
    ob.hide_render = False
    # frame every key pose of the clip with one camera
    keep = scene.frame_current
    bb = None
    for f in shots:
        scene.frame_set(f)
        b = rig.mesh_bbox()
        if bb is None:
            bb = list(b)
        else:
            bb = [min(bb[0], b[0]), max(bb[1], b[1]), min(bb[2], b[2]),
                  max(bb[3], b[3]), min(bb[4], b[4]), max(bb[5], b[5])]
    scene.frame_set(keep)
    cx = (bb[0] + bb[1]) * 0.5
    cy = (bb[2] + bb[3]) * 0.5
    cz = (bb[4] + bb[5]) * 0.5
    target = Vector((cx, cy, cz * 0.90))
    cam_data = bpy.data.cameras.new('rcam')
    cam = bpy.data.objects.new('rcam', cam_data)
    scene.collection.objects.link(cam)
    cam_data.lens = 58
    loc = target + Vector((1.15, -2.05, 0.72))
    cam.location = loc
    cam.rotation_euler = (target - loc).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    try:
        scene.cycles.samples = 12
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 3
        scene.cycles.device = 'CPU'
    except Exception as ex:
        log('CYCLE_WARN', ex)
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    world = bpy.data.worlds.get('rev_world')
    if world is None:
        world = bpy.data.worlds.new('rev_world')
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.08, 0.09, 0.12, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world
    sun_data = bpy.data.lights.new('k_sun', type='SUN')
    sun_data.energy = 5.0
    sun_data.angle = math.radians(10.0)
    sun = bpy.data.objects.new('k_sun', sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52.0), 0.0, math.radians(35.0))
    fill_data = bpy.data.lights.new('f_sun', type='SUN')
    fill_data.energy = 2.0
    fill_data.angle = math.radians(30.0)
    fill = bpy.data.objects.new('f_sun', fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(70.0), 0.0, math.radians(-140.0))
    return cam


def render_shot(rig, path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    log('  RENDER', os.path.basename(path), os.path.getsize(path))


# ------------------------------------------------------------------- build
def build(rig, char, clip, nframes):
    name = 'Pirate%s_%s' % (char[6:], clip)
    fn = PP.CLIPS[char][clip]
    specs = fn(rig, nframes)
    scene = bpy.context.scene
    scene.render.fps = PR.FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = nframes
    ad = rig.arm.animation_data
    if ad is not None and ad.action is not None:
        ad.action = None
    for a in list(bpy.data.actions):
        if a.users == 0:
            bpy.data.actions.remove(a)
    t0 = time.time()
    data = []
    for spec in specs:
        rig.reset()
        PP.apply_frame(rig, spec)
        data.append(rig.capture())
    rig.write_action(name, data)
    rig.set_interpolation(cyclic=(clip in ('Idle', 'Run')))
    log('  POSE_BAKE', name, 'frames', len(data), 'sec', round(time.time() - t0, 1))
    # first / last pose identity, the looping clips must match exactly
    maxd = 0.0
    for k in data[0]:
        a, b = data[0][k], data[-1][k]
        maxd = max(maxd, (a[0] - b[0]).length,
                   a[1].rotation_difference(b[1]).angle)
    log('  LOOPCHECK', clip, 'max_delta_deg', round(math.degrees(maxd), 5))
    return specs, data, round(math.degrees(maxd), 5)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all', 'all']
    which = argv[0] if argv else 'all'
    clip = argv[1] if len(argv) > 1 else 'all'
    chars = list(PP.CLIPS.keys()) if which == 'all' else [which]
    clips = ['Idle', 'Startle', 'Run'] if clip == 'all' else [clip]

    if not os.path.isdir(PR.ANIM_DIR):
        os.makedirs(PR.ANIM_DIR)
    if not os.path.isdir(PR.REV_DIR):
        os.makedirs(PR.REV_DIR)

    report = []
    for char in chars:
        rig = PR.PirateRig(char)
        log('CHAR', char, 'rest', {k: [round(c, 3) for c in v] for k, v in
                                   list(rig.rest_pos.items())[:4]})
        for cl in clips:
            n = PP.FRAMES[cl]
            specs, data, loopd = build(rig, char, cl, n)
            # mesh low point check over the clip
            scene = bpy.context.scene
            zmin = 1e9
            worst_f = 1
            for f in range(1, n + 1):
                scene.frame_set(f)
                lo, hi = rig.mesh_z_range()
                if lo < zmin:
                    zmin = lo
                    worst_f = f
            log('  CLIP', cl, 'frames', n, 'sec', round(n / 30.0, 3),
                'mesh_zmin', round(zmin, 4), 'at_frame', worst_f)
            scene.frame_set(worst_f)
            lv, lz = rig.lowest_vertex()
            log('  LOWEST', cl, 'frame', worst_f, 'v', [round(c, 3) for c in lv])
            out = os.path.join(PR.ANIM_DIR, 'Pirate%s_%s.fbx' % (char[6:], cl))
            sz = rig.export_fbx(out)
            log('  EXPORT', out, sz)
            # review renders
            shots = SHOTS.get(cl, [1, max(2, n // 2), n])
            setup_render(rig, shots)
            for f in shots:
                scene.frame_set(f)
                log('    POSE', f,
                    'headdir', [round(c, 3) for c in rig.bone_dir('c_head.x')],
                    'head', [round(c, 3) for c in rig.bone_pos('c_head.x')],
                    'handL', [round(c, 3) for c in rig.bone_pos('c_hand_fk.l')],
                    'handR', [round(c, 3) for c in rig.bone_pos('c_hand_fk.r')],
                    'footL', [round(c, 3) for c in rig.bone_pos('c_foot_fk.l')],
                    'footR', [round(c, 3) for c in rig.bone_pos('c_foot_fk.r')])
                p = os.path.join(PR.REV_DIR, 'Pirate%s_%s_f%02d.png' % (char[6:], cl, f))
                render_shot(rig, p)
            report.append({'char': char, 'clip': cl, 'frames': n,
                           'seconds': round(n / 30.0, 3),
                           'fbx': out, 'bytes': sz, 'zmin': round(zmin, 4),
                           'loop_delta_deg': loopd, 'shots': shots})
    rp = os.path.join(PR.REV_DIR, 'anim_report.json')
    merged = {}
    if os.path.isfile(rp):
        try:
            with open(rp, encoding='utf-8') as f:
                for e in json.load(f):
                    merged[e['char'] + '|' + e['clip']] = e
        except Exception as ex:
            log('REPORT_MERGE_WARN', ex)
    for e in report:
        merged[e['char'] + '|' + e['clip']] = e
    with open(rp, 'w', encoding='utf-8') as f:
        json.dump(sorted(merged.values(), key=lambda e: (e['char'], e['clip'])),
                  f, indent=1)
    log('BUILD_DONE')


if __name__ == '__main__':
    main()

