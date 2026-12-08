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
# A) from inside the room toward +X: where does the ray stop? (None = leaves through the doorway)
print('INSIDE->OUT map, rows z (cm), cols blender y -120..120 step 8; . = exits, digits = hit x/100 rounded')
for z in range(340, 59, -20):
    row=''
    for y in range(-120, 121, 8):
        h=cast((0.0, y/100.0, z/100.0), (1,0,0))
        row += '.' if h is None else ('%d'%min(9,max(0,int(round(h[0]/100.)))))
    print('Z%03d %s'%(z,row))
print('hit x detail at z=100,150,200,250 (blender y: x or .):')
for z in (100,150,200,250,300):
    print('Z%03d'%z, ' '.join(('.' if (h:=cast((0.0,y/100.0,z/100.0),(1,0,0))) is None else str(int(round(h[0])))) for y in range(-104,105,8)))
# B) outer top surface over the box footprint (cast down from z=1000)
print('OUTER TOP z (rows blender y -320..320 step 40, cols x -140..240 step 40)')
for y in range(-320, 321, 40):
    print('Y%+04d '%y + ' '.join(('----' if (h:=cast((x/100.0,y/100.0,10.0),(0,0,-1))) is None else str(int(round(h[2])))) for x in range(-140, 241, 40)))
# C) outer side surfaces vs box planes
print('SIDE outer hit |y| (cast from |y|=1000 inward) for x in -115..226 and z in 68..320')
for z in (68, 150, 240, 320):
    for x in (-115, -40, 40, 120, 226):
        a=cast((x/100.0, 10.0, z/100.0), (0,-1,0)); b=cast((x/100.0, -10.0, z/100.0), (0,1,0))
        print('z%03d x%+04d  +y:%s  -y:%s'%(z,x,'none' if a is None else int(round(a[1])),'none' if b is None else int(round(b[1]))))
print('BACK outer hit x (cast from x=-1000 toward +X)')
for z in (68, 150, 240, 320):
    print('z%03d'%z, ' '.join(('none' if (h:=cast((-10.0,y/100.0,z/100.0),(1,0,0))) is None else str(int(round(h[0])))) for y in range(-300,301,60)))
print('FRONT outer hit x (cast from x=1000 toward -X), . = through doorway')
for z in (68, 150, 240, 320):
    print('z%03d'%z, ' '.join(('.' if (h:=cast((10.0,y/100.0,z/100.0),(-1,0,0))) is None else str(int(round(h[0])))) for y in range(-300,301,60)))
# D) sill profile: cast down from z=200 along y=0 and y=60, x 200..340
print('SILL z (cast down from z=250): rows y in -80..80 step 20, cols x 200..340 step 10')
for y in range(-80, 81, 20):
    print('Y%+04d '%y + ' '.join(('----' if (h:=cast((x/100.0,y/100.0,2.5),(0,0,-1))) is None else str(int(round(h[2])))) for x in range(200, 341, 10)))
print('PROBE_DONE')
