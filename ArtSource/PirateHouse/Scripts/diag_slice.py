import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
fbx, outdir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
src = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00003)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -.25 or v.co.z < .51], context='VERTS')
todo = set(bm.verts); parts = []
while todo:
    v = todo.pop(); g = {v}; q = [v]
    while q:
        v = q.pop()
        for e in v.link_edges:
            n = e.other_vert(v)
            if n in todo: todo.remove(n); q.append(n); g.add(n)
    parts.append(g)
parts.sort(key=len, reverse=True)
g = parts[0]
vs = list(g); look = {v: j for j, v in enumerate(vs)}
fs = {f for v in g for f in v.link_faces}
coords = [((v.co.x+.265)*267, (v.co.y+.406)*267, (v.co.z-.526)*267) for v in vs]
faces = [[look[v] for v in f.verts] for f in fs]
print('COARSE_VERTS', len(coords), 'FACES', len(faces), flush=True)
# 粗网格折痕分布
me0 = bpy.data.meshes.new('c'); me0.from_pydata(coords, [], faces); me0.update()
fn = np.array([p.normal[:] for p in me0.polygons])
ef = {}
for p in me0.polygons:
    vv = list(p.vertices)
    for k in range(len(vv)):
        a, b = vv[k], vv[(k+1) % len(vv)]
        ef.setdefault((min(a, b), max(a, b)), []).append(p.index)
ang = {}
for key, fl in ef.items():
    if len(fl) == 2:
        ang[key] = math.degrees(math.acos(float(np.clip(fn[fl[0]] @ fn[fl[1]], -1, 1))))
vals = np.array(list(ang.values()))
hist, edges = np.histogram(vals, bins=[0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 75, 90, 180])
print('COARSE_DIHEDRAL', ' '.join('%d:%d' % (edges[i], hist[i]) for i in range(len(hist))), flush=True)
# y=0 截面
me = bpy.data.meshes.new('body'); me.from_pydata(coords, [], faces); me.update()
o = bpy.data.objects.new('body', me); bpy.context.collection.objects.link(o)
mod = o.modifiers.new('s', 'SUBSURF'); mod.levels = 1
bpy.context.view_layer.objects.active = o
bpy.ops.object.modifier_apply(modifier=mod.name)
bm2 = bmesh.new(); bm2.from_mesh(o.data)
for y0 in (0.0, 6.0, -6.0, 12.0, -12.0):
    b3 = bm2.copy()
    geom = list(b3.verts) + list(b3.edges) + list(b3.faces)
    res = bmesh.ops.bisect_plane(b3, geom=geom, dist=0.0005, plane_co=Vector((0, y0, 0)), plane_no=Vector((0, 1, 0)), clear_inner=False, clear_outer=False)
    pts = [v.co.copy() for v in res['geom_cut'] if isinstance(v, bmesh.types.BMVert)]
    sel = [p for p in pts if 0 <= p.x <= 75 and 15 <= p.z <= 100]
    sel.sort(key=lambda p: (p.z, p.x))
    print('SLICE y=%+.0f n=%d' % (y0, len(sel)), flush=True)
    print('   ' + ' '.join('(%.1f,%.1f)' % (p.x, p.z) for p in sel), flush=True)
    b3.free()
bm2.free()
# Pointiness 渲染
mat = bpy.data.materials.new('pt'); mat.use_nodes = True
nt = mat.node_tree
for nd in list(nt.nodes): nt.nodes.remove(nd)
geo = nt.nodes.new('ShaderNodeNewGeometry')
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.6, 1)
ramp.color_ramp.elements[1].position = 0.58; ramp.color_ramp.elements[1].color = (0.9, 0.2, 0.1, 1)
em = nt.nodes.new('ShaderNodeEmission')
out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(geo.outputs['Pointiness'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
o.data.materials.append(mat)
for p in o.data.polygons: p.use_smooth = True
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.5, 0.5, 0.5, 1); bg.inputs[1].default_value = 1.0
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((32.0, 0.0, 56.0)); cam.ortho_scale = 52.0
for name, dv in (('q34', Vector((-0.70, 0.62, 0.10))), ('front', Vector((-1, 0.0, 0.08)))):
    dvv = dv.normalized()
    co_.location = ctr - dvv * 300.0
    co_.rotation_euler = dvv.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(Path(outdir) / ('pt_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('SLICE_DONE', flush=True)
