import bpy, math, sys
from pathlib import Path
from mathutils import Vector
OUT = Path(r'C:/Users/13083/.minimax/sessions/mvs_7626004a8c3a4bafb96cf7c50b71a9c2/workspace/hound')
fbx = sys.argv[sys.argv.index('--')+1]
texp = sys.argv[sys.argv.index('--')+2]
tag = sys.argv[sys.argv.index('--')+3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
obj = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
obj.parent = None
mat = bpy.data.materials.new('m'); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes.get('Principled BSDF')
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(texp)
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.9
obj.data.materials.clear(); obj.data.materials.append(mat)
for pl in obj.data.polygons: pl.use_smooth = True
bpy.context.view_layer.update()
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(12)
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
so.rotation_euler = (math.radians(52), 0, math.radians(38))
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.82, 0.80, 0.78, 1); bg.inputs[1].default_value = 0.9
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co_ = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co_); bpy.context.scene.camera = co_
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = False
sc.render.resolution_x = 1000; sc.render.resolution_y = 800; sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Standard'
ctr = Vector((0.26, 0.0, 0.50)); cam.ortho_scale = 0.62
views = {
  'side': Vector((0, 1, 0)),
  'front': Vector((1, 0, 0.05)),
  'q34': Vector((0.80, 0.60, 0.22)),
  'low': Vector((0.85, 0.35, -0.35)),
}
for name, d in views.items():
    d = d.normalized()
    co_.location = ctr - d * 6.0
    co_.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(OUT / ('%s_%s.png' % (tag, name)))
    bpy.ops.render.render(write_still=True)
print('SCARF_RENDER_DONE', tag, flush=True)
