import bpy, sys, os, json, traceback, math, colorsys
from mathutils import Vector

CFG = None
LOGF = None
WATCHDOG = 1500

def log(*a):
    msg = ' '.join(str(x) for x in a)
    print('RIGLOG', msg)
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

def deselect_all():
    vl = bpy.context.view_layer
    for o in vl.objects:
        try:
            o.select_set(False)
        except Exception:
            pass

def to_object_mode():
    vl = bpy.context.view_layer
    act = vl.objects.active
    if act is None:
        return
    try:
        if act.mode != 'OBJECT':
            with bpy.context.temp_override(**view3d_ctx()):
                bpy.ops.object.mode_set(mode='OBJECT')
    except Exception as e:
        log('mode_set warn', repr(e))

def set_active(name):
    to_object_mode()
    deselect_all()
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise RuntimeError('missing object ' + name)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    return ob

def dump_bones(rig, path):
    data = []
    for b in rig.data.bones:
        data.append({'name': b.name, 'parent': b.parent.name if b.parent else None,
                     'head': [round(v, 4) for v in b.head_local],
                     'tail': [round(v, 4) for v in b.tail_local],
                     'deform': bool(b.use_deform)})
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)

def setup_cam(scn, res=760):
    scn.render.engine = 'BLENDER_WORKBENCH'
    scn.render.resolution_x = res
    scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.display.shading.light = 'STUDIO'
    scn.display.shading.color_type = 'VERTEX'
    scn.display.shading.show_object_outline = True
    scn.display.shading.show_backface_culling = False
    cam_data = bpy.data.cameras.new('verify_cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 1.3
    cam = bpy.data.objects.new('verify_cam', cam_data)
    scn.collection.objects.link(cam)
    scn.camera = cam
    return cam

def look_at(cam, loc, target):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def paint_weights(ob, rig):
    me = ob.data
    deform = set(b.name for b in rig.data.bones if b.use_deform)
    gi_color = {}
    for g in ob.vertex_groups:
        if g.name in deform:
            s = sum(ord(c) for c in g.name)
            hue = ((s * 37) % 360) / 360.0
            gi_color[g.index] = colorsys.hsv_to_rgb(hue, 0.72, 0.95)
    attr = me.color_attributes.get('verify_col')
    if attr is None:
        attr = me.color_attributes.new('verify_col', 'FLOAT_COLOR', 'POINT')
    unw = 0
    lowtot = 0
    for v in me.vertices:
        best = None
        bw = 0.0
        tot = 0.0
        for ge in v.groups:
            if ge.group in gi_color:
                tot += ge.weight
                if ge.weight > bw:
                    bw = ge.weight
                    best = ge.group
        if best is None:
            unw += 1
            col = (1.0, 0.0, 1.0, 1.0)
        else:
            if tot < 0.9:
                lowtot += 1
            r, g, b = gi_color[best]
            col = (r, g, b, 1.0)
        attr.data[v.index].color = col
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = list(me.color_attributes).index(attr)
    except Exception:
        pass
    return {'verts': len(me.vertices), 'unweighted': unw, 'total_below_0.9': lowtot,
            'deform_groups': len(gi_color)}

def render(scn, cam, loc, target, path):
    look_at(cam, loc, target)
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    log('render', path)

def do_rig(cfg):
    scn = bpy.context.scene
    status = {'name': cfg['mesh_name'], 'steps': []}
    mesh = bpy.data.objects.get(cfg['mesh_name'])
    if mesh is None or mesh.type != 'MESH':
        mesh = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    log('mesh', mesh.name, len(mesh.data.vertices), len(mesh.data.polygons))
    log('area', bpy.context.area.type if bpy.context.area else None)

    scn.arp_body_name = mesh.name
    scn.arp_smart_type = 'BODY'
    scn.arp_smart_sym = True
    scn.arp_fingers_enable = True
    scn.arp_fingers_to_detect = 5
    scn.arp_smart_depth = False
    scn.arp_smart_fingers_engine = 'LEGACY'
    scn.arp_smart_overwrite = True
    status['steps'].append('props')

    set_active(mesh.name)
    for part, pos in cfg['markers'].items():
        bpy.ops.id.add_marker(body_part=part)
        ob = bpy.data.objects.get(part + '_loc')
        if ob is None:
            raise RuntimeError('marker not created: ' + part)
        ob.location = Vector(pos)
        log('marker', part, pos)
    status['steps'].append('markers')

    set_active(mesh.name)
    log('start go_detect')
    with bpy.context.temp_override(**view3d_ctx()):
        r = bpy.ops.id.go_detect()
    log('go_detect', r)
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    rig = rigs[0]
    log('rig', rig.name, len(rig.data.bones))
    if 'has_match_to_rig' not in rig.data.keys():
        raise RuntimeError('ARP Smart detection failed: reference bones were not fitted to the mesh')
    status['steps'].append('detect')
    status['bones_after_detect'] = len(rig.data.bones)
    to_object_mode()
    bpy.context.view_layer.update()
    dump_bones(rig, cfg['ref_report'])

    set_active(rig.name)
    log('start match_to_rig')
    with bpy.context.temp_override(**view3d_ctx()):
        r = bpy.ops.arp.match_to_rig()
    log('match_to_rig', r)
    status['steps'].append('match')
    status['bones_after_match'] = len(rig.data.bones)
    dump_bones(rig, cfg['rig_report'])

    scn.arp_bind_engine = cfg.get('bind_engine', 'HEAT_MAP')
    scn.arp_bind_split = True
    scn.arp_bind_preserve = False
    scn.arp_bind_chin = True
    to_object_mode()
    deselect_all()
    mesh.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    log('start bind_to_rig', scn.arp_bind_engine)
    with bpy.context.temp_override(**view3d_ctx()):
        r = bpy.ops.arp.bind_to_rig()
    log('bind_to_rig', r)
    status['steps'].append('bind')

    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() is not None]
    log('bound_meshes', [o.name for o in meshes])
    status['bound_meshes'] = [o.name for o in meshes]
    body = meshes[0] if meshes else mesh

    stats = paint_weights(body, rig)
    status['weights'] = stats
    log('weights', stats)

    def categorize(n):
        n = n.lower()
        if any(k in n for k in ['hand', 'thumb', 'index', 'middle', 'ring', 'pinky']):
            return 'hand'
        if 'arm' in n:
            return 'arm'
        if 'thigh' in n or n.startswith('leg') or 'leg_' in n:
            return 'leg'
        if 'foot' in n or 'toes' in n:
            return 'foot'
        if 'head' in n or 'neck' in n:
            return 'head'
        return 'torso'
    deform_names = set(b.name for b in rig.data.bones if b.use_deform)
    gcat = {g.index: categorize(g.name) for g in body.vertex_groups if g.name in deform_names}
    cattot = {}
    for v in body.data.vertices:
        for ge in v.groups:
            c = gcat.get(ge.group)
            if c:
                cattot[c] = cattot.get(c, 0.0) + ge.weight
    cattot = {k: round(v, 1) for k, v in cattot.items()}
    status['category_weights'] = cattot
    log('category_weights', cattot)
    missing = [k for k in ['head', 'arm', 'hand', 'leg', 'foot', 'torso'] if cattot.get(k, 0.0) < 1.0]
    if missing:
        raise RuntimeError('bind is broken, no weights for categories: ' + ','.join(missing))

    cam = setup_cam(scn)
    render(scn, cam, (0, -3, 0.5), (0, 0, 0.5), cfg['shot_front'])
    render(scn, cam, (-1.7, -2.4, 0.9), (0, 0, 0.5), cfg['shot_quarter'])

    pose_info = {}
    try:
        for sw in ['c_ikfk_arm.l', 'c_ikfk_arm.r', 'c_ikfk_leg.l', 'c_ikfk_leg.r']:
            pb = rig.pose.bones.get(sw)
            if pb is not None and 'ik_fk_switch' in pb.keys():
                pb['ik_fk_switch'] = 1.0
                pose_info[sw] = 1.0
        for name, rot in cfg.get('pose_test', {}).items():
            pb = rig.pose.bones.get(name)
            if pb is None:
                pose_info[name] = 'missing'
                continue
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = [math.radians(a) for a in rot]
            pose_info[name] = rot
        bpy.context.view_layer.update()
        render(scn, cam, (0, -3, 0.5), (0, 0, 0.5), cfg['shot_pose'])
    except Exception as e:
        log('pose_test_failed', e)
        status['pose_error'] = str(e)
    status['pose'] = pose_info

    for pb in rig.pose.bones:
        try:
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = (0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        except Exception:
            pass
    bpy.context.view_layer.update()

    rig.name = cfg['armature_name']
    body.name = cfg['body_name']
    body.data.name = cfg['body_name']

    to_object_mode()
    deselect_all()
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=cfg['out_fbx'],
        use_selection=True,
        object_types={'ARMATURE', 'MESH'},
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        primary_bone_axis='Y',
        secondary_bone_axis='X',
        use_armature_deform_only=True,
        bake_anim=False,
        apply_scale_options='FBX_SCALE_NONE',
        path_mode='AUTO',
    )
    status['steps'].append('export')
    log('exported', cfg['out_fbx'], os.path.getsize(cfg['out_fbx']))

    bpy.ops.wm.save_as_mainfile(filepath=cfg['out_blend'])
    status['steps'].append('save')
    status['ok'] = True
    return status

def phase2():
    cfg = CFG
    status = {'name': cfg.get('mesh_name'), 'ok': False}
    try:
        status = do_rig(cfg)
    except Exception as e:
        traceback.print_exc()
        status['error'] = repr(e)
        status['trace'] = traceback.format_exc()
        log('FAILED', repr(e))
    try:
        with open(cfg['status'], 'w', encoding='utf-8') as f:
            json.dump(status, f, indent=1)
    except Exception as e:
        log('status_write_failed', e)
    log('RESULT', json.dumps(status)[:1200])
    bpy.ops.wm.quit_blender()

def watchdog():
    log('WATCHDOG')
    bpy.ops.wm.quit_blender()

def boot():
    global CFG, LOGF
    CFG = get_cfg()
    LOGF = CFG.get('log')
    if LOGF:
        try:
            with open(LOGF, 'w', encoding='utf-8') as f:
                f.write('start ' + CFG['mesh_name'] + '\n')
        except Exception:
            pass
    log('boot', CFG['mesh_name'])
    for name in ['Cube', 'Light', 'Camera']:
        ob = bpy.data.objects.get(name)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    with bpy.data.libraries.load(CFG['blend'], link=False) as (src, dst):
        dst.objects = list(src.objects)
    linked = []
    for ob in dst.objects:
        if ob is None:
            continue
        bpy.context.scene.collection.objects.link(ob)
        linked.append(ob.name)
    log('appended', linked)
    bpy.context.view_layer.update()
    bpy.app.timers.register(watchdog, first_interval=WATCHDOG)
    bpy.app.timers.register(phase2, first_interval=1.0)

bpy.app.timers.register(boot, first_interval=0.8)
