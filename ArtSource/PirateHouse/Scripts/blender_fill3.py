import bpy, bmesh, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']; shots = cfg['shots']
def fan_partner(v, e):
    faces = e.link_faces
    if not faces: return None
    f = faces[0]; cur = e
    for _ in range(256):
        others = [x for x in f.edges if (x.verts[0] is v or x.verts[1] is v) and x is not cur]
        if not others: return None
        nxt = others[0]
        if nxt.is_boundary: return nxt
        fl = [x for x in nxt.link_faces if x is not f]
        if not fl: return None
        f = fl[0]; cur = nxt
    return None
def fan_loops(bm):
    bedges = [e for e in bm.edges if e.is_boundary]
    used = set(); loops = []; broken = 0
    for start in bedges:
        if start.index in used: continue
        loop = [start]; used.add(start.index)
        start_v = start.verts[0]; cur_v = start.verts[1]; cur_e = start
        ok = True; guard = 0
        while guard < 100000:
            guard += 1
            nxt = fan_partner(cur_v, cur_e)
            if nxt is None: ok = False; break
            if nxt is start: break
            if nxt.index in used: ok = False; break
            used.add(nxt.index); loop.append(nxt)
            cur_v = nxt.other_vert(cur_v); cur_e = nxt
        if ok: loops.append(loop)
        else: broken += 1
    return loops, broken
for item in cfg['files']:
    name = item['name']
    bpy.ops.wm.open_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    ob = bpy.data.objects[name]; me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    b0 = sum(1 for e in bm.edges if e.is_boundary)
    loops, broken = fan_loops(bm)
    sizes = sorted((len(l) for l in loops), reverse=True)
    filled = 0
    for loop in loops:
        try:
            res = bmesh.ops.edgeloop_fill(bm, edges=loop)
            newf = res.get('faces', [])
            if newf:
                bmesh.ops.triangulate(bm, faces=newf)
                filled += len(newf)
        except Exception as ex:
            print('  FILL_FAIL %s' % ex)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b1 = sum(1 for e in bm.edges if e.is_boundary)
    i1 = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    print('MODEL %s loops=%d sizes=%s broken=%d filled=%d boundary %d -> %d interior=%d' % (name, len(loops), sizes[:12], broken, filled, b0, b1, i1))
    bm.to_mesh(me); bm.free(); me.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = False
    scene.render.resolution_x = 720; scene.render.resolution_y = 720
    world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
    cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'; scene.camera = cam
    for label, centre, scale, direction in [('headback', Vector((0,0.0,0.86)), 0.46, Vector((0.6,0.7,0.3))),
                                          ('headback2', Vector((0,0.0,0.86)), 0.46, Vector((-0.7,0.6,0.2))),
                                          ('headfront', Vector((0,-0.02,0.86)), 0.46, Vector((-0.5,-0.7,0.25)))] :
        cam_data.ortho_scale = scale
        d = direction.normalized()
        cam.location = centre + d*3.0
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = os.path.join(shots, 'fix3_%s_%s.png' % (name, label))
        bpy.ops.render.render(write_still=True)
print('DONE')