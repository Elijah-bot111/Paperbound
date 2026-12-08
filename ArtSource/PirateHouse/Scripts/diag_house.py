import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:\Epic\Codex-IndependentGames-20261204\Paperbound\ArtSource\PirateHouse\House\PirateHouse.blend")
dg = bpy.context.evaluated_depsgraph_get()
def cast(origin, direction, label):
    hit, loc, norm, idx, obj, mat = bpy.context.scene.ray_cast(dg, Vector(origin), Vector(direction))
    print('CAST', label, hit, obj.name if obj else None, tuple(round(v, 3) for v in loc) if hit else None)
cast((-5.0, 0.0, 1.8), (1, 0, 0), 'door_center')
cast((-5.0, 0.5, 1.8), (1, 0, 0), 'door_off')
cast((-5.0, 0.0, 0.8), (1, 0, 0), 'door_low')
cast((-5.0, 2.55, 2.2), (1, 0, 0), 'window')
cast((-5.0, 2.0, 1.0), (1, 0, 0), 'wall')
for name in ['SM_PH_Exterior', 'SM_PH_Interior', 'SM_PH_Door', 'SM_PH_Props']:
    ob = bpy.data.objects.get(name)
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
    print('BBOX', name, 'x', round(min(xs), 2), round(max(xs), 2), 'y', round(min(ys), 2), round(max(ys), 2), 'z', round(min(zs), 2), round(max(zs), 2))
