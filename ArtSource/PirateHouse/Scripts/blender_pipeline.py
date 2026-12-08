import bpy, bmesh, json, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']; shots = cfg['shots']
bury = cfg['bury']; cap = cfg['cap']; minmove = cfg['minmove']
def stats(bm):
    return dict(faces=len(bm.faces), boundary=sum(1 for e in bm.edges if e.is_boundary),
                interior=sum(1 for e in bm.edges if len(e.link_faces) > 2))
def walk_loops(bm):
    bedges = [e for e in bm.edges if e.is_boundary]
    adj = {}
    for e in bedges:
        for v in e.verts: adj.setdefault(v.index, []).append(e)
    used = set(); loops = []
    for start in bedges:
        if start.index in used: continue
        loop = [start]; used.add(start.index)
        prev_v = start.verts[0]; cur_v = start.verts[1]; start_idx = start.verts[0].index
        ok = True; guard = 0
        while cur_v.index != start_idx and guard < 100000:
            guard += 1
            cands = [e for e in adj[cur_v.index] if e.index not in used]
            if not cands: ok = False; break
            inc = (cur_v.co - prev_v.co).normalized()
            best = None; bestdot = -2
            for e in cands:
                d = inc.dot((e.other_vert(cur_v).co - cur_v.co).normalized())
                if d > bestdot: bestdot = d; best = e
            used.add(best.index); loop.append(best)
            prev_v = cur_v; cur_v = best.other_vert(cur_v)
        if ok: loops.append(loop)
    return loops
summary = {}
for item in cfg['files']:
    name = item['name']; path = item['path']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name; ob.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.rotation_euler = (0, 0, math.radians(-90))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    s0 = stats(bm)
    bedges = [e for e in bm.edges if e.is_boundary]
    res = bmesh.ops.holes_fill(bm, edges=bedges, sides=0)
    if res.get('faces'): bmesh.ops.triangulate(bm, faces=res['faces'])
    for loop in walk_loops(bm):
        r = bmesh.ops.edgeloop_fill(bm, edges=loop)
        if r.get('faces'): bmesh.ops.triangulate(bm, faces=r['faces'])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    s1 = stats(bm)
    bm.normal_update(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    bedges = [e for e in bm.edges if e.is_boundary]
    bverts = sorted({v for e in bedges for v in e.verts}, key=lambda v: v.index)
    if bverts:
        bvh = BVHTree.FromBMesh(bm, epsilon=0.0)
        allv = [v.co.copy() for v in bm.verts]
        for v in bverts:
            band = [p for p in allv if abs(p.z - v.co.z) < 0.03]
            if not band: continue
            cx = sum(p.x for p in band)/len(band); cy = sum(p.y for p in band)/len(band)
            d = Vector((v.co.x - cx, v.co.y - cy, 0.0))
            if d.length < 1e-6: continue
            dirn = -d.normalized()
            hit = bvh.ray_cast(v.co + dirn*1e-4, dirn, 1.0)
            move = (hit[3] + bury) if hit[0] is not None else cap
            move = max(min(move, cap), minmove)
            v.co = v.co + dirn * move
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    s2 = stats(bm)
    summary[name] = dict(raw=s0, filled=s1, final=s2, rim_verts=len(bverts))
    print('MODEL %s raw=%s filled=%s final=%s rim=%d' % (name, json.dumps(s0), json.dumps(s1), json.dumps(s2), len(bverts)))
    bm.to_mesh(me); bm.free(); me.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = False
    scene.render.resolution_x = 720; scene.render.resolution_y = 720
    world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
    cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'; scene.camera = cam
    for label, centre, scale, direction in [('full', Vector((0,0,0.5)), 1.25, Vector((-0.6,-0.7,0.2))),
                                          ('back', Vector((0,0,0.89)), 0.5, Vector((0.6,0.7,0.3)))] :
        cam_data.ortho_scale = scale
        d = direction.normalized()
        cam.location = centre + d*3.0
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = os.path.join(shots, 'final_%s_%s.png' % (name, label))
        bpy.ops.render.render(write_still=True)
json.dump(summary, open(os.path.join(outdir, 'repair_report.json'), 'w', encoding='utf-8'), indent=2)
print('DONE')