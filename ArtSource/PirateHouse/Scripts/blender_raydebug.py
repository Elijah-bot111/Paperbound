import bpy, bmesh, json, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=cfg['path'])
objs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bpy.context.selected_objects: o.select_set(False)
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
ob = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
ob.rotation_euler = (0, 0, math.radians(-90))
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
bm = bmesh.new(); bm.from_mesh(me)
bedges = [e for e in bm.edges if e.is_boundary]
res = bmesh.ops.holes_fill(bm, edges=bedges, sides=0)
if res.get('faces'): bmesh.ops.triangulate(bm, faces=res['faces'])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.normal_update(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
bedges = [e for e in bm.edges if e.is_boundary]
bverts = sorted({v for e in bedges for v in e.verts}, key=lambda v: v.index)
bvh = BVHTree.FromBMesh(bm, epsilon=0.0)
allv = [v.co.copy() for v in bm.verts]
print('RIM verts=%d' % len(bverts))
step = max(1, len(bverts)//10)
for v in bverts[::step][:10]:
    band = [p for p in allv if abs(p.z - v.co.z) < 0.03]
    cx = sum(p.x for p in band)/len(band); cy = sum(p.y for p in band)/len(band)
    d = Vector((v.co.x - cx, v.co.y - cy, 0.0))
    dirn = -d.normalized()
    hit = bvh.ray_cast(v.co + dirn*1e-4, dirn, 1.0)
    loc = hit[0]; idx = hit[2]; dist = hit[3]
    f = bm.faces[idx] if idx is not None else None
    comp_of_hit = None
    print('  v=%s band=%d c=(%.3f,%.3f) dir=%s hit_dist=%s hit_face_verts=%s' % (
        [round(x,3) for x in v.co], len(band), cx, cy, [round(x,2) for x in dirn],
        round(dist,4) if dist is not None else None,
        len(f.verts) if f else None))
    # is the hit face adjacent to v?
    if f is not None:
        print('     hit_face_adjacent_to_v=%s  hit_face_normal=%s' % (
            any(x is v for x in f.verts), [round(x,2) for x in f.normal]))
print('DONE')