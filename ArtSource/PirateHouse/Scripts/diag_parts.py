import bpy, sys, bmesh
from mathutils import Vector
args = sys.argv[sys.argv.index("--")+1:]
fbx = args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
src = next(o for o in bpy.context.selected_objects if o.type == "MESH")
bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00003)
print("SRC_VERTS", len(bm.verts), "FACES", len(bm.faces), flush=True)
todo = set(bm.verts); parts = []
while todo:
    v = todo.pop(); g = {v}; q = [v]
    while q:
        v = q.pop()
        for e in v.link_edges:
            n = e.other_vert(v)
            if n in todo: todo.remove(n); q.append(n); g.add(n)
    parts.append(g)
print("SRC_PARTS", len(parts), flush=True)
for i, g in enumerate(sorted(parts, key=len, reverse=True)[:14]):
    xs = [v.co.x for v in g]; ys = [v.co.y for v in g]; zs = [v.co.z for v in g]
    print("  part %2d  n=%5d  x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]" % (i, len(g), min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), flush=True)
bm.free()
print("SRC_PARTS_DONE", flush=True)
