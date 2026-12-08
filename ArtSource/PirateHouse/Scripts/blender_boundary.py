import bpy, bmesh, json, sys, os, math
from mathutils import Vector, Matrix
from collections import Counter
argv = sys.argv[sys.argv.index('--')+1:]
cfg = json.load(open(argv[0], encoding='utf-8'))
name = cfg['name']; shots = cfg['shots']
bpy.ops.wm.open_mainfile(filepath=os.path.join(cfg['out'], name + '_repaired.blend'))
ob = bpy.data.objects[name]; me = ob.data
bm = bmesh.new(); bm.from_mesh(me)
bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
bedges = [e for e in bm.edges if e.is_boundary]
cnt = Counter()
for e in bedges:
    for v in e.verts: cnt[v.index] += 1
print('BOUNDARY edges=%d verts=%d degree_hist=%s' % (len(bedges), len(cnt), dict(Counter(cnt.values()))))
print('  edges_without_face=%d' % len([e for e in bedges if not e.link_faces]))
adj = {}
for e in bedges:
    for v in e.verts: adj.setdefault(v.index, []).append(e)
used = set(); groups = []
for e in bedges:
    if e.index in used: continue
    stack=[e]; used.add(e.index); g=[]
    while stack:
        c=stack.pop(); g.append(c)
        for v in c.verts:
            for n in adj[v.index]:
                if n.index not in used: used.add(n.index); stack.append(n)
    groups.append(g)
for i, g in enumerate(groups):
    vs = set()
    for e in g: vs.update(v.index for v in e.verts)
    pts = [bm.verts[k].co for k in vs]
    per = sum(e.calc_length() for e in g)
    lo = [round(min(p[k] for p in pts),3) for k in range(3)]
    hi = [round(max(p[k] for p in pts),3) for k in range(3)]
    deg = Counter(len(adj[k]) for k in vs)
    print('  GROUP%d edges=%d verts=%d per=%.4f lo=%s hi=%s deg=%s' % (i, len(g), len(vs), per, lo, hi, dict(deg)))
# highlight mesh
hm = bpy.data.meshes.new('HL'); hb = bmesh.new()
for e in bedges:
    a = e.verts[0].co; b = e.verts[1].co; d = b - a; L = d.length
    if L < 1e-9: continue
    rot = d.to_track_quat('Z','Y').to_matrix().to_4x4()
    bmesh.ops.create_cube(hb, size=1.0, matrix=Matrix.Translation((a+b)/2) @ rot @ Matrix.Diagonal((0.004,0.004,L,1)))
hb.to_mesh(hm); hb.free()
ho = bpy.data.objects.new('HL', hm); bpy.context.scene.collection.objects.link(ho)
mat = bpy.data.materials.new('Red'); mat.use_nodes = True
nt = mat.node_tree; em = nt.nodes.new('ShaderNodeEmission')
em.inputs[0].default_value = (1,0,0,1); em.inputs[1].default_value = 6.0
nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
hm.materials.append(mat)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = False
scene.render.resolution_x = 720; scene.render.resolution_y = 720
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.62,0.62,0.66,1)
cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam)
cam_data.type = 'ORTHO'; scene.camera = cam; cam_data.ortho_scale = 0.5
centre = Vector((0, 0, 0.89))
for label, direction in [('back', Vector((0.6,0.7,0.3))), ('front', Vector((-0.5,-0.7,0.25))), ('top', Vector((0.01,0.01,1)))] :
    d = direction.normalized()
    cam.location = centre + d*3.0
    cam.rotation_euler = (centre-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = os.path.join(shots, 'hl_%s_%s.png' % (name, label))
    bpy.ops.render.render(write_still=True)
print('DONE')