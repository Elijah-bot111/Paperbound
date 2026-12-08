import bpy, bmesh, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
base = "D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/House/Tripo/"
def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=base + name + ".fbx")
    ob = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
    return bm
house = load("SM_PirateHouse"); porch = load("SM_PiratePorch")
doorL = load("SM_PirateDoorL"); doorR = load("SM_PirateDoorR")
for bm, off in ((doorL, (236, 92, 0)), (doorR, (236, -84, 0))):
    bmesh.ops.translate(bm, vec=off, verts=bm.verts)
def upsample(bm, x0, x1, y0, y1, zlo, zhi):
    out = {}
    for f in bm.faces:
        if f.normal.z < 0.5: continue
        c = f.calc_center_median()
        if not (x0 <= c.x < x1 and y0 <= c.y < y1 and zlo <= c.z < zhi): continue
        key = (int(c.x // 4) * 4, int(c.y // 10) * 10)
        out[key] = max(out.get(key, -1e9), c.z)
    return out
print('GRID x from 224 to 300 step 4 (rows), y from -100 to 100 step 10 (cols); value = max z of up-facing faces')
print('cols y:', ' '.join('%4d' % y for y in range(-100, 101, 10)))
for x in range(224, 300, 4):
    h = upsample(house, x, x + 4, -100, 101, 40, 90)
    p = upsample(porch, x, x + 4, -100, 101, 40, 90)
    row = []
    for y in range(-100, 101, 10):
        hv = h.get((x, y)); pv = p.get((x, y))
        if hv is None and pv is None: row.append('   .')
        else:
            v = max(v for v in (hv, pv) if v is not None)
            tag = 'h' if (hv is not None and (pv is None or hv >= pv)) else 'p'
            row.append('%3.0f%s' % (v, tag))
    print('x=%3d' % x, ' '.join(row))
# door top profile: for each y bin, max z of door leaves
print('DOOR TOP PROFILE (y bin 4cm: zmax of L/R leaves, xmin..xmax)')
for y in range(-96, 100, 4):
    zs = []
    for bm in (doorL, doorR):
        for v in bm.verts:
            if y <= v.co.y < y + 4: zs.append(v.co.z)
    if zs: print('  y=%4d zmax=%.1f zmin=%.1f n=%d' % (y, max(zs), min(zs), len(zs)))
print('PROBE2_DONE')
