import bpy, bmesh, math, json, os, random
from mathutils import Vector, Matrix

ROOT = r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse'
OUT = ROOT + '/Den'
REV = ROOT + '/Review/den'
os.makedirs(OUT, exist_ok=True); os.makedirs(REV, exist_ok=True)
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)

def srgb(h):
    c = [((h >> 16) & 255) / 255., ((h >> 8) & 255) / 255., (h & 255) / 255.]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.,)

# ---------------------------------------------------------------- materials
MATS = []
def new_mat(name, glow=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(em.outputs[0], out.inputs[0])
    MATS.append(m); m['glow'] = 1 if glow else 0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return m, nt, em, tc

def ramp(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    els = r.color_ramp.elements
    while len(els) < len(stops): els.new(0.5)
    for e, (pos, col) in zip(els, stops):
        e.position = pos; e.color = srgb(col)
    return r

def mix(nt, kind, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = kind
    for idx, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[idx])
        else: n.inputs[idx].default_value = v
    return n.outputs[2]

def m_noise(name, c1, c2, scale=5., detail=3., stretch=(1, 1, 1), lo=0.35, hi=0.65, glow=False):
    m, nt, em, tc = new_mat(name, glow)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    r = ramp(nt, [(lo, c1), (hi, c2)])
    nt.links.new(nz.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], em.inputs[0])
    return m

def m_planks(name, c1, c2, seam, row=0.16, length=1.9, rot=0.):
    m, nt, em, tc = new_mat(name)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.5
    for k, v in (('Color1', srgb(c1)), ('Color2', srgb(c2)), ('Mortar', srgb(seam)), ('Scale', 1.),
                 ('Mortar Size', 0.007), ('Mortar Smooth', 0.1), ('Bias', 0.), ('Brick Width', length), ('Row Height', row)):
        br.inputs[k].default_value = v
    nt.links.new(mp.outputs[0], br.inputs['Vector'])
    mp2 = nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Rotation'].default_value = (0, 0, rot)
    mp2.inputs['Scale'].default_value = (0.7, 11., 11.)
    nt.links.new(tc.outputs['Object'], mp2.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.; nz.inputs['Detail'].default_value = 4.
    nt.links.new(mp2.outputs[0], nz.inputs['Vector'])
    r = ramp(nt, [(0.3, 0x8c8c8c), (0.7, 0xffffff)])
    nt.links.new(nz.outputs[0], r.inputs[0])
    out = mix(nt, 'MULTIPLY', 1., br.outputs['Color'], r.outputs[0])
    nt.links.new(out, em.inputs[0])
    return m

def m_stone(name, c1, c2, mortar, scale=3.4, edge=0.045):
    m, nt, em, tc = new_mat(name)
    v1 = nt.nodes.new('ShaderNodeTexVoronoi'); v1.feature = 'DISTANCE_TO_EDGE'; v1.inputs['Scale'].default_value = scale
    v2 = nt.nodes.new('ShaderNodeTexVoronoi'); v2.feature = 'F1'; v2.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], v1.inputs['Vector']); nt.links.new(tc.outputs['Object'], v2.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(v2.outputs['Color'], sep.inputs[0])
    r = ramp(nt, [(0., c1), (1., c2)]); nt.links.new(sep.outputs[0], r.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs['From Min'].default_value = 0.; mr.inputs['From Max'].default_value = edge
    nt.links.new(v1.outputs['Distance'], mr.inputs['Value'])
    out = mix(nt, 'MIX', mr.outputs[0], srgb(mortar), r.outputs[0])
    nt.links.new(out, em.inputs[0])
    return m

def m_blocks(name, c1, c2, mortar, row=0.17, length=0.36, edge=0.012, wobble=0.016):
    """错缝砌块：竖直墙面上按 (x+y, z) 展开，砌缝用噪声轻微扭曲，石面再叠一层颗粒。"""
    m, nt, em, tc = new_mat(name)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(sep.outputs[0], add.inputs[0]); nt.links.new(sep.outputs[1], add.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(add.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[2], comb.inputs[1])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4.5; nz.inputs['Detail'].default_value = 2.
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
    nt.links.new(nz.outputs['Color'], sub.inputs[0]); sub.inputs[1].default_value = (.5, .5, .5)
    scl = nt.nodes.new('ShaderNodeVectorMath'); scl.operation = 'SCALE'
    nt.links.new(sub.outputs[0], scl.inputs[0]); scl.inputs['Scale'].default_value = wobble
    addv = nt.nodes.new('ShaderNodeVectorMath'); addv.operation = 'ADD'
    nt.links.new(comb.outputs[0], addv.inputs[0]); nt.links.new(scl.outputs[0], addv.inputs[1])
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.5
    for k, v in (('Color1', srgb(c1)), ('Color2', srgb(c2)), ('Mortar', srgb(mortar)), ('Scale', 1.),
                 ('Mortar Size', edge), ('Mortar Smooth', 0.3), ('Bias', 0.), ('Brick Width', length), ('Row Height', row)):
        br.inputs[k].default_value = v
    nt.links.new(addv.outputs[0], br.inputs['Vector'])
    g = nt.nodes.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 15.; g.inputs['Detail'].default_value = 4.
    nt.links.new(tc.outputs['Object'], g.inputs['Vector'])
    r = ramp(nt, [(0.3, 0x9c9c9c), (0.7, 0xffffff)]); nt.links.new(g.outputs[0], r.inputs[0])
    out = mix(nt, 'MULTIPLY', 1., br.outputs['Color'], r.outputs[0])
    nt.links.new(out, em.inputs[0])
    return m

def m_grad(name, stops, z0, z1, glow=True):
    m, nt, em, tc = new_mat(name, glow)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs['From Min'].default_value = z0 / 100.; mr.inputs['From Max'].default_value = z1 / 100.
    nt.links.new(sep.outputs[2], mr.inputs['Value'])
    r = ramp(nt, stops); nt.links.new(mr.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], em.inputs[0])
    return m

M = {}
def reg(name, mat): M[name] = len(MATS) - 1; return M[name]
FLOOR = reg('floor', m_planks('floor', 0x6f4c33, 0x5c3e2a, 0x2b1c13, row=0.17, length=2.1, rot=math.pi / 2))
CEIL = reg('ceil', m_planks('ceil', 0x4f3726, 0x432d1f, 0x20150e, row=0.19, length=2.3, rot=math.pi / 2))
TABLE = reg('table', m_planks('table', 0x80583a, 0x6e482e, 0x33211a, row=0.14, length=1.7, rot=math.pi / 2))
WOOD = reg('wood', m_noise('wood', 0x5f4430, 0x73553b, scale=7., detail=4., stretch=(1, 1, 6)))
WOOD_D = reg('woodd', m_noise('woodd', 0x3f2c1f, 0x4f3828, scale=7., detail=4., stretch=(1, 6, 6)))
WOOD_L = reg('woodl', m_noise('woodl', 0x86633f, 0x96724c, scale=6., detail=4., stretch=(6, 6, 1)))
PLASTER = reg('plaster', m_noise('plaster', 0xc4a97e, 0xd3ba92, scale=2.2, detail=5.))
STONE = reg('stone', m_blocks('stone', 0x857566, 0xa08e79, 0x433a32, row=0.17, length=0.36))
STONE_W = reg('stonew', m_stone('stonew', 0x8d7d6b, 0xa5937d, 0x4a3f36, scale=9.5, edge=0.045))
IRON = reg('iron', m_noise('iron', 0x2b2a2c, 0x3d3b3d, scale=14., detail=2.))
CLOTH = reg('cloth', m_noise('cloth', 0x9a825c, 0xb0976f, scale=9., detail=5.))
GOLD = reg('gold', m_noise('gold', 0xe2b23c, 0xf6d766, scale=30., detail=2., lo=0.4, hi=0.6))
BREAD = reg('bread', m_noise('bread', 0xb9793c, 0xd39a55, scale=10., detail=3.))
CHEESE = reg('cheese', m_noise('cheese', 0xe6b84a, 0xf0cc68, scale=8., detail=2.))
MEAT = reg('meat', m_noise('meat', 0x8e3f33, 0xb0564a, scale=10., detail=3.))
CERAMIC = reg('ceramic', m_noise('ceramic', 0xcfc6b4, 0xe4ddcd, scale=6., detail=2.))
GREEN = reg('green', m_noise('green', 0x3f6b4a, 0x56855f, scale=8., detail=2.))
BROWN = reg('brown', m_noise('brown', 0x6a4428, 0x84583a, scale=8., detail=2.))
CREAM = reg('cream', m_noise('cream', 0xe9dfc6, 0xf4ecd8, scale=8., detail=2.))
SOOT = reg('soot', m_noise('soot', 0x1c1816, 0x2a2421, scale=6., detail=4.))
FIRE = reg('fire', m_grad('fire', [(0., 0xffec9a), (0.35, 0xffa53c), (1., 0xd9481e)], 74., 118.))
EMBER = reg('ember', m_noise('ember', 0xff7a26, 0xffc04a, scale=22., detail=2., lo=0.42, hi=0.58, glow=True))
LAMP = reg('lamp', m_noise('lamp', 0xffd98a, 0xfff0c0, scale=9., detail=2., lo=0.35, hi=0.65, glow=True))
WINDOW = reg('window', m_grad('window', [(0., 0xffb866), (0.55, 0xffd58c), (1., 0xffe9b4)], 120., 270.))
GLOW = {FIRE, EMBER, LAMP, WINDOW}

# ---------------------------------------------------------------- geometry (UE centimetres)
bm = bmesh.new()
def V(x, y, z): return Vector((x / 100., -y / 100., z / 100.))
def Wd(d): return Vector((d[0], -d[1], d[2]))
def mkface(vs, mat, want):
    f = bm.faces.new(vs); f.material_index = mat; f.normal_update()
    if f.normal.dot(Wd(want)) < 0: f.normal_flip()
    return f
def quad(p0, p1, p2, p3, mat, want):
    return mkface([bm.verts.new(V(*p)) for p in (p0, p1, p2, p3)], mat, want)
def box(x0, y0, z0, x1, y1, z1, mat, skip=(), Mx=None):
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
    P = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    vs = []
    for p in P:
        v = V(*p)
        if Mx is not None: v = Mx @ v
        vs.append(bm.verts.new(v))
    c = Vector(((x0 + x1) / 200., -(y0 + y1) / 200., (z0 + z1) / 200.))
    if Mx is not None: c = Mx @ c
    for n, q in enumerate([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 6, 7, 3), (0, 2, 6, 4), (1, 3, 7, 5)]):
        if n in skip: continue
        f = bm.faces.new([vs[i] for i in q]); f.material_index = mat; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    return vs
def lathe(cx, cy, prof, mat, seg=14, smooth=True, cap_bottom=False, cap_top=False):
    rings = []
    for (r, z) in prof:
        if r < 1e-6: rings.append([bm.verts.new(V(cx, cy, z))])
        else: rings.append([bm.verts.new(V(cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    c = V(cx, cy, (prof[0][1] + prof[-1][1]) / 2)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            vs = [a[i], a[j], b[j], b[i]] if len(a) > 1 and len(b) > 1 else ([a[0], b[j], b[i]] if len(a) == 1 else [a[i], a[j], b[0]])
            f = bm.faces.new(vs); f.material_index = mat; f.smooth = smooth; f.normal_update()
            fc = f.calc_center_median(); radial = Vector((fc.x - c.x, fc.y - c.y, (fc.z - c.z) * .3))
            if f.normal.dot(radial) < 0: f.normal_flip()
    if cap_bottom and len(rings[0]) > 1: mkface(rings[0], mat, (0, 0, -1))
    if cap_top and len(rings[-1]) > 1: mkface(rings[-1], mat, (0, 0, 1))
def blob(cx, cy, cz, rx, ry, rz, mat, seg=12, rings=7):
    c = V(cx, cy, cz)
    top = bm.verts.new(c + Vector((0, 0, rz / 100.))); bot = bm.verts.new(c - Vector((0, 0, rz / 100.)))
    grid = []
    for k in range(1, rings):
        t = math.pi * k / rings
        grid.append([bm.verts.new(c + Vector((rx * math.sin(t) * math.cos(2 * math.pi * i / seg) / 100.,
                                              -ry * math.sin(t) * math.sin(2 * math.pi * i / seg) / 100.,
                                              rz * math.cos(t) / 100.))) for i in range(seg)])
    def add(vs):
        f = bm.faces.new(vs); f.material_index = mat; f.smooth = True; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    for i in range(seg):
        j = (i + 1) % seg
        add([top, grid[0][i], grid[0][j]])
        for a, b in zip(grid[:-1], grid[1:]): add([a[i], a[j], b[j], b[i]])
        add([bot, grid[-1][j], grid[-1][i]])
def arch_pts(cy, hw, spring, crown, n=14):
    return [(cy + hw * math.cos(math.pi * k / n), spring + (crown - spring) * math.sin(math.pi * k / n)) for k in range(n + 1)]
def disc(cx, cy, z, r, mat, want=(0, 0, 1), seg=14):
    mkface([bm.verts.new(V(cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)], mat, want)

X0, X1, Y0, Y1, Z0, Z1 = -72., 218., -302., 302., 68., 330.
DOOR_C, DOOR_HW, DOOR_SPRING, DOOR_CROWN = 3.3, 95., 240., 312.
yl, yr = DOOR_C - DOOR_HW, DOOR_C + DOOR_HW
pts = arch_pts(DOOR_C, DOOR_HW, DOOR_SPRING, DOOR_CROWN)

# ---- room shell
quad((X0, Y0, Z0), (X1 + 8, Y0, Z0), (X1 + 8, Y1, Z0), (X0, Y1, Z0), FLOOR, (0, 0, 1))
quad((X1 + 8, yl, Z0 + .6), (272, yl, Z0 + .6), (272, yr, Z0 + .6), (X1 + 8, yr, Z0 + .6), FLOOR, (0, 0, 1))
quad((X0, Y0, Z1), (X1 + 8, Y0, Z1), (X1 + 8, Y1, Z1), (X0, Y1, Z1), CEIL, (0, 0, -1))
quad((X0, Y0, Z0), (X0, Y1, Z0), (X0, Y1, Z1), (X0, Y0, Z1), PLASTER, (1, 0, 0))
quad((X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1), (X0, Y0, Z1), PLASTER, (0, 1, 0))
quad((X0, Y1, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X0, Y1, Z1), PLASTER, (0, -1, 0))
for x, want in ((X1, (-1, 0, 0)), (X1 + 8, (1, 0, 0))):
    quad((x, Y0, Z0), (x, yl, Z0), (x, yl, Z1), (x, Y0, Z1), PLASTER, want)
    quad((x, yr, Z0), (x, Y1, Z0), (x, Y1, Z1), (x, yr, Z1), PLASTER, want)
    for (ya, za), (yb, zb) in zip(pts[:-1], pts[1:]):
        quad((x, ya, za), (x, yb, zb), (x, yb, Z1), (x, ya, Z1), PLASTER, want)
quad((X1, yl, Z0), (X1 + 8, yl, Z0), (X1 + 8, yl, DOOR_SPRING), (X1, yl, DOOR_SPRING), WOOD_D, (0, 1, 0))
quad((X1, yr, Z0), (X1 + 8, yr, Z0), (X1 + 8, yr, DOOR_SPRING), (X1, yr, DOOR_SPRING), WOOD_D, (0, -1, 0))
for (ya, za), (yb, zb) in zip(pts[:-1], pts[1:]):
    quad((X1, ya, za), (X1 + 8, ya, za), (X1 + 8, yb, zb), (X1, yb, zb), WOOD_D, (0, DOOR_C - (ya + yb) / 2, DOOR_SPRING - (za + zb) / 2))
# ---- stone wainscot + rail
WZ = 112.
box(X0, Y0, Z0, X0 + 4, Y1, WZ, STONE_W, skip=(0, 4))
box(X0, Y0, Z0, X1, Y0 + 4, WZ, STONE_W, skip=(0, 2))
box(X0, Y1 - 4, Z0, X1, Y1, WZ, STONE_W, skip=(0, 3))
box(X1 - 4, Y0, Z0, X1, yl, WZ, STONE_W, skip=(0, 5))
box(X1 - 4, yr, Z0, X1, Y1, WZ, STONE_W, skip=(0, 5))
box(X0, Y0, WZ, X0 + 6, Y1, WZ + 6, WOOD_D, skip=(4,))
box(X0, Y0, WZ, X1, Y0 + 6, WZ + 6, WOOD_D, skip=(2,))
box(X0, Y1 - 6, WZ, X1, Y1, WZ + 6, WOOD_D, skip=(3,))
box(X1 - 6, Y0, WZ, X1, yl, WZ + 6, WOOD_D, skip=(5,))
box(X1 - 6, yr, WZ, X1, Y1, WZ + 6, WOOD_D, skip=(5,))
# ---- posts and beams
for (px, py) in ((X0, Y0), (X0, Y1 - 12), (X1 - 12, Y0), (X1 - 12, Y1 - 12), (67, Y0), (67, Y1 - 12), (X0, -150), (X0, 96)):
    box(px, py, Z0, px + 12, py + 12, Z1, WOOD, skip=(0, 1))
for y in (-200, -100, 0, 100, 200): box(X0, y - 6, 312, X1, y + 6, Z1, WOOD_D, skip=(1, 4, 5))
for x in (-10, 110): box(x - 5, Y0, 306, x + 5, Y1, 318, WOOD_D, skip=(2, 3))

# ---- arched window on the back wall (glowing pane)
WC, WHW, WSPR, WBOT = 0., 62., 205., 120.
inner = arch_pts(WC, WHW, WSPR, WSPR + WHW, 16)
outer = arch_pts(WC, WHW + 10, WSPR, WSPR + WHW + 10, 16)
pane = [(-WHW, WBOT), (WHW, WBOT)] + inner
mkface([bm.verts.new(V(X0 + 2, y, z)) for (y, z) in pane], WINDOW, (1, 0, 0))
for i in range(len(inner) - 1):
    (ya, za), (yb, zb) = inner[i], inner[i + 1]
    (oa, oa2), (ob, ob2) = outer[i], outer[i + 1]
    quad((X0 + 6, ya, za), (X0 + 6, yb, zb), (X0 + 6, ob, ob2), (X0 + 6, oa, oa2), WOOD_D, (1, 0, 0))
    quad((X0 + 6, oa, oa2), (X0 + 6, ob, ob2), (X0, ob, ob2), (X0, oa, oa2), WOOD_D, (0, (oa + ob) / 2 - WC, (oa2 + ob2) / 2 - WSPR + 40))
    quad((X0 + 2, ya, za), (X0 + 2, yb, zb), (X0 + 6, yb, zb), (X0 + 6, ya, za), WOOD_D, (0, WC - (ya + yb) / 2, WSPR - (za + zb) / 2))
for s in (-1, 1):
    quad((X0 + 6, s * WHW, WBOT), (X0 + 6, s * (WHW + 10), WBOT), (X0 + 6, s * (WHW + 10), WSPR), (X0 + 6, s * WHW, WSPR), WOOD_D, (1, 0, 0))
    quad((X0 + 2, s * WHW, WBOT), (X0 + 2, s * WHW, WSPR), (X0 + 6, s * WHW, WSPR), (X0 + 6, s * WHW, WBOT), WOOD_D, (0, -s, 0))
    quad((X0, s * (WHW + 10), WBOT), (X0, s * (WHW + 10), WSPR), (X0 + 6, s * (WHW + 10), WSPR), (X0 + 6, s * (WHW + 10), WBOT), WOOD_D, (0, s, 0))
    quad((X0, s * (WHW + 10), WSPR), (X0 + 6, s * (WHW + 10), WSPR), (X0 + 6, s * WHW, WSPR), (X0, s * WHW, WSPR), WOOD_D, (0, 0, 1))
box(X0 + 2, -3, WBOT, X0 + 7.6, 3, WSPR + WHW, WOOD_D, skip=(4,))
box(X0 + 2, -WHW, WSPR - 3, X0 + 7, WHW, WSPR + 3, WOOD_D, skip=(4,))
box(X0, -WHW - 18, WBOT - 8, X0 + 14, WHW + 18, WBOT, WOOD, skip=(4,))

# ---- stone hearth with hood, fire and hanging pot
HX0, HX1, HY0, HY1 = X0, -10., 120., 250.
box(HX0, HY0, Z0, HX1, 155, 164, STONE, skip=(0, 4))
box(HX0, 215, Z0, HX1, HY1, 164, STONE, skip=(0, 4))
box(HX0, 155, 140, HX1, 215, 164, STONE, skip=(4,))
box(HX0, 155, Z0, HX0 + 10, 215, 140, STONE, skip=(0, 4, 2, 3))
box(HX1, HY0 - 5, Z0, 0, HY1 + 5, 74, STONE, skip=(0, 4))
box(HX0, HY0 - 6, 164, -2, HY1 + 6, 170, WOOD_D, skip=(4,))
quad((-16, 125, 170), (-16, 245, 170), (-40, 220, Z1), (-40, 150, Z1), STONE, (1, 0, .3))
quad((HX0, 245, 170), (-16, 245, 170), (-40, 220, Z1), (HX0, 220, Z1), STONE, (0, 1, .3))
quad((HX0, 125, 170), (-16, 125, 170), (-40, 150, Z1), (HX0, 150, Z1), STONE, (0, -1, .3))
box(-52, 168, 70, -26, 177, 79, WOOD_D)
box(-50, 191, 70, -28, 200, 79, WOOD_D)
box(-44, 176, 78, -36, 196, 84, WOOD_D)
blob(-39, 185, 73, 16, 20, 5, EMBER, seg=10, rings=5)
def flame(cx, cy, z0, r, h, lean=(0., 0.), seg=7):
    """火舌：底部鼓、向上收尖，尖端朝外歪一点。"""
    rings = []
    n = 5
    for k in range(n + 1):
        t = k / n
        rr = r * (1. - t) ** 0.75 * (1. + .35 * math.sin(math.pi * min(t * 1.6, 1.)))
        px = cx + lean[0] * t ** 1.4; py = cy + lean[1] * t ** 1.4; pz = z0 + h * t
        if k == n or rr < .35: rings.append([bm.verts.new(V(px, py, pz))])
        else: rings.append([bm.verts.new(V(px + rr * math.cos(2 * math.pi * i / seg), py + rr * math.sin(2 * math.pi * i / seg), pz)) for i in range(seg)])
    c = V(cx, cy, z0 + h * .4)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            vs = [a[i], a[j], b[j], b[i]] if len(a) > 1 and len(b) > 1 else [a[i], a[j], b[0]]
            f = bm.faces.new(vs); f.material_index = FIRE; f.smooth = True; f.normal_update()
            if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
# 吊锅抬高十厘米，火舌分布在锅底与锅沿外侧，不再从锅里穿出来。
for (fx, fy, fr, fh, lean) in ((-38, 185, 8, 22, (0, 0)), (-40, 166, 6.5, 30, (-2, -3)), (-36, 204, 6.5, 26, (2, 3)),
                               (-54, 180, 5.5, 24, (-3, -1)), (-22, 190, 5.5, 22, (3, 1)), (-46, 196, 5, 16, (-1, 2)), (-30, 174, 5, 14, (1, -2))):
    flame(fx, fy, 74, fr, fh, lean)
box(-40, 155, 131, -36, 215, 135, IRON)
box(-38.8, 184.2, 118, -37.2, 185.8, 131, IRON)
lathe(-38, 185, [(0, 94), (9, 96), (14, 102), (15, 110), (14, 118)], IRON, seg=14)
disc(-38, 185, 115, 13, SOOT, (0, 0, 1))
lathe(-8, 138, [(2.6, 170), (2.6, 183), (0, 184)], CREAM, seg=8)
lathe(-8, 138, [(1.6, 184), (0, 191)], FIRE, seg=6)
lathe(-8, 232, [(4.5, 170), (4.5, 186), (1.8, 192), (1.8, 199), (0, 199)], BROWN, seg=10)

# ---- sacks by the window
blob(-50, 82, 85, 22, 18, 17, CLOTH)
blob(-44, 108, 84, 20, 16, 16, CLOTH)
blob(-56, 100, 101, 18, 15, 13, CLOTH)

# ---- long table, benches, food
TX0, TX1, TY0, TY1 = -34., 46., -225., -50.
box(TX0, TY0, 137, TX1, TY1, 144, TABLE)
box(TX0 + 6, TY0 + 6, 127, TX1 - 6, TY0 + 9, 137, WOOD, skip=(1,))
box(TX0 + 6, TY1 - 9, 127, TX1 - 6, TY1 - 6, 137, WOOD, skip=(1,))
box(TX0 + 6, TY0 + 9, 127, TX0 + 9, TY1 - 9, 137, WOOD, skip=(1,))
box(TX1 - 9, TY0 + 9, 127, TX1 - 6, TY1 - 9, 137, WOOD, skip=(1,))
for lx in (TX0 + 4, TX1 - 12):
    for ly in (TY0 + 4, TY1 - 12): box(lx, ly, Z0, lx + 8, ly + 8, 137, WOOD, skip=(0, 1))
box(TX0 + 8, (TY0 + TY1) / 2 - 3, 92, TX1 - 8, (TY0 + TY1) / 2 + 3, 98, WOOD)
blob(6, -90, 151, 16, 11, 8, BREAD)
box(14, -150, 144, 34, -130, 156, CHEESE, skip=(0,))
blob(-10, -170, 150, 14, 10, 7, MEAT)
for (mx, my) in ((20, -70), (-18, -112), (22, -192)):
    lathe(mx, my, [(4.5, 144), (5.2, 146), (5.2, 154), (4.4, 154), (4.4, 146.5)], CERAMIC, seg=10)
    disc(mx, my, 151, 4.4, BROWN, (0, 0, 1), seg=10)
lathe(-20, -62, [(4.5, 144), (4.5, 160), (1.8, 166), (1.8, 173), (0, 173)], GREEN, seg=10)
lathe(10, -205, [(13, 144), (13, 145.6)], CERAMIC, seg=14, cap_top=True)
blob(8, -205, 147.5, 8, 6, 3, BREAD, seg=8, rings=5)
lathe(2, -140, [(2, 144), (2, 158), (0, 159)], CREAM, seg=8)
lathe(2, -140, [(1.4, 159), (0, 166)], FIRE, seg=6)
box(-26, -96, 144, -24.5, -80, 145, IRON, skip=(0,))
box(30, -112, 144, 38, -106, 146.5, CLOTH, skip=(0,))
for (bx0, bx1) in ((-70, -44), (56, 84)):
    box(bx0, -215, 106, bx1, -60, 112, TABLE)
    for by in (-205, -76): box(bx0 + 2, by, Z0, bx1 - 2, by + 6, 106, WOOD, skip=(0, 1))
box(60, -150, 112, 80, -128, 116, CLOTH, skip=(0,))
lathe(-57, -160, [(4.5, 112), (5.2, 114), (5.2, 122), (4.4, 122), (4.4, 114.5)], CERAMIC, seg=10)
disc(-57, -160, 119, 4.4, BROWN, (0, 0, 1), seg=10)

# ---- treasure chest in the far corner
CX0, CX1, CY0, CY1 = -70., -22., -290., -228.
box(CX0, CY0, Z0, CX1, CY1, 104, WOOD_D, skip=(0,))
for bz in (76, 92): box(CX0 - .8, CY0 - .8, bz, CX1 + .8, CY1 + .8, bz + 4, IRON)
box(CX0, CY0, 100, CX1, CY1, 104, WOOD, skip=(0,))
phi = math.radians(80.)
piv = V(0, CY0, 104)
Mx = Matrix.Translation(piv) @ Matrix.Rotation(-phi, 4, 'X') @ Matrix.Translation(-piv)
box(CX0, CY0, 104, CX1, CY1, 112, WOOD_D, Mx=Mx)
for bz in (104,):
    box(CX0 - .8, CY0 + 6, 104, CX1 + .8, CY0 + 10, 112, IRON, Mx=Mx)
    box(CX0 - .8, CY1 - 10, 104, CX1 + .8, CY1 - 6, 112, IRON, Mx=Mx)
blob(-46, -259, 101, 19, 26, 9, GOLD, seg=12, rings=6)
for (gx, gy, gr) in ((-12, -250, 3.2), (-5, -268, 3.0), (-15, -282, 3.1), (3, -256, 2.9), (-8, -240, 3.0), (10, -272, 2.8)):
    lathe(gx, gy, [(gr, 68.4), (gr, 69.6)], GOLD, seg=8, cap_top=True, cap_bottom=True)

# ---- barrels, crates, sacks
def barrel(cx, cy, r, h):
    prof = [(r * .80, Z0), (r * .96, Z0 + h * .22), (r, Z0 + h * .5), (r * .96, Z0 + h * .78), (r * .80, Z0 + h)]
    lathe(cx, cy, prof, WOOD, seg=16, cap_top=True)
    for t in (.2, .78): lathe(cx, cy, [(r * .97 + .8, Z0 + h * t - 2.5), (r * .99 + .8, Z0 + h * t + 2.5)], IRON, seg=16)
barrel(180, -262, 27, 82)
barrel(132, -270, 24, 70)
blob(152, -238, 82, 18, 15, 14, CLOTH)
box(150, 240, Z0, 200, 290, 118, WOOD_L, skip=(0,))
for (ax, ay) in ((150, 240), (196, 240), (150, 286), (196, 286)): box(ax, ay, Z0, ax + 4, ay + 4, 118, WOOD, skip=(0,))
box(108, 250, Z0, 150, 292, 110, WOOD_L, skip=(0,))
box(160, 248, 118, 192, 280, 150, WOOD_L, skip=(0,))
lathe(128, 270, [(6, 110), (9, 118), (9, 130), (4, 136), (4, 142), (0, 142)], CERAMIC, seg=10)

# ---- shelves with bottles and jars
SX0, SX1, SY0, SY1 = -40., 150., 272., 302.
box(SX0, SY0, Z0, SX0 + 2.5, SY1, 250, WOOD, skip=(0,))
box(SX1 - 2.5, SY0, Z0, SX1, SY1, 250, WOOD, skip=(0,))
box(SX0 + 2.5, SY1 - 2, Z0, SX1 - 2.5, SY1, 250, WOOD_D, skip=(0, 2, 3, 4, 5))
SHZ = (110., 150., 190., 230.)
for z in SHZ: box(SX0 + 2.5, SY0, z, SX1 - 2.5, SY1 - 2, z + 2.5, WOOD)
# 每件摆件先量宽度再落位，前后排错开，瓶子、罐子、碗和书之间不再互相穿插。
for z in SHZ:
    for row_y, kinds in ((279.5, ('bottle', 'bottle', 'jar', 'bowl', 'book', 'none')), (293., ('bottle', 'bottle', 'jar', 'book', 'none'))):
        x = SX0 + 6.
        while True:
            kind = random.choice(kinds)
            top = z + 2.5
            if kind == 'bottle': w = 2 * random.uniform(3.2, 4.6); h = random.uniform(18, 27)
            elif kind == 'jar': w = 2 * random.uniform(5., 6.5); h = random.uniform(11, 16)
            elif kind == 'bowl': w = 15.
            elif kind == 'book': w = random.uniform(4., 6.5)
            else: w = random.uniform(4., 9.)
            if x + w > SX1 - 5.: break
            cx = x + w / 2
            if kind == 'bottle':
                lathe(cx, row_y, [(w / 2, top), (w / 2, top + h * .58), (w * .19, top + h * .76), (w * .19, top + h), (0, top + h)],
                      random.choice((GREEN, BROWN, CERAMIC)), seg=9)
            elif kind == 'jar':
                r = w / 2
                lathe(cx, row_y, [(r * .85, top), (r, top + h * .3), (r, top + h * .8), (r * .7, top + h), (0, top + h)],
                      random.choice((CERAMIC, CREAM, BROWN)), seg=10)
            elif kind == 'bowl':
                lathe(cx, row_y, [(3., top), (7.5, top + 6), (7.5, top + 7.5), (3., top + 2)], CERAMIC, seg=10)
            elif kind == 'book':
                box(x, row_y - 5, top, x + w, row_y + 5, top + random.uniform(13, 17), random.choice((BROWN, GREEN, MEAT)), skip=(0,))
            x += w + random.uniform(1.2, 3.5)

# ---- lanterns
def lantern(x, y, z, hang=None):
    box(x - 8, y - 8, z, x + 8, y + 8, z + 3, IRON)
    box(x - 8, y - 8, z + 23, x + 8, y + 8, z + 26, IRON)
    box(x - 6, y - 6, z + 3, x + 6, y + 6, z + 23, LAMP, skip=(0, 1))
    for sx in (-1, 1):
        for sy in (-1, 1): box(x + sx * 7.5 - 1, y + sy * 7.5 - 1, z + 3, x + sx * 7.5 + 1, y + sy * 7.5 + 1, z + 23, IRON, skip=(0, 1))
    box(x - 5, y - 5, z + 26, x + 5, y + 5, z + 31, IRON)
    if hang: box(x - .8, y - .8, z + 31, x + .8, y + .8, hang, IRON, skip=(0, 1))
lantern(-10, -140, 250, 306)
lantern(110, 0, 256, 306)
lantern(-10, 185, 250, 306)
lantern(208, -160, 190, None); box(208, -161, 221, 218, -159, 223, IRON)
lantern(208, 160, 190, None); box(208, 159, 221, 218, 161, 223, IRON)

# ---------------------------------------------------------------- mesh, uv, bake
me = bpy.data.meshes.new('SM_PirateDen'); bm.to_mesh(me); bm.free()
obj = bpy.data.objects.new('SM_PirateDen', me); bpy.context.collection.objects.link(obj)
for m in MATS: me.materials.append(m)
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0., area_weight=0., correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin=0.0012, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
print('DEN_UV faces=%d' % len(me.polygons))

img = bpy.data.images.new('T_PirateDen', 4096, 4096, alpha=False)
img.colorspace_settings.name = 'sRGB'
for m in MATS:
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img
    m.node_tree.nodes.active = n
scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 8
scene.render.bake.margin = 12; scene.render.bake.use_clear = True
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = OUT + '/T_PirateDen.png'; img.file_format = 'PNG'; img.save()
print('DEN_BAKE_DONE')

# final two-slot materials
def final_mat(name, glow):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = .85
    if glow:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 1.
    return m
den, glow = final_mat('Den', False), final_mat('DenGlow', True)
remap = [1 if i in GLOW else 0 for i in range(len(MATS))]
# 清空材质槽会把所有面的材质索引归零，先存下重映射结果再写回。
indices = [remap[p.material_index] for p in me.polygons]
me.materials.clear(); me.materials.append(den); me.materials.append(glow)
for p, index in zip(me.polygons, indices): p.material_index = index
print('DEN_SLOTS', sum(1 for i in indices if i == 0), sum(1 for i in indices if i == 1))

layout = {
    'room': {'x0': X0, 'x1': X1, 'y0': Y0, 'y1': Y1, 'z0': Z0, 'z1': Z1},
    'door': {'center_y': DOOR_C, 'half_width': DOOR_HW, 'spring': DOOR_SPRING, 'crown': DOOR_CROWN, 'floor_to_x': 272.},
    'furniture': [
        {'name': 'table', 'x0': TX0, 'y0': TY0, 'x1': TX1, 'y1': TY1},
        {'name': 'bench_back', 'x0': -70., 'y0': -215., 'x1': -44., 'y1': -60.},
        {'name': 'bench_front', 'x0': 56., 'y0': -215., 'x1': 84., 'y1': -60.},
        {'name': 'hearth', 'x0': HX0, 'y0': HY0 - 5., 'x1': 0., 'y1': HY1 + 5.},
        {'name': 'shelves', 'x0': SX0, 'y0': SY0, 'x1': SX1, 'y1': SY1},
        {'name': 'chest', 'x0': CX0, 'y0': CY0, 'x1': CX1, 'y1': CY1},
        {'name': 'barrels', 'x0': 105., 'y0': -297., 'x1': 207., 'y1': -238.},
        {'name': 'crates', 'x0': 108., 'y0': 240., 'x1': 200., 'y1': 292.},
        {'name': 'sacks', 'x0': -72., 'y0': 64., 'x1': -28., 'y1': 126.},
    ],
    'glow': [
        {'name': 'fire', 'x': -39., 'y': 185., 'z': 88., 'color': '255,150,60', 'radius': 430., 'power': 2.4},
        {'name': 'lantern_table', 'x': -10., 'y': -140., 'z': 263., 'color': '255,205,140', 'radius': 520., 'power': 1.7},
        {'name': 'lantern_lane', 'x': 110., 'y': 0., 'z': 269., 'color': '255,205,140', 'radius': 560., 'power': 1.8},
        {'name': 'lantern_hearth', 'x': -10., 'y': 185., 'z': 263., 'color': '255,200,135', 'radius': 520., 'power': 1.6},
        {'name': 'lantern_door_r', 'x': 198., 'y': -160., 'z': 203., 'color': '255,205,140', 'radius': 430., 'power': 1.3},
        {'name': 'lantern_door_l', 'x': 198., 'y': 160., 'z': 203., 'color': '255,205,140', 'radius': 430., 'power': 1.3},
        {'name': 'window', 'x': -52., 'y': 0., 'z': 195., 'color': '255,210,150', 'radius': 520., 'power': 1.5},
    ],
    'spots': {'bench': {'x': 70., 'y': -140., 'z': 112., 'stand_x': 112., 'stand_y': -140.},
              'window': {'x': -40., 'y': 0., 'z': 150., 'stand_x': -20., 'stand_y': 0.}},
}
open(OUT + '/den_layout.json', 'w', encoding='utf-8').write(json.dumps(layout, indent=1))

# ---------------------------------------------------------------- previews
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.05, 0.045, 0.04, 1); bg.inputs[1].default_value = 1.
def plight(x, y, z, power, col=(1., .78, .55), rad=10.):
    ld = bpy.data.lights.new('L', 'POINT'); ld.energy = power; ld.color = col; ld.shadow_soft_size = rad / 100.
    o = bpy.data.objects.new('L', ld); o.location = V(x, y, z); bpy.context.collection.objects.link(o)
plight(-39, 185, 100, 200, (1., .55, .25)); plight(-10, -140, 262, 220); plight(110, 0, 268, 230); plight(-10, 185, 262, 180)
plight(195, -160, 203, 115); plight(195, 160, 203, 115); plight(-45, 0, 195, 150, (1., .8, .55))
cam = bpy.data.cameras.new('C'); camo = bpy.data.objects.new('C', cam); bpy.context.collection.objects.link(camo); scene.camera = camo
scene.render.resolution_x = 960; scene.render.resolution_y = 540; scene.cycles.samples = 40; scene.cycles.use_denoising = True
views = [('door', (205, 3, 185), (-72, 0, 172), 85), ('corner_a', (-55, -285, 265), (70, 80, 110), 78),
         ('corner_b', (185, 270, 240), (-50, -150, 110), 78), ('top', (150, 50, 300), (-40, 0, 70), 92),
         ('back', (140, 40, 200), (-72, 150, 135), 62), ('table', (120, 20, 190), (0, -140, 120), 62)]
for name, eye, target, fov in views:
    camo.location = V(*eye); camo.rotation_euler = (V(*target) - V(*eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.lens_unit = 'FOV'; cam.angle = math.radians(fov); cam.clip_start = .05
    scene.render.filepath = REV + '/den_%s.png' % name
    bpy.ops.render.render(write_still=True)
    print('DEN_RENDER', name)

bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
bpy.ops.export_scene.fbx(filepath=OUT + '/SM_PirateDen.fbx', use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False)
print('DEN_DONE')
