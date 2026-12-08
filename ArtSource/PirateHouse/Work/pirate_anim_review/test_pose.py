# -*- coding: utf-8 -*-
"""Quick check: one pose on the Chief, export FBX, round-trip, render."""
import bpy, os, sys, math, time, traceback
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pirate_rig as PR

def log(*a):
    print(*a)
    sys.stdout.flush()

def setup_render(rig, res=640):
    scene = bpy.context.scene
    for ob in list(bpy.data.objects):
        ob.hide_render = True
    rig.body.hide_render = False
    me = bpy.data.meshes.new('gnd')
    me.from_pydata([(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)], [], [(0,1,2,3)])
    me.update()
    ob = bpy.data.objects.new('gnd', me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new('gnd_mat')
    mat.diffuse_color = (0.22, 0.23, 0.26, 1.0)
    me.materials.append(mat)
    ob.hide_render = False
    bb = rig.mesh_bbox()
    cx = (bb[0]+bb[1])*0.5; cy = (bb[2]+bb[3])*0.5; cz = (bb[4]+bb[5])*0.5
    target = Vector((cx, cy, cz*0.92))
    cam_data = bpy.data.cameras.new('rcam')
    cam = bpy.data.objects.new('rcam', cam_data)
    scene.collection.objects.link(cam)
    cam_data.lens = 55
    loc = target + Vector((1.30, -1.95, 0.80))
    cam.location = loc
    cam.rotation_euler = (target-loc).to_track_quat('-Z','Y').to_euler()
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    try:
        scene.cycles.samples = 16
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
        bg.inputs[0].default_value = (0.09, 0.10, 0.13, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world
    return cam

try:
    rig = PR.PirateRig('PirateChief')
    log('BODY_BBOX', [round(v,4) for v in rig.mesh_bbox()])
    log('DIRS', 'arm', [round(c,3) for c in rig.bone_dir('c_arm_fk.l')],
        'forearm', [round(c,3) for c in rig.bone_dir('c_forearm_fk.l')],
        'thigh', [round(c,3) for c in rig.bone_dir('c_thigh_fk.l')],
        'spine2', [round(c,3) for c in rig.bone_dir('c_spine_02.x')],
        'neck', [round(c,3) for c in rig.bone_dir('c_neck.x')])

    t0 = time.time()
    pose = [
        ('c_spine_01.x', {'rot': (-6, 0, 0)}),
        ('c_spine_02.x', {'rot': (-5, 0, 0)}),
        ('c_spine_03.x', {'rot': (3, 0, 0)}),
        ('c_neck.x',     {'rot': (-5, 0, 0)}),
        ('c_head.x',     {'rot': (-3, 0, 0)}),
        ('c_arm_fk.l',   {'aim': (0.67, -0.05, -0.74)}),
        ('c_forearm_fk.l', {'aim': (-0.76, -0.36, -0.56)}),
        ('c_arm_fk.r',   {'aim': (-0.67, -0.05, -0.74)}),
        ('c_forearm_fk.r', {'aim': (0.76, -0.36, -0.56)}),
    ]
    rig.apply_pose(pose)
    log('POSE_TIME', round(time.time()-t0,2))
    for n in ['c_arm_fk.l','c_forearm_fk.l','c_hand_fk.l','c_arm_fk.r','c_forearm_fk.r','c_hand_fk.r',
              'c_neck.x','c_head.x','c_spine_03.x','foot.l','foot.r','thigh.l','leg.l']:
        log('POS', n, [round(c,4) for c in rig.bone_pos(n)])
    log('MESH_Z', [round(v,4) for v in rig.mesh_z_range()])
    log('BBOX', [round(v,4) for v in rig.mesh_bbox()])
    log('POSE_OK')

    rig.setup_clip('Test', 2)
    rig.key(1); rig.key(2)
    rig.finish_action('TestAction')
    path = os.path.join(PR.REV_DIR, '_test_roundtrip.fbx')
    log('EXPORT_SIZE', rig.export_fbx(path))
    log('EXPORT_OK')

    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    a2 = None
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            a2 = o; break
    log('RT_BONES', len(a2.data.bones))
    for n in ['Chief_c_arm_fk.l','Chief_c_forearm_fk.l','Chief_c_hand_fk.l','Chief_c_neck.x','Chief_c_head.x']:
        pb = a2.pose.bones.get(n)
        log('RT', n, None if pb is None else [round(c,4) for c in pb.matrix.to_translation()])
    log('RT_ACTIONS', [a.name for a in bpy.data.actions])
    for a in bpy.data.actions:
        try:
            log('RT_FRAMES', a.name, list(a.frame_range), 'fcurves', len(a.fcurves))
        except Exception as ex:
            log('RT_FRAMES_ERR', ex)
    log('RT_OK')
except Exception:
    traceback.print_exc()
    sys.stdout.flush()
    raise
log('TEST_DONE')
