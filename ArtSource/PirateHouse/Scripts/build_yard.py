import bpy, bmesh, math, json, os, random
from mathutils import Vector, Matrix

# 强盗屋外景：石头、灌木、柴垛、劈柴墩与斧子、水井、木桶木箱麻袋、树桩圆木、蘑菇、草丛、
# 院口的提灯柱与路牌。强盗屋现在落在磨坊岛西平原，地面高度直接取岛上的地形函数，
# 位置避开岛上原有的小路、溪水与可走的门廊；道具占地写进 DenYardBoxes.inl 供行走碰撞使用。
ROOT = r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/ArtSource/PirateHouse'
OUT = ROOT + '/Den'
REV = ROOT + '/Review/yard'
INL = r'D:/Epic/Codex-IndependentGames-20261204/Paperbound/Source/Paperbound/DenYardBoxes.inl'
ANCHOR = (-2200., 0.)
os.makedirs(OUT, exist_ok=True); os.makedirs(REV, exist_ok=True)
random.seed(23)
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

def m_rock(name, c1, c2, moss=None, scale=3.2):
    """石块：两色噪声，朝上的面再长一层苔。"""
    m, nt, em, tc = new_mat(name)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5.
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = ramp(nt, [(0.3, c1), (0.7, c2)]); nt.links.new(nz.outputs[0], r.inputs[0])
    out = r.outputs[0]
    if moss is not None:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
        up = nt.nodes.new('ShaderNodeMapRange'); up.clamp = True
        up.inputs['From Min'].default_value = 0.3; up.inputs['From Max'].default_value = 0.85
        nt.links.new(sep.outputs['Z'], up.inputs['Value'])
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 7.; n2.inputs['Detail'].default_value = 4.
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        patch = nt.nodes.new('ShaderNodeMapRange'); patch.clamp = True
        patch.inputs['From Min'].default_value = 0.42; patch.inputs['From Max'].default_value = 0.6
        nt.links.new(n2.outputs[0], patch.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(up.outputs[0], mul.inputs[0]); nt.links.new(patch.outputs[0], mul.inputs[1])
        out = mix(nt, 'MIX', mul.outputs[0], r.outputs[0], srgb(moss))
    nt.links.new(out, em.inputs[0])
    return m

def m_dots(name, base, dot, scale=16., radius=.2):
    """蘑菇伞：底色上撒一圈白点。"""
    m, nt, em, tc = new_mat(name)
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'F1'; v.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs['From Min'].default_value = radius * .8; mr.inputs['From Max'].default_value = radius
    mr.inputs['To Min'].default_value = 1.; mr.inputs['To Max'].default_value = 0.
    nt.links.new(v.outputs['Distance'], mr.inputs['Value'])
    out = mix(nt, 'MIX', mr.outputs[0], srgb(base), srgb(dot))
    nt.links.new(out, em.inputs[0])
    return m

M = {}
def reg(name, mat): M[name] = len(MATS) - 1; return M[name]
ROCK = reg('rock', m_rock('rock', 0x6f675f, 0x9a9186, moss=0x4f6b3a))
ROCK_D = reg('rockd', m_rock('rockd', 0x5a544f, 0x7d756c, moss=0x46603a, scale=4.5))
BUSH = reg('bush', m_noise('bush', 0x2f5a34, 0x5c8a45, scale=6., detail=5., lo=0.38, hi=0.62))
BUSH_L = reg('bushl', m_noise('bushl', 0x4a7a3c, 0x86ad55, scale=7., detail=5., lo=0.4, hi=0.6))
GRASS = reg('grass', m_noise('grass', 0x4c7a35, 0x8fb04e, scale=9., detail=3., lo=0.35, hi=0.65))
BARK = reg('bark', m_noise('bark', 0x3d2c20, 0x5c4433, scale=6., detail=5., stretch=(6, 6, 1)))
BARK_Y = reg('barky', m_noise('barky', 0x3d2c20, 0x5c4433, scale=6., detail=5., stretch=(6, 1, 6)))
CUT = reg('cut', m_noise('cut', 0xb08a5c, 0xd0aa78, scale=18., detail=3., lo=0.4, hi=0.6))
WOOD = reg('wood', m_noise('wood', 0x5f4430, 0x73553b, scale=7., detail=4., stretch=(1, 1, 6)))
WOOD_L = reg('woodl', m_noise('woodl', 0x86633f, 0x96724c, scale=6., detail=4., stretch=(6, 6, 1)))
WOOD_D = reg('woodd', m_noise('woodd', 0x3f2c1f, 0x4f3828, scale=7., detail=4., stretch=(1, 6, 6)))
IRON = reg('iron', m_noise('iron', 0x2b2a2c, 0x3d3b3d, scale=14., detail=2.))
STEEL = reg('steel', m_noise('steel', 0x8b929a, 0xb4bbc2, scale=14., detail=2.))
CLOTH = reg('cloth', m_noise('cloth', 0x9a825c, 0xb0976f, scale=9., detail=5.))
STONE_W = reg('stonew', m_stone('stonew', 0x8d7d6b, 0xa5937d, 0x4a3f36, scale=9.5, edge=0.045))
WATER = reg('water', m_noise('water', 0x1c2a33, 0x2c414d, scale=5., detail=2.))
ROPE = reg('rope', m_noise('rope', 0x9c8a62, 0xb5a379, scale=30., detail=2.))
CAP = reg('cap', m_dots('cap', 0xb5372b, 0xf2ead8, scale=16., radius=.2))
STEM = reg('stem', m_noise('stem', 0xd8cdb4, 0xeee6d2, scale=12., detail=2.))
LAMP = reg('lamp', m_noise('lamp', 0xffd98a, 0xfff0c0, scale=9., detail=2., lo=0.35, hi=0.65, glow=True))
GLOW = {LAMP}

# ---------------------------------------------------------------- ground (与 mill_lane.py / StoryMovement::MillGround 同式)
def sm(t):
    t = max(0., min(1., t)); return t * t * (3 - 2 * t)
def creek_profile(x):
    return (-555 + .055 * x + 31 * math.sin(x / 210) - 200 * max(0., 1 - ((x - 170) / 420) ** 2) ** 2 - 1060 * sm((x - 1000) / 1100),
            153 + 16 * math.sin(x / 189) + 8 * math.sin(x / 81), -13 + .019 * (x + 100))
def rim_scale(x, y):
    a = math.atan2((y - 25) / 2850., (x - 450) / 3180.)
    return .974 + .018 * math.sin(3 * a + .6) + .012 * math.sin(7 * a - .45) + .008 * math.cos(11 * a + .8)
def island_radius(x, y):
    return (((x - 450) / 3180.) ** 4 + ((y - 25) / 2850.) ** 4) ** .25 / rim_scale(x, y)
HILLS = ((-690, 720, 320, 255, 89), (30, 1120, 305, 245, 101), (-690, -263, 230, 148, 48), (1010, -1090, 235, 224, 65),
         (1430, 960, 270, 225, 82), (-1980, 1270, 495, 393, 139), (-712, 1880, 480, 360, 102), (2650, 1320, 525, 470, 152),
         (2520, 40, 375, 380, 105), (438, -2070, 445, 330, 83), (-960, -1800, 370, 360, 108))
def meadow_height(x, y):
    h = 0.
    for cx, cy, rx, ry, hh in HILLS:
        t = max(0., 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
        h += hh * t * t
    r = island_radius(x, y)
    return h - (55 + 23 * math.sin(x / 95 + y / 151)) * sm((r - .875) / .125)
def ground(x, y):
    creek, width, water = creek_profile(x)
    old = max(0., min(1., (x - 385) / 800)) ** 2 * (170 + 28 * math.sin(y / 320))
    weight = sm((y + 330) / 250) * (1 - sm((y - 635) / 270)) * sm((x - 290) / 140) * (1 - sm((x - 1410) / 320))
    land = max(0., (abs(y) - 680) / 100) * 10 + old + weight * (198 * sm((x - 210) / 755) - old)
    lateral = abs(y - creek)
    bed = water - 30 + 41 * sm((lateral / width - .57) / .55)
    bank = bed + (land - bed) * sm((lateral - width * 1.06) / (78 + 185 * sm((x - 730) / 650)))
    dx, dy = abs(x - 610.), y + 514.177
    distance = abs(dy)
    bearing = (1 - sm((dx - 104.) / 93.)) * sm((distance - 70.) / 28.) * (1 - sm((distance - 179.) / 60.))
    bank += max(0., water - 7. + 17. * sm((distance - 118.) / 62.) - bank) * bearing
    landing = (1 - sm((dx - 74.) / 118.)) * sm((distance - 174.) / 48.) * (1 - sm((distance - 249.) / 156.))
    threshold = 34. if dy > 0. else 18.
    original = bank + (threshold - bank) * landing + meadow_height(x, y) * sm((lateral - width * 1.04) / 112.) * (1 - landing)
    apron = 1 - sm(max(abs(x - 2315.) - 290., abs(y + 63.) - 410.) / 245.)
    return original + (198. - original) * apron
def W(x, y): return (ANCHOR[0] + x, ANCHOR[1] + y)
def G(x, y): return ground(*W(x, y))
def wet(x, y):
    wx, wy = W(x, y)
    c, w, _ = creek_profile(wx)
    return abs(wy - c) < w * 1.10 + 8.
# 岛上小路在房屋局部坐标里的中线与半宽（mill_lane.py 的 west_margin 与 north_ridge）
PATH = [(1182., -20., 44.), (1070., 6., 38.), (955., 66., 33.), (844., 141., 30.), (790., 214., 29.),
        (520., 260., 34.), (300., 420., 35.), (60., 750., 34.), (70., 1060., 32.)]
def on_path(x, y, margin=0.):
    best = 1e9; half = 0.
    for (ax, ay, ah), (bx, by, bh) in zip(PATH[:-1], PATH[1:]):
        abx, aby = bx - ax, by - ay
        t = max(0., min(1., ((x - ax) * abx + (y - ay) * aby) / (abx * abx + aby * aby)))
        d = math.hypot(x - ax - abx * t, y - ay - aby * t)
        if d < best: best, half = d, ah + (bh - ah) * t
    return best < half + margin
def near(x, y): return -420. <= x <= 1250. and abs(y) <= 700.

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
def box(x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
    vs = [bm.verts.new(V(x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    c = Vector(((x0 + x1) / 200., -(y0 + y1) / 200., (z0 + z1) / 200.))
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 6, 7, 3), (0, 2, 6, 4), (1, 3, 7, 5)):
        f = bm.faces.new([vs[i] for i in q]); f.material_index = mat; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    return vs
def lathe(cx, cy, prof, mat, seg=14, smooth=True, cap_bottom=False, cap_top=False, inside=False):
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
            if inside: f.normal_flip()
    if cap_bottom and len(rings[0]) > 1: mkface(rings[0], mat, (0, 0, -1))
    if cap_top and len(rings[-1]) > 1: mkface(rings[-1], mat, (0, 0, 1))
def disc(cx, cy, z, r, mat, want=(0, 0, 1), seg=14):
    mkface([bm.verts.new(V(cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)], mat, want)
def blob(cx, cy, cz, rx, ry, rz, mat, seg=12, rings=7, smooth=True):
    c = V(cx, cy, cz)
    top = bm.verts.new(c + Vector((0, 0, rz / 100.))); bot = bm.verts.new(c - Vector((0, 0, rz / 100.)))
    grid = []
    for k in range(1, rings):
        t = math.pi * k / rings
        grid.append([bm.verts.new(c + Vector((rx * math.sin(t) * math.cos(2 * math.pi * i / seg) / 100.,
                                              -ry * math.sin(t) * math.sin(2 * math.pi * i / seg) / 100.,
                                              rz * math.cos(t) / 100.))) for i in range(seg)])
    def add(vs):
        f = bm.faces.new(vs); f.material_index = mat; f.smooth = smooth; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    for i in range(seg):
        j = (i + 1) % seg
        add([top, grid[0][i], grid[0][j]])
        for a, b in zip(grid[:-1], grid[1:]): add([a[i], a[j], b[j], b[i]])
        add([bot, grid[-1][j], grid[-1][i]])
def cyl(p0, p1, r, mat, seg=10, caps=True, r1=None, smooth=True, cap_mat=None):
    """两点之间的圆台：圆木、柱、把手。"""
    a, b = V(*p0), V(*p1)
    axis = b - a
    if axis.length < 1e-6: return
    d = axis.normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
    u = d.cross(ref).normalized(); w = d.cross(u).normalized()
    r1 = r if r1 is None else r1
    def ring(center, rad):
        return [bm.verts.new(center + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * rad / 100.) for i in range(seg)]
    ra, rb = ring(a, r), ring(b, r1)
    c = (a + b) / 2
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new([ra[i], ra[j], rb[j], rb[i]]); f.material_index = mat; f.smooth = smooth; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    if caps:
        cm = mat if cap_mat is None else cap_mat
        for rg, want in ((ra, a - b), (rb, b - a)):
            f = bm.faces.new(rg); f.material_index = cm; f.normal_update()
            if f.normal.dot(want) < 0: f.normal_flip()
def slab(pts, thick, mat):
    """四个角点挤出的厚板：屋顶板、路牌。"""
    p = [V(*q) for q in pts]
    n = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
    off = n * thick / 100.
    top = [bm.verts.new(q) for q in p]; bot = [bm.verts.new(q - off) for q in p]
    c = (sum((v.co for v in top), Vector()) + sum((v.co for v in bot), Vector())) / 8.
    for vs in ([top[0], top[1], top[2], top[3]], [bot[0], bot[1], bot[2], bot[3]],
               [top[0], bot[0], bot[1], top[1]], [top[1], bot[1], bot[2], top[2]],
               [top[2], bot[2], bot[3], top[3]], [top[3], bot[3], bot[0], top[0]]):
        f = bm.faces.new(vs); f.material_index = mat; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
def rock(cx, cy, cz, rx, ry, rz, mat, seed=0, seg=9, rings=6, rough=.22):
    """不规则石块：球面按方向起伏，平面着色。"""
    rnd = random.Random(seed)
    c = V(cx, cy, cz)
    lobes = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(), rnd.uniform(-rough, rough)) for _ in range(5)]
    def pt(i, k):
        t = math.pi * k / rings
        d = Vector((math.sin(t) * math.cos(2 * math.pi * i / seg), math.sin(t) * math.sin(2 * math.pi * i / seg), math.cos(t)))
        f = 1. + sum(w * max(0., d.dot(n)) ** 2 for n, w in lobes)
        return c + Vector((rx * f * d.x, -ry * f * d.y, rz * f * d.z)) / 100.
    top = bm.verts.new(pt(0, 0)); bot = bm.verts.new(pt(0, rings))
    grid = [[bm.verts.new(pt(i, k)) for i in range(seg)] for k in range(1, rings)]
    def add(vs):
        f = bm.faces.new(vs); f.material_index = mat; f.smooth = False; f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    for i in range(seg):
        j = (i + 1) % seg
        add([top, grid[0][i], grid[0][j]])
        for a, b in zip(grid[:-1], grid[1:]): add([a[i], a[j], b[j], b[i]])
        add([bot, grid[-1][j], grid[-1][i]])

# ---------------------------------------------------------------- props
KEEP = []   # 不让草丛和蘑菇长进去的占位 (x, y, r)
OBST = []   # 道具占地 (x0, y0, x1, y1)，写进 DenYardBoxes.inl
def keep(x, y, r): KEEP.append((x, y, r))
def obst(x0, y0, x1, y1): OBST.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
def free(x, y, pad=0.):
    for (kx, ky, kr) in KEEP:
        if (x - kx) ** 2 + (y - ky) ** 2 < (kr + pad) ** 2: return False
    return True
def placeable(x, y, pad=0., rocks=False):
    """可以放道具的位置：院子附近、不压岛上小路、不在溪水里（石头可以）、不压别的道具。"""
    return near(x, y) and not on_path(x, y, 40. + pad) and (rocks or not wet(x, y)) and free(x, y, pad)

def stump(cx, cy, z, r=30., h=46., bark=BARK):
    lathe(cx, cy, [(r * 1.18, z - 4.), (r * 1.02, z + 4.), (r, z + h * .5), (r * .96, z + h)], bark, seg=12)
    disc(cx, cy, z + h, r * .96, CUT, seg=12)
    keep(cx, cy, r + 6.); obst(cx - r, cy - r, cx + r, cy + r)
def log(x, y, z, length, r, yaw, bark=BARK_Y):
    dx, dy = math.cos(yaw) * length / 2, math.sin(yaw) * length / 2
    cyl((x - dx, y - dy, z + r), (x + dx, y + dy, z + r), r, bark, seg=9, cap_mat=CUT)
    keep(x, y, length / 2 + 4.)
def axe(x, y, z):
    """劈柴墩上的斧子：楔形斧头咬进墩面，斧眼套住斜向上的木柄，刃口磨亮。"""
    S = 1.25                                                          # 整体放大一点，远处也认得出
    yaw, th = math.atan2(-.94, .35), math.radians(40.)               # 木柄倒向与仰角
    h = Vector((math.cos(th) * math.cos(yaw), math.cos(th) * math.sin(yaw), math.sin(th)))     # 沿木柄
    b = Vector((math.sin(th) * math.cos(yaw), math.sin(th) * math.sin(yaw), -math.cos(th)))    # 指向刃口
    t = h.cross(b)                                                   # 斧头厚度方向
    o = Vector((x, y, z - 2.)) - b * 20. * S + h * 1.5 * S           # 斧眼中心：刃口中心埋进墩面 2 cm
    def prism(pts, half, mat):
        """侧影轮廓 pts=[(b, h)]，half=各点半厚，沿厚度方向挤出。"""
        front = [bm.verts.new(V(*(o + b * (pb * S) + h * (ph * S) + t * (ht * S)))) for (pb, ph), ht in zip(pts, half)]
        back = [bm.verts.new(V(*(o + b * (pb * S) + h * (ph * S) - t * (ht * S)))) for (pb, ph), ht in zip(pts, half)]
        c = sum((v.co for v in front + back), Vector()) / (2 * len(pts))
        n = len(pts)
        for vs in [front, back] + [[front[i], front[(i + 1) % n], back[(i + 1) % n], back[i]] for i in range(n)]:
            f = bm.faces.new(vs); f.material_index = mat; f.normal_update()
            if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
    prism([(-4.5, -3.5), (-4.5, 3.5), (5., 4.5), (5., -5.)], [2.8, 2.8, 2.8, 2.8], IRON)        # 斧背与斧眼
    prism([(5., 4.5), (17.5, 7.1), (17.5, -9.2), (5., -5.)], [2.8, .8, .8, 2.8], IRON)        # 向刃口收薄的斧身
    prism([(17.5, 7.1), (20., 7.5), (20., -10.), (17.5, -9.2)], [.8, .12, .12, .8], STEEL)    # 磨亮的刃口
    cyl(tuple(o - h * 6. * S), tuple(o + h * 62. * S), 2.4 * S, WOOD_L, seg=7, r1=2.9 * S)
def barrel(cx, cy, z, r=30., h=70.):
    lathe(cx, cy, [(r * .82, z), (r * .95, z + h * .22), (r, z + h * .5), (r * .95, z + h * .78), (r * .82, z + h)], WOOD_L, seg=14, cap_top=True)
    for t in (.1, .32, .68, .9):
        rr = r * (.82 + .18 * math.sin(math.pi * t)) + .8
        lathe(cx, cy, [(rr, z + h * t - 1.6), (rr, z + h * t + 1.6)], IRON, seg=14, smooth=False)
    keep(cx, cy, r + 6.); obst(cx - r, cy - r, cx + r, cy + r)
def crate(x0, y0, z0, x1, y1, z1):
    box(x0, y0, z0, x1, y1, z1, WOOD_L)
    for (a, b) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        box(a - 3, b - 3, z0, a + 3, b + 3, z1 + 2, WOOD_D)
    keep((x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) * .75 + 6.); obst(x0, y0, x1, y1)
def sack(cx, cy, z, rx=22., ry=18., rz=20.):
    blob(cx, cy, z + rz * .8, rx, ry, rz, CLOTH, seg=10, rings=6)
    cyl((cx, cy, z + rz * 1.65), (cx + 3, cy + 2, z + rz * 2.05), 4.5, CLOTH, seg=6, caps=False, r1=7.5)
    keep(cx, cy, max(rx, ry) + 5.); obst(cx - rx, cy - ry, cx + rx, cy + ry)
def bush(x, y, r, seed=0):
    rnd = random.Random(seed)
    z = G(x, y)
    blob(x, y, z + r * .45, r, r, r * .8, BUSH, seg=9, rings=6)
    for i in range(5):
        a = 2 * math.pi * i / 5 + rnd.uniform(-.5, .5)
        d = r * rnd.uniform(.55, .8); rr = r * rnd.uniform(.5, .72)
        blob(x + math.cos(a) * d, y + math.sin(a) * d, z + rr * .55, rr, rr, rr * .85, BUSH_L if i % 2 else BUSH, seg=8, rings=5)
    keep(x, y, r * 1.25)
    if r >= 40.: obst(x - r, y - r, x + r, y + r)
def tuft(cx, cy, h=26., seed=0):
    # 修建后窗木台后，坡口内不再生草。保留原来的随机序列和两侧草甸。
    if -250. < cx < -95. and 385. < abs(cy) < 450.:
        return
    rnd = random.Random(seed)
    z = G(cx, cy)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rnd.uniform(-.4, .4)
        lean = rnd.uniform(.15, .55); hh = h * rnd.uniform(.7, 1.15); r = rnd.uniform(1.6, 2.6)
        bx, by = cx + rnd.uniform(-6, 6), cy + rnd.uniform(-6, 6)
        cyl((bx, by, z - 3.), (bx + math.cos(a) * lean * hh, by + math.sin(a) * lean * hh, z + hh), r, GRASS, seg=3, caps=False, r1=.05, smooth=False)
def mushroom(cx, cy, s=1.):
    z = G(cx, cy)
    lathe(cx, cy, [(2.2 * s, z - 1.), (1.8 * s, z + 7 * s), (2.4 * s, z + 9 * s)], STEM, seg=7)
    lathe(cx, cy, [(0., z + 16 * s), (5.5 * s, z + 14.5 * s), (9 * s, z + 11 * s), (10.5 * s, z + 8.5 * s), (8.5 * s, z + 7.6 * s), (0., z + 8.2 * s)], CAP, seg=9)
def lantern(x, y, z):
    box(x - 7, y - 7, z, x + 7, y + 7, z + 3, IRON)
    box(x - 5.5, y - 5.5, z + 3, x + 5.5, y + 5.5, z + 17, LAMP)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(x + sx * 5.5 - .8, y + sy * 5.5 - .8, z + 3, x + sx * 5.5 + .8, y + sy * 5.5 + .8, z + 17, IRON)
    lathe(x, y, [(8.5, z + 17), (7., z + 19), (2.5, z + 23), (0., z + 25)], IRON, seg=4, smooth=False)
def well(cx, cy, z):
    R, r, h = 62., 44., 52.
    lathe(cx, cy, [(R, z - 8.), (R, z + h)], STONE_W, seg=16, smooth=False)
    lathe(cx, cy, [(r, z + h), (r, z + 12.)], STONE_W, seg=16, smooth=False, inside=True)
    for i in range(16):
        a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
        quad((cx + r * math.cos(a0), cy + r * math.sin(a0), z + h), (cx + R * math.cos(a0), cy + R * math.sin(a0), z + h),
             (cx + R * math.cos(a1), cy + R * math.sin(a1), z + h), (cx + r * math.cos(a1), cy + r * math.sin(a1), z + h), STONE_W, (0, 0, 1))
    disc(cx, cy, z + 16., r, WATER, seg=16)
    for s in (-1, 1):
        box(cx + s * (R - 7) - 5, cy - 5, z - 4., cx + s * (R - 7) + 5, cy + 5, z + h + 92., WOOD_L)
    cyl((cx - (R - 7), cy, z + h + 76.), (cx + (R - 7), cy, z + h + 76.), 4.5, WOOD, seg=8)
    zt = z + h + 118.
    slab([(cx, cy - 50, zt), (cx + 72, cy - 50, zt - 36), (cx + 72, cy + 50, zt - 36), (cx, cy + 50, zt)], 4., WOOD_D)
    slab([(cx, cy + 50, zt), (cx - 72, cy + 50, zt - 36), (cx - 72, cy - 50, zt - 36), (cx, cy - 50, zt)], 4., WOOD_D)
    cyl((cx, cy, z + h + 76.), (cx, cy, z + h + 24.), 1.3, ROPE, seg=5, caps=False)
    lathe(cx, cy, [(9., z + h + 4.), (11.5, z + h + 24.)], WOOD_L, seg=10, cap_bottom=True)
    keep(cx, cy, R + 12.); obst(cx - R, cy - R, cx + R, cy + R)
def signpost(x, y, z):
    cyl((x, y, z - 6.), (x, y, z + 152.), 6., WOOD, seg=8, r1=5.)
    for (deg, zz, w) in ((25., z + 130., 62.), (-40., z + 100., 54.)):
        dx, dy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        a = (x - dx * w * .35, y - dy * w * .35); b = (x + dx * w * .65, y + dy * w * .65)
        slab([(a[0], a[1], zz + 9), (b[0], b[1], zz + 9), (b[0], b[1], zz - 9), (a[0], a[1], zz - 9)], 3.5, WOOD_L)
    keep(x, y, 30.); obst(x - 7., y - 7., x + 7., y + 7.)
def lantern_post(x, y):
    """院口的独立提灯柱：柱子立在岛上的地面高度上，提灯坐在柱帽上。"""
    z = G(x, y)
    cyl((x, y, z - 8.), (x, y, z + 62.), 5.5, WOOD, seg=8, r1=5.)
    cyl((x, y, z + 60.), (x, y, z + 66.), 8., WOOD_L, seg=8)
    box(x - 8., y - 8., z + 66., x + 8., y + 8., z + 69., WOOD_L)
    lantern(x, y, z + 69.)
    LANTERNS.append({'x': x, 'y': y, 'z': round(z + 79., 1)})
    keep(x, y, 16.); obst(x - 7., y - 7., x + 7., y + 7.)

# ---------------------------------------------------------------- layout
rnd = random.Random(77)
# 房屋、门廊与台阶不让草丛长进去
for (x0, y0, x1, y1) in ((-150., -385., 255., 385.), (275., -215., 410., 215.), (402., -125., 465., 125.)):
    x = x0
    while x <= x1:
        keep(x, y0, 30.); keep(x, y1, 30.); x += 55.
    y = y0
    while y <= y1:
        keep(x0, y, 30.); keep(x1, y, 30.); y += 55.
# 新增的树：屋后与 +Y 一侧（-Y 一侧的树会把影子压到屋子和院子上）
TREES = [(-70., 1640., 3.7, 215.), (480., 560., 3.8, 20.),
         (700., 640., 3.6, 130.), (250., 700., 3.5, 300.)]
for (tx, ty, ts, tyaw) in TREES: keep(tx, ty, 34.)
# 北坡道旁原树位留给环视镜头，避免下次烘焙时又在这里补进灌木。
keep(-60., 560., 34.)

# ---- 前院右侧（-Y，受光）：靠墙柴垛、劈柴墩与斧子、碎柴
PX, PY = 262., -325.
for row, xs in enumerate(((13., 39., 65.), (26., 52.), (39.,))):
    for dx in xs:
        ln = 150. + rnd.uniform(-10., 8.)
        cyl((PX + dx, PY - ln / 2, 13. + row * 22.5), (PX + dx, PY + ln / 2, 13. + row * 22.5), 13., BARK_Y, seg=10, cap_mat=CUT)
for sy in (-62., 62.):
    cyl((PX + 82., PY + sy, G(PX + 82., PY + sy) - 6.), (PX + 82., PY + sy, 66.), 4.5, WOOD_L, seg=6)
keep(PX + 40., PY, 95.); obst(PX + 5., PY - 80., PX + 95., PY + 80.)
SX, SY = 420., -300.
stump(SX, SY, G(SX, SY), r=30., h=46.)
axe(SX + 2., SY + 1., G(SX, SY) + 46.)
for (x, y, yaw, ln) in ((458., -246., .5, 34.), (382., -238., 2.1, 30.), (446., -356., 1.2, 36.), (352., -214., .2, 28.), (500., -330., 2.6, 32.)):
    log(x, y, G(x, y), ln, 7.5, yaw)
stump(486., -392., G(486., -392.), r=24., h=36.)

# ---- 前院左侧（+Y）：木桶、木箱、麻袋。岛上的小路从门廊北侧擦过，这一片留在小路南边。
barrel(284., 345., G(284., 345.), r=30., h=72.)
barrel(348., 292., G(348., 292.), r=27., h=62.)
crate(254., 242., G(254., 242.), 298., 286., G(254., 242.) + 54.)
sack(318., 256., G(318., 256.), rx=20., ry=17., rz=18.)

# ---- 水井（院子南侧，靠近溪岸）
WELL = (620., -430.)
well(WELL[0], WELL[1], G(*WELL))

# ---- 石头
ROCKS = [
    (820., -930., 120., 100., 80., 1), (1280., 920., 130., 110., 90., 2), (430., -860., 95., 80., 65., 3), (360., 840., 85., 90., 60., 4),
    (-600., -720., 110., 90., 75., 5), (-560., 760., 100., 110., 70., 6),
    (790., -545., 55., 45., 38., 7), (1010., -640., 50., 55., 42., 8), (1240., -610., 60., 50., 44., 9), (1450., -560., 50., 45., 38., 10),
    (730., 570., 50., 55., 40., 11), (1080., 640., 45., 50., 36., 12), (1210., 680., 60., 55., 45., 13), (1420., 600., 50., 45., 38., 14),
    (250., -455., 55., 45., 40., 15), (-150., -440., 60., 50., 45., 17), (-165., 445., 55., 60., 44., 18),
    (-330., -400., 45., 50., 38., 19), (-330., 400., 50., 45., 40., 20), (505., -175., 32., 28., 22., 21), (515., 185., 30., 32., 24., 22),
]
for (x, y, rx, ry, rz, seed) in ROCKS:
    if not placeable(x, y, pad=max(rx, ry), rocks=True): continue
    rock(x, y, G(x, y) + rz * .28, rx, ry, rz, ROCK if seed % 3 else ROCK_D, seed=seed)
    keep(x, y, max(rx, ry) + 4.)
    if max(rx, ry) >= 40.: obst(x - rx, y - ry, x + rx, y + ry)
for k in range(34):
    side = -1. if k % 2 else 1.
    x = rnd.uniform(470., 1250.); y = side * rnd.uniform(480., 700.)
    r = rnd.uniform(14., 28.)
    if not placeable(x, y, pad=r, rocks=True): continue
    rock(x, y, G(x, y) + r * .25, r, r * rnd.uniform(.7, 1.1), r * rnd.uniform(.55, .8), ROCK_D if k % 4 == 0 else ROCK, seed=100 + k, seg=7, rings=4)
    keep(x, y, r)

# ---- 灌木
BUSHES = [(120., -500., 55.), (120., 500., 52.), (-300., -500., 50.), (-300., 500., 50.), (665., -498., 46.), (905., -505., 50.), (1120., -510., 44.),
          (1350., -500., 52.), (620., 505., 48.), (845., 515., 50.), (1085., 505., 44.), (1310., 525., 52.), (1485., 505., 46.),
          (700., -770., 62.), (960., -760., 52.), (1350., -830., 64.), (1020., 790., 60.), (1500., 760., 58.), (-420., -560., 62.), (-430., 570., 60.),
          (-640., -200., 58.), (-660., 240., 56.), (-60., -540., 50.), (-60., 545., 52.)]
for i, (x, y, r) in enumerate(BUSHES):
    if not placeable(x, y, pad=r): continue
    bush(x, y, r, seed=200 + i)

# ---- 院口的提灯柱（两对：一对夹着门前的土坪，一对夹着岛上的小路进院的地方）
LANTERNS = []
for (x, y) in ((560., -170.), (560., 170.), (1000., -60.), (1000., 145.)):
    lantern_post(x, y)

# ---- 路口路牌
signpost(1120., 130., G(1120., 130.))

# ---- 门前土坪边缘的碎石
for k in range(40):
    a = rnd.uniform(0., 2 * math.pi); d = rnd.uniform(150., 260.)
    x, y = 560. + math.cos(a) * d, math.sin(a) * d * .9
    r = rnd.uniform(7., 15.)
    if not placeable(x, y, pad=8., rocks=True): continue
    rock(x, y, G(x, y) + r * .2, r, r * rnd.uniform(.7, 1.1), r * rnd.uniform(.3, .5), ROCK if k % 3 else ROCK_D, seed=300 + k, seg=7, rings=4)
for (x, y) in ((498., -142.), (482., 158.), (512., 150.), (470., -168.), (455., 165.)):
    r = rnd.uniform(8., 13.)
    if not placeable(x, y, pad=8., rocks=True): continue
    rock(x, y, G(x, y) + r * .2, r, r * .9, r * .45, ROCK, seed=int(x) + int(y), seg=7, rings=4)

# ---- 草丛与蘑菇
seed = 500
for side in (-1., 1.):
    x = 470.
    while x < 1250.:
        y = side * rnd.uniform(400., 470.)
        if placeable(x, y, 4.): tuft(x, y, h=rnd.uniform(20., 34.), seed=seed); seed += 1
        x += rnd.uniform(50., 105.)
for k in range(18):
    y = rnd.choice((-1., 1.)) * rnd.uniform(398., 432.); x = rnd.uniform(-150., 250.)
    if placeable(x, y, 4.): tuft(x, y, h=rnd.uniform(18., 30.), seed=seed); seed += 1
for k in range(20):
    y = rnd.choice((-1., 1.)) * rnd.uniform(245., 415.); x = rnd.uniform(275., 505.)
    if placeable(x, y, 4.): tuft(x, y, h=rnd.uniform(16., 28.), seed=seed); seed += 1
for k in range(70):
    x = rnd.uniform(470., 1250.); y = rnd.choice((-1., 1.)) * rnd.uniform(470., 700.)
    if placeable(x, y, 4.): tuft(x, y, h=rnd.uniform(18., 38.), seed=seed); seed += 1
for (x, y) in ((720., -700.), (1020., 660.), (1180., -560.), (640., 590.), (610., -650.), (-380., -700.), (-350., 720.),
               (300., -470.), (310., 470.), (860., -480.), (1150., 480.), (470., 300.), (455., -260.)):
    for j in range(3):
        mx, my = x + rnd.uniform(-16., 16.), y + rnd.uniform(-16., 16.)
        if placeable(mx, my, 6.): mushroom(mx, my, s=rnd.uniform(.7, 1.35))

# ---------------------------------------------------------------- mesh, uv, bake
me = bpy.data.meshes.new('SM_DenYard'); bm.to_mesh(me); bm.free()
obj = bpy.data.objects.new('SM_DenYard', me); bpy.context.collection.objects.link(obj)
for m in MATS: me.materials.append(m)
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0., area_weight=0., correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin=0.0012, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
print('YARD_UV faces=%d' % len(me.polygons))

img = bpy.data.images.new('T_DenYard', 4096, 4096, alpha=False)
img.colorspace_settings.name = 'sRGB'
for m in MATS:
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img
    m.node_tree.nodes.active = n
scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 8
scene.render.bake.margin = 12; scene.render.bake.use_clear = True
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = OUT + '/T_DenYard.png'; img.file_format = 'PNG'; img.save()
print('YARD_BAKE_DONE')

def final_mat(name, glow):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = .85
    if glow:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 1.
    return m
yard, glow = final_mat('Yard', False), final_mat('YardGlow', True)
remap = [1 if i in GLOW else 0 for i in range(len(MATS))]
# 清空材质槽会把所有面的材质索引归零，先存下重映射结果再写回。
indices = [remap[p.material_index] for p in me.polygons]
me.materials.clear(); me.materials.append(yard); me.materials.append(glow)
for p, index in zip(me.polygons, indices): p.material_index = index
print('YARD_SLOTS', sum(1 for i in indices if i == 0), sum(1 for i in indices if i == 1))

json.dump({'lanterns': LANTERNS, 'well': {'x': WELL[0], 'y': WELL[1]}, 'anchor': ANCHOR}, open(OUT + '/yard_layout.json', 'w', encoding='utf-8'), indent=1)

# 道具占地、树与提灯写进 C++ 直接包含的头文件，碰撞与画面共用同一份布局。
lines = ['// 由 ArtSource/PirateHouse/Scripts/build_yard.py 生成，不要手改。',
         '// 强盗屋外景：道具占地（房屋局部坐标，厘米）、新增的树 (x, y, 缩放, 朝向) 与提灯 (x, y, z)。',
         'namespace DenYard', '{', 'static const double Boxes[][4] = {']
lines += ['    {%.0f., %.0f., %.0f., %.0f.},' % b for b in OBST]
lines += ['};', 'static const double Trees[][4] = {']
lines += ['    {%.0f., %.0f., %.1f, %.0f.},' % t for t in TREES]
lines += ['};', 'static const double Lanterns[][3] = {']
lines += ['    {%.0f., %.0f., %.1f},' % (l['x'], l['y'], l['z']) for l in LANTERNS]
lines += ['};', '} // namespace DenYard', '']
open(INL, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
print('YARD_INL boxes=%d trees=%d lanterns=%d' % (len(OBST), len(TREES), len(LANTERNS)))

# ---------------------------------------------------------------- previews（不导出）
def proxy(name, x0, y0, z0, x1, y1, z1, col):
    gm = bpy.data.meshes.new(name); gb = bmesh.new()
    vs = [gb.verts.new(V(x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 6, 7, 3), (0, 2, 6, 4), (1, 3, 7, 5)):
        gb.faces.new([vs[i] for i in q])
    gb.to_mesh(gm); gb.free()
    o = bpy.data.objects.new(name, gm); bpy.context.collection.objects.link(o)
    mt = bpy.data.materials.new(name); mt.use_nodes = True
    mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = col
    gm.materials.append(mt); return o
proxy('house', -100., -378., 0., 234., 378., 360., (0.75, 0.66, 0.52, 1))
proxy('back', -140., -200., 0., -100., 200., 300., (0.7, 0.6, 0.48, 1))
proxy('porch', 283., -205., 0., 402., 205., 64.5, (0.45, 0.3, 0.2, 1))
proxy('roof', -120., -455., 360., 262., 455., 372., (0.6, 0.25, 0.2, 1))
gm = bpy.data.meshes.new('ground'); gb = bmesh.new()
NX, NY = 72, 56
grid = [[gb.verts.new(V(-600. + 2000. * i / NX, -900. + 1800. * j / NY, G(-600. + 2000. * i / NX, -900. + 1800. * j / NY))) for i in range(NX + 1)] for j in range(NY + 1)]
for j in range(NY):
    for i in range(NX):
        gb.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
gb.to_mesh(gm); gb.free()
go = bpy.data.objects.new('ground', gm); bpy.context.collection.objects.link(go)
mt = bpy.data.materials.new('groundmat'); mt.use_nodes = True
mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.22, 0.3, 0.08, 1)
gm.materials.append(mt)
# 岛上的小路铺一条浅色带子，预览里能看出道具有没有压到路
for (ax, ay, ah), (bx, by, bh) in zip(PATH[:-1], PATH[1:]):
    dx, dy = bx - ax, by - ay; ln = math.hypot(dx, dy); nx, ny = -dy / ln, dx / ln
    pm = bpy.data.meshes.new('path'); pb = bmesh.new()
    q = [(ax + nx * ah, ay + ny * ah), (bx + nx * bh, by + ny * bh), (bx - nx * bh, by - ny * bh), (ax - nx * ah, ay - ny * ah)]
    pb.faces.new([pb.verts.new(V(px, py, G(px, py) + 1.5)) for (px, py) in q])
    pb.to_mesh(pm); pb.free()
    po = bpy.data.objects.new('path', pm); bpy.context.collection.objects.link(po)
    pt = bpy.data.materials.new('pathmat'); pt.use_nodes = True
    pt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.5, 0.4, 0.28, 1)
    pm.materials.append(pt)
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.5, 0.72, 1); bg.inputs[1].default_value = 0.9
sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = 4.; sd.color = (1., .82, .62); sd.angle = math.radians(3.)
so = bpy.data.objects.new('Sun', sd); bpy.context.collection.objects.link(so)
so.rotation_euler = Vector((-0.5255, -0.7881, -0.3206)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new('C'); camo = bpy.data.objects.new('C', cam); bpy.context.collection.objects.link(camo); scene.camera = camo
scene.render.resolution_x = 960; scene.render.resolution_y = 540; scene.cycles.samples = 32; scene.cycles.use_denoising = True
views = [('lane', (1300, 0, 150), (150, 0, 220), 67), ('yard_r', (700, -420, 170), (340, -320, 40), 62), ('yard_l', (700, 420, 170), (340, 320, 40), 62),
         ('well', (760, -300, 170), (620, -430, 70), 55), ('top', (400, 0, 2400), (400, 0.01, 0), 50)]
for name, eye, target, fov in views:
    camo.location = V(*eye); camo.rotation_euler = (V(*target) - V(*eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.lens_unit = 'FOV'; cam.angle = math.radians(fov); cam.clip_start = .05; cam.clip_end = 500.
    scene.render.filepath = REV + '/yard_%s.png' % name
    bpy.ops.render.render(write_still=True)
    print('YARD_RENDER', name)

bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
bpy.ops.export_scene.fbx(filepath=OUT + '/SM_DenYard.fbx', use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False)
print('YARD_DONE')
