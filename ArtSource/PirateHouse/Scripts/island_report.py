import bpy, bmesh, sys, json, colorsys, os
from mathutils import Vector

argv = sys.argv
i = argv.index('--')
cfg = json.load(open(argv[i+1], encoding='utf-8'))

ob = None
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name == cfg['body_name']:
        ob = o
if ob is None:
    for o in bpy.data.objects:
        if o.type == 'MESH':
            ob = o
            break
print('BODY', ob.name, len(ob.data.vertices), len(ob.data.polygons))

bm = bmesh.new()
bm.from_mesh(ob.data)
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

mw = ob.matrix_world
rows = []
for idx, comp in enumerate(islands):
    vset = set()
    area = 0.0
    for f in comp:
        vset.update(v.index for v in f.verts)
        area += f.calc_area()
    pts = [mw @ bm.verts[i].co for i in vset]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    cx = sum(xs)/len(xs); cy = sum(ys)/len(ys); cz = sum(zs)/len(zs)
    rows.append({'id': idx, 'verts': len(vset), 'faces': len(comp), 'area': round(area, 5),
                 'lo': [round(min(xs),3), round(min(ys),3), round(min(zs),3)],
                 'hi': [round(max(xs),3), round(max(ys),3), round(max(zs),3)],
                 'c': [round(cx,3), round(cy,3), round(cz,3)]})
rows.sort(key=lambda r: -r['area'])
json.dump(rows, open(cfg['report'], 'w', encoding='utf-8'), indent=1)
print('ISLANDS', len(rows))
for r in rows:
    print('ISL %2d faces=%5d area=%.4f lo=%s hi=%s c=%s' % (r['id'], r['faces'], r['area'], r['lo'], r['hi'], r['c']))

me = ob.data
attr = me.color_attributes.get('isl_col')
if attr is None:
    attr = me.color_attributes.new('isl_col', 'FLOAT_COLOR', 'POINT')
for r in rows:
    pass
vcol = {}
for idx, comp in enumerate(islands):
    hue = ((idx * 47) % 360) / 360.0
    col = colorsys.hsv_to_rgb(hue, 0.8, 0.95)
    for f in comp:
        for v in f.verts:
            vcol[v.index] = col
for v in me.vertices:
    c = vcol.get(v.index, (1, 0, 1))
    attr.data[v.index].color = (c[0], c[1], c[2], 1.0)
me.color_attributes.active_color = attr
try:
    me.color_attributes.render_color_index = list(me.color_attributes).index(attr)
except Exception:
    pass

scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
scn.render.resolution_x = 760
scn.render.resolution_y = 760
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'VERTEX'
scn.display.shading.show_object_outline = True
cam_data = bpy.data.cameras.new('isl_cam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.35
cam = bpy.data.objects.new('isl_cam', cam_data)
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
    print('SHOT', tag, cfg['shots'][tag])
print('DONE')
