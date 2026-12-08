import bpy, bmesh, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.transform(ob.matrix_world)
tree = BVHTree.FromBMesh(bm)
print('BODY', ob.name)

def runs(z, xmax=0.5, step=0.004):
    hits = []
    x = 0.0
    while x <= xmax:
        h = tree.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)), 5.0)
        hits.append((x, h[0] is not None))
        x += step
    out = []
    start = None
    for x, h in hits:
        if h and start is None:
            start = x
        elif not h and start is not None:
            out.append((round(start, 3), round(x - step, 3)))
            start = None
    if start is not None:
        out.append((round(start, 3), round(xmax, 3)))
    return out

for zi in range(0, 101, 2):
    z = zi / 100.0
    r = runs(z)
    print('Z %.2f %s' % (z, r))
print('DONE')
