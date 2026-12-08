import bpy, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']
for path in cfg['files']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.lower().endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    tag = os.path.splitext(os.path.basename(path))[0]
    print('FILE ' + tag)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for ob in meshes:
        me = ob.data
        print('  UV layers=%d color_attrs=%d' % (len(me.uv_layers), len(me.color_attributes)))
        for ca in me.color_attributes:
            print('    COLOR %s domain=%s type=%s' % (ca.name, ca.domain, ca.data_type))
        for mat in me.materials:
            if not mat: continue
            print('    MAT %s nodes=%s' % (mat.name, mat.use_nodes))
            if mat.use_nodes:
                for n in mat.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        bc = n.inputs['Base Color']
                        val = bc.default_value[:] if hasattr(bc, 'default_value') else None
                        linked = bc.is_linked
                        print('      BSDF base_color=%s linked=%s' % ([round(v,3) for v in val] if val else None, linked))
                    if n.type == 'TEX_IMAGE':
                        print('      TEX_IMAGE %s' % (n.image.name if n.image else 'none'))
    # world bounds
    bpy.context.view_layer.update()
    lo = Vector((1e9,1e9,1e9)); hi = Vector((-1e9,-1e9,-1e9))
    for ob in meshes:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            lo = Vector((min(lo.x,w.x),min(lo.y,w.y),min(lo.z,w.z)))
            hi = Vector((max(hi.x,w.x),max(hi.y,w.y),max(hi.z,w.z)))
    print('  BOUNDS lo=%s hi=%s' % ([round(v,3) for v in lo],[round(v,3) for v in hi]))
    centre = (lo+hi)/2; size = max((hi-lo).x,(hi-lo).y,(hi-lo).z)
    # render setup
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = size*1.25
    for label, direction in (('front', Vector((0,-1,0))), ('quarter', Vector((-0.7,-0.7,0.25))), ('side', Vector((1,0,0)))):
        d = direction.normalized()
        cam.location = centre + d*size*3
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.camera = cam
        scene.render.filepath = os.path.join(outdir, 'insp_%s_%s.png' % (tag, label))
        bpy.ops.render.render(write_still=True)
        print('  RENDER ' + scene.render.filepath)
print('DONE')