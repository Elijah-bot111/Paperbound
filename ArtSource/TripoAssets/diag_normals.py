import bpy, bmesh, sys
from pathlib import Path
from mathutils import Vector
root = Path(r'D:/Epic/Codex-IndependentGames-20261204/Paperbound')
paths = [root/'ArtSource/TripoAssets/SM_MillFacade.fbx',
         root/'ArtSource/TripoAssets/Gatehouse/SM_GatehouseClose.fbx',
         root/'ArtSource/Mill/TripoMill/SM_TripoMill.fbx']
for p in paths:
    if not p.exists():
        print('NORMALS missing', p)
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(p))
    for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bm.normal_update()
        before = [f.normal.copy() for f in bm.faces]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        flipped = sum(1 for f, b in zip(bm.faces, before) if f.normal.dot(b) < 0)
        centroid = sum((f.calc_center_median() for f in bm.faces), Vector())/max(1, len(bm.faces))
        outward = sum(1 for f in bm.faces if f.normal.dot(f.calc_center_median()-centroid) > 0)
        print('NORMALS %s | %s | faces=%d | recalc_flipped=%d | outward=%d (%.0f%%)' % (
            p.name, o.name, len(bm.faces), flipped, outward, 100.0*outward/max(1, len(bm.faces))))
        bm.free()
