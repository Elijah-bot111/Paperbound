import bpy, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
shots = cfg['shots']; os.makedirs(shots, exist_ok=True)
for item in cfg['files']:
    path = item['path']; tag = item['tag']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print('FILE ' + tag)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    total = 0
    for ob in meshes:
        me = ob.data
        total += len(me.polygons)
        print('  OBJ %-40s dims=%s loc=%s polys=%d mats=%d uv=%d' % (ob.name[:40],
            [round(v,3) for v in ob.dimensions], [round(v,3) for v in ob.matrix_world.translation],
            len(me.polygons), len(me.materials), len(me.uv_layers)))
    print('  TOTAL objects=%d polys=%d' % (len(meshes), total))
    for img in bpy.data.images:
        if img.size[0] > 0:
            print('  IMG %s %dx%d' % (img.name[:50], img.size[0], img.size[1]))
    bpy.context.view_layer.update()
    lo = Vector((1e9,1e9,1e9)); hi = Vector((-1e9,-1e9,-1e9))
    for ob in meshes:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            lo = Vector((min(lo.x,w.x),min(lo.y,w.y),min(lo.z,w.z)))
            hi = Vector((max(hi.x,w.x),max(hi.y,w.y),max(hi.z,w.z)))
    print('  BOUNDS lo=%s hi=%s' % ([round(v,3) for v in lo],[round(v,3) for v in hi]))
    centre = (lo+hi)/2; size = max(hi.x-lo.x, hi.y-lo.y, hi.z-lo.z)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 24; scene.cycles.use_denoising = False
    scene.render.resolution_x = 800; scene.render.resolution_y = 800
    world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 1.2
    cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = size*1.2; scene.camera = cam
    for label, direction in [('quarter', Vector((-0.7,-0.7,0.45))), ('top', Vector((0.01,0.01,1))), ('front', Vector((0,-1,0.15)))] :
        d = direction.normalized()
        cam.location = centre + d*size*3
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = os.path.join(shots, 'glb_%s_%s.png' % (tag, label))
        bpy.ops.render.render(write_still=True)
print('DONE')