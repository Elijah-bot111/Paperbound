import bpy, bmesh, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']; shots = cfg['shots']; depth = cfg['depth']
for item in cfg['files']:
    name = item['name']
    bpy.ops.wm.open_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    ob = bpy.data.objects[name]; me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.normal_update()
    bedges = [e for e in bm.edges if e.is_boundary]
    b0 = len(bedges)
    if b0:
        orig = {}
        for e in bedges:
            for v in e.verts:
                orig[(round(v.co.x,6), round(v.co.y,6), round(v.co.z,6))] = v.normal.copy()
        res = bmesh.ops.extrude_edge_only(bm, edges=bedges)
        newverts = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        moved = 0
        for v in newverts:
            key = (round(v.co.x,6), round(v.co.y,6), round(v.co.z,6))
            n = orig.get(key)
            if n is None: continue
            v.co = v.co - n * depth
            moved += 1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        print('MODEL %s skirt: boundary_edges=%d new_verts=%d moved=%d' % (name, b0, len(newverts), moved))
    else:
        print('MODEL %s skirt: nothing to do' % name)
    bm.to_mesh(me); bm.free(); me.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = False
    scene.render.resolution_x = 720; scene.render.resolution_y = 720
    world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
    cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'; scene.camera = cam
    for label, centre, scale, direction in [('back', Vector((0,0,0.89)), 0.5, Vector((0.6,0.7,0.3))),
                                          ('front', Vector((0,-0.02,0.89)), 0.5, Vector((-0.5,-0.7,0.25))),
                                          ('top', Vector((0,0,0.89)), 0.5, Vector((0.01,0.01,1)))] :
        cam_data.ortho_scale = scale
        d = direction.normalized()
        cam.location = centre + d*3.0
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = os.path.join(shots, 'skirt_%s_%s.png' % (name, label))
        bpy.ops.render.render(write_still=True)
print('DONE')