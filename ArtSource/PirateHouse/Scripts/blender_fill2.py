import bpy, bmesh, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']; shots = cfg['shots']
def walk_loops(bm):
    bedges = [e for e in bm.edges if e.is_boundary]
    adj = {}
    for e in bedges:
        for v in e.verts: adj.setdefault(v.index, []).append(e)
    used = set(); loops = []; broken = 0
    for start in bedges:
        if start.index in used: continue
        loop = [start]; used.add(start.index)
        prev_v = start.verts[0]; cur_v = start.verts[1]
        start_idx = start.verts[0].index
        ok = True
        guard = 0
        while cur_v.index != start_idx and guard < 100000:
            guard += 1
            cands = [e for e in adj[cur_v.index] if e.index not in used]
            if not cands: ok = False; break
            inc = (cur_v.co - prev_v.co).normalized()
            best = None; bestdot = -2
            for e in cands:
                other = e.other_vert(cur_v)
                out = (other.co - cur_v.co).normalized()
                d = inc.dot(out)
                if d > bestdot: bestdot = d; best = e
            used.add(best.index); loop.append(best)
            prev_v = cur_v; cur_v = best.other_vert(cur_v)
        if ok: loops.append(loop)
        else: broken += 1
    return loops, broken
for item in cfg['files']:
    name = item['name']
    bpy.ops.wm.open_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    ob = bpy.data.objects[name]; me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    b0 = sum(1 for e in bm.edges if e.is_boundary)
    loops, broken = walk_loops(bm)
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
    print('MODEL %s loops=%d broken=%d filled=%d boundary %d -> %d interior=%d' % (name, len(loops), broken, filled, b0, b1, i1))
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
                                          ('headback2', Vector((0,0.0,0.86)), 0.46, Vector((-0.7,0.6,0.2)))] :
        cam_data.ortho_scale = scale
        d = direction.normalized()
        cam.location = centre + d*3.0
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = os.path.join(shots, 'fix2_%s_%s.png' % (name, label))
        bpy.ops.render.render(write_still=True)
print('DONE')