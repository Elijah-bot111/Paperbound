import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src = argv[0]
outdir = argv[1]
blendpath = argv[2]
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
src_ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = src_ob.data
src_mat = me.materials[0]

nv = len(me.vertices)
co = np.empty(nv * 3, dtype=np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(nv, 3).astype(np.float64)
mw = np.array(src_ob.matrix_world, dtype=np.float64)
co = co @ mw[:3, :3].T + mw[:3, 3]

nf = len(me.polygons)
ls = np.empty(nf, dtype=np.int32); me.polygons.foreach_get('loop_start', ls)
lt = np.empty(nf, dtype=np.int32); me.polygons.foreach_get('loop_total', lt)
assert (lt == 3).all(), 'not all triangles'
assert np.array_equal(ls, np.arange(nf, dtype=np.int32) * 3), 'loops not sequential'
loop_v = np.empty(nf * 3, dtype=np.int32); me.loops.foreach_get('vertex_index', loop_v)
tri = loop_v.reshape(nf, 3).astype(np.int64)
uv = np.empty(nf * 3 * 2, dtype=np.float32); me.uv_layers[0].data.foreach_get('uv', uv)
uv = uv.reshape(nf, 3, 2)
cent = co[tri].mean(axis=1)
print('SRC verts=%d faces=%d' % (nv, nf))

e0 = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
e1 = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
parent = np.arange(nv)
while True:
    p0 = parent[e0]; p1 = parent[e1]
    m = p0 != p1
    if not m.any():
        break
    lo = np.minimum(p0[m], p1[m]); hi = np.maximum(p0[m], p1[m])
    np.minimum.at(parent, hi, lo)
    while True:
        pp = parent[parent]
        if np.array_equal(pp, parent):
            break
        parent = pp
uniq, inv = np.unique(parent, return_inverse=True)
nc = len(uniq)
cmin = np.full((nc, 3), 1e9); cmax = np.full((nc, 3), -1e9)
np.minimum.at(cmin, inv, co)
np.maximum.at(cmax, inv, co)
comp_of_f = inv[tri[:, 0]]
fmin = cmin[comp_of_f]; fmax = cmax[comp_of_f]
print('COMPONENTS %d' % nc)

PORCH = (fmin[:, 0] < -0.20) & (fmax[:, 2] < 0.25)
FRONTPLAT = (fmin[:, 0] > 0.30) & (fmax[:, 0] > 0.352) & (fmax[:, 2] < 0.26) & (fmax[:, 1] < -0.20)
yc = -0.005
zz = cent[:, 2]
half = np.where(zz <= 0.28, 0.110, np.sqrt(np.maximum(0.0, 0.110 ** 2 - (zz - 0.28) ** 2)))
DOOR = (cent[:, 0] < 0.308) & (cent[:, 0] > 0.27) & (zz > 0.085) & (zz < 0.392) & (np.abs(cent[:, 1] - yc) < half)
DOORL = DOOR & (cent[:, 1] < 0.001)
DOORR = DOOR & (cent[:, 1] >= 0.001)
POSTCOMP = (cmin[:, 0] > -0.175) & (cmax[:, 0] < -0.120) & (cmin[:, 1] > 0.285) & (cmax[:, 1] < 0.375) & (cmax[:, 2] < 0.215) & ((cmax[:, 1] - cmin[:, 1]) < 0.08)
STRAY_F = POSTCOMP[comp_of_f]
print('STRAY post components=%d faces=%d' % (int(POSTCOMP.sum()), int(STRAY_F.sum())))
HOUSE = ~(PORCH | FRONTPLAT | DOOR | STRAY_F)

BAND = HOUSE & (cent[:, 0] > -0.20) & (cent[:, 0] < -0.13) & (cent[:, 1] > -0.32) & (cent[:, 1] < 0.40) & (cent[:, 2] > 0.078) & (cent[:, 2] < 0.165)
print('BAND faces=%d' % int(BAND.sum()))

def bbox(mask):
    if mask.sum() == 0:
        return None
    sub = cent[mask]
    return [round(float(v), 4) for v in sub.min(0)] + [round(float(v), 4) for v in sub.max(0)]
for nm, mk in (('PORCH', PORCH), ('FRONTPLAT', FRONTPLAT), ('DOORL', DOORL), ('DOORR', DOORR), ('HOUSE', HOUSE)):
    print('GROUP %-10s faces=%-9d bbox=%s' % (nm, int(mk.sum()), bbox(mk)))

TX, TY, TZ = 0.189, 0.040, 0.0
def porch_xf(p):
    q = p.copy()
    q[:, 0] = -p[:, 0] + TX
    q[:, 1] = -p[:, 1] + TY
    q[:, 2] = p[:, 2] + TZ
    return q

def subset_from(vco_arr, faces_arr, uv_arr, mask):
    faces = faces_arr[mask]
    uvs = uv_arr[mask]
    used = np.unique(faces)
    remap = np.full(vco_arr.shape[0], -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return vco_arr[used], remap[faces], uvs

def make_mesh(name, vco, faces, uvs, mat, origin=None):
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(vco))
    m.vertices.foreach_set('co', vco.astype(np.float32).ravel())
    m.loops.add(len(faces) * 3)
    m.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    m.polygons.add(len(faces))
    m.polygons.foreach_set('loop_start', np.arange(len(faces), dtype=np.int32) * 3)
    m.polygons.foreach_set('loop_total', np.full(len(faces), 3, dtype=np.int32))
    m.update(calc_edges=True)
    uvl = m.uv_layers.new(name='UVMap')
    uvl.data.foreach_set('uv', uvs.astype(np.float32).ravel())
    m.materials.append(mat)
    ob = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(ob)
    if origin is not None:
        ob.location = origin
    return ob

def add_copy(v_arr, f_arr, uv_arr, mask, dy=0.0, dz=0.0, dx=0.0, flatten=0.0, tag=''):
    sf = f_arr[mask]; suv = uv_arr[mask]
    if len(sf) == 0:
        print('COPY %s: no source faces' % tag)
        return v_arr, f_arr, uv_arr
    used = np.unique(sf)
    remap = np.full(len(v_arr), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    base = len(v_arr)
    fv = v_arr[used].copy()
    if flatten > 0.0:
        zb = np.floor(fv[:, 2] / 0.02).astype(np.int64)
        for b in np.unique(zb):
            sel = zb == b
            m = fv[sel, 0].mean()
            fv[sel, 0] = m + (fv[sel, 0] - m) * (1.0 - flatten)
    fv[:, 0] += dx; fv[:, 1] += dy; fv[:, 2] += dz
    print('COPY %s faces=%d' % (tag, len(sf)))
    return (np.concatenate([v_arr, fv]),
            np.concatenate([f_arr, remap[sf] + base]),
            np.concatenate([uv_arr, suv]))

hv, hf, huv = subset_from(co, tri, uv, HOUSE)

# back wall base: mirror the band above it, extended upward and tucked 2.5 mm inside
bf_co = co.copy()
bf_co[:, 2] = 0.158 - bf_co[:, 2]
bf_co[:, 0] += 0.002
bidx = np.flatnonzero(BAND)
bf_tri = tri[bidx][:, ::-1]
bf_uv = uv[bidx][:, ::-1, :]
bv, bf, buv = subset_from(bf_co, bf_tri, bf_uv, np.ones(len(bf_tri), dtype=bool))
allv = np.concatenate([hv, bv])
allf = np.concatenate([hf, bf + len(hv)])
alluv = np.concatenate([huv, buv])
print('HOUSE+patch faces=%d' % len(allf))

def region_count(v_arr, f_arr, y0, y1, z0, z1, xmax=-0.15):
    c = v_arr[f_arr].mean(axis=1)
    m = (c[:, 0] < xmax) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    return int(m.sum())
print('HOLE faces before fill=%d' % region_count(allv, allf, -0.135, -0.035, 0.04, 0.13))

# fill the back wall hole with a flattened copy of the intact wall to its right
hc = allv[allf].mean(axis=1)
SRC = (hc[:, 0] < -0.15) & (hc[:, 1] > -0.02) & (hc[:, 1] < 0.16) & (hc[:, 2] > 0.0) & (hc[:, 2] < 0.15)
allv, allf, alluv = add_copy(allv, allf, alluv, SRC, dy=-0.17, dx=0.006, flatten=0.8, tag='backwall-hole')
print('HOLE faces after fill=%d' % region_count(allv, allf, -0.135, -0.035, 0.04, 0.13))

# fill the hole in the back-left corner post with a copy of the post from just above
hc = allv[allf].mean(axis=1)
POST = (hc[:, 0] < -0.14) & (hc[:, 1] > -0.27) & (hc[:, 1] < -0.20) & (hc[:, 2] > 0.17) & (hc[:, 2] < 0.25)
allv, allf, alluv = add_copy(allv, allf, alluv, POST, dz=-0.05, dx=0.002, tag='timber-post-hole')

# the base course at the back +Y corner was never generated; extend the main wall base into it
hc = allv[allf].mean(axis=1)
BASE = (hc[:, 0] < -0.15) & (hc[:, 1] > 0.13) & (hc[:, 1] < 0.25) & (hc[:, 2] > 0.0) & (hc[:, 2] < 0.095)
allv, allf, alluv = add_copy(allv, allf, alluv, BASE, dy=0.115, dx=0.002, tag='posY-base')

print('HOUSE final faces=%d' % len(allf))

def omap(v_arr, f_arr, tag, x_lo, x_hi, y0, y1, z0, z1, step):
    c = v_arr[f_arr].mean(axis=1)
    m = (c[:, 0] > x_lo) & (c[:, 0] < x_hi)
    ny = int(round((y1 - y0) / step)); nz = int(round((z1 - z0) / step))
    grid = np.zeros((nz, ny), dtype=np.int32)
    iy = ((c[m, 1] - y0) / step).astype(np.int64)
    iz = ((c[m, 2] - z0) / step).astype(np.int64)
    ok = (iy >= 0) & (iy < ny) & (iz >= 0) & (iz < nz)
    np.add.at(grid, (iz[ok], iy[ok]), 1)
    print('MAP %s x[%.3f,%.3f] cols=y %.2f..%.2f' % (tag, x_lo, x_hi, y0, y1))
    hdr = ''.join(('%d' % (int(round(abs(y0 + i * step) * 100)) % 10)) for i in range(ny))
    print('     ' + hdr)
    for r in range(nz - 1, -1, -1):
        row = ''.join('.' if grid[r, c] == 0 else ('+' if grid[r, c] < 3 else '#') for c in range(ny))
        print('%5.3f %s' % (z0 + r * step, row))
omap(allv, allf, 'V5-back-outer', -0.26, -0.15, -0.50, 0.50, 0.0, 0.25, 0.01)

house = make_mesh('House', allv, allf, alluv, src_mat)
pv, pf, puv = subset_from(co, tri, uv, PORCH)
porch = make_mesh('Porch', porch_xf(pv), pf, puv, src_mat)
HL = (0.295, -0.115, 0.0)
HR = (0.295, 0.105, 0.0)
dlv, dlf, dluv = subset_from(co, tri, uv, DOORL)
doorL = make_mesh('DoorL', dlv - np.array(HL), dlf, dluv, src_mat, origin=HL)
drv, drf, druv = subset_from(co, tri, uv, DOORR)
doorR = make_mesh('DoorR', drv - np.array(HR), drf, druv, src_mat, origin=HR)
bpy.data.objects.remove(src_ob, do_unlink=True)
print('BUILT ok  house faces=%d porch=%d doorL=%d doorR=%d' % (len(allf), len(pf), len(dlf), len(drf)))

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = 900
scene.render.resolution_y = 900
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
if bg is None:
    bg = world.node_tree.nodes.new('ShaderNodeBackground')
    out = world.node_tree.nodes.get('World Output') or world.node_tree.nodes.new('ShaderNodeOutputWorld')
    world.node_tree.links.new(bg.outputs[0], out.inputs[0])
bg.inputs[0].default_value = (0.62, 0.62, 0.66, 1)
bg.inputs[1].default_value = 1.2
cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def bounds(objs):
    lo = np.array([1e9] * 3); hi = np.array([-1e9] * 3)
    for o in objs:
        m = np.array(o.matrix_world, dtype=np.float64)
        c = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get('co', c)
        c = c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        lo = np.minimum(lo, c.min(0)); hi = np.maximum(hi, c.max(0))
    return lo, hi

def shoot(tag, objs, views, margin=1.2, focus=None):
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in objs
    lo, hi = bounds(objs)
    centre = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    size = float(max(hi - lo))
    if focus is not None:
        centre = Vector(focus[0]); size = float(focus[1])
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = size * margin
    for label, d in views:
        d = Vector(d).normalized()
        cam.location = centre + d * size * 3
        cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(outdir, '%s_%s.png' % (tag, label))
        bpy.ops.render.render(write_still=True)
        print('RENDER ' + scene.render.filepath)

objs = [house, porch, doorL, doorR]
shoot('v5', objs, [('back', (-1, -0.4, 0.35)), ('front', (1, -0.35, 0.35))])
shoot('v5', [house], [('posY', (-1, 0, 0.05))], margin=1.0, focus=((-0.17, 0.33, 0.12), 0.34))
shoot('v5', [house], [('negY', (-1, 0, 0.05))], margin=1.0, focus=((-0.17, -0.33, 0.12), 0.34))
shoot('v5', [house], [('seam', (-1, 0, 0.0))], margin=1.0, focus=((-0.17, -0.05, 0.07), 0.30))

bpy.ops.wm.save_as_mainfile(filepath=blendpath)
print('SURGERY_DONE')