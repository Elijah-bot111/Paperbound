import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse/House/Tripo/SM_PirateHouse.fbx')
obj=[o for o in bpy.data.objects if o.type=='MESH'][0]
dg=bpy.context.evaluated_depsgraph_get()
def cast(origin, d, dist=4000.0):
    hit, loc, nor, idx, o, mat = bpy.context.scene.ray_cast(dg, Vector(origin), Vector(d).normalized(), distance=dist)
    return (loc.x*100, loc.y*100, loc.z*100) if hit else None
print('PROBE_BEGIN')
print('OUTER side half-width: rows x, cols z=80,150,220,290 ; +y side | -y side')
for x in range(-140, 261, 20):
    cells=[]
    for z in (80,150,220,290):
        a=cast((x/100.0, 10.0, z/100.0), (0,-1,0)); b=cast((x/100.0, -10.0, z/100.0), (0,1,0))
        cells.append('%s|%s'%('none' if a is None else int(round(a[1])), 'none' if b is None else int(round(b[1]))))
    print('X%+04d '%x + '  '.join(cells))
print('INNER side half-width from centre line: rows x, cols z=80,150,220,290 ; +y | -y')
for x in range(-120, 241, 20):
    cells=[]
    for z in (80,150,220,290):
        a=cast((x/100.0, 0.0, z/100.0), (0,1,0)); b=cast((x/100.0, 0.0, z/100.0), (0,-1,0))
        cells.append('%s|%s'%('none' if a is None else int(round(a[1])), 'none' if b is None else int(round(b[1]))))
    print('X%+04d '%x + '  '.join(cells))
print('OUTER back x: rows blender y, cols z=80,150,220,290')
for y in range(-340, 341, 40):
    print('Y%+04d '%y + ' '.join(('none' if (h:=cast((-10.0,y/100.0,z/100.0),(1,0,0))) is None else str(int(round(h[0])))) for z in (80,150,220,290)))
print('INNER back x (cast -X from x=0): rows blender y, cols z=80,150,220,290')
for y in range(-340, 341, 40):
    print('Y%+04d '%y + ' '.join(('none' if (h:=cast((0.0,y/100.0,z/100.0),(-1,0,0))) is None else str(int(round(h[0])))) for z in (80,150,220,290)))
print('INNER front x (cast +X from x=0): rows blender y, cols z=80,150,220,290')
for y in range(-340, 341, 40):
    print('Y%+04d '%y + ' '.join(('.' if (h:=cast((0.0,y/100.0,z/100.0),(1,0,0))) is None else str(int(round(h[0])))) for z in (80,150,220,290)))
print('CURTAIN bottom: cast from x=400 toward -X at blender y=-72,-60,60,72 ; z 60..260 step 10 -> hit x (None=open)')
for y in (-88,-80,-72,-64,-56,56,64,72,80,88):
    print('Y%+04d '%y + ' '.join(('.' if (h:=cast((4.0,y/100.0,z/100.0),(-1,0,0))) is None else str(int(round(h[0])))) for z in range(60, 261, 20)))
print('PROBE_DONE')
