import bpy, sys, bmesh, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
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
me = bpy.data.meshes.new('body'); me.from_pydata(coords, [], faces); me.update()
o = bpy.data.objects.new('body', me); bpy.context.collection.objects.link(o)
mod = o.modifiers.new('s', 'SUBSURF'); mod.levels = 1
bpy.context.view_layer.objects.active = o
bpy.ops.object.modifier_apply(modifier=mod.name)
bm.free()
me = o.data
co = np.array([v.co[:] for v in me.vertices], dtype=float)
bvh = BVHTree.FromPolygons([tuple(p) for p in co], [tuple(p.vertices) for p in me.polygons])
# 颈部径向轮廓：沿若干方向扫描
axis = Vector((0.86, 0.0, 0.5)).normalized(); c = Vector((30.0, -1.0, 63.0))
a = axis.cross(Vector((0, 1, 0))).normalized(); b = axis.cross(a).normalized()
print('AXIS', tuple(round(v, 3) for v in axis), 'A', tuple(round(v, 3) for v in a), 'B', tuple(round(v, 3) for v in b), flush=True)
print('PROFILE t: ' + ' '.join('%5.0f' % t for t in range(-26, 27, 4)), flush=True)
for name, ang in (('front', 0.0), ('side-', 90.0), ('back', 180.0), ('side+', 270.0)):
    th = math.radians(ang)
    d = (a * math.cos(th) + b * math.sin(th)).normalized()
    row = []
    for t in range(-26, 27, 4):
        o_ = c + axis * t
        hit, nrm, idx, dist = bvh.ray_cast(o_ + d * 60.0, -d, 60.0)
        row.append(60.0 - dist if hit else 0.0)
    print('PROFILE %-6s ' % name + ' '.join('%5.1f' % v for v in row), flush=True)
mat = bpy.data.materials.new('clay'); mat.use_nodes = True
bs = mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value = (0.78, 0.76, 0.73, 1); bs.inputs['Roughness'].default_value = 0.8
me.materials.append(mat)
for p in me.polygons: p.use_smooth = True
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.9, 0.9, 0.9, 1); bg.inputs[1].default_value = 0.35
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.0; sun.angle = 0.12
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((32.0, 0.0, 56.0)); cam.ortho_scale = 46.0
views = (('side', Vector((0, 1, 0)), Vector((0.9, 0.2, 0.5))),
         ('q34', Vector((-0.70, 0.62, 0.10)), Vector((0.8, -0.5, 0.6))),
         ('front', Vector((-1, 0.0, 0.08)), Vector((0.2, 0.9, 0.5))),
         ('back', Vector((0.70, 0.62, 0.25)), Vector((0.3, -0.6, 0.8))))
for name, dv, lv in views:
    dvv = dv.normalized()
    co_.location = ctr - dvv * 300.0
    co_.rotation_euler = dvv.to_track_quat('-Z', 'Y').to_euler()
    so.rotation_euler = (-lv.normalized()).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(Path(outdir) / ('clay_' + name + '.png'))
    bpy.ops.render.render(write_still=True)
print('CLAY_DONE', flush=True)
