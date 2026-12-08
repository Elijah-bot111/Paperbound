import bpy, bmesh, sys, json, math, os
from mathutils import Vector

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

def hexcol(h):
    h = h.lstrip('#')
    return tuple((int(h[k:k+2], 16) / 255.0) ** 2.2 for k in (0, 2, 4))

ob = None
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name == cfg['body_name']:
        ob = o
if ob is None:
    for o in bpy.data.objects:
        if o.type == 'MESH':
            ob = o
            break
print('BODY', ob.name)
me = ob.data
mw = ob.matrix_world

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
seen = set()
islands = []
for f in bm.faces:
    if f.index in seen:
        continue
    stack = [f]
    seen.add(f.index)
    comp = []
    while stack:
        cur = stack.pop()
        comp.append(cur)
        for v in cur.verts:
            for lf in v.link_faces:
                if lf.index not in seen:
                    seen.add(lf.index)
                    stack.append(lf)
    islands.append(comp)
vert_island = {}
for idx, comp in enumerate(islands):
    for f in comp:
        for v in f.verts:
            vert_island[v.index] = idx
print('ISLANDS', len(islands))

rig = None
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        rig = o
        break
deform = set(b.name for b in rig.data.bones if b.use_deform) if rig else set()

def categorize(n):
    n = n.lower()
    if any(k in n for k in ['hand', 'thumb', 'index', 'middle', 'ring', 'pinky']):
        return 'hand'
    if 'arm' in n:
        return 'arm'
    if 'thigh' in n or n.startswith('leg') or 'leg_' in n:
        return 'leg'
    if 'foot' in n or 'toes' in n:
        return 'foot'
    if 'head' in n or 'neck' in n:
        return 'head'
    return 'torso'

gcat = {}
for g in ob.vertex_groups:
    if g.name in deform:
        gcat[g.index] = categorize(g.name)

catw = []
for v in me.vertices:
    d = {}
    for ge in v.groups:
        c = gcat.get(ge.group)
        if c:
            d[c] = d.get(c, 0.0) + ge.weight
    catw.append(d)

def match(cond, p, cw, isl):
    if 'island' in cond and isl not in cond['island']:
        return False
    if 'island_not' in cond and isl in cond['island_not']:
        return False
    if 'zmin' in cond and p.z < cond['zmin']:
        return False
    if 'zmax' in cond and p.z > cond['zmax']:
        return False
    if 'ymin' in cond and p.y < cond['ymin']:
        return False
    if 'ymax' in cond and p.y > cond['ymax']:
        return False
    if 'xabs_max' in cond and abs(p.x) > cond['xabs_max']:
        return False
    if 'xabs_min' in cond and abs(p.x) < cond['xabs_min']:
        return False
    if 'xmin' in cond and p.x < cond['xmin']:
        return False
    if 'xmax' in cond and p.x > cond['xmax']:
        return False
    if 'cat' in cond and cw.get(cond['cat'], 0.0) < cond.get('min', 0.4):
        return False
    if 'cat_max' in cond:
        c, m = cond['cat_max']
        if cw.get(c, 0.0) > m:
            return False
    return True

island_colors = {int(k): hexcol(v) for k, v in cfg.get('island_colors', {}).items()}
rules = cfg['rules']
fallback = hexcol(cfg['fallback'])

attr = me.color_attributes.get('Col')
if attr is None:
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
used = {}
for v in me.vertices:
    p = mw @ v.co
    isl = vert_island.get(v.index, -1)
    if isl in island_colors:
        col = island_colors[isl]
        used['island'] = used.get('island', 0) + 1
    else:
        col = fallback
        for r in rules:
            if match(r['if'], p, catw[v.index], isl):
                col = hexcol(r['color'])
                used[r['name']] = used.get(r['name'], 0) + 1
                break
        else:
            used['fallback'] = used.get('fallback', 0) + 1
    attr.data[v.index].color = (col[0], col[1], col[2], 1.0)
me.color_attributes.active_color = attr
try:
    me.color_attributes.render_color_index = list(me.color_attributes).index(attr)
except Exception:
    pass
print('COLORED', json.dumps(used))
bm.free()

# UV unwrap
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
bpy.ops.object.mode_set(mode='OBJECT')
print('UV', len(me.uv_layers))

# bake
size = cfg.get('tex_size', 1024)
img = bpy.data.images.new('bake_img', size, size, alpha=False)
mat = bpy.data.materials.new('bake_mat')
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial')
emit = nt.nodes.new('ShaderNodeEmission')
att = nt.nodes.new('ShaderNodeAttribute')
att.attribute_name = 'Col'
ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
ao.samples = 16
ao.inputs['Distance'].default_value = 0.12
mix = nt.nodes.new('ShaderNodeMixRGB')
mix.blend_type = 'MULTIPLY'
mix.inputs['Fac'].default_value = 0.75
nt.links.new(att.outputs['Color'], mix.inputs['Color1'])
nt.links.new(ao.outputs['Color'], mix.inputs['Color2'])
nt.links.new(mix.outputs['Color'], emit.inputs['Color'])
nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = img
nt.nodes.active = tex
me.materials.clear()
me.materials.append(mat)

scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
scn.cycles.samples = 16
scn.render.bake.margin = 4
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = cfg['tex_out']
img.file_format = 'PNG'
img.save()
print('BAKED', cfg['tex_out'], os.path.getsize(cfg['tex_out']))

# final material with texture
mat2 = bpy.data.materials.new(cfg['mat_name'])
mat2.use_nodes = True
nt2 = mat2.node_tree
bsdf = nt2.nodes.get('Principled BSDF')
t2 = nt2.nodes.new('ShaderNodeTexImage')
t2.image = bpy.data.images.load(cfg['tex_out'])
nt2.links.new(t2.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.75
me.materials.clear()
me.materials.append(mat2)

# preview render with texture
scn.render.engine = 'BLENDER_WORKBENCH'
scn.render.resolution_x = 760
scn.render.resolution_y = 760
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'TEXTURE'
scn.display.shading.show_object_outline = True
cam_data = bpy.data.cameras.new('pt_cam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.35
cam = bpy.data.objects.new('pt_cam', cam_data)
scn.collection.objects.link(cam)
scn.camera = cam

def look_at(loc, target):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

for tag, loc in [('front', (0, -3, 0.5)), ('back', (0, 3, 0.5)), ('quarter', (-1.7, -2.4, 0.9))]:
    look_at(loc, (0, 0, 0.5))
    scn.render.filepath = cfg['shots'][tag]
    bpy.ops.render.render(write_still=True)
    print('SHOT', tag)

bpy.ops.wm.save_as_mainfile(filepath=cfg['out_blend'])
print('SAVED', cfg['out_blend'])
print('DONE')
