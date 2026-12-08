import bpy, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/House/Tripo/SM_PirateHouse.fbx')
obj=None
for o in bpy.data.objects:
    if o.type=='MESH': obj=o
print('PROBE_BEGIN', obj.name, len(obj.data.polygons), tuple(round(v,3) for v in obj.dimensions))
dg=bpy.context.evaluated_depsgraph_get()
def cast(origin, d, dist=3000.0):
    hit, loc, nor, idx, o, mat = bpy.context.scene.ray_cast(dg, Vector(origin), Vector(d).normalized(), distance=dist)
    return (round(loc.x*100,1), round(loc.y*100,1), round(loc.z*100,1)) if hit else None
# 1) interior clearance: cast up from inside the room, and sideways
print('CLEAR_UP rows y, cols x: lowest ceiling underside z per (x,y) grid')
for y in range(-340, 341, 40):
    row=[]
    for x in range(-160, 261, 40):
        h=cast((x/100.0, y/100.0, 1.0), (0,0,1))
        row.append('----' if h is None else str(int(round(h[2]))))
    print('Y%+04d '%y + ' '.join(row))
print('SIDE from centre (0,0,150) in cm:')
for name,d in [('-X',(-1,0,0)),('+X',(1,0,0)),('-Y',(0,-1,0)),('+Y',(0,1,0))]:
    print(name, cast((0,0,1.5), d))
for z in (0.8, 1.5, 2.4, 3.0):
    print('Z',int(z*100),'-X',cast((0,0,z),(-1,0,0)),'+X',cast((0,0,z),(1,0,0)),'-Y',cast((0,0,z),(0,-1,0)),'+Y',cast((0,0,z),(0,1,0)))
print('FLOOR down from (0,0,300):', cast((0,0,3.0),(0,0,-1)))
# 2) door opening: cast from outside toward -X at (y,z); open if no hit before x<0
print('DOOR opening: for each z, y positions that are open (ray from x=700 toward -X hits beyond x<200 or nothing)')
for z in range(60, 361, 20):
    open_y=[]
    for y in range(-140, 141, 4):
        h=cast((7.0, y/100.0, z/100.0), (-1,0,0))
        if h is None or h[0] < 200: open_y.append(y)
    print('Z%03d'%z, (min(open_y), max(open_y), len(open_y)) if open_y else 'closed')
print('PROBE_DONE')
