import bpy, sys, os, json, math, traceback
from mathutils import Vector

CFG = None
LOGF = None

def log(*a):
    msg = ' '.join(str(x) for x in a)
    print('POSELOG', msg)
    sys.stdout.flush()
    if LOGF:
        try:
            with open(LOGF, 'a', encoding='utf-8') as f:
                f.write(msg + '\n')
        except Exception:
            pass

def get_cfg():
    argv = sys.argv
    i = argv.index('--')
    with open(argv[i+1], 'r', encoding='utf-8') as f:
        return json.load(f)

def view3d_ctx():
    win = bpy.context.window_manager.windows[0]
    area = None
    for a in win.screen.areas:
        if a.type == 'VIEW_3D':
            area = a
            break
    if area is None:
        area = max(win.screen.areas, key=lambda a: a.width * a.height)
        area.type = 'VIEW_3D'
    region = None
    for r in area.regions:
        if r.type == 'WINDOW':
            region = r
            break
    return {'window': win, 'screen': win.screen, 'area': area, 'region': region,
            'space_data': area.spaces.active}

def look_at(cam, loc, target):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def render(scn, cam, loc, target, path):
    look_at(cam, loc, target)
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    log('render', path)

def run_test():
    cfg = CFG
    scn = bpy.context.scene
    rig = bpy.data.objects.get(cfg['armature_name'])
    if rig is None:
        rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
        rig = rigs[0]
    log('rig', rig.name, len(rig.data.bones))
    body = bpy.data.objects.get(cfg['body_name'])
    if body is None:
        body = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() is not None][0]
    log('body', body.name)

    names = [b.name for b in rig.data.bones if b.use_deform]
    log('deform_bones', len(names), names)

    scn.render.engine = 'BLENDER_WORKBENCH'
    scn.render.resolution_x = 760
    scn.render.resolution_y = 760
    scn.display.shading.light = 'STUDIO'
    scn.display.shading.color_type = 'SINGLE'
    scn.display.shading.single_color = (0.8, 0.8, 0.8)
    scn.display.shading.show_object_outline = True
    cam_data = bpy.data.cameras.new('pt_cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 1.35
    cam = bpy.data.objects.new('pt_cam', cam_data)
    scn.collection.objects.link(cam)
    scn.camera = cam

    applied = {}
    for name, rot in cfg['bend'].items():
        pb = rig.pose.bones.get(name)
        if pb is None:
            applied[name] = 'missing'
            continue
        for c in pb.constraints:
            c.mute = True
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = [math.radians(a) for a in rot]
        applied[name] = rot
    log('applied', applied)
    bpy.context.view_layer.update()
    render(scn, cam, (0, -3, 0.5), (0, 0, 0.5), cfg['out_front'])
    render(scn, cam, (-1.7, -2.4, 0.9), (0, 0, 0.5), cfg['out_quarter'])
    render(scn, cam, (3, 0, 0.5), (0, 0, 0.5), cfg['out_side'])
    log('DONE')
    bpy.ops.wm.quit_blender()

def boot():
    global CFG, LOGF
    CFG = get_cfg()
    LOGF = CFG.get('log')
    if LOGF:
        try:
            with open(LOGF, 'w', encoding='utf-8') as f:
                f.write('start posetest\n')
        except Exception:
            pass
    log('boot', CFG.get('armature_name'))
    try:
        run_test()
    except Exception as e:
        traceback.print_exc()
        log('FAILED', repr(e))
        bpy.ops.wm.quit_blender()

bpy.app.timers.register(boot, first_interval=1.0)
