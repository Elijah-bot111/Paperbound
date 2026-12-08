import bpy, bmesh, json, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
outdir = cfg['out']; shots = cfg['shots']
os.makedirs(shots, exist_ok=True)
def analyse(bm):
    return dict(verts=len(bm.verts), faces=len(bm.faces),
                boundary=sum(1 for e in bm.edges if e.is_boundary),
                interior=sum(1 for e in bm.edges if len(e.link_faces) > 2),
                wire=sum(1 for e in bm.edges if e.is_wire),
                nonmanifold=sum(1 for e in bm.edges if not e.is_manifold))
for item in cfg['files']:
    name = item['name']
    bpy.ops.wm.open_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    ob = bpy.data.objects[name]; me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    before = analyse(bm)
    bedges = [e for e in bm.edges if e.is_boundary]
    res = bmesh.ops.holes_fill(bm, edges=bedges, sides=0)
    newf = res.get('faces', [])
    if newf:
        bmesh.ops.triangulate(bm, faces=newf)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    after = analyse(bm)
    print('MODEL %s filled=%d' % (name, len(newf)))
    print('  BEFORE ' + json.dumps(before))
    print('  AFTER  ' + json.dumps(after))
    bm.to_mesh(me); bm.free(); me.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + '_repaired.blend'))
    # render verification
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = False
    scene.render.resolution_x = 720; scene.render.resolution_y = 720
    world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
    cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'; scene.camera = cam
    views = [('head', Vector((0,-0.02,0.86)), 0.46, Vector((-0.6,-0.7,0.25))),
             ('headback', Vector((0,0.0,0.86)), 0.46, Vector((0.6,0.7,0.3))),
             ('full', Vector((0,0,0.5)), 1.25, Vector((-0.6,-0.7,0.2)))]
    for label, centre, scale, direction in views:
        cam_data.ortho_scale = scale
        d = direction.normalized()
        cam.location = centre + d*3.0
        cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = os.path.join(shots, 'fix_%s_%s.png' % (name, label))
        bpy.ops.render.render(write_still=True)
        print('  RENDER ' + scene.render.filepath)
print('DONE')