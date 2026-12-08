import bpy, bmesh, json, sys, os, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']
os.makedirs(outdir, exist_ok=True)
report = {}
def analyse(bm):
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    nonmanifold = [e for e in bm.edges if not e.is_manifold]
    boundary = [e for e in bm.edges if e.is_boundary]
    wire = [e for e in bm.edges if e.is_wire]
    loose_v = [v for v in bm.verts if not v.link_edges]
    degenerate = [f for f in bm.faces if f.calc_area() < 1e-10]
    interior = [e for e in bm.edges if len(e.link_faces) > 2]
    seen = set(); comps = []
    for v in bm.verts:
        if v.index in seen: continue
        stack=[v]; seen.add(v.index); n=0
        while stack:
            cur=stack.pop(); n+=1
            for e in cur.link_edges:
                o=e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index); stack.append(o)
        comps.append(n)
    comps.sort(reverse=True)
    lens = [e.calc_length() for e in bm.edges]
    return dict(verts=len(bm.verts), edges=len(bm.edges), faces=len(bm.faces),
                nonmanifold=len(nonmanifold), boundary=len(boundary), wire=len(wire),
                loose_verts=len(loose_v), degenerate=len(degenerate), interior_edges=len(interior),
                component_count=len(comps), components=comps[:8],
                edge_min=round(min(lens),6) if lens else 0, edge_max=round(max(lens),6) if lens else 0)
def self_isect(bm):
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    pairs = tree.overlap(tree)
    bad = 0
    for a, b in pairs:
        if a >= b: continue
        fa = bm.faces[a]; fb = bm.faces[b]
        if set(v.index for v in fa.verts) & set(v.index for v in fb.verts): continue
        bad += 1
    return bad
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
    # 角色朝 +X；转成 Blender 正面朝 -Y，方便 Auto Rig Pro 识别
    ob.rotation_euler = (0, 0, math.radians(-90))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    before = analyse(bm)
    before['self_isect'] = self_isect(bm)
    # ---- repair ----
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    wire = [e for e in bm.edges if e.is_wire]
    if wire: bmesh.ops.delete(bm, geom=wire, context='EDGES')
    bm.verts.index_update()
    seenf = {}; dup = []
    for f in bm.faces:
        key = frozenset(v.index for v in f.verts)
        if key in seenf: dup.append(f)
        else: seenf[key] = f
    if dup: bmesh.ops.delete(bm, geom=dup, context='FACES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    after = analyse(bm)
    after['self_isect'] = self_isect(bm)
    bm.to_mesh(me); bm.free()
    me.update()
    bpy.context.view_layer.update()
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    report[name] = dict(before=before, after=after,
                        bounds_lo=[round(v,4) for v in lo], bounds_hi=[round(v,4) for v in hi])
    print('REPORT ' + name)
    print('  BEFORE ' + json.dumps(before))
    print('  AFTER  ' + json.dumps(after))
    print('  BOUNDS lo=%s hi=%s' % ([round(v,4) for v in lo], [round(v,4) for v in hi]))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
json.dump(report, open(os.path.join(outdir, 'repair_report.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
print('DONE')