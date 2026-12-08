import bpy, json, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
targets = json.load(open(argv[0], encoding='utf-8'))['files']
for path in targets:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print('FILE ' + os.path.basename(path))
    try:
        if path.lower().endswith('.fbx'):
            bpy.ops.import_scene.fbx(filepath=path)
        else:
            bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        print('  IMPORT_FAIL ' + str(e))
        continue
    for ob in bpy.data.objects:
        dims = [round(v, 3) for v in ob.dimensions]
        loc = [round(v, 3) for v in ob.matrix_world.translation]
        rot = [round(v, 2) for v in ob.matrix_world.to_euler()]
        line = '  OBJ %s type=%s dims=%s loc=%s rot=%s' % (ob.name, ob.type, dims, loc, rot)
        if ob.type == 'MESH':
            me = ob.data
            line += ' verts=%d polys=%d mats=%d uv=%d' % (len(me.vertices), len(me.polygons), len(me.materials), len(me.uv_layers))
        if ob.type == 'ARMATURE':
            line += ' bones=%d' % len(ob.data.bones)
        print(line)
    for arm in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
        names = [b.name for b in arm.data.bones]
        print('  BONES ' + ','.join(names[:60]))
    for img in bpy.data.images:
        print('  IMG %s %dx%d' % (img.name, img.size[0], img.size[1]))
    for m in bpy.data.materials:
        print('  MAT ' + m.name)
print('DONE')