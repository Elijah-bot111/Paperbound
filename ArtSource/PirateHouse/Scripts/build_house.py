"""程序化搭建强盗屋：外壳 / 室内 / 门扇 / 道具 / 院子 / 地面。

坐标一律用 UE 空间（X 进屋方向，Y 向右，Z 向上，单位米），内部按 flip_y 把 Y 取反成
Blender 空间。房屋原点在门槛中心、地面高度。

每个网格组：按部件写入顶点色 -> Smart UV -> Cycles 烘焙（顶点色 x AO -> EMIT）-> PNG，
再指派带贴图的材质并导出 FBX。
"""
import bpy, bmesh, math, json, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv
cfg = json.load(open(argv[argv.index('--') + 1], encoding='utf-8'))
OUT = cfg['out_dir']
FLIP = cfg.get('flip_y', True)
random.seed(cfg.get('seed', 11))
os.makedirs(OUT, exist_ok=True)
# 出厂场景自带的立方体、灯和相机不参与建模。
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def hexcol(h):
    h = h.lstrip('#')
    return tuple((int(h[k:k + 2], 16) / 255.0) ** 2.2 for k in (0, 2, 4))


PAL = dict(
    plaster='#e9dcc0', plaster_shade='#d8c9a6', plaster_warm='#f0e2c4', plaster_in='#e4d2b0',
    timber='#6f472c', timber_dark='#4b2e1d', timber_light='#8c5d39',
    plank='#96693f', plank_alt='#855b35', plank_dark='#6f4a2c', plank_light='#a87a4c',
    roof='#8a3b2c', roof_alt='#783226', roof_dark='#5e261c',
    stone='#9a9488', stone_alt='#857f73', stone_dark='#6a655c',
    iron='#2b2a2e', gold='#dba93a', gold_dark='#b0812a',
    curtain='#a8232c', curtain_alt='#8c1b24', curtain_dark='#6e141c',
    carpet='#8f1f2b', carpet_dark='#6f1620', star='#e2b84c',
    hay='#cda94f', hay_dark='#a88438', cloth='#d9cfb6', rope='#b39a6b',
    ember='#ff8a3a', ember_dark='#c9411f', glass='#f4d58a', glass_cool='#a9c6d6',
    grass='#7f9a4a', grass_alt='#6f8a42', grass_dark='#5c7538', dirt='#b28c60', dirt_dark='#96734c',
    bottle='#3f6b4a', sack='#b9a67e',
)


def P(x, y, z):
    return Vector((x, -y if FLIP else y, z))


def add_prism(bm, pts, a0, a1, axis):
    def mk(p, a):
        if axis == 'x':
            return (a, p[0], p[1])
        if axis == 'y':
            return (p[0], a, p[1])
        return (p[0], p[1], a)
    va = [bm.verts.new(mk(p, a0)) for p in pts]
    vb = [bm.verts.new(mk(p, a1)) for p in pts]
    faces = [bm.faces.new(va), bm.faces.new(list(reversed(vb)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((va[i], vb[i], vb[j], va[j])))
    return faces


class Group:
    def __init__(self, name, tex, ao_dist=0.6, ao_fac=0.75):
        self.name = name
        self.tex = tex
        self.ao_dist = ao_dist
        self.ao_fac = ao_fac
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new('Col')
        self.obj = None

    # ---- low level -------------------------------------------------
    def _faces_of(self, verts):
        faces = set()
        for v in verts:
            for f in v.link_faces:
                faces.add(f)
        return list(faces)

    def _paint(self, faces, color, jit=0.0):
        c = hexcol(color) if isinstance(color, str) else color
        if jit:
            k = 1.0 + random.uniform(-jit, jit)
            c = (min(1.0, c[0] * k), min(1.0, c[1] * k), min(1.0, c[2] * k))
        for f in faces:
            for l in f.loops:
                l[self.col] = (c[0], c[1], c[2], 1.0)

    def _finish(self, faces, color, jit=0.0, drop=''):
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        self.bm.normal_update()
        self._paint(faces, color, jit)
        if drop:
            dirs = {'+x': Vector((1, 0, 0)), '-x': Vector((-1, 0, 0)), '+y': Vector((0, 1, 0)),
                    '-y': Vector((0, -1, 0)), '+z': Vector((0, 0, 1)), '-z': Vector((0, 0, -1))}
            kill = []
            for f in faces:
                for d in drop.split(','):
                    if f.normal.dot(dirs[d.strip()]) > 0.99:
                        kill.append(f)
                        break
            if kill:
                bmesh.ops.delete(self.bm, geom=kill, context='FACES')

    # ---- primitives (UE coords) ------------------------------------
    def box(self, x0, x1, y0, y1, z0, z1, color, jit=0.0, drop=''):
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = (-y1, -y0) if FLIP else (y0, y1)
        ya, yb = min(ya, yb), max(ya, yb)
        za, zb = min(z0, z1), max(z0, z1)
        M = Matrix.Translation(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2)) @ \
            Matrix.Diagonal((xb - xa, yb - ya, zb - za, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self._finish(self._faces_of(res['verts']), color, jit, drop)

    def beam(self, p0, p1, w, h, color, jit=0.0, drop=''):
        a = P(*p0)
        b = P(*p1)
        d = b - a
        M = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ \
            Matrix.Diagonal((w, h, d.length, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self._finish(self._faces_of(res['verts']), color, jit, drop)

    def cyl(self, c, r, h, color, axis='z', seg=18, r2=None, jit=0.0, drop='', scale=None):
        rot = Matrix.Identity(4)
        if axis == 'x':
            rot = Matrix.Rotation(math.pi / 2, 4, 'Y')
        elif axis == 'y':
            rot = Matrix.Rotation(math.pi / 2, 4, 'X')
        M = Matrix.Translation(P(*c)) @ rot
        if scale:
            M = M @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg,
                                    radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=M)
        self._finish(self._faces_of(res['verts']), color, jit, drop)

    def ball(self, c, r, color, scale=None, jit=0.0):
        M = Matrix.Translation(P(*c))
        if scale:
            M = M @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=2, radius=r, matrix=M)
        self._finish(self._faces_of(res['verts']), color, jit)

    def prism_x(self, pts, x0, x1, color, jit=0.0, drop=''):
        p = [(-y if FLIP else y, z) for y, z in pts]
        self._finish(add_prism(self.bm, p, min(x0, x1), max(x0, x1), 'x'), color, jit, drop)

    def prism_y(self, pts, y0, y1, color, jit=0.0, drop=''):
        ya, yb = (-y1, -y0) if FLIP else (y0, y1)
        self._finish(add_prism(self.bm, pts, min(ya, yb), max(ya, yb), 'y'), color, jit, drop)

    def prism_z(self, pts, z0, z1, color, jit=0.0, drop=''):
        p = [(x, -y if FLIP else y) for x, y in pts]
        self._finish(add_prism(self.bm, p, min(z0, z1), max(z0, z1), 'z'), color, jit, drop)

    def absorb(self, mesh, color, jit=0.0, drop=''):
        n0 = len(self.bm.faces)
        self.bm.from_mesh(mesh)
        self.bm.faces.ensure_lookup_table()
        faces = list(self.bm.faces)[n0:]
        self._finish(faces, color, jit, drop)


# ---------------------------------------------------------------- dimensions
T = 0.30
HX = 4.00
X0, X1 = 0.0, 9.0
FLOOR = 0.45
CEIL = 4.45
WALLTOP = 4.60
RIDGE = 6.95
SLOPE = (RIDGE - WALLTOP) / (HX + T)
ANG = math.atan(SLOPE)
DOORW = 0.95
DOORZ = 2.35
WIN_Y0, WIN_Y1 = 2.00, 3.10
WIN_Z0, WIN_Z1 = 1.75, 2.75
SIDEWIN = [(2.0, 3.0), (6.0, 7.0)]
ROOF_X0, ROOF_X1 = -0.95, 10.25


def arch_pts(yc, zc, r, n=14, a0=0.0, a1=180.0):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((yc + r * math.cos(a), zc + r * math.sin(a)))
    return out


def door_profile():
    pts = [(-DOORW, FLOOR - 0.15), (DOORW, FLOOR - 0.15), (DOORW, DOORZ)]
    pts += arch_pts(0.0, DOORZ, DOORW, 16)[1:]
    return pts


def window_profile(a0, a1, z0, z1):
    yc = (a0 + a1) / 2
    r = (a1 - a0) / 2
    pts = [(a0, z0 - 0.1), (a1, z0 - 0.1), (a1, z1)]
    pts += arch_pts(yc, z1, r, 12)[1:]
    return pts


def cutter(profile, axis, a0, a1):
    bm = bmesh.new()
    faces = add_prism(bm, profile, a0, a1, axis)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    bm.normal_update()
    me = bpy.data.meshes.new('cutter')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('cutter', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cut_wall(group, x0, x1, y0, y1, z0, z1, cutters, color, drop='', jit=0.0):
    tmp = bmesh.new()
    xa, xb = min(x0, x1), max(x0, x1)
    ya, yb = (-y1, -y0) if FLIP else (y0, y1)
    ya, yb = min(ya, yb), max(ya, yb)
    M = Matrix.Translation(((xa + xb) / 2, (ya + yb) / 2, (z0 + z1) / 2)) @ \
        Matrix.Diagonal((xb - xa, yb - ya, z1 - z0, 1.0))
    bmesh.ops.create_cube(tmp, size=1.0, matrix=M)
    me = bpy.data.meshes.new('wall')
    tmp.to_mesh(me)
    tmp.free()
    ob = bpy.data.objects.new('wall', me)
    bpy.context.scene.collection.objects.link(ob)
    for c in cutters:
        m = ob.modifiers.new('b', 'BOOLEAN')
        m.operation = 'DIFFERENCE'
        m.solver = 'EXACT'
        m.object = c
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    res = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    group.absorb(res, color, jit, drop)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(res)


# ---------------------------------------------------------------- cutters
CUT_FRONT = [cutter(door_profile(), 'x', -0.7, 0.3),
             cutter(window_profile(-WIN_Y1, -WIN_Y0, WIN_Z0, WIN_Z1), 'x', -0.7, 0.3),
             cutter(window_profile(WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1), 'x', -0.7, 0.3)]
CUT_SIDE_L = [cutter(window_profile(a, b, WIN_Z0, WIN_Z1), 'y', -4.7, -3.7) for a, b in SIDEWIN]
CUT_SIDE_R = [cutter(window_profile(a, b, WIN_Z0, WIN_Z1), 'y', 3.7, 4.7) for a, b in SIDEWIN]

EXT = Group('SM_PH_Exterior', cfg.get('tex_exterior', 4096), ao_dist=0.9, ao_fac=0.7)
INT = Group('SM_PH_Interior', cfg.get('tex_interior', 4096), ao_dist=0.7, ao_fac=0.7)
DOOR = Group('SM_PH_Door', cfg.get('tex_door', 1024), ao_dist=0.35, ao_fac=0.6)
PROPS = Group('SM_PH_Props', cfg.get('tex_props', 2048), ao_dist=0.45, ao_fac=0.7)
YARD = Group('SM_PH_Yard', cfg.get('tex_yard', 2048), ao_dist=1.2, ao_fac=0.6)
GROUND = Group('SM_PH_Ground', 512)

# ================================================================ EXTERIOR
# foundation ring
EXT.box(-0.42, 0.0, -HX - T - 0.12, HX + T + 0.12, 0.0, FLOOR, PAL['stone'], 0.05, drop='-z')
EXT.box(X1, X1 + 0.42, -HX - T - 0.12, HX + T + 0.12, 0.0, FLOOR, PAL['stone'], 0.05, drop='-z')
EXT.box(0.0, X1, -HX - T - 0.12, -HX, 0.0, FLOOR, PAL['stone_alt'], 0.05, drop='-z')
EXT.box(0.0, X1, HX, HX + T + 0.12, 0.0, FLOOR, PAL['stone_alt'], 0.05, drop='-z')

# outer wall halves
cut_wall(EXT, -T, -T / 2, -HX - T, HX + T, FLOOR, WALLTOP, CUT_FRONT, PAL['plaster'], drop='+x,-z,+z')
cut_wall(EXT, X1 + T / 2, X1 + T, -HX - T, HX + T, FLOOR, WALLTOP, [], PAL['plaster'], drop='-x,-z,+z')
cut_wall(EXT, -T / 2, X1 + T / 2, -HX - T, -HX - T / 2, FLOOR, WALLTOP, CUT_SIDE_L, PAL['plaster'], drop='+y,-z,+z')
cut_wall(EXT, -T / 2, X1 + T / 2, HX + T / 2, HX + T, FLOOR, WALLTOP, CUT_SIDE_R, PAL['plaster'], drop='-y,-z,+z')

# gables
for xa, xb, drop in ((-T, 0.0, '+x'), (X1, X1 + T, '-x')):
    EXT.prism_x([(-HX - T, WALLTOP), (HX + T, WALLTOP), (0.0, RIDGE - 0.05)], xa, xb, PAL['plaster'], 0.02, drop=drop + ',-z')

# roof slabs + shingle rows
ny, nz = math.sin(ANG), math.cos(ANG)
for side in (1, -1):
    eave_y = side * (HX + T + 0.65)
    eave_z = RIDGE - (HX + T + 0.65) * SLOPE
    mid_y = eave_y / 2 + ny * 0.07 * side * 0
    cy = eave_y / 2 + side * ny * 0.07
    cz = (RIDGE + eave_z) / 2 + nz * 0.07
    EXT.beam(((ROOF_X0 + ROOF_X1) / 2, 0.0, RIDGE + nz * 0.07), ((ROOF_X0 + ROOF_X1) / 2, eave_y + side * ny * 0.07, eave_z + nz * 0.07),
             ROOF_X1 - ROOF_X0, 0.14, PAL['roof_dark'])
    rows = 13
    span = math.hypot(eave_y, eave_z - RIDGE)
    for k in range(rows):
        t0 = span * (0.02 + 0.94 * k / rows)
        t1 = min(span, t0 + span / rows * 1.15)
        ya = side * t0 * math.cos(ANG)
        za = RIDGE - t0 * math.sin(ANG)
        yb = side * t1 * math.cos(ANG)
        zb = RIDGE - t1 * math.sin(ANG)
        off = 0.16
        EXT.beam(((ROOF_X0 + ROOF_X1) / 2, ya + side * ny * off, za + nz * off),
                 ((ROOF_X0 + ROOF_X1) / 2, yb + side * ny * off, zb + nz * off),
                 ROOF_X1 - ROOF_X0 + 0.04, 0.05, PAL['roof'] if k % 2 else PAL['roof_alt'], 0.06)
EXT.box(ROOF_X0 - 0.02, ROOF_X1 + 0.02, -0.2, 0.2, RIDGE + 0.02, RIDGE + 0.2, PAL['roof_dark'])

# chimney
EXT.box(4.1, 5.1, -0.55, 0.55, 5.9, 7.9, PAL['stone'], 0.05, drop='-z')
EXT.box(4.0, 5.2, -0.65, 0.65, 7.9, 8.08, PAL['stone_dark'])

# half timber framing on the outside
def ext_post(y, z0, z1, x=-T):
    EXT.box(x - 0.06, x, y - 0.09, y + 0.09, z0, z1, PAL['timber'], 0.05, drop='+x')

def ext_rail(y0, y1, z, x=-T):
    EXT.box(x - 0.06, x, y0, y1, z - 0.09, z + 0.09, PAL['timber'], 0.05, drop='+x')

for y in (-4.25, -3.25, -1.85, 1.85, 3.25, 4.25):
    ext_post(y, FLOOR, WALLTOP)
ext_rail(-HX - T, HX + T, 3.55)
ext_rail(-HX - T, -WIN_Y1 - 0.15, 1.55)
ext_rail(WIN_Y1 + 0.15, HX + T, 1.55)
EXT.beam((-T - 0.03, -4.2, 1.65), (-T - 0.03, -3.3, 3.45), 0.06, 0.16, PAL['timber'], 0.05)
EXT.beam((-T - 0.03, 4.2, 1.65), (-T - 0.03, 3.3, 3.45), 0.06, 0.16, PAL['timber'], 0.05)
# gable timbers
EXT.box(-T - 0.05, -T, -0.1, 0.1, WALLTOP, RIDGE - 0.3, PAL['timber'], 0.05, drop='+x')
EXT.beam((-T - 0.03, -2.6, 4.75), (-T - 0.03, -0.25, 5.95), 0.06, 0.14, PAL['timber'], 0.05)
EXT.beam((-T - 0.03, 2.6, 4.75), (-T - 0.03, 0.25, 5.95), 0.06, 0.14, PAL['timber'], 0.05)
EXT.box(-T - 0.05, -T, -2.7, 2.7, 4.72, 4.9, PAL['timber'], 0.05, drop='+x')

# side wall timbers (both sides, symmetric)
for side in (1, -1):
    yf = side * (HX + T)
    d = side * 0.06
    for x in (0.0, 1.4, 3.5, 5.5, 7.5, 9.0):
        EXT.box(x - 0.09, x + 0.09, min(yf, yf + d), max(yf, yf + d), FLOOR, WALLTOP, PAL['timber'], 0.05, drop='-y' if side > 0 else '+y')
    EXT.box(X0 - T, X1 + T, min(yf, yf + d), max(yf, yf + d), 3.46, 3.64, PAL['timber'], 0.05, drop='-y' if side > 0 else '+y')
    EXT.box(X0 - T, X1 + T, min(yf, yf + d), max(yf, yf + d), 1.46, 1.64, PAL['timber'], 0.05, drop='-y' if side > 0 else '+y')
# back wall timbers
for y in (-4.25, -2.2, 0.0, 2.2, 4.25):
    EXT.box(X1 + T, X1 + T + 0.06, y - 0.09, y + 0.09, FLOOR, WALLTOP, PAL['timber'], 0.05, drop='-x')
EXT.box(X1 + T, X1 + T + 0.06, -HX - T, HX + T, 3.46, 3.64, PAL['timber'], 0.05, drop='-x')
EXT.box(X1 + T, X1 + T + 0.06, -HX - T, HX + T, 1.46, 1.64, PAL['timber'], 0.05, drop='-x')

# door frame (outside)
def arch_frame(group, yc, zc, r_in, r_out, x_face, out, n=16):
    for i in range(n):
        a0 = math.radians(180.0 * i / n)
        a1 = math.radians(180.0 * (i + 1) / n)
        rm = (r_in + r_out) / 2
        p0 = (x_face + out * 0.04, yc + rm * math.cos(a0), zc + rm * math.sin(a0))
        p1 = (x_face + out * 0.04, yc + rm * math.cos(a1), zc + rm * math.sin(a1))
        group.beam(p0, p1, 0.09, r_out - r_in, PAL['timber'], 0.05)

arch_frame(EXT, 0.0, DOORZ, DOORW, DOORW + 0.2, -T, -1)
for side in (1, -1):
    EXT.box(-T - 0.09, -T, min(side * DOORW, side * (DOORW + 0.2)), max(side * DOORW, side * (DOORW + 0.2)),
            FLOOR, DOORZ, PAL['timber'], 0.05, drop='+x')
EXT.box(-T, 0.0, -DOORW, DOORW, FLOOR, FLOOR + 0.02, PAL['timber_dark'], drop='-z')

# window frames
def window_frame_front(group, y0, y1, z0, z1, x_face, out):
    yc = (y0 + y1) / 2
    r = (y1 - y0) / 2
    group.box(x_face + out * 0.14, x_face + out * 0.0, y0 - 0.14, y1 + 0.14, z0 - 0.09, z0, PAL['timber_light'], 0.04)
    for s in (y0 - 0.1, y1 + 0.02):
        group.box(min(x_face, x_face + out * 0.08), max(x_face, x_face + out * 0.08), s, s + 0.08, z0, z1, PAL['timber'], 0.04)
    for i in range(12):
        a0 = math.radians(180.0 * i / 12)
        a1 = math.radians(180.0 * (i + 1) / 12)
        rm = r + 0.05
        p0 = (x_face + out * 0.04, yc + rm * math.cos(a0), z1 + rm * math.sin(a0))
        p1 = (x_face + out * 0.04, yc + rm * math.cos(a1), z1 + rm * math.sin(a1))
        group.beam(p0, p1, 0.09, 0.1, PAL['timber'], 0.04)

def window_frame_side(group, x0, x1, z0, z1, y_face, out):
    xc = (x0 + x1) / 2
    r = (x1 - x0) / 2
    group.box(x0 - 0.14, x1 + 0.14, min(y_face, y_face + out * 0.14), max(y_face, y_face + out * 0.14), z0 - 0.09, z0, PAL['timber_light'], 0.04)
    for s in (x0 - 0.1, x1 + 0.02):
        group.box(s, s + 0.08, min(y_face, y_face + out * 0.08), max(y_face, y_face + out * 0.08), z0, z1, PAL['timber'], 0.04)
    for i in range(12):
        a0 = math.radians(180.0 * i / 12)
        a1 = math.radians(180.0 * (i + 1) / 12)
        rm = r + 0.05
        p0 = (xc + rm * math.cos(a0), y_face + out * 0.04, z1 + rm * math.sin(a0))
        p1 = (xc + rm * math.cos(a1), y_face + out * 0.04, z1 + rm * math.sin(a1))
        group.beam(p0, p1, 0.09, 0.1, PAL['timber'], 0.04)

window_frame_front(EXT, -WIN_Y1, -WIN_Y0, WIN_Z0, WIN_Z1, -T, -1)
window_frame_front(EXT, WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1, -T, -1)
for a, b in SIDEWIN:
    window_frame_side(EXT, a, b, WIN_Z0, WIN_Z1, -HX - T, -1)
    window_frame_side(EXT, a, b, WIN_Z0, WIN_Z1, HX + T, 1)

# wall lanterns
def wall_lantern(group, x_wall, y, z, out):
    group.beam((x_wall, y, z + 0.32), (x_wall + out * 0.3, y, z + 0.32), 0.05, 0.05, PAL['iron'])
    cx = x_wall + out * 0.28
    group.box(cx - 0.1, cx + 0.1, y - 0.1, y + 0.1, z - 0.16, z + 0.14, PAL['glass'], 0.03)
    group.box(cx - 0.12, cx + 0.12, y - 0.12, y + 0.12, z + 0.14, z + 0.2, PAL['gold'])
    group.box(cx - 0.12, cx + 0.12, y - 0.12, y + 0.12, z - 0.22, z - 0.16, PAL['gold'])
    group.cyl((cx, y, z + 0.26), 0.1, 0.12, PAL['gold_dark'], seg=8, r2=0.02)

wall_lantern(EXT, -T, -1.55, 2.55, -1)
wall_lantern(EXT, -T, 1.55, 2.55, -1)

# door curtains
for side in (1, -1):
    for k in range(5):
        y = side * (1.08 + 0.15 * k)
        r = 0.085 - 0.006 * k
        EXT.cyl((-T - 0.1 - 0.01 * k, y, 1.92), r, 2.86, PAL['curtain'] if k % 2 else PAL['curtain_alt'], seg=10, jit=0.05,
                scale=(0.55, 1.0, 1.0))
    EXT.cyl((-T - 0.11, side * 1.38, 1.55), 0.36, 0.11, PAL['gold'], seg=14, scale=(0.35, 1.0, 1.0))
    EXT.cyl((-T - 0.11, side * 1.38, 1.36), 0.07, 0.3, PAL['gold_dark'], seg=8, r2=0.11)
EXT.box(-T - 0.16, -T - 0.02, -1.82, 1.82, 3.36, 3.72, PAL['curtain'], 0.03, drop='+x')
for k in range(9):
    y = -1.6 + 0.4 * k
    EXT.cyl((-T - 0.12, y, 3.36), 0.2, 0.16, PAL['curtain_alt'], seg=10, r2=0.04, scale=(0.5, 1.0, 1.0))

# sign board over the door
EXT.box(-T - 0.08, -T - 0.02, -0.75, 0.75, 5.15, 5.95, PAL['plank_dark'], 0.04, drop='+x')
EXT.box(-T - 0.1, -T - 0.02, -0.82, 0.82, 5.08, 5.16, PAL['gold_dark'])
EXT.box(-T - 0.1, -T - 0.02, -0.82, 0.82, 5.94, 6.02, PAL['gold_dark'])

# porch
PORCH_Y = 1.9
EXT.box(-2.3, -0.42, -PORCH_Y + 0.1, PORCH_Y - 0.1, 0.0, 0.33, PAL['stone_alt'], 0.05, drop='-z,+z')
n_pl = 15
for k in range(n_pl):
    y0 = -PORCH_Y + (2 * PORCH_Y) * k / n_pl
    y1 = -PORCH_Y + (2 * PORCH_Y) * (k + 1) / n_pl
    EXT.box(-2.42, -0.30, y0 + 0.006, y1 - 0.006, 0.33, FLOOR, PAL['plank'] if k % 2 else PAL['plank_alt'], 0.07, drop='-z')
EXT.box(-2.5, -0.42, -PORCH_Y - 0.06, PORCH_Y + 0.06, 0.26, 0.34, PAL['timber_dark'])
# steps
for k, (xa, xb, top) in enumerate(((-2.74, -2.42, 0.30), (-3.06, -2.74, 0.15))):
    EXT.box(xa, xb, -1.3, 1.3, 0.0, top, PAL['plank'], 0.05, drop='-z')
    EXT.box(xa - 0.03, xa, -1.34, 1.34, top - 0.06, top, PAL['timber_dark'])
# posts + finials
for y in (-1.8, -1.3, 1.3, 1.8):
    EXT.box(-2.36, -2.22, y - 0.07, y + 0.07, FLOOR, 1.28 if abs(y) > 1.5 else 1.2, PAL['timber'], 0.04, drop='-z')
    EXT.ball((-2.29, y, 1.36 if abs(y) > 1.5 else 1.28), 0.09, PAL['gold'])
for y in (-1.8, 1.8):
    EXT.box(-0.52, -0.38, y - 0.07, y + 0.07, FLOOR, 1.2, PAL['timber'], 0.04, drop='-z')
# rails
EXT.box(-2.33, -2.25, -1.8, -1.3, 1.06, 1.14, PAL['timber_light'], 0.04)
EXT.box(-2.33, -2.25, 1.3, 1.8, 1.06, 1.14, PAL['timber_light'], 0.04)
for side in (1, -1):
    EXT.box(-2.29, -0.45, side * 1.84 - 0.04, side * 1.84 + 0.04, 1.06, 1.14, PAL['timber_light'], 0.04)
    for k in range(6):
        x = -2.05 + 0.3 * k
        EXT.box(x - 0.025, x + 0.025, side * 1.84 - 0.025, side * 1.84 + 0.025, FLOOR, 1.06, PAL['timber'], 0.05, drop='-z,+z')
    for k in range(2):
        y = side * (1.42 + 0.22 * k)
        EXT.box(-2.31, -2.27, y - 0.025, y + 0.025, FLOOR, 1.06, PAL['timber'], 0.05, drop='-z,+z')
    # sloped step rails
    EXT.beam((-3.02, side * 1.3, 0.15 + 0.75), (-2.29, side * 1.3, 0.45 + 0.72), 0.07, 0.07, PAL['timber_light'], 0.04)
    EXT.box(-3.08, -2.96, side * 1.3 - 0.06, side * 1.3 + 0.06, 0.0, 0.95, PAL['timber'], 0.04, drop='-z')
    EXT.ball((-3.02, side * 1.3, 1.02), 0.08, PAL['gold'])

# ================================================================ INTERIOR
cut_wall(INT, -T / 2, 0.0, -HX - T / 2, HX + T / 2, FLOOR, WALLTOP, CUT_FRONT, PAL['plaster_in'], drop='-x,-z,+z,-y,+y')
cut_wall(INT, X1, X1 + T / 2, -HX - T / 2, HX + T / 2, FLOOR, WALLTOP, [], PAL['plaster_in'], drop='+x,-z,+z,-y,+y')
cut_wall(INT, 0.0, X1, -HX - T / 2, -HX, FLOOR, WALLTOP, CUT_SIDE_L, PAL['plaster_in'], drop='+y,-z,+z,-x,+x')
cut_wall(INT, 0.0, X1, HX, HX + T / 2, FLOOR, WALLTOP, CUT_SIDE_R, PAL['plaster_in'], drop='-y,-z,+z,-x,+x')

# ceiling planks + beams
n_cp = 16
for k in range(n_cp):
    y0 = -HX + 2 * HX * k / n_cp
    y1 = -HX + 2 * HX * (k + 1) / n_cp
    INT.box(X0, X1, y0 + 0.005, y1 - 0.005, CEIL, CEIL + 0.05, PAL['plank_dark'] if k % 2 else PAL['plank'], 0.06, drop='+z')
for x in (1.5, 3.0, 4.5, 6.0, 7.5):
    INT.box(x - 0.12, x + 0.12, -HX, HX, CEIL - 0.28, CEIL, PAL['timber'], 0.05, drop='+z')

# floor planks
rows = 32
for r in range(rows):
    y0 = -HX + 2 * HX * r / rows
    y1 = -HX + 2 * HX * (r + 1) / rows
    cuts = sorted([0.0, X1] + [1.6 + ((r * 5 + j * 3) % 7) * 0.85 for j in range(2)])
    for i in range(len(cuts) - 1):
        INT.box(cuts[i] + 0.004, cuts[i + 1] - 0.004, y0 + 0.004, y1 - 0.004, FLOOR, FLOOR + 0.02,
                PAL['plank'] if (r + i) % 2 else PAL['plank_alt'], 0.08, drop='-z')

# dais + steps
DAIS_X = 6.6
INT.box(DAIS_X, X1, -2.6, 2.6, FLOOR + 0.02, FLOOR + 0.24, PAL['plank_light'], 0.04, drop='-z')
INT.box(DAIS_X - 0.05, DAIS_X, -2.65, 2.65, FLOOR + 0.02, FLOOR + 0.26, PAL['timber_dark'])
INT.box(DAIS_X - 0.3, DAIS_X, -1.2, 1.2, FLOOR + 0.02, FLOOR + 0.13, PAL['plank'], 0.05, drop='-z')

# carpet
INT.box(0.5, DAIS_X - 0.3, -0.8, 0.8, FLOOR + 0.02, FLOOR + 0.035, PAL['carpet'], 0.03, drop='-z')
for side in (1, -1):
    INT.box(0.5, DAIS_X - 0.3, side * 0.62 - 0.05, side * 0.62 + 0.05, FLOOR + 0.02, FLOOR + 0.04, PAL['star'], drop='-z')
    INT.box(0.5, DAIS_X - 0.3, side * 0.76 - 0.02, side * 0.76 + 0.02, FLOOR + 0.02, FLOOR + 0.04, PAL['carpet_dark'], drop='-z')
for k in range(5):
    cx = 1.2 + 1.05 * k
    pts = []
    for i in range(10):
        a = math.radians(90 + 36 * i)
        rr = 0.17 if i % 2 == 0 else 0.07
        pts.append((cx + rr * math.cos(a), rr * math.sin(a)))
    INT.prism_z(pts, FLOOR + 0.035, FLOOR + 0.045, PAL['star'], drop='-z')

# back curtains
n_cf = 24
for k in range(n_cf):
    y = -2.55 + 5.1 * k / (n_cf - 1)
    INT.cyl((X1 - 0.14, y, (FLOOR + 0.24 + 4.15) / 2), 0.125, 4.15 - FLOOR - 0.24,
            PAL['curtain'] if k % 2 else PAL['curtain_alt'], seg=10, jit=0.05, scale=(0.6, 1.0, 1.0))
INT.box(X1 - 0.22, X1 - 0.02, -2.7, 2.7, 3.95, 4.32, PAL['curtain_dark'], 0.03, drop='+x')
for k in range(11):
    y = -2.5 + 0.5 * k
    INT.cyl((X1 - 0.2, y, 3.95), 0.25, 0.2, PAL['curtain'], seg=10, r2=0.05, scale=(0.5, 1.0, 1.0))

# bunting
for xs in (2.2, 4.5, 6.9):
    INT.beam((xs, -3.92, 4.02), (xs, 3.92, 4.02), 0.02, 0.02, PAL['rope'])
    for k in range(14):
        y = -3.7 + 0.56 * k
        col = (PAL['curtain'], PAL['gold'], PAL['cloth'])[k % 3]
        INT.prism_x([(y, 4.01), (y + 0.3, 4.01), (y + 0.15, 3.7)], xs - 0.006, xs + 0.006, col)

# hanging lanterns
for xl in (1.5, 4.5, 7.5):
    INT.beam((xl, 0.0, CEIL - 0.28), (xl, 0.0, 3.62), 0.025, 0.025, PAL['iron'])
    INT.box(xl - 0.12, xl + 0.12, -0.12, 0.12, 3.28, 3.6, PAL['glass'], 0.03)
    INT.box(xl - 0.14, xl + 0.14, -0.14, 0.14, 3.6, 3.67, PAL['gold'])
    INT.box(xl - 0.14, xl + 0.14, -0.14, 0.14, 3.21, 3.28, PAL['gold'])
    INT.cyl((xl, 0.0, 3.74), 0.12, 0.14, PAL['gold_dark'], seg=8, r2=0.03)

# interior timber framing
for x in (0.07, 1.5, 3.4, 5.6, 7.5, 8.93):
    for side in (1, -1):
        y = side * HX
        INT.box(x - 0.08, x + 0.08, min(y, y - side * 0.05), max(y, y - side * 0.05), FLOOR + 0.02, CEIL, PAL['timber'], 0.05,
                drop='-z,+z,' + ('+y' if side > 0 else '-y'))
for side in (1, -1):
    y = side * HX
    INT.box(X0, X1, min(y, y - side * 0.05), max(y, y - side * 0.05), 3.5, 3.66, PAL['timber'], 0.05, drop='+y' if side > 0 else '-y')
    INT.box(X0, X1, min(y, y - side * 0.04), max(y, y - side * 0.04), FLOOR + 0.02, FLOOR + 0.17, PAL['timber_dark'], 0.05,
            drop='-z,+y' if side > 0 else '-z,-y')
for y in (-3.9, -3.25, -1.85, -1.2, 1.2, 1.85, 3.25, 3.9):
    INT.box(0.0, 0.05, y - 0.08, y + 0.08, FLOOR + 0.02, CEIL, PAL['timber'], 0.05, drop='-x,-z,+z')
    INT.box(X1 - 0.05, X1, y - 0.08, y + 0.08, FLOOR + 0.02, CEIL, PAL['timber'], 0.05, drop='+x,-z,+z')
INT.box(0.0, 0.05, -HX, HX, 3.5, 3.66, PAL['timber'], 0.05, drop='-x')
INT.box(X1 - 0.05, X1, -HX, HX, 3.5, 3.66, PAL['timber'], 0.05, drop='+x')
INT.box(0.0, 0.04, -HX, HX, FLOOR + 0.02, FLOOR + 0.17, PAL['timber_dark'], drop='-x,-z')
INT.box(X1 - 0.04, X1, -HX, HX, FLOOR + 0.02, FLOOR + 0.17, PAL['timber_dark'], drop='+x,-z')

# ================================================================ DOOR (hinge local, extends +Y)
LEAF_H = DOORZ - FLOOR
pts = [(0.0, 0.0), (DOORW, 0.0)]
pts += [(DOORW + DOORW * math.cos(math.radians(90.0 + 90.0 * i / 16.0)),
         LEAF_H + DOORW * math.sin(math.radians(90.0 + 90.0 * i / 16.0))) for i in range(17)]
DOOR.prism_x(pts, -0.04, 0.04, PAL['plank'], 0.05)
for k in range(1, 5):
    y = DOORW * k / 5.0
    top = LEAF_H + math.sqrt(max(0.0, DOORW ** 2 - (y - DOORW) ** 2)) - 0.05
    DOOR.box(-0.046, 0.046, y - 0.008, y + 0.008, 0.03, top, PAL['plank_dark'])
for z in (0.34, 1.1, 1.74):
    DOOR.box(-0.056, 0.056, 0.0, 0.84, z - 0.045, z + 0.045, PAL['iron'])
    DOOR.cyl((0.0, 0.0, z), 0.035, 0.14, PAL['iron'], seg=10)
for sx in (-1, 1):
    DOOR.cyl((sx * 0.06, 0.8, 1.22), 0.085, 0.03, PAL['gold'], axis='x', seg=14)
    DOOR.box(sx * 0.04, sx * 0.075, 0.76, 0.84, 1.2, 1.3, PAL['gold_dark'])
    DOOR.cyl((sx * 0.075, 0.8, 1.22), 0.05, 0.02, PAL['gold_dark'], axis='x', seg=12)

# ================================================================ PROPS
def table(g, x0, x1, y0, y1, top, col):
    g.box(x0, x1, y0, y1, top - 0.07, top, col, 0.05)
    for x in (x0 + 0.1, x1 - 0.1):
        for y in (y0 + 0.1, y1 - 0.1):
            g.box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, FLOOR + 0.02, top - 0.07, PAL['timber_dark'], 0.05, drop='-z,+z')
    g.box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, top - 0.2, top - 0.07, PAL['timber_dark'], 0.05)


def bench(g, x0, x1, y0, y1, h=0.46):
    g.box(x0, x1, y0, y1, FLOOR + 0.02 + h - 0.06, FLOOR + 0.02 + h, PAL['plank_alt'], 0.05)
    for x in (x0 + 0.12, x1 - 0.12):
        g.box(x - 0.04, x + 0.04, y0 + 0.04, y1 - 0.04, FLOOR + 0.02, FLOOR + 0.02 + h - 0.06, PAL['timber_dark'], 0.05, drop='-z,+z')


def chair(g, x, y, yaw):
    """yaw: 0 faces +X, 90 faces +Y."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def loc(lx, ly):
        return (x + lx * c - ly * s, y + lx * s + ly * c)
    z0 = FLOOR + 0.02
    for lx, ly in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
        px, py = loc(lx, ly)
        g.box(px - 0.03, px + 0.03, py - 0.03, py + 0.03, z0, z0 + 0.44, PAL['timber_dark'], 0.05, drop='-z')
    g.box(x - 0.24, x + 0.24, y - 0.24, y + 0.24, z0 + 0.44, z0 + 0.49, PAL['timber'], 0.05)
    g.box(x - 0.21, x + 0.21, y - 0.21, y + 0.21, z0 + 0.49, z0 + 0.54, PAL['curtain'], 0.05)
    bx, by = loc(-0.22, 0.0)
    if abs(c) > 0.5:
        g.box(bx - 0.03, bx + 0.03, y - 0.24, y + 0.24, z0 + 0.49, z0 + 1.05, PAL['timber'], 0.05)
        g.box(bx - 0.04, bx + 0.04, y - 0.2, y + 0.2, z0 + 0.82, z0 + 1.02, PAL['curtain_alt'], 0.05)
    else:
        g.box(x - 0.24, x + 0.24, by - 0.03, by + 0.03, z0 + 0.49, z0 + 1.05, PAL['timber'], 0.05)
        g.box(x - 0.2, x + 0.2, by - 0.04, by + 0.04, z0 + 0.82, z0 + 1.02, PAL['curtain_alt'], 0.05)


def barrel(g, x, y, z0, r=0.32, h=0.78):
    g.cyl((x, y, z0 + h / 2), r, h, PAL['plank'], seg=18, jit=0.05)
    for t in (0.16, 0.5, 0.84):
        g.cyl((x, y, z0 + h * t), r + 0.012, 0.05, PAL['iron'], seg=18)
    g.cyl((x, y, z0 + h + 0.005), r - 0.03, 0.02, PAL['plank_dark'], seg=18)


def crate(g, x, y, z0, s=0.5, h=0.45):
    g.box(x - s / 2, x + s / 2, y - s / 2, y + s / 2, z0, z0 + h, PAL['plank_light'], 0.06, drop='-z')
    for d in (-1, 1):
        g.box(x - s / 2 - 0.01, x + s / 2 + 0.01, y + d * s / 2 - 0.02, y + d * s / 2 + 0.02, z0 + h - 0.08, z0 + h + 0.01, PAL['timber_dark'])


# tables + benches (symmetric)
for side in (1, -1):
    ya, yb = (1.35, 2.45) if side > 0 else (-2.45, -1.35)
    table(PROPS, 1.4, 3.4, ya, yb, FLOOR + 0.02 + 0.78, PAL['plank'])
    bench(PROPS, 1.5, 3.3, side * 0.98 - 0.15, side * 0.98 + 0.15)
    bench(PROPS, 1.5, 3.3, side * 2.82 - 0.15, side * 2.82 + 0.15)
    # goblets + plates
    PROPS.cyl((2.0, side * 1.9, FLOOR + 0.02 + 0.78 + 0.07), 0.05, 0.14, PAL['gold'], seg=10, r2=0.07)
    PROPS.cyl((2.9, side * 1.75, FLOOR + 0.02 + 0.78 + 0.015), 0.13, 0.03, PAL['cloth'], seg=14)
    PROPS.cyl((2.4, side * 2.15, FLOOR + 0.02 + 0.78 + 0.1), 0.045, 0.2, PAL['bottle'], seg=10)
    # seats near the dais
    chair(PROPS, 5.3, side * 1.35, 0 if side > 0 else 0)
    barrel(PROPS, 0.7, side * 3.45, FLOOR + 0.02)
    barrel(PROPS, 8.35, side * 3.5, FLOOR + 0.02)
crate(PROPS, 0.75, 2.75, FLOOR + 0.02)
crate(PROPS, 0.8, 2.72, FLOOR + 0.02 + 0.45, s=0.4, h=0.36)

# hearth (left wall)
HZ0, HZ1 = 3.9, 5.1
PROPS.box(HZ0, HZ0 + 0.22, -HX + 0.02, -HX + 0.62, FLOOR + 0.02, FLOOR + 1.0, PAL['stone'], 0.06, drop='-z')
PROPS.box(HZ1 - 0.22, HZ1, -HX + 0.02, -HX + 0.62, FLOOR + 0.02, FLOOR + 1.0, PAL['stone'], 0.06, drop='-z')
PROPS.box(HZ0, HZ1, -HX + 0.02, -HX + 0.66, FLOOR + 1.0, FLOOR + 1.24, PAL['stone_alt'], 0.06)
PROPS.box(HZ0 + 0.22, HZ1 - 0.22, -HX + 0.02, -HX + 0.14, FLOOR + 0.02, FLOOR + 1.0, PAL['stone_dark'], 0.05, drop='-z')
PROPS.box(HZ0 - 0.05, HZ1 + 0.05, -HX + 0.02, -HX + 0.72, FLOOR + 0.02, FLOOR + 0.08, PAL['stone_dark'], 0.05, drop='-z')
PROPS.box(HZ0 + 0.3, HZ1 - 0.3, -HX + 0.16, -HX + 0.5, FLOOR + 0.08, FLOOR + 0.16, PAL['ember'], 0.08)
PROPS.box(HZ0 + 0.36, HZ0 + 0.62, -HX + 0.2, -HX + 0.42, FLOOR + 0.16, FLOOR + 0.26, PAL['ember_dark'], 0.08)
PROPS.box(HZ0 + 0.62, HZ1 - 0.36, -HX + 0.22, -HX + 0.4, FLOOR + 0.16, FLOOR + 0.24, PAL['ember'], 0.08)
PROPS.cyl((4.5, -HX + 0.42, FLOOR + 0.6), 0.24, 0.3, PAL['iron'], seg=14, r2=0.3)
PROPS.cyl((4.5, -HX + 0.34, FLOOR + 1.24 + 0.55), 0.13, 1.1, PAL['iron'], seg=12)
PROPS.cyl((4.5, -HX + 0.34, FLOOR + 1.24 + 1.12), 0.17, 0.06, PAL['iron'], seg=12)

# shelves (right wall)
for z in (1.45, 2.0):
    PROPS.box(HZ0, HZ1, HX - 0.3, HX - 0.03, z, z + 0.05, PAL['plank_light'], 0.05)
    for k in range(5):
        x = HZ0 + 0.15 + 0.22 * k
        if k % 2:
            PROPS.cyl((x, HX - 0.16, z + 0.05 + 0.11), 0.055, 0.22, PAL['bottle'], seg=10, r2=0.03)
        else:
            PROPS.cyl((x, HX - 0.16, z + 0.05 + 0.08), 0.07, 0.16, PAL['sack'], seg=10)

# dais: chest + coins + small table
CZ = FLOOR + 0.24
PROPS.box(7.55, 8.35, -1.75, -1.2, CZ, CZ + 0.34, PAL['plank_dark'], 0.05, drop='-z')
PROPS.box(7.52, 8.38, -1.78, -1.17, CZ + 0.34, CZ + 0.46, PAL['plank'], 0.05)
for x in (7.7, 8.2):
    PROPS.box(x - 0.03, x + 0.03, -1.79, -1.16, CZ, CZ + 0.47, PAL['gold_dark'], drop='-z')
PROPS.box(7.9, 8.0, -1.2, -1.16, CZ + 0.26, CZ + 0.4, PAL['gold'])
for k in range(9):
    PROPS.cyl((7.7 + 0.07 * (k % 4), -1.6 + 0.06 * (k // 4), CZ + 0.47 + 0.012), 0.035, 0.02, PAL['gold'], seg=10)
PROPS.cyl((8.15, -1.45, CZ + 0.47 + 0.06), 0.09, 0.12, PAL['gold'], seg=12, r2=0.11)
PROPS.cyl((7.9, 1.25, CZ + 0.39), 0.3, 0.05, PAL['plank_light'], seg=16)
PROPS.cyl((7.9, 1.25, CZ + 0.18), 0.05, 0.36, PAL['timber_dark'], seg=10)
PROPS.cyl((7.9, 1.25, CZ + 0.03), 0.2, 0.06, PAL['timber_dark'], seg=14)
PROPS.cyl((7.95, 1.3, CZ + 0.42 + 0.07), 0.045, 0.14, PAL['gold'], seg=10, r2=0.065)

# hay pile + sacks
PROPS.ball((0.75, -3.3, FLOOR + 0.02 + 0.25), 0.6, PAL['hay'], scale=(1.0, 0.9, 0.55), jit=0.05)
PROPS.ball((1.25, -3.5, FLOOR + 0.02 + 0.16), 0.42, PAL['hay_dark'], scale=(1.0, 0.9, 0.5), jit=0.05)
PROPS.ball((8.4, 3.3, FLOOR + 0.02 + 0.22), 0.5, PAL['sack'], scale=(1.0, 0.8, 0.6))
PROPS.ball((8.2, 2.75, FLOOR + 0.02 + 0.2), 0.45, PAL['sack'], scale=(0.9, 0.8, 0.6))

# porch crates
crate(PROPS, -2.9, 2.2, 0.0, s=0.6, h=0.5)
crate(PROPS, -2.85, -2.25, 0.0, s=0.55, h=0.45)
barrel(PROPS, -1.0, -1.55, FLOOR, r=0.3, h=0.7)

# ================================================================ YARD (flat, per-vertex painted)
GY = 30.0
CELL = 0.25
nx = int(GY / CELL)
bm = YARD.bm
grid = {}
for i in range(nx + 1):
    for j in range(nx + 1):
        x = 4.5 - GY / 2 + i * CELL
        y = -GY / 2 + j * CELL
        grid[(i, j)] = bm.verts.new(P(x, y, 0.02))
faces = []
for i in range(nx):
    for j in range(nx):
        faces.append(bm.faces.new((grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)])))
bmesh.ops.recalc_face_normals(bm, faces=faces)
bm.normal_update()
if faces and faces[0].normal.z < 0:
    bmesh.ops.reverse_faces(bm, faces=faces)


def smooth01(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def yard_color(x, y):
    # 草地与土路按距离平滑过渡，避免网格边界出现锯齿。
    def mix(a, b, t):
        return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))
    n = math.sin(x * 0.37) * math.cos(y * 0.41) + 0.5 * math.sin((x + y) * 0.23)
    grass = hexcol(PAL['grass'] if n > 0.15 else (PAL['grass_alt'] if n > -0.5 else PAL['grass_dark']))
    k = random.uniform(-0.05, 0.05)
    grass = tuple(c * (1 + k) for c in grass)
    dirt = hexcol(PAL['dirt'])
    k2 = random.uniform(-0.05, 0.05)
    dirt = tuple(c * (1 + k2) for c in dirt)
    if -0.5 < x < 9.6 and abs(y) < 4.6:
        return hexcol(PAL['dirt_dark'])
    half = 0.95 + max(0.0, (x + 3.0) * -0.05) + 0.18 * math.sin(x * 0.9)
    w_path = smooth01((half + 0.35 - abs(y)) / 0.5) * smooth01((-2.9 - x) / 0.5)
    w_apron = smooth01((2.9 - abs(y)) / 0.5) * smooth01((x + 4.6) / 0.5) * smooth01((-0.3 - x) / 0.3)
    return mix(grass, dirt, max(w_path, w_apron))


for v in bm.verts:
    x = v.co.x
    y = -v.co.y if FLIP else v.co.y
    c = yard_color(x, y)
    for l in v.link_loops:
        l[YARD.col] = (c[0], c[1], c[2], 1.0)

# ================================================================ GROUND (big disc, tiling UV)
bm = GROUND.bm
segs = 48
c0 = bm.verts.new(P(4.5, 0.0, 0.0))
ring = [bm.verts.new(P(4.5 + 70.0 * math.cos(2 * math.pi * i / segs), 70.0 * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
gf = [bm.faces.new((c0, ring[i], ring[(i + 1) % segs])) for i in range(segs)]
bmesh.ops.recalc_face_normals(bm, faces=gf)
bm.normal_update()
if gf[0].normal.z < 0:
    bmesh.ops.reverse_faces(bm, faces=gf)
uv = bm.loops.layers.uv.new('UVMap')
for f in gf:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x / 4.0, l.vert.co.y / 4.0)
GROUND.col  # keep layer

# ---------------------------------------------------------------- objects
for c in CUT_FRONT + CUT_SIDE_L + CUT_SIDE_R:
    bpy.data.objects.remove(c)

GROUPS = [EXT, INT, DOOR, PROPS, YARD]
for g in GROUPS + [GROUND]:
    me = bpy.data.meshes.new(g.name)
    g.bm.normal_update()
    g.bm.to_mesh(me)
    try:
        attr = me.color_attributes.get('Col')
        if attr is not None:
            me.color_attributes.active_color = attr
            me.color_attributes.render_color_index = list(me.color_attributes).index(attr)
    except Exception as ex:
        print('COLOR_ATTR_WARN', ex)
    ob = bpy.data.objects.new(g.name, me)
    bpy.context.scene.collection.objects.link(ob)
    g.obj = ob
    print('BUILT', g.name, 'verts', len(me.vertices), 'faces', len(me.polygons))

# door sits at the left hinge while baking
DOOR.obj.location = P(-T / 2, -DOORW, FLOOR)
bpy.context.view_layer.update()


def only(ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def smooth_noise(n, cells, rng):
    g = rng.random((cells + 1, cells + 1)).astype(np.float32)
    ys = np.linspace(0, cells - 1e-6, n)
    xs = np.linspace(0, cells - 1e-6, n)
    y0 = ys.astype(int)
    x0 = xs.astype(int)
    fy = (ys - y0)[:, None]
    fx = (xs - x0)[None, :]
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def bake(g):
    ob = g.obj
    me = ob.data
    only(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.012)
    bpy.ops.object.mode_set(mode='OBJECT')
    size = g.tex
    img = bpy.data.images.new('bake_' + g.name, size, size, alpha=False)
    mat = bpy.data.materials.new('bake_' + g.name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    emit = nt.nodes.new('ShaderNodeEmission')
    att = nt.nodes.new('ShaderNodeAttribute')
    att.attribute_name = 'Col'
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.inputs['Distance'].default_value = g.ao_dist
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = g.ao_fac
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
    path = os.path.join(OUT, 'T_' + g.name + '.png')
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    # painterly grain
    im2 = bpy.data.images.load(path)
    n = im2.size[0]
    px = np.empty(n * n * 4, dtype=np.float32)
    im2.pixels.foreach_get(px)
    px = px.reshape(n, n, 4)
    rng = np.random.default_rng(5)
    grain = 1.0 + 0.07 * (smooth_noise(n, 48, rng) - 0.5) + 0.05 * (smooth_noise(n, 200, rng) - 0.5)
    px[:, :, :3] = np.clip(px[:, :, :3] * grain[:, :, None], 0.0, 1.0)
    im2.pixels.foreach_set(px.reshape(-1))
    im2.save()
    bpy.data.images.remove(im2)
    print('BAKED', g.name, path, os.path.getsize(path))
    mat2 = bpy.data.materials.new('M_' + g.name)
    mat2.use_nodes = True
    bsdf = mat2.node_tree.nodes.get('Principled BSDF')
    t2 = mat2.node_tree.nodes.new('ShaderNodeTexImage')
    t2.image = bpy.data.images.load(path)
    mat2.node_tree.links.new(t2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.8
    me.materials.clear()
    me.materials.append(mat2)


PREVIEW_ONLY = bool(cfg.get('preview_only', False))
if not PREVIEW_ONLY:
    DOOR.obj.hide_render = True
    for g in GROUPS:
        if g is not DOOR:
            bake(g)
    DOOR.obj.hide_render = False
    bake(DOOR)
DOOR.obj.hide_render = False
DOOR.obj.location = (0.0, 0.0, 0.0)
bpy.context.view_layer.update()

# ground: generated tiling grass texture
n = 512
rng = np.random.default_rng(9)
base = np.array(hexcol(PAL['grass']), dtype=np.float32)
px = np.ones((n, n, 4), dtype=np.float32)
noise = 0.55 * smooth_noise(n, 6, rng) + 0.3 * smooth_noise(n, 24, rng) + 0.15 * smooth_noise(n, 96, rng)
noise = (noise - noise.min()) / (noise.max() - noise.min())
alt = np.array(hexcol(PAL['grass_dark']), dtype=np.float32)
px[:, :, :3] = base[None, None, :] * (1 - noise[:, :, None]) + alt[None, None, :] * noise[:, :, None]
img = bpy.data.images.new('ground', n, n, alpha=False)
img.pixels.foreach_set(px.reshape(-1))
gpath = os.path.join(OUT, 'T_SM_PH_Ground.png')
img.filepath_raw = gpath
img.file_format = 'PNG'
img.save()
matg = bpy.data.materials.new('M_SM_PH_Ground')
matg.use_nodes = True
bsdf = matg.node_tree.nodes.get('Principled BSDF')
tg = matg.node_tree.nodes.new('ShaderNodeTexImage')
tg.image = bpy.data.images.load(gpath)
matg.node_tree.links.new(tg.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.9
GROUND.obj.data.materials.clear()
GROUND.obj.data.materials.append(matg)
print('GROUND_TEX', gpath, os.path.getsize(gpath))

# ---------------------------------------------------------------- export
for g in GROUPS + [GROUND]:
    only(g.obj)
    path = os.path.join(OUT, g.name + '.fbx')
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
                             mesh_smooth_type='FACE', use_mesh_modifiers=True, add_leaf_bones=False,
                             bake_anim=False, apply_scale_options='FBX_SCALE_NONE',
                             path_mode='COPY', embed_textures=False)
    print('EXPORTED', g.name, os.path.getsize(path))

# ---------------------------------------------------------------- previews
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'VERTEX' if PREVIEW_ONLY else 'TEXTURE'
scn.display.shading.show_object_outline = True
scn.display.shading.show_cavity = True
scn.render.resolution_x = 1100
scn.render.resolution_y = 700
cam_data = bpy.data.cameras.new('pv')
cam = bpy.data.objects.new('pv', cam_data)
scn.collection.objects.link(cam)
scn.camera = cam


def shot(tag, eye, look, fov=55):
    cam_data.angle = math.radians(fov)
    e = P(*eye)
    t = P(*look)
    cam.location = e
    cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = os.path.join(cfg['review_dir'], 'house_' + tag + '.png')
    bpy.ops.render.render(write_still=True)
    print('SHOT', tag)


shots = cfg.get('shots') or {}
shot('front', (-11.0, -4.5, 2.6), (1.0, 0.0, 2.4))
shot('door', (-5.2, 0.6, 1.7), (0.0, 0.0, 1.9))
shot('interior', (0.7, 0.0, 1.9), (8.0, 0.0, 1.7), 62)
shot('dais', (4.6, 2.6, 2.3), (8.6, -0.6, 1.1), 58)
shot('hearth', (4.5, 0.4, 1.8), (4.5, -4.0, 1.0), 58)
shot('top', (4.5, 0.0, 30.0), (4.5, 0.01, 0.0), 40)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'PirateHouse.blend'))
print('DONE')
