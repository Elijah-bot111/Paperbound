import bpy, bmesh, sys, os, json
from mathutils import Vector

out = {}
for ob in bpy.data.objects:
    print("OBJ", ob.type, repr(ob.name), "parent", ob.parent.name if ob.parent else None)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print("MESH_COUNT", len(meshes))
ob = meshes[0]
me = ob.data
print("VERTS", len(me.vertices), "POLYS", len(me.polygons))
print("DIM", [round(v,4) for v in ob.dimensions])
print("LOC", [round(v,4) for v in ob.location], "ROT", [round(v,4) for v in ob.rotation_euler], "SCL", [round(v,4) for v in ob.scale])
mw = ob.matrix_world
pts = [mw @ v.co for v in me.vertices]
xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
print("BBOX", round(min(xs),4), round(max(xs),4), round(min(ys),4), round(max(ys),4), round(min(zs),4), round(max(zs),4))

zmin, zmax = min(zs), max(zs)
N = 50
print("PROFILE z | n | xmin xmax | ymin ymax | clusters")
for i in range(N+1):
    z = zmin + (zmax - zmin) * i / N
    band = [p for p in pts if abs(p.z - z) < (zmax - zmin) / N * 0.75]
    if not band:
        print("Z %.3f | 0" % z); continue
    bx = sorted(p.x for p in band)
    clusters = []
    start = bx[0]; prev = bx[0]
    for x in bx[1:]:
        if x - prev > 0.03:
            clusters.append((round(start,3), round(prev,3)))
            start = x
        prev = x
    clusters.append((round(start,3), round(prev,3)))
    print("Z %.3f | %d | %.3f %.3f | %.3f %.3f | %d %s" % (z, len(band), min(bx), max(bx), min(p.y for p in band), max(p.y for p in band), len(clusters), clusters))
print("PROFILE_DONE")
